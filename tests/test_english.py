"""The names, the messages and the examples Fuji shows to the user."""

import ast
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from fuji import legacy

ROOT = Path(__file__).resolve().parent.parent


def run_program(code, tmp_path, *options):
    file = tmp_path / "program.fj"
    file.write_text(code, encoding="utf-8")
    r = subprocess.run([sys.executable, str(ROOT / "main.py"), *options, str(file)], cwd=tmp_path,
                       capture_output=True, timeout=120)
    return (r.stdout + r.stderr).decode("utf-8")


# ── only English ──

NOT_ENGLISH = re.compile(r"[\u00e3\u00f5\u00e1\u00ed\u00f3\u00fa\u00e2\u00ea\u00f4\u00e7]|\b(que|para|uma|precisa|veio|Dica|Exemplo|ERRO)\b")


def test_every_message_is_in_english():
    # legacy.py keeps the old names on purpose.
    left = []
    for file in sorted((ROOT / "fuji").rglob("*.py")):
        if file.name == "legacy.py":
            continue
        for n in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if (isinstance(n, ast.Constant) and isinstance(n.value, str) and " " in n.value.strip()
                    and NOT_ENGLISH.search(n.value)):
                left.append(f"{file.name}:{n.lineno} {n.value[:60]!r}")
    assert left == []


# ── names from before 2.0: they work, and nobody suggests them ──

def test_every_old_name_points_to_one_that_exists():
    import importlib
    found = set()
    for file in (ROOT / "fuji" / "stdlib").glob("*.py"):
        mod = importlib.import_module(f"fuji.stdlib.{file.stem}")
        for old, current in legacy.FUNCTIONS.get(file.stem, {}).items():
            assert mod.MODULE[old] is mod.MODULE[current], (file.stem, old)
        for name, pairs in legacy.MEMBERS.items():
            klass = getattr(mod, name, None)
            if klass is not None and klass.__module__ == mod.__name__:
                found.add(name)
                assert all(hasattr(klass, old) for old in pairs), name
    assert found == set(legacy.MEMBERS)


OLD_PROGRAM = """
import fuji.financeiro as fin
import fuji.finance as fi
import fuji.unidades
import fuji.units
let a = fin.dinheiro("10.00", "USD")
print(a.dividir(2)[0] == fi.money("10.00", "USD").split(2)[0])
print((36 km/h).em("m/s").valor == (36 km/h).to("m/s").value)
esperar(1 + 1).ser(2)
expect(1 + 1).to_be(2)
print(fuji.unidades.sen(30 grau) == fuji.units.sin(30 deg))
"""


def test_program_from_before_2_0_still_runs(tmp_path):
    assert run_program(OLD_PROGRAM, tmp_path).split() == ["true"] * 3


def test_old_names_are_not_suggested(tmp_path):
    out = run_program("import fuji.finance as f\nprint(f.dinheir(1))\n", tmp_path)
    assert "does not exist" in out and "dinheiro" not in out
    out = run_program("import fuji.financeir\n", tmp_path)
    assert "was not found" in out and "financeiro" not in out


# ── the language ──

def test_there_is_only_one_language(tmp_path, monkeypatch):
    monkeypatch.setenv("FUJI_LANG", "pt")
    assert "'y' does not exist here" in run_program("print(y)\n", tmp_path)


@pytest.mark.parametrize("code, expected", [
    ("print(5 m + 3 s)\n", "Can't add length (m) and time (s)."),
    ("def f(x):\n", "Fuji does not have 'def': use fn."),
    ("let a = [1]\nprint(a[5])\n", "Index 5 is out of range (size: 1)."),
    ("import fuji.financ\n", "did you mean fuji.finance?"),
    ("import fuji.finance as f\nf.monney(1)\n", "did you mean 'money'?"),
    ("let immut z = 1\nz = 2\n", "declared with 'let immut'"),
    ('print("a" - 1)\n', "Can't subtract str and int"),
    ("import fuji.crypto as c\nc.sign(\"a\")\n", "The right way: sign(message, key)"),
    ("import fuji.pins as p\np.simulated()\np.pwm(18).set(2)\n", "'value' goes from 0 to 1"),
    ("if x > 3:\n", "use braces { }"),
])
def test_errors_explain(tmp_path, code, expected):
    out = run_program(code, tmp_path)
    assert expected in out and "FUJI ERROR" in out
    assert not NOT_ENGLISH.search(out)


def test_error_caught_brings_only_the_sentence(tmp_path):
    assert run_program('try { print(1 / 0) } catch e { print("got: {e}") }\n',
                 tmp_path).strip() == "got: Division by zero is not allowed."


def test_money_and_rate_format(tmp_path):
    code = """
import fuji.finance as fin
print(fin.reais("1,234.56"))
print(fin.reais("1.234,56"))
print(fin.money("1,234", "JPY"))
print(fin.rate(1.99, "month"))
print(fin.rate(12, "year").period)
print(fin.late_fee(fin.reais(100), 2, 1, 15))
print(fin.pix_key("ana@example.com"))
print(fin.total_cost(fin.reais(100), "2027-01-10", [{"date": "2027-02-10", "value": fin.reais(110)}]).period)
"""
    assert run_program(code, tmp_path).splitlines() == [
        "R$ 1,234.56", "R$ 1,234.56", "¥ 1,234", "1.99% per month", "year",
        '{"fine": R$ 2.00, "interest": R$ 0.50, "total": R$ 102.50}',
        'Ok({"kind": "email", "key": "ana@example.com"})', "year"]


