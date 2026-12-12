"""
fuji/interpreter.py — Interpretador da linguagem Fuji
Fase 3: executa a AST diretamente (tree-walk interpreter).
"""

import asyncio
import inspect
import sys
from .ast import *
from .bridges.python_bridge import (
    build_py_module_tree,
    py_getattr, py_setattr, py_call,
    py_to_fuji, fuji_to_py,
)


# ── Interface de saída ─────────────────────────────────────────────────────────

class FujiOutput:
    """Abstração de saída para o interpretador Fuji.

    Permite injetar um destino de saída diferente (StringIO, arquivo, rede, etc.)
    sem que o interpretador precise conhecer a implementação concreta.
    """

    __slots__ = ("_file",)

    def __init__(self, file=None):
        self._file = file or sys.stdout

    def print(self, *values):
        """Escreve valores separados por espaço + newline."""
        print(*values, file=self._file)

    def write(self, text: str):
        """Escreve texto cru sem newline extra."""
        self._file.write(text)

    def write_line(self, text: str = ""):
        """Escreve texto + newline."""
        self._file.write(text + "\n")


# ── Valores em runtime ────────────────────────────────────────────────────────

class FujiNull:
    __slots__ = ()
    def __repr__(self): return "null"

class FujiOk:
    __slots__ = ("value",)
    def __init__(self, value): self.value = value
    def __repr__(self): return f"Ok({self.value!r})"
    def __eq__(self, other):
        if not isinstance(other, FujiOk): return False
        return self.value == other.value

class FujiErr:
    __slots__ = ("value",)
    def __init__(self, value): self.value = value
    def __repr__(self): return f"Err({self.value!r})"
    def __eq__(self, other):
        if not isinstance(other, FujiErr): return False
        return self.value == other.value

class FujiFunction:
    __slots__ = ("decl", "closure", "__name__", "_interp")
    def __init__(self, decl: FnDeclaration, closure: "Environment",
                 interp: "Interpreter | None" = None):
        self.decl     = decl
        self.closure  = closure
        self.__name__ = decl.name
        self._interp  = interp
    def __repr__(self): return f"<fn {self.decl.name}>"
    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        """Permite que Python chame FujiFunction diretamente (ex: Flask)."""
        from .bridges.python_bridge import py_to_fuji, fuji_to_py
        # Converte args Python → Fuji
        fuji_args = [py_to_fuji(a) for a in args]
        # Mapeia kwargs por nome do parâmetro (ex: Flask URL params <id>)
        param_names = [p.name for p in self.decl.params]
        for i, name in enumerate(param_names):
            if i >= len(fuji_args) and name in kwargs:
                fuji_args.append(py_to_fuji(kwargs[name]))
        # Se temos um interpreter, usa-o; senão cria um temporário
        if self._interp is not None:
            result = self._interp._call_fuji_fn(self, fuji_args)
            return fuji_to_py(result)
        interp = Interpreter()
        result = interp._call_fuji_fn(self, fuji_args)
        return fuji_to_py(result)

class FujiType:
    __slots__ = ("name", "fields")
    def __init__(self, name: str, fields: dict):
        self.name   = name
        self.fields = fields   # nome do campo -> TypeAnnotation (ou None)
    def __repr__(self): return f"<type {self.name}>"

class FujiInstance:
    __slots__ = ("type_name", "attrs", "fuji_type")
    def __init__(self, type_name: str, attrs: dict, fuji_type: "FujiType | None" = None):
        self.type_name = type_name
        self.attrs     = attrs
        self.fuji_type = fuji_type
    def __repr__(self):
        parts = ", ".join(f"{k}: {v!r}" for k, v in self.attrs.items())
        return f"{self.type_name} {{ {parts} }}"

class FujiModule:
    def __init__(self, name: str, members: dict | None = None, py_module=None):
        self.name      = name
        self.members   = members or {}
        self.py_module = py_module
    def __repr__(self): return f"<module {self.name}>"

NULL = FujiNull()


# ── Sinais de controle ────────────────────────────────────────────────────────

class ReturnSignal(Exception):
    def __init__(self, value): self.value = value

class BreakSignal(Exception):
    def __init__(self, label: str | None = None):
        self.label = label

class ContinueSignal(Exception):
    def __init__(self, label: str | None = None):
        self.label = label

class ResultPropagateSignal(Exception):
    def __init__(self, err): self.err = err


# ── Ambiente (escopo) ─────────────────────────────────────────────────────────

class Environment:
    __slots__ = ("_vars", "parent")

    def __init__(self, parent: "Environment | None" = None):
        self._vars: dict[str, tuple] = {}
        self.parent = parent

    def get(self, name: str) -> object:
        if name in self._vars:
            return self._vars[name][0]
        if self.parent:
            return self.parent.get(name)
        raise RuntimeError(
            f"\n╔══ ERRO FUJI — Runtime ════════════════════\n"
            f"║  Variável '{name}' não foi definida.\n"
            f"║  Dica: declare com 'let {name} = ...' antes de usar.\n"
            f"╚═══════════════════════════════════════"
        )

    def set(self, name: str, value: object, mutable: bool = True):
        self._vars[name] = (value, mutable)

    def assign(self, name: str, value: object):
        if name in self._vars:
            _, mutable = self._vars[name]
            if not mutable:
                raise RuntimeError(
                    f"\n╔══ ERRO FUJI — Runtime ════════════════════\n"
                    f"║  Variável '{name}' é imutável (declarada com 'let imut').\n"
                    f"║  Dica: remova 'imut' da declaração se quiser modificar.\n"
                    f"╚═══════════════════════════════════════"
                )
            self._vars[name] = (value, mutable)
        elif self.parent:
            self.parent.assign(name, value)
        else:
            raise RuntimeError(
                f"\n╔══ ERRO FUJI — Runtime ════════════════════\n"
                f"║  Variável '{name}' não definida para atribuição.\n"
                f"║  Dica: declare com 'let {name} = ...' antes de modificar.\n"
                f"╚═══════════════════════════════════════"
            )


