"""fuji/stdlib/math.py — Contas com número e com medida (fuji.math)."""

import math as _math

from ..idiomas import t as _t
from .unidades import Medida, _eh_numero, _formatar


def _erro(*linhas):
    corpo = "\n".join(f"║  {l}" for l in linhas)
    return RuntimeError(
        _t("\n"
           "╔══ ERRO FUJI — Matemática ═════════════════\n"
           "{0}\n"
           "╚═══════════════════════════════════════════", corpo))


def _extremo(conta, funcao):
    def f(*itens):
        if not itens or (len(itens) == 1 and isinstance(itens[0], (list, tuple)) and not itens[0]):
            raise _erro(_t("{0}() precisa de pelo menos um valor, e a lista está vazia.", funcao),
                        _t("Dica: confira antes com  if len(lista) > 0 { ... }"))
        return conta(*itens)
    f.__name__ = funcao
    return f


def _numero(x, funcao):
    if isinstance(x, Medida):
        raise _erro(
            _t("{0}() recebe um número sem unidade, mas veio {1}.", funcao, x),
            _t("Dica: divida pela unidade antes, ex.: {0}(x / (1 {1})).", funcao, x.unidade))
    if not _eh_numero(x):
        raise _erro(_t("{0}() recebe um número, mas veio {1}.", funcao, _mostrar(x)))
    return x


def _mostrar(x):
    return _t('"{0}" (texto)', x) if isinstance(x, str) else _formatar(x)


def sqrt(x):
    """Raiz quadrada. De medida também: raiz de 400 m2/s2 é 20 m/s."""
    if isinstance(x, Medida):
        return x.raiz()
    if _numero(x, "sqrt") < 0:
        raise _erro(
            _t("A raiz quadrada de {0} não existe nos números reais.", _formatar(x)),
            _t("Dica: confira o sinal das contas que vieram antes."))
    return _math.sqrt(x)


def exp(x):
    try:
        return _math.exp(_numero(x, "exp"))
    except OverflowError:
        raise _erro(_t("exp({0}) ficou grande demais pra Fuji calcular.", _formatar(x))) from None


def _log(x, funcao, conta):
    if _numero(x, funcao) <= 0:
        raise _erro(_t("{0}() só existe para número maior que zero, mas veio {1}.", funcao, _formatar(x)))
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
        raise _erro(_t("sum() recebe uma lista."), _t("Exemplo: fuji.math.sum([1, 2, 3])"))
    if not itens:
        return 0
    for x in itens:
        if not isinstance(x, Medida) and not _eh_numero(x):
            raise _erro(
                _t("sum() só soma números ou medidas, mas na lista tem {0}.", _mostrar(x)),
                _t("Dica: se o texto é um número, converta antes com float(texto)."))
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
