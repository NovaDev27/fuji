"""tests/test_engenharia_cripto.py — Módulos dos dois objetivos novos

fuji.unidades e fuji.controle (engenharia) e fuji.cripto (cripto).
Aqui ficam sobretudo os casos de ERRO, que o `fuji --test` ainda não
consegue testar, e alguns cálculos conferidos à mão.
"""
import io
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer       import Lexer
from fuji.parser      import Parser
from fuji.interpreter import Interpreter, FujiOutput

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CAB = """
import fuji.unidades
import fuji.controle
import fuji.cripto
fn medida(valor: float, unidade: str) {
    return fuji.unidades.medida(valor, unidade)
}
"""


def run(src):
    tokens = Lexer(CAB + src).tokenize()
    prog   = Parser(tokens).parse()
    out    = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(prog)
    return out.getvalue().strip()


def erro(src) -> str:
    with pytest.raises(RuntimeError) as exc:
        run(src)
    msg = str(exc.value)
    assert "ERRO INTERNO" not in msg, msg
    return msg


# ── unidades: contas certas ─────────────────────────────────────────────────

def test_velocidade_vezes_tempo():
    assert run('print(medida(80, "km/h") * medida(30, "min"))') == "40000 m"


def test_divisao_cria_velocidade():
    assert run('print(medida(100, "m") / medida(10, "s"))') == "10 m/s"


def test_numero_vezes_medida_mantem_unidade():
    assert run('print(3 * medida(2, "km"))') == "6 km"


def test_medida_dividida_por_numero():
    assert run('print(medida(10, "min") / 4)') == "2.5 min"


def test_unidade_composta_sem_nome():
    # kg / m não tem nome: aparece composta
    assert run('print(medida(0.4, "kg") / medida(1, "m"))') == "0.4 kg/m"


def test_arrasto_vira_newton():
    src = 'let k = medida(0.4, "kg") / medida(1, "m")\nlet v = medida(10, "m/s")\nprint(k * v * v)'
    assert run(src) == "40 N"


def test_igualdade_entre_unidades():
    assert run('print(medida(1, "km") == medida(1000, "m"))') == "true"
    assert run('print(medida(1, "km") != medida(999, "m"))') == "true"


def test_igualdade_entre_tipos_diferentes_e_erro():
    # Para um objetivo que vende segurança de unidade, == não pode dizer
    # "false" calado quando a comparação não faz sentido.
    msg = erro('let x = medida(1, "km") == medida(1, "s")')
    assert "comparar comprimento (km) com tempo (s)" in msg


def test_igualdade_com_numero_e_erro():
    msg = erro('let x = medida(1, "m") == 1')
    assert "número sem unidade" in msg


def test_igualdade_com_texto_e_erro():
    msg = erro('let x = medida(1, "m") == "a"')
    assert "não é medida" in msg


def test_igualdade_com_null_e_false():
    assert run('print(medida(1, "m") == null)') == "false"


@pytest.mark.parametrize("expr,trecho", [
    ('medida(5, "m") % 3', "resto da divisão"),
    ('7 % medida(5, "m")', "resto da divisão"),
    ('float(medida(1, "m"))', "float()"),
    ('int(medida(1, "m"))', "int()"),
    ('range(medida(3, "m"))', "int()"),
])
def test_operacoes_que_nao_existem(expr, trecho):
    msg = erro(f"let x = {expr}")
    assert "ERRO FUJI — Unidades" in msg
    assert trecho in msg


def test_round_e_abs_mantem_unidade():
    src = 'import fuji.math\nprint(fuji.math.round(medida(22.2222, "m/s"), 1))\nprint(fuji.math.abs(medida(-3, "km")))'
    assert run(src).splitlines() == ["22.2 m/s", "3 km"]


# ── unidades: ângulo ────────────────────────────────────────────────────────

def test_grau_para_rad():
    assert run('print(medida(180, "grau").valor_em("rad"))') == "3.141592653589793"