def test_pix_round_trip(tmp_path):
    code = """
import fuji.finance as fin
match fin.pix_code("ana@example.com", "Ana", "Londrina", fin.reais("10.50"), id = "A1") {
    Ok(code) -> {
        match fin.read_pix(code) {
            Ok(p) -> print("{p["kind"]} {p["name"]} {p["value"]} {p["id"]}")
            Err(e) -> print(e)
        }
    }
    Err(e) -> print(e)
}
"""
    assert run_program(code, tmp_path).strip() == "static Ana R$ 10.50 A1"


def test_ledger_reopens(tmp_path):
    save = """
import fuji.finance as fin
match fin.open_ledger("ledger.jsonl") {
    Ok(l) -> {
        l.account("cash", "asset")
        l.account("ana", "liability")
        l.post("d1", "Deposit", {"cash": fin.reais(5)}, {"ana": fin.reais(5)})
        print(l.balance("ana"))
        print(l.statement("ana")[0]["description"])
    }
    Err(e) -> print(e)
}
"""
    assert run_program(save, tmp_path).splitlines() == ["R$ 5.00", "Deposit"]
    read = """
import fuji.finance as fin
match fin.open_ledger("ledger.jsonl") {
    Ok(l) -> print("{l.balance("ana")} {l.check()}")
    Err(e) -> print(e)
}
"""
    assert run_program(read, tmp_path).strip() == "R$ 5.00 Ok(3)"


def test_parameter_by_name(tmp_path):
    code = """
import fuji.pins as pins
pins.simulated()
let m = pins.pwm(18, frequency = 1000 Hz)
m.set(0.5)
let b = pins.input(27, resistor = "up")
pins.press(27)
print(pins.state())
print(m.kind)
"""
    out = run_program(code, tmp_path)
    assert "50% (1000 Hz)" in out and "pressed" in out and "Simulated board" in out
    assert "'kind' does not exist in PWM" in out


def test_simulated_arduino(tmp_path):
    code = """
import fuji.serial as serial
let ard = serial.simulated()
print(ard.read_line(1 s))
print(ard.ask("READ"))
print(ard.ask("LED 1"))
print(ard.ask("DANCE"))
"""
    assert run_program(code, tmp_path).splitlines() == [
        'Ok("READY")', 'Ok("SENSOR 512")', 'Ok("OK")', 'Ok("ERROR unknown command")']


def test_impl_for():
    # "para" is the old word
    from fuji.lexer import Lexer
    from fuji.parser import Parser
    for link in ("for", "for"):
        code = f"impl Shape {link} Square {{\n    fn area(self) {{ return 4 }}\n}}\n"
        assert Parser(Lexer(code).tokenize()).parse().body[0].type_name == "Square"


# ── the examples ──

OUTPUTS = {"01-hello.fj": "Hello, Ana!", "02-decisions.fj": "4.8: try again", "03-functions.fj": "Ana: 9.0",
          "04-units.fj": "Weight: 784 N", "05-types-and-errors.fj": "Mia is out of the game",
          "06-robot.fj": "Reached the target", "07-money.fj": "not enough balance",
          "08-signed-messages.fj": "true\nfalse", "09-web-service.fj": "404"}


def test_fuji_examples_copies_and_all_run(tmp_path):
    env = os.environ | {"PYTHONIOENCODING": "utf-8"}

    def fuji(*args, folder):
        r = subprocess.run([sys.executable, str(ROOT / "main.py"), *args], cwd=folder, env=env,
                           capture_output=True, timeout=120)
        return r.stdout.decode("utf-8").replace("\r\n", "\n")

    assert "fuji examples/01-hello.fj" in fuji("examples", folder=tmp_path)
    folder = tmp_path / "fuji-examples"
    assert sorted(p.name for p in (folder / "examples").glob("0*.fj")) == sorted(OUTPUTS)
    for name, expected in OUTPUTS.items():
        out = fuji(f"examples/{name}", folder=folder)
        assert expected in out and "FUJI ERROR" not in out, name
    page = (folder / "robot.html").read_text(encoding="utf-8")
    assert 'lang="en"' in page
    assert " 0 failures" in fuji("--test", "examples", folder=folder)


def test_readme_programs_run(tmp_path):
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    blocks = re.findall(r"```fuji\n(.*?)```\n(?:\n```\n(.*?)```)?", text, re.S)
    assert len(blocks) == 2
    for code, show in blocks:
        out = run_program(code, tmp_path).replace("\r\n", "\n")
        assert "FUJI ERROR" not in out
        assert out == show or not show
    # the errors shown are the real ones
    assert "Fuji does not have 'def': use fn." in run_program("def f(x):\n", tmp_path) and "Fuji does not have 'def'" in text
