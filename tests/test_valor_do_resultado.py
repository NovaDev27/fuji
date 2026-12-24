"""tests/test_valor_do_resultado.py — .valor de Ok e Err é o próprio valor, não uma cópia

`r.valor["b"] = 2` não mudava r e não dava erro: .valor passava pelo conversor de
bibliotecas Python, que monta outra lista (ou outro dicionário) a cada leitura.

Roda com pytest ou direto: python tests/test_valor_do_resultado.py
"""
import io
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer       import Lexer
from fuji.parser      import Parser
from fuji.interpreter import Interpreter, FujiOutput


def run(src):
    prog = Parser(Lexer(src).tokenize()).parse()
    out  = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(prog)
    return out.getvalue().strip()


def em_todos(src, esperado):
    """O mesmo programa com Ok e Err, e com .valor e o antigo .value."""
    for tipo in ("Ok", "Err"):
        for campo in ("valor", "value"):
            saiu = run(src.replace("TIPO", tipo).replace("CAMPO", campo))
            certo = esperado.replace("TIPO", tipo)
            assert saiu == certo, f"{tipo}.{campo}: esperava {certo}, veio {saiu}"


# ── Gravar através de .valor ──────────────────────────────────────────────────

def test_gravar_chave_nova_e_trocar_chave():
    em_todos("""
let r = TIPO({"a": 1})
r.CAMPO["b"] = 2
r.CAMPO["a"] = 10
print(r)
""", 'TIPO({"a": 10, "b": 2})')


def test_gravar_posicao_da_lista():
    em_todos("""
let r = TIPO([1, 2])
r.CAMPO[0] = 9
print(r)
""", "TIPO([9, 2])")


def test_gravar_em_lista_e_dicionario_aninhados():
    em_todos("""
let r = TIPO({"x": {"y": [1, 2]}, "l": [{"n": 1}, [0]]})
r.CAMPO["x"]["y"][0] = 7
r.CAMPO["x"]["z"] = 8
r.CAMPO["l"][0]["n"] = 9
r.CAMPO["l"][1].push(1)
print(r)
""", 'TIPO({"x": {"y": [7, 2], "z": 8}, "l": [{"n": 9}, [0, 1]]})')


def test_resultado_dentro_de_resultado():
    em_todos("""
let r = TIPO(Ok([1]))
r.CAMPO.CAMPO.push(2)
print(r)
""", "TIPO(Ok([1, 2]))")


# ── Guardar .valor numa variável ──────────────────────────────────────────────

def test_variavel_e_o_mesmo_objeto():
    em_todos("""
let original = {"a": 1}
let r = TIPO(original)
let v = r.CAMPO
v["c"] = 3
print(r)
print(original)
""", 'TIPO({"a": 1, "c": 3})\n{"a": 1, "c": 3}')


# ── Métodos que mudam a lista ou o dicionário ─────────────────────────────────

def test_push_pop_e_sort():
    em_todos("""
let r = TIPO([3, 1, 2, 5])
r.CAMPO.pop()
r.CAMPO.push(0)
r.CAMPO.sort()
print(r)
""", "TIPO([0, 1, 2, 3])")


def test_sort_e_update_dentro_do_dicionario():
    em_todos("""
let r = TIPO({"l": [2, 1]})
r.CAMPO["l"].sort()
r.CAMPO.update({"k": 1})
print(r)
""", 'TIPO({"l": [1, 2], "k": 1})')


# ── O que a cópia fazia de útil continua: null do Python vira null da Fuji ────

def test_celula_que_falta_no_csv_continua_null():
    with tempfile.TemporaryDirectory() as pasta:
        caminho = os.path.join(pasta, "t.csv").replace("\\", "/")
        with open(caminho, "w", encoding="utf-8") as f:
            f.write("a,b\n1\n")
        assert run(f"""
import fuji.io
let r = fuji.io.read_csv("{caminho}")
print(r.valor[0]["b"], r.valor[0]["b"] == null)
print(r)
match r {{
    Ok(linhas) -> print(linhas[0]["b"] == null)
    Err(e) -> print(e)
}}
""") == 'null true\nOk([{"a": "1", "b": null}])\ntrue'


def test_valor_simples_e_null():
    em_todos("""
print(TIPO(null).CAMPO, TIPO(1).CAMPO, TIPO("a").CAMPO, TIPO(null).CAMPO == null)
""", "null 1 a true")


if __name__ == "__main__":
    falhas = 0
    for nome, teste in list(globals().items()):
        if nome.startswith("test_"):
            try:
                teste()
                print(f"ok     {nome}")
            except (AssertionError, RuntimeError) as e:
                falhas += 1
                print(f"FALHOU {nome}: {e}")
    sys.exit(1 if falhas else 0)
