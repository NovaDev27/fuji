"""
fuji/interpreter.py: the interpreter of the Fuji language
Phase 3: runs the AST directly (tree-walk interpreter).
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
from . import legacy as _legacy
from . import tips as _tips
from .ast import *
from .bridges.python_bridge import (
    build_py_module_tree,
    py_getattr, py_setattr, py_call,
    py_to_fuji, fuji_to_py,
)


# ── Output ─────────────────────────────────────────────────────────────────────

class FujiOutput:
    """Where the interpreter writes.

    It allows another destination (StringIO, file, network...) without the
    interpreter having to know which one it is.
    """

    __slots__ = ("_file",)

    def __init__(self, file=None):
        self._file = file or sys.stdout

    def print(self, *values):
        """Writes values separated by a space, plus a newline."""
        print(*values, file=self._file)

    def write(self, text: str):
        """Writes raw text with no extra newline."""
        self._file.write(text)

    def write_line(self, text: str = ""):
        """Writes text plus a newline."""
        self._file.write(text + "\n")


# ── Values at run time ────────────────────────────────────────────────────────

class FujiNull:
    __slots__ = ()
    def __repr__(self): return "null"

class FujiOk:
    __slots__ = ("value",)
    def __init__(self, value): self.value = value
    def __repr__(self): return f"Ok({show_inside(self.value)})"
    def __eq__(self, other):
        if not isinstance(other, FujiOk): return False
        return self.value == other.value

class FujiErr:
    __slots__ = ("value",)
    def __init__(self, value): self.value = value
    def __repr__(self): return f"Err({show_inside(self.value)})"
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
        name = self.decl.name
        return "<anonymous fn>" if not name or name.startswith("<") else f"<fn {name}>"
    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        """Lets Python call a FujiFunction directly (e.g. Flask)."""
        from .bridges.python_bridge import py_to_fuji, fuji_to_py
        # Converte args Python → Fuji
        fuji_args = [py_to_fuji(a) for a in args]
        # Maps kwargs by parameter name (e.g. Flask's URL params <id>)
        param_names = [p.name for p in self.decl.params]
        for i, name in enumerate(param_names):
            if i >= len(fuji_args) and name in kwargs:
                fuji_args.append(py_to_fuji(kwargs[name]))
        # Uses the interpreter if there is one; otherwise creates a temporary one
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
        self.fields = fields   # field name -> TypeAnnotation (or None)
    def __repr__(self): return f"<type {self.name}>"

class FujiInstance:
    __slots__ = ("type_name", "attrs", "fuji_type")
    def __init__(self, type_name: str, attrs: dict, fuji_type: "FujiType | None" = None):
        self.type_name = type_name
        self.attrs     = attrs
        self.fuji_type = fuji_type
    def __repr__(self):
        parts = ", ".join(f"{k}: {show_inside(v)}" for k, v in self.attrs.items())
        return f"{self.type_name} {{ {parts} }}"

class FujiModule:
    def __init__(self, name: str, members: dict | None = None, py_module=None):
        self.name      = name
        self.members   = {} if members is None else members
        self.py_module = py_module
    def __repr__(self): return f"<module {self.name}>"

NULL = FujiNull()


# ── How Fuji shows and names values (with nothing of Python showing) ─────────

_DICT_VIEWS = (type({}.keys()), type({}.values()), type({}.items()))


def kind_name(v) -> str:
    """The name Fuji gives to the type of a value (what type() returns)."""
    if v is None or isinstance(v, FujiNull): return "null"
    if isinstance(v, bool):        return "bool"
    if isinstance(v, int):         return "int"
    if isinstance(v, float):       return "float"
    if isinstance(v, str):         return "str"
    if isinstance(v, list):        return "List"
    if isinstance(v, dict):        return "Dict"
    if isinstance(v, tuple):       return "Tuple"
    if isinstance(v, _DICT_VIEWS): return "List"
    if isinstance(v, slice):       return "Slice"
    if isinstance(v, FujiOk):      return "Ok"
    if isinstance(v, FujiErr):     return "Err"
    if isinstance(v, FujiInstance):return v.type_name
    if isinstance(v, (FujiType, type)): return "type"
    if isinstance(v, FujiModule) or type(v).__name__ == "module": return "module"
    if isinstance(v, FujiFunction) or inspect.isroutine(v): return "fn"
    name = type(v).__name__        # objects of the modules: Measure, Robot, Arena...
    return _INTERNAL_NAMES.get(name) or name.lstrip("_") or "value"


def _floor_without_noise(q: float) -> int:
    """A floor that does not fall for float noise: 0.3 / 0.1 = 2.9999999999999996 → 3."""
    from .stdlib.units import _floor_without_noise as floor
    return floor(q)


_NUMBER_OPS = {"+", "-", "*", "/", "%", "div", "<", ">", "<=", ">="}

# Fast path: int/float on both sides (bool stays out: type(True) is bool). "/" and "%" are not
# here because they need the division by zero message.
_FAST_OPS = {
    "+": operator.add, "-": operator.sub, "*": operator.mul,
    "<": operator.lt, ">": operator.gt, "<=": operator.le, ">=": operator.ge,
    "==": operator.eq, "!=": operator.ne,
}
_FUJI_TYPES = {"int", "float", "bool", "null", "Dict", "Ok", "Err", "fn", "Slice"}

_INTERNAL_NAMES = {"_Expectation": "Expectation", "FujiNull": "null"}


def _fuji_float(x: float) -> str:
    r = float.__repr__(x)          # repr() do numpy 2 daria "np.float64(1.5)"
    if r in ("inf", "-inf", "nan"):
        return {"inf": "infinity", "-inf": "-infinity", "nan": "not a number"}[r]
    if "e" in r:                   # 1e-05 -> 1e-5, 1e+20 -> 1e20
        mantissa, exp = r.split("e")
        r = f"{mantissa}e{int(exp)}"
    return r


_SHOWING = threading.local()       # what is being shown right now: g.push(g) does not become an endless loop


def show(v) -> str:
    """The text print() shows."""
    if not isinstance(v, (list, dict, tuple, FujiOk, FujiErr, FujiInstance)):
        return _show(v)
    opened = _SHOWING.__dict__.setdefault("ids", set())
    if id(v) in opened:
        return "{...}" if isinstance(v, dict) else "[...]" if isinstance(v, list) else "..."
    opened.add(id(v))
    try:
        return _show(v)
    finally:
        opened.discard(id(v))


def _show(v) -> str:
    if v is None or isinstance(v, FujiNull): return "null"
    if isinstance(v, bool):  return "true" if v else "false"
    if isinstance(v, float): return _fuji_float(v)
    if isinstance(v, tuple):
        if len(v) == 1: return "(" + show_inside(v[0]) + ",)"
        return "(" + ", ".join(show_inside(x) for x in v) + ")"
    if isinstance(v, dict):
        return "{" + ", ".join(show_inside(k) + ": " + show_inside(x) for k, x in v.items()) + "}"
    if isinstance(v, (list,) + _DICT_VIEWS):
        return "[" + ", ".join(show_inside(x) for x in v) + "]"
    if isinstance(v, slice):
        parts = ["" if x is None else show(x) for x in (v.start, v.stop, v.step)]
        return "slice(" + ":".join(parts if v.step is not None else parts[:2]) + ")"
    if isinstance(v, (str, int)):
        return str(v)
    if isinstance(v, (FujiOk, FujiErr, FujiInstance, FujiFunction, FujiType, FujiModule)):
        return repr(v)
    if type(v).__name__ == "module":
        return f"<module {v.__name__.split('.')[-1]}>"
    if inspect.isroutine(v):
        name = getattr(v, "__name__", "") or "fn"
        return f"<fn {"anonymous" if name == '<lambda>' else name}>"
    return str(v)


def show_inside(v) -> str:
    """How a value shows up inside another (Ok, Err, fields): text gets quotes."""
    if isinstance(v, str):
        return '"' + (v.replace("\\", "\\\\").replace('"', '\\"')
                       .replace("\n", "\\n").replace("\t", "\\t").replace("\r", "\\r")) + '"'
    return show(v)


def _fuji_error(title: str, *lines: str) -> RuntimeError:
    body = "\n".join(f"║  {l}" for l in lines)
    return RuntimeError(
        ("\n"
         "╔══ FUJI ERROR — {0} ══════════════════\n"
         "{1}\n"
         "╚═══════════════════════════════════════════").format(title, body)
    )


class _ErrorText(str):
    """The `e` of a catch: the sentence of the error, without the frame.

    It is a text like any other (it can be joined, measured, searched). It used to
    bring the whole box, and print("error: {e}") drew a frame in the middle of the
    screen. The box is still there in e.full.
    """
    full = ""


def _error_text(e: Exception) -> str:
    box = str(e).strip("\n")
    lines = box.split("\n")
    if not lines[0].startswith("╔"):
        sentence = box
    else:
        middle = []
        for line in lines[1:]:
            t = line.removeprefix("║").strip()
            if line.startswith("╚") or t.startswith(("Tip:", "Line ", "Example:")):
                break
            middle.append(t)
        sentence = " ".join(middle) or box
    text = _ErrorText(sentence)
    text.full = box
    return text


def _undefined_name_error(name: str, env: "Environment", call: bool = False) -> RuntimeError:
    # Beginners misspell the name (Print, speeed) or forget the quotes around text
    # (print(Hello)). The tip tries to guess which one it was.
    from .stdlib.units import _UNITS
    names: set[str] = set()
    e = env
    while e is not None:
        names.update(e._vars)
        e = e.parent
    same_one = sorted(n for n in names if n.lower() == name.lower())
    if same_one:
        tip = ("Tip: did you mean '{0}'? Fuji cares about upper and lower case.".format(same_one[0]),)
    else:
        similar = difflib.get_close_matches(name, sorted(names), n=1, cutoff=0.75)
        known = _tips.for_name(name)
        if known:
            tip = known
        elif similar:
            tip = ("Tip: did you mean '{0}'?".format(similar[0]),)
        elif call:
            tip = ("Tip: if the function is yours, create it first with  fn {0}(...) {{ ... }}".format(name),
                    "      If it comes from a library, check the import at the top of the file.")
        elif name in _UNITS:
            # 50 N/m (a spring constant): the N sticks to the 50, and the m is left alone.
            tip = ("Tip: if it is the unit {0}, it only goes after a number:  50 N / (1 {1})".format(name, name),
                    "      If it is a variable, create it first with  let {0} = ...".format(name))
        else:
            tip = ('Tip: if it is text, put it in quotes: "{0}".'.format(name),
                    "      If it is a variable, create it first with  let {0} = ...".format(name))
    return _fuji_error("Runtime", ("'{0}' does not exist here: no variable or function has that "
                                  "name.").format(name), *tip)


def _with_line(e: RuntimeError) -> RuntimeError:
    """Adds the program line to the box of a runtime error that has none."""
    msg = str(e)
    line = getattr(e, "fuji_line", 0)
    parts = msg.rstrip().rsplit("\n", 1)
    if not line or "Line " in msg or len(parts) < 2 or not parts[1].startswith("╚"):
        return e
    where = "Line {0}".format(line)
    if getattr(line, "file", None):
        where += " of {0}".format(line.file)
    new = RuntimeError(f"{parts[0]}\n║  {where}\n╚═══════════════════════════════════════════")
    new.fuji_line = line
    return new


class _LineOf(int):
    """A line number that knows which imported file it belongs to."""

    def __new__(cls, line, file):
        new = super().__new__(cls, line)
        new.file = file
        return new


class _FileMembers(Mapping):
    """What an imported .fj file offers, always with the current value."""

    def __init__(self, env, builtins):
        self._env, self._builtins = env, builtins

    def __getitem__(self, name):
        value = self._env._vars[name]
        if self._builtins.get(name) is value:      # print, len...: they do not belong to the file
            raise KeyError(name)
        return value[0]

    def __iter__(self):
        return (n for n, v in self._env._vars.items() if self._builtins.get(n) is not v)

    def __len__(self):
        return sum(1 for _ in self)


# ── Control signals ───────────────────────────────────────────────────────────

class ReturnSignal(Exception):
    def __init__(self, value, line=0): self.value, self.line = value, line

class BreakSignal(Exception):
    def __init__(self, label: str | None = None):
        self.label = label

class ContinueSignal(Exception):
    def __init__(self, label: str | None = None):
        self.label = label

class ResultPropagateSignal(Exception):
    def __init__(self, err, line=0): self.err, self.line = err, line


# ── Environment (scope) ───────────────────────────────────────────────────────

class Environment:
    __slots__ = ("_vars", "parent")

    def __init__(self, parent: "Environment | None" = None):
        self._vars: dict[str, tuple] = {}
        self.parent = parent

    def get(self, name: str, call: bool = False) -> object:
        if name in self._vars:
            return self._vars[name][0]
        if self.parent:
            return self.parent.get(name, call)
        raise _undefined_name_error(name, self, call)

    def set(self, name: str, value: object, mutable: bool = True):
        self._vars[name] = (value, mutable)

    def assign(self, name: str, value: object):
        if name in self._vars:
            _, mutable = self._vars[name]
            if not mutable:
                raise RuntimeError(
                    ("\n"
                     "╔══ FUJI ERROR — Runtime ═══════════════════\n"
                     "║  The variable '{0}' can't change (it was declared with 'let immut').\n"
                     "║  Tip: remove 'immut' from the declaration if you want to change it.\n"
                     "╚═══════════════════════════════════════════").format(name)
                )
            self._vars[name] = (value, mutable)
        elif self.parent:
            self.parent.assign(name, value)
        else:
            raise RuntimeError(
                ("\n"
                 "╔══ FUJI ERROR — Runtime ═══════════════════\n"
                 "║  The variable '{0}' was not created yet.\n"
                 "║  Tip: create it with 'let {1} = ...' before changing it.\n"
                 "╚═══════════════════════════════════════════").format(name, name)
            )


# ── A scope only when it is needed ───────────────────────────────────────────

# Statements that create no name in the block they are in. A block made only of them can run in
# the outer scope: there is nothing to hide and nothing to leak.
_NO_DECLARATION = frozenset((ExprStatement, IfStatement, WhileStatement, ForStatement,
                             LoopStatement, ReturnStatement, BreakStatement,
                             ContinueStatement))


def _block_needs_scope(block) -> bool:
    needs = block.__dict__.get("_needs_scope")
    if needs is None:
        needs = not all(type(s) in _NO_DECLARATION for s in block.stmts)
        block._needs_scope = needs
    return needs


def _has_function_inside(node) -> bool:
    """True if there is a lambda or fn anywhere inside the node (they keep the scope)."""
    if isinstance(node, (LambdaExpression, FnDeclaration)):
        return True
    if isinstance(node, list):
        return any(_has_function_inside(x) for x in node)
    fields = getattr(node, "__dataclass_fields__", None)
    if not fields:
        return False
    return any(_has_function_inside(getattr(node, c)) for c in fields)


def _for_reuses_scope(node) -> bool:
    can = node.__dict__.get("_reuses")
    if can is None:
        can = not _block_needs_scope(node.body) and not _has_function_inside(node.body)
        node._reuses = can
    return can


# ── Interpreter ───────────────────────────────────────────────────────────────

def _dispatch_table(interp, prefix: str) -> dict:
    """node type → method that runs that node, ready for every node of the AST.

    A plain dict on purpose: looking up in a dict subclass costs about 1.8× more.
    A node without a method gets a function that gives the usual error."""
    from . import ast as _ast
    table = {}
    for name in dir(_ast):
        cls = getattr(_ast, name)
        if not (isinstance(cls, type) and getattr(cls, "__dataclass_fields__", None)):
            continue
        handler = getattr(interp, prefix + cls.__name__, None)
        if handler is None:
            handler = _no_method(prefix, cls.__name__)
        table[cls] = handler
    return table


def _no_method(prefix: str, name: str):
    def missing(node, env):
        word = {"ImplDeclaration": "impl", "InterfaceDeclaration": "interface"}.get(name)
        if word:
            raise _fuji_error("Runtime", "Fuji does not have '{0}' yet.".format(word),
                              "Tip: put the data in a type and write functions that take it.")
        raise _fuji_error("Runtime", "Fuji does not know how to evaluate this expression yet ({0}).".format(name))
    return missing


def _fuji_input(prompt=""):
    try:
        return input(prompt)
    except EOFError:
        raise _fuji_error("Runtime", "input() got no answer: the input ended.",
                          "Tip: run the program in a terminal and type the answer.") from None


_RECURSION_LIMIT = 50_000          # about 5,000 nested Fuji calls


class Interpreter:
    def __init__(self, output: FujiOutput | None = None, check_types: bool = False, folder=None):
        if sys.getrecursionlimit() < _RECURSION_LIMIT:
            sys.setrecursionlimit(_RECURSION_LIMIT)
        self.globals = Environment()
        self._output = output or FujiOutput()
        self._setup_builtins()
        self._builtins = dict(self.globals._vars)
        self._folders = [Path(folder) if folder is not None else Path.cwd()]   # the folder of the file that is running
        self._files: dict = {}                   # path → module (null while it loads)
        self.test_results: list[bool] = []
        self._ex = _dispatch_table(self, "_exec_")
        self._ev = _dispatch_table(self, "_eval_")
        self._check_types = check_types
        self._fuji_type_names: set[str] = set()

    def _setup_builtins(self):
        env = self.globals
        env.set("print",   lambda *a: self._output.print(*[self._to_str(x) for x in a]) or NULL)
        env.set("println", lambda *a: self._output.print(*[self._to_str(x) for x in a]) or NULL)
        env.set("input",   _fuji_input)
        env.set("len",     _fuji_len)
        env.set("range",   _fuji_range)
        env.set("int",     _fuji_int)
        env.set("float",   _fuji_to_float)
        env.set("str",     lambda x: self._to_str(x))
        env.set("bool",    lambda x: self._truthy(x))      # same rule as if: null is false
        env.set("type",    kind_name)
        env.set("Ok",      lambda v: FujiOk(v))
        env.set("Err",     lambda v: FujiErr(v))
        env.set("slice",   _fuji_slice)
        env.set("tup",     lambda *a: tuple(a))
        env.set("dict",    lambda *a: dict(a))
        # test helpers
        env.set("expect", lambda v: _Expectation(v))
        env.set("esperar", lambda v: _Expectation(v))      # name from before 2.0
        for name, value in env._vars.items():   # print(len) shows <fn len>
            f = value[0]
            try:
                f._fuji = True
            except (AttributeError, TypeError):
                pass
            if isinstance(f, types.FunctionType) and f.__name__ != name:
                try:
                    f.__name__ = name
                except (AttributeError, TypeError):
                    pass

    def _to_str(self, v) -> str:
        return show(v)

    # ── Running ──────────────────────────────────────────────────────────────

    def run(self, program: Program) -> None:
        if self._check_types:
            from .type_checker import TypeChecker
            errors = TypeChecker().check(program)
            if errors:
                raise RuntimeError(
                    "\n╔══ FUJI ERROR — Type Checker ══════════════\n"
                    + "\n".join(f"║  {e}" for e in errors)
                    + "\n╚═══════════════════════════════════════════"
                )
        from .unit_check import check as _unit_check
        problem = _unit_check(program)
        if problem is not None:
            e = _fuji_error("Units", *problem.lines,
                           "(Fuji found this before running: no line of the program ran.)")
            e.fuji_line = problem.line
            raise _with_line(e) from None
        try:
            for stmt in program.body:
                self._exec(stmt, self.globals)
        except (ReturnSignal, BreakSignal, ContinueSignal, ResultPropagateSignal) as s:
            raise self._misplaced_error(s) from None
        except RuntimeError as e:
            raise _with_line(e) from None
        except Exception as e:
            raise self._internal_error(e)

    @staticmethod
    def _misplaced_error(s) -> RuntimeError:
        """A break, return or ? that reached the top of the program with nobody to catch it."""
        if isinstance(s, ReturnSignal):
            e = _fuji_error("Runtime", "'return' outside a function.",
                           "Tip: return only works inside fn name() { ... }. To show a value, use print.")
        elif isinstance(s, ResultPropagateSignal):
            e = _fuji_error("Runtime", ("The ? found an Err and had nobody to return it to: "
                                       "Err({0})").format(show_inside(s.err)),
                           "Tip: outside a function, use match with Ok(v) and Err(e).")
        else:
            word = "break" if isinstance(s, BreakSignal) else "continue"
            e = _fuji_error("Runtime", "'{0}' outside a loop.".format(word),
                           "Tip: {0} only works inside for, while or loop.".format(word))
        e.fuji_line = getattr(s, "line", 0)
        return _with_line(e)

    def _exec(self, node, env: Environment) -> object:
        try:
            return self._ex[type(node)](node, env)
        except RuntimeError as e:
            # The innermost statement marks the line; the outer ones leave it alone.
            if not getattr(e, "fuji_line", 0) and getattr(node, "line", 0):
                e.fuji_line = node.line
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
        # Applies decorators from bottom to top
        for decorator_expr in reversed(node.decorators):
            decorator = self._eval(decorator_expr, env)
            if not callable(decorator):
                raise RuntimeError(
                    ("\n"
                     "╔══ FUJI ERROR — Runtime ═══════════════════\n"
                     "║  The decorator '{0}' is not a function.\n"
                     "║  Tip: a decorator must be a function that takes the original function.\n"
                     "╚═══════════════════════════════════════════").format(decorator)
                )
            value = py_call(decorator, value)
        env.set(node.name, value)

    def _exec_TypeDeclaration(self, node: TypeDeclaration, env: Environment):
        fields = {f.name: f.type_ann for f in node.fields}
        self._fuji_type_names.add(node.name)
        env.set(node.name, FujiType(node.name, fields))

    def _exec_TypeExtendsStatement(self, node: TypeExtendsStatement, env: Environment):
        # 1. Finds the Python base class by its path (e.g. py.torch.nn.Module)
        import importlib
        py_path = ".".join(p for p in node.base_path if p != "py")
        try:
            base_mod = importlib.import_module(py_path.rsplit(".", 1)[0])
            base_cls = getattr(base_mod, py_path.rsplit(".", 1)[1])
        except (ImportError, AttributeError, IndexError) as e:
            raise RuntimeError(
                ("\n"
                 "╔══ FUJI ERROR — Runtime ═══════════════════\n"
                 "║  The base class '{0}' was not found.\n"
                 "║  Tip: extends takes a Python class, with its path: py.torch.nn.Module\n"
                 "╚═══════════════════════════════════════════").format('.'.join(node.base_path))
            ) from e

        # 2. Separates let (__init__) from fn (methods)
        init_lets = [s for s in node.body if isinstance(s, LetStatement)]
        fn_decls  = [s for s in node.body if isinstance(s, FnDeclaration)]

        # 3. Creates an __init__ that runs the let statements and calls super().__init__
        def make_init(let_stmts: list, interp: "Interpreter",
                      global_env: Environment):
            def __init__(self):
                super(self.__class__, self).__init__()
                for stmt in let_stmts:
                    value = interp._eval(stmt.value, global_env)
                    setattr(self, stmt.name, value)
            return __init__

        # 4. Creates each method as a Python function that hands over to Fuji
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

        # 5. Create the Python class while running
        cls = type(node.name, (base_cls,), {
            "__init__": make_init(init_lets, self, env),
            **methods_dict,
        })

        env.set(node.name, cls)

    def _exec_ReturnStatement(self, node: ReturnStatement, env: Environment):
        value = self._eval(node.value, env) if node.value else NULL
        raise ReturnSignal(value, node.line)

    def _exec_IfStatement(self, node: IfStatement, env: Environment):
        c = node.condition
        cond = self._ev[type(c)](c, env)
        if self._truthy(cond):
            b = node.then_branch
            return self._exec_block(b, Environment(env) if _block_needs_scope(b) else env)
        elif node.else_branch:
            b = node.else_branch
            if isinstance(b, IfStatement):
                return self._exec(b, env)
            return self._exec_block(b, Environment(env) if _block_needs_scope(b) else env)

    def _exec_ForStatement(self, node: ForStatement, env: Environment):
        iterable = self._eval(node.iterable, env)
        if not hasattr(iterable, "__iter__"):
            if isinstance(iterable, (FujiOk, FujiErr)):
                tip = "Tip: open the result first: match r { Ok(list) -> ...  Err(e) -> print(e) }"
            elif isinstance(iterable, int) and not isinstance(iterable, bool):
                tip = "Tip: to repeat {0} times, use for i in range({1}) {{ ... }}".format(iterable, iterable)
            else:
                tip = "Tip: use a list, a text, a dictionary or range in the for."
            raise _fuji_error("Runtime", ("for goes through a list, but got {0} ({1}): it can't be "
                                         "looped over.").format(kind_name(iterable), show_inside(iterable)), tip)
        names = node.variables
        if isinstance(iterable, dict):           # for key, value in dictionary
            # list(): the body of the for may add and remove keys of the dictionary itself
            iterable = list(iterable.items() if names else iterable)
        reuses = _for_reuses_scope(node)
        if reuses:
            body_env = Environment(env)       # a single one for the whole loop: the body does not keep the scope
        for item in iterable:
            try:
                if not reuses:
                    body_env = Environment(env)
                if names:
                    for name, value in zip(names, self._unpack(item, names)):
                        body_env.set(name, value)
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

    def _unpack(self, item, names):
        """for a, b in ...: each item must have exactly len(names) parts."""
        if isinstance(item, (tuple, list)) and len(item) == len(names):
            return item
        joined = ", ".join(names)
        if isinstance(item, (tuple, list)):
            raise _fuji_error(
                "Runtime",
                "'for {0} in ...' asks for {1} parts in each item, but got an item with {2}: {3}.".format(joined, len(names), len(item), show_inside(item)),
                "Tip: check how many names you put before 'in'.")
        raise _fuji_error(
            "Runtime",
            "'for {0} in ...' needs pairs, but the item is {1} ({2}).".format(joined, kind_name(item), show_inside(item)),
            ("Tip: with a dictionary, 'for key, value in d' already works. To get the position in "
             "a list, use 'for i in range(len(list))'."))

    def _exec_WhileStatement(self, node: WhileStatement, env: Environment):
        c = node.condition
        ev = self._ev
        body = node.body
        new = _block_needs_scope(body)
        while self._truthy(ev[type(c)](c, env)):
            try:
                self._exec_block(body, Environment(env) if new else env)
            except BreakSignal as e:
                if e.label and e.label != node.label:
                    raise
                break
            except ContinueSignal as e:
                if e.label and e.label != node.label:
                    raise
                continue

    def _exec_LoopStatement(self, node: LoopStatement, env: Environment):
        body = node.body
        new = _block_needs_scope(body)
        while True:
            try:
                self._exec_block(body, Environment(env) if new else env)
            except BreakSignal as e:
                if e.label and e.label != node.label:
                    raise
                break
            except ContinueSignal as e:
                if e.label and e.label != node.label:
                    raise
                continue

    def _exec_BreakStatement(self, node: BreakStatement, env: Environment):
        sign_of = BreakSignal(label=node.label)
        sign_of.line = node.line
        raise sign_of

    def _exec_ContinueStatement(self, node: ContinueStatement, env: Environment):
        sign_of = ContinueSignal(label=node.label)
        sign_of.line = node.line
        raise sign_of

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
            env.set(node.alias, self._import_file(path))
            return

        # ── native stdlib (fuji.xxx) ────────────────────────────────────────
        if len(path) >= 2 and path[0] == "fuji":
            mod_name = ".".join(path[1:])
            try:
                mod = __import__(f"fuji.stdlib.{_legacy.module(mod_name)}", fromlist=["MODULE"])
                members = dict(mod.MODULE)
            except (ImportError, AttributeError):
                raise RuntimeError(
                    ("\n"
                     "╔══ FUJI ERROR — Runtime ═══════════════════\n"
                     "║  The module '{0}' was not found.\n"
                     "║  {1}\n"
                     "╚═══════════════════════════════════════════").format('.'.join(path), _tips.for_module(mod_name))
                )
            if node.alias:
                env.set(node.alias, FujiModule(node.alias, members))
            else:
                sub_name = path[1]
                # Merges into the existing fuji module (e.g. import fuji.db + fuji.validate)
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

        # ── Python bridge (py.xxx or direct import) ─────────────────────────
        tree = build_py_module_tree(path)
        if node.alias:
            # Walks py.a.b.c → tree.members[a].members[b].members[c]
            current = tree
            for segment in path[1:]:
                current = current.members[segment]
            env.set(node.alias, current)
        else:
            top_name = path[0]
            if top_name == "py":
                # Merges into the existing py module (e.g. import py.flask + py.json)
                try:
                    existing = env.get(top_name)
                    if isinstance(existing, FujiModule):
                        sub_name = path[1]
                        existing.members[sub_name] = tree.members[sub_name]
                        return
                except RuntimeError:
                    pass
            env.set(top_name, tree)

    def _import_file(self, name: str) -> FujiModule:
        """import "motor.fj" as motor: runs the file once, without its tests.

        The path starts at the folder of the file that imports it."""
        from .unit_check import check as _unit_check
        from .source import read_source
        from .lexer import Lexer, LexerError
        from .parser import ParseError, Parser
        if not name.endswith(".fj"):
            raise _fuji_error("Import", '"{0}" is not a .fj file.'.format(name),
                             "A Fuji or Python module goes without quotes: import fuji.math")
        path = (self._folders[-1] / name).resolve()
        if path in self._files:
            if self._files[path] is None:
                raise _fuji_error("Import", ('"{0}" is already being imported: one file imports '
                                            "the other in a circle.").format(name),
                                 "Tip: put what both of them use in a third file.")
            return self._files[path]
        try:
            source = read_source(path)
        except OSError:
            raise _fuji_error("Import", 'The file "{0}" was not found.'.format(name), "Looked in: {0}".format(path.parent)) from None
        try:
            tokens = Lexer(source).tokenize()
            for t in tokens:
                t.line = _LineOf(t.line, name)
            program = Parser(tokens).parse()
        except (LexerError, ParseError) as e:
            lines = [l.strip("║ ") for l in str(e).splitlines() if l.startswith("║")]
            raise _fuji_error("Import", 'The file "{0}" has an error:'.format(name), *lines) from None
        problem = _unit_check(program)
        if problem is not None:
            raise _fuji_error("Units", *problem.lines, "Line {0} of {1}".format(problem.line, name))
        env = Environment()
        env._vars.update(self._builtins)
        self._files[path] = None
        self._folders.append(path.parent)
        try:
            for stmt in program.body:
                if not isinstance(stmt, TestBlock):
                    self._exec(stmt, env)
        except BaseException:
            del self._files[path]
            raise
        finally:
            self._folders.pop()
        module = FujiModule(path.stem, _FileMembers(env, self._builtins))
        self._files[path] = module
        return module

    def _exec_TestBlock(self, node: TestBlock, env: Environment):
        self._output.write("  test '{0}' ... ".format(node.name))
        try:
            self._exec_block(node.body, Environment(env))
            self._output.write_line("OK")
            self.test_results.append(True)
        except (AssertionError, RuntimeError, ReturnSignal) as e:
            self._output.write_line(("FAILED\n"
                                     "    {0}").format(e))
            self.test_results.append(False)

    def _exec_WithStatement(self, node: WithStatement, env: Environment):
        ctx = self._eval(node.expr, env)
        # Gets __enter__ and __exit__ from the Python object
        enter = getattr(ctx, "__enter__", None)
        exit_ = getattr(ctx, "__exit__", None)
        if enter is None or exit_ is None:
            raise RuntimeError(
                ("\n"
                 "╔══ FUJI ERROR — Runtime ═══════════════════\n"
                 "║  Object '{0}' does not support 'with' (missing __enter__/__exit__).\n"
                 "║  Tip: use 'with' only with objects that are context managers.\n"
                 "╚═══════════════════════════════════════════").format(type(ctx).__name__)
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
            catch_env.set(node.catch_var, _error_text(e))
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
                # The innermost statement marks the line (same as _exec).
                if not getattr(e, "fuji_line", 0) and getattr(stmt, "line", 0):
                    e.fuji_line = stmt.line
                raise
            if result is None:
                result = NULL
        return result

    # ── Evaluating expressions ────────────────────────────────────────────────

    def _eval(self, node, env: Environment) -> object:
        return self._ev[type(node)](node, env)

    def _eval_IntLiteral(self, n: IntLiteral, env): return n.value
    def _eval_FloatLiteral(self, n: FloatLiteral, env): return n.value
    def _eval_UnitLiteral(self, n: UnitLiteral, env):
        if self._is_user_variable(n.unit, env):
            from .stdlib.units import unit_name
            value = int(n.value) if float(n.value).is_integer() else n.value
            raise RuntimeError(
                ("\n"
                 "╔══ FUJI ERROR — Units ═════════════════════\n"
                 "║  '{0} {1}' is ambiguous: after a number, '{2}' is the unit {3}, but you also "
                 "have a variable called '{4}'.\n"
                 "║  If it is math, write {5} * {6}\n"
                 "║  If it is the unit, give the variable another name (e.g. time, mass, height).\n"
                 "║  Line {7}\n"
                 "╚═══════════════════════════════════════════").format(value, n.unit, n.unit, unit_name(n.unit), n.unit, value, n.unit, n.line)
            )
        # `20 s` inside a loop: the unit is worked out only once. Each round gets a new Measure
        # with the same data (nothing is shared).
        data = n.__dict__.get("_measure")
        if data is None:
            from .stdlib.units import measure
            m = measure(n.value, n.unit)
            n._measure = (type(m), m._si, m._dim, m._unit, m._scale, m._offset)
            return m
        return data[0](*data[1:])

    def _is_user_variable(self, name, env) -> bool:
        while env is not None:
            if name in env._vars:
                return env._vars[name] is not self._builtins.get(name)
            env = env.parent
        return False
    def _eval_StringLiteral(self, n: StringLiteral, env): return n.value
    def _eval_InterpolatedString(self, n: InterpolatedString, env):
        for p in n.parts:
            # "/products/{id}" with no variable id: the usual tip ("put it in quotes") misleads,
            # because the name is already inside a text.
            if isinstance(p, Identifier) and not self._exists(p.name, env):
                raise _fuji_error(
                    "Runtime",
                    ("'{0}' does not exist here: inside a text, {{{1}}} shows the value of the "
                     "variable {2}, and it was not created.").format(p.name, p.name, p.name),
                    "Tip: to write {{{0}}} itself (with the braces), use {{{{{1}}}}}.".format(p.name, p.name),
                    "      If it is a variable, create it first with  let {0} = ...".format(p.name))
        return "".join(p if isinstance(p, str) else self._to_str(self._eval(p, env))
                       for p in n.parts)

    @staticmethod
    def _exists(name, env) -> bool:
        while env is not None:
            if name in env._vars:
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
        slice_ = _fuji_slice(start, stop, step)
        if not isinstance(obj, (list, str, tuple)) and kind_name(obj) in _FUJI_TYPES:
            raise _fuji_error("Types", "Can't slice {0}.".format(kind_name(obj)),
                             "Tip: slicing ([start:end]) works on lists, texts and tuples.")
        if type(obj) in (list, str, tuple):
            return obj[slice_]                    # new list, with the same items
        return py_to_fuji(obj[slice_])

    def _operator_error(self, op, l, r, e):
        if not isinstance(e, TypeError):
            return self._internal_error(e)
        tl, tr = kind_name(l), kind_name(r)
        verb = {"+": "add", "-": "subtract", "*": "multiply", "/": "divide",
                 "%": "take the remainder (%) of", "div": "do whole division (div) with",
                 "<": "compare", ">": "compare", "<=": "compare",
                 ">=": "compare"}.get(op, "use '{0}' on".format(op))
        lines = ["Can't {0} {1} and {2} (in '{3} {4} {5}').".format(verb, tl, tr, show_inside(l), op, show_inside(r))]
        if "str" in (tl, tr) and {tl, tr} & {"int", "float"}:
            lines.append("Tip: if the text is a number, convert it first: int(text) or float(text).")
        elif "bool" in (tl, tr):
            lines.append(("Tip: true and false are not numbers in Fuji. To count, use an if: if "
                           "ok { total = total + 1 }"))
        elif tl == "List" and op == "+":
            lines.append("Tip: to put an item in the list use list.append(x), or join lists: list + [x].")
        else:
            lines.append("Tip: check the types with type(value) before the math.")
        return _fuji_error("Types", *lines)

    def _in_error(self, l, r, e):
        if not isinstance(e, TypeError):
            return self._internal_error(e)
        tl, tr = kind_name(l), kind_name(r)
        account = "(in '{0} in {1}')".format(show_inside(l), show_inside(r))
        if isinstance(r, str):
            return _fuji_error("Types", ("Inside a text you can only search for another text, not "
                                        "{0} {1}.").format(tl, account),
                              "Tip: convert it first, with str(value) in text.")
        if isinstance(r, dict):
            return _fuji_error("Types", "{0} can't be a dictionary key {1}.".format(tl, account),
                              ("Tip: 'in' on a dictionary searches the keys. To search for a "
                               "value, use dictionary.values()."))
        return _fuji_error("Types", "Can't search with 'in' inside {0} {1}.".format(tr, account),
                          "Tip: 'in' searches lists, tuples, texts and the keys of a dictionary.")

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
            f = _FAST_OPS.get(op)
            if f is not None:
                return f(l, r)
        if (op in _NUMBER_OPS and (isinstance(l, bool) or isinstance(r, bool))
                and not (op == "+" and (isinstance(l, str) or isinstance(r, str)))):
            raise self._operator_error(op, l, r, TypeError())
        if op == "+":
            if isinstance(l, str) or isinstance(r, str):
                try:
                    return self._to_str(l) + self._to_str(r)
                except RuntimeError:
                    raise
                except Exception as e:
                    raise self._operator_error(op, l, r, e)
            try:
                return l + r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._operator_error(op, l, r, e)
        if op == "-":
            try:
                return l - r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._operator_error(op, l, r, e)
        if op == "*":
            try:
                return l * r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._operator_error(op, l, r, e)
        if op == "/":
            if isinstance(r, (int, float)) and r == 0:
                raise RuntimeError(
                    ("\n"
                     "╔══ FUJI ERROR — Runtime ═══════════════════\n"
                     "║  Division by zero is not allowed.\n"
                     "║  Tip: check if the divisor can be zero before dividing.\n"
                     "╚═══════════════════════════════════════════")
                )
            try:
                return l / r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._operator_error(op, l, r, e)
        if op == "%":
            if isinstance(r, (int, float)) and not isinstance(r, bool) and r == 0:
                raise _fuji_error("Runtime", "The remainder (%) of a division by zero does not exist.",
                                 "Tip: check if the divisor can be zero before the math.")
            try:
                return l % r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._operator_error(op, l, r, e)
        if op == "div":
            return self._whole_division(l, r)
        if op == "==" or op == "!=":
            try:
                return self._equal_or_not(op, l, r)
            except RuntimeError:
                raise
            except Exception as e:
                raise self._operator_error(op, l, r, e)
        if op == "<":
            try:
                return l < r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._operator_error(op, l, r, e)
        if op == ">":
            try:
                return l > r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._operator_error(op, l, r, e)
        if op == "<=":
            try:
                return l <= r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._operator_error(op, l, r, e)
        if op == ">=":
            try:
                return l >= r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._operator_error(op, l, r, e)
        if op == "and":return self._truthy(l) and self._truthy(r)
        if op == "or": return self._truthy(l) or self._truthy(r)
        if op == "in":
            try:
                return l in r
            except RuntimeError:
                raise
            except Exception as e:
                raise self._in_error(l, r, e)
        raise RuntimeError(
                ("\n"
                 "╔══ FUJI ERROR — Runtime ═══════════════════\n"
                 "║  The binary operator '{0}' is not known.\n"
                 "║  Tip: use one of these: + - * / % == != < > <= >= and or in\n"
                 "╚═══════════════════════════════════════════").format(op)
            )

    def _whole_division(self, l, r):
        """7 div 2 == 3: how many whole times r fits in l (rounds down)."""
        from .stdlib.units import Measure
        if isinstance(l, Measure) or isinstance(r, Measure):
            return l // r
        if not (isinstance(l, (int, float)) and isinstance(r, (int, float))):
            raise self._operator_error("div", l, r, TypeError())
        if r == 0:
            raise _fuji_error("Runtime", "Division by zero is not allowed (div by 0).",
                             "Tip: check if the divisor can be zero before dividing.")
        if isinstance(l, int) and isinstance(r, int):
            return l // r
        import math
        q = l / r
        if not math.isfinite(q):
            raise _fuji_error("Runtime",
                             ("The result of '{0} div {1}' is not a whole number: the math gave "
                              "infinity (or undefined).").format(show_inside(l), show_inside(r)),
                             "Tip: check if one of the numbers got too big (or is infinite).")
        return _floor_without_noise(q)

    def _eval_UnaryOp(self, n: UnaryOp, env: Environment):
        v = self._eval(n.operand, env)
        if n.op == "-":
            try:
                return -v
            except RuntimeError:
                raise
            except TypeError:
                raise _fuji_error("Types", "Can't use '-' in front of {0} ({1}).".format(kind_name(v), show_inside(v)),
                                 "Tip: a '-' in front only works with a number or a measurement.")
            except Exception as e:
                raise self._internal_error(e)
        if n.op == "not": return not self._truthy(v)
        raise RuntimeError(
                ("\n"
                 "╔══ FUJI ERROR — Runtime ═══════════════════\n"
                 "║  The unary operator '{0}' is not known.\n"
                 "║  Tip: the unary operators are: -  not\n"
                 "╚═══════════════════════════════════════════").format(n.op)
            )

    def _eval_NullCoalesce(self, n: NullCoalesce, env: Environment):
        left = self._eval(n.left, env)
        if isinstance(left, FujiNull):
            return self._eval(n.right, env)
        return left

    def _eval_CallExpression(self, n: CallExpression, env: Environment):
        if type(n.callee) is Identifier:
            callee = env.get(n.callee.name, call=True)
        else:
            callee = self._eval(n.callee, env)
        ev = self._ev
        args   = [ev[type(a)](a, env) for a in n.args]
        kwargs = {}
        for kw in n.kwargs:
            if kw.name in kwargs:                    # f(a = 1, a = 2)
                self._repeated_name_error(callee, kw.name)
            kwargs[kw.name] = self._eval(kw.value, env)

        if isinstance(callee, FujiFunction):
            self._check_arguments(callee, args, kwargs)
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
                        kwargs = _legacy.params(callee, kwargs)
                    result = py_call(callee, *args, **kwargs)
                else:
                    result = py_call(callee, *args)
            except (ReturnSignal, BreakSignal, ContinueSignal, ResultPropagateSignal):
                raise
            except RuntimeError:
                raise
            except Exception as e:
                raise self._call_error(callee, args, e)
            return result

        if isinstance(callee, FujiType):
            return self._call_constructor(callee, args, kwargs)

        raise RuntimeError(
                ("\n"
                 "╔══ FUJI ERROR — Runtime ═══════════════════\n"
                 "║  '{0}' is not a function or a type you can create.\n"
                 "║  Tip: declare a function with 'fn name(...)' before calling it.\n"
                 "╚═══════════════════════════════════════════").format(callee)
            )

    def _repeated_name_error(self, callee, name: str):
        tip = "Tip: pass each value only once."
        if isinstance(callee, FujiType):
            raise self._type_error(
                "The field '{0}' of '{1}' got a value twice.".format(name, callee.name), tip)
        if isinstance(callee, FujiFunction):
            d = callee.decl.name
            who = d if d and not d.startswith("<") else "the function"
        else:
            who = getattr(callee, "__name__", "the function")
        raise _fuji_error("Runtime", "{0} got '{1}' twice by name.".format(who, name), tip)

    def _check_arguments(self, fn: FujiFunction, args: list, kwargs: dict):
        params = fn.decl.params
        if not kwargs and len(args) == len(params):
            return                                   # the common case: one value for each parameter
        required = [p for p in params if not p.default]
        n = len(args) + len(kwargs)
        if len(required) <= n <= len(params):
            return
        name = fn.decl.name if fn.decl.name and not fn.decl.name.startswith("<") else "the anonymous function"
        names = ", ".join(p.name for p in params) or "none"
        if len(required) == len(params):
            wait = "{0} value{1}".format(len(params), "s" if len(params) != 1 else '')
        else:
            wait = "{0} to {1} values".format(len(required), len(params))
        raise _fuji_error("Runtime",
                         "{0} expects {1} ({2}), but got {3}.".format(name, wait, names, n),
                         "Tip: check the call: {0}({1})".format(name, names))

    def _call_error(self, callee, args, e):
        name = getattr(callee, "__name__", "") or "the function"
        if isinstance(e, TypeError):
            text = str(e)
            if re.search(r"argument|positional|takes|missing|given|unexpected keyword", text):
                try:
                    params = [p.name for p in inspect.signature(callee).parameters.values()
                              if p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD)]
                    tip = "The right way: {0}({1})".format(name, ', '.join(params))
                except (TypeError, ValueError):
                    tip = "Check how many values this function takes."
                return _fuji_error("Runtime",
                                  "{0}() does not accept these arguments (got {1}).".format(name, len(args)), tip)
            kinds = ", ".join(kind_name(a) for a in args) or "nothing"
            return _fuji_error("Types", "{0}() does not work with what it got ({1}).".format(name, kinds),
                              "Tip: check the type of each value with type(value).")
        if isinstance(e, ValueError) and "math domain error" in str(e):
            values = ", ".join(show_inside(a) for a in args)
            return _fuji_error("Math", "{0}({1}) does not exist in the real numbers.".format(name, values),
                              "E.g. root of a negative number, log of zero or of a negative.")
        owner = getattr(getattr(callee, "__wrapped__", callee), "__self__", None)
        if (isinstance(e, ValueError) and isinstance(owner, (str, list, tuple)) and args
                and name in ("index", "rindex", "remove")):
            where = "in this text" if isinstance(owner, str) else "in this list" if isinstance(owner, list) else "in this tuple"
            return _fuji_error("Runtime", "{0}() did not find {1} {2}.".format(name, show_inside(args[0]), where),
                              "Tip: check first with in: if x in y { ... }")
        if isinstance(e, ValueError) and str(e) == "empty separator":
            return _fuji_error("Runtime", '{0}() does not work with an empty separator ("").'.format(name),
                              "Tip: to go letter by letter, use for letter in text { ... }")
        if isinstance(e, LookupError) and str(e).startswith("unknown encoding"):
            return _fuji_error("Runtime", "{0}() does not know the encoding {1}.".format(name, show_inside(args[0])),
                              'Tip: it is almost always "utf-8".')
        if isinstance(e, OverflowError):
            return _fuji_error("Math", "The result of {0}() got too big to fit in a number.".format(name))
        if isinstance(e, ZeroDivisionError):
            return _fuji_error("Math", "{0}() ended up dividing by zero.".format(name))
        module = getattr(callee, "__module__", None) or type(owner).__module__
        if isinstance(module, str) and module.split(".")[0] not in ("fuji", "builtins"):
            detail = [l.strip() for l in str(e).strip().split("\n")[:3]]
            return _fuji_error("Python library",
                              "{0}() from the library {1} stopped with an error:".format(name, module.split('.')[0]),
                              f"{type(e).__name__}: {detail[0]}", *detail[1:],
                              ("Tip: check what you passed to it. To handle the error, use try { "
                               "... } catch e { ... }"))
        return self._internal_error(e)

    def _call_fuji_fn(self, fn: FujiFunction, args: list, kwargs: dict | None = None) -> object:
        params = fn.decl.params
        if not kwargs and len(args) == len(params):
            # Fast path: one value for each parameter, no names and no defaults.
            fn_env = Environment(fn.closure)
            fn_env._vars = {p.name: (a, True) for p, a in zip(params, args)}
            return self._run_body(fn, fn_env)
        fn_env = Environment(fn.closure)
        defined = set()
        for param, arg in zip(params, args):
            fn_env.set(param.name, arg)
            defined.add(param.name)
        if kwargs:                                   # f(n = "fuji")
            fn_name = fn.decl.name if fn.decl.name and not fn.decl.name.startswith("<") else "the function"
            names = [p.name for p in params]
            for name, value in kwargs.items():
                if name not in names:
                    raise _fuji_error("Runtime", "{0} has no parameter called '{1}'.".format(fn_name, name),
                                     "Its parameters: {0}".format(', '.join(names) or "none"))
                if name in defined:
                    raise _fuji_error("Runtime", "{0} got '{1}' twice (by position and by name).".format(fn_name, name))
                fn_env.set(name, value)
                defined.add(name)
        # defaults
        na = len(args)
        if na < len(params):
            for i in range(na, len(params)):
                p = params[i]
                if p.name in defined:
                    continue
                if not p.default:
                    fn_name = fn.decl.name if fn.decl.name and not fn.decl.name.startswith("<") else "the function"
                    raise _fuji_error("Runtime", "{0} needs a value for '{1}'.".format(fn_name, p.name),
                                     "Tip: pass it by position or by name: {0} = ...".format(p.name))
                if p.default:
                    try:
                        default_val = self._eval(p.default, fn.closure)
                    except Exception as e:
                        raise self._internal_error(e)
                    fn_env.set(p.name, default_val)
        return self._run_body(fn, fn_env)

    def _run_body(self, fn: FujiFunction, fn_env: Environment) -> object:
        body = fn.decl.body
        try:
            if type(body) is Block:
                # Same as _exec_block, but a return at the top level of the function returns
                # directly, with no exception (a return inside an if still uses ReturnSignal).
                ex = self._ex
                for stmt in body.stmts:
                    try:
                        if type(stmt) is ReturnStatement:
                            v = stmt.value
                            return self._eval(v, fn_env) if v else NULL
                        ex[type(stmt)](stmt, fn_env)
                    except RuntimeError as e:
                        if not getattr(e, "fuji_line", 0) and getattr(stmt, "line", 0):
                            e.fuji_line = stmt.line
                        raise
                return NULL
            # Expression body (lambda: |x| x + 1)
            return self._eval(body, fn_env)
        except ReturnSignal as r:
            return r.value
        except ResultPropagateSignal as r:
            return FujiErr(r.err)
        except RecursionError:
            name = fn.decl.name if fn.decl.name and not fn.decl.name.startswith("<") else "an anonymous function"
            raise _fuji_error("Recursion",
                             "{0} called itself too many times (more than a few thousand levels).".format(name),
                             "Tip: check the stop condition, the if that makes it stop calling itself.",
                             "If the job is really that big, replace the recursion with a for or while.") from None
        except RuntimeError:
            raise
        except Exception as e:
            raise self._internal_error(e)

    # ── Building a type: checks how many, which names and which types ────────

    @staticmethod
    def _type_error(*lines: str) -> RuntimeError:
        body = "".join(f"║  {l}\n" for l in lines)
        return RuntimeError(
            ("\n"
             "╔══ FUJI ERROR — Runtime ═══════════════════\n"
             "{0}╚═══════════════════════════════════════════").format(body)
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
        if isinstance(v, list):                   return "list"
        if isinstance(v, dict):                   return "dict"
        if isinstance(v, FujiInstance):           return v.type_name
        if isinstance(v, (FujiOk, FujiErr)):      return "Result"
        return type(v).__name__

    def _show_value(self, v) -> str:
        text = repr(v) if isinstance(v, str) else self._to_str(v)
        return text if len(text) <= 40 else text[:37] + "..."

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
        # A type Fuji does not check yet (Tuple, Python classes, etc.): accepted.
        return True

    def _check_field(self, t: FujiType, fname: str, value, tip: str | None = None) -> None:
        ann = t.fields.get(fname)
        if self._value_matches(value, ann):
            return
        if tip is None:
            tip = "Tip: check the order of the values: {0}.".format(', '.join(t.fields))
        raise self._type_error(
            "The field '{0}' of '{1}' expects {2}, but got {3} ({4}).".format(fname, t.name, self._describe_ann(ann), self._describe_value(value), self._show_value(value)),
            tip,
        )

    def _call_constructor(self, t: FujiType, args: list, kwargs: dict | None = None) -> FujiInstance:
        kwargs = kwargs or {}
        names  = list(t.fields)
        items_  = ", ".join(names)
        example = ", ".join(f"{n}=..." for n in names)

        if len(args) > len(names):
            raise self._type_error(
                "'{0}' expects {1} values ({2}), but got {3}.".format(t.name, len(names), items_, len(args)),
                "Tip: check if you wrote a number with a comma (127,90 becomes two values).",
            )

        attrs = dict(zip(names, args))
        for kname, kvalue in kwargs.items():
            if kname not in t.fields:
                raise self._type_error(
                    "'{0}' does not have the field '{1}'.".format(t.name, kname),
                    "Tip: the fields of '{0}' are: {1}.".format(t.name, items_),
                )
            if kname in attrs:
                raise self._type_error(
                    "The field '{0}' of '{1}' got a value twice.".format(kname, t.name),
                    "Tip: pass each field only once, by position or by name.",
                )
            attrs[kname] = kvalue

        missing = [n for n in names
                    if n not in attrs and not (t.fields[n] is not None and t.fields[n].nullable)]
        if missing:
            received = len(args) + len(kwargs)
            raise self._type_error(
                "'{0}' expects {1} values ({2}), but got {3}.".format(t.name, len(names), items_, received),
                "Missing: {0}.".format(', '.join(missing)),
                "Tip: pass the values in the order of the fields, or by name: {0}({1}).".format(t.name, example),
            )

        final = {}
        for n in names:
            value = attrs.get(n, NULL)
            self._check_field(t, n, value)
            final[n] = value
        return FujiInstance(t.name, final, t)

    def _eval_MemberAccess(self, n: MemberAccess, env: Environment):
        obj = self._eval(n.obj, env)
        if isinstance(obj, FujiNull):
            if n.safe: return NULL
            raise RuntimeError(
                ("\n"
                 "╔══ FUJI ERROR — Runtime ═══════════════════\n"
                 "║  Tried to read '.{0}' from null.\n"
                 "║  Tip: use '?.' instead of '.' for safe access when a value may be null.\n"
                 "╚═══════════════════════════════════════════").format(n.member)
            )
        if isinstance(obj, FujiInstance):
            if n.member in obj.attrs:
                return obj.attrs[n.member]
        if isinstance(obj, (FujiOk, FujiErr)) and _legacy.ATTRIBUTES.get(n.member, n.member) == "value":
            return obj.value          # the value itself: r.value["b"] = 2 changes r
        if isinstance(obj, _ErrorText) and _legacy.ATTRIBUTES.get(n.member, n.member) == "full":
            return obj.full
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
                return _give_name(methods[n.member], n.member)
        if isinstance(obj, list):
            methods = {
                "len": lambda: len(obj),
                "push": lambda v: obj.append(v) or NULL,
                "pop":  lambda: obj.pop() if obj else NULL,
                "first": lambda: obj[0] if obj else NULL,
                "last": lambda: obj[-1] if obj else NULL,
                "contains": lambda v: v in obj,
                "map": lambda f: [self._call_on_list(f, x, "map") for x in obj],
                "filter": lambda f: [x for x in obj
                                     if self._truthy(self._call_on_list(f, x, "filter"))],
            }
            if n.member in methods:
                return _give_name(methods[n.member], n.member)
        if isinstance(obj, FujiModule):
            if n.member in obj.members:
                return obj.members[n.member]
            if obj.py_module is not None and hasattr(obj.py_module, n.member):
                return py_getattr(obj.py_module, n.member)
            raise RuntimeError(
                ("\n"
                 "╔══ FUJI ERROR — Runtime ═══════════════════\n"
                 "║  '{0}' does not exist in the module '{1}'.\n").format(n.member, obj.name)
                + "".join(f"║  {l}\n" for l in _tips.for_member(n.member, obj.name, obj.members)) +
                f"╚═══════════════════════════════════════════"
            )
        if isinstance(obj, _Expectation):
            if hasattr(obj, n.member):
                return getattr(obj, n.member)
        if type(obj) in (list, dict, tuple):
            method = getattr(obj, n.member, None)
            if inspect.isbuiltin(method):
                return self._method_without_copy(obj, method, n.member)
            if type(obj) is dict and method is None and n.member in obj:
                return obj[n.member]             # d.name: the value itself
        # Generic fallback for native Python objects (with py_getattr)
        try:
            return py_getattr(obj, n.member)
        except AttributeError:
            # Exact dicts: a missing key is an error here too
            if isinstance(obj, dict) and n.member in obj:
                return py_to_fuji(obj[n.member])
            raise RuntimeError(
                ("\n"
                 "╔══ FUJI ERROR — Runtime ═══════════════════\n"
                 "║  '{0}' does not exist in {1}.\n").format(n.member, kind_name(obj))
                + ("║  Tip: what exists is .to_be(value): expect(x).to_be(10)\n"
                   if isinstance(obj, _Expectation) else
                   ("║  Tip: for a list, use fuji.math.{0}(list), with import fuji.math at the "
                    "top.\n").format(n.member)
                   if isinstance(obj, list) and n.member in ("sum", "max", "min") else
                   "║  Tip: check the spelling. print(x) shows the value and type(x) shows the type.\n")
                + "╚═══════════════════════════════════════════"
            )

    def _method_without_copy(self, obj, method, name):
        """A Python method on a Fuji list, dictionary or tuple (get, values, append...).

        It does not go through the library converter, which copies lists and
        dictionaries: d.get("a").push(2) would change only the copy. It does not
        turn null into None either.
        """
        def call_it(*args, **kwargs):
            if name == "copy" and not args and not kwargs:
                return _copy(obj)
            if name in ("setdefault", "fromkeys") and len(args) == 1 and not kwargs:
                args += (NULL,)
            if name == "sort":
                kwargs = {k: None if isinstance(v, FujiNull) else v for k, v in kwargs.items()}
            try:
                r = method(*args, **kwargs)
            except KeyError:
                if name == "popitem":
                    raise _fuji_error("Runtime", "popitem() takes out one pair, but the dictionary is empty.",
                                     "Tip: check first with len(dictionary) > 0.")
                raise _fuji_error("Runtime", "The key {0} does not exist in this dictionary.".format(show_inside(args[0])),
                                 ("Tip: dict.{0}({1}, null) returns null instead of stopping the "
                                  "program.").format(name, show_inside(args[0])))
            except TypeError as e:
                if name == "sort" and "not supported between" in str(e):
                    raise _fuji_error("Types", ("sort() only orders items that can be compared "
                                               "with each other, and this list has: {0}.").format(', '.join(dict.fromkeys(kind_name(x) for x in obj))),
                                     ("Tip: keep only one type in the list, or say what to "
                                      "compare: list.sort(key = |x| x.name)"))
                raise
            if r is None:
                return NULL
            return list(r) if isinstance(r, _DICT_VIEWS) else r
        call_it.__wrapped__ = method              # for the tip "Right way: get(key, default)"
        return _give_name(call_it, name)

    def _call_on_list(self, f, item, method):
        if not callable(f):
            raise _fuji_error(
                "Types",
                ".{0}() takes a function, but got {1} ({2}).".format(method, kind_name(f), show_inside(f)),
                "Tip: list.{0}(|x| x * 2)  — |x| is the current item.".format(method))
        if isinstance(f, FujiFunction):
            return self._call_fuji_fn(f, [item])     # direct: f(item) would go through the converter
        return f(item)

    def _eval_IndexExpression(self, n: IndexExpression, env: Environment):
        obj = self._eval(n.obj, env)
        idx = self._eval(n.index, env)
        if isinstance(idx, bool) and isinstance(obj, (list, str, tuple)):
            raise _fuji_error("Types", "The position in {0} must be int, but got bool ({1}).".format(kind_name(obj), show(idx)),
                             "Tip: list[0] is the first item, list[1] the second.")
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
                ("\n"
                 "╔══ FUJI ERROR — Runtime ═══════════════════\n"
                 "║  Index {0} is out of range (size: {1}).\n"
                 "║  Tip: check the size with len(list) before reading it.\n"
                 "╚═══════════════════════════════════════════").format(idx, size)
            )
        except KeyError:
            keys = ", ".join(show_inside(k) for k in list(obj)[:10]) or "(none)"
            raise _fuji_error("Runtime", "The key {0} does not exist in this dictionary.".format(show_inside(idx)),
                             "Keys that exist: {0}".format(keys),
                             "Tip: dict.get({0}) returns null instead of stopping the program.".format(show_inside(idx)))
        except TypeError:
            if isinstance(obj, dict):
                raise _fuji_error("Types", "{0} can't be a dictionary key ({1}).".format(kind_name(idx), show_inside(idx)),
                                 "Tip: a dictionary key is a text, number, bool or tuple.")
            if isinstance(obj, (list, str, tuple)):
                raise _fuji_error("Types", "The position in {0} must be int, but got {1} ({2}).".format(kind_name(obj), kind_name(idx), show_inside(idx)),
                                 "Tip: list[0] is the first item, list[1] the second.")
            raise _fuji_error("Types", "Can't use [ ] on {0} ({1}).".format(kind_name(obj), show_inside(obj)),
                             "Tip: [ ] works on lists, texts and dictionaries.")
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
                field = n.target.member
                if field not in obj.attrs:
                    raise self._type_error(
                        "'{0}' does not have the field '{1}'.".format(obj.type_name, field),
                        "Tip: the fields of '{0}' are: {1}.".format(obj.type_name, ', '.join(obj.attrs)),
                    )
                if obj.fuji_type is not None:
                    kind = self._describe_ann(obj.fuji_type.fields.get(field))
                    self._check_field(obj.fuji_type, field, value,
                                      "Tip: the field '{0}' only holds {1}.".format(field, kind))
                obj.attrs[field] = value
            elif obj is not None:
                if isinstance(obj, (int, float, str, bool, list, dict, tuple, FujiNull, FujiOk, FujiErr)):
                    raise _fuji_error("Runtime", "Can't create the field '{0}' in {1}.".format(n.target.member, kind_name(obj)),
                                     "Tip: fields only exist in a type you declared: type Point { x: int }")
                py_setattr(obj, n.target.member, value)
        elif isinstance(n.target, IndexExpression):
            obj   = self._eval(n.target.obj, env)
            index = self._eval(n.target.index, env)
            if isinstance(obj, list) and (isinstance(index, bool) or not isinstance(index, int)):
                raise _fuji_error("Types", "The position in a list must be int, but got {0} ({1}).".format(kind_name(index), show_inside(index)),
                                 "Tip: list[0] is the first item, list[1] the second.")
            if isinstance(obj, (str, tuple)):
                what = "a text" if isinstance(obj, str) else "a tuple"
                raise _fuji_error(
                    "Runtime", ("Can't change a piece of {0}: it does not change after it is "
                                "created.").format(what),
                    'Tip: build another one with replace, or join the pieces: "x" + s[1:]'
                    if isinstance(obj, str) else "Tip: if you need to change it, use a list: [1, 2]")
            if obj is not None:
                try:
                    if type(obj) in (list, dict):
                        obj[index] = value          # a value of Fuji itself: kept as it is
                    else:
                        obj.__setitem__(index, fuji_to_py(value))
                except AttributeError:
                    pass
                except IndexError:
                    if not isinstance(obj, list):
                        raise
                    raise _fuji_error("Runtime", "Index {0} is out of range (size: {1}).".format(index, len(obj)),
                                     "Tip: to put a new item at the end of the list, use list.push(value).")
                except TypeError:
                    if not isinstance(obj, dict):
                        raise
                    raise _fuji_error("Types", "{0} can't be a dictionary key ({1}).".format(kind_name(index), show_inside(index)),
                                     "Tip: a dictionary key is a text, number, bool or tuple.")
        return value

    def _eval_LambdaExpression(self, n: LambdaExpression, env: Environment):
        # Creates an anonymous FujiFunction for the lambda
        decl = FnDeclaration(
            name=f"<lambda>", params=n.params, body=n.body,
            line=n.line, col=n.col
        )
        return FujiFunction(decl, env, self)

    def _eval_AwaitExpression(self, n: AwaitExpression, env: Environment):
        val = self._eval(n.expr, env)
        if inspect.isawaitable(val):
            return _expect_fn(val)
        return val

    def _eval_ResultPropagate(self, n: ResultPropagate, env: Environment):
        val = self._eval(n.expr, env)
        if isinstance(val, FujiErr):
            raise ResultPropagateSignal(val.value, n.line)
        if isinstance(val, FujiOk):
            return val.value
        return val

    def _eval_ReturnStatement(self, n: ReturnStatement, env: Environment):
        # Allows "x ?? return value": triggers the return of the current function
        value = self._eval(n.value, env) if n.value else NULL
        raise ReturnSignal(value, n.line)

    # ── Pattern matching ────────────────────────────────────────────────────────

    def _match_pattern(self, pattern, subject, env: Environment,
                        bindings: Environment) -> bool:
        """Tries to match *pattern* against *subject*.

        Captured variables are written to *bindings* (a shared Environment).
        *env* is where literal expressions of the pattern are evaluated.
        Returns True if it matched.
        """
        # Or-pattern: list of sub-patterns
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
            klass = FujiOk if pattern.kind == "Ok" else FujiErr
            if not isinstance(subject, klass):
                return False
            return self._match_pattern(pattern.inner, subject.value, env, bindings)

        # Capture pattern: binds the variable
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

        # Pattern by expression (literal, Ok(..), etc.)
        pat_val = self._eval(pattern, env)
        return self._fuji_eq(subject, pat_val)

    # ── Utilities ─────────────────────────────────────────────────────────────

    def _truthy(self, v) -> bool:
        if isinstance(v, bool):
            return v
        if isinstance(v, FujiNull):
            return False
        if isinstance(v, (int, float)):
            return v != 0
        if isinstance(v, (str, list)):
            return len(v) > 0
        # NumPy bool_ (np.bool_): does not inherit from Python's bool
        if hasattr(v, "dtype") and str(v.dtype) in ("bool", "bool8"):
            return bool(v)
        # NumPy numeric scalar: does not inherit from Python's int/float
        if hasattr(v, "dtype") and "int" in str(v.dtype):
            return int(v) != 0
        if hasattr(v, "dtype") and "float" in str(v.dtype):
            return float(v) != 0.0
        return True

    def _equal_or_not(self, op, a, b):
        """The == and != of the program. Between Fuji values it gives true or false; a pandas
        column, a numpy array and a database field answer in their own way (item by item)."""
        if not isinstance(a, FujiNull) and not isinstance(b, FujiNull):
            r = a == b
            if isinstance(r, bool):
                if isinstance(a, bool) != isinstance(b, bool):
                    r = False                                    # 1 == true is false
                return r if op == "==" else not r
            if getattr(r, "shape", None) != ():                  # () = a single value, from numpy
                return r if op == "==" else a != b
        return self._fuji_eq(a, b) == (op == "==")

    def _fuji_eq(self, a, b) -> bool:
        if isinstance(a, bool) != isinstance(b, bool): return False   # 1 == true is false
        if isinstance(a, FujiNull) and isinstance(b, FujiNull): return True
        if isinstance(a, FujiNull) or isinstance(b, FujiNull):  return False
        return bool(a == b)

    def _internal_error(self, e: Exception) -> RuntimeError:
        return RuntimeError(
            ("\n"
             "╔══ FUJI INTERNAL ERROR ══════════════════\n"
             "║  Something broke inside Fuji itself. It is not your code's fault.\n"
             "║  Technical detail, for whoever fixes it: {0}: {1}\n"
             "║  Tip: please report this at https://github.com/NovaDev27/fuji/issues\n"
             "╚═══════════════════════════════════════════").format(type(e).__name__, e)
        )


def _expect_fn(task):
    """await: waits for the task to finish. Each await opens its own asyncio loop, and
    asyncio does not allow one inside another (await inside an async fn): the outer one
    is put aside while the inner one runs."""
    import asyncio
    if asyncio.isfuture(task):                     # asyncio.gather, create_task
        task.cancel()
        raise _fuji_error("Runtime", ("Fuji's await waits for one task at a time: gather and "
                                     "create_task do not work."),
                         "Tip: wait one by one (await a() and then await b()) or use py.threading.")
    if sys.platform == "emscripten":                 # in the browser Python can't stop and wait
        try:
            task.send(None)                        # an async fn of Fuji finishes in the first step
        except StopIteration as end:
            return end.value
        task.close()
        raise _fuji_error("Browser", "Waiting for a library with await does not work in the browser yet.",
                         "Tip: run it in Fuji installed on your computer.")
    from_outside = asyncio._get_running_loop()
    asyncio._set_running_loop(None)
    try:
        return asyncio.run(task)
    finally:
        asyncio._set_running_loop(from_outside)


def _copy(v, done=None):
    """Fuji's .copy(): new lists and dictionaries at every level."""
    done = {} if done is None else done        # id -> copy: g.push(g) does not become an endless loop
    if id(v) in done:
        return done[id(v)]
    if isinstance(v, list):
        new = done[id(v)] = []
        new.extend(_copy(x, done) for x in v)
        return new
    if type(v) is dict:
        new = done[id(v)] = {}
        new.update((k, _copy(x, done)) for k, x in v.items())
        return new
    return v


