"""O que um estudante escreveu e a Fuji tropeçou (105 programas, 20/12/2026).

Três grupos: as contas de engenharia que não davam, as palavras de outra
linguagem que recebiam mensagem enganosa, e o que falhava em silêncio.
"""
import io, os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer       import Lexer, LexerError
from fuji.parser      import Parser, ParseError
from fuji.interpreter import Interpreter, FujiOutput

CAB = "import fuji.math\nimport fuji.unidades\n"


def run(src: str) -> str:
    out = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(src).tokenize()).parse())
    return out.getvalue().strip()


def erro(src: str) -> str:
    with pytest.raises((LexerError, ParseError, RuntimeError)) as exc:
        run(src)
    m = str(exc.value)
    assert "ERRO INTERNO" not in m
    return m


# ── Contas ──────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("conta, espera", [
    ("fuji.math.sqrt(2 * (9.8 m/s2) * 20 m)", "19.799 m/s"),            # queda livre
    ("2 * fuji.math.PI * fuji.math.sqrt(1 m / (9.8 m/s2))", "2.00709 s"),   # pêndulo
    ("fuji.math.sqrt(16)", "4.0"),
    ("fuji.math.pow(3 m, 2)", "9 m2"),
    ("fuji.math.pow(2 s, -1)", "0.5 Hz"),
    ("fuji.math.pow(2, 10)", "1024"),
    ("fuji.math.sum([1 m, 2 m, 30 cm])", "3.3 m"),
    ("fuji.math.sum([1, 2.5])", "3.5"),
    ("fuji.math.sum([])", "0"),
    ("fuji.math.floor(2.7 m)", "2 m"),
    ("fuji.math.ceil(2.1 cm)", "3 cm"),
    ("10 N * 0.5 m * 100 rpm", "52.3599 W"),                            # torque × rotação
    ("60 rpm * 10 cm", "0.628319 m/s"),                                 # ponta da roda
    ("2 rad/s * 2 rad/s * 3 m * 1 kg", "12 N"),                         # centrípeta
    ("2 rad/s / 1 s", "2 rad/s2"),                                      # aceleração angular fica
    ("12 V / 220 ohm", "0.0545455 A"),
    ("5 V * 2 A", "10 W"),
    ("2 A * 10 ohm", "20 V"),
    ('(2200 mAh * 7.4 V).em("Wh")', "16.28 Wh"),
    ('(2200 mAh / 500 mA).em("h")', "4.4 h"),
    ("100 N / 2 m2", "50 Pa"),
    ('(1 bar).em("kPa")', "100 kPa"),
    ("(1 bar).tipo", "pressão"),
    ("fuji.unidades.arcsen(0.5)", "30 grau"),
    ("fuji.unidades.arccos(0.5)", "60 grau"),
    ("fuji.unidades.arctan(1)", "45 grau"),
    ("fuji.unidades.direcao(-1 m, 1 m)", "135 grau"),
    ("fuji.unidades.direcao(0, 2)", "90 grau"),
])
def test_conta_de_engenharia(conta, espera):
    assert run(CAB + f"print({conta})") == espera


def test_torque_vezes_rotacao_converte_com_variaveis():
    # a conferência antes de rodar tem que concordar com a conta
    src = "let torque = 10 N * 0.5 m\nlet p = torque * 100 rpm\nprint(p.em(\"W\"))"
    assert run(src) == "52.3599 W"


@pytest.mark.parametrize("conta, trecho", [
    ("fuji.math.sqrt(3 m)", "raiz pede unidade ao quadrado"),
    ("fuji.math.sqrt(0 m2 - 4 m2)", "medida negativa"),
    ("fuji.math.sqrt(25 C)", "kelvin"),
    ("fuji.math.pow(2 m, 0.5)", "fuji.math.sqrt"),
    ("fuji.math.pow(2, 3 s)", "sem unidade"),
    ("fuji.math.log(0)", "maior que zero"),
    ("fuji.math.log(3 m)", "sem unidade"),
    ("fuji.math.max([])", "lista está vazia"),
    ("fuji.math.min([])", "lista está vazia"),
    ('fuji.math.sum(["a"])', "só soma números ou medidas"),
    ("fuji.math.sum([1, 2 m])", "sem unidade"),
    ("fuji.math.exp(1000)", "grande demais"),
    ("fuji.unidades.arcsen(2)", "entre -1 e 1"),
    ("fuji.unidades.direcao(1 m, 2)", "mesmo tipo"),
    ("12 V + 2 A", "tensão elétrica"),
])
def test_conta_errada_explica(conta, trecho):
    assert trecho in erro(CAB + f"print({conta})")


# ── Palavras de outra linguagem ─────────────────────────────────────────────

