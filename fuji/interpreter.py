"""
fuji/interpreter.py — Interpretador da linguagem Fuji
Fase 3: executa a AST diretamente (tree-walk interpreter).
"""

import difflib
import inspect
import operator
import types
import re
import sys
import threading
from collections.abc import Mapping
from pathlib import Path
from .idiomas import t as _t
from .idiomas import nomes as _nomes
from . import dicas as _dicas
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
    def __repr__(self): return f"Ok({mostrar_dentro(self.value)})"
    @property
    def valor(self): return self.value      # nome em português; .value continua valendo
    def __eq__(self, other):
        if not isinstance(other, FujiOk): return False
        return self.value == other.value

class FujiErr:
    __slots__ = ("value",)
    def __init__(self, value): self.value = value
    def __repr__(self): return f"Err({mostrar_dentro(self.value)})"
    @property
    def valor(self): return self.value      # nome em português; .value continua valendo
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
    def __repr__(self):
        nome = self.decl.name
        return _t("<fn anônima>") if not nome or nome.startswith("<") else f"<fn {nome}>"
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
        parts = ", ".join(f"{k}: {mostrar_dentro(v)}" for k, v in self.attrs.items())
        return f"{self.type_name} {{ {parts} }}"

class FujiModule:
    def __init__(self, name: str, members: dict | None = None, py_module=None):
        self.name      = name
        self.members   = {} if members is None else members
        self.py_module = py_module
    def __repr__(self): return f"<module {self.name}>"

NULL = FujiNull()


# ── Como a Fuji mostra e nomeia valores (sem nada de Python aparecendo) ──────

_VISOES_DE_DICT = (type({}.keys()), type({}.values()), type({}.items()))


def nome_do_tipo(v) -> str:
    """O nome que a Fuji usa pro tipo de um valor (é o que type() devolve)."""
    if v is None or isinstance(v, FujiNull): return "null"
    if isinstance(v, bool):        return "bool"
    if isinstance(v, int):         return "int"
    if isinstance(v, float):       return "float"
    if isinstance(v, str):         return "str"
    if isinstance(v, list):        return "List"
    if isinstance(v, dict):        return "Dict"
    if isinstance(v, tuple):       return "Tuple"
    if isinstance(v, _VISOES_DE_DICT): return "List"
    if isinstance(v, slice):       return _t("Fatia")
    if isinstance(v, FujiOk):      return "Ok"
    if isinstance(v, FujiErr):     return "Err"
    if isinstance(v, FujiInstance):return v.type_name
    if isinstance(v, (FujiType, type)): return "type"
    if isinstance(v, FujiModule) or type(v).__name__ == "module": return "module"
    if isinstance(v, FujiFunction) or inspect.isroutine(v): return "fn"
    nome = type(v).__name__        # objetos dos módulos: Medida, Robo, Arena...
    return _NOMES_INTERNOS.get(nome) or _t(nome.lstrip("_") or "valor")


def _piso_sem_ruido(q: float) -> int:
    """floor que não cai no ruído do float: 0.3 / 0.1 = 2.9999999999999996 → 3."""
    from .stdlib.unidades import _piso_sem_ruido as piso
    return piso(q)


_OPS_DE_NUMERO = {"+", "-", "*", "/", "%", "div", "<", ">", "<=", ">="}

# Caminho rápido: int/float dos dois lados (bool fica de fora: type(True) é bool).
# "/" e "%" não entram: precisam da mensagem de divisão por zero.
_OPS_RAPIDOS = {
    "+": operator.add, "-": operator.sub, "*": operator.mul,
    "<": operator.lt, ">": operator.gt, "<=": operator.le, ">=": operator.ge,
    "==": operator.eq, "!=": operator.ne,
}
_TIPOS_FUJI = {"int", "float", "bool", "null", "Dict", "Ok", "Err", "fn", _t("Fatia")}

_NOMES_INTERNOS = {"_Expectation": _t("Expectativa"), "FujiNull": "null"}


def _float_fuji(x: float) -> str:
    r = float.__repr__(x)          # repr() do numpy 2 daria "np.float64(1.5)"
    if r in ("inf", "-inf", "nan"):
        return {"inf": _t("infinito"), "-inf": _t("-infinito"), "nan": _t("não é número")}[r]
    if "e" in r:                   # 1e-05 -> 1e-5, 1e+20 -> 1e20
        mantissa, exp = r.split("e")
        r = f"{mantissa}e{int(exp)}"
    return r


_MOSTRANDO = threading.local()       # o que está sendo mostrado agora: g.push(g) não vira laço sem fim


def mostrar(v) -> str:
    """Texto que print() mostra."""
    if not isinstance(v, (list, dict, tuple, FujiOk, FujiErr, FujiInstance)):
        return _mostrar(v)
    abertos = _MOSTRANDO.__dict__.setdefault("ids", set())
    if id(v) in abertos:
        return "{...}" if isinstance(v, dict) else "[...]" if isinstance(v, list) else "..."
    abertos.add(id(v))
    try:
        return _mostrar(v)
    finally:
        abertos.discard(id(v))


def _mostrar(v) -> str:
    if v is None or isinstance(v, FujiNull): return "null"
    if isinstance(v, bool):  return "true" if v else "false"
    if isinstance(v, float): return _float_fuji(v)
    if isinstance(v, tuple):
        if len(v) == 1: return "(" + mostrar_dentro(v[0]) + ",)"
        return "(" + ", ".join(mostrar_dentro(x) for x in v) + ")"
    if isinstance(v, dict):
        return "{" + ", ".join(mostrar_dentro(k) + ": " + mostrar_dentro(x) for k, x in v.items()) + "}"
    if isinstance(v, (list,) + _VISOES_DE_DICT):
        return "[" + ", ".join(mostrar_dentro(x) for x in v) + "]"
    if isinstance(v, slice):
        partes = ["" if x is None else mostrar(x) for x in (v.start, v.stop, v.step)]
        return _t("fatia(") + ":".join(partes if v.step is not None else partes[:2]) + ")"
    if isinstance(v, (str, int)):
        return str(v)
    if isinstance(v, (FujiOk, FujiErr, FujiInstance, FujiFunction, FujiType, FujiModule)):
        return repr(v)
    if type(v).__name__ == "module":
        return f"<module {v.__name__.split('.')[-1]}>"
    if inspect.isroutine(v):
        nome = getattr(v, "__name__", "") or "fn"
        return f"<fn {_t("anônima") if nome == '<lambda>' else nome}>"
    return str(v)


def mostrar_dentro(v) -> str:
    """Como um valor aparece dentro de outro (Ok, Err, campos): texto ganha aspas."""
    if isinstance(v, str):
        return '"' + (v.replace("\\", "\\\\").replace('"', '\\"')
                       .replace("\n", "\\n").replace("\t", "\\t").replace("\r", "\\r")) + '"'
    return mostrar(v)


def _erro_fuji(titulo: str, *linhas: str) -> RuntimeError:
    corpo = "\n".join(f"║  {l}" for l in linhas)
    return RuntimeError(
        _t("\n"
           "╔══ ERRO FUJI — {0} ═══════════════════\n"
           "{1}\n"
           "╚═══════════════════════════════════════════", titulo, corpo)
    )


class _TextoDoErro(str):
    """O `e` do catch: a frase do erro, sem a moldura.

    É um texto como outro qualquer (dá pra juntar, medir, procurar). Antes
    vinha a caixa inteira, e print("erro: {e}") desenhava um quadro no meio da
    tela. A caixa continua em e.completo.
    """
    completo = ""


def _texto_do_erro(e: Exception) -> str:
    caixa = str(e).strip("\n")
    linhas = caixa.split("\n")
    if not linhas[0].startswith("╔"):
        frase = caixa
    else:
        meio = []
        for linha in linhas[1:]:
            t = linha.removeprefix("║").strip()
            if linha.startswith("╚") or t.startswith((_t("Dica:"), _t("Linha "), _t("Exemplo:"))):
                break
            meio.append(t)
        frase = " ".join(meio) or caixa
    texto = _TextoDoErro(frase)
    texto.completo = caixa
    return texto


def _erro_nome_indefinido(name: str, env: "Environment", chamada: bool = False) -> RuntimeError:
    # Quem está começando erra o nome (Print, velocidde) ou esquece as aspas
    # do texto (print(Ola)). A dica tenta adivinhar qual dos dois foi.
    from .stdlib.unidades import _UNIDADES
    nomes: set[str] = set()
    e = env
    while e is not None:
        nomes.update(e._vars)
        e = e.parent
    mesmo = sorted(n for n in nomes if n.lower() == name.lower())
    if mesmo:
        dica = (_t("Dica: você quis dizer '{0}'? A Fuji diferencia maiúscula de minúscula.", mesmo[0]),)
    else:
        parecido = difflib.get_close_matches(name, sorted(nomes), n=1, cutoff=0.75)
        conhecido = _dicas.do_nome(name)
        if conhecido:
            dica = conhecido
        elif parecido:
            dica = (_t("Dica: você quis dizer '{0}'?", parecido[0]),)
        elif chamada:
            dica = (_t("Dica: se a função é sua, crie antes com  fn {0}(...) { ... }", name),
                    _t("      Se vem de uma biblioteca, confira o import no começo do arquivo."))
        elif name in _UNIDADES:
            # 50 N/m (constante de mola): o N cola no 50, e o m sobra sozinho.
            dica = (_t("Dica: se é a unidade {0}, ela só vem depois de um número:  50 N / (1 {1})",
                       name, name),
                    _t("      Se é uma variável, crie antes com  let {0} = ...", name))
        else:
            dica = (_t('Dica: se é texto, ponha entre aspas: "{0}".', name),
                    _t("      Se é uma variável, crie antes com  let {0} = ...", name))
    return _erro_fuji("Runtime", _t("'{0}' não existe aqui: nenhuma variável ou função tem esse "
                                    "nome.", name), *dica)


