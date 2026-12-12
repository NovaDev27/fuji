"""
fuji/stdlib/json.py — Parsing e serializacao JSON com Result<T,E>
Retorna Ok(valor) ou Err(mensagem) para operacoes JSON.
"""
import json as _json
from fuji.interpreter import FujiOk, FujiErr, nome_do_tipo
from fuji.bridges.python_bridge import py_to_fuji, fuji_to_py

_MOTIVOS = {
    "Expecting property name enclosed in double quotes": "a chave precisa estar entre aspas duplas",
    "Expecting value": "esperava um valor (texto, número, lista, objeto, true, false ou null)",
    "Expecting ',' delimiter": "faltou uma vírgula",
    "Expecting ':' delimiter": "faltou ':' entre a chave e o valor",
    "Unterminated string starting at": "um texto abriu aspas e não fechou",
    "Extra data": "sobrou coisa depois do fim do JSON",
    "Invalid control character at": "tem quebra de linha ou tab dentro de um texto",
}


def parse(s: str) -> object:
    if not isinstance(s, str):
        return FujiErr(f"json.parse: precisa de texto, mas veio {nome_do_tipo(s)}")
    try:
        return FujiOk(py_to_fuji(_json.loads(s)))
    except _json.JSONDecodeError as e:
        motivo = _MOTIVOS.get(e.msg, "o texto não é um JSON válido")
        return FujiErr(f"json.parse: {motivo} (linha {e.lineno}, coluna {e.colno})")


def to_json(v) -> object:
    try:
        return FujiOk(_json.dumps(fuji_to_py(v), ensure_ascii=False))
    except (TypeError, ValueError):
        return FujiErr(f"json.to_json: {nome_do_tipo(v)} não tem como virar JSON "
                       "(só texto, número, bool, null, lista e dicionário)")


MODULE = {
    "parse":   parse,
    "to_json": to_json,
}
