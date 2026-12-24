"""tests/test_tipos_e_atribuicao.py — Erros comuns que a Fuji precisa pegar

1. Construtor de `type`: confere quantidade, nomes e tipo dos valores.
2. `=` na condição do `if`/`while` vira erro de parse com dica de `==`.
3. Atribuição de campo (`g.campo = x`) funciona e confere o tipo.
"""
import io
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer       import Lexer
from fuji.parser      import Parser, ParseError
from fuji.interpreter import Interpreter, FujiOutput


GASTO = """
type Gasto {
    descricao: str
    centavos: int
    categoria: str
}
"""


def run(src):
    tokens = Lexer(src).tokenize()
    prog   = Parser(tokens).parse()
    out    = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(prog)
    return out.getvalue().strip()


def erro_runtime(src) -> str:
    with pytest.raises(RuntimeError) as exc:
        run(src)
    return str(exc.value)


def erro_parse(src) -> str:
    with pytest.raises(ParseError) as exc:
        run(src)
    return str(exc.value)


# ── 1. Construtor ────────────────────────────────────────────────────────────

def test_construtor_valido():
    assert run(GASTO + 'print(Gasto("Luz", 12790, "casa"))') == \
        'Gasto { descricao: "Luz", centavos: 12790, categoria: "casa" }'


def test_construtor_com_valor_faltando():
    msg = erro_runtime(GASTO + 'Gasto("Luz", 12790)')
    assert "Gasto" in msg
    assert "3 valores" in msg
    assert "recebeu 2" in msg
    assert "categoria" in msg


def test_construtor_com_valor_sobrando():
    # o erro clássico: 127,90 com vírgula vira dois valores
    msg = erro_runtime(GASTO + 'Gasto("Luz", 127,90, "casa")')
    assert "3 valores" in msg
    assert "recebeu 4" in msg


def test_construtor_com_tipo_errado():
    # ordem trocada: descrição recebe número
    msg = erro_runtime(GASTO + 'Gasto(12790, "Luz", "casa")')
    assert "descricao" in msg
    assert "str" in msg
    assert "int" in msg


def test_construtor_texto_em_campo_int():
    msg = erro_runtime(GASTO + 'Gasto("Luz", "12790", "casa")')
    assert "centavos" in msg


def test_construtor_bool_nao_vale_como_int():
    msg = erro_runtime(GASTO + 'Gasto("Luz", true, "casa")')
    assert "centavos" in msg


def test_construtor_int_vale_como_float():
    src = 'type P {\n    valor: float\n}\nprint(P(10).valor)'
    assert run(src) == "10"


def test_construtor_float_nao_vale_como_int():
    msg = erro_runtime(GASTO + 'Gasto("Luz", 127.9, "casa")')
    assert "centavos" in msg


def test_campo_nullable_aceita_null_e_pode_faltar():
    src = ('type U {\n    nome: str\n    cidade: str?\n}\n'
           'print(U("Ana", null))\nprint(U("Bia"))')
    assert run(src) == 'U { nome: "Ana", cidade: null }\nU { nome: "Bia", cidade: null }'


def test_campo_nao_nullable_recusa_null():
    msg = erro_runtime(GASTO + 'Gasto("Luz", null, "casa")')
    assert "centavos" in msg


def test_campo_de_outro_type():
    src = (GASTO + 'type Mes {\n    nome: str\n    maior: Gasto\n}\n'
           'print(Mes("dez", Gasto("Luz", 1, "casa")).maior.descricao)')
    assert run(src) == "Luz"
    msg = erro_runtime(GASTO + 'type Mes {\n    nome: str\n    maior: Gasto\n}\nMes("dez", "Luz")')
    assert "maior" in msg


def test_campo_lista():
    src = 'type L {\n    itens: [int]\n}\nprint(L([1, 2]).itens.len())'
    assert run(src) == "2"
    msg = erro_runtime('type L {\n    itens: [int]\n}\nL(5)')
    assert "itens" in msg


def test_campo_lista_confere_os_itens():
    msg = erro_runtime('type L {\n    itens: [int]\n}\nL([1, "dois"])')
    assert "itens" in msg


def test_construtor_com_nomes_em_qualquer_ordem():
    src = GASTO + 'print(Gasto(categoria="casa", descricao="Luz", centavos=12790))'
    assert run(src) == 'Gasto { descricao: "Luz", centavos: 12790, categoria: "casa" }'


def test_construtor_mistura_posicao_e_nome():
    src = GASTO + 'print(Gasto("Luz", 12790, categoria="casa"))'
    assert run(src) == 'Gasto { descricao: "Luz", centavos: 12790, categoria: "casa" }'


