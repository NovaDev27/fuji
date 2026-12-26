"""
fuji/idiomas — A Fuji fala inglês (padrão) ou português

As mensagens são escritas no código em português, dentro de t("..."), e o
catálogo (en.py) tem a versão em inglês de cada uma:

    t("Não conheço a moeda {0}.", "XYZ")   ->  Unknown currency XYZ.

O idioma é escolhido uma vez, antes de tudo carregar:

    fuji --lang pt programa.fj      ou      FUJI_LANG=pt

Os nomes não dependem do idioma: fuji.finance e fuji.financeiro são o mesmo
módulo, e valor.split(3) é o mesmo que valor.dividir(3) (ver nomes.py). O que
muda com o idioma é o texto: mensagens, chaves dos dicionários que a
biblioteca devolve e o jeito de escrever número com vírgula ou ponto.
"""

import os
import re
import sys

IDIOMAS = ("en", "pt")


def _escolher() -> str:
    pedido = os.environ.get("FUJI_LANG", "")
    # `fuji --lang pt arquivo.fj`: precisa valer antes de os módulos carregarem.
    if len(sys.argv) > 2 and sys.argv[1] == "--lang":
        pedido = sys.argv[2]
    pedido = pedido.strip().lower()[:2]
    return pedido if pedido in IDIOMAS else "en"


IDIOMA = _escolher()
EM_INGLES = IDIOMA == "en"

if EM_INGLES:
    from .en import TEXTOS as _TEXTOS
else:
    _TEXTOS = {}

_LUGAR = re.compile(r"\{(\d+)\}")


def t(modelo: str, *valores) -> str:
    """O texto no idioma escolhido, com {0}, {1}... trocados pelos valores."""
    texto = _TEXTOS.get(modelo, modelo)
    if not valores:
        return texto
    return _LUGAR.sub(lambda m: str(valores[int(m.group(1))]), texto)


def chaves(d: dict) -> dict:
    """O dicionário que a biblioteca devolve, com as chaves no idioma escolhido."""
    return {t(k): v for k, v in d.items()} if EM_INGLES else d