def _give_name(f, name):
    f.__name__ = name
    f._fuji = True
    return f


# ── Built-ins that convert (a clear message, never a ValueError) ──────────────

def _fuji_len(x):
    if isinstance(x, (str, list, dict, tuple) + _DICT_VIEWS):
        return len(x)
    if hasattr(x, "__len__") and not type(x).__module__.startswith("fuji"):
        try:
            return len(x)                 # a numpy array, a pandas table, a Python set
        except TypeError:
            pass
    raise _fuji_error("Types", ("len() counts the items of a text, list or dictionary, but got {0} "
                               "({1}).").format(kind_name(x), show_inside(x)))


def _fuji_int(x):
    if x is None or isinstance(x, FujiNull):
        return 0
    try:
        return int(x)
    except OverflowError:
        raise _fuji_error("Conversion", "Can't turn {0} into int: it is not a number.".format(show(x))) from None
    except (ValueError, TypeError):
        if isinstance(x, float):
            raise _fuji_error("Conversion", "'not a number' (NaN) can't become int.") from None
        if isinstance(x, str):
            if "," in x:
                tip = 'Tip: Fuji uses a dot for decimals: "3.5", not "3,5".'
            elif x.strip().replace(".", "", 1).lstrip("-").isdigit():
                tip = "Tip: for a number with decimals use float(text) and then int()."
            else:
                tip = 'Tip: only text that is a whole number becomes int, like "42".'
            raise _fuji_error("Conversion", "Can't turn {0} into int.".format(show_inside(x)), tip)
        raise _fuji_error("Conversion", "Can't turn {0} into int.".format(kind_name(x)))


