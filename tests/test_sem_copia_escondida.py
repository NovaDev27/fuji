"""tests/test_sem_copia_escondida.py — Mudar o que saiu de uma lista ou dicionário muda o original

Os métodos que vêm do Python (get, values, append, setdefault...) e a fatia
passavam pelo conversor de bibliotecas, que copia listas e dicionários:
`d.get("a").push(2)` não mudava nada, sem erro, e `l.append(null)` guardava o
None do Python, que não é igual a null.

Roda com pytest ou direto: python tests/test_sem_copia_escondida.py
"""
import io
import os
import sys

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
    try:
        saiu = run(src)
    except RuntimeError as e:
        return str(e)
    raise AssertionError(f"esperava um erro, mas rodou e mostrou: {saiu}")


def confere(casos):
    for src, esperado in casos:
        saiu = run(src)
        assert saiu == esperado, f"{src}\nesperava {esperado}\nveio     {saiu}"


# ── O que sai do dicionário e da lista é o próprio item ───────────────────────

def test_ler_do_dicionario_nao_copia():
    confere([
        ('let d = {"a": [1]}\nd.get("a").push(2)\nprint(d)',                    '{"a": [1, 2]}'),
        ('let d = {"a": [1]}\nd.a.push(2)\nprint(d)',                           '{"a": [1, 2]}'),
        ('let d = {"a": [1]}\nfor v in d.values() { v.push(2) }\nprint(d)',     '{"a": [1, 2]}'),
        ('let d = {"a": [1]}\nfor k, v in d.items() { v.push(2) }\nprint(d)',   '{"a": [1, 2]}'),
        ('let p = []\nlet d = {}\nd.get("a", p).push(2)\nprint(p)',             '[2]'),
        ('let l = [1]\nlet d = {"a": l}\nd.pop("a").push(2)\nprint(l, d)',      '[1, 2] {}'),
        ('let r = Ok({"a": {"b": 1}})\nr.valor.a["b"] = 5\nprint(r)',           'Ok({"a": {"b": 5}})'),
    ])


def test_setdefault_monta_grupos():
    confere([(
        'let d = {}\nfor n in ["ana", "ari", "bia"] { d.setdefault(n[0], []).push(n) }\nprint(d)',
        '{"a": ["ana", "ari"], "b": ["bia"]}')])


def test_guardar_na_lista_ou_no_dicionario_nao_copia():
    for guardar in ("g.append(l)", "g.insert(0, l)", "g.extend([l])", "g.push(l)"):
        confere([(f"let g = []\nlet l = [1]\n{guardar}\nl.push(2)\nprint(g)", "[[1, 2]]")])
    confere([('let l = [1]\nlet d = {}\nd.update({"a": l})\nl.push(2)\nprint(d)', '{"a": [1, 2]}')])


def test_fatia_traz_os_mesmos_itens():
    confere([
        ("let g = [[1], [2], [3]]\nfor l in g[1:] { l.push(9) }\nprint(g)", "[[1], [2, 9], [3, 9]]"),
        ("let g = [1, 2, 3]\nlet f = g[:]\nf.push(4)\nprint(g, f)",         "[1, 2, 3] [1, 2, 3, 4]"),
    ])


def test_map_e_filter_recebem_o_proprio_item():
    confere([
        ("let g = [[1], [2]]\ng.map(|l| l.push(9))\nprint(g)",              "[[1, 9], [2, 9]]"),
        ("let g = [[1], [2]]\nlet m = g.map(|l| l)\nm[0].push(9)\nprint(g)", "[[1, 9], [2]]"),
        ("print([1, 2].filter(|x| null))",                                   "[]"),
    ])


def test_copy_continua_separando_tudo():
    confere([
        ("let g = [[1]]\nlet c = g.copy()\nc[0].push(9)\nprint(g, c)", "[[1]] [[1, 9]]"),
        ('let d = {"a": {"b": [1]}}\nlet c = d.copy()\nc["a"]["b"].push(2)\nprint(d, c)',
         '{"a": {"b": [1]}} {"a": {"b": [1, 2]}}'),
        ("let g = [1]\ng.push(g)\nlet c = g.copy()\nc.push(2)\nprint(len(g), len(c), len(c[1]))", "2 3 3"),
    ])


