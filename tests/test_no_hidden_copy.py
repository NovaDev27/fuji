"""tests/test_no_hidden_copy.py — Changing what came out of a list or dictionary changes the original
The methods that come from Python (get, values, append, setdefault...) and the
slice went through the library converter, which copies lists and dictionaries:
`d.get("a").push(2)` changed nothing, with no error, and `l.append(null)` stored
Python's None, which isn't equal to null.
Runs with pytest or directly: python tests/test_no_hidden_copy.py
"""
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer       import Lexer
from fuji.parser      import Parser
from fuji.interpreter import Interpreter, FujiOutput


def run(src):
    prog = Parser(Lexer(src).tokenize()).parse()
    out  = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(prog)
    return out.getvalue().strip()


def error(src) -> str:
    try:
        out = run(src)
    except RuntimeError as e:
        return str(e)
    raise AssertionError(f"expected an error, but it ran and showed: {out}")


def check(cases):
    for src, expected in cases:
        out = run(src)
        assert out == expected, f"{src}\nexpected {expected}\ncame     {out}"


# ── What comes out of the dictionary and the list is the item itself ──────────

def test_reading_from_the_dictionary_does_not_copy():
    check([
        ('let d = {"a": [1]}\nd.get("a").push(2)\nprint(d)',                    '{"a": [1, 2]}'),
        ('let d = {"a": [1]}\nd.a.push(2)\nprint(d)',                           '{"a": [1, 2]}'),
        ('let d = {"a": [1]}\nfor v in d.values() { v.push(2) }\nprint(d)',     '{"a": [1, 2]}'),
        ('let d = {"a": [1]}\nfor k, v in d.items() { v.push(2) }\nprint(d)',   '{"a": [1, 2]}'),
        ('let p = []\nlet d = {}\nd.get("a", p).push(2)\nprint(p)',             '[2]'),
        ('let l = [1]\nlet d = {"a": l}\nd.pop("a").push(2)\nprint(l, d)',      '[1, 2] {}'),
        ('let r = Ok({"a": {"b": 1}})\nr.value.a["b"] = 5\nprint(r)',           'Ok({"a": {"b": 5}})'),
    ])


def test_setdefault_builds_groups():
    check([(
        'let d = {}\nfor n in ["ana", "ari", "bea"] { d.setdefault(n[0], []).push(n) }\nprint(d)',
        '{"a": ["ana", "ari"], "b": ["bea"]}')])


def test_storing_in_the_list_or_dictionary_does_not_copy():
    for store in ("g.append(l)", "g.insert(0, l)", "g.extend([l])", "g.push(l)"):
        check([(f"let g = []\nlet l = [1]\n{store}\nl.push(2)\nprint(g)", "[[1, 2]]")])
    check([('let l = [1]\nlet d = {}\nd.update({"a": l})\nl.push(2)\nprint(d)', '{"a": [1, 2]}')])


def test_slice_brings_the_same_items():
    check([
        ("let g = [[1], [2], [3]]\nfor l in g[1:] { l.push(9) }\nprint(g)", "[[1], [2, 9], [3, 9]]"),
        ("let g = [1, 2, 3]\nlet f = g[:]\nf.push(4)\nprint(g, f)",         "[1, 2, 3] [1, 2, 3, 4]"),
    ])


def test_map_and_filter_get_the_item_itself():
    check([
        ("let g = [[1], [2]]\ng.map(|l| l.push(9))\nprint(g)",              "[[1, 9], [2, 9]]"),
        ("let g = [[1], [2]]\nlet m = g.map(|l| l)\nm[0].push(9)\nprint(g)", "[[1, 9], [2]]"),
        ("print([1, 2].filter(|x| null))",                                   "[]"),
    ])


def test_copy_still_separates_everything():
    check([
        ("let g = [[1]]\nlet c = g.copy()\nc[0].push(9)\nprint(g, c)", "[[1]] [[1, 9]]"),
        ('let d = {"a": {"b": [1]}}\nlet c = d.copy()\nc["a"]["b"].push(2)\nprint(d, c)',
         '{"a": {"b": [1]}} {"a": {"b": [1, 2]}}'),
        ("let g = [1]\ng.push(g)\nlet c = g.copy()\nc.push(2)\nprint(len(g), len(c), len(c[1]))", "2 3 3"),
    ])