def test_construtor_com_nome_que_nao_existe():
    msg = erro_runtime(GASTO + 'Gasto(descricao="Luz", valor=12790, categoria="casa")')
    assert "valor" in msg
    assert "centavos" in msg   # a dica lista os campos que existem


def test_construtor_com_campo_repetido():
    msg = erro_runtime(GASTO + 'Gasto("Luz", 12790, "casa", descricao="Agua")')
    assert "descricao" in msg


def test_type_sem_anotacao_conhecida_nao_quebra():
    # tipos que a Fuji não confere (ex.: Tuple, tipos do Python) continuam aceitando tudo
    src = 'type T {\n    x: any\n    y: Tuple\n}\nprint(T(1, "a").y)'
    assert run(src) == "a"


# ── 2. `=` na condição ───────────────────────────────────────────────────────

def test_if_com_um_igual_e_erro():
    msg = erro_parse('let x = 1\nif x = 2 {\n    print("entrou")\n}')
    assert "==" in msg
    assert "Linha 2" in msg


def test_if_com_campo_e_um_igual_e_erro():
    msg = erro_parse(GASTO + 'let g = Gasto("Luz", 1, "casa")\nif g.categoria = "casa" {\n    print("x")\n}')
    assert "==" in msg


def test_else_if_com_um_igual_e_erro():
    msg = erro_parse('let x = 1\nif x == 3 {\n    print("a")\n} else if x = 2 {\n    print("b")\n}')
    assert "==" in msg


def test_while_com_um_igual_e_erro():
    msg = erro_parse('let x = 1\nwhile x = 2 {\n    break\n}')
    assert "==" in msg


def test_if_com_dois_iguais_continua_funcionando():
    assert run('let x = 2\nif x == 2 {\n    print("sim")\n}') == "sim"


def test_atribuicao_dentro_do_if_continua_funcionando():
    assert run('let x = 1\nif x == 1 {\n    x = 5\n}\nprint(x)') == "5"


# ── 3. Atribuição de campo ───────────────────────────────────────────────────

def test_atribuir_campo():
    src = GASTO + 'let g = Gasto("Luz", 12790, "casa")\ng.centavos = 100\nprint(g.centavos)'
    assert run(src) == "100"


def test_atribuir_campo_dentro_de_funcao_muda_o_original():
    src = (GASTO + 'fn zerar(g: Gasto) {\n    g.centavos = 1\n}\n'
           'let g = Gasto("Luz", 12790, "casa")\nzerar(g)\nprint(g.centavos)')
    assert run(src) == "1"


def test_atribuir_campo_que_nao_existe():
    msg = erro_runtime(GASTO + 'let g = Gasto("Luz", 12790, "casa")\ng.valor = 100')
    assert "valor" in msg
    assert "centavos" in msg


def test_atribuir_campo_com_tipo_errado():
    msg = erro_runtime(GASTO + 'let g = Gasto("Luz", 12790, "casa")\ng.centavos = "cem"')
    assert "centavos" in msg


# ── 4. Operador `in` ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("conta, resposta", [
    ('"a" in {"a": 1}', "true"),            # no dicionário, procura a chave
    ('"b" in {"a": 1}', "false"),
    ('1 in {"a": 1}', "false"),             # não o valor
    ('"a" in {}', "false"),
    ('not ("a" in {"a": 1})', "false"),
    ('1 in tup(1, 2)', "true"),
    ('3 in tup(1, 2)', "false"),
    ('2 in [1, 2]', "true"),
    ('2 in range(3)', "true"),
    ('"b" in "abc"', "true"),
])
def test_in_procura_em_dicionario_tupla_lista_e_texto(conta, resposta):
    assert run(f"print({conta})") == resposta


def test_in_num_dicionario_montado_aos_poucos():
    assert run('let v = {}\nlet k = "x"\nv[k] = 0\nif k in v { print("tem") }') == "tem"


@pytest.mark.parametrize("conta, tipo", [("1 in 5", "int"), ("1 in true", "bool"), ("1 in null", "null")])
def test_in_onde_nao_da_pra_procurar_avisa_em_vez_de_responder_false(conta, tipo):
    msg = erro_runtime(f"print({conta})")
    assert f"procurar com 'in' dentro de {tipo}" in msg and "INTERNO" not in msg


def test_in_numero_dentro_de_texto_ensina_a_converter():
    msg = erro_runtime('print(1 in "abc1")')
    assert "str(" in msg and "INTERNO" not in msg


def test_in_lista_nao_pode_ser_chave_de_dicionario():
    msg = erro_runtime('print([1] in {"a": 1})')
    assert "chave" in msg and "INTERNO" not in msg
