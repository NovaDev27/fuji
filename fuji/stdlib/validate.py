"""
fuji/stdlib/validate.py: checks on typed-in values, with Result

Functions:
    validate.email(text)          → Result<str, str>
    validate.positive_number(v)   → Result<float, str>
    validate.min_length(text, n)  → Result<str, str>

Each one returns Ok(value) if it is valid, or Err(message) if not.

In Fuji:
    import fuji.validate
    let r = fuji.validate.email("user@example.com")?
"""
import re as _re
from ..legacy import add_old_names as _add_old_names
from fuji.interpreter import FujiOk, FujiErr

_EMAIL_RE = _re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")


def email(text: str) -> object:
    if text is None or not isinstance(text, str):
        return FujiErr("The input must be a text")
    if _EMAIL_RE.match(text):
        return FujiOk(text)
    return FujiErr("'{0}' is not a valid email".format(text))


def positive_number(value) -> object:
    if value is None or not isinstance(value, (int, float)):
        return FujiErr("The input must be a number")
    if isinstance(value, bool):
        return FujiErr("The input must be a number")
    if value > 0:
        return FujiOk(float(value))
    return FujiErr("{0} is not a positive number".format(value))


def min_length(text: str, n: int) -> object:
    if text is None or not isinstance(text, str):
        return FujiErr("The input must be a text")
    if n is None or not isinstance(n, int):
        return FujiErr("The limit must be a whole number")
    if len(text) >= n:
        return FujiOk(text)
    if n == 1:
        return FujiErr("The text can't be empty")
    return FujiErr("The text must have at least {0} character(s), it has {1}".format(n, len(text)))


MODULE = {
    "email": email,
    "positive_number": positive_number,
    "min_length": min_length,
}

_add_old_names(globals())          # names from before 2.0 (fuji/legacy.py)
