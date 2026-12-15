"""
tests/test_referencia.py — As páginas docs/referencia.md e
docs/primeiros-passos.md não podem mentir.

Cada bloco ```fuji da página é executado. O que vem depois de `// →` nos
comentários é a saída esperada, linha por linha e na ordem. Blocos
```fuji-erro precisam parar com ERRO FUJI contendo o texto de `// erro:`.
"""
import io
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fuji.lexer       import Lexer
from fuji.parser      import Parser
from fuji.interpreter import Interpreter, FujiOutput

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGINA = os.path.join(RAIZ, "docs", "referencia.md")
PASSOS = os.path.join(RAIZ, "docs", "primeiros-passos.md")
PAGINAS = {"referencia": PAGINA, "primeiros-passos": PASSOS}
PITON = re.compile(r"FujiOk|FujiErr|NoneType|Traceback|<fn _|Errno|_Expectation|\bNone\b")


def _blocos(tipo, pagina=PAGINA):
    texto = open(pagina, encoding="utf-8").read()
    return re.findall(rf"```{tipo}\n(.*?)```", texto, flags=re.S)


def _rodar(src, pasta):
    out = io.StringIO()
    antes = os.getcwd()
    os.chdir(pasta)                       # r.animar e afins não sujam o repo
    try:
        Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(src).tokenize()).parse())
    finally:
        os.chdir(antes)
    return out.getvalue()


def _esperado(src):
    return [m.strip() for m in re.findall(r"//\s*→\s*(.*)$", src, flags=re.M)]


def _casos(tipo):
    return [pytest.param(pagina, i, id=f"{nome}-{i + 1}")
            for nome, pagina in PAGINAS.items()
            for i in range(len(_blocos(tipo, pagina)))]


def test_pagina_tem_exemplos():
    assert len(_blocos("fuji")) >= 12
    assert len(_blocos("fuji-erro")) >= 1
    assert len(_blocos("fuji", PASSOS)) >= 6
    assert len(_blocos("fuji-erro", PASSOS)) >= 1


@pytest.mark.parametrize("pagina, i", _casos("fuji"))
def test_exemplo_roda_e_mostra_o_que_promete(pagina, i, tmp_path):
    src = _blocos("fuji", pagina)[i]
    saida = _rodar(src, tmp_path)
    linhas = [l.strip() for l in saida.splitlines()
              if l.strip() and not l.strip().startswith("teste ")]
    assert linhas == _esperado(src), f"bloco {i + 1}:\n{src}"
    assert not PITON.search(saida)


@pytest.mark.parametrize("pagina, i", _casos("fuji-erro"))
def test_exemplo_de_erro_para_com_a_mensagem(pagina, i, tmp_path):
    src = _blocos("fuji-erro", pagina)[i]
    esperado = re.search(r"//\s*erro:\s*(.*)$", src, flags=re.M).group(1).strip()
    with pytest.raises(RuntimeError) as exc:
        _rodar(src, tmp_path)
    assert "ERRO FUJI" in str(exc.value) and esperado in str(exc.value)


@pytest.mark.parametrize("pagina", PAGINAS.values(), ids=PAGINAS.keys())
def test_teste_da_pagina_passa(pagina, tmp_path):
    blocos = [b for b in _blocos("fuji", pagina) if 'test "' in b]
    assert blocos, "a página mostra pelo menos um teste nativo"
    for b in blocos:
        saida = _rodar(b, tmp_path)
        assert "FALHOU" not in saida and "OK" in saida


@pytest.mark.parametrize("pagina", PAGINAS.values(), ids=PAGINAS.keys())
def test_links_da_pagina_existem(pagina):
    texto = open(pagina, encoding="utf-8").read()
    links = re.findall(r"\]\(([^)#]+\.md)(?:#([^)]+))?\)", texto)
    assert links
    for alvo, ancora in links:
        caminho = os.path.normpath(os.path.join(RAIZ, "docs", alvo))
        assert os.path.isfile(caminho), alvo
        if ancora:                        # #instalação → "## Instalação"
            titulos = re.findall(r"^#+\s+(.*)$", open(caminho, encoding="utf-8").read(), flags=re.M)
            # mesma regra do GitHub: minúsculas, sem pontuação, espaço vira hífen
            slugs = [re.sub(r"[^\w\- ]", "", t.strip().lower()).replace(" ", "-") for t in titulos]
            assert ancora in slugs, (alvo, ancora)


def test_unidade_errada_para_antes_de_rodar(tmp_path):
    """O bloco de erro de unidade promete que nem o print de antes aparece."""
    bloco = next(b for b in _blocos("fuji-erro") if 'print("começou")' in b)
    out = io.StringIO()
    antes = os.getcwd()
    os.chdir(tmp_path)
    try:
        with pytest.raises(RuntimeError) as exc:
            Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(bloco).tokenize()).parse())
    finally:
        os.chdir(antes)
    assert out.getvalue() == ""
    assert "nenhuma linha do programa rodou" in str(exc.value)


# Cada recurso novo da 0.3 aparece pelo menos uma vez num bloco testado.
RECURSOS_03 = {
    "valor dentro do texto": r'"[^"\n]*\{[a-z]',
    "chave literal {{ }}": r"\{\{",
    "map": r"\.map\(\|",
    "filter": r"\.filter\(\|",
    "for chave, valor": r"\bfor \w+, \w+ in\b",
    "div": r"\bdiv\b",
    "temperatura": r"°C",
    "cifrar": r"\bcifrar\(",
    "decifrar": r"\bdecifrar\(",
    "gerar_par": r"\bgerar_par\(",
    "assinar com par de chaves": r"\bassinar_com_privada\(",
    "conferir com par de chaves": r"\bconferir_com_publica\(",
    "fuji.pinos": r"import fuji\.pinos",
    "fuji.serial": r"import fuji\.serial",
}


@pytest.mark.parametrize("recurso", RECURSOS_03)
def test_recurso_da_03_tem_exemplo_testado(recurso):
    blocos = "\n".join(_blocos("fuji"))
    assert re.search(RECURSOS_03[recurso], blocos), recurso


def test_robo_tem_as_linhas_que_o_titulo_promete():
    texto = open(PAGINA, encoding="utf-8").read()
    n, bloco = re.search(r"## Um robô em (\d+) linhas\n.*?```fuji\n(.*?)```", texto, flags=re.S).groups()
    assert len(bloco.splitlines()) == int(n)


def test_tabela_de_unidades_bate_com_o_codigo():
    from fuji.stdlib.unidades import _UNIDADES
    texto = open(PAGINA, encoding="utf-8").read()
    tabela = texto[texto.index("| Grandeza |"):texto.index("A unidade vai colada")]
    na_pagina = set(re.findall(r"`([^`]+)`", tabela))
    assert na_pagina == set(_UNIDADES), set(_UNIDADES) ^ na_pagina
