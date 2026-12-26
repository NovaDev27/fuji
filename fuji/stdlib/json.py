"""
fuji/stdlib/json.py: JSON with Result
Returns Ok(value) or Err(message).
"""
import json as _json
from ..legacy import add_old_names as _add_old_names
from fuji.interpreter import FujiOk, FujiErr, kind_name
from fuji.bridges.python_bridge import py_to_fuji, fuji_to_py

_REASONS = {
    "Expecting property name enclosed in double quotes": "the key must be in double quotes",
    "Expecting value": "expected a value (text, number, list, object, true, false or null)",
    "Expecting ',' delimiter": "a comma is missing",
    "Expecting ':' delimiter": "a ':' is missing between the key and the value",
    "Unterminated string starting at": "a text opened quotes and did not close them",
    "Extra data": "there is something left after the end of the JSON",
    "Invalid control character at": "there is a line break or tab inside a text",
}


def parse(s: str) -> object:
    if not isinstance(s, str):
        return FujiErr("json.parse: needs a text, but got {0}".format(kind_name(s)))
    try:
        return FujiOk(py_to_fuji(_json.loads(s)))
    except _json.JSONDecodeError as e:
        reason = _REASONS.get(e.msg, "the text is not valid JSON")
        return FujiErr("json.parse: {0} (line {1}, column {2})".format(reason, e.lineno, e.colno))


def to_json(v) -> object:
    try:
        return FujiOk(_json.dumps(fuji_to_py(v), ensure_ascii=False))
    except (TypeError, ValueError):
        return FujiErr(("json.to_json: {0} can't become JSON (only text, number, bool, null, list "
                        "and dictionary)").format(kind_name(v)))


def _no_single_form(v):
    """Name of the first value that has no single canonical form, or None."""
    if isinstance(v, float):
        return "number with a decimal point"
    if isinstance(v, dict):
        for k, x in v.items():
            if not isinstance(k, str):
                return "dictionary key that is not a text"
            bad = _no_single_form(x)
            if bad:
                return bad
    elif isinstance(v, list):
        for x in v:
            bad = _no_single_form(x)
            if bad:
                return bad
    elif not (v is None or isinstance(v, (str, int, bool))):
        return "value that is not a text, number, bool, null, list or dictionary"
    return None


def canonical(v) -> object:
    """JSON in canonical form: keys in order, no spaces, accents as they are.

    The same value always gives the same text, on any machine, so the result can be
    hashed or signed. Decimals are not accepted (0.1 can be written in more than one
    way): use a whole number or a text.
    """
    py = fuji_to_py(v)
    bad = _no_single_form(py)
    if bad:
        return FujiErr(("json.canonical: {0} has no single canonical form (use text, whole "
                        "number, bool, null, list and dictionary)").format(bad))
    return FujiOk(_json.dumps(py, ensure_ascii=False, sort_keys=True, separators=(",", ":")))


MODULE = {
    "parse":    parse,
    "to_json":  to_json,
    "canonical": canonical,
}

_add_old_names(globals())          # names from before 2.0 (fuji/legacy.py)
