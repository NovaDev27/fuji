"""Error messages for people who never programmed (rehearsal of step 4, 2026-12-14).
Each case is a mistake a student makes on the first day. The message has to
say what to do, not only what went wrong.
"""
import io, os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer       import Lexer, LexerError
from fuji.parser      import Parser, ParseError
from fuji.interpreter import Interpreter, FujiOutput


def error(src: str) -> str:
    with pytest.raises((LexerError, ParseError, RuntimeError)) as exc:
        prog = Parser(Lexer(src).tokenize()).parse()
        Interpreter(output=FujiOutput(file=io.StringIO())).run(prog)
    return str(exc.value)


def test_decimal_comma_says_to_use_a_dot():
    m = error("let speed = 72,5 km/h\nprint(speed)")
    assert "decimals use a dot" in m and "72.5" in m


def test_comma_between_arguments_is_still_normal():
    out = io.StringIO()
    prog = Parser(Lexer("print(1,5)\nprint(1, 5)").tokenize()).parse()
    Interpreter(output=FujiOutput(file=out)).run(prog)
    assert out.getvalue().split() == ["1", "5", "1", "5"]


@pytest.mark.parametrize("src, line", [
    ("let a = 1; let b = 2\nprint(a + b)", 1),      # two commands on one line
    ("let a = 1\nprint(a);", 2),                    # ';' at the end, like in C
    ("for i in range(3) { print(i); }", 1),         # inside a block
])
def test_semicolon_says_each_command_goes_on_its_own_line(src, line):
    # Found when testing 1.0.2: people coming from C or MATLAB try the ';'
    m = error(src)
    assert "does not use ';'" in m and "next line" in m and f"Line {line}" in m


def test_wrong_uppercase_suggests_the_right_name():
    m = error('Print("Hello")')
    assert "'print'" in m and "upper and lower case" in m


def test_similar_name_suggests_the_right_one():
    m = error("let speed = 3 m/s\nprint(speeed)")
    assert "did you mean 'speed'" in m


def test_text_without_quotes_suggests_quotes():
    m = error("print(Hello, Fuji)")
    assert 'put it in quotes: "Hello"' in m


def test_unknown_function_does_not_mention_quotes():
    m = error("let a = 1\nprint(root(a))")
    assert "fn root(" in m and "quotes" not in m


def test_curly_quotes_explain_where_they_came_from():
    m = error("print(\u201cHello\u201d)")
    assert "curly quote" in m and "Word" in m


def test_caret_shows_the_fuji_way():
    m = error("let a = 6 m/s^2")
    assert "m/s2" in m and "fuji.math.pow" in m


@pytest.mark.parametrize("src, line", [
    ("let a = 1\nlet b = 0\nprint(a / b)", 3),
    ("let x = 1\n\nif 3 m < 2 s { print(x) }", 3),
    ("fn f() {\n    return doesNotExist\n}\nprint(f())", 2),   # the line inside the function
])
def test_runtime_error_shows_the_line(src, line):
    m = error(src)
    assert f"Line {line}" in m


def test_box_closes_with_a_border_of_the_same_size():
    m = error("print(doesNotExist)")
    assert m.rstrip().splitlines()[-1] == "╚" + "═" * 43


def test_newton_per_meter_shows_how_to_write_it():
    m = error("let k = 50 N/m")
    assert "'m' does not exist here" in m and "50 N / (1 m)" in m and "let m =" in m


def test_newton_per_meter_the_way_the_tip_says_runs():
    out = io.StringIO()
    prog = Parser(Lexer("let k = 50 N / (1 m)\nprint(k * 10 cm)\nprint(2 N * 1 m)").tokenize()).parse()
    Interpreter(output=FujiOutput(file=out)).run(prog)
    assert out.getvalue().splitlines() == ["5 N", "2 J"]


def test_force_divided_by_the_variable_m_is_still_math():
    # That's why N/m didn't become a unit: with m = 2 kg, 10 N/m is an acceleration.
    out = io.StringIO()
    prog = Parser(Lexer("let m = 2 kg\nprint(10 N/m)").tokenize()).parse()
    Interpreter(output=FujiOutput(file=out)).run(prog)
    assert out.getvalue().strip() == "5 m/s2"


@pytest.mark.parametrize("src", ["let t = 2 N·m", "let t = 2 N⋅m", "print(2 × 3)"])
def test_times_sign_says_to_use_an_asterisk(src):
    m = error(src)
    assert "use *" in m and "2 N * 1 m" in m