def _fuji_to_float(x):
    if x is None or isinstance(x, FujiNull):
        return 0.0
    try:
        return float(x)
    except (ValueError, TypeError):
        if isinstance(x, str):
            tip = ('Tip: Fuji uses a dot for decimals: "3.5", not "3,5".'
                    if "," in x else 'Tip: only text that is a number becomes float, like "3.5".')
            raise _fuji_error("Conversion", "Can't turn {0} into float.".format(show_inside(x)), tip)
        raise _fuji_error("Conversion", "Can't turn {0} into float.".format(kind_name(x)))


def _fuji_range(*a):
    if not a or len(a) > 3:
        raise _fuji_error("Runtime", "range() takes 1 to 3 numbers, but got {0}.".format(len(a)),
                         "Example: range(10), range(1, 11), range(0, 10, 2)")
    a = tuple(int(x) if isinstance(x, float) and x.is_integer() else x for x in a)
    for x in a:
        if not (isinstance(x, int) and not isinstance(x, bool)):
            raise _fuji_error("Types", "range() takes whole numbers, but got {0} ({1}).".format(kind_name(x), show_inside(x)), "Example: range(10), range(1, 11)")
    if len(a) == 3 and a[2] == 0:
        raise _fuji_error("Runtime", "The step of range() can't be 0: it would never reach the end.",
                         "Example: range(0, 10, 2) counts by twos.")
    return list(range(*a))


