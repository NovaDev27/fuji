"""
fuji/bridges/python_bridge.py: the bridge between Python and Fuji

What it does:
  1. Imports any Python module by name.
  2. Converts values both ways (None and NULL, dictionaries, lists...).
  3. Reads and calls members of Python objects, converting automatically.

How the interpreter uses it:
    from fuji.bridges.python_bridge import (
        import_py_module, build_py_module_tree,
        py_getattr, py_setattr, py_call,
        py_to_fuji, fuji_to_py,
    )
"""

import importlib
import sys


# ── Lazy imports (avoid a circle: interpreter → bridge → interpreter) ───────

_MOD = None                 # fuji.interpreter, kept after the first use

def _interp(attr: str):
    global _MOD
    if _MOD is None:
        import fuji.interpreter as _i
        _MOD = _i
    return getattr(_MOD, attr)


# ── Importing modules ───────────────────────────────────────────────────────

def import_py_module(name: str):
    """Imports any Python module by its fully qualified name.

    Args:
        name: "os.path", "numpy", "sklearn.linear_model", etc.

    Returns:
        The Python module (the real module object).

    Raises:
        RuntimeError: module not found, or an error while importing it.
    """
    try:
        return importlib.import_module(name)
    except ImportError as e:
        raise RuntimeError(_import_error(name, e)) from e


def _import_error(name: str, e: ImportError) -> str:
    """The message for an `import py.x` that did not work."""
    missing = getattr(e, "name", None) or name
    lines = ["Python module '{0}' was not found.".format(name)]
    if not isinstance(e, ModuleNotFoundError):
        lines = ["Python module '{0}' exists, but it did not load: {1}".format(name, e)]
    elif missing.split(".")[0] != name.split(".")[0]:
        lines.append("It needs the module '{0}', which is not installed.".format(missing))
    if getattr(sys, "frozen", False):
        # Executable (PyInstaller): only Python's standard library comes with it and there is no
        # pip.
        lines.append("Fuji installed without Python only includes Python's standard library.")
        lines.append("Tip: to use libraries like numpy or pandas, install Fuji")
        lines.append("with Python (see Installation in the README) and run it from there.")
    else:
        lines.append("Tip: install it with 'pip install {0}'.".format(missing.split('.')[0]))
    body = "".join(f"║  {l}\n" for l in lines)
    return (("\n"
             "╔══ FUJI ERROR — Python Bridge ═══════════════\n"
             "{0}╚═══════════════════════════════════════════════").format(body))


def build_py_module_tree(path: list[str]):
    """Imports a Python module and builds a tree of FujiModule.

    For path = ["py", "os", "path"]:
        imports "os.path"
        returns FujiModule("py", {"os": FujiModule("os", {"path": FujiModule("path", py_module=<module os.path>)})})

    For path = ["os"] (direct import):
        imports "os"
        returns FujiModule("os", py_module=<module os>)

    For path = ["py", "numpy"]:
        imports "numpy"
        returns FujiModule("py", {"numpy": FujiModule("numpy", py_module=<module numpy>)})
    """
    mod_name = ".".join(path[1:] if path[0] == "py" else path)
    py_mod = import_py_module(mod_name)
    FujiModule = _interp("FujiModule")
    path_len = len(path)
    current = FujiModule(path[-1], py_module=py_mod)
    for i in range(path_len - 2, -1, -1):
        current = FujiModule(path[i], {path[i + 1]: current})
    return current


# ── Members of Python objects ────────────────────────────────────────────────

def py_getattr(obj, name: str):
    """Reads an attribute of a Python object, converting the value.

    The result goes through py_to_fuji(): None becomes NULL, and so on.
    """
    val = getattr(obj, name)
    return py_to_fuji(val)


def py_setattr(obj, name: str, value):
    """Sets an attribute of a Python object, converting the value."""
    setattr(obj, name, fuji_to_py(value))


def py_call(obj, *args, **kwargs):
    """Calls a Python callable, converting values both ways.

    1. Converts the arguments from Fuji to Python (fuji_to_py)
    2. Calls it
    3. Converts the result from Python to Fuji (py_to_fuji)
    """
    py_args = tuple(fuji_to_py(a) for a in args)
    py_kwargs = {k: fuji_to_py(v) for k, v in kwargs.items()}
    result = obj(*py_args, **py_kwargs)
    return py_to_fuji(result)


def py_call_method(obj, method_name: str, *args):
    """Reads a method and calls it in one step."""
    method = getattr(obj, method_name)
    return py_call(method, *args)


# ── Converting values both ways ─────────────────────────────────────────────

def py_to_fuji(value):
    """Converts a Python value to the way Fuji represents it.

    Rules:
        None                         → NULL (FujiNull)
        list                         → list (recursive)
        dict (exact, not a subclass) → dict (recursive)
        int | float | str | bool     → kept (same type)
        tuple                        → kept (useful for numpy/pandas
                                       indexing through tup())
        anything else                → kept as an opaque reference

    Opaque references keep the identity of the Python object, so its methods
    and attributes stay available through the bridge.
    Tuples are NOT converted to lists, so that ``tup(a,b)`` keeps working as an
    index for numpy/pandas (e.g. mat[0,1]).
    Subclasses of dict (e.g. sklearn's Bunch) are not converted because they
    support access by attribute (bunch.data).
    """
    if value is None:
        return _interp("NULL")
    if isinstance(value, (int, float, str, bool)):
        return value
    if isinstance(value, list):
        return [py_to_fuji(v) for v in value]
    if isinstance(value, (type({}.keys()), type({}.values()), type({}.items()))):
        return [py_to_fuji(v) for v in value]      # d.keys() is a list in Fuji
    if type(value) is dict:
        return {py_to_fuji(k): py_to_fuji(v) for k, v in value.items()}
    # Opaque references stay as they are (arrays, DataFrames, modules, tuples, subclasses of
    # dict such as sklearn's Bunch...)
    return value


_SIMPLE = frozenset((int, float, str, bool))   # go straight through, with no conversion

def fuji_to_py(value):
    """Converts a Fuji value to the way Python represents it.

    Rules:
        FujiNull           → None
        list               → list (recursive)
        dict               → dict (recursive)
        int|float|str|bool → kept
        anything else      → kept (opaque reference)
    """
    if type(value) in _SIMPLE:
        return value
    FN = _interp("FujiNull")
    if isinstance(value, FN):
        return None
    if isinstance(value, (int, float, str, bool)):
        return value
    if isinstance(value, list):
        return [fuji_to_py(v) for v in value]
    if isinstance(value, dict):
        return {fuji_to_py(k): fuji_to_py(v) for k, v in value.items()}
    # Opaque reference: goes straight through
    return value
