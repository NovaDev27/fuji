"""A Fuji em inglês, que é o idioma padrão."""

import ast
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from fuji.idiomas import nomes
from fuji.idiomas.en import TEXTOS

RAIZ = Path(__file__).resolve().parent.parent
LUGAR = re.compile(r"\{\d+\}")


def rodar(codigo, tmp_path, *opcoes, idioma=None, entrada=None):
    arq = tmp_path / "program.fj"
    arq.write_text(codigo, encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k != "FUJI_LANG"}
    if idioma:
        env["FUJI_LANG"] = idioma
    r = subprocess.run([sys.executable, str(RAIZ / "main.py"), *opcoes, str(arq)], cwd=tmp_path,
                       env=env, capture_output=True, timeout=120)
    return (r.stdout + r.stderr).decode("utf-8")


# ── o catálogo ──

def _mensagens():
    """Os textos dentro de _t("...") em todo o código."""
    for arq in sorted((RAIZ / "fuji").rglob("*.py")):
        if "idiomas" in arq.parts:
            continue
        for n in ast.walk(ast.parse(arq.read_text(encoding="utf-8"))):
            if (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "_t"
                    and isinstance(n.args[0], ast.Constant)):
                yield f"{arq.name}:{n.lineno}", n.args[0].value, len(n.args) - 1


def test_nenhuma_mensagem_ficou_sem_ingles():
    assert [(onde, m) for onde, m, _ in _mensagens() if m not in TEXTOS] == []


def test_os_lugares_do_ingles_existem_no_portugues():
    assert [m for m, e in TEXTOS.items() if not set(LUGAR.findall(e)) <= set(LUGAR.findall(m))] == []


def test_cada_mensagem_recebe_os_valores_que_usa():
    errados = [onde for onde, m, n in _mensagens()
               if n and n != len(set(LUGAR.findall(m)))]
    assert errados == []


def test_nenhuma_frase_em_portugues_ficou_fora_do_catalogo():
    # Uma mensagem nova precisa de _t(...) em volta.
    portugues = re.compile(r"[ãõáéíóúâêôç]|\b(não|que|para|pra|com|uma|precisa|veio|Dica|Exemplo)\b")
    sobras = []
    for arq in sorted((RAIZ / "fuji").rglob("*.py")):
        if "idiomas" in arq.parts:
            continue
        arv = ast.parse(arq.read_text(encoding="utf-8"))
        fora = set()
        for n in ast.walk(arv):
            corpo = getattr(n, "body", None)
            if isinstance(corpo, list) and corpo and isinstance(corpo[0], ast.Expr):
                fora.add(id(corpo[0].value))                                  # docstring
            if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "_t":
                fora.add(id(n.args[0]))
            if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in ("_PAGINA", "_TEXTOS_DA_PAGINA",
                                                                               "_COMANDOS"):
                fora |= {id(x) for x in ast.walk(n)}
        sobras += [f"{arq.name}:{n.lineno} {n.value[:60]!r}" for n in ast.walk(arv)
                   if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in fora
                   and " " in n.value.strip() and portugues.search(n.value)]
    assert sobras == []


# ── os nomes ──

def test_todo_nome_em_ingles_aponta_para_um_que_existe():
    import importlib
    for arquivo, pares in nomes.FUNCOES.items():
        oferece = importlib.import_module(f"fuji.stdlib.{arquivo}").MODULE
        for ingles, portugues in pares.items():
            assert oferece[ingles] is oferece[portugues]
    achadas = set()
    for arq in (RAIZ / "fuji" / "stdlib").glob("*.py"):
        mod = importlib.import_module(f"fuji.stdlib.{arq.stem}")
        for classe, pares in nomes.MEMBROS.items():
            if hasattr(mod, classe) and getattr(mod, classe).__module__ == mod.__name__:
                achadas.add(classe)
                assert all(hasattr(getattr(mod, classe), ingles) for ingles in pares), classe
    assert achadas == set(nomes.MEMBROS)


def test_todo_parametro_da_biblioteca_tem_nome_em_ingles():
    import importlib
    import inspect
    iguais = {"a", "b", "x", "y", "x0", "x1", "x2", "y0", "y1", "y2", "n", "r", "kp", "ki", "kd", "dt", "id",
              "motor", "resistor", "status", "url", "baud", "sensor", "pid"}
    faltando = set()
    for arquivo in nomes.FUNCOES:
        for nome, f in importlib.import_module(f"fuji.stdlib.{arquivo}").MODULE.items():
            if inspect.isfunction(f):
                faltando |= {p for p in inspect.signature(f).parameters
                             if p not in nomes.PARAMETROS and p not in iguais}
    assert faltando <= {"s", "v", "item"}, faltando


# ── a linguagem ──

def test_ingles_e_o_padrao_e_pt_e_opcao(tmp_path):
    codigo = "print(y)\n"
    assert "'y' does not exist here" in rodar(codigo, tmp_path)
    assert "'y' não existe aqui" in rodar(codigo, tmp_path, "--lang", "pt")
    assert "'y' não existe aqui" in rodar(codigo, tmp_path, idioma="pt")
    assert "The languages are: en, pt" in rodar(codigo, tmp_path, "--lang", "xx")


