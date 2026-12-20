"""fuji/stdlib/math.py — Contas com número e com medida (fuji.math)."""

import math as _math

from .unidades import Medida, _eh_numero, _formatar


def _erro(*linhas):
    corpo = "\n".join(f"║  {l}" for l in linhas)
    return RuntimeError(
        f"\n╔══ ERRO FUJI — Matemática ═════════════════\n{corpo}\n"
        "╚═══════════════════════════════════════════")


def _extremo(conta, funcao):
    def f(*itens):
        if not itens or (len(itens) == 1 and isinstance(itens[0], (list, tuple)) and not itens[0]):
            raise _erro(f"{funcao}() precisa de pelo menos um valor, e a lista está vazia.",
                        "Dica: confira antes com  if len(lista) > 0 { ... }")
        return conta(*itens)
    f.__name__ = funcao
    return f


def _numero(x, funcao):
    if isinstance(x, Medida):
        raise _erro(
            f"{funcao}() recebe um número sem unidade, mas veio {x}.",
            f"Dica: divida pela unidade antes, ex.: {funcao}(x / (1 {x.unidade})).")
    if not _eh_numero(x):
        raise _erro(f"{funcao}() recebe um número, mas veio {_mostrar(x)}.")
    return x


def _mostrar(x):
    return f'"{x}" (texto)' if isinstance(x, str) else _formatar(x)


def sqrt(x):
    """Raiz quadrada. De medida também: raiz de 400 m2/s2 é 20 m/s."""
    if isinstance(x, Medida):
        return x.raiz()
    if _numero(x, "sqrt") < 0:
        raise _erro(
            f"A raiz quadrada de {_formatar(x)} não existe nos números reais.",
            "Dica: confira o sinal das contas que vieram antes.")
    return _math.sqrt(x)


def exp(x):
    try:
        return _math.exp(_numero(x, "exp"))
    except OverflowError:
        raise _erro(f"exp({_formatar(x)}) ficou grande demais pra Fuji calcular.") from None


def _log(x, funcao, conta):
    if _numero(x, funcao) <= 0:
        raise _erro(f"{funcao}() só existe para número maior que zero, mas veio {_formatar(x)}.")
    return conta(x)


def log(x):
    """Logaritmo natural (base e)."""
    return _log(x, "log", _math.log)


def log10(x):
    """Logaritmo na base 10."""
    return _log(x, "log10", _math.log10)


def sum(itens):
    """Soma uma lista de números, ou de medidas do mesmo tipo."""
    if not isinstance(itens, (list, tuple)):
        raise _erro("sum() recebe uma lista.", "Exemplo: fuji.math.sum([1, 2, 3])")
    if not itens:
        return 0
    for x in itens:
        if not isinstance(x, Medida) and not _eh_numero(x):
            raise _erro(
                f"sum() só soma números ou medidas, mas na lista tem {_mostrar(x)}.",
                "Dica: se o texto é um número, converta antes com float(texto).")
    total = itens[0]
    for x in itens[1:]:
        total = total + x
    return total


MODULE = {
    "abs":   abs,
    "min":   _extremo(min, "min"),
    "max":   _extremo(max, "max"),
    "sum":   sum,
    "pow":   pow,
    "sqrt":  sqrt,
    "exp":   exp,
    "log":   log,
    "log10": log10,
    "floor": _math.floor,
    "ceil":  _math.ceil,
    "round": round,
    "PI":    _math.pi,
    "E":     _math.e,
}