def _fuji_slice(*a):
    if len(a) > 3:
        raise _fuji_error("Runtime", "A slice has up to 3 parts (start, end, step), but got {0}.".format(len(a)))
    a = tuple(None if isinstance(x, FujiNull) else x for x in a)
    for x in a:
        if x is not None and not (isinstance(x, int) and not isinstance(x, bool)):
            raise _fuji_error("Types", "The limits of a slice must be int, but got {0} ({1}).".format(kind_name(x), show_inside(x)), "Example: list[1:3], text[:5]")
    if len(a) == 3 and a[2] == 0:
        raise _fuji_error("Runtime", "The step of a slice can't be 0.", ("Example: list[::2] takes every other "
                                                                        "item."))
    return slice(*a)


# ── Test helper ───────────────────────────────────────────────────────────────

class _Expectation:
    def __init__(self, value):
        self.value = value

    def to_be(self, expected):
        got, wanted = self.value, expected
        if got is None: got = NULL                   # None from a Python library = null
        if wanted is None: wanted = NULL
        if got != wanted and not (isinstance(got, FujiNull) and isinstance(wanted, FujiNull)):
            raise _fuji_error("Test",
                             "Expected: {0}".format(show_inside(expected)),
                             "Got:      {0}".format(show_inside(self.value)))
        return self
    to_be._fuji = True        # called directly, without the Python library converter
    ser = to_be               # name used before 2.0
