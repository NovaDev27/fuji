"""
fuji/stdlib/http.py — Requisicoes HTTP com Result<T,E>
Retorna Ok(conteudo) ou Err(mensagem) para operacoes de rede.
"""
import urllib.request as _request
import urllib.error as _error
from fuji.interpreter import FujiOk, FujiErr


def get(url: str) -> object:
    try:
        with _request.urlopen(url, timeout=30) as resp:
            body = resp.read().decode("utf-8", errors="replace")
        return FujiOk(body)
    except Exception as e:
        return FujiErr(f"http.get: {e}")


def post(url: str, data: str) -> object:
    try:
        encoded = data.encode("utf-8")
        req = _request.Request(url, data=encoded, method="POST")
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
        with _request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8", errors="replace")
        return FujiOk(body)
    except Exception as e:
        return FujiErr(f"http.post: {e}")


MODULE = {
    "get":  get,
    "post": post,
}