def _com_linha(e: RuntimeError) -> RuntimeError:
    """Põe a linha do programa na caixa de um erro de execução que não tem."""
    msg = str(e)
    linha = getattr(e, "linha_fuji", 0)
    partes = msg.rstrip().rsplit("\n", 1)
    if not linha or _t("Linha ") in msg or len(partes) < 2 or not partes[1].startswith("╚"):
        return e
    onde = _t("Linha {0}", linha)
    if getattr(linha, "arquivo", None):
        onde += _t(" de {0}", linha.arquivo)
    novo = RuntimeError(f"{partes[0]}\n║  {onde}\n╚═══════════════════════════════════════════")
    novo.linha_fuji = linha
    return novo


class _LinhaDe(int):
    """Número de linha que sabe de qual arquivo importado ela é."""

    def __new__(cls, linha, arquivo):
        novo = super().__new__(cls, linha)
        novo.arquivo = arquivo
        return novo


class _MembrosDoArquivo(Mapping):
    """O que um arquivo .fj importado oferece, sempre com o valor de agora."""

    def __init__(self, env, embutidos):
        self._env, self._embutidos = env, embutidos

    def __getitem__(self, nome):
        valor = self._env._vars[nome]
        if self._embutidos.get(nome) is valor:      # print, len...: não são do arquivo
            raise KeyError(nome)
        return valor[0]

    def __iter__(self):
        return (n for n, v in self._env._vars.items() if self._embutidos.get(n) is not v)

    def __len__(self):
        return sum(1 for _ in self)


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

    def get(self, name: str, chamada: bool = False) -> object:
        if name in self._vars:
            return self._vars[name][0]
        if self.parent:
            return self.parent.get(name, chamada)
        raise _erro_nome_indefinido(name, self, chamada)

    def set(self, name: str, value: object, mutable: bool = True):
        self._vars[name] = (value, mutable)

    def assign(self, name: str, value: object):
        if name in self._vars:
            _, mutable = self._vars[name]
            if not mutable:
                raise RuntimeError(
                    _t("\n"
                       "╔══ ERRO FUJI — Runtime ════════════════════\n"
                       "║  Variável '{0}' é imutável (declarada com 'let imut').\n"
                       "║  Dica: remova 'imut' da declaração se quiser modificar.\n"
                       "╚═══════════════════════════════════════════", name)
                )
            self._vars[name] = (value, mutable)
        elif self.parent:
            self.parent.assign(name, value)
        else:
            raise RuntimeError(
                _t("\n"
                   "╔══ ERRO FUJI — Runtime ════════════════════\n"
                   "║  Variável '{0}' não definida para atribuição.\n"
                   "║  Dica: declare com 'let {1} = ...' antes de modificar.\n"
                   "╚═══════════════════════════════════════════", name, name)
            )


# ── Escopo só quando precisa ─────────────────────────────────────────────────

# Instruções que não criam nome nenhum no bloco onde estão. Um bloco feito só
# delas pode rodar no escopo de fora: não há o que esconder nem o que vazar.
_SEM_DECLARACAO = frozenset((ExprStatement, IfStatement, WhileStatement, ForStatement,
                             LoopStatement, ReturnStatement, BreakStatement,
                             ContinueStatement))


def _bloco_precisa_de_escopo(block) -> bool:
    precisa = block.__dict__.get("_precisa_escopo")
    if precisa is None:
        precisa = not all(type(s) in _SEM_DECLARACAO for s in block.stmts)
        block._precisa_escopo = precisa
    return precisa


def _tem_funcao_dentro(node) -> bool:
    """True se há lambda ou fn em qualquer lugar dentro do nó (elas guardam o escopo)."""
    if isinstance(node, (LambdaExpression, FnDeclaration)):
        return True
    if isinstance(node, list):
        return any(_tem_funcao_dentro(x) for x in node)
    campos = getattr(node, "__dataclass_fields__", None)
    if not campos:
        return False
    return any(_tem_funcao_dentro(getattr(node, c)) for c in campos)


def _for_reaproveita_escopo(node) -> bool:
    pode = node.__dict__.get("_reaproveita")
    if pode is None:
        pode = not _bloco_precisa_de_escopo(node.body) and not _tem_funcao_dentro(node.body)
        node._reaproveita = pode
    return pode


# ── Interpretador ─────────────────────────────────────────────────────────────

def _tabela_de_despacho(interp, prefixo: str) -> dict:
    """tipo do nó → método que roda esse nó, já pronta para todo nó da AST.

    dict comum de propósito: buscar numa subclasse de dict custa ~1,8× mais.
    Nó sem método ganha uma função que dá o mesmo erro de antes."""
    from . import ast as _ast
    tabela = {}
    for nome in dir(_ast):
        cls = getattr(_ast, nome)
        if not (isinstance(cls, type) and getattr(cls, "__dataclass_fields__", None)):
            continue
        handler = getattr(interp, prefixo + cls.__name__, None)
        if handler is None:
            handler = _sem_metodo(prefixo, cls.__name__)
        tabela[cls] = handler
    return tabela


def _sem_metodo(prefixo: str, nome: str):
    def falta(node, env):
        if prefixo == "_exec_":
            raise NotImplementedError(_t("Nó não suportado: {0}", nome))
        raise _erro_fuji("Runtime", _t("A Fuji ainda não sabe avaliar essa expressão ({0}).", nome))
    return falta


_LIMITE_RECURSAO = 50_000          # ~5 mil chamadas Fuji aninhadas