@pytest.mark.parametrize("src, trecho", [
    ("def soma(a, b):\n    return a + b", "use fn"),
    ("funcao soma(a, b) {\n  retorna a + b\n}", "use fn"),
    ("var x = 3", "use let"),
    ("int x = 3;", "use let"),
    ("let n = 7\nif n > 8 { print(1) } elif n > 5 { print(2) }", "else if"),
    ("se 3 > 2 {\n  print(1)\n}", "use if"),
    ("para i de 1 ate 3 {\n  print(i)\n}", "use for"),
    ("enquanto true {\n}", "use while"),
    ("class Robo {\n}", "use type"),
    ("switch 2 { case 1: print(1) }", "use match"),
    ("from math import sqrt", "use import"),
    ("Let x = 3", "'let'"),
    ("let x = 1\nx += 2", "x = x + 2"),
    ("let x = 1\nx -= 2", "x = x - 2"),
    ("let x = 1\nx++", "x = x + 1"),
    ("let x = 1\nx--\nprint(x)", "x = x - 1"),
    ("if true && false { print(1) }", "use and"),
    ("if true || false { print(1) }", "use or"),
    ("let a = true || false", "use or"),
    ("print('oi')", "aspas duplas"),
    ("# comentário", "//"),
    ("if !true { print(1) }", "use not"),
    ("let x = True", "true"),
    ("let x = None", "null"),
    ("fn f(x):\n  return x", "chaves"),
    ("let f = x => x * 2", "|x| x * 2"),
    ("let f = fn(x) { return x }", "|x| x * 2"),
    ("for i in 1..3 { print(i) }", "range(1, 4)"),
    ("print([x * 2 for x in [1, 2]])", "map"),
    ("print(7 // 2)", "div"),
    ('let x = 1\nprint(f"v {x}")', "já aceita valor entre chaves"),
    ("let v = 1 m\nprint(v em km)", ".em("),
    ("let 2x = 3", "começar com número"),
    ("let x-y = 3", "x_y"),
    ("let x\nprint(1)", "Faltou o valor"),
    ("let test = 1", "palavra da própria Fuji"),
    ("let r = if true { 1 }", "comando"),
    ("match 1 { 1 => print(1) }", "'->'"),
    ("print(sum([1]))", "fuji.math.sum"),
    ("print(sqrt(16))", "fuji.math.sqrt"),
    ("print(sin(30))", "fuji.unidades.sen(30 grau)"),
    ('escreva("oi")', 'print("oi")'),
    ("let n = leia()", "input"),
    ("import fuji.math\nprint(fuji.math.sin(30))", "fuji.unidades.sen(30 grau)"),
    ("import fuji.math\nprint(fuji.math.sqr(4))", "'sqrt'"),
    ("import fuji.cripto", "fuji.criptografia"),
    ("import fuji.naoexiste", "robo"),
    ("import fuji.criptografia\nprint(fuji.criptografia.sha256(1))", "hash"),
    ("import fuji.pinos\nlet l = fuji.pinos.led(17)", "saida(17)"),
    ("import fuji.robo\nlet r = fuji.robo.criar()", "o que existe nele"),
    ("let d = {}\ndel d", ".pop("),
    ("assert 1 == 1", "esperar("),
    ("print([1].sum())", "fuji.math.sum(lista)"),
    ("for x in 5 { print(x) }", "range(5)"),
    ('for x in Err("a") { print(x) }', "Err(e)"),
])
def test_quem_vem_de_outra_linguagem_recebe_a_traducao(src, trecho):
    assert trecho in erro(src)


# ── O que falhava em silêncio ───────────────────────────────────────────────

@pytest.mark.parametrize("src", ['print "oi"', 'let x = 2\nprint x', 'let x = 2 "oi"', "let x = 2\nx 3"])
def test_coisa_solta_na_linha_nao_passa_calada(src):
    erro(src)


@pytest.mark.parametrize("src, espera", [
    ("let a = 1 let b = 2\nprint(a + b)", "3"),           # dois comandos na linha continuam valendo
    ("let f = |x| { x }\nf(1)\nprint(2)", "2"),           # nome solto no fim do bloco
    ("let x = 1\nx\nprint(x)", "1"),
    ("let l = [\n  1, // um (primeiro\n  2, // b) dois\n]\nprint(l)", "[1, 2]"),   # ) no comentário
    ("let def = 3\nprint(def)", "3"),                     # continua podendo ser nome
    ("let var = 2\nvar = var + 1\nprint(var)", "3"),
    ("let em = 3\nprint(em)", "3"),
])
def test_codigo_que_ja_valia_continua_valendo(src, espera):
    assert run(src) == espera


def test_catch_entrega_a_frase_e_guarda_a_caixa():
    assert run('try { print(1 / 0) } catch e { print("erro: {e}") }') == \
        "erro: Divisão por zero não é permitida."
    assert run("try { print(1 m + 1 s) } catch e { print(e) }") == \
        "Não dá pra somar comprimento (m) com tempo (s)."
    assert "╔══" in run("try { print(1 / 0) } catch e { print(e.completo) }")
    assert run('try { print(1 / 0) } catch e { print(type(e), e.len() > 0, "x: " + e) }').startswith("str true x: Div")


@pytest.mark.parametrize("src, trecho", [
    ("let s = \"abc\"\ns[0] = \"x\"\nprint(s)", "trocar um pedaço de um texto"),
    ("let t = (1, 2)\nt[0] = 5", "uma tupla"),
    ("let x = 1\nbreak", "'break' fora de um laço"),
    ("continue", "'continue' fora de um laço"),
    ("return 5", "'return' fora de uma função"),
    ("let x = Err(\"falhou\")?", 'Err("falhou")'),
])
def test_o_que_nao_fazia_nada_agora_avisa(src, trecho):
    assert trecho in erro(src)


def test_break_fora_de_laco_mostra_a_linha():
    assert "Linha 2" in erro("let x = 1\nbreak")


def test_casas_decimais_escrito_certo():
    assert "2 casas decimais" in erro('let x = 1.5\nprint("{x:.2f}")')
