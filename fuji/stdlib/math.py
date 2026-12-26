"""fuji/stdlib/math.py: math with numbers and with measures (fuji.math)."""

import math as _math

from .units import Measure, _is_number, _format


def _error(*lines):
    body = "\n".join(f"║  {l}" for l in lines)
    return RuntimeError(
        ("\n"
         "╔══ FUJI ERROR — Math ══════════════════════\n"
         "{0}\n"
         "╚═══════════════════════════════════════════").format(body))


def _extreme(account, function):
    def f(*items):
        if not items or (len(items) == 1 and isinstance(items[0], (list, tuple)) and not items[0]):
            raise _error("{0}() needs at least one value, and the list is empty.".format(function),
                        "Tip: check first with  if len(list) > 0 { ... }")
        return account(*items)
    f.__name__ = function
    return f


def _number(x, function):
    if isinstance(x, Measure):
        raise _error(
            "{0}() takes a number without a unit, but got {1}.".format(function, x),
            "Tip: divide by the unit first, e.g. {0}(x / (1 {1})).".format(function, x.unit))
    if not _is_number(x):
        raise _error("{0}() takes a number, but got {1}.".format(function, _show(x)))
    return x


def _show(x):
    return '"{0}" (text)'.format(x) if isinstance(x, str) else _format(x)


def sqrt(x):
    """Square root. Of a measure too: the root of 400 m2/s2 is 20 m/s."""
    if isinstance(x, Measure):
        return x.root()
    if _number(x, "sqrt") < 0:
        raise _error(
            "The square root of {0} does not exist in the real numbers.".format(_format(x)),
            "Tip: check the sign of the math that came before.")
    return _math.sqrt(x)


def exp(x):
    try:
        return _math.exp(_number(x, "exp"))
    except OverflowError:
        raise _error("exp({0}) got too big for Fuji to calculate.".format(_format(x))) from None


def _log(x, function, account):
    if _number(x, function) <= 0:
        raise _error("{0}() only exists for numbers greater than zero, but got {1}.".format(function, _format(x)))
    return account(x)


def log(x):
    """Logaritmo natural (base e)."""
    return _log(x, "log", _math.log)


def log10(x):
    """Base 10 logarithm."""
    return _log(x, "log10", _math.log10)


def sum(items):
    """Adds up a list of numbers, or of measures of the same kind."""
    if not isinstance(items, (list, tuple)):
        raise _error("sum() takes a list.", "Example: fuji.math.sum([1, 2, 3])")
    if not items:
        return 0
    for x in items:
        if not isinstance(x, Measure) and not _is_number(x):
            raise _error(
                "sum() only adds numbers or measurements, but the list has {0}.".format(_show(x)),
                "Tip: if the text is a number, convert it first with float(text).")
    total = items[0]
    for x in items[1:]:
        total = total + x
    return total


MODULE = {
    "abs":   abs,
    "min":   _extreme(min, "min"),
    "max":   _extreme(max, "max"),
    "sum":   sum,
    "pow":   pow,
    "sqrt":  sqrt,
    "exp":   exp,
    "log":   log,
    "log10": log10,
    "floor": _math.floor,
    "ceil":  _math.ceil,
    "round": round,
    "PI":    _math.pi,
    "E":     _math.e,
}
