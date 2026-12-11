"""
fuji/stdlib/datetime.py — Operacoes de data e hora com Result<T,E>
Retorna Ok(valor) ou Err(mensagem).
"""
from datetime import datetime as _datetime, date as _date
from fuji.interpreter import FujiOk, FujiErr


def now() -> object:
    try:
        return FujiOk(_datetime.now().isoformat())
    except Exception as e:
        return FujiErr(f"datetime.now: {e}")


def format(dt_str: str, fmt: str) -> object:
    try:
        dt = _datetime.fromisoformat(dt_str)
        return FujiOk(dt.strftime(fmt))
    except Exception as e:
        return FujiErr(f"datetime.format: {e}")


def parse_date(s: str) -> object:
    try:
        dt = _datetime.fromisoformat(s)
        return FujiOk(dt.date().isoformat())
    except Exception as e:
        return FujiErr(f"datetime.parse_date: {e}")


MODULE = {
    "now":        now,
    "format":     format,
    "parse_date": parse_date,
}
