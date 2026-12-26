"""tests/test_result_value.py — .value of Ok and Err is the value itself, not a copy
`r.value["b"] = 2` didn't change r and gave no error: .value went through the
Python library converter, which builds another list (or dictionary) on each read.
Runs with pytest or directly: python tests/test_result_value.py
"""
import io
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer       import Lexer
from fuji.parser      import Parser
from fuji.interpreter import Interpreter, FujiOutput


def run(src):
    prog = Parser(Lexer(src).tokenize()).parse()
    out  = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(prog)
    return out.getvalue().strip()


def on_all(src, expected):
    """The same program with Ok and Err."""
    for kind in ("Ok", "Err"):
        for field in ("value", "value"):
            out = run(src.replace("KIND", kind).replace("FIELD", field))
            right = expected.replace("KIND", kind)
            assert out == right, f"{kind}.{field}: expected {right}, got {out}"


# ── Writing through .value ────────────────────────────────────────────────────

def test_writing_a_new_key_and_changing_a_key():
    on_all("""
let r = KIND({"a": 1})
r.FIELD["b"] = 2
r.FIELD["a"] = 10
print(r)
""", 'KIND({"a": 10, "b": 2})')


def test_writing_a_list_position():
    on_all("""
let r = KIND([1, 2])
r.FIELD[0] = 9
print(r)
""", "KIND([9, 2])")


def test_writing_in_nested_list_and_dictionary():
    on_all("""
let r = KIND({"x": {"y": [1, 2]}, "l": [{"n": 1}, [0]]})
r.FIELD["x"]["y"][0] = 7
r.FIELD["x"]["z"] = 8
r.FIELD["l"][0]["n"] = 9
r.FIELD["l"][1].push(1)
print(r)
""", 'KIND({"x": {"y": [7, 2], "z": 8}, "l": [{"n": 9}, [0, 1]]})')


def test_result_inside_a_result():
    on_all("""
let r = KIND(Ok([1]))
r.FIELD.FIELD.push(2)
print(r)
""", "KIND(Ok([1, 2]))")


# ── Keeping .value in a variable ──────────────────────────────────────────────

def test_variable_is_the_same_object():
    on_all("""
let original = {"a": 1}
let r = KIND(original)
let v = r.FIELD
v["c"] = 3
print(r)
print(original)
""", 'KIND({"a": 1, "c": 3})\n{"a": 1, "c": 3}')


# ── Methods that change the list or the dictionary ────────────────────────────

def test_push_pop_e_sort():
    on_all("""
let r = KIND([3, 1, 2, 5])
r.FIELD.pop()
r.FIELD.push(0)
r.FIELD.sort()
print(r)
""", "KIND([0, 1, 2, 3])")


def test_sort_and_update_inside_the_dictionary():
    on_all("""
let r = KIND({"l": [2, 1]})
r.FIELD["l"].sort()
r.FIELD.update({"k": 1})
print(r)
""", 'KIND({"l": [1, 2], "k": 1})')


# ── What the copy did that was useful remains: Python's null becomes Fuji's null ──

def test_missing_cell_in_the_csv_is_still_null():
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "t.csv").replace("\\", "/")
        with open(path, "w", encoding="utf-8") as f:
            f.write("a,b\n1\n")
        assert run(f"""
import fuji.io
let r = fuji.io.read_csv("{path}")
print(r.value[0]["b"], r.value[0]["b"] == null)
print(r)
match r {{
    Ok(lines) -> print(lines[0]["b"] == null)
    Err(e) -> print(e)
}}
""") == 'null true\nOk([{"a": "1", "b": null}])\ntrue'


def test_simple_value_and_null():
    on_all("""
print(KIND(null).FIELD, KIND(1).FIELD, KIND("a").FIELD, KIND(null).FIELD == null)
""", "null 1 a true")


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