def test_rpm_para_rad_s():
    assert float(run('print(medida(60, "rpm").valor_em("rad/s"))')) == pytest.approx(6.283185307)


def test_seno_cosseno_tangente():
    src = """
print(fuji.unidades.sen(medida(30, "grau")))
print(fuji.unidades.cos(medida(60, "grau")))
print(fuji.unidades.tan(medida(45, "grau")))
"""
    valores = [float(v) for v in run(src).splitlines()]
    assert valores == pytest.approx([0.5, 0.5, 1.0])


def test_arco():
    assert run('print(fuji.unidades.arco(medida(90, "grau"), medida(2, "m")))') == "3.14159 m"


def test_angulo_dividido_por_tempo_vira_velocidade_angular():
    assert run('print((medida(3.14, "rad") / medida(2, "s")).tipo)') == "velocidade angular"


def test_seno_de_numero_solto_e_erro():
    msg = erro("let x = fuji.unidades.sen(30)")
    assert "recebe um ângulo" in msg


def test_somar_angulo_com_comprimento_e_erro():
    msg = erro('let x = medida(30, "grau") + medida(1, "m")')
    assert "ângulo (grau)" in msg


def test_arco_com_raio_errado():
    msg = erro('let x = fuji.unidades.arco(medida(90, "grau"), medida(2, "s"))')
    assert "raio do arco" in msg


def test_temperatura_ainda_nao_existe():
    msg = erro('let x = medida(25, "C")')
    assert "não existe" in msg


def test_negativo():
    assert run('print(-medida(5, "m"))') == "-5 m"


# ── unidades: erros ─────────────────────────────────────────────────────────

def test_somar_comprimento_com_tempo():
    msg = erro('let x = medida(1, "m") + medida(1, "s")')
    assert "Unidades" in msg
    assert "comprimento (m)" in msg and "tempo (s)" in msg


def test_somar_medida_com_numero():
    msg = erro('let x = medida(1, "m") + 5')
    assert "número sem unidade" in msg


def test_somar_numero_com_medida():
    msg = erro('let x = 5 + medida(1, "m")')
    assert "número sem unidade" in msg


def test_comparar_tipos_diferentes():
    msg = erro('let x = medida(1, "m") < medida(1, "kg")')
    assert "comparar" in msg


def test_converter_para_tipo_errado():
    msg = erro('let x = medida(1, "m").em("s")')
    assert "converter" in msg


def test_unidade_desconhecida():
    msg = erro('let x = medida(1, "pés")')
    assert "não existe" in msg and "km/h" in msg


def test_valor_nao_numero():
    msg = erro('let x = fuji.unidades.medida("80", "km/h")')
    assert "precisa ser um número" in msg


def test_divisao_por_zero_medida():
    msg = erro('let x = medida(1, "m") / medida(0, "s")')
    assert "Divisão por zero" in msg


# ── controle ────────────────────────────────────────────────────────────────

def test_pid_com_integral_e_derivada():
    # erro 4 -> 2 com dt 0.5: P=1*2, I=1*(4*0.5+2*0.5)=3, D=0.5*(2-4)/0.5=-2
    src = """
let pid = fuji.controle.pid(1.0, 1.0, 0.5)
let a = pid.passo(10.0, 6.0, 0.5)
print(pid.passo(10.0, 8.0, 0.5))
"""
    assert run(src) == "3.0"


def test_pid_anti_windup_nao_acumula_quando_travado():
    src = """
let pid = fuji.controle.pid(0.0, 1.0, 0.0)
pid.limites(-1.0, 1.0)
for i in range(100) { pid.passo(10.0, 0.0, 1.0) }
print(pid.passo(0.0, 1.0, 1.0))
"""
    # Sem anti-windup a integral chegaria a 1000 e, com o erro virando -1,
    # a saída continuaria travada em 1. Com anti-windup a integral parou
    # em 1 (saída no limite) e um erro de -1 já traz a saída para 0.
    assert run(src) == "0.0"


