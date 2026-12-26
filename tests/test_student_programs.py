"""What a student wrote and Fuji stumbled on (105 programs, 2026-12-20).
Three groups: the engineering math that didn't work, the words of another
language that got a misleading message, and what failed in silence.
"""
import io, os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer       import Lexer, LexerError
from fuji.parser      import Parser, ParseError
from fuji.interpreter import Interpreter, FujiOutput

HEADER = "import fuji.math\nimport fuji.units\n"


def run(src: str) -> str:
    out = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(src).tokenize()).parse())
    return out.getvalue().strip()


def error(src: str) -> str:
    with pytest.raises((LexerError, ParseError, RuntimeError)) as exc:
        run(src)
    m = str(exc.value)
    assert "INTERNAL ERROR" not in m
    return m


# ── Math ────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("count, wait", [
    ("fuji.math.sqrt(2 * (9.8 m/s2) * 20 m)", "19.799 m/s"),            # free fall
    ("2 * fuji.math.PI * fuji.math.sqrt(1 m / (9.8 m/s2))", "2.00709 s"),   # pendulum
    ("fuji.math.sqrt(16)", "4.0"),
    ("fuji.math.pow(3 m, 2)", "9 m2"),
    ("fuji.math.pow(2 s, -1)", "0.5 Hz"),
    ("fuji.math.pow(2, 10)", "1024"),
    ("fuji.math.sum([1 m, 2 m, 30 cm])", "3.3 m"),
    ("fuji.math.sum([1, 2.5])", "3.5"),
    ("fuji.math.sum([])", "0"),
    ("fuji.math.floor(2.7 m)", "2 m"),
    ("fuji.math.ceil(2.1 cm)", "3 cm"),
    ("10 N * 0.5 m * 100 rpm", "52.3599 W"),                            # torque × rotation
    ("60 rpm * 10 cm", "0.628319 m/s"),                                 # tip of the wheel
    ("2 rad/s * 2 rad/s * 3 m * 1 kg", "12 N"),                         # centripetal
    ("2 rad/s / 1 s", "2 rad/s2"),                                      # angular acceleration stays
    ("12 V / 220 ohm", "0.0545455 A"),
    ("5 V * 2 A", "10 W"),
    ("2 A * 10 ohm", "20 V"),
    ('(2200 mAh * 7.4 V).to("Wh")', "16.28 Wh"),
    ('(2200 mAh / 500 mA).to("h")', "4.4 h"),
    ("100 N / 2 m2", "50 Pa"),
    ('(1 bar).to("kPa")', "100 kPa"),
    ("(1 bar).kind", "pressure"),
    ("fuji.units.arcsin(0.5)", "30 deg"),
    ("fuji.units.arccos(0.5)", "60 deg"),
    ("fuji.units.arctan(1)", "45 deg"),
    ("fuji.units.direction(-1 m, 1 m)", "135 deg"),
    ("fuji.units.direction(0, 2)", "90 deg"),
])
def test_engineering_math(count, wait):
    assert run(HEADER + f"print({count})") == wait


def test_torque_times_rotation_converts_with_variables():
    # the check before running has to agree with the math
    src = "let torque = 10 N * 0.5 m\nlet p = torque * 100 rpm\nprint(p.to(\"W\"))"
    assert run(src) == "52.3599 W"


@pytest.mark.parametrize("count, piece", [
    ("fuji.math.sqrt(3 m)", "a root needs a squared unit"),
    ("fuji.math.sqrt(0 m2 - 4 m2)", "negative measurement"),
    ("fuji.math.sqrt(25 C)", "kelvin"),
    ("fuji.math.pow(2 m, 0.5)", "fuji.math.sqrt"),
    ("fuji.math.pow(2, 3 s)", "without a unit"),
    ("fuji.math.log(0)", "greater than zero"),
    ("fuji.math.log(3 m)", "without a unit"),
    ("fuji.math.max([])", "the list is empty"),
    ("fuji.math.min([])", "the list is empty"),
    ('fuji.math.sum(["a"])', "only adds numbers or measurements"),
    ("fuji.math.sum([1, 2 m])", "without a unit"),
    ("fuji.math.exp(1000)", "too big"),
    ("fuji.units.arcsin(2)", "between -1 and 1"),
    ("fuji.units.direction(1 m, 2)", "same kind"),
    ("12 V + 2 A", "voltage"),
])
def test_wrong_math_explains(count, piece):
    assert piece in error(HEADER + f"print({count})")


# ── Words of another language ───────────────────────────────────────────────