# ── Interpretador ─────────────────────────────────────────────────────────────

class Interpreter:
    def __init__(self, output: FujiOutput | None = None, check_types: bool = False):
        self.globals = Environment()
        self._output = output or FujiOutput()
        self._setup_builtins()
        self._nomes_embutidos = set(self.globals._vars)
        self.test_results: list[bool] = []
        self._exec_cache: dict = {}
        self._eval_cache: dict = {}
        self._check_types = check_types
        self._fuji_type_names: set[str] = set()

    def _setup_builtins(self):
        env = self.globals
        env.set("print",   lambda *a: self._output.print(*[self._to_str(x) for x in a]) or NULL)
        env.set("println", lambda *a: self._output.print(*[self._to_str(x) for x in a]) or NULL)
        env.set("input",   lambda p="": input(p))
        env.set("len",     lambda x: len(x) if hasattr(x, "__len__") else NULL)
        env.set("range",   lambda *a: list(range(*[x if x is None else int(x) for x in a])))
        env.set("int",     lambda x: int(x) if x is not None else 0)
        env.set("float",   lambda x: float(x) if x is not None else 0.0)
        env.set("str",     lambda x: self._to_str(x))
        env.set("bool",    lambda x: bool(x))
        env.set("type",    lambda x: type(x).__name__)
        env.set("Ok",      lambda v: FujiOk(v))
        env.set("Err",     lambda v: FujiErr(v))
        env.set("slice",   lambda *a: slice(*[x if x is None else int(x) for x in a]))
        env.set("tup",     lambda *a: tuple(a))
        env.set("dict",    lambda *a: dict(a))
        # test helpers
        env.set("esperar", lambda v: _Expectation(v))

    def _to_str(self, v) -> str:
        if isinstance(v, FujiNull): return "null"
        if isinstance(v, bool):     return "true" if v else "false"
        if isinstance(v, tuple):
            if len(v) == 1: return "(" + self._to_str(v[0]) + ",)"
            return "(" + ", ".join(self._to_str(x) for x in v) + ")"
        if isinstance(v, dict):
            items = ", ".join(self._to_str(k) + ": " + self._to_str(v) for k, v in v.items())
            return "{" + items + "}"
        if isinstance(v, list):     return "[" + ", ".join(self._to_str(x) for x in v) + "]"
        return str(v)

    # ── Execução ─────────────────────────────────────────────────────────────

    def run(self, program: Program) -> None:
        if self._check_types:
            from .type_checker import TypeChecker
            errors = TypeChecker().check(program)
            if errors:
                raise RuntimeError(
                    f"\n╔══ ERRO FUJI — Type Checker ═══════════════\n"
                    + "\n".join(f"║  {e}" for e in errors)
                    + "\n╚═══════════════════════════════════════════"
                )
        try:
            for stmt in program.body:
                self._exec(stmt, self.globals)
        except (ReturnSignal, BreakSignal, ContinueSignal, ResultPropagateSignal):
            raise
        except RuntimeError:
            raise
        except Exception as e:
            raise self._internal_error(e)

    def _exec(self, node, env: Environment) -> object:
        cls = type(node)
        handler = self._exec_cache.get(cls)
        if handler is None:
            method = "_exec_" + cls.__name__
            handler = getattr(self, method, None)
            if handler is None:
                raise NotImplementedError(f"Nó não suportado: {cls.__name__}")
            self._exec_cache[cls] = handler
        return handler(node, env)

    def _exec_Program(self, node: Program, env: Environment):
        for stmt in node.body:
            self._exec(stmt, env)

    def _exec_ExprStatement(self, node: ExprStatement, env: Environment):
        return self._eval(node.expr, env)

    def _exec_LetStatement(self, node: LetStatement, env: Environment):
        value = self._eval(node.value, env)
        env.set(node.name, value, node.mutable)

    def _exec_FnDeclaration(self, node: FnDeclaration, env: Environment):
        value: Any = FujiFunction(node, env, self)
        # Aplica decorators de baixo para cima
        for decorator_expr in reversed(node.decorators):
            decorator = self._eval(decorator_expr, env)
            if not callable(decorator):
                raise RuntimeError(
                    f"\n╔══ ERRO FUJI — Runtime ════════════════════\n"
                    f"║  Decorador '{decorator}' não é uma função chamável.\n"
                    f"║  Dica: decoradores precisam ser funções que recebem a função original.\n"
                    f"╚═══════════════════════════════════════════"
                )
            value = py_call(decorator, value)
        env.set(node.name, value)

    def _exec_TypeDeclaration(self, node: TypeDeclaration, env: Environment):
        fields = {f.name: f.type_ann for f in node.fields}
        self._fuji_type_names.add(node.name)
        env.set(node.name, FujiType(node.name, fields))

    def _exec_TypeExtendsStatement(self, node: TypeExtendsStatement, env: Environment):
        # 1. Resolve a classe base Python pelo caminho (ex: py.torch.nn.Module)
        import importlib
        py_path = ".".join(p for p in node.base_path if p != "py")
        try:
            base_mod = importlib.import_module(py_path.rsplit(".", 1)[0])
            base_cls = getattr(base_mod, py_path.rsplit(".", 1)[1])
        except (ImportError, AttributeError, IndexError) as e:
            raise RuntimeError(
                f"\n╔══ ERRO FUJI — Runtime ════════════════════\n"
                f"║  Classe base '{'.'.join(node.base_path)}' não encontrada: {e}\n"
                f"║  Dica: verifique se o caminho do extends está correto.\n"
                f"╚═══════════════════════════════════════════"
            )

        # 2. Separa let (__init__) e fn (métodos)
        init_lets = [s for s in node.body if isinstance(s, LetStatement)]
        fn_decls  = [s for s in node.body if isinstance(s, FnDeclaration)]

        # 3. Cria __init__ que avalia let statements e chama super().__init__
        def make_init(let_stmts: list, interp: "Interpreter",
                      global_env: Environment):
            def __init__(self):
                super(self.__class__, self).__init__()
                for stmt in let_stmts:
                    value = interp._eval(stmt.value, global_env)
                    setattr(self, stmt.name, value)
            return __init__

        # 4. Cria cada método como Python function que despacha para Fuji
        def make_method(decl: FnDeclaration, interp: "Interpreter",
                        global_env: Environment):
            params = decl.params
            def method(self, *args):
                fn_env = Environment(global_env)
                fn_env.set(params[0].name, self)
                for fuji_param, arg in zip(params[1:], args):
                    fn_env.set(fuji_param.name, arg)
                try:
                    if isinstance(decl.body, Block):
                        interp._exec_block(decl.body, fn_env)
                        return None
                    return interp._eval(decl.body, fn_env)
                except ReturnSignal as r:
                    return r.value
            method.__name__ = decl.name
            return method

        methods_dict = {}
        for fd in fn_decls:
            methods_dict[fd.name] = make_method(fd, self, env)

        # 5. Cria a classe Python dinamicamente
        cls = type(node.name, (base_cls,), {
            "__init__": make_init(init_lets, self, env),
            **methods_dict,
        })

        env.set(node.name, cls)

    def _exec_ReturnStatement(self, node: ReturnStatement, env: Environment):
        value = self._eval(node.value, env) if node.value else NULL
        raise ReturnSignal(value)

    def _exec_IfStatement(self, node: IfStatement, env: Environment):
        cond = self._eval(node.condition, env)
        if self._truthy(cond):
            return self._exec_block(node.then_branch, Environment(env))
        elif node.else_branch:
            if isinstance(node.else_branch, IfStatement):
                return self._exec(node.else_branch, env)
            return self._exec_block(node.else_branch, Environment(env))

    def _exec_ForStatement(self, node: ForStatement, env: Environment):
        iterable = self._eval(node.iterable, env)
        if not hasattr(iterable, "__iter__"):
            raise RuntimeError(
                f"\n╔══ ERRO FUJI — Runtime ════════════════════\n"
                f"║  '{type(iterable).__name__}' não é iterável.\n"
                f"║  Dica: use uma lista, string ou range no for.\n"
                f"╚═══════════════════════════════════════════"
            )
        for item in iterable:
            try:
                body_env = Environment(env)
                body_env.set(node.variable, item)
                self._exec_block(node.body, body_env)
            except BreakSignal as e:
                if e.label and e.label != node.label:
                    raise
                break
            except ContinueSignal as e:
                if e.label and e.label != node.label:
                    raise
                continue

    def _exec_WhileStatement(self, node: WhileStatement, env: Environment):
        while self._truthy(self._eval(node.condition, env)):
            try:
                self._exec_block(node.body, Environment(env))
            except BreakSignal as e:
                if e.label and e.label != node.label:
                    raise
                break
            except ContinueSignal as e:
                if e.label and e.label != node.label:
                    raise
                continue

    def _exec_LoopStatement(self, node: LoopStatement, env: Environment):
        while True:
            try:
                self._exec_block(node.body, Environment(env))
            except BreakSignal as e:
                if e.label and e.label != node.label:
                    raise
                break
            except ContinueSignal as e:
                if e.label and e.label != node.label:
                    raise
                continue

    def _exec_BreakStatement(self, node: BreakStatement, env: Environment):
        raise BreakSignal(label=node.label)

    def _exec_ContinueStatement(self, node: ContinueStatement, env: Environment):
        raise ContinueSignal(label=node.label)

    def _exec_MatchStatement(self, node: MatchStatement, env: Environment):
        subject = self._eval(node.subject, env)
        for arm in node.arms:
            bindings = Environment(env)
            matched = self._match_pattern(arm.pattern, subject, env, bindings)
            if matched:
                if arm.guard is not None:
                    guard_val = self._eval(arm.guard, bindings)
                    if not self._truthy(guard_val):
                        continue
                if isinstance(arm.body, Block):
                    return self._exec_block(arm.body, bindings)
                return self._eval(arm.body, bindings)

    def _exec_ImportStatement(self, node: ImportStatement, env: Environment):
        path = node.path

        # ── stdlib nativa (fuji.xxx) ────────────────────────────────────────
        if len(path) >= 2 and path[0] == "fuji":
            mod_name = ".".join(path[1:])
            try:
                mod = __import__(f"fuji.stdlib.{mod_name}", fromlist=["MODULE"])
                members = dict(mod.MODULE)
            except (ImportError, AttributeError):
                raise RuntimeError(
                    f"\n╔══ ERRO FUJI — Runtime ════════════════════\n"
                    f"║  Módulo '{'.'.join(path)}' não encontrado.\n"
                    f"║  Dica: verifique se o módulo existe na biblioteca padrão.\n"
                    f"╚═══════════════════════════════════════════"
                )
            if node.alias:
                env.set(node.alias, FujiModule(node.alias, members))
            else:
                sub_name = path[1]
                # Mescla no módulo fuji existente (ex: import fuji.db + fuji.validar)
                try:
                    existing = env.get("fuji")
                    if isinstance(existing, FujiModule):
                        existing.members[sub_name] = FujiModule(sub_name, members)
                        return
                except RuntimeError:
                    pass
                top = FujiModule("fuji", {sub_name: FujiModule(sub_name, members)})
                env.set("fuji", top)
            return

        # ── Bridge Python (py.xxx ou import direto) ─────────────────────────
        tree = build_py_module_tree(path)
        if node.alias:
            # Navega por py.a.b.c → tree.members[a].members[b].members[c]
            current = tree
            for segment in path[1:]:
                current = current.members[segment]
            env.set(node.alias, current)
        else:
            top_name = path[0]
            if top_name == "py":
                # Mescla no módulo py existente (ex: import py.flask + py.json)
                try:
                    existing = env.get(top_name)
                    if isinstance(existing, FujiModule):
                        sub_name = path[1]
                        existing.members[sub_name] = tree.members[sub_name]
                        return
                except RuntimeError:
                    pass
            env.set(top_name, tree)

    def _exec_TestBlock(self, node: TestBlock, env: Environment):
        self._output.write(f"  teste '{node.name}' ... ")
        try:
            self._exec_block(node.body, Environment(env))
            self._output.write_line("OK")
            self.test_results.append(True)
        except (AssertionError, RuntimeError, ReturnSignal) as e:
            self._output.write_line(f"FAIL\n    {e}")
            self.test_results.append(False)

    def _exec_WithStatement(self, node: WithStatement, env: Environment):
        ctx = self._eval(node.expr, env)
        # Obtém __enter__ e __exit__ do objeto Python
        enter = getattr(ctx, "__enter__", None)
        exit_ = getattr(ctx, "__exit__", None)
        if enter is None or exit_ is None:
            raise RuntimeError(
                f"\n╔══ ERRO FUJI — Runtime ════════════════════\n"
                f"║  Objeto '{type(ctx).__name__}' não suporta 'with' (falta __enter__/__exit__).\n"
                f"║  Dica: use 'with' apenas com objetos que são gerenciadores de contexto.\n"
                f"╚═══════════════════════════════════════════"
            )
        try:
            result = enter()
            if node.variable:
                env.set(node.variable, py_to_fuji(result))
            self._exec_block(node.body, Environment(env))
        except Exception as e:
            if not exit_(type(e), e, e.__traceback__):
                raise
        else:
            exit_(None, None, None)

    def _exec_TryCatchStatement(self, node: TryCatchStatement, env: Environment):
        try:
            return self._exec_block(node.try_body, Environment(env))
        except (ReturnSignal, BreakSignal, ContinueSignal, ResultPropagateSignal):
            raise
        except Exception as e:
            catch_env = Environment(env)
            catch_env.set(node.catch_var, str(e))
            return self._exec_block(node.catch_body, catch_env)

    def _exec_Block(self, node: Block, env: Environment):
        return self._exec_block(node, env)

    def _exec_block(self, block: Block, env: Environment) -> object:
        result = NULL
        for stmt in block.stmts:
            result = self._exec(stmt, env)
            result = result if result is not None else NULL
        return result

    # ── Avaliação de expressões ───────────────────────────────────────────────

    def _eval(self, node, env: Environment) -> object:
        cls = type(node)
        handler = self._eval_cache.get(cls)
        if handler is None:
            method = "_eval_" + cls.__name__
            handler = getattr(self, method, None)
            if handler is None:
                raise NotImplementedError(f"Expressão não suportada: {cls.__name__}")
            self._eval_cache[cls] = handler
        return handler(node, env)

    def _eval_IntLiteral(self, n: IntLiteral, env): return n.value
    def _eval_FloatLiteral(self, n: FloatLiteral, env): return n.value
    def _eval_UnitLiteral(self, n: UnitLiteral, env):
        from .stdlib.unidades import medida, nome_da_unidade
        if self._eh_variavel_do_usuario(n.unit, env):
            valor = int(n.value) if float(n.value).is_integer() else n.value
            raise RuntimeError(
                f"\n╔══ ERRO FUJI — Unidades ═══════════════════\n"
                f"║  '{valor} {n.unit}' é ambíguo: depois de um número, '{n.unit}' é a unidade "
                f"{nome_da_unidade(n.unit)}, mas você também tem uma variável chamada '{n.unit}'.\n"
                f"║  Se é uma conta, escreva {valor} * {n.unit}\n"
                f"║  Se é a unidade, dê outro nome pra variável (ex.: tempo, massa, altura).\n"
                f"║  Linha {n.line}\n"
                f"╚═══════════════════════════════════════════"
            )
        return medida(n.value, n.unit)

    def _eh_variavel_do_usuario(self, nome, env) -> bool:
        while env is not None:
            if nome in env._vars:
                return env is not self.globals or nome not in self._nomes_embutidos
            env = env.parent
        return False
    def _eval_StringLiteral(self, n: StringLiteral, env): return n.value
    def _eval_BoolLiteral(self, n: BoolLiteral, env): return n.value
    def _eval_NullLiteral(self, n: NullLiteral, env): return NULL

    def _eval_Identifier(self, n: Identifier, env: Environment):
        return env.get(n.name)

    def _eval_ListLiteral(self, n: ListLiteral, env: Environment):
        return [self._eval(e, env) for e in n.elements]

    def _eval_DictLiteral(self, n: DictLiteral, env: Environment):
        return {self._eval(k, env): self._eval(v, env) for k, v in n.pairs}

    def _eval_TupleLiteral(self, n: TupleLiteral, env: Environment):
        return tuple(self._eval(e, env) for e in n.elements)

    def _eval_SliceExpression(self, n: SliceExpression, env: Environment):
        obj = self._eval(n.obj, env)
        start = self._eval(n.start, env) if n.start is not None else None
        stop = self._eval(n.stop, env) if n.stop is not None else None
        step = self._eval(n.step, env) if n.step is not None else None
        return obj[start:stop:step]

    def _eval_BinaryOp(self, n: BinaryOp, env: Environment):
        l = self._eval(n.left,  env)
        r = self._eval(n.right, env)
        op = n.op
        if op == "+":
            if isinstance(l, str) or isinstance(r, str):
                try:
                    return self._to_str(l) + self._to_str(r)
                except RuntimeError:
                    raise
                except Exception as e:
                    raise self._internal_error(e)
            try:
                return l + r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._internal_error(e)
        if op == "-":
            try:
                return l - r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._internal_error(e)
        if op == "*":
            try:
                return l * r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._internal_error(e)
        if op == "/":
            if isinstance(r, (int, float)) and r == 0:
                raise RuntimeError(
                    "\n╔══ ERRO FUJI — Runtime ════════════════════\n"
                    "║  Divisão por zero não é permitida.\n"
                    "║  Dica: verifique se o divisor pode ser zero antes de dividir.\n"
                    "╚═══════════════════════════════════════════"
                )
            try:
                return l / r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._internal_error(e)
        if op == "%":
            try:
                return l % r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._internal_error(e)
        if op == "==": return self._fuji_eq(l, r)
        if op == "!=": return not self._fuji_eq(l, r)
        if op == "<":
            try:
                return l < r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._internal_error(e)
        if op == ">":
            try:
                return l > r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._internal_error(e)
        if op == "<=":
            try:
                return l <= r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._internal_error(e)
        if op == ">=":
            try:
                return l >= r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._internal_error(e)
        if op == "and":return self._truthy(l) and self._truthy(r)
        if op == "or": return self._truthy(l) or self._truthy(r)
        if op == "in":
            if isinstance(r, list): return l in r
            if isinstance(r, str):  return l in r
            return False
        raise RuntimeError(
                f"\n╔══ ERRO FUJI — Runtime ════════════════════\n"
                f"║  Operador binário '{op}' não é reconhecido.\n"
                f"║  Dica: use um dos operadores: + - * / % == != < > <= >= and or in\n"
                f"╚═══════════════════════════════════════════"
            )

    def _eval_UnaryOp(self, n: UnaryOp, env: Environment):
        v = self._eval(n.operand, env)
        if n.op == "-":
            try:
                return -v
            except RuntimeError:
                raise
            except Exception as e:
                raise self._internal_error(e)
        if n.op == "not": return not self._truthy(v)
        raise RuntimeError(
                f"\n╔══ ERRO FUJI — Runtime ════════════════════\n"
                f"║  Operador unário '{n.op}' não é reconhecido.\n"
                f"║  Dica: os operadores unários disponíveis são: -  not\n"
                f"╚═══════════════════════════════════════════"
            )

    def _eval_NullCoalesce(self, n: NullCoalesce, env: Environment):
        left = self._eval(n.left, env)
        if isinstance(left, FujiNull):
            return self._eval(n.right, env)
        return left

    def _eval_CallExpression(self, n: CallExpression, env: Environment):
        callee = self._eval(n.callee, env)
        args   = [self._eval(a, env) for a in n.args]
        kwargs = {}
        for kw in n.kwargs:
            kwargs[kw.name] = self._eval(kw.value, env)

        if isinstance(callee, FujiFunction):
            if callee.decl.is_async:
                async def _async_call():
                    return self._call_fuji_fn(callee, args)
                return _async_call()
            return self._call_fuji_fn(callee, args)

        if callable(callee):
            try:
                if kwargs:
                    result = py_call(callee, *args, **kwargs)
                else:
                    result = py_call(callee, *args)
            except (ReturnSignal, BreakSignal, ContinueSignal, ResultPropagateSignal):
                raise
            except RuntimeError:
                raise
            except Exception as e:
                raise self._internal_error(e)
            return result

        if isinstance(callee, FujiType):
            return self._call_constructor(callee, args, kwargs)

        raise RuntimeError(
                f"\n╔══ ERRO FUJI — Runtime ════════════════════\n"
                f"║  '{callee}' não é uma função ou tipo construtível.\n"
                f"║  Dica: declare uma função com 'fn nome(...)' antes de chamá-la.\n"
                f"╚═══════════════════════════════════════════"
            )

    def _call_fuji_fn(self, fn: FujiFunction, args: list) -> object:
        fn_env = Environment(fn.closure)
        params = fn.decl.params
        for param, arg in zip(params, args):
            fn_env.set(param.name, arg)
        # defaults
        na = len(args)
        if na < len(params):
            for i in range(na, len(params)):
                p = params[i]
                if p.default:
                    try:
                        default_val = self._eval(p.default, fn.closure)
                    except Exception as e:
                        raise self._internal_error(e)
                    fn_env.set(p.name, default_val)
        try:
            if isinstance(fn.decl.body, Block):
                self._exec_block(fn.decl.body, fn_env)
                return NULL
            # Expression body (lambda: |x| x + 1)
            return self._eval(fn.decl.body, fn_env)
        except ReturnSignal as r:
            return r.value
        except ResultPropagateSignal as r:
            return FujiErr(r.err)
        except RuntimeError:
            raise
        except Exception as e:
            raise self._internal_error(e)

    # ── Construtor de type: confere quantidade, nomes e tipos ────────────────

    @staticmethod
    def _type_error(*linhas: str) -> RuntimeError:
        corpo = "".join(f"║  {l}\n" for l in linhas)
        return RuntimeError(
            f"\n╔══ ERRO FUJI — Runtime ════════════════════\n"
            f"{corpo}"
            f"╚═══════════════════════════════════════════"
        )

    def _describe_ann(self, ann) -> str:
        if ann is None:
            return "any"
        if ann.name == "List":
            inner = self._describe_ann(ann.params[0]) if ann.params else "any"
            base = f"[{inner}]"
        elif ann.name == "Dict" and len(ann.params) == 2:
            base = "{" + self._describe_ann(ann.params[0]) + ": " + self._describe_ann(ann.params[1]) + "}"
        else:
            base = ann.name
        return base + ("?" if ann.nullable else "")

    def _describe_value(self, v) -> str:
        if isinstance(v, FujiNull) or v is None: return "null"
        if isinstance(v, bool):                   return "bool"
        if isinstance(v, int):                    return "int"
        if isinstance(v, float):                  return "float"
        if isinstance(v, str):                    return "str"
        if isinstance(v, list):                   return "lista"
        if isinstance(v, dict):                   return "dict"
        if isinstance(v, FujiInstance):           return v.type_name
        if isinstance(v, (FujiOk, FujiErr)):      return "Result"
        return type(v).__name__

    def _show_value(self, v) -> str:
        texto = repr(v) if isinstance(v, str) else self._to_str(v)
        return texto if len(texto) <= 40 else texto[:37] + "..."

    def _value_matches(self, v, ann) -> bool:
        if ann is None or ann.name == "any":
            return True
        if isinstance(v, FujiNull) or v is None:
            return ann.nullable
        name = ann.name
        if name == "int":   return isinstance(v, int) and not isinstance(v, bool)
        if name == "float": return isinstance(v, (int, float)) and not isinstance(v, bool)
        if name == "str":   return isinstance(v, str)
        if name == "bool":  return isinstance(v, bool)
        if name == "List":
            if not isinstance(v, list):
                return False
            inner = ann.params[0] if ann.params else None
            return all(self._value_matches(x, inner) for x in v)
        if name == "Dict":
            if not isinstance(v, dict):
                return False
            if len(ann.params) != 2:
                return True
            k_ann, v_ann = ann.params
            return all(self._value_matches(k, k_ann) and self._value_matches(x, v_ann)
                       for k, x in v.items())
        if name == "Result":
            return isinstance(v, (FujiOk, FujiErr))
        if name in self._fuji_type_names:
            return isinstance(v, FujiInstance) and v.type_name == name
        # Tipo que a Fuji ainda não confere (Tuple, classes Python, etc.): aceita.
        return True

    def _check_field(self, t: FujiType, fname: str, value, dica: str | None = None) -> None:
        ann = t.fields.get(fname)
        if self._value_matches(value, ann):
            return
        if dica is None:
            dica = f"Dica: confira a ordem dos valores: {', '.join(t.fields)}."
        raise self._type_error(
            f"O campo '{fname}' de '{t.name}' espera {self._describe_ann(ann)}, "
            f"mas recebeu {self._describe_value(value)} ({self._show_value(value)}).",
            dica,
        )

    def _call_constructor(self, t: FujiType, args: list, kwargs: dict | None = None) -> FujiInstance:
        kwargs = kwargs or {}
        nomes  = list(t.fields)
        lista  = ", ".join(nomes)
        exemplo = ", ".join(f"{n}=..." for n in nomes)

        if len(args) > len(nomes):
            raise self._type_error(
                f"'{t.name}' espera {len(nomes)} valores ({lista}), mas recebeu {len(args)}.",
                "Dica: confira se não separou um número com vírgula (127,90 vira dois valores).",
            )

        attrs = dict(zip(nomes, args))
        for kname, kvalue in kwargs.items():
            if kname not in t.fields:
                raise self._type_error(
                    f"'{t.name}' não tem o campo '{kname}'.",
                    f"Dica: os campos de '{t.name}' são: {lista}.",
                )
            if kname in attrs:
                raise self._type_error(
                    f"O campo '{kname}' de '{t.name}' recebeu valor duas vezes.",
                    "Dica: passe cada campo uma vez só, pela posição ou pelo nome.",
                )
            attrs[kname] = kvalue

        faltando = [n for n in nomes
                    if n not in attrs and not (t.fields[n] is not None and t.fields[n].nullable)]
        if faltando:
            recebidos = len(args) + len(kwargs)
            raise self._type_error(
                f"'{t.name}' espera {len(nomes)} valores ({lista}), mas recebeu {recebidos}.",
                f"Faltou: {', '.join(faltando)}.",
                f"Dica: passe os valores na ordem dos campos, ou com nomes: {t.name}({exemplo}).",
            )

        final = {}
        for n in nomes:
            valor = attrs.get(n, NULL)
            self._check_field(t, n, valor)
            final[n] = valor
        return FujiInstance(t.name, final, t)

    def _eval_MemberAccess(self, n: MemberAccess, env: Environment):
        obj = self._eval(n.obj, env)
        if isinstance(obj, FujiNull):
            if n.safe: return NULL
            raise RuntimeError(
                f"\n╔══ ERRO FUJI — Runtime ════════════════════\n"
                f"║  Tentativa de acessar '.{n.member}' em null.\n"
                f"║  Dica: use '?.' em vez de '.' para acesso seguro em valores nullable.\n"
                f"╚═══════════════════════════════════════════"
            )
        if isinstance(obj, FujiInstance):
            if n.member in obj.attrs:
                return obj.attrs[n.member]
        if isinstance(obj, str):
            methods = {
                "len": lambda: len(obj),
                "upper": lambda: obj.upper(),
                "lower": lambda: obj.lower(),
                "trim": lambda: obj.strip(),
                "split": lambda sep=" ": obj.split(sep),
                "contains": lambda s: s in obj,
                "starts_with": lambda s: obj.startswith(s),
                "ends_with": lambda s: obj.endswith(s),
            }
            if n.member in methods:
                return methods[n.member]
        if isinstance(obj, list):
            methods = {
                "len": lambda: len(obj),
                "push": lambda v: obj.append(v) or NULL,
                "pop":  lambda: obj.pop() if obj else NULL,
                "first": lambda: obj[0] if obj else NULL,
                "last": lambda: obj[-1] if obj else NULL,
                "contains": lambda v: v in obj,
            }
            if n.member in methods:
                return methods[n.member]
        if isinstance(obj, FujiModule):
            if n.member in obj.members:
                return obj.members[n.member]
            if obj.py_module is not None and hasattr(obj.py_module, n.member):
                return py_getattr(obj.py_module, n.member)
            raise RuntimeError(
                f"\n╔══ ERRO FUJI — Runtime ════════════════════\n"
                f"║  Membro '{n.member}' não existe no módulo '{obj.name}'.\n"
                f"║  Dica: verifique a ortografia ou use println() para ver os membros disponíveis.\n"
                f"╚═══════════════════════════════════════════"
            )
        if isinstance(obj, _Expectation):
            if hasattr(obj, n.member):
                return getattr(obj, n.member)
        # Fallback genérico para objetos Python nativos (com py_getattr)
        try:
            return py_getattr(obj, n.member)
        except AttributeError:
            # Falha também chave de dict para dicts exatos
            if isinstance(obj, dict) and n.member in obj:
                return py_to_fuji(obj[n.member])
            raise RuntimeError(
                f"\n╔══ ERRO FUJI — Runtime ════════════════════\n"
                f"║  '{n.member}' não existe em {type(obj).__name__}.\n"
                f"║  Dica: verifique a ortografia do membro ou use println() para inspecionar o valor.\n"
                f"╚═══════════════════════════════════════════"
            )

    def _eval_IndexExpression(self, n: IndexExpression, env: Environment):
        obj = self._eval(n.obj, env)
        idx = self._eval(n.index, env)
        try:
            return py_to_fuji(obj[idx])
        except IndexError:
            try:
                size = len(obj)
            except Exception:
                size = "?"
            raise RuntimeError(
                f"\n╔══ ERRO FUJI — Runtime ════════════════════\n"
                f"║  Índice {idx} fora dos limites (tamanho: {size}).\n"
                f"║  Dica: verifique o tamanho com .len() antes de acessar.\n"
                f"╚═══════════════════════════════════════════"
            )
        except Exception as e:
            raise self._internal_error(e)

    def _eval_AssignExpression(self, n: AssignExpression, env: Environment):
        value = self._eval(n.value, env)
        if isinstance(n.target, Identifier):
            env.assign(n.target.name, value)
        elif isinstance(n.target, MemberAccess):
            obj = self._eval(n.target.obj, env)
            if isinstance(obj, FujiInstance):
                campo = n.target.member
                if campo not in obj.attrs:
                    raise self._type_error(
                        f"'{obj.type_name}' não tem o campo '{campo}'.",
                        f"Dica: os campos de '{obj.type_name}' são: {', '.join(obj.attrs)}.",
                    )
                if obj.fuji_type is not None:
                    tipo = self._describe_ann(obj.fuji_type.fields.get(campo))
                    self._check_field(obj.fuji_type, campo, value,
                                      f"Dica: o campo '{campo}' só guarda {tipo}.")
                obj.attrs[campo] = value
            elif obj is not None:
                py_setattr(obj, n.target.member, value)
        elif isinstance(n.target, IndexExpression):
            obj   = self._eval(n.target.obj, env)
            index = self._eval(n.target.index, env)
            if obj is not None:
                try:
                    obj.__setitem__(index, fuji_to_py(value))
                except AttributeError:
                    pass
        return value

    def _eval_LambdaExpression(self, n: LambdaExpression, env: Environment):
        # Cria uma FujiFunction anônima para a lambda
        decl = FnDeclaration(
            name=f"<lambda>", params=n.params, body=n.body,
            line=n.line, col=n.col
        )
        return FujiFunction(decl, env, self)

    def _eval_AwaitExpression(self, n: AwaitExpression, env: Environment):
        val = self._eval(n.expr, env)
        if inspect.isawaitable(val):
            return asyncio.run(val)
        return val

    def _eval_ResultPropagate(self, n: ResultPropagate, env: Environment):
        val = self._eval(n.expr, env)
        if isinstance(val, FujiErr):
            raise ResultPropagateSignal(val.value)
        if isinstance(val, FujiOk):
            return val.value
        return val

    def _eval_ReturnStatement(self, n: ReturnStatement, env: Environment):
        # Permite "x ?? return valor" — dispara o retorno da função atual
        value = self._eval(n.value, env) if n.value else NULL
        raise ReturnSignal(value)

    # ── Pattern matching ────────────────────────────────────────────────────────

    def _match_pattern(self, pattern, subject, env: Environment,
                        bindings: Environment) -> bool:
        """Tenta casar *pattern* contra *subject*.

        As variáveis capturadas são escritas em *bindings* (Environment
        compartilhado).  *env* é o ambiente de onde avaliar expressões
        literais no padrão.  Retorna True se houve casamento.
        """
        # Or-pattern: lista de sub-padrões
        if isinstance(pattern, list):
            for p in pattern:
                trial = Environment(env)
                if self._match_pattern(p, subject, env, trial):
                    for name, (val, _) in trial._vars.items():
                        bindings.set(name, val)
                    return True
            return False

        # Capture pattern: liga a variável
        if isinstance(pattern, CapturePattern):
            bindings.set(pattern.name, subject)
            return True

        # Wildcard
        if isinstance(pattern, Identifier) and pattern.name == "_":
            return True

        # List destructuring
        if isinstance(pattern, ListPattern):
            if not isinstance(subject, list):
                return False
            if pattern.rest is not None:
                if len(pattern.elements) > len(subject):
                    return False
                for pat_elem, subj_val in zip(pattern.elements, subject):
                    if not self._match_pattern(pat_elem, subj_val, env, bindings):
                        return False
                bindings.set(pattern.rest, subject[len(pattern.elements):])
                return True
            if len(pattern.elements) != len(subject):
                return False
            for pat_elem, subj_val in zip(pattern.elements, subject):
                if not self._match_pattern(pat_elem, subj_val, env, bindings):
                    return False
            return True

        # Tuple destructuring
        if isinstance(pattern, TuplePattern):
            if not isinstance(subject, tuple):
                return False
            if len(pattern.elements) != len(subject):
                return False
            for pat_elem, subj_val in zip(pattern.elements, subject):
                if not self._match_pattern(pat_elem, subj_val, env, bindings):
                    return False
            return True

        # Padrão por expressão (literal, Ok(..), etc.)
        pat_val = self._eval(pattern, env)
        return self._fuji_eq(subject, pat_val)

    # ── Utilitários ───────────────────────────────────────────────────────────

    def _truthy(self, v) -> bool:
        if isinstance(v, bool):
            return v
        if isinstance(v, FujiNull):
            return False
        if isinstance(v, (int, float)):
            return v != 0
        if isinstance(v, (str, list)):
            return len(v) > 0
        # NumPy bool_ (np.bool_) — não herda de Python bool
        if hasattr(v, "dtype") and str(v.dtype) in ("bool", "bool8"):
            return bool(v)
        # NumPy numeric scalar — não herda de Python int/float
        if hasattr(v, "dtype") and "int" in str(v.dtype):
            return int(v) != 0
        if hasattr(v, "dtype") and "float" in str(v.dtype):
            return float(v) != 0.0
        return True

    def _fuji_eq(self, a, b) -> bool:
        if isinstance(a, FujiNull) and isinstance(b, FujiNull): return True
        if isinstance(a, FujiNull) or isinstance(b, FujiNull):  return False
        return bool(a == b)

    def _internal_error(self, e: Exception) -> RuntimeError:
        return RuntimeError(
            f"\n╔══ ERRO INTERNO FUJI ════════════════════\n"
            f"║  Ocorreu um erro inesperado no interpretador.\n"
            f"║  {type(e).__name__}: {e}\n"
            f"║  Dica: reporte este caso em https://github.com/NovaDev27/fuji/issues\n"
            f"╚═══════════════════════════════════════════"
        )


# ── Test helper ───────────────────────────────────────────────────────────────

class _Expectation:
    def __init__(self, value):
        self.value = value

    def ser(self, expected):
        if self.value != expected:
            raise AssertionError(
                f"esperava {expected!r}, mas obteve {self.value!r}"
            )
        return self
