"""tests/test_listas.py — Lista dentro de lista é a mesma lista, e é rápida

1. `grade[0][1] = 5` muda a grade (antes não mudava nada, sem erro).
2. Guardar uma lista dentro de outra guarda a mesma lista, não uma cópia.
3. `l[0] = null` guarda null de verdade (trava: ler sem cópia não pode trazer None).
4. `l[5] = 3` fora do tamanho é erro do programa, em português, não erro interno.
5. `len`, `push`, `map` e as outras embutidas não passam pelo conversor de
   bibliotecas Python: ele copiava a lista inteira a cada chamada, e um
   `while i < len(l)` numa lista de 300 itens levava 9 s (agora ~1 s).
"""
import io
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fuji.interpreter as interpretador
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


# ── Lista dentro de lista ─────────────────────────────────────────────────────

def test_matriz_muda_pelo_indice_duplo():
    assert run("""
let grade = [[0, 0], [0, 0]]
grade[0][1] = 5
print(grade)
""") == "[[0, 5], [0, 0]]"


def test_linha_lida_da_matriz_e_a_mesma_lista():
    assert run("""
let grade = [[0, 0], [0, 0]]
let linha = grade[1]
linha[0] = 7
print(grade)
""") == "[[0, 0], [7, 0]]"


def test_push_na_lista_de_dentro():
    assert run("""
let g = [[1]]
g[0].push(2)
print(g)
""") == "[[1, 2]]"


def test_push_guarda_a_mesma_lista():
    assert run("""
let sub = [1]
let grande = []
grande.push(sub)
sub.push(2)
print(grande)
""") == "[[1, 2]]"


def test_atribuir_lista_no_indice_guarda_a_mesma_lista():
    assert run("""
let linha = [0]
let g = [[9]]
g[0] = linha
linha.push(1)
print(g)
""") == "[[0, 1]]"


def test_dicionario_dentro_de_lista():
    assert run("""
let d = {"a": 1}
let ld = []
ld.push(d)
d["b"] = 2
print(ld)
""") == '[{"a": 1, "b": 2}]'


# ── null dentro de lista ─────────────────────────────────────────────────────

def test_null_guardado_por_indice_continua_null():
    assert run("""
let l = [1, 2]
l[0] = null
print(l[0] == null)
print(l)
""") == "true\n[null, 2]"


def test_null_guardado_por_push_continua_null():
    assert run("""
let l = []
l.push(null)
print(l[0] == null)
""") == "true"


# ── Erros de índice na escrita ───────────────────────────────────────────────

def test_escrever_fora_do_tamanho_e_erro_do_programa():
    msg = erro("let l = [1, 2]\nl[5] = 3")
    assert "ERRO INTERNO" not in msg
    assert "fora dos limites (tamanho: 2)" in msg
    assert "push" in msg


def test_escrever_com_posicao_bool():
    msg = erro("let l = [1, 2]\nl[true] = 3")
    assert "precisa ser int, mas veio bool" in msg


def test_escrever_com_posicao_texto():
    msg = erro('let l = [1, 2]\nl["a"] = 3')
    assert "precisa ser int, mas veio str" in msg


def test_lista_nao_serve_de_chave_na_escrita():
    msg = erro("let d = {}\nd[[1]] = 3")
    assert "não serve de chave de dicionário" in msg


def test_indice_negativo_continua_valendo():
    assert run("let l = [1, 2]\nl[-1] = 9\nprint(l)") == "[1, 9]"


# ── Embutidas não passam pelo conversor de bibliotecas Python ────────────────

def test_embutidas_nao_usam_o_conversor(monkeypatch):
    def proibido(*a, **k):
        raise AssertionError("embutida da Fuji passou pelo py_call")
    monkeypatch.setattr(interpretador, "py_call", proibido)
    assert run("""
let l = [3, 1, 2]
l.push(4)
let dobro = l.map(|x| x * 2).filter(|x| x > 2)
let s = "a b"
print(len(l), len(dobro), l.first(), l.last(), l.contains(3))
print(str(range(3)), int("7"), float("1.5"), type(l))
print(s.upper(), s.split(" "), s.len())
""") == ("4 3 3 4 true\n"
         "[0, 1, 2] 7 1.5 List\n"
         'A B ["a", "b"] 3')


def test_funcao_de_biblioteca_python_continua_convertendo():
    # import py.* ainda passa pelo conversor: null vira None e volta null.
    assert run("""
import py.json
print(py.json.dumps([1, null]))
""") == "[1, null]"


def test_esperar_null_dentro_do_teste():
    # esperar() é chamada direto e .ser() também: null tem que bater com null.
    assert run("""
let l = []
esperar(l.pop()).ser(null)
esperar(null).ser(null)
print("ok")
""") == "ok"
    msg = erro("esperar(1).ser(null)")
    assert "Esperava: null" in msg


def test_embutidas_tratam_null_como_antes():
    # Agora recebem o null da própria Fuji (não None do Python): nada muda pra quem usa.
    assert run("""
print(bool(null), bool([]), bool(""), bool(0), bool([0]), bool("a"))
print(type(null), str(null), Ok(null), len([null]))
""") == "false false false false true true\nnull null Ok(null) 1"
