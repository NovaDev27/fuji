"""
Read a .fj file the way the editor saved it.

On Windows the same `print("Zoë")` arrives in several formats:
- UTF-8 without BOM: Notepad on Windows 11, VS Code, nano;
- UTF-8 with BOM: the "UTF-8 with BOM" option of Notepad;
- UTF-16 with BOM: `echo ... > hello.fj` in PowerShell 5.1, or "Unicode" in
  Notepad;
- ANSI (cp1252): older versions of Notepad, or "ANSI" in the current one.

Beginners don't know what an encoding is, so Fuji accepts all of them.
"""

from pathlib import Path

_BOM_UTF8 = b"\xef\xbb\xbf"
_BOM_UTF16 = (b"\xff\xfe", b"\xfe\xff")


def decode(data: bytes) -> str:
    if data.startswith(_BOM_UTF8):
        return data[len(_BOM_UTF8):].decode("utf-8")
    if data.startswith(_BOM_UTF16):
        return data.decode("utf-16")          # the BOM tells the byte order and goes away
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        # Not UTF-8: on Windows it is almost always ANSI. cp1252 covers accents (é, ç, ñ...).
        return data.decode("cp1252", errors="replace")


def read_source(path) -> str:
    return decode(Path(path).read_bytes())
