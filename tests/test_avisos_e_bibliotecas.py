"""
tests/test_avisos_e_bibliotecas.py — Tropeços que ficavam calados ou culpavam
a Fuji: fn main() que ninguém chama, == com coluna de biblioteca, await dentro
de async fn e erro que veio de uma biblioteca Python.
"""
import io
import os
import re
import subprocess
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from fuji.interpreter import FujiOutput, Interpreter
from fuji.lexer import Lexer
from fuji.parser import Parser


def _saida(codigo):
    buf = io.StringIO()
    Interpreter(output=FujiOutput(file=buf)).run(Parser(Lexer(codigo).tokenize()).parse())
    return buf.getvalue().strip()


def _fuji(pasta, codigo, *opcoes):
    (pasta / "p.fj").write_text(codigo, encoding="utf-8")
    env = dict(os.environ, PYTHONPATH=RAIZ)
    r = subprocess.run([sys.executable, "-m", "fuji", *opcoes, "p.fj"],
                       cwd=pasta, capture_output=True, env=env)
    return r.returncode, r.stdout.decode("utf-8"), r.stderr.decode("utf-8")


# ── fn main() que ninguém chama ──────────────────────────────────────────────

def test_main_sem_chamada_avisa_e_nao_e_erro(tmp_path):
    cod, out, err = _fuji(tmp_path, 'fn main() {\n    print("oi")\n}\n')
    assert cod == 0 and out == ""          # aviso não suja a saída do programa
    assert "AVISO FUJI" in err and "Linha 1" in err
    assert "main()" in err and "última linha" in err


def test_main_que_so_se_chama_por_dentro_tambem_avisa(tmp_path):
    _, _, err = _fuji(tmp_path, "fn main() {\n    main()\n}\n")
    assert "AVISO FUJI" in err


def test_main_async_ensina_o_await(tmp_path):
    _, _, err = _fuji(tmp_path, 'async fn main() {\n    print("oi")\n}\n')
    assert "await main()" in err


@pytest.mark.parametrize("fim", [
    "main()", 'if true { main() }', 'print("{main()}")', "let f = main\nf()",
    "fn outra() { main() }\noutra()", "[1].map(|x| main())",
])
def test_main_usada_nao_avisa(tmp_path, fim):
    cod, out, err = _fuji(tmp_path, f'fn main() {{\n    print("oi")\n}}\n{fim}\n')
    assert cod == 0 and "oi" in out and err == ""


@pytest.mark.parametrize("codigo", [
    'print("oi")\n',
    "fn ajuda() { return 1 }\n",                                     # só main é ponto de partida
    "fn registrar(f) { return f }\n@registrar\nfn main() { return 1 }\n",
])
def test_programa_sem_main_solta_nao_avisa(tmp_path, codigo):
    assert _fuji(tmp_path, codigo)[2] == ""


def test_programa_que_parou_com_erro_nao_ganha_aviso_por_cima(tmp_path):
    cod, out, err = _fuji(tmp_path, "fn main() { return 1 }\nprint(1 / 0)\n")
    assert cod == 1 and "AVISO FUJI" not in out + err


# ── == e != de biblioteca respondem item por item ────────────────────────────

class _Coluna:
    """Faz o que a coluna do pandas faz, sem precisar do pandas instalado."""
    def __init__(self, itens): self.itens = itens
    def __eq__(self, x): return _Coluna([i == x for i in self.itens])
    def __ne__(self, x): return _Coluna([i != x for i in self.itens])
    def __bool__(self): raise ValueError("The truth value is ambiguous")
    __hash__ = None


def _conta(expr, **nomes):
    it = Interpreter(output=FujiOutput(file=io.StringIO()))
    for nome, valor in nomes.items():
        it.globals.set(nome, valor)
    it.run(Parser(Lexer(f"let r = {expr}").tokenize()).parse())
    return it.globals.get("r")


def test_igual_e_diferente_de_coluna_dao_uma_coluna():
    c = _Coluna(["SP", "RJ", "SP"])
    assert _conta('c == "SP"', c=c).itens == [True, False, True]
    assert _conta('c != "SP"', c=c).itens == [False, True, False]
    assert _conta("c == true", c=_Coluna([True, False])).itens == [True, False]


