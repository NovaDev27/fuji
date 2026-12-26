"""tests/test_no_python_showing.py — Fuji doesn't show Python to its users
Fuji's engine runs in Python, but whoever programs in Fuji shouldn't see a
Python class name, Python quotes or a Python error (TypeError, KeyError,
ValueError, NoneType...). Each test here is a place where that already leaked.
"""
import io
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer       import Lexer
from fuji.parser      import Parser, ParseError
from fuji.interpreter import Interpreter, FujiOutput

PYTHON = re.compile(
    r"NoneType|FujiOk|FujiErr|FujiInstance|FujiFunction|Error:|"
    r"<function|<built-in|<lambda>|object at 0x|dict_keys|dict_items|dict_values|"
    r"builtin_function|RPAREN|RBRACKET|RBRACE|LPAREN|IDENT|\bEOF\b|"
    r"<fn _|maximum recursion|Errno|Expecting|_Expectation|\bNone\b|slice\(\S+, |"
    r", /\)|Traceback|File \""
)


def run(src):
    out = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(src).tokenize()).parse())
    return out.getvalue().strip()


def error(src):
    with pytest.raises((RuntimeError, ParseError)) as exc:
        run(src)
    return str(exc.value)


def without_python(text):
    found = PYTHON.search(text)
    assert found is None, f"Python leaked ({found.group(0)!r}): {text}"
    return text


# ── type() ───────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("expr, name", [
    ("1", "int"), ("1.5", "float"), ('"a"', "str"), ("true", "bool"),
    ("null", "null"), ("[1]", "List"), ('{"a": 1}', "Dict"), ("(1, 2)", "Tuple"),
    ("Ok(1)", "Ok"), ('Err("x")', "Err"), ("print", "fn"), ("5 m", "Measure"),
])
def test_type_uses_fuji_names(expr, name):
    assert run(f"print(type({expr}))") == name


def test_type_of_a_function_and_of_a_type():
    assert run("fn f() { return 1 }\nprint(type(f))") == "fn"
    assert run('type P { name: str }\nprint(type(P("a")))') == "P"


def test_type_of_a_method_and_of_a_module_function():
    assert run("let l = [1]\nprint(type(l.append))") == "fn"
    assert run("import fuji.math\nprint(type(fuji.math.sqrt))") == "fn"


# ── print ────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("src, expected", [
    ('print(Ok("hi"))', 'Ok("hi")'),
    ('print(Err("it went bad"))', 'Err("it went bad")'),
    ('print(Err(Ok("x")))', 'Err(Ok("x"))'),
    ('print(Ok("they said \\"hi\\""))', 'Ok("they said \\"hi\\"")'),
    ("print(print)", "<fn print>"),
    ("let l = [1]\nprint(l.append)", "<fn append>"),
    ("fn f() { return 1 }\nprint(f)", "<fn f>"),
    ("import fuji.math\nprint(fuji.math.sqrt)", "<fn sqrt>"),
    ('let d = {"a": 1}\nprint(d.keys())', '["a"]'),
    ('let d = {"a": 1}\nprint(d.items())', '[("a", 1)]'),
    ("print(0.00001)", "1e-5"),
    ("print(len)", "<fn len>"),
    ("print(type)", "<fn type>"),
    ('print("abc".upper)', "<fn upper>"),
    ("print(|x| x + 1)", "<anonymous fn>"),
    ("print(slice(1, 2))", "slice(1:2)"),
    ('print(["1", 1])', '["1", 1]'),
    ('print({"k": "v"})', '{"k": "v"}'),
    ('print(("a", 1))', '("a", 1)'),
    ('print(Ok("a\\nb"))', 'Ok("a\\nb")'),
    ("print(1 == true)", "false"),
    ('let d = {"a": 1}\nprint(type(d.keys()))', "List"),
    ('let d = {"a": 1}\nprint(d.keys()[0])', "a"),
    ('import fuji.json\nprint(fuji.json.parse("null"))', "Ok(null)"),
    ("print(1e20)", "1e20"),
    ('type P { name: str }\nprint(P("Zoë"))', 'P { name: "Zoë" }'),
])
def test_print_does_not_look_like_python(src, expected):
    assert without_python(run(src)) == expected


# ── errors that were Python's ────────────────────────────────────────────────