# ── null guardado continua sendo null ─────────────────────────────────────────

def test_null_guardado_e_igual_a_null():
    confere([
        ("let g = []\ng.append(null)\nprint(g[0] == null)",               "true"),
        ("let g = []\ng.insert(0, null)\nprint(g[0] == null)",            "true"),
        ('let d = {}\nd.update({"a": null})\nprint(d["a"] == null)',      "true"),
        ('let d = {}\nd.setdefault("a")\nprint(d["a"] == null)',          "true"),
        ('let d = {}.fromkeys(["a"])\nprint(d["a"] == null)',             "true"),
        ("let m = [1].map(|x| null)\nprint(m[0] == null)",                "true"),
        ("print([1, null].count(null), [1, null].index(null))",           "1 1"),
        ("print((1, null).count(null), (1, null).index(null))",           "1 1"),
        ("let g = [1, null]\ng.remove(null)\nprint(g)",                   "[1]"),
        ('let d = {null: 1}\nprint(d.get(null))',                         "1"),
    ])


def test_metodos_do_python_continuam_iguais():
    confere([
        ("let g = [[2], [1]]\ng.sort(key = |x| x[0])\nprint(g)",          "[[1], [2]]"),
        ("let g = [1, 2]\ng.sort(reverse = true)\nprint(g)",              "[2, 1]"),
        ("let g = [2, 1]\ng.sort(key = null)\nprint(g, g.reverse())",     "[2, 1] null"),
        ('let d = {"a": 1}\nlet k = d.keys()\nk.push("z")\nprint(k, d, type(k), d.items())',
         '["a", "z"] {"a": 1} List [("a", 1)]'),
        ('print({}.get, [1].append, type({}.get))',                       "<fn get> <fn append> fn"),
    ])


# ── Dicionário que muda dentro do próprio for ─────────────────────────────────

def test_mudar_o_dicionario_dentro_do_for():
    confere([
        ('let d = {"a": 1, "b": 2}\nfor k in d { d.pop(k) }\nprint(d)',            "{}"),
        ('let d = {"a": 1}\nfor k, v in d { d[k + "x"] = v }\nprint(d)',           '{"a": 1, "ax": 1}'),
    ])


# ── Valor que contém ele mesmo ────────────────────────────────────────────────

def test_mostrar_valor_que_contem_ele_mesmo():
    confere([
        ("let g = [1]\ng.push(g)\nprint(g)",                             "[1, [...]]"),
        ('let d = {}\nd["d"] = d\nprint(d)',                             '{"d": {...}}'),
        ("let g = [1]\ng.push(Ok(g))\nprint(g)",                         "[1, Ok([...])]"),
        ("let l = [1]\nprint([l, l])",                                   "[[1], [1]]"),
    ])


# ── Erro do programa não é "erro dentro da própria Fuji" ──────────────────────

def test_erros_em_portugues():
    for src, trecho in [
        ('let d = {"a": 1}\nd.pop("z")',      'A chave "z" não existe'),
        ("{}.popitem()",                      "dicionário está vazio"),
        ("let g = [1]\ng.remove(7)",          "não achou 7"),
        ("[1].index(7)",                      "não achou 7"),
        ("(1, 2).index(7)",                   "não achou 7"),
        ('"a".index("z")',                    'não achou "z"'),
        ('"a-b".split("")',                   "separador vazio"),
        ('"a".encode("xx")',                  "xx"),
        ('let g = [1, "a", null]\ng.sort()',  "int, str, null"),
    ]:
        msg = erro(src)
        assert trecho in msg, f"{src}\nfaltou '{trecho}' em {msg}"
        assert "própria Fuji" not in msg, msg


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
