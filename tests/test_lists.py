"""tests/test_lists.py — A list inside a list is the same list, and it is fast
1. `grid[0][1] = 5` changes the grid (it used to change nothing, with no error).
2. Storing one list inside another stores the same list, not a copy.
3. `l[0] = null` stores a real null (trap: reading without a copy can't bring None).
4. `l[5] = 3` outside the size is a program error that explains, not an internal error.
5. `len`, `push`, `map` and the other built-ins don't go through the Python
   library converter: it copied the whole list on every call, and a
   `while i < len(l)` over a 300-item list took 9 s (now ~1 s).
"""
import io
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fuji.interpreter as interpreter
from fuji.lexer       import Lexer
from fuji.parser      import Parser
from fuji.interpreter import Interpreter, FujiOutput


def run(src):
    prog = Parser(Lexer(src).tokenize()).parse()
    out  = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(prog)
    return out.getvalue().strip()


def error(src) -> str:
    with pytest.raises(RuntimeError) as exc:
        run(src)
    return str(exc.value)


# ── A list inside a list ──────────────────────────────────────────────────────

def test_matrix_changes_through_the_double_index():
    assert run("""
let grade = [[0, 0], [0, 0]]
grade[0][1] = 5
print(grade)
""") == "[[0, 5], [0, 0]]"


def test_row_read_from_the_matrix_is_the_same_list():
    assert run("""
let grade = [[0, 0], [0, 0]]
let line = grade[1]
line[0] = 7
print(grade)
""") == "[[0, 0], [7, 0]]"


def test_push_on_the_inner_list():
    assert run("""
let g = [[1]]
g[0].push(2)
print(g)
""") == "[[1, 2]]"


def test_push_stores_the_same_list():
    assert run("""
let sub = [1]
let big = []
big.push(sub)
sub.push(2)
print(big)
""") == "[[1, 2]]"


def test_assigning_a_list_by_index_stores_the_same_list():
    assert run("""
let line = [0]
let g = [[9]]
g[0] = line
line.push(1)
print(g)
""") == "[[0, 1]]"


def test_dictionary_inside_a_list():
    assert run("""
let d = {"a": 1}
let ld = []
ld.push(d)
d["b"] = 2
print(ld)
""") == '[{"a": 1, "b": 2}]'


# ── null inside a list ───────────────────────────────────────────────────────

def test_null_stored_by_index_is_still_null():
    assert run("""
let l = [1, 2]
l[0] = null
print(l[0] == null)
print(l)
""") == "true\n[null, 2]"


def test_null_stored_by_push_is_still_null():
    assert run("""
let l = []
l.push(null)
print(l[0] == null)
""") == "true"


# ── Index errors when writing ────────────────────────────────────────────────

def test_writing_outside_the_size_is_a_program_error():
    msg = error("let l = [1, 2]\nl[5] = 3")
    assert "INTERNAL ERROR" not in msg
    assert "out of range (size: 2)" in msg
    assert "push" in msg


def test_writing_with_a_bool_position():
    msg = error("let l = [1, 2]\nl[true] = 3")
    assert "must be int, but got bool" in msg


def test_writing_with_a_text_position():
    msg = error('let l = [1, 2]\nl["a"] = 3')
    assert "must be int, but got str" in msg


def test_a_list_can_not_be_a_key_when_writing():
    msg = error("let d = {}\nd[[1]] = 3")
    assert "can't be a dictionary key" in msg


def test_negative_index_still_works():
    assert run("let l = [1, 2]\nl[-1] = 9\nprint(l)") == "[1, 9]"


# ── Built-ins don't go through the Python library converter ──────────────────

def test_built_ins_do_not_use_the_converter(monkeypatch):
    def forbidden(*a, **k):
        raise AssertionError("a Fuji built-in went through py_call")
    monkeypatch.setattr(interpreter, "py_call", forbidden)
    assert run("""
let l = [3, 1, 2]
l.push(4)
let double = l.map(|x| x * 2).filter(|x| x > 2)
let s = "a b"
print(len(l), len(double), l.first(), l.last(), l.contains(3))
print(str(range(3)), int("7"), float("1.5"), type(l))
print(s.upper(), s.split(" "), s.len())
""") == ("4 3 3 4 true\n"
         "[0, 1, 2] 7 1.5 List\n"
         'A B ["a", "b"] 3')


def test_python_library_function_is_still_converted():
    # import py.* still goes through the converter: null becomes None and comes back null.
    assert run("""
import py.json
print(py.json.dumps([1, null]))
""") == "[1, null]"


def test_expect_null_inside_the_test():
    # expect() is called directly and .to_be() too: null has to match null.
    assert run("""
let l = []
expect(l.pop()).to_be(null)
expect(null).to_be(null)
print("ok")""") == "ok"
    msg = error("expect(1).to_be(null)")
    assert "Expected: null" in msg


def test_built_ins_treat_null_as_before():
    # Now they get Fuji's own null (not Python's None): nothing changes for the user.
    assert run("""
print(bool(null), bool([]), bool(""), bool(0), bool([0]), bool("a"))
print(type(null), str(null), Ok(null), len([null]))
""") == "false false false false true true\nnull null Ok(null) 1"
