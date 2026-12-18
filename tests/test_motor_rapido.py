"""tests/test_motor_rapido.py — O motor mais rápido não muda o que o programa faz

Fase 2 do motor (17/12/2026):
1. Bloco que não declara nada roda no escopo de fora (sem Environment novo).
   Nome criado com let dentro de if/while/for continua não vazando.
2. for reaproveita um escopo só quando o corpo não tem lambda nem fn: lambda
   criada no for continua guardando o valor daquela volta.
3. and/or param no meio: "x != null and x.valor > 1" não chega no x.valor.
4. Conta de int/float por um caminho rápido: bool continua dando erro.
5. Erro dentro de bloco continua dizendo a linha certa.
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


def erro(src) -> str:
    with pytest.raises(RuntimeError) as exc:
        run(src)
    return str(exc.value)


# ── Escopo ────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("src", [
    "if true { let a = 1 }\nprint(a)",
    "let i = 0\nwhile i < 2 { let a = i\n i = i + 1 }\nprint(a)",
    "for i in range(2) { let a = i }\nprint(a)",
    "loop { let a = 1\n break }\nprint(a)",
])
def test_let_dentro_do_bloco_nao_vaza(src):
    assert "'a' não existe" in erro(src)


def test_variavel_do_for_nao_vaza():
    assert "'i' não existe" in erro("for i in range(3) { print(i) }\nprint(i)")


def test_bloco_sem_let_muda_a_variavel_de_fora():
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


def test_let_com_mesmo_nome_dentro_do_if_esconde_o_de_fora():
    assert run("""
let x = 1
if true {
    let x = 2
    print(x)
}
print(x)
""") == "2\n1"


def test_lambda_no_for_guarda_o_valor_da_volta():
    assert run("""
let fs = []
for i in range(3) { fs.push(|| i * 10) }
print(fs.map(|f| f()))
""") == "[0, 10, 20]"


def test_fn_no_for_guarda_o_valor_da_volta():
    assert run("""
let fs = []
for i in range(3) {
    fn f() { return i }
    fs.push(f)
}
print(fs.map(|f| f()))
""") == "[0, 1, 2]"


def test_lambda_dentro_de_if_no_for():
    assert run("""
let fs = []
for i in range(3) {
    if i > 0 { fs.push(|| i) }
}
print(fs.map(|f| f()))
""") == "[1, 2]"


def test_break_e_continue_com_escopo_reaproveitado():
    assert run("""
let soma = 0
for i in range(10) {
    if i == 7 { break }
    if i % 2 == 0 { continue }
    soma = soma + i
}
print(soma)
""") == "9"


def test_for_com_dois_nomes():
    assert run("""
let d = {"a": 1, "b": 2}
let s = 0
for k, v in d { s = s + v }
print(s)
""") == "3"


def test_recursao_continua_com_escopo_proprio():
    assert run("""
fn fat(n) {
    if n <= 1 { return 1 }
    return n * fat(n - 1)
}
print(fat(10))
""") == "3628800"


# ── and / or ──────────────────────────────────────────────────────────────────

def test_and_para_no_meio():
    assert run("""
let x = null
if x != null and x.valor > 1 { print("a") } else { print("b") }
""") == "b"


def test_or_para_no_meio():
    assert run("""
fn barulho() {
    print("chamou")
    return true
}
print(true or barulho())
print(false and barulho())
print(false or barulho())
""") == "true\nfalse\nchamou\ntrue"


def test_and_or_devolvem_bool():
    assert run("print(1 and 2, 0 or \"\", [] or [1])") == "true false true"


# ── Contas pelo caminho rápido ────────────────────────────────────────────────

def test_contas_de_numero():
    assert run("print(7 + 2, 7 - 2.5, 3 * 4, 7 < 8, 2.0 == 2, 3 != 3, 5 >= 5.0)") == \
        "9 4.5 12 true true false true"


def test_bool_em_conta_continua_erro():
    assert "bool" in erro("print(true + 1)")


def test_divisao_por_zero_continua_com_mensagem():
    assert "Divisão por zero" in erro("print(1 / 0)")


# ── Linha do erro ─────────────────────────────────────────────────────────────

def test_erro_dentro_de_while_sem_escopo_diz_a_linha():
    msg = erro("""let i = 0
while i < 3 {
    i = i + 1
    if i == 2 {
        print(nada)
    }
}""")
    assert "Linha 5" in msg


# ── Unidades: literal calculado uma vez, contas com cache ─────────────────────

def test_literal_com_unidade_dentro_do_laco():
    assert run("""
import fuji.unidades
let t = 0 s
for i in range(5) { t = t + 1 s }
print(t)
let fs = []
for i in range(3) { fs.push((25 °C).em("°F")) }
print(fs)
""") == "5 s\n[77 °F, 77 °F, 77 °F]"


def test_contas_de_unidade_com_cache_dao_o_mesmo():
    assert run("""
import fuji.unidades
print((2 m) * (3 m), 1 J / (2 s), 1 / (2 s), (6 m) / (2 m))
print((2 kg) * (3 m) / (1 s), (2 kg) * (3 m) / (1 s))
let v = 2 m/s
print(v * 3 s, v / 2 s)
""") == "6 m2 0.5 W 0.5 Hz 3.0\n6 m·kg/s 6 m·kg/s\n6 m 1 m/s2"


def test_variavel_com_nome_de_unidade_ainda_avisa_no_laco():
    msg = erro("""
import fuji.unidades
let total = 0 s
for i in range(2) {
    let s = 1
    total = total + 1 s
}
""")
    assert "ambíguo" in msg
