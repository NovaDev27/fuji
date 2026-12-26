"""Mistakes that an independent review found before 2.1.0."""
import io
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from fuji.interpreter import FujiOutput, Interpreter
from fuji.lexer import Lexer
from fuji.parser import ParseError, Parser
from fuji.type_checker import TypeChecker

ROOT = Path(__file__).resolve().parent.parent


def parse(src):
    return Parser(Lexer(src).tokenize()).parse()


def run(src):
    out = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(parse(src))
    return out.getvalue().strip()


def types(src):
    return TypeChecker().check(parse(src))


# ── not, and, or ──

@pytest.mark.parametrize("expr, answer", [
    ("not 5 == 3", "true"),
    ("not 2 in [1]", "true"),
    ("not true or true", "true"),
    ("not not true", "true"),
    ("true or false and false", "true"),
    ("false and false or true", "true"),
    ("1 == 1 and not 2 < 1", "true"),
    ("true == not false", "true"),
    ("null ?? 1 == 1", "true"),
])
def test_order_of_not_and_or(expr, answer):
    assert run("print({0})".format(expr)) == answer


# ── a single = ──

@pytest.mark.parametrize("src", ["print(1 = 1)", "1 = 2", "let x = 1\nlet y = (x = 3)",
                                 "fn f() { return 1 }\nf() = 3", "let x = 1\nprint(not x = 1)"])
def test_single_equals_in_the_middle_is_an_error(src):
    with pytest.raises(ParseError, match="single '='"):
        run(src)


def test_places_where_storing_still_works():
    assert run("let x = 1\nlet l = [0]\nx = 2\nl[0] = 5\nlet f = |n| l[0] = n\nf(7)\n"
               "match x { 2 -> x = 9 }\nprint(x, l)") == "9 [7]"


# ── --check-types ──

@pytest.mark.parametrize("src", [
    "let a: float = 7 / 2",
    "fn avg(a: int, b: int) -> float { return (a + b) / 2 }",
    "let x: float = 3",
    "let xs: List = [1, 2]\nlet e: [int] = []\nlet f: [float] = [1, 2.5]",
    'let x: int? = null\nlet y: str? = "a"',
    "let n = null\nif true { n = 5 }\nlet m: int = n",
    "fn same<T>(x: T) -> T { return x }\nlet y: int = same(1)",
    "fn f(a: int = null) { return a }\nf()\nf(null)",
    "fn apply(f: fn, n: int) -> int { return f(n) }\nprint(apply(|n| n + 1, 4))",
    "fn f(a: list, b: dict) { }\nf([1], {\"a\": 1})",
    'fn f(n: int) -> str {\n  match n { 0 -> return "zero"\n _ -> return "other" }\n}',
])
def test_type_check_accepts_correct_programs(src):
    assert types(src) == []


@pytest.mark.parametrize("src, message", [
    ('let a: int? = "x"', "expected 'int?', but the expression is 'str'"),
    ("let a: int = null", "expected 'int'"),
    ("let xs: [int] = [1, 2.5]", "expected '[int]', but the expression is '[float]'"),
    ('fn f(a: int) -> int { return a }\nf("text")', "Argument 'a' of f()"),
    ('fn f(a: int) -> int { return a }\nprint(f(a = "text"))', "Argument 'a' of f()"),
    ("fn f(a: int) -> int { return a }\nlet y: str = f(1)", "expected 'str', but the expression is 'int'"),
    ('let k: int = 1\nk = "a"', "expected 'int', but the expression is 'str'"),
    ('fn f(n: int) -> int {\n  match n { 0 -> return "zero"\n _ -> return 1 }\n}', "return value"),
])
def test_type_check_refuses_wrong_programs(src, message):
    errors = types(src)
    assert len(errors) == 1 and message in errors[0]


def test_the_programs_of_the_repository_pass_the_type_check():
    for folder in ("examples", "tracks", "tests/examples"):
        for f in sorted((ROOT / folder).rglob("*.fj")):
            assert types(f.read_text(encoding="utf-8")) == [], f


# ── messages ──

@pytest.mark.parametrize("src, message, line", [
    ("\nimpl A for B { fn x() { } }", "does not have 'impl' yet", 2),
    ("\ninterface S { area() -> int }", "does not have 'interface' yet", 2),
    ("let a = 1\nreturn 5", "'return' outside a function", 2),
    ('fn f() { return Err("no") }\n\nf()?', "nobody to return it to", 3),
    ("type Dog extends Animal { }", "The base class 'Animal' was not found.", 1),
])
def test_errors_show_the_line_and_what_to_do(src, message, line):
    with pytest.raises(RuntimeError) as e:
        run(src)
    text = str(e.value)
    assert message in text and "Tip:" in text and "Line {0}".format(line) in text
    assert "Declaration" not in text and "No module named" not in text


def test_input_that_ended(monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    with pytest.raises(RuntimeError, match="input ended"):
        run('let n = input("? ")')


def test_db_with_a_forgotten_question_mark():
    out = run('import fuji.db as db\nprint(db.sqlite_execute(db.sqlite_connect(":memory:"), "select 1"))')
    assert "open the result first" in out and "attribute" not in out


def test_len_of_a_python_object():
    assert run("import py.collections as c\nprint(len(c.deque([1, 2, 3])))") == "3"


def test_pub_let():
    assert run("pub let z = 4\nprint(z)") == "4"


def test_unit_list_is_in_english():
    assert "grau" not in run("import fuji.units\nprint(fuji.units.list())")


# ── the command ──

def fuji(*args):
    return subprocess.run([sys.executable, "-m", "fuji", *args], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"))


def test_help_and_unknown_options():
    for option in ("--help", "-h"):
        r = fuji(option)
        assert r.returncode == 0 and r.stdout.startswith("Usage: fuji")
        assert {line.index("fuji") for line in r.stdout.splitlines()} == {7}
    r = fuji("--check-type", "examples/01-hello.fj")
    assert r.returncode == 1 and "Unknown option: --check-type" in r.stderr and "Hello" not in r.stdout


# ── uninstalling on Mac and Linux ──

@pytest.mark.skipif(sys.platform == "win32", reason="install.sh is for Mac and Linux")
def test_uninstall_keeps_what_is_not_fuji(tmp_path):
    dest = tmp_path / "dest"
    (dest / "fuji").mkdir(parents=True)
    (dest / "my-notes.txt").write_text("mine")
    env = dict(os.environ, HOME=str(tmp_path), FUJI_BIN=str(tmp_path / "bin"), FUJI_DEST=str(dest),
               FUJI_UNINSTALL="1")
    subprocess.run(["sh", str(ROOT / "install.sh")], env=env, check=True)
    assert (dest / "my-notes.txt").read_text() == "mine" and not (dest / "fuji").exists()
    (dest / "my-notes.txt").unlink()
    (dest / "fuji").mkdir()
    subprocess.run(["sh", str(ROOT / "install.sh")], env=env, check=True)
    assert not dest.exists()                      # empty: goes too


def test_install_sh_never_deletes_the_chosen_folder():
    s = (ROOT / "install.sh").read_text(encoding="utf-8")
    assert not re.search(r'rm -rf[^\n]*"\$DEST"', s)
