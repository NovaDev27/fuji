"""
tests/test_warnings_and_libraries.py — Stumbles that used to pass in silence or
blame Fuji: fn main() that nobody calls, == with a library column, await inside
an async fn and an error that came from a Python library.
"""
import io
import os
import re
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from fuji.interpreter import FujiOutput, Interpreter
from fuji.lexer import Lexer
from fuji.parser import Parser


def _output(code):
    buf = io.StringIO()
    Interpreter(output=FujiOutput(file=buf)).run(Parser(Lexer(code).tokenize()).parse())
    return buf.getvalue().strip()


def _fuji(folder, code, *options):
    (folder / "p.fj").write_text(code, encoding="utf-8")
    env = dict(os.environ, PYTHONPATH=ROOT)
    r = subprocess.run([sys.executable, "-m", "fuji", *options, "p.fj"],
                       cwd=folder, capture_output=True, env=env)
    return r.returncode, r.stdout.decode("utf-8"), r.stderr.decode("utf-8")


# ── fn main() that nobody calls ──────────────────────────────────────────────

def test_main_without_a_call_warns_and_is_not_an_error(tmp_path):
    cod, out, err = _fuji(tmp_path, 'fn main() {\n    print("hi")\n}\n')
    assert cod == 0 and out == ""          # the warning doesn't dirty the program's output
    assert "FUJI WARNING" in err and "Line 1" in err
    assert "main()" in err and "last line" in err


def test_main_that_only_calls_itself_also_warns(tmp_path):
    _, _, err = _fuji(tmp_path, "fn main() {\n    main()\n}\n")
    assert "FUJI WARNING" in err


def test_main_async_teaches_await(tmp_path):
    _, _, err = _fuji(tmp_path, 'async fn main() {\n    print("hi")\n}\n')
    assert "await main()" in err


@pytest.mark.parametrize("end", [
    "main()", 'if true { main() }', 'print("{main()}")', "let f = main\nf()",
    "fn other() { main() }\nother()", "[1].map(|x| main())",
])
def test_main_in_use_does_not_warn(tmp_path, end):
    cod, out, err = _fuji(tmp_path, f'fn main() {{\n    print("hi")\n}}\n{end}\n')
    assert cod == 0 and "hi" in out and err == ""


@pytest.mark.parametrize("code", [
    'print("hi")\n',
    "fn help_me() { return 1 }\n",                                     # only main is a starting point
    "fn record(f) { return f }\n@record\nfn main() { return 1 }\n",
])
def test_program_without_a_loose_main_does_not_warn(tmp_path, code):
    assert _fuji(tmp_path, code)[2] == ""


def test_program_that_stopped_with_an_error_gets_no_warning_on_top(tmp_path):
    cod, out, err = _fuji(tmp_path, "fn main() { return 1 }\nprint(1 / 0)\n")
    assert cod == 1 and "FUJI WARNING" not in out + err


# ── library == and != answer item by item ────────────────────────────────────

class _Column:
    """Does what a pandas column does, without needing pandas installed."""
    def __init__(self, items): self.items = items
    def __eq__(self, x): return _Column([i == x for i in self.items])
    def __ne__(self, x): return _Column([i != x for i in self.items])
    def __bool__(self): raise ValueError("The truth value is ambiguous")
    __hash__ = None


def _account(expr, **names):
    it = Interpreter(output=FujiOutput(file=io.StringIO()))
    for name, value in names.items():
        it.globals.set(name, value)
    it.run(Parser(Lexer(f"let r = {expr}").tokenize()).parse())
    return it.globals.get("r")


def test_equal_and_different_on_a_column_give_a_column():
    c = _Column(["SP", "MG", "SP"])
    assert _account('c == "SP"', c=c).items == [True, False, True]
    assert _account('c != "SP"', c=c).items == [False, True, False]
    assert _account("c == true", c=_Column([True, False])).items == [True, False]


def test_equal_on_numpy_and_pandas():
    pd = pytest.importorskip("pandas")
    np = pytest.importorskip("numpy")
    df = pd.DataFrame({"city": ["SP", "MG"], "n": [1, 2]})
    assert list(_account('df[df.city == "SP"]', df=df).n) == [1]
    assert _account("a == 2", a=np.array([1, 2])).tolist() == [False, True]
    assert _account("a[1] == 2", a=np.array([1, 2])) is True      # a single value: true or false


def test_equal_on_fuji_values_is_still_true_or_false():
    assert _output("print(1 == true, 1 == 1.0, [1] == [1], null == null, null == 0, "
                  "1 != true, [1] != [2], Ok(1) == Ok(1))") == \
        "false true true true false true true true"


# ── await inside async fn ────────────────────────────────────────────────────

def test_await_inside_async_fn():
    assert _output("async fn a() { return 5 }\n"
                  "async fn b() { return await a() + 1 }\n"
                  "async fn c() { return await b() + await a() }\n"
                  "print(await c(), await a())") == "11 5"


def test_library_await_inside_async_fn():
    assert _output("import py.asyncio\n"
                  "async fn wait(n) {\n    await py.asyncio.sleep(0)\n    return n\n}\n"
                  "print(await wait(1), await wait(2))") == "1 2"


def test_error_inside_await_does_not_break_the_next_one():
    assert _output("async fn bad() { return 1 / 0 }\n"
                  "async fn a() {\n    try { await bad() } catch e { return \"caught\" }\n}\n"
                  "print(await a(), await a())") == "caught caught"


def test_await_in_the_browser(monkeypatch):
    # In the browser (Pyodide) asyncio.run can't stop to wait.
    import asyncio
    def refused(*a, **k): raise RuntimeError("Cannot stack switch")
    monkeypatch.setattr(sys, "platform", "emscripten")
    monkeypatch.setattr(asyncio, "run", refused)
    assert _output("async fn a() { return 5 }\nasync fn b() { return await a() + 1 }\n"
                  "print(await b(), await a())") == "6 5"
    with pytest.raises(RuntimeError, match="in the browser"):
        _output("import py.asyncio\nawait py.asyncio.sleep(0)")


def test_gather_explains_that_it_is_one_task_at_a_time():
    with pytest.raises(RuntimeError, match="one task at a time"):
        _output("import py.asyncio\nasync fn a() { return 1 }\n"
               "async fn b() { return await py.asyncio.gather(a(), a()) }\nawait b()")


# ── error that came from the library ─────────────────────────────────────────

def test_library_error_does_not_blame_fuji():
    with pytest.raises(RuntimeError) as e:
        _output('import py.json\npy.json.loads("no")')
    text = str(e.value)
    assert "INTERNAL ERROR" not in text and "report it" not in text
    assert "loads()" in text and "json" in text and "Expecting value" in text
    assert "Line 2" in text


# ── the two pages about libraries and servers can't lie ──────────────────────

def _examples():
    for page in ("python-libraries.md", "servers.md"):
        with open(os.path.join(ROOT, "docs", page), encoding="utf-8") as f:
            blocks = re.findall(r"^```fuji\n(.*?)^```", f.read(), re.S | re.M)
        assert blocks, page
        for i, block in enumerate(blocks, 1):
            yield pytest.param(block, id=f"{page}-{i}")


@pytest.mark.parametrize("block", list(_examples()))
def test_documentation_example(block):
    for module in re.findall(r"^import py\.(\w+)", block, re.M):
        pytest.importorskip(module)
    expected = [m.strip() for m in re.findall(r"// →(.*)$", block, re.M)]
    assert _output(block).splitlines() == expected
