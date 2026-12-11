"""
fuji/stdlib/json.py — Parsing e serializacao JSON com Result<T,E>
Retorna Ok(valor) ou Err(mensagem) para operacoes JSON.
"""
import json as _json
from fuji.interpreter import FujiOk, FujiErr


def parse(s: str) -> object:
    try:
        return FujiOk(_json.loads(s))
    except Exception as e:
        return FujiErr(f"json.parse: {e}")


def to_json(v) -> object:
    try:
        return FujiOk(_json.dumps(v, ensure_ascii=False))
    except Exception as e:
        return FujiErr(f"json.to_json: {e}")


MODULE = {
    "parse":   parse,
    "to_json": to_json,
}
