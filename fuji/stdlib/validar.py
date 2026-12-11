"""
fuji/stdlib/validar.py — Validacao de tipos de entrada com Result<T,E>

Funcoes:
    validar.email(texto)        → Result<str, str>
    validar.numero_positivo(v)  → Result<float, str>
    validar.tamanho_minimo(t,n) → Result<str, str>

Cada funcao retorna Ok(valor) se valido, ou Err(mensagem) se invalido.
Uso no Fuji:
    import fuji.validar
    let r = fuji.validar.email("user@example.com")?
"""
import re as _re
from fuji.interpreter import FujiOk, FujiErr

_EMAIL_RE = _re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")


def email(texto: str) -> object:
    if texto is None or not isinstance(texto, str):
        return FujiErr("Entrada deve ser uma string")
    if _EMAIL_RE.match(texto):
        return FujiOk(texto)
    return FujiErr(f"'{texto}' nao e um email valido")


def numero_positivo(valor) -> object:
    if valor is None or not isinstance(valor, (int, float)):
        return FujiErr("Entrada deve ser um numero")
    if isinstance(valor, bool):
        return FujiErr("Entrada deve ser um numero")
    if valor > 0:
        return FujiOk(float(valor))
    return FujiErr(f"{valor} nao e um numero positivo")


def tamanho_minimo(texto: str, n: int) -> object:
    if texto is None or not isinstance(texto, str):
        return FujiErr("Entrada deve ser uma string")
    if n is None or not isinstance(n, int):
        return FujiErr("Limite deve ser um inteiro")
    if len(texto) >= n:
        return FujiOk(texto)
    if n == 1:
        return FujiErr("Texto nao pode ser vazio")
    return FujiErr(f"Texto deve ter no minimo {n} caractere(s), tem {len(texto)}")


MODULE = {
    "email": email,
    "numero_positivo": numero_positivo,
    "tamanho_minimo": tamanho_minimo,
}