def test_pid_so_integral_sobe_ate_o_limite():
    src = """
let pid = fuji.controle.pid(0.0, 1.0, 0.0)
pid.limites(-1.0, 1.0)
print(pid.passo(0.5, 0.0, 1.0))
print(pid.passo(0.5, 0.0, 1.0))
print(pid.passo(0.5, 0.0, 1.0))
"""
    assert run(src).splitlines() == ["0.5", "1.0", "1.0"]


def test_pid_com_medidas():
    src = """
let pid = fuji.controle.pid(1.0, 0.0, 0.0)
print(pid.passo(medida(72, "km/h"), medida(10, "m/s"), medida(100, "ms")))
"""
    assert float(run(src)) == pytest.approx(10.0)


def test_pid_alvo_e_medido_de_tipos_diferentes():
    msg = erro('let pid = fuji.controle.pid(1.0, 0.0, 0.0)\npid.passo(medida(1, "m"), medida(1, "s"), 0.1)')
    assert "subtrair" in msg


def test_pid_dt_que_nao_e_tempo():
    msg = erro('let pid = fuji.controle.pid(1.0, 0.0, 0.0)\npid.passo(1.0, 0.0, medida(1, "m"))')
    assert "dt" in msg


def test_pid_dt_zero():
    msg = erro('let pid = fuji.controle.pid(1.0, 0.0, 0.0)\npid.passo(1.0, 0.0, 0)')
    assert "maior que zero" in msg


def test_pid_limites_invertidos():
    msg = erro('let pid = fuji.controle.pid(1.0, 0.0, 0.0)\npid.limites(5.0, -5.0)')
    assert "menor que o máximo" in msg


def test_limitar_com_medidas():
    src = 'print(fuji.controle.limitar(medida(150, "km/h"), medida(0, "km/h"), medida(120, "km/h")))'
    assert run(src) == "120 km/h"


def test_limitar_misturando_medida_e_numero():
    msg = erro('let x = fuji.controle.limitar(medida(5, "m"), 0, 10)')
    assert "três números, ou três medidas" in msg
    assert "comparar" not in msg


def test_limitar_medidas_de_tipos_diferentes():
    msg = erro('let x = fuji.controle.limitar(medida(5, "m"), medida(0, "s"), medida(9, "s"))')
    assert "tipos diferentes" in msg


def test_limitar_com_texto():
    msg = erro('let x = fuji.controle.limitar("5", 0, 10)')
    assert "precisa ser um número" in msg


def test_interpolar_reta_em_pe():
    msg = erro('let y = fuji.controle.interpolar(1, 2, 0, 2, 10)')
    assert "x0 e x1" in msg


# ── cripto ──────────────────────────────────────────────────────────────────

def test_sha256_vazio():
    assert run('print(fuji.cripto.sha256(""))') == (
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    )


def test_sha256_de_numero_da_erro_com_dica():
    msg = erro('let h = fuji.cripto.sha256(42)')
    assert "str(42)" in msg


def test_minerar_zeros_demais():
    msg = erro('let m = fuji.cripto.minerar("x", 9)')
    assert "difícil demais" in msg


def test_minerar_e_deterministico():
    a = run('print(fuji.cripto.minerar("abc", 2).nonce)')
    b = run('print(fuji.cripto.minerar("abc", 2).nonce)')
    assert a == b


def test_merkle_impar_repete_o_ultimo():
    import hashlib
    h = lambda s: hashlib.sha256(s.encode()).hexdigest()
    a, b, c = h("a"), h("b"), h("c")
    esperado = h(h(a + b) + h(c + c))
    assert run('print(fuji.cripto.merkle(["a", "b", "c"]))') == esperado


def test_merkle_impar_e_ambigua_como_no_bitcoin():
    """Limite conhecido e documentado: a raiz sozinha não prova a quantidade."""
    a = run('print(fuji.cripto.merkle(["a", "b", "c"]))')
    b = run('print(fuji.cripto.merkle(["a", "b", "c", "c"]))')
    assert a == b
    from fuji.stdlib import cripto
    assert "LIMITE CONHECIDO" in cripto.merkle.__doc__
    readme = open(os.path.join(RAIZ, "trilhas", "cripto", "README.md"), encoding="utf-8").read()
    assert '["a","b","c","c"]' in readme