class Interpreter:
    def __init__(self, output: FujiOutput | None = None, check_types: bool = False, pasta=None):
        if sys.getrecursionlimit() < _LIMITE_RECURSAO:
            sys.setrecursionlimit(_LIMITE_RECURSAO)
        self.globals = Environment()
        self._output = output or FujiOutput()
        self._setup_builtins()
        self._embutidos = dict(self.globals._vars)
        self._pastas = [Path(pasta) if pasta is not None else Path.cwd()]   # a do arquivo que está rodando
        self._arquivos: dict = {}                   # caminho → módulo (null enquanto carrega)
        self.test_results: list[bool] = []
        self._ex = _tabela_de_despacho(self, "_exec_")
        self._ev = _tabela_de_despacho(self, "_eval_")
        self._check_types = check_types
        self._fuji_type_names: set[str] = set()

    def _setup_builtins(self):
        env = self.globals
        env.set("print",   lambda *a: self._output.print(*[self._to_str(x) for x in a]) or NULL)
        env.set("println", lambda *a: self._output.print(*[self._to_str(x) for x in a]) or NULL)
        env.set("input",   lambda p="": input(p))
        env.set("len",     _len_fuji)
        env.set("range",   _range_fuji)
        env.set("int",     _int_fuji)
        env.set("float",   _float_conv_fuji)
        env.set("str",     lambda x: self._to_str(x))
        env.set("bool",    lambda x: self._truthy(x))      # mesma regra do if: null é false
        env.set("type",    nome_do_tipo)
        env.set("Ok",      lambda v: FujiOk(v))
        env.set("Err",     lambda v: FujiErr(v))
        env.set("slice",   _fatia_fuji)
        env.set("tup",     lambda *a: tuple(a))
        env.set("dict",    lambda *a: dict(a))
        # test helpers
        env.set("expect",  lambda v: _Expectation(v))
        env.set("esperar", lambda v: _Expectation(v))      # o mesmo, em português
        for nome, valor in env._vars.items():   # print(len) mostra <fn len>
            f = valor[0]
            try:
                f._fuji = True
            except (AttributeError, TypeError):
                pass
            if isinstance(f, types.FunctionType) and f.__name__ != nome:
                try:
                    f.__name__ = nome
                except (AttributeError, TypeError):
                    pass

    def _to_str(self, v) -> str:
        return mostrar(v)

    # ── Execução ─────────────────────────────────────────────────────────────

    def run(self, program: Program) -> None:
        if self._check_types:
            from .type_checker import TypeChecker
            errors = TypeChecker().check(program)
            if errors:
                raise RuntimeError(
                    _t("\n"
                       "╔══ ERRO FUJI — Type Checker ═══════════════\n")
                    + "\n".join(f"║  {e}" for e in errors)
                    + "\n╚═══════════════════════════════════════════"
                )
        from .conferir_unidades import conferir as _conferir_unidades
        problema = _conferir_unidades(program)
        if problema is not None:
            e = _erro_fuji(_t("Unidades"), *problema.linhas,
                           _t("(A Fuji achou isso antes de rodar: nenhuma linha do programa rodou.)"))
            e.linha_fuji = problema.linha
            raise _com_linha(e) from None
        try:
            for stmt in program.body:
                self._exec(stmt, self.globals)
        except (ReturnSignal, BreakSignal, ContinueSignal, ResultPropagateSignal) as s:
            raise self._erro_fora_de_lugar(s) from None
        except RuntimeError as e:
            raise _com_linha(e) from None
        except Exception as e:
            raise self._internal_error(e)

    @staticmethod
    def _erro_fora_de_lugar(s) -> RuntimeError:
        """break, return ou ? que chegou ao topo do programa sem ninguém pegar."""
        if isinstance(s, ReturnSignal):
            e = _erro_fuji("Runtime", _t("'return' fora de uma função."),
                           _t("Dica: return só vale dentro de fn nome() { ... }. Pra mostrar um "
                              "valor, use print."))
        elif isinstance(s, ResultPropagateSignal):
            e = _erro_fuji("Runtime", _t("O ? encontrou um Err e não tinha pra quem devolver: "
                                         "Err({0})", mostrar_dentro(s.err)),
                           _t("Dica: fora de função, use match com Ok(v) e Err(e)."))
        else:
            palavra = "break" if isinstance(s, BreakSignal) else "continue"
            e = _erro_fuji("Runtime", _t("'{0}' fora de um laço.", palavra),
                           _t("Dica: {0} só vale dentro de for, while ou loop.", palavra))
        e.linha_fuji = getattr(s, "linha", 0)
        return _com_linha(e)

    def _exec(self, node, env: Environment) -> object:
        try:
            return self._ex[type(node)](node, env)
        except RuntimeError as e:
            # A instrução mais de dentro marca a linha; as de fora não mexem.
            if not getattr(e, "linha_fuji", 0) and getattr(node, "line", 0):
                e.linha_fuji = node.line
            raise

    def _exec_Program(self, node: Program, env: Environment):
        for stmt in node.body:
            self._exec(stmt, env)

    def _exec_ExprStatement(self, node: ExprStatement, env: Environment):
        e = node.expr
        return self._ev[type(e)](e, env)

    def _exec_LetStatement(self, node: LetStatement, env: Environment):
        v = node.value
        env._vars[node.name] = (self._ev[type(v)](v, env), node.mutable)

    def _exec_FnDeclaration(self, node: FnDeclaration, env: Environment):
        value: Any = FujiFunction(node, env, self)
        # Aplica decorators de baixo para cima
        for decorator_expr in reversed(node.decorators):
            decorator = self._eval(decorator_expr, env)
            if not callable(decorator):
                raise RuntimeError(
                    _t("\n"
                       "╔══ ERRO FUJI — Runtime ════════════════════\n"
                       "║  Decorador '{0}' não é uma função chamável.\n"
                       "║  Dica: decoradores precisam ser funções que recebem a função original.\n"
                       "╚═══════════════════════════════════════════", decorator)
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
                _t("\n"
                   "╔══ ERRO FUJI — Runtime ════════════════════\n"
                   "║  Classe base '{0}' não encontrada: {1}\n"
                   "║  Dica: verifique se o caminho do extends está correto.\n"
                   "╚═══════════════════════════════════════════", '.'.join(node.base_path), e)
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
        c = node.condition
        cond = self._ev[type(c)](c, env)
        if self._truthy(cond):
            b = node.then_branch
            return self._exec_block(b, Environment(env) if _bloco_precisa_de_escopo(b) else env)
        elif node.else_branch:
            b = node.else_branch
            if isinstance(b, IfStatement):
                return self._exec(b, env)
            return self._exec_block(b, Environment(env) if _bloco_precisa_de_escopo(b) else env)

    def _exec_ForStatement(self, node: ForStatement, env: Environment):
        iterable = self._eval(node.iterable, env)
        if not hasattr(iterable, "__iter__"):
            if isinstance(iterable, (FujiOk, FujiErr)):
                dica = _t("Dica: abra o resultado antes: match r { Ok(lista) -> ...  Err(e) -> print(e) }")
            elif isinstance(iterable, int) and not isinstance(iterable, bool):
                dica = _t("Dica: pra repetir {0} vezes, use for i in range({1}) { ... }",
                          iterable, iterable)
            else:
                dica = _t("Dica: use uma lista, um texto, um dicionário ou range no for.")
            raise _erro_fuji("Runtime", _t("O for passa por uma lista, mas veio {0} ({1}): não é "
                                           "iterável.", nome_do_tipo(iterable), mostrar_dentro(iterable)), dica)
        nomes = node.variables
        if isinstance(iterable, dict):           # for chave, valor in dicionario
            # list(): o corpo do for pode pôr e tirar chaves do próprio dicionário
            iterable = list(iterable.items() if nomes else iterable)
        reaproveita = _for_reaproveita_escopo(node)
        if reaproveita:
            body_env = Environment(env)       # um só para o laço todo: o corpo não guarda escopo
        for item in iterable:
            try:
                if not reaproveita:
                    body_env = Environment(env)
                if nomes:
                    for nome, valor in zip(nomes, self._desempacotar(item, nomes)):
                        body_env.set(nome, valor)
                else:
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

    def _desempacotar(self, item, nomes):
        """for a, b in ...: cada item precisa ter exatamente len(nomes) partes."""
        if isinstance(item, (tuple, list)) and len(item) == len(nomes):
            return item
        juntos = ", ".join(nomes)
        if isinstance(item, (tuple, list)):
            raise _erro_fuji(
                "Runtime",
                _t("'for {0} in ...' pede {1} partes em cada item, mas veio um item com {2}: {3}.",
                   juntos, len(nomes), len(item), mostrar_dentro(item)),
                _t("Dica: confira quantos nomes você pôs antes do 'in'."))
        raise _erro_fuji(
            "Runtime",
            _t("'for {0} in ...' precisa de pares, mas o item é {1} ({2}).",
               juntos, nome_do_tipo(item), mostrar_dentro(item)),
            _t("Dica: com dicionário, 'for chave, valor in d' já funciona. Pra pegar a posição de "
               "uma lista, use 'for i in range(len(lista))'."))

    def _exec_WhileStatement(self, node: WhileStatement, env: Environment):
        c = node.condition
        ev = self._ev
        corpo = node.body
        novo = _bloco_precisa_de_escopo(corpo)
        while self._truthy(ev[type(c)](c, env)):
            try:
                self._exec_block(corpo, Environment(env) if novo else env)
            except BreakSignal as e:
                if e.label and e.label != node.label:
                    raise
                break
            except ContinueSignal as e:
                if e.label and e.label != node.label:
                    raise
                continue

    def _exec_LoopStatement(self, node: LoopStatement, env: Environment):
        corpo = node.body
        novo = _bloco_precisa_de_escopo(corpo)
        while True:
            try:
                self._exec_block(corpo, Environment(env) if novo else env)
            except BreakSignal as e:
                if e.label and e.label != node.label:
                    raise
                break
            except ContinueSignal as e:
                if e.label and e.label != node.label:
                    raise
                continue

    def _exec_BreakStatement(self, node: BreakStatement, env: Environment):
        sinal = BreakSignal(label=node.label)
        sinal.linha = node.line
        raise sinal

    def _exec_ContinueStatement(self, node: ContinueStatement, env: Environment):
        sinal = ContinueSignal(label=node.label)
        sinal.linha = node.line
        raise sinal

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
        if isinstance(path, str):
            env.set(node.alias, self._importar_arquivo(path))
            return

        # ── stdlib nativa (fuji.xxx) ────────────────────────────────────────
        if len(path) >= 2 and path[0] == "fuji":
            mod_name = ".".join(path[1:])
            try:
                mod = __import__(f"fuji.stdlib.{_nomes.modulo(mod_name)}", fromlist=["MODULE"])
                members = dict(mod.MODULE)
            except (ImportError, AttributeError):
                raise RuntimeError(
                    _t("\n"
                       "╔══ ERRO FUJI — Runtime ════════════════════\n"
                       "║  Módulo '{0}' não encontrado.\n"
                       "║  {1}\n"
                       "╚═══════════════════════════════════════════",
                       '.'.join(path), _dicas.do_modulo(mod_name))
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

    def _importar_arquivo(self, nome: str) -> FujiModule:
        """import "motor.fj" as motor: roda o arquivo uma vez, sem os testes dele.

        O caminho conta a partir da pasta de quem importa."""
        from .conferir_unidades import conferir as _conferir_unidades
        from .fonte import ler_fonte
        from .lexer import Lexer, LexerError
        from .parser import ParseError, Parser
        if not nome.endswith(".fj"):
            raise _erro_fuji("Import", _t('"{0}" não é um arquivo .fj.', nome),
                             _t("Módulo da Fuji ou do Python vai sem aspas: import fuji.math"))
        caminho = (self._pastas[-1] / nome).resolve()
        if caminho in self._arquivos:
            if self._arquivos[caminho] is None:
                raise _erro_fuji("Import", _t('"{0}" já está sendo importado: um arquivo importa o '
                                              "outro em círculo.", nome),
                                 _t("Dica: ponha o que os dois usam num terceiro arquivo."))
            return self._arquivos[caminho]
        try:
            fonte = ler_fonte(caminho)
        except OSError:
            raise _erro_fuji("Import", _t('Não achei o arquivo "{0}".', nome), _t("Procurei em: {0}",
                                                                            caminho.parent)) from None
        try:
            tokens = Lexer(fonte).tokenize()
            for t in tokens:
                t.line = _LinhaDe(t.line, nome)
            programa = Parser(tokens).parse()
        except (LexerError, ParseError) as e:
            linhas = [l.strip("║ ") for l in str(e).splitlines() if l.startswith("║")]
            raise _erro_fuji("Import", _t('O arquivo "{0}" tem um erro:', nome), *linhas) from None
        problema = _conferir_unidades(programa)
        if problema is not None:
            raise _erro_fuji(_t("Unidades"), *problema.linhas, _t("Linha {0} de {1}", problema.linha, nome))
        env = Environment()
        env._vars.update(self._embutidos)
        self._arquivos[caminho] = None
        self._pastas.append(caminho.parent)
        try:
            for stmt in programa.body:
                if not isinstance(stmt, TestBlock):
                    self._exec(stmt, env)
        except BaseException:
            del self._arquivos[caminho]
            raise
        finally:
            self._pastas.pop()
        modulo = FujiModule(caminho.stem, _MembrosDoArquivo(env, self._embutidos))
        self._arquivos[caminho] = modulo
        return modulo

    def _exec_TestBlock(self, node: TestBlock, env: Environment):
        self._output.write(_t("  teste '{0}' ... ", node.name))
        try:
            self._exec_block(node.body, Environment(env))
            self._output.write_line("OK")
            self.test_results.append(True)
        except (AssertionError, RuntimeError, ReturnSignal) as e:
            self._output.write_line(_t("FALHOU\n    {0}", e))
            self.test_results.append(False)

    def _exec_WithStatement(self, node: WithStatement, env: Environment):
        ctx = self._eval(node.expr, env)
        # Obtém __enter__ e __exit__ do objeto Python
        enter = getattr(ctx, "__enter__", None)
        exit_ = getattr(ctx, "__exit__", None)
        if enter is None or exit_ is None:
            raise RuntimeError(
                _t("\n"
                   "╔══ ERRO FUJI — Runtime ════════════════════\n"
                   "║  Objeto '{0}' não suporta 'with' (falta __enter__/__exit__).\n"
                   "║  Dica: use 'with' apenas com objetos que são gerenciadores de contexto.\n"
                   "╚═══════════════════════════════════════════", type(ctx).__name__)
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
            catch_env.set(node.catch_var, _texto_do_erro(e))
            return self._exec_block(node.catch_body, catch_env)

    def _exec_Block(self, node: Block, env: Environment):
        return self._exec_block(node, env)

    def _exec_block(self, block: Block, env: Environment) -> object:
        result = NULL
        ex = self._ex
        for stmt in block.stmts:
            try:
                result = ex[type(stmt)](stmt, env)
            except RuntimeError as e:
                # A instrução mais de dentro marca a linha (igual ao _exec).
                if not getattr(e, "linha_fuji", 0) and getattr(stmt, "line", 0):
                    e.linha_fuji = stmt.line
                raise
            if result is None:
                result = NULL
        return result

    # ── Avaliação de expressões ───────────────────────────────────────────────

    def _eval(self, node, env: Environment) -> object:
        return self._ev[type(node)](node, env)

    def _eval_IntLiteral(self, n: IntLiteral, env): return n.value
    def _eval_FloatLiteral(self, n: FloatLiteral, env): return n.value
    def _eval_UnitLiteral(self, n: UnitLiteral, env):
        if self._eh_variavel_do_usuario(n.unit, env):
            from .stdlib.unidades import nome_da_unidade
            valor = int(n.value) if float(n.value).is_integer() else n.value
            raise RuntimeError(
                _t("\n"
                   "╔══ ERRO FUJI — Unidades ═══════════════════\n"
                   "║  '{0} {1}' é ambíguo: depois de um número, '{2}' é a unidade {3}, mas você "
                   "também tem uma variável chamada '{4}'.\n"
                   "║  Se é uma conta, escreva {5} * {6}\n"
                   "║  Se é a unidade, dê outro nome pra variável (ex.: tempo, massa, altura).\n"
                   "║  Linha {7}\n"
                   "╚═══════════════════════════════════════════",
                   valor, n.unit, n.unit, nome_da_unidade(n.unit), n.unit, valor, n.unit, n.line)
            )
        # `20 s` dentro de um laço: a conta da unidade é feita uma vez só. Cada
        # volta ganha uma Medida nova com os mesmos dados (nada é compartilhado).
        dados = n.__dict__.get("_medida")
        if dados is None:
            from .stdlib.unidades import medida
            m = medida(n.value, n.unit)
            n._medida = (type(m), m._si, m._dim, m._unidade, m._escala, m._desloc)
            return m
        return dados[0](*dados[1:])

    def _eh_variavel_do_usuario(self, nome, env) -> bool:
        while env is not None:
            if nome in env._vars:
                return env._vars[nome] is not self._embutidos.get(nome)
            env = env.parent
        return False
    def _eval_StringLiteral(self, n: StringLiteral, env): return n.value
    def _eval_InterpolatedString(self, n: InterpolatedString, env):
        for p in n.parts:
            # "/produtos/{id}" sem variável id: a dica de sempre ("ponha entre
            # aspas") engana, porque o nome já está dentro do texto.
            if isinstance(p, Identifier) and not self._existe(p.name, env):
                raise _erro_fuji(
                    "Runtime",
                    _t("'{0}' não existe aqui: dentro do texto, {{1}} mostra o valor da variável "
                       "{2}, e ela não foi criada.", p.name, p.name, p.name),
                    _t("Dica: pra escrever {{0}} mesmo (com as chaves), use {{{1}}}.", p.name, p.name),
                    _t("      Se é uma variável, crie antes com  let {0} = ...", p.name))
        return "".join(p if isinstance(p, str) else self._to_str(self._eval(p, env))
                       for p in n.parts)

    @staticmethod
    def _existe(nome, env) -> bool:
        while env is not None:
            if nome in env._vars:
                return True
            env = env.parent
        return False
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
        fatia = _fatia_fuji(start, stop, step)
        if not isinstance(obj, (list, str, tuple)) and nome_do_tipo(obj) in _TIPOS_FUJI:
            raise _erro_fuji(_t("Tipos"), _t("Não dá pra fatiar {0}.", nome_do_tipo(obj)),
                             _t("Dica: fatia ([inicio:fim]) funciona em lista, texto e tupla."))
        if type(obj) in (list, str, tuple):
            return obj[fatia]                    # lista nova, com os mesmos itens
        return py_to_fuji(obj[fatia])

    def _erro_de_operador(self, op, l, r, e):
        if not isinstance(e, TypeError):
            return self._internal_error(e)
        tl, tr = nome_do_tipo(l), nome_do_tipo(r)
        verbo = {"+": _t("somar"), "-": _t("subtrair"), "*": _t("multiplicar"), "/": _t("dividir"),
                 "%": _t("tirar o resto (%) de"), "div": _t("fazer a divisão inteira (div) de"),
                 "<": _t("comparar"), ">": _t("comparar"), "<=": _t("comparar"),
                 ">=": _t("comparar")}.get(op, _t("usar '{0}' com", op))
        linhas = [_t("Não dá pra {0} {1} com {2} (em '{3} {4} {5}').",
                     verbo, tl, tr, mostrar_dentro(l), op, mostrar_dentro(r))]
        if "str" in (tl, tr) and {tl, tr} & {"int", "float"}:
            linhas.append(_t("Dica: se o texto é um número, converta antes: int(texto) ou float(texto)."))
        elif "bool" in (tl, tr):
            linhas.append(_t("Dica: true e false não são números na Fuji. Pra contar, use um if: if "
                             "ok { total = total + 1 }"))
        elif tl == "List" and op == "+":
            linhas.append(_t("Dica: pra pôr um item na lista use lista.append(x), ou junte listas: "
                             "lista + [x]."))
        else:
            linhas.append(_t("Dica: confira os tipos com type(valor) antes da conta."))
        return _erro_fuji(_t("Tipos"), *linhas)

    def _erro_do_in(self, l, r, e):
        if not isinstance(e, TypeError):
            return self._internal_error(e)
        tl, tr = nome_do_tipo(l), nome_do_tipo(r)
        conta = _t("(em '{0} in {1}')", mostrar_dentro(l), mostrar_dentro(r))
        if isinstance(r, str):
            return _erro_fuji(_t("Tipos"), _t("Dentro de um texto só dá pra procurar outro texto, não "
                                          "{0} {1}.", tl, conta),
                              _t("Dica: converta antes, com str(valor) in texto."))
        if isinstance(r, dict):
            return _erro_fuji(_t("Tipos"), _t("{0} não pode ser chave de dicionário {1}.", tl, conta),
                              _t("Dica: 'in' num dicionário procura a chave. Pra procurar um valor, "
                                 "use dicionario.values()."))
        return _erro_fuji(_t("Tipos"), _t("Não dá pra procurar com 'in' dentro de {0} {1}.", tr, conta),
                          _t("Dica: 'in' procura em lista, tupla, texto e nas chaves de um dicionário."))

    def _eval_BinaryOp(self, n: BinaryOp, env: Environment):
        op = n.op
        l = self._eval(n.left,  env)
        if op == "and":
            return self._truthy(l) and self._truthy(self._eval(n.right, env))
        if op == "or":
            return self._truthy(l) or self._truthy(self._eval(n.right, env))
        r = self._eval(n.right, env)
        tl = type(l); tr = type(r)
        if (tl is int or tl is float) and (tr is int or tr is float):
            f = _OPS_RAPIDOS.get(op)
            if f is not None:
                return f(l, r)
        if (op in _OPS_DE_NUMERO and (isinstance(l, bool) or isinstance(r, bool))
                and not (op == "+" and (isinstance(l, str) or isinstance(r, str)))):
            raise self._erro_de_operador(op, l, r, TypeError())
        if op == "+":
            if isinstance(l, str) or isinstance(r, str):
                try:
                    return self._to_str(l) + self._to_str(r)
                except RuntimeError:
                    raise
                except Exception as e:
                    raise self._erro_de_operador(op, l, r, e)
            try:
                return l + r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._erro_de_operador(op, l, r, e)
        if op == "-":
            try:
                return l - r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._erro_de_operador(op, l, r, e)
        if op == "*":
            try:
                return l * r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._erro_de_operador(op, l, r, e)
        if op == "/":
            if isinstance(r, (int, float)) and r == 0:
                raise RuntimeError(
                    _t("\n"
                       "╔══ ERRO FUJI — Runtime ════════════════════\n"
                       "║  Divisão por zero não é permitida.\n"
                       "║  Dica: verifique se o divisor pode ser zero antes de dividir.\n"
                       "╚═══════════════════════════════════════════")
                )
            try:
                return l / r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._erro_de_operador(op, l, r, e)
        if op == "%":
            if isinstance(r, (int, float)) and not isinstance(r, bool) and r == 0:
                raise _erro_fuji("Runtime", _t("Resto da divisão (%) por zero não existe."),
                                 _t("Dica: verifique se o divisor pode ser zero antes da conta."))
            try:
                return l % r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._erro_de_operador(op, l, r, e)
        if op == "div":
            return self._divisao_inteira(l, r)
        if op == "==" or op == "!=":
            try:
                return self._igual_ou_diferente(op, l, r)
            except RuntimeError:
                raise
            except Exception as e:
                raise self._erro_de_operador(op, l, r, e)
        if op == "<":
            try:
                return l < r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._erro_de_operador(op, l, r, e)
        if op == ">":
            try:
                return l > r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._erro_de_operador(op, l, r, e)
        if op == "<=":
            try:
                return l <= r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._erro_de_operador(op, l, r, e)
        if op == ">=":
            try:
                return l >= r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._erro_de_operador(op, l, r, e)
        if op == "and":return self._truthy(l) and self._truthy(r)
        if op == "or": return self._truthy(l) or self._truthy(r)
        if op == "in":
            try:
                return l in r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._erro_do_in(l, r, e)
        raise RuntimeError(
                _t("\n"
                   "╔══ ERRO FUJI — Runtime ════════════════════\n"
                   "║  Operador binário '{0}' não é reconhecido.\n"
                   "║  Dica: use um dos operadores: + - * / % == != < > <= >= and or in\n"
                   "╚═══════════════════════════════════════════", op)
            )

    def _divisao_inteira(self, l, r):
        """7 div 2 == 3: quantas vezes r cabe inteiro em l (arredonda pra baixo)."""
        from .stdlib.unidades import Medida
        if isinstance(l, Medida) or isinstance(r, Medida):
            return l // r
        if not (isinstance(l, (int, float)) and isinstance(r, (int, float))):
            raise self._erro_de_operador("div", l, r, TypeError())
        if r == 0:
            raise _erro_fuji("Runtime", _t("Divisão por zero não é permitida (div por 0)."),
                             _t("Dica: verifique se o divisor pode ser zero antes de dividir."))
        if isinstance(l, int) and isinstance(r, int):
            return l // r
        import math
        q = l / r
        if not math.isfinite(q):
            raise _erro_fuji("Runtime",
                             _t("O resultado de '{0} div {1}' não é um número inteiro: a conta deu "
                                "infinito (ou indefinido).", mostrar_dentro(l), mostrar_dentro(r)),
                             _t("Dica: confira se algum dos números não ficou grande demais (ou é "
                                "infinito)."))
        return _piso_sem_ruido(q)

    def _eval_UnaryOp(self, n: UnaryOp, env: Environment):
        v = self._eval(n.operand, env)
        if n.op == "-":
            try:
                return -v
            except RuntimeError:
                raise
            except TypeError:
                raise _erro_fuji(_t("Tipos"), _t("Não dá pra usar '-' na frente de {0} ({1}).",
                                             nome_do_tipo(v), mostrar_dentro(v)),
                                 _t("Dica: o '-' na frente só funciona com número ou medida."))
            except Exception as e:
                raise self._internal_error(e)
        if n.op == "not": return not self._truthy(v)
        raise RuntimeError(
                _t("\n"
                   "╔══ ERRO FUJI — Runtime ════════════════════\n"
                   "║  Operador unário '{0}' não é reconhecido.\n"
                   "║  Dica: os operadores unários disponíveis são: -  not\n"
                   "╚═══════════════════════════════════════════", n.op)
            )

    def _eval_NullCoalesce(self, n: NullCoalesce, env: Environment):
        left = self._eval(n.left, env)
        if isinstance(left, FujiNull):
            return self._eval(n.right, env)
        return left

    def _eval_CallExpression(self, n: CallExpression, env: Environment):
        if type(n.callee) is Identifier:
            callee = env.get(n.callee.name, chamada=True)
        else:
            callee = self._eval(n.callee, env)
        ev = self._ev
        args   = [ev[type(a)](a, env) for a in n.args]
        kwargs = {}
        for kw in n.kwargs:
            if kw.name in kwargs:                    # f(a = 1, a = 2)
                self._erro_nome_repetido(callee, kw.name)
            kwargs[kw.name] = self._eval(kw.value, env)

        if isinstance(callee, FujiFunction):
            self._conferir_argumentos(callee, args, kwargs)
            if callee.decl.is_async:
                async def _async_call():
                    return self._call_fuji_fn(callee, args, kwargs)
                return _async_call()
            return self._call_fuji_fn(callee, args, kwargs)

        if callable(callee):
            try:
                if getattr(callee, "_fuji", False):
                    return callee(*args, **kwargs)
                if kwargs:
                    if (getattr(callee, "__module__", None) or "").startswith("fuji.stdlib."):
                        kwargs = _nomes.parametros(callee, kwargs)
                    result = py_call(callee, *args, **kwargs)
                else:
                    result = py_call(callee, *args)
            except (ReturnSignal, BreakSignal, ContinueSignal, ResultPropagateSignal):
                raise
            except RuntimeError:
                raise
            except Exception as e:
                raise self._erro_de_chamada(callee, args, e)
            return result

        if isinstance(callee, FujiType):
            return self._call_constructor(callee, args, kwargs)

        raise RuntimeError(
                _t("\n"
                   "╔══ ERRO FUJI — Runtime ════════════════════\n"
                   "║  '{0}' não é uma função ou tipo construtível.\n"
                   "║  Dica: declare uma função com 'fn nome(...)' antes de chamá-la.\n"
                   "╚═══════════════════════════════════════════", callee)
            )

    def _erro_nome_repetido(self, callee, nome: str):
        dica = _t("Dica: passe cada valor uma vez só.")
        if isinstance(callee, FujiType):
            raise self._type_error(
                _t("O campo '{0}' de '{1}' recebeu valor duas vezes.", nome, callee.name), dica)
        if isinstance(callee, FujiFunction):
            d = callee.decl.name
            quem = d if d and not d.startswith("<") else _t("a função")
        else:
            quem = getattr(callee, "__name__", _t("a função"))
        raise _erro_fuji("Runtime", _t("{0} recebeu '{1}' duas vezes pelo nome.", quem, nome), dica)

    def _conferir_argumentos(self, fn: FujiFunction, args: list, kwargs: dict):
        params = fn.decl.params
        if not kwargs and len(args) == len(params):
            return                                   # o caso comum: um valor para cada parâmetro
        obrig = [p for p in params if not p.default]
        n = len(args) + len(kwargs)
        if len(obrig) <= n <= len(params):
            return
        nome = fn.decl.name if fn.decl.name and not fn.decl.name.startswith("<") else _t("a função anônima")
        nomes = ", ".join(p.name for p in params) or _t("nenhum")
        if len(obrig) == len(params):
            espera = _t("{0} valor{1}", len(params), _t("es") if len(params) != 1 else '')
        else:
            espera = _t("de {0} a {1} valores", len(obrig), len(params))
        raise _erro_fuji("Runtime",
                         _t("{0} espera {1} ({2}), mas recebeu {3}.", nome, espera, nomes, n),
                         _t("Dica: confira a chamada: {0}({1})", nome, nomes))

    def _erro_de_chamada(self, callee, args, e):
        nome = getattr(callee, "__name__", "") or _t("a função")
        if isinstance(e, TypeError):
            texto = str(e)
            if re.search(r"argument|positional|takes|missing|given|unexpected keyword", texto):
                try:
                    params = [_nomes.parametro_no_idioma(p.name) for p in inspect.signature(callee).parameters.values()
                              if p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD)]
                    dica = _t("Jeito certo: {0}({1})", nome, ', '.join(params))
                except (TypeError, ValueError):
                    dica = _t("Confira quantos valores essa função recebe.")
                return _erro_fuji("Runtime",
                                  _t("{0}() não aceita esses argumentos (recebeu {1}).", nome, len(args)), dica)
            tipos = ", ".join(nome_do_tipo(a) for a in args) or _t("nada")
            return _erro_fuji(_t("Tipos"), _t("{0}() não funciona com o que recebeu ({1}).", nome, tipos),
                              _t("Dica: confira o tipo de cada valor com type(valor)."))
        if isinstance(e, ValueError) and "math domain error" in str(e):
            valores = ", ".join(mostrar_dentro(a) for a in args)
            return _erro_fuji(_t("Conta"), _t("{0}({1}) não existe nos números reais.", nome, valores),
                              _t("Ex.: raiz de número negativo, log de zero ou de negativo."))
        dono = getattr(getattr(callee, "__wrapped__", callee), "__self__", None)
        if (isinstance(e, ValueError) and isinstance(dono, (str, list, tuple)) and args
                and nome in ("index", "rindex", "remove")):
            onde = _t("nesse texto") if isinstance(dono, str) else _t("nessa lista") if isinstance(dono, list) else _t("nessa tupla")
            return _erro_fuji("Runtime", _t("{0}() não achou {1} {2}.", nome, mostrar_dentro(args[0]), onde),
                              _t("Dica: confira antes com in: if x in y { ... }"))
        if isinstance(e, ValueError) and str(e) == "empty separator":
            return _erro_fuji("Runtime", _t('{0}() não funciona com separador vazio ("").', nome),
                              _t("Dica: pra passar letra por letra, use for letra in texto { ... }"))
        if isinstance(e, LookupError) and str(e).startswith("unknown encoding"):
            return _erro_fuji("Runtime", _t("{0}() não conhece a codificação {1}.",
                                            nome, mostrar_dentro(args[0])),
                              _t('Dica: quase sempre é "utf-8".'))
        if isinstance(e, OverflowError):
            return _erro_fuji(_t("Conta"), _t("O resultado de {0}() ficou grande demais pra caber num "
                                          "número.", nome))
        if isinstance(e, ZeroDivisionError):
            return _erro_fuji(_t("Conta"), _t("{0}() acabou dividindo por zero.", nome))
        modulo = getattr(callee, "__module__", None) or type(dono).__module__
        if isinstance(modulo, str) and modulo.split(".")[0] not in ("fuji", "builtins"):
            detalhe = [l.strip() for l in str(e).strip().split("\n")[:3]]
            return _erro_fuji(_t("Biblioteca Python"),
                              _t("{0}() da biblioteca {1} parou com erro:", nome, modulo.split('.')[0]),
                              f"{type(e).__name__}: {detalhe[0]}", *detalhe[1:],
                              _t("Dica: confira o que você passou pra ela. Pra tratar o erro, use "
                                 "try { ... } catch e { ... }"))
        return self._internal_error(e)

    def _call_fuji_fn(self, fn: FujiFunction, args: list, kwargs: dict | None = None) -> object:
        params = fn.decl.params
        if not kwargs and len(args) == len(params):
            # Caminho rápido: um valor para cada parâmetro, sem nome e sem default.
            fn_env = Environment(fn.closure)
            fn_env._vars = {p.name: (a, True) for p, a in zip(params, args)}
            return self._rodar_corpo(fn, fn_env)
        fn_env = Environment(fn.closure)
        definidos = set()
        for param, arg in zip(params, args):
            fn_env.set(param.name, arg)
            definidos.add(param.name)
        if kwargs:                                   # f(n = "fuji")
            nome_fn = fn.decl.name if fn.decl.name and not fn.decl.name.startswith("<") else _t("a função")
            nomes = [p.name for p in params]
            for nome, valor in kwargs.items():
                if nome not in nomes:
                    raise _erro_fuji("Runtime", _t("{0} não tem parâmetro chamado '{1}'.", nome_fn, nome),
                                     _t("Parâmetros dela: {0}", ', '.join(nomes) or _t("nenhum")))
                if nome in definidos:
                    raise _erro_fuji("Runtime", _t("{0} recebeu '{1}' duas vezes (pela posição e pelo "
                                                   "nome).", nome_fn, nome))
                fn_env.set(nome, valor)
                definidos.add(nome)
        # defaults
        na = len(args)
        if na < len(params):
            for i in range(na, len(params)):
                p = params[i]
                if p.name in definidos:
                    continue
                if not p.default:
                    nome_fn = fn.decl.name if fn.decl.name and not fn.decl.name.startswith("<") else _t("a função")
                    raise _erro_fuji("Runtime", _t("{0} precisa do valor de '{1}'.", nome_fn, p.name),
                                     _t("Dica: passe pela posição ou pelo nome: {0} = ...", p.name))
                if p.default:
                    try:
                        default_val = self._eval(p.default, fn.closure)
                    except Exception as e:
                        raise self._internal_error(e)
                    fn_env.set(p.name, default_val)
        return self._rodar_corpo(fn, fn_env)

    def _rodar_corpo(self, fn: FujiFunction, fn_env: Environment) -> object:
        body = fn.decl.body
        try:
            if type(body) is Block:
                # Igual ao _exec_block, mas o return do nível de cima da função
                # devolve direto, sem exceção (o return de dentro de um if ainda
                # usa o ReturnSignal).
                ex = self._ex
                for stmt in body.stmts:
                    try:
                        if type(stmt) is ReturnStatement:
                            v = stmt.value
                            return self._eval(v, fn_env) if v else NULL
                        ex[type(stmt)](stmt, fn_env)
                    except RuntimeError as e:
                        if not getattr(e, "linha_fuji", 0) and getattr(stmt, "line", 0):
                            e.linha_fuji = stmt.line
                        raise
                return NULL
            # Expression body (lambda: |x| x + 1)
            return self._eval(body, fn_env)
        except ReturnSignal as r:
            return r.value
        except ResultPropagateSignal as r:
            return FujiErr(r.err)
        except RecursionError:
            nome = fn.decl.name if fn.decl.name and not fn.decl.name.startswith("<") else _t("uma função anônima")
            raise _erro_fuji(_t("Recursão"),
                             _t("{0} chamou a si mesma vezes demais (mais de alguns milhares de "
                                "níveis).", nome),
                             _t("Dica: confira a condição de parada, o if que faz ela parar de se chamar."),
                             _t("Se a conta é grande de verdade, troque a recursão por um for ou while.")) from None
        except RuntimeError:
            raise
        except Exception as e:
            raise self._internal_error(e)

    # ── Construtor de type: confere quantidade, nomes e tipos ────────────────

    @staticmethod
    def _type_error(*linhas: str) -> RuntimeError:
        corpo = "".join(f"║  {l}\n" for l in linhas)
        return RuntimeError(
            _t("\n"
               "╔══ ERRO FUJI — Runtime ════════════════════\n"
               "{0}╚═══════════════════════════════════════════", corpo)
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
        if isinstance(v, list):                   return _t("lista")
        if isinstance(v, dict):                   return "dict"
        if isinstance(v, FujiInstance):           return v.type_name
        if isinstance(v, (FujiOk, FujiErr)):      return "Result"
        return _t(type(v).__name__)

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
            dica = _t("Dica: confira a ordem dos valores: {0}.", ', '.join(t.fields))
        raise self._type_error(
            _t("O campo '{0}' de '{1}' espera {2}, mas recebeu {3} ({4}).",
               fname, t.name, self._describe_ann(ann), self._describe_value(value), self._show_value(value)),
            dica,
        )

    def _call_constructor(self, t: FujiType, args: list, kwargs: dict | None = None) -> FujiInstance:
        kwargs = kwargs or {}
        nomes  = list(t.fields)
        lista  = ", ".join(nomes)
        exemplo = ", ".join(f"{n}=..." for n in nomes)

        if len(args) > len(nomes):
            raise self._type_error(
                _t("'{0}' espera {1} valores ({2}), mas recebeu {3}.", t.name, len(nomes), lista, len(args)),
                _t("Dica: confira se não separou um número com vírgula (127,90 vira dois valores)."),
            )

        attrs = dict(zip(nomes, args))
        for kname, kvalue in kwargs.items():
            if kname not in t.fields:
                raise self._type_error(
                    _t("'{0}' não tem o campo '{1}'.", t.name, kname),
                    _t("Dica: os campos de '{0}' são: {1}.", t.name, lista),
                )
            if kname in attrs:
                raise self._type_error(
                    _t("O campo '{0}' de '{1}' recebeu valor duas vezes.", kname, t.name),
                    _t("Dica: passe cada campo uma vez só, pela posição ou pelo nome."),
                )
            attrs[kname] = kvalue

        faltando = [n for n in nomes
                    if n not in attrs and not (t.fields[n] is not None and t.fields[n].nullable)]
        if faltando:
            recebidos = len(args) + len(kwargs)
            raise self._type_error(
                _t("'{0}' espera {1} valores ({2}), mas recebeu {3}.", t.name, len(nomes), lista, recebidos),
                _t("Faltou: {0}.", ', '.join(faltando)),
                _t("Dica: passe os valores na ordem dos campos, ou com nomes: {0}({1}).", t.name, exemplo),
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
                _t("\n"
                   "╔══ ERRO FUJI — Runtime ════════════════════\n"
                   "║  Tentativa de acessar '.{0}' em null.\n"
                   "║  Dica: use '?.' em vez de '.' para acesso seguro em valores nullable.\n"
                   "╚═══════════════════════════════════════════", n.member)
            )
        if isinstance(obj, FujiInstance):
            if n.member in obj.attrs:
                return obj.attrs[n.member]
        if isinstance(obj, (FujiOk, FujiErr)) and n.member in ("valor", "value"):
            return obj.value          # o próprio valor: r.valor["b"] = 2 muda r
        if isinstance(obj, _TextoDoErro) and n.member == "completo":
            return obj.completo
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
                return _batizar(methods[n.member], n.member)
        if isinstance(obj, list):
            methods = {
                "len": lambda: len(obj),
                "push": lambda v: obj.append(v) or NULL,
                "pop":  lambda: obj.pop() if obj else NULL,
                "first": lambda: obj[0] if obj else NULL,
                "last": lambda: obj[-1] if obj else NULL,
                "contains": lambda v: v in obj,
                "map": lambda f: [self._chamar_na_lista(f, x, "map") for x in obj],
                "filter": lambda f: [x for x in obj
                                     if self._truthy(self._chamar_na_lista(f, x, "filter"))],
            }
            if n.member in methods:
                return _batizar(methods[n.member], n.member)
        if isinstance(obj, FujiModule):
            if n.member in obj.members:
                return obj.members[n.member]
            if obj.py_module is not None and hasattr(obj.py_module, n.member):
                return py_getattr(obj.py_module, n.member)
            raise RuntimeError(
                _t("\n"
                   "╔══ ERRO FUJI — Runtime ════════════════════\n"
                   "║  Membro '{0}' não existe no módulo '{1}'.\n", n.member, obj.name)
                + "".join(f"║  {l}\n" for l in _dicas.do_membro(n.member, obj.name, obj.members)) +
                f"╚═══════════════════════════════════════════"
            )
        if isinstance(obj, _Expectation):
            if hasattr(obj, n.member):
                return getattr(obj, n.member)
        if type(obj) in (list, dict, tuple):
            metodo = getattr(obj, n.member, None)
            if inspect.isbuiltin(metodo):
                return self._metodo_sem_copia(obj, metodo, n.member)
            if type(obj) is dict and metodo is None and n.member in obj:
                return obj[n.member]             # d.nome: o próprio valor
        # Fallback genérico para objetos Python nativos (com py_getattr)
        try:
            return py_getattr(obj, n.member)
        except AttributeError:
            # Falha também chave de dict para dicts exatos
            if isinstance(obj, dict) and n.member in obj:
                return py_to_fuji(obj[n.member])
            raise RuntimeError(
                _t("\n"
                   "╔══ ERRO FUJI — Runtime ════════════════════\n"
                   "║  '{0}' não existe em {1}.\n", n.member, nome_do_tipo(obj))
                + (_t("║  Dica: o que existe é .ser(valor): esperar(x).ser(10)\n")
                   if isinstance(obj, _Expectation) else
                   _t("║  Dica: pra lista, use fuji.math.{0}(lista), com import fuji.math no "
                      "começo.\n", n.member)
                   if isinstance(obj, list) and n.member in ("sum", "max", "min") else
                   _t("║  Dica: confira a ortografia. print(x) mostra o valor e type(x) mostra o tipo.\n"))
                + "╚═══════════════════════════════════════════"
            )

    def _metodo_sem_copia(self, obj, metodo, nome):
        """Método do Python em lista, dicionário ou tupla da Fuji (get, values, append...).

        Não passa pelo conversor de bibliotecas: ele copia listas e dicionários, e
        d.get("a").push(2) mudava só a cópia. Também não troca null por None.
        """
        def chamar(*args, **kwargs):
            if nome == "copy" and not args and not kwargs:
                return _copiar(obj)
            if nome in ("setdefault", "fromkeys") and len(args) == 1 and not kwargs:
                args += (NULL,)
            if nome == "sort":
                kwargs = {k: None if isinstance(v, FujiNull) else v for k, v in kwargs.items()}
            try:
                r = metodo(*args, **kwargs)
            except KeyError:
                if nome == "popitem":
                    raise _erro_fuji("Runtime", _t("popitem() tira um par, mas o dicionário está vazio."),
                                     _t("Dica: confira antes com len(dicionario) > 0."))
                raise _erro_fuji("Runtime", _t("A chave {0} não existe nesse dicionário.",
                                               mostrar_dentro(args[0])),
                                 _t("Dica: dic.{0}({1}, null) devolve null em vez de parar o "
                                    "programa.", nome, mostrar_dentro(args[0])))
            except TypeError as e:
                if nome == "sort" and "not supported between" in str(e):
                    raise _erro_fuji(_t("Tipos"), _t("sort() só ordena itens que dá pra comparar entre "
                                                 "si, e essa lista tem: {0}.",
                                                 ', '.join(dict.fromkeys(nome_do_tipo(x) for x in obj))),
                                     _t("Dica: deixe só um tipo na lista, ou diga o que comparar: "
                                        "lista.sort(key = |x| x.nome)"))
                raise
            if r is None:
                return NULL
            return list(r) if isinstance(r, _VISOES_DE_DICT) else r
        chamar.__wrapped__ = metodo              # pra dica "Jeito certo: get(key, default)"
        return _batizar(chamar, nome)

    def _chamar_na_lista(self, f, item, metodo):
        if not callable(f):
            raise _erro_fuji(
                _t("Tipos"),
                _t(".{0}() recebe uma função, mas veio {1} ({2}).",
                   metodo, nome_do_tipo(f), mostrar_dentro(f)),
                _t("Dica: lista.{0}(|x| x * 2)  — o |x| é o item da vez.", metodo))
        if isinstance(f, FujiFunction):
            return self._call_fuji_fn(f, [item])     # direto: f(item) passaria pelo conversor
        return f(item)

    def _eval_IndexExpression(self, n: IndexExpression, env: Environment):
        obj = self._eval(n.obj, env)
        idx = self._eval(n.index, env)
        if isinstance(idx, bool) and isinstance(obj, (list, str, tuple)):
            raise _erro_fuji(_t("Tipos"), _t("A posição em {0} precisa ser int, mas veio bool ({1}).",
                                         nome_do_tipo(obj), mostrar(idx)),
                             _t("Dica: lista[0] é o primeiro item, lista[1] o segundo."))
        try:
            if type(obj) in (list, dict, str, tuple):
                return obj[idx]
            return py_to_fuji(obj[idx])
        except IndexError:
            try:
                size = len(obj)
            except Exception:
                size = "?"
            raise RuntimeError(
                _t("\n"
                   "╔══ ERRO FUJI — Runtime ════════════════════\n"
                   "║  Índice {0} fora dos limites (tamanho: {1}).\n"
                   "║  Dica: verifique o tamanho com len(lista) antes de acessar.\n"
                   "╚═══════════════════════════════════════════", idx, size)
            )
        except KeyError:
            chaves = ", ".join(mostrar_dentro(k) for k in list(obj)[:10]) or _t("(nenhuma)")
            raise _erro_fuji("Runtime", _t("A chave {0} não existe nesse dicionário.", mostrar_dentro(idx)),
                             _t("Chaves que existem: {0}", chaves),
                             _t("Dica: dic.get({0}) devolve null em vez de parar o programa.",
                                mostrar_dentro(idx)))
        except TypeError:
            if isinstance(obj, dict):
                raise _erro_fuji(_t("Tipos"), _t("{0} não serve de chave de dicionário ({1}).",
                                             nome_do_tipo(idx), mostrar_dentro(idx)),
                                 _t("Dica: chave de dicionário é texto, número, bool ou tupla."))
            if isinstance(obj, (list, str, tuple)):
                raise _erro_fuji(_t("Tipos"), _t("A posição em {0} precisa ser int, mas veio {1} ({2}).",
                                             nome_do_tipo(obj), nome_do_tipo(idx), mostrar_dentro(idx)),
                                 _t("Dica: lista[0] é o primeiro item, lista[1] o segundo."))
            raise _erro_fuji(_t("Tipos"), _t("Não dá pra usar [ ] em {0} ({1}).",
                                         nome_do_tipo(obj), mostrar_dentro(obj)),
                             _t("Dica: [ ] funciona em lista, texto e dicionário."))
        except Exception as e:
            raise self._internal_error(e)

    def _eval_AssignExpression(self, n: AssignExpression, env: Environment):
        v = n.value
        value = self._ev[type(v)](v, env)
        if type(n.target) is Identifier:
            env.assign(n.target.name, value)
        elif isinstance(n.target, MemberAccess):
            obj = self._eval(n.target.obj, env)
            if isinstance(obj, FujiInstance):
                campo = n.target.member
                if campo not in obj.attrs:
                    raise self._type_error(
                        _t("'{0}' não tem o campo '{1}'.", obj.type_name, campo),
                        _t("Dica: os campos de '{0}' são: {1}.", obj.type_name, ', '.join(obj.attrs)),
                    )
                if obj.fuji_type is not None:
                    tipo = self._describe_ann(obj.fuji_type.fields.get(campo))
                    self._check_field(obj.fuji_type, campo, value,
                                      _t("Dica: o campo '{0}' só guarda {1}.", campo, tipo))
                obj.attrs[campo] = value
            elif obj is not None:
                if isinstance(obj, (int, float, str, bool, list, dict, tuple, FujiNull, FujiOk, FujiErr)):
                    raise _erro_fuji("Runtime", _t("Não dá pra criar o campo '{0}' em {1}.",
                                                   n.target.member, nome_do_tipo(obj)),
                                     _t("Dica: campo só existe em type que você declarou: type "
                                        "Ponto { x: int }"))
                py_setattr(obj, n.target.member, value)
        elif isinstance(n.target, IndexExpression):
            obj   = self._eval(n.target.obj, env)
            index = self._eval(n.target.index, env)
            if isinstance(obj, list) and (isinstance(index, bool) or not isinstance(index, int)):
                raise _erro_fuji(_t("Tipos"), _t("A posição em lista precisa ser int, mas veio {0} "
                                             "({1}).", nome_do_tipo(index), mostrar_dentro(index)),
                                 _t("Dica: lista[0] é o primeiro item, lista[1] o segundo."))
            if isinstance(obj, (str, tuple)):
                oque = _t("um texto") if isinstance(obj, str) else _t("uma tupla")
                raise _erro_fuji(
                    "Runtime", _t("Não dá pra trocar um pedaço de {0}: ele não muda depois de "
                                  "criado.", oque),
                    _t('Dica: monte outro com replace, ou junte os pedaços: "x" + s[1:]')
                    if isinstance(obj, str) else _t("Dica: se precisa mudar, use uma lista: [1, 2]"))
            if obj is not None:
                try:
                    if type(obj) in (list, dict):
                        obj[index] = value          # valor da própria Fuji: guarda como está
                    else:
                        obj.__setitem__(index, fuji_to_py(value))
                except AttributeError:
                    pass
                except IndexError:
                    if not isinstance(obj, list):
                        raise
                    raise _erro_fuji("Runtime", _t("Índice {0} fora dos limites (tamanho: {1}).",
                                                   index, len(obj)),
                                     _t("Dica: pra pôr um item novo no fim da lista, use "
                                        "lista.push(valor)."))
                except TypeError:
                    if not isinstance(obj, dict):
                        raise
                    raise _erro_fuji(_t("Tipos"), _t("{0} não serve de chave de dicionário ({1}).",
                                                 nome_do_tipo(index), mostrar_dentro(index)),
                                     _t("Dica: chave de dicionário é texto, número, bool ou tupla."))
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
            return _esperar(val)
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

        # Ok(v) / Err(e)
        if isinstance(pattern, ResultPattern):
            classe = FujiOk if pattern.kind == "Ok" else FujiErr
            if not isinstance(subject, classe):
                return False
            return self._match_pattern(pattern.inner, subject.value, env, bindings)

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

    def _igual_ou_diferente(self, op, a, b):
        """O == e o != do programa. Entre valores da Fuji dá true ou false; coluna do
        pandas, array do numpy e campo de banco respondem do jeito deles (item por item)."""
        if not isinstance(a, FujiNull) and not isinstance(b, FujiNull):
            r = a == b
            if isinstance(r, bool):
                if isinstance(a, bool) != isinstance(b, bool):
                    r = False                                    # 1 == true é false
                return r if op == "==" else not r
            if getattr(r, "shape", None) != ():                  # () = um valor só, do numpy
                return r if op == "==" else a != b
        return self._fuji_eq(a, b) == (op == "==")

    def _fuji_eq(self, a, b) -> bool:
        if isinstance(a, bool) != isinstance(b, bool): return False   # 1 == true é false
        if isinstance(a, FujiNull) and isinstance(b, FujiNull): return True
        if isinstance(a, FujiNull) or isinstance(b, FujiNull):  return False
        return bool(a == b)

    def _internal_error(self, e: Exception) -> RuntimeError:
        return RuntimeError(
            _t("\n"
               "╔══ ERRO INTERNO FUJI ════════════════════\n"
               "║  Aconteceu um erro dentro da própria Fuji. Não é culpa do seu código.\n"
               "║  Detalhe técnico, pra quem for consertar: {0}: {1}\n"
               "║  Dica: reporte este caso em https://github.com/NovaDev27/fuji/issues\n"
               "╚═══════════════════════════════════════════", type(e).__name__, e)
        )


def _esperar(tarefa):
    """O await: espera a tarefa acabar. Cada await abre o próprio laço do asyncio, e o
    asyncio não deixa abrir um dentro do outro (await dentro de async fn): o de fora
    fica guardado enquanto o de dentro roda."""
    import asyncio
    if asyncio.isfuture(tarefa):                     # asyncio.gather, create_task
        tarefa.cancel()
        raise _erro_fuji("Runtime", _t("O await da Fuji espera uma tarefa de cada vez: gather e "
                                       "create_task não funcionam."),
                         _t("Dica: espere uma por uma (await a() e depois await b()) ou use py.threading."))
    if sys.platform == "emscripten":                 # no navegador o Python não pode parar pra esperar
        try:
            tarefa.send(None)                        # async fn da Fuji acaba no primeiro passo
        except StopIteration as fim:
            return fim.value
        tarefa.close()
        raise _erro_fuji(_t("Navegador"), _t("Esperar uma biblioteca com await ainda não funciona no "
                                         "navegador."),
                         _t("Dica: rode na Fuji instalada no seu computador."))
    de_fora = asyncio._get_running_loop()
    asyncio._set_running_loop(None)
    try:
        return asyncio.run(tarefa)
    finally:
        asyncio._set_running_loop(de_fora)


def _copiar(v, feitas=None):
    """O .copy() da Fuji: lista e dicionário novos em todos os níveis."""
    feitas = {} if feitas is None else feitas        # id -> cópia: g.push(g) não vira laço sem fim
    if id(v) in feitas:
        return feitas[id(v)]
    if isinstance(v, list):
        nova = feitas[id(v)] = []
        nova.extend(_copiar(x, feitas) for x in v)
        return nova
    if type(v) is dict:
        nova = feitas[id(v)] = {}
        nova.update((k, _copiar(x, feitas)) for k, x in v.items())
        return nova
    return v


def _batizar(f, nome):
    f.__name__ = nome
    f._fuji = True
    return f


# ── Embutidas que convertem (erro em português, nada de ValueError) ───────────

def _len_fuji(x):
    if isinstance(x, (str, list, dict, tuple) + _VISOES_DE_DICT):
        return len(x)
    raise _erro_fuji(_t("Tipos"), _t("len() conta itens de texto, lista ou dicionário, mas veio {0} "
                                 "({1}).", nome_do_tipo(x), mostrar_dentro(x)))


def _int_fuji(x):
    if x is None or isinstance(x, FujiNull):
        return 0
    try:
        return int(x)
    except OverflowError:
        raise _erro_fuji(_t("Conversão"), _t("Não dá pra transformar {0} em int: não é um número.", mostrar(x))) from None
    except (ValueError, TypeError):
        if isinstance(x, float):
            raise _erro_fuji(_t("Conversão"), _t("'não é número' (NaN) não vira int.")) from None
        if isinstance(x, str):
            if "," in x:
                dica = _t('Dica: a Fuji usa ponto como separador decimal: "3.5", não "3,5".')
            elif x.strip().replace(".", "", 1).lstrip("-").isdigit():
                dica = _t("Dica: pra número com ponto use float(texto) e depois int().")
            else:
                dica = _t('Dica: só texto que é número inteiro vira int, tipo "42".')
            raise _erro_fuji(_t("Conversão"), _t("Não dá pra transformar {0} em int.", mostrar_dentro(x)), dica)
        raise _erro_fuji(_t("Conversão"), _t("Não dá pra transformar {0} em int.", nome_do_tipo(x)))


def _float_conv_fuji(x):
    if x is None or isinstance(x, FujiNull):
        return 0.0
    try:
        return float(x)
    except (ValueError, TypeError):
        if isinstance(x, str):
            dica = (_t('Dica: a Fuji usa ponto como separador decimal: "3.5", não "3,5".')
                    if "," in x else _t('Dica: só texto que é número vira float, tipo "3.5".'))
            raise _erro_fuji(_t("Conversão"), _t("Não dá pra transformar {0} em float.", mostrar_dentro(x)), dica)
        raise _erro_fuji(_t("Conversão"), _t("Não dá pra transformar {0} em float.", nome_do_tipo(x)))


def _range_fuji(*a):
    if not a or len(a) > 3:
        raise _erro_fuji("Runtime", _t("range() recebe de 1 a 3 números, mas veio {0}.", len(a)),
                         _t("Exemplo: range(10), range(1, 11), range(0, 10, 2)"))
    a = tuple(int(x) if isinstance(x, float) and x.is_integer() else x for x in a)
    for x in a:
        if not (isinstance(x, int) and not isinstance(x, bool)):
            raise _erro_fuji(_t("Tipos"), _t("range() recebe números inteiros, mas veio {0} ({1}).",
                                         nome_do_tipo(x), mostrar_dentro(x)), _t("Exemplo: range(10), range(1, 11)"))
    if len(a) == 3 and a[2] == 0:
        raise _erro_fuji("Runtime", _t("O passo do range() não pode ser 0: ele nunca chegaria no fim."),
                         _t("Exemplo: range(0, 10, 2) conta de 2 em 2."))
    return list(range(*a))


def _fatia_fuji(*a):
    if len(a) > 3:
        raise _erro_fuji("Runtime", _t("Uma fatia tem até 3 partes (início, fim, passo), mas veio "
                                       "{0}.", len(a)))
    a = tuple(None if isinstance(x, FujiNull) else x for x in a)
    for x in a:
        if x is not None and not (isinstance(x, int) and not isinstance(x, bool)):
            raise _erro_fuji(_t("Tipos"), _t("Os limites da fatia precisam ser int, mas veio {0} ({1}).",
                                         nome_do_tipo(x), mostrar_dentro(x)), _t("Exemplo: lista[1:3], texto[:5]"))
    if len(a) == 3 and a[2] == 0:
        raise _erro_fuji("Runtime", _t("O passo da fatia não pode ser 0."), _t("Exemplo: lista[::2] pega um sim, um não."))
    return slice(*a)


# ── Test helper ───────────────────────────────────────────────────────────────

class _Expectation:
    def __init__(self, value):
        self.value = value

    def ser(self, expected):
        veio, esperado = self.value, expected
        if veio is None: veio = NULL                 # None de biblioteca Python = null
        if esperado is None: esperado = NULL
        if veio != esperado and not (isinstance(veio, FujiNull) and isinstance(esperado, FujiNull)):
            raise _erro_fuji(_t("Teste"),
                             _t("Esperava: {0}", mostrar_dentro(expected)),
                             _t("Veio:     {0}", mostrar_dentro(self.value)))
        return self
    to_be = ser
    ser._fuji = True          # chamado direto, sem o conversor de bibliotecas Python