def test_igual_de_numpy_e_pandas():
    pd = pytest.importorskip("pandas")
    np = pytest.importorskip("numpy")
    df = pd.DataFrame({"cidade": ["SP", "RJ"], "n": [1, 2]})
    assert list(_conta('df[df.cidade == "SP"]', df=df).n) == [1]
    assert _conta("a == 2", a=np.array([1, 2])).tolist() == [False, True]
    assert _conta("a[1] == 2", a=np.array([1, 2])) is True      # um valor só: true ou false


def test_igual_dos_valores_da_fuji_continua_true_ou_false():
    assert _saida("print(1 == true, 1 == 1.0, [1] == [1], null == null, null == 0, "
                  "1 != true, [1] != [2], Ok(1) == Ok(1))") == \
        "false true true true false true true true"


# ── await dentro de async fn ─────────────────────────────────────────────────

def test_await_dentro_de_async_fn():
    assert _saida("async fn a() { return 5 }\n"
                  "async fn b() { return await a() + 1 }\n"
                  "async fn c() { return await b() + await a() }\n"
                  "print(await c(), await a())") == "11 5"


def test_await_de_biblioteca_dentro_de_async_fn():
    assert _saida("import py.asyncio\n"
                  "async fn espera(n) {\n    await py.asyncio.sleep(0)\n    return n\n}\n"
                  "print(await espera(1), await espera(2))") == "1 2"


def test_erro_dentro_do_await_nao_estraga_o_proximo():
    assert _saida("async fn ruim() { return 1 / 0 }\n"
                  "async fn a() {\n    try { await ruim() } catch e { return \"peguei\" }\n}\n"
                  "print(await a(), await a())") == "peguei peguei"


def test_await_no_navegador(monkeypatch):
    # No navegador (Pyodide) o asyncio.run não consegue parar pra esperar.
    import asyncio
    def nao_da(*a, **k): raise RuntimeError("Cannot stack switch")
    monkeypatch.setattr(sys, "platform", "emscripten")
    monkeypatch.setattr(asyncio, "run", nao_da)
    assert _saida("async fn a() { return 5 }\nasync fn b() { return await a() + 1 }\n"
                  "print(await b(), await a())") == "6 5"
    with pytest.raises(RuntimeError, match="no navegador"):
        _saida("import py.asyncio\nawait py.asyncio.sleep(0)")


def test_gather_explica_que_e_uma_tarefa_de_cada_vez():
    with pytest.raises(RuntimeError, match="uma tarefa de cada vez"):
        _saida("import py.asyncio\nasync fn a() { return 1 }\n"
               "async fn b() { return await py.asyncio.gather(a(), a()) }\nawait b()")


# ── erro que veio da biblioteca ──────────────────────────────────────────────

def test_erro_de_biblioteca_nao_culpa_a_fuji():
    with pytest.raises(RuntimeError) as e:
        _saida('import py.json\npy.json.loads("nao")')
    texto = str(e.value)
    assert "ERRO INTERNO" not in texto and "reporte" not in texto
    assert "loads()" in texto and "json" in texto and "Expecting value" in texto
    assert "Linha 2" in texto


# ── as duas páginas sobre bibliotecas e servidor não podem mentir ────────────

def _exemplos():
    for pagina in ("compatibilidade.md", "maturidade_backend.md"):
        with open(os.path.join(RAIZ, "docs", pagina), encoding="utf-8") as f:
            blocos = re.findall(r"^```fuji\n(.*?)^```", f.read(), re.S | re.M)
        assert blocos, pagina
        for i, bloco in enumerate(blocos, 1):
            yield pytest.param(bloco, id=f"{pagina}-{i}")


@pytest.mark.parametrize("bloco", list(_exemplos()))
def test_exemplo_da_documentacao(bloco):
    for modulo in re.findall(r"^import py\.(\w+)", bloco, re.M):
        pytest.importorskip(modulo)
    esperado = [m.strip() for m in re.findall(r"// →(.*)$", bloco, re.M)]
    assert _saida(bloco).splitlines() == esperado