@pytest.mark.parametrize("codigo, esperado", [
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
def test_erros_em_ingles(tmp_path, codigo, esperado):
    saida = rodar(codigo, tmp_path)
    assert esperado in saida and "FUJI ERROR" in saida
    assert not re.search(r"[ãõçáéíóúê]|\bERRO\b|Dica", saida)


def test_o_erro_pego_no_catch_vem_so_com_a_frase(tmp_path):
    assert rodar('try { print(1 / 0) } catch e { print("got: {e}") }\n',
                 tmp_path).strip() == "got: Division by zero is not allowed."


def test_nomes_dos_dois_idiomas_funcionam_juntos(tmp_path):
    codigo = """
import fuji.finance as fin
import fuji.financeiro as fi
import fuji.units
let a = fin.money("10.00", "USD")
print(a.split(2)[0] == fi.dinheiro("10.00", "USD").dividir(2)[0])
print((36 km/h).to("m/s").value == (36 km/h).em("m/s").valor)
expect(1 + 1).to_be(2)
esperar(1 + 1).ser(2)
print(fuji.units.sin(30 deg) == fuji.units.sen(30 grau))
"""
    assert rodar(codigo, tmp_path).split() == ["true"] * 3


def test_dinheiro_e_taxa_no_formato_ingles(tmp_path):
    codigo = """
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
    assert rodar(codigo, tmp_path).splitlines() == [
        "R$ 1,234.56", "R$ 1,234.56", "¥ 1,234", "1.99% per month", "year",
        '{"fine": R$ 2.00, "interest": R$ 0.50, "total": R$ 102.50}',
        'Ok({"kind": "email", "key": "ana@example.com"})', "year"]


def test_pix_em_ingles_vai_e_volta(tmp_path):
    codigo = """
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
    assert rodar(codigo, tmp_path).strip() == "static Ana R$ 10.50 A1"


def test_livro_gravado_num_idioma_abre_no_outro(tmp_path):
    grava = """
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
    assert rodar(grava, tmp_path).splitlines() == ["R$ 5.00", "Deposit"]
    le = """
import fuji.financeiro as fin
match fin.abrir_razao("ledger.jsonl") {
    Ok(l) -> print("{l.saldo("ana")} {l.conferir()}")
    Err(e) -> print(e)
}
"""
    assert rodar(le, tmp_path, idioma="pt").strip() == "R$ 5,00 Ok(3)"


def test_parametro_pelo_nome_em_ingles(tmp_path):
    codigo = """
import fuji.pins as pins
pins.simulated()
let m = pins.pwm(18, frequency = 1000 Hz)
m.set(0.5)
let b = pins.input(27, resistor = "up")
pins.press(27)
print(pins.state())
print(m.kind)
"""
    saida = rodar(codigo, tmp_path)
    assert "50% (1000 Hz)" in saida and "pressed" in saida and "Simulated board" in saida
    assert "'kind' does not exist in PWM" in saida


def test_arduino_simulado_em_ingles(tmp_path):
    codigo = """
import fuji.serial as serial
let ard = serial.simulated()
print(ard.read_line(1 s))
print(ard.ask("READ"))
print(ard.ask("LED 1"))
print(ard.ask("DANCE"))
"""
    assert rodar(codigo, tmp_path).splitlines() == [
        'Ok("READY")', 'Ok("SENSOR 512")', 'Ok("OK")', 'Ok("ERROR unknown command")']


def test_impl_for():
    from fuji.lexer import Lexer
    from fuji.parser import Parser
    for ligacao in ("for", "para"):
        codigo = f"impl Shape {ligacao} Square {{\n    fn area(self) {{ return 4 }}\n}}\n"
        assert Parser(Lexer(codigo).tokenize()).parse().body[0].type_name == "Square"


# ── os exemplos ──

SAIDAS = {"01-hello.fj": "Hello, Ana!", "02-decisions.fj": "4.8: try again", "03-functions.fj": "Ana: 9.0",
          "04-units.fj": "Weight: 784 N", "05-types-and-errors.fj": "Mia is out of the game",
          "06-robot.fj": "Reached the target", "07-money.fj": "not enough balance",
          "08-signed-messages.fj": "true\nfalse", "09-web-service.fj": "404"}


def test_fuji_examples_copia_e_todos_rodam(tmp_path):
    env = {k: v for k, v in os.environ.items() if k != "FUJI_LANG"} | {"PYTHONIOENCODING": "utf-8"}

    def fuji(*args, pasta):
        r = subprocess.run([sys.executable, str(RAIZ / "main.py"), *args], cwd=pasta, env=env,
                           capture_output=True, timeout=120)
        return r.stdout.decode("utf-8").replace("\r\n", "\n")

    assert "fuji examples/01-hello.fj" in fuji("examples", pasta=tmp_path)
    pasta = tmp_path / "fuji-examples"
    assert sorted(p.name for p in (pasta / "examples").glob("0*.fj")) == sorted(SAIDAS)
    for nome, esperado in SAIDAS.items():
        saida = fuji(f"examples/{nome}", pasta=pasta)
        assert esperado in saida and "FUJI ERROR" not in saida, nome
    pagina = (pasta / "robot.html").read_text(encoding="utf-8")
    assert 'lang="en"' in pagina and "pausar" not in pagina and "rodas " not in pagina
    assert " 0 failures" in fuji("--test", "examples", pasta=pasta)


def test_programas_do_readme_rodam(tmp_path):
    texto = (RAIZ / "README.md").read_text(encoding="utf-8")
    blocos = re.findall(r"```fuji\n(.*?)```\n(?:\n```\n(.*?)```)?", texto, re.S)
    assert len(blocos) == 2
    for codigo, mostra in blocos:
        saida = rodar(codigo, tmp_path).replace("\r\n", "\n")
        assert "FUJI ERROR" not in saida
        assert saida == mostra or not mostra
    # os erros mostrados são os de verdade
    assert "Fuji does not have 'def': use fn." in rodar("def f(x):\n", tmp_path) and "Fuji does not have 'def'" in texto