@pytest.mark.parametrize("src, piece", [
    ('print(int("abc"))', 'Can\'t turn "abc" into int'),
    ('print(int("3.5"))', "float(text)"),
    ('print(float("x"))', 'Can\'t turn "x" into float'),
    ('print(float("3,5"))', "uses a dot for decimals"),
    ('print({"a": 1}["b"])', 'The key "b" does not exist'),
    ('print([1, 2]["x"])', "must be int"),
    ('print(5[0])', "Can't use [ ] on int"),
    ('print("a" - 1)', "Can't subtract str and int"),
    ('print("a" * "b")', "Can't multiply str and str"),
    ('print([1] + 2)', "list.append(x)"),
    ('print("a" < 1)', "Can't compare str and int"),
    ('print(-"a")', "Can't use '-' in front of str"),
    ("print(10 % 0)", "The remainder (%) of a division by zero"),
    ("print(len(5))", "len() counts the items"),
    ('print(range("a"))', "range() takes whole numbers"),
    ("let x = 5\nx.foo = 1", "Can't create the field 'foo' in int"),
    ('print("abc".nothing())', "'nothing' does not exist in str"),
    ('type P { name: str }\nprint(P("a").age)', "'age' does not exist in P"),
    ("print(2 ** 3)", "Fuji does not have '**'"),
    ("let = 5", "Expected a name"),
    ("print((1)", "Expected ')', but found the end of the file"),
    ("let x = [1, 2", "Expected ']', but found the end of the file"),
    ("print(1 +)", "Did not expect ')' here"),
    ("fn f(n) { return f(n + 1) }\nf(0)", "f called itself too many times"),
    ('print(slice("a"))', "limits of a slice must be int"),
    ('print("abc"[1.5:2])', "limits of a slice must be int"),
    ("print([1, 2, 3][::0])", "step of a slice can't be 0"),
    ('print("abc".upper(1))', "upper() does not accept these arguments"),
    ("import fuji.math\nprint(fuji.math.sqrt())", "The right way: sqrt(x)"),
    ("import fuji.math\nprint(fuji.math.sqrt(-1))", "does not exist in the real numbers"),
    ("fn f(a, b) { return a }\nprint(f(1))", "f expects 2 values (a, b), but got 1"),
    ("fn f(a, b) { return a }\nprint(f(1, 2, 3))", "but got 3"),
    ("fn f(a, b = 2) { return a }\nprint(f())", "1 to 2 values"),
    ("print(range())", "1 to 3 numbers"),
    ("print(range(1, 5, 0))", "step of range() can't be 0"),
    ("print(int(1e400))", "Can't turn infinity into int"),
    ("print(true + 1)", "true and false are not numbers"),
    ("print(true < 2)", "Can't compare bool and int"),
    ("print([10, 20][true])", "must be int, but got bool"),
    ("expect(1).to_be_greater(5)", "what exists is .to_be(value)"),
    ('print({"a": 1}[[1]])', "can't be a dictionary key"),
    ("print([1 2])", "a comma missing"),
    ('print(int("3,5"))', "uses a dot for decimals"),
])
def test_error_explains_without_python(src, piece):
    msg = without_python(error(src))
    assert piece in msg, msg
    assert "INTERNAL ERROR" not in msg


def test_range_accepts_whole_float():
    assert run("print(range(4 / 2))") == "[0, 1]"


def test_return_alone_before_the_brace():
    assert run("fn f() {\n    print(1)\n    return\n}\nf()") == "1"


def test_internal_error_says_it_is_not_the_users_fault():
    from fuji.interpreter import Interpreter as I
    msg = str(I()._internal_error(ValueError("x")))
    assert "It is not your code's fault" in msg and "Technical detail" in msg


def test_function_with_a_default_value_accepts_fewer_arguments():
    assert run("fn f(a, b = 2) { return a + b }\nprint(f(1))") == "3"


def test_deep_recursion_works():
    src = "fn count(n) {\n    if n == 0 { return 0 }\n    return 1 + count(n - 1)\n}\nprint(count(2000))"
    assert run(src) == "2000"


def test_io_and_json_explain(tmp_path):
    missing = (tmp_path / "does_not_exist.txt").as_posix()
    assert without_python(run(f'import fuji.io\nprint(fuji.io.read_text("{missing}"))')) == \
        f'Err("read_text: file not found: {missing}")'
    out = without_python(run('import fuji.json\nprint(fuji.json.parse("{{a: 1}}"))'))
    assert "the key must be in double quotes" in out and "line 1" in out


def test_runner_says_failed(tmp_path):
    (tmp_path / "x_tests.fj").write_text('test "t" {\n    expect(1).to_be(2)\n}\n', encoding="utf-8")
    from fuji.test_runner import run_tests
    import contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        run_tests(str(tmp_path))
    out = buf.getvalue()
    assert "FAILED" in out and "FAIL\n" not in out
    assert "Expected: 2" in out and "Got:      1" in out


# ── argument by name and match that unwraps Ok/Err ───────────────────────────

def test_argument_by_name_in_a_fuji_function():
    src = ('fn hello(n = "world") { return "hello " + n }\n'
           'fn sub(a, b) { return a - b }\n'
           'print(hello(n = "fuji"), sub(b = 1, a = 10), sub(10, b = 3))')
    assert run(src) == "hello fuji 9 7"


@pytest.mark.parametrize("call, piece", [
    ("sub(1, a = 2)", "got 'a' twice"),
    ("sub(1, c = 2)", "has no parameter called 'c'"),
    ("sub(b = 2)", "needs a value for 'a'"),
    ("sub(a = 1, a = 2, b = 3)", "sub got 'a' twice by name"),
    ("P(a = 1, a = 2)", "The field 'a' of 'P' got a value twice"),
    ("len(x = 1, x = 2)", "len got 'x' twice by name"),
])
def test_argument_by_name_explains_the_error(call, piece):
    out = error(f"fn sub(a, b = 0) {{ return a - b }}\ntype P {{ a: int }}\nprint({call})")
    assert piece in out
    without_python(out)


def test_result_has_value():
    assert run('print(Ok(3).value, Err("x").value, Ok(3).value)') == "3 x 3"


def test_match_desembrulha_ok_e_err():
    src = ('fn f(x) { if x > 0 { return Ok(x * 2) }\n return Err("negative") }\n'
           'match f(3) {\n    Ok(v) -> print("ok", v)\n    Err(e) -> print("error", e)\n}\n'
           'match f(-1) {\n    Ok(v) -> print("ok", v)\n    Err(e) -> print("error", e)\n}\n'
           'match Ok([1, 2]) {\n    Ok([a, b]) -> print(a + b)\n    _ -> print("x")\n}\n'
           'match Ok(5) {\n    Ok(v) if v > 9 -> print("big")\n    Ok(1) -> print("one")\n    _ -> print("other")\n}')
    assert run(src).splitlines() == ["ok 6", "error negative", "3", "other"]
