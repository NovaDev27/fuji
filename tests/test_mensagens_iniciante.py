"""Mensagens de erro para quem nunca programou (simulado da etapa 4, 14/12/2026).

Cada caso é um erro que um aluno comete no primeiro dia. A mensagem tem que
dizer o que fazer, não só o que deu errado.
"""
import io, os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer       import Lexer, LexerError
from fuji.parser      import Parser, ParseError
from fuji.interpreter import Interpreter, FujiOutput


def erro(src: str) -> str:
    with pytest.raises((LexerError, ParseError, RuntimeError)) as exc:
        prog = Parser(Lexer(src).tokenize()).parse()
        Interpreter(output=FujiOutput(file=io.StringIO())).run(prog)
    return str(exc.value)


def test_virgula_decimal_diz_para_usar_ponto():
    m = erro("let velocidade = 72,5 km/h\nprint(velocidade)")
    assert "decimal é com ponto" in m and "72.5" in m


def test_virgula_entre_argumentos_continua_normal():
    out = io.StringIO()
    prog = Parser(Lexer("print(1,5)\nprint(1, 5)").tokenize()).parse()
    Interpreter(output=FujiOutput(file=out)).run(prog)
    assert out.getvalue().split() == ["1", "5", "1", "5"]


@pytest.mark.parametrize("src, linha", [
    ("let a = 1; let b = 2\nprint(a + b)", 1),      # dois comandos numa linha
    ("let a = 1\nprint(a);", 2),                    # ';' no fim, como em C
    ("for i in range(3) { print(i); }", 1),         # dentro de bloco
])
def test_ponto_e_virgula_diz_que_cada_comando_vai_numa_linha(src, linha):
    # Achado da Aeri no teste da 1.0.2: quem vem de C ou MATLAB tenta o ';'
    m = erro(src)
    assert "não usa ';'" in m and "linha de baixo" in m and f"Linha {linha}" in m


def test_maiuscula_errada_sugere_o_nome_certo():
    m = erro('Print("Olá")')
    assert "'print'" in m and "maiúscula" in m


def test_nome_parecido_sugere_o_certo():
    m = erro("let velocidade = 3 m/s\nprint(velocidde)")
    assert "você quis dizer 'velocidade'" in m


def test_texto_sem_aspas_sugere_aspas():
    m = erro("print(Ola, Fuji)")
    assert 'ponha entre aspas: "Ola"' in m


def test_funcao_que_nao_existe_nao_fala_de_aspas():
    m = erro("let a = 1\nprint(raiz(a))")
    assert "fn raiz(" in m and "aspas" not in m


def test_aspas_curvas_explicam_de_onde_vieram():
    m = erro("print(\u201cOlá\u201d)")
    assert "aspa curva" in m and "Word" in m


def test_circunflexo_mostra_o_jeito_da_fuji():
    m = erro("let a = 6 m/s^2")
    assert "m/s2" in m and "fuji.math.pow" in m


@pytest.mark.parametrize("src, linha", [
    ("let a = 1\nlet b = 0\nprint(a / b)", 3),
    ("let x = 1\n\nif 3 m < 2 s { print(x) }", 3),
    ("fn f() {\n    return naoExiste\n}\nprint(f())", 2),   # a linha de dentro da função
])
def test_erro_de_execucao_mostra_a_linha(src, linha):
    m = erro(src)
    assert f"Linha {linha}" in m


def test_caixa_fecha_com_borda_do_mesmo_tamanho():
    m = erro("print(naoExiste)")
    assert m.rstrip().splitlines()[-1] == "╚" + "═" * 43
