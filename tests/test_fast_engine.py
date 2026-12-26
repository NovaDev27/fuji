"""tests/test_fast_engine.py — The faster engine doesn't change what a program does
Phase 2 of the engine (2026-12-17):
1. A block that declares nothing runs in the outer scope (no new Environment).
   A name created with let inside if/while/for still doesn't leak.
2. for reuses a scope only when the body has no lambda or fn: a lambda created
   in the for still keeps the value of that turn.
3. and/or stop midway: "x != null and x.value > 1" doesn't reach x.value.
4. int/float math on a fast path: bool still gives an error.
5. An error inside a block still says the right line.
"""
import io
import os
import sys

import pytest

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
    with pytest.raises(RuntimeError) as exc:
        run(src)
    return str(exc.value)


# ── Scope ─────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("src", [
    "if true { let a = 1 }\nprint(a)",
    "let i = 0\nwhile i < 2 { let a = i\n i = i + 1 }\nprint(a)",
    "for i in range(2) { let a = i }\nprint(a)",
    "loop { let a = 1\n break }\nprint(a)",
])
def test_let_inside_the_block_does_not_leak(src):
    assert "'a' does not exist" in error(src)


def test_for_variable_does_not_leak():
    assert "'i' does not exist" in error("for i in range(3) { print(i) }\nprint(i)")


def test_block_without_let_changes_the_outer_variable():
    assert run("""
let total = 0
let i = 0
while i < 5 {
    if i % 2 == 0 { total = total + i } else { total = total - 1 }
    i = i + 1
}
for k in range(3) { total = total + k }
print(total)
""") == "7"


def test_let_with_the_same_name_inside_if_hides_the_outer_one():
    assert run("""
let x = 1
if true {
    let x = 2
    print(x)
}
print(x)
""") == "2\n1"


def test_lambda_in_the_for_keeps_the_value_of_the_turn():
    assert run("""
let fs = []
for i in range(3) { fs.push(|| i * 10) }
print(fs.map(|f| f()))
""") == "[0, 10, 20]"


def test_fn_in_the_for_keeps_the_value_of_the_turn():
    assert run("""
let fs = []
for i in range(3) {
    fn f() { return i }
    fs.push(f)
}
print(fs.map(|f| f()))
""") == "[0, 1, 2]"


def test_lambda_inside_an_if_in_the_for():
    assert run("""
let fs = []
for i in range(3) {
    if i > 0 { fs.push(|| i) }
}
print(fs.map(|f| f()))
""") == "[1, 2]"


def test_break_and_continue_with_a_reused_scope():
    assert run("""
let total = 0
for i in range(10) {
    if i == 7 { break }
    if i % 2 == 0 { continue }
    total = total + i
}
print(total)
""") == "9"


def test_for_with_two_names():
    assert run("""
let d = {"a": 1, "b": 2}
let s = 0
for k, v in d { s = s + v }
print(s)
""") == "3"


def test_recursion_still_has_its_own_scope():
    assert run("""
fn fat(n) {
    if n <= 1 { return 1 }
    return n * fat(n - 1)
}
print(fat(10))
""") == "3628800"


# ── and / or ──────────────────────────────────────────────────────────────────

def test_and_stops_midway():
    assert run("""
let x = null
if x != null and x.value > 1 { print("a") } else { print("b") }
""") == "b"


def test_or_stops_midway():
    assert run("""
fn noise() {
    print("called")
    return true
}
print(true or noise())
print(false and noise())
print(false or noise())
""") == "true\nfalse\ncalled\ntrue"


def test_and_or_return_bool():
    assert run("print(1 and 2, 0 or \"\", [] or [1])") == "true false true"


# ── Math on the fast path ─────────────────────────────────────────────────────

def test_number_math():
    assert run("print(7 + 2, 7 - 2.5, 3 * 4, 7 < 8, 2.0 == 2, 3 != 3, 5 >= 5.0)") == \
        "9 4.5 12 true true false true"


def test_bool_in_math_is_still_an_error():
    assert "bool" in error("print(true + 1)")


def test_division_by_zero_still_has_its_message():
    assert "Division by zero" in error("print(1 / 0)")


# ── Line of the error ─────────────────────────────────────────────────────────

def test_error_inside_a_while_without_scope_says_the_line():
    msg = error("""let i = 0
while i < 3 {
    i = i + 1
    if i == 2 {
        print(nothing)
    }
}""")
    assert "Line 5" in msg


# ── Units: literal calculated once, math with a cache ─────────────────────────

def test_literal_with_a_unit_inside_the_loop():
    assert run("""
import fuji.units
let t = 0 s
for i in range(5) { t = t + 1 s }
print(t)
let fs = []
for i in range(3) { fs.push((25 °C).to("°F")) }
print(fs)
""") == "5 s\n[77 °F, 77 °F, 77 °F]"


def test_unit_math_with_a_cache_gives_the_same():
    assert run("""
import fuji.units
print((2 m) * (3 m), 1 J / (2 s), 1 / (2 s), (6 m) / (2 m))
print((2 kg) * (3 m) / (1 s), (2 kg) * (3 m) / (1 s))
let v = 2 m/s
print(v * 3 s, v / 2 s)
""") == "6 m2 0.5 W 0.5 Hz 3.0\n6 m·kg/s 6 m·kg/s\n6 m 1 m/s2"


def test_variable_named_like_a_unit_still_warns_in_the_loop():
    msg = error("""
import fuji.units
let total = 0 s
for i in range(2) {
    let s = 1
    total = total + 1 s
}
""")
    assert "ambiguous" in msg
