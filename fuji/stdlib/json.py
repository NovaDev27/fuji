"""
fuji/stdlib/json.py — Parsing e serializacao JSON com Result<T,E>
Retorna Ok(valor) ou Err(mensagem) para operacoes JSON.
"""
import json as _json
from ..idiomas import t as _t
from ..idiomas.nomes import apelidar as _apelidar
from fuji.interpreter import FujiOk, FujiErr, nome_do_tipo
from fuji.bridges.python_bridge import py_to_fuji, fuji_to_py

_MOTIVOS = {
    "Expecting property name enclosed in double quotes": _t("a chave precisa estar entre aspas duplas"),
    "Expecting value": _t("esperava um valor (texto, número, lista, objeto, true, false ou null)"),
    "Expecting ',' delimiter": _t("faltou uma vírgula"),
    "Expecting ':' delimiter": _t("faltou ':' entre a chave e o valor"),
    "Unterminated string starting at": _t("um texto abriu aspas e não fechou"),
    "Extra data": _t("sobrou coisa depois do fim do JSON"),
    "Invalid control character at": _t("tem quebra de linha ou tab dentro de um texto"),
}


def parse(s: str) -> object:
    if not isinstance(s, str):
        return FujiErr(_t("json.parse: precisa de texto, mas veio {0}", nome_do_tipo(s)))
    try:
        return FujiOk(py_to_fuji(_json.loads(s)))
    except _json.JSONDecodeError as e:
        motivo = _MOTIVOS.get(e.msg, _t("o texto não é um JSON válido"))
        return FujiErr(_t("json.parse: {0} (linha {1}, coluna {2})", motivo, e.lineno, e.colno))


def to_json(v) -> object:
    try:
        return FujiOk(_json.dumps(fuji_to_py(v), ensure_ascii=False))
    except (TypeError, ValueError):
        return FujiErr(_t("json.to_json: {0} não tem como virar JSON (só texto, número, bool, null, "
                          "lista e dicionário)", nome_do_tipo(v)))


def _sem_forma_unica(v):
    """Nome do primeiro valor que não tem forma canônica única, ou None."""
    if isinstance(v, float):
        return _t("número com vírgula")
    if isinstance(v, dict):
        for k, x in v.items():
            if not isinstance(k, str):
                return _t("chave de dicionário que não é texto")
            ruim = _sem_forma_unica(x)
            if ruim:
                return ruim
    elif isinstance(v, list):
        for x in v:
            ruim = _sem_forma_unica(x)
            if ruim:
                return ruim
    elif not (v is None or isinstance(v, (str, int, bool))):
        return _t("valor que não é texto, número, bool, null, lista ou dicionário")
    return None


def canonico(v) -> object:
    """JSON na forma canônica: chaves em ordem, sem espaço, acento como é.

    O mesmo valor dá sempre o mesmo texto, em qualquer máquina, então dá pra
    tirar hash ou assinar o resultado. Número com vírgula não entra (0.1 tem
    mais de um jeito de ser escrito): use inteiro ou texto.
    """
    py = fuji_to_py(v)
    ruim = _sem_forma_unica(py)
    if ruim:
        return FujiErr(_t("json.canonico: {0} não tem forma canônica única (use texto, número "
                          "inteiro, bool, null, lista e dicionário)", ruim))
    return FujiOk(_json.dumps(py, ensure_ascii=False, sort_keys=True, separators=(",", ":")))


MODULE = {
    "parse":    parse,
    "to_json":  to_json,
    "canonico": canonico,
}

_apelidar(globals())          # os nomes em inglês (fuji/idiomas/nomes.py)
