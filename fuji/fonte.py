"""
Ler um arquivo .fj do jeito que o editor salvou.

No Windows, o mesmo `print("Olá")` chega em vários formatos:
- UTF-8 sem BOM: Bloco de Notas do Windows 11, VS Code, nano;
- UTF-8 com BOM: opção "UTF-8 com BOM" do Bloco de Notas;
- UTF-16 com BOM: `echo ... > ola.fj` no PowerShell 5.1, ou "Unicode" no
  Bloco de Notas;
- ANSI (cp1252): Bloco de Notas antigo, ou "ANSI" no atual.

Quem está começando não sabe o que é codificação, então a Fuji aceita todos.
"""

from pathlib import Path

_BOM_UTF8 = b"\xef\xbb\xbf"
_BOM_UTF16 = (b"\xff\xfe", b"\xfe\xff")


def decodificar(dados: bytes) -> str:
    if dados.startswith(_BOM_UTF8):
        return dados[len(_BOM_UTF8):].decode("utf-8")
    if dados.startswith(_BOM_UTF16):
        return dados.decode("utf-16")          # o BOM diz a ordem dos bytes e some
    try:
        return dados.decode("utf-8")
    except UnicodeDecodeError:
        # Não é UTF-8: no Windows, quase sempre é ANSI. O cp1252 cobre os
        # acentos do português (á, ç, ã...).
        return dados.decode("cp1252", errors="replace")


def ler_fonte(caminho) -> str:
    return decodificar(Path(caminho).read_bytes())
