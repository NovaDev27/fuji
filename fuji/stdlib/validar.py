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
from ..idiomas import t as _t
from ..idiomas.nomes import apelidar as _apelidar
from fuji.interpreter import FujiOk, FujiErr

_EMAIL_RE = _re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")


def email(texto: str) -> object:
    if texto is None or not isinstance(texto, str):
        return FujiErr(_t("Entrada deve ser uma string"))
    if _EMAIL_RE.match(texto):
        return FujiOk(texto)
    return FujiErr(_t("'{0}' nao e um email valido", texto))


def numero_positivo(valor) -> object:
    if valor is None or not isinstance(valor, (int, float)):
        return FujiErr(_t("Entrada deve ser um numero"))
    if isinstance(valor, bool):
        return FujiErr(_t("Entrada deve ser um numero"))
    if valor > 0:
        return FujiOk(float(valor))
    return FujiErr(_t("{0} nao e um numero positivo", valor))


def tamanho_minimo(texto: str, n: int) -> object:
    if texto is None or not isinstance(texto, str):
        return FujiErr(_t("Entrada deve ser uma string"))
    if n is None or not isinstance(n, int):
        return FujiErr(_t("Limite deve ser um inteiro"))
    if len(texto) >= n:
        return FujiOk(texto)
    if n == 1:
        return FujiErr(_t("Texto nao pode ser vazio"))
    return FujiErr(_t("Texto deve ter no minimo {0} caractere(s), tem {1}", n, len(texto)))


MODULE = {
    "email": email,
    "numero_positivo": numero_positivo,
    "tamanho_minimo": tamanho_minimo,
}

_apelidar(globals())          # os nomes em inglês (fuji/idiomas/nomes.py)