def test_merkle_lista_vazia():
    msg = erro('let r = fuji.cripto.merkle([])')
    assert "pelo menos 1" in msg


@pytest.mark.parametrize("texto,saida", [
    ('"0.00065"', "Ok(65000)"),
    ('"0,00065"', "Ok(65000)"),
    ('"1.5"', "Ok(150000000)"),
    ('".5"', "Ok(50000000)"),
    ('"0.00000001"', "Ok(1)"),
    ('"-1"', "Err('Valor em BTC não pode ser negativo')"),
    ('"abc"', "Err(\"'abc' não é um valor em BTC válido\")"),
    ('"21000000"', "Ok(2100000000000000)"),
    ('"21000000.00000001"', "Err(\"'21000000.00000001' é mais BTC do que vai existir (o limite é 21 milhões)\")"),
    ('"99999999"', "Err(\"'99999999' é mais BTC do que vai existir (o limite é 21 milhões)\")"),
    ('0.1', "Err('Passe o valor em BTC como texto, ex.: \"0.00065\" (evita erro de arredondamento)')"),
])
def test_btc_para_sats(texto, saida):
    assert run(f"print(fuji.cripto.btc_para_sats({texto}))") == saida


def test_sats_para_btc_negativo_e_erro():
    msg = erro("let x = fuji.cripto.sats_para_btc(-65000)")
    assert "não podem ser negativos" in msg


def test_sats_para_btc_acima_do_teto_e_erro():
    msg = erro("let x = fuji.cripto.sats_para_btc(2100000000000001)")
    assert "21 milhões" in msg


def test_sats_para_btc_no_teto():
    assert run("print(fuji.cripto.sats_para_btc(2100000000000000))") == "21000000.00000000"


def test_docs_nao_prometem_o_que_nao_existe():
    obj = open(os.path.join(RAIZ, "docs", "objetivos.md"), encoding="utf-8").read()
    assert "ainda não tem" in obj.lower()          # Raspberry/Arduino ainda é futuro
    assert "chave gerada" not in obj                # carteira com chave saiu do caminho
    assert "temperatura" in obj.lower()             # ausência conhecida registrada


def test_modulo_cripto_nao_tem_rede_nem_ordem():
    """Regra de projeto: nada de internet, chave privada ou ordem."""
    caminho = os.path.join(RAIZ, "fuji", "stdlib", "cripto.py")
    codigo = open(caminho, encoding="utf-8").read()
    for proibido in ("import urllib", "import requests", "import http", "import socket"):
        assert proibido not in codigo
    from fuji.stdlib import cripto
    for nome in cripto.MODULE:
        assert not any(p in nome for p in ("ordem", "comprar", "vender", "enviar", "chave"))


# ── exemplos das trilhas rodam do começo ao fim ─────────────────────────────

def _rodar_arquivo(rel):
    src = open(os.path.join(RAIZ, rel), encoding="utf-8").read()
    tokens = Lexer(src).tokenize()
    prog   = Parser(tokens).parse()
    out    = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(prog)
    return out.getvalue()


def test_exemplo_piloto_automatico_chega_perto_de_80():
    saida = _rodar_arquivo("trilhas/engenharia/exemplos/piloto-automatico.fj")
    ultima = saida.strip().splitlines()[-1]
    assert ultima.startswith("60 s")
    kmh = float(ultima.split()[2])
    assert 79.5 < kmh < 80.5


def test_exemplo_mini_blockchain_pega_a_fraude():
    saida = _rodar_arquivo("trilhas/cripto/exemplos/mini-blockchain.fj")
    assert "Corrente confere? Ok(3)" in saida
    assert "Depois da fraude: Err('Bloco 1 foi alterado: o hash não bate')" in saida