@pytest.mark.parametrize("src, piece", [
    ("def total(a, b):\n    return a + b", "use fn"),
    ("function total(a, b) {\n  returns a + b\n}", "use fn"),
    ("var x = 3", "use let"),
    ("int x = 3;", "use let"),
    ("let n = 7\nif n > 8 { print(1) } elif n > 5 { print(2) }", "else if"),
    ("foreach i in 1..3 {\n  print(i)\n}", "use for"),
    ("class Robot {\n}", "use type"),
    ("switch 2 { case 1: print(1) }", "use match"),
    ("from math import sqrt", "use import"),
    ("Let x = 3", "'let'"),
    ("let x = 1\nx += 2", "x = x + 1"),
    ("let x = 1\nx -= 2", "x = x - 1"),
    ("let x = 1\nx++", "x = x + 1"),
    ("let x = 1\nx--\nprint(x)", "x = x - 1"),
    ("if true && false { print(1) }", "use and"),
    ("if true || false { print(1) }", "use or"),
    ("let a = true || false", "use or"),
    ("print('hi')", "double quotes"),
    ("# comment", "//"),
    ("if !true { print(1) }", "use not"),
    ("let x = True", "true"),
    ("let x = None", "null"),
    ("fn f(x):\n  return x", "braces"),
    ("let f = x => x * 2", "|x| x * 2"),
    ("let f = fn(x) { return x }", "|x| x * 2"),
    ("for i in 1..3 { print(i) }", "range(1, 4)"),
    ("print([x * 2 for x in [1, 2]])", "map"),
    ("print(7 // 2)", "div"),
    ('let x = 1\nprint(f"v {x}")', "already takes values in braces"),
    ("let v = 1 m\nprint(v to km)", ".to("),
    ("let 2x = 3", "start with a number"),
    ("let x-y = 3", "x_y"),
    ("let x\nprint(1)", "is missing"),
    ("let test = 1", "a word of Fuji itself"),
    ("let r = if true { 1 }", "is a command"),
    ("match 1 { 1 => print(1) }", "'->'"),
    ("print(sum([1]))", "fuji.math.sum"),
    ("print(sqrt(16))", "fuji.math.sqrt"),
    ("print(sin(30))", "fuji.units.sin(30 deg)"),
    ('print(“hi”)', "straight quote"),
    ("let n = prompt()", "use input"),
    ("import fuji.math\nprint(fuji.math.sin(30))", "fuji.units.sin(30 deg)"),
    ("import fuji.math\nprint(fuji.math.sqr(4))", "'sqrt'"),
    ("import fuji.crypt", "fuji.crypto"),
    ("import fuji.doesnotexist", "robot"),
    ("import fuji.crypto\nprint(fuji.crypto.sha256(1))", "hash"),
    ("import fuji.pins\nlet l = fuji.pins.led(17)", "output(17)"),
    ("import fuji.robot\nlet r = fuji.robot.create()", "what it has"),
    ("let d = {}\ndel d", ".pop("),
    ("assert 1 == 1", "expect("),
    ("print([1].sum())", "fuji.math.sum(list)"),
    ("for x in 5 { print(x) }", "range(5)"),
    ('for x in Err("a") { print(x) }', "Err(e)"),
])
def test_people_from_another_language_get_the_translation(src, piece):
    assert piece in error(src)


# ── What failed in silence ──────────────────────────────────────────────────

@pytest.mark.parametrize("src", ['print "oi"', 'let x = 2\nprint x', 'let x = 2 "hi"', "let x = 2\nx 3"])
def test_a_loose_thing_on_the_line_does_not_pass_quietly(src):
    error(src)


@pytest.mark.parametrize("src, wait", [
    ("let a = 1 let b = 2\nprint(a + b)", "3"),           # two commands on the line are still valid
    ("let f = |x| { x }\nf(1)\nprint(2)", "2"),           # loose name at the end of the block
    ("let x = 1\nx\nprint(x)", "1"),
    ("let l = [\n  1, // um (first\n  2, // b) two\n]\nprint(l)", "[1, 2]"),   # ) in the comment
    ("let def = 3\nprint(def)", "3"),                     # can still be a name
    ("let var = 2\nvar = var + 1\nprint(var)", "3"),
    ("let to = 3\nprint(to)", "3"),
])
def test_code_that_was_valid_is_still_valid(src, wait):
    assert run(src) == wait


def test_catch_gives_the_sentence_and_keeps_the_box():
    assert run('try { print(1 / 0) } catch e { print("error: {e}") }') == \
        "error: Division by zero is not allowed."
    assert run("try { print(1 m + 1 s) } catch e { print(e) }") == \
        "Can't add length (m) and time (s)."
    assert "╔══" in run("try { print(1 / 0) } catch e { print(e.full) }")
    assert run('try { print(1 / 0) } catch e { print(type(e), e.len() > 0, "x: " + e) }').startswith("str true x: Div")


@pytest.mark.parametrize("src, piece", [
    ("let s = \"abc\"\ns[0] = \"x\"\nprint(s)", "change a piece of a text"),
    ("let t = (1, 2)\nt[0] = 5", "a tuple"),
    ("let x = 1\nbreak", "'break' outside a loop"),
    ("continue", "'continue' outside a loop"),
    ("return 5", "'return' outside a function"),
    ("let x = Err(\"failed\")?", 'Err("failed")'),
])
def test_what_did_nothing_now_warns(src, piece):
    assert piece in error(src)


def test_break_outside_a_loop_shows_the_line():
    assert "Line 2" in error("let x = 1\nbreak")


def test_decimal_places_written_right():
    assert "2 decimal places" in error('let x = 1.5\nprint("{x:.2f}")')
