"""
tests/test_referencia.py — A página docs/referencia.md não pode mentir.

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
PITON = re.compile(r"FujiOk|FujiErr|NoneType|Traceback|<fn _|Errno|_Expectation|\bNone\b")


def _blocos(tipo):
    texto = open(PAGINA, encoding="utf-8").read()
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


def test_pagina_tem_exemplos():
    assert len(_blocos("fuji")) >= 12
    assert len(_blocos("fuji-erro")) >= 1


@pytest.mark.parametrize("i", range(len(_blocos("fuji"))))
def test_exemplo_roda_e_mostra_o_que_promete(i, tmp_path):
    src = _blocos("fuji")[i]
    saida = _rodar(src, tmp_path)
    linhas = [l.strip() for l in saida.splitlines()
              if l.strip() and not l.strip().startswith("teste ")]
    assert linhas == _esperado(src), f"bloco {i + 1}:\n{src}"
    assert not PITON.search(saida)


@pytest.mark.parametrize("i", range(len(_blocos("fuji-erro"))))
def test_exemplo_de_erro_para_com_a_mensagem(i, tmp_path):
    src = _blocos("fuji-erro")[i]
    esperado = re.search(r"//\s*erro:\s*(.*)$", src, flags=re.M).group(1).strip()
    with pytest.raises(RuntimeError) as exc:
        _rodar(src, tmp_path)
    assert "ERRO FUJI" in str(exc.value) and esperado in str(exc.value)


def test_teste_da_pagina_passa(tmp_path):
    blocos = [b for b in _blocos("fuji") if 'test "' in b]
    assert blocos, "a página mostra pelo menos um teste nativo"
    for b in blocos:
        assert "FALHOU" not in _rodar(b, tmp_path)


def test_links_da_pagina_existem():
    texto = open(PAGINA, encoding="utf-8").read()
    links = re.findall(r"\]\(([^)#]+\.md)(?:#([^)]+))?\)", texto)
    assert links
    for alvo, ancora in links:
        caminho = os.path.normpath(os.path.join(RAIZ, "docs", alvo))
        assert os.path.isfile(caminho), alvo
        if ancora:                        # #instalação → "## Instalação"
            titulos = re.findall(r"^#+\s+(.*)$", open(caminho, encoding="utf-8").read(), flags=re.M)
            assert ancora in [t.strip().lower().replace(" ", "-") for t in titulos], (alvo, ancora)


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