# ── stored null is still null ─────────────────────────────────────────────────

def test_stored_null_equals_null():
    check([
        ("let g = []\ng.append(null)\nprint(g[0] == null)",               "true"),
        ("let g = []\ng.insert(0, null)\nprint(g[0] == null)",            "true"),
        ('let d = {}\nd.update({"a": null})\nprint(d["a"] == null)',      "true"),
        ('let d = {}\nd.setdefault("a")\nprint(d["a"] == null)',          "true"),
        ('let d = {}.fromkeys(["a"])\nprint(d["a"] == null)',             "true"),
        ("let m = [1].map(|x| null)\nprint(m[0] == null)",                "true"),
        ("print([1, null].count(null), [1, null].index(null))",           "1 1"),
        ("print((1, null).count(null), (1, null).index(null))",           "1 1"),
        ("let g = [1, null]\ng.remove(null)\nprint(g)",                   "[1]"),
        ('let d = {null: 1}\nprint(d.get(null))',                         "1"),
    ])


def test_python_methods_stay_the_same():
    check([
        ("let g = [[2], [1]]\ng.sort(key = |x| x[0])\nprint(g)",          "[[1], [2]]"),
        ("let g = [1, 2]\ng.sort(reverse = true)\nprint(g)",              "[2, 1]"),
        ("let g = [2, 1]\ng.sort(key = null)\nprint(g, g.reverse())",     "[2, 1] null"),
        ('let d = {"a": 1}\nlet k = d.keys()\nk.push("z")\nprint(k, d, type(k), d.items())',
         '["a", "z"] {"a": 1} List [("a", 1)]'),
        ('print({}.get, [1].append, type({}.get))',                       "<fn get> <fn append> fn"),
    ])


# ── A dictionary that changes inside its own for ──────────────────────────────

def test_changing_the_dictionary_inside_the_for():
    check([
        ('let d = {"a": 1, "b": 2}\nfor k in d { d.pop(k) }\nprint(d)',            "{}"),
        ('let d = {"a": 1}\nfor k, v in d { d[k + "x"] = v }\nprint(d)',           '{"a": 1, "ax": 1}'),
    ])


# ── A value that contains itself ──────────────────────────────────────────────

def test_showing_a_value_that_contains_itself():
    check([
        ("let g = [1]\ng.push(g)\nprint(g)",                             "[1, [...]]"),
        ('let d = {}\nd["d"] = d\nprint(d)',                             '{"d": {...}}'),
        ("let g = [1]\ng.push(Ok(g))\nprint(g)",                         "[1, Ok([...])]"),
        ("let l = [1]\nprint([l, l])",                                   "[[1], [1]]"),
    ])


# ── A program error isn't an "error inside Fuji itself" ───────────────────────

def test_errors_explain():
    for src, piece in [
        ('let d = {"a": 1}\nd.pop("z")',      'The key "z" does not exist'),
        ("{}.popitem()",                      "the dictionary is empty"),
        ("let g = [1]\ng.remove(7)",          "did not find 7"),
        ("[1].index(7)",                      "did not find 7"),
        ("(1, 2).index(7)",                   "did not find 7"),
        ('"a".index("z")',                    'did not find "z"'),
        ('"a-b".split("")',                   "empty separator"),
        ('"a".encode("xx")',                  "xx"),
        ('let g = [1, "a", null]\ng.sort()',  "int, str, null"),
    ]:
        msg = error(src)
        assert piece in msg, f"{src}\nmissing '{piece} in {msg}"
        assert "Fuji itself" not in msg, msg


if __name__ == "__main__":
    failures = 0
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            try:
                test()
                print(f"ok     {name}")
            except (AssertionError, RuntimeError) as e:
                failures += 1
                print(f"FAILED {name}: {e}")
    sys.exit(1 if failures else 0)
