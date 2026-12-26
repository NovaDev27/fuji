"""
fuji/stdlib/financeiro.py — Dinheiro, juros, Pix, boleto, documento, dia útil e livro-razão

A regra de projeto é uma só: centavo não some e não aparece. Dinheiro é guardado
em centavos inteiros (nunca em float), toda conta que precisa arredondar diz como
arredondou, e o que vem de fora (documento, Pix, boleto) volta como Ok ou Err.

Nada aqui fala com banco nem move dinheiro: são as contas, os formatos e o
registro que ficam em volta disso.

    import fuji.financeiro as fin
    let total = fin.reais("100,00")
    print(total.dividir(3))        // [R$ 33,34, R$ 33,33, R$ 33,33]
"""

import datetime as _dt
import hashlib as _hashlib
import json as _json
import os as _os
import re as _re
import threading as _threading
import unicodedata as _unicodedata
from decimal import (Decimal, InvalidOperation, ROUND_DOWN, ROUND_HALF_EVEN,
                     ROUND_HALF_UP, localcontext)
from ..idiomas import EM_INGLES, chaves as _chaves, t as _t
from ..idiomas.nomes import apelidar as _apelidar


def _erro(*linhas):
    corpo = "\n".join(f"║  {l}" for l in linhas)
    return RuntimeError(
        _t("\n"
           "╔══ ERRO FUJI — Financeiro ═════════════════\n"
           "{0}\n"
           "╚═══════════════════════════════════════════", corpo))


def _ok(valor):
    from fuji.interpreter import FujiOk
    return FujiOk(valor)


def _err(motivo):
    from fuji.interpreter import FujiErr
    return FujiErr(motivo)


def _mostrar(x):
    from fuji.interpreter import mostrar_dentro
    return mostrar_dentro(x)


def _vazio(x):
    return x is None or type(x).__name__ == "FujiNull"


def _eh_inteiro(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _inteiro(x, nome, minimo, exemplo):
    if not _eh_inteiro(x) or x < minimo:
        raise _erro(_t("{0} precisa ser um número inteiro a partir de {1}, mas veio {2}.",
                       nome, minimo, _mostrar(x)),
                    _t("Exemplo: {0}", exemplo))
    return x


def _decimal(x, nome, exemplo):
    """Número da Fuji -> Decimal com os dígitos que a pessoa escreveu (1.99 é 1.99)."""
    d = None
    if _eh_inteiro(x):
        d = Decimal(x)
    elif isinstance(x, float):
        d = Decimal(repr(float(x)))
    elif isinstance(x, str):
        t = x.strip()
        if _re.fullmatch(r"[+-]?\d+([.,]\d+)?", t, _re.ASCII):
            d = Decimal(t.replace(",", "."))
    if d is None or not d.is_finite():
        raise _erro(_t("{0} precisa ser um número, mas veio {1}.", nome, _mostrar(x)), _t("Exemplo: {0}", exemplo))
    return d


# ── Dinheiro ─────────────────────────────────────────────────────────────────

# símbolo e casas decimais de cada moeda
_MOEDAS = {"BRL": ("R$", 2), "USD": ("US$", 2), "EUR": ("€", 2), "GBP": ("£", 2), "JPY": ("¥", 0)}

_ARREDONDAR = {"par": ROUND_HALF_EVEN, "cima": ROUND_HALF_UP, "truncar": ROUND_DOWN}


_ARREDONDAR_EN = {"even": "par", "up": "cima", "truncate": "truncar"}


def _arredondar(d, modo="par"):
    """Decimal de centavos -> centavos inteiros."""
    modo = _ARREDONDAR_EN.get(modo, modo) if isinstance(modo, str) else modo
    if modo not in _ARREDONDAR:
        raise _erro(_t("Não conheço o arredondamento {0}.", _mostrar(modo)),
                    _t('Use "par" (meio centavo vai pro par, padrão), "cima" (meio centavo sobe) ou '
                       '"truncar" (corta).'))
    with localcontext() as c:
        c.prec = 60
        return int(d.quantize(Decimal(1), rounding=_ARREDONDAR[modo]))


class Dinheiro:
    """Um valor em uma moeda, guardado em centavos inteiros. Não muda depois de criado."""

    __slots__ = ("_c", "_m")

    def __init__(self, centavos, moeda="BRL"):
        object.__setattr__(self, "_c", centavos)
        object.__setattr__(self, "_m", moeda)

    def __setattr__(self, nome, valor):
        raise _erro(_t("Dinheiro não muda depois de criado (tentou mudar '{0}').", nome),
                    _t("Dica: faça a conta e guarde num nome novo."))

    # ── o que dá pra ler ──
    @property
    def centavos(self):
        return self._c

    @property
    def moeda(self):
        return self._m

    @property
    def decimal(self):
        """Texto com ponto, do jeito que API e banco de dados pedem: "1234.56"."""
        casas = _MOEDAS[self._m][1]
        s = str(abs(self._c)).rjust(casas + 1, "0")
        corpo = f"{s[:-casas]}.{s[-casas:]}" if casas else s
        return ("-" if self._c < 0 else "") + corpo

    def __str__(self):
        inteiro, _, resto = self.decimal.lstrip("-").partition(".")
        inteiro = f"{int(inteiro):,}"
        if not EM_INGLES:
            inteiro = inteiro.replace(",", ".")
        return (("-" if self._c < 0 else "") + _MOEDAS[self._m][0] + " " + inteiro
                + (("." if EM_INGLES else ",") + resto if resto else ""))

    __repr__ = __str__

    # ── contas ──
    def _mesma_moeda(self, outro, verbo):
        if not isinstance(outro, Dinheiro):
            raise _erro(_t("Não dá pra {0} dinheiro ({1}) com {2}.", verbo, self, _mostrar(outro)),
                        _t('Dica: transforme em dinheiro antes, ex.: fin.reais("10,00").'))
        if outro._m != self._m:
            raise _erro(_t("Não dá pra {0} {1} com {2}: {3} e {4}.", verbo, self._m, outro._m, self, outro),
                        _t("Dica: converta antes, com a cotação que você escolheu: "
                           'valor.converter("{0}", cotacao).', self._m))
        return outro

    def __add__(self, o):
        return Dinheiro(self._c + self._mesma_moeda(o, _t("somar"))._c, self._m)

    def __radd__(self, o):
        self._mesma_moeda(o, _t("somar"))

    def __sub__(self, o):
        return Dinheiro(self._c - self._mesma_moeda(o, _t("subtrair"))._c, self._m)

    def __rsub__(self, o):
        self._mesma_moeda(o, _t("subtrair"))

    def __mul__(self, n):
        if isinstance(n, Dinheiro):
            raise _erro(_t("Não dá pra multiplicar dinheiro por dinheiro ({0} * {1}).", self, n))
        if not _eh_inteiro(n):
            raise _erro(_t("{0} * {1} pode não dar centavo certo, e a Fuji não arredonda calada.",
                           self, _mostrar(n)),
                        _t("Dica: use valor.vezes({0}), que arredonda no centavo, ou "
                           "valor.porcento(10).", _mostrar(n)))
        return Dinheiro(self._c * n, self._m)

    __rmul__ = __mul__

    def __truediv__(self, o):
        if isinstance(o, Dinheiro):
            self._mesma_moeda(o, _t("comparar"))
            if o._c == 0:
                raise _erro(_t("Não dá pra dividir {0} por {1}: é divisão por zero.", self, o))
            return self._c / o._c
        if _eh_inteiro(o) and o != 0 and self._c % o == 0:
            return Dinheiro(self._c // o, self._m)
        if _eh_inteiro(o) and o > 0:
            raise _erro(_t("{0} dividido por {1} não dá centavo certo: sobrariam centavos.", self, o),
                        _t("Dica: valor.dividir({0}) devolve {1} partes que somam o total.", o, o))
        raise _erro(_t("Não dá pra dividir dinheiro ({0}) por {1}.", self, _mostrar(o)),
                    _t("Dica: valor.dividir(3) reparte em 3; valor.vezes(0.5) multiplica e arredonda."))

    def _sem_resto(self, o):
        raise _erro(_t("'%' e 'div' não existem pra dinheiro."),
                    _t("Dica: valor.dividir(3) reparte sem perder centavo."))

    __mod__ = __rmod__ = __floordiv__ = __rfloordiv__ = __pow__ = _sem_resto

    def __rtruediv__(self, o):
        raise _erro(_t("Não dá pra dividir {0} por dinheiro ({1}).", _mostrar(o), self))

    def __neg__(self):
        return Dinheiro(-self._c, self._m)

    def __abs__(self):
        return Dinheiro(abs(self._c), self._m)

    def __lt__(self, o):
        return self._c < self._mesma_moeda(o, _t("comparar"))._c

    def __le__(self, o):
        return self._c <= self._mesma_moeda(o, _t("comparar"))._c

    def __gt__(self, o):
        return self._c > self._mesma_moeda(o, _t("comparar"))._c

    def __ge__(self, o):
        return self._c >= self._mesma_moeda(o, _t("comparar"))._c

    def __eq__(self, o):
        return isinstance(o, Dinheiro) and (self._c, self._m) == (o._c, o._m)

    def __ne__(self, o):
        return not self == o

    def __hash__(self):
        return hash((self._c, self._m))

    def __copy__(self):
        return self

    def __deepcopy__(self, memo):
        return self

    def vezes(self, numero, arredondar="par"):
        """Multiplica por número quebrado e arredonda no centavo."""
        d = _decimal(numero, _t("O número de vezes()"), _t("valor.vezes(1.05)"))
        with localcontext() as c:
            c.prec = 60
            return Dinheiro(_arredondar(Decimal(self._c) * d, arredondar), self._m)

    def porcento(self, p, arredondar="par"):
        """valor.porcento(10) são 10% do valor."""
        d = _decimal(p, _t("A porcentagem"), _t("valor.porcento(2.5)"))
        with localcontext() as c:
            c.prec = 60
            return Dinheiro(_arredondar(Decimal(self._c) * d / 100, arredondar), self._m)

    def dividir(self, partes):
        """Reparte em partes iguais. As primeiras levam o centavo que sobra; a soma bate."""
        n = _inteiro(partes, _t("O número de partes"), 1, _t("valor.dividir(3)"))
        return self.repartir([1] * n)

    def repartir(self, pesos):
        """Reparte na proporção dos pesos, sem perder centavo (método do maior resto)."""
        ex = _t("valor.repartir([70, 20, 10])")
        if not isinstance(pesos, list) or not pesos:
            raise _erro(_t("repartir() recebe uma lista de pesos."), _t("Exemplo: {0}", ex))
        ps = [_decimal(p, _t("O peso"), ex) for p in pesos]
        with localcontext() as c:
            c.prec = 60
            soma = sum(ps)
            if any(p < 0 for p in ps) or soma == 0:
                raise _erro(_t("Os pesos não podem ser negativos nem somar zero."), _t("Exemplo: {0}", ex))
            total, sinal = abs(self._c), -1 if self._c < 0 else 1
            exatos = [Decimal(total) * p / soma for p in ps]
            inteiros = [int(e) for e in exatos]
            falta = total - sum(inteiros)
            ordem = sorted(range(len(ps)), key=lambda i: (-(exatos[i] - inteiros[i]), i))
            for i in ordem[:falta]:
                inteiros[i] += 1
        return [Dinheiro(sinal * v, self._m) for v in inteiros]

    def converter(self, moeda, cotacao, arredondar="par"):
        """Troca de moeda. cotacao = quanto custa 1 unidade desta moeda na outra."""
        m = _moeda(moeda)
        d = _decimal(cotacao, _t("A cotação"), _t('valor.converter("BRL", 5.43)'))
        if d <= 0:
            raise _erro(_t("A cotação precisa ser maior que zero."))
        with localcontext() as c:
            c.prec = 60
            ajuste = Decimal(10) ** (_MOEDAS[m][1] - _MOEDAS[self._m][1])
            return Dinheiro(_arredondar(Decimal(self._c) * d * ajuste, arredondar), m)


def _moeda(m):
    if not isinstance(m, str) or m not in _MOEDAS:
        raise _erro(_t("Não conheço a moeda {0}.", _mostrar(m)), _t("As que existem: ") + ", ".join(_MOEDAS))
    return m


# "1.234,56" (Brasil), "1234,56" e "1234.56" (API)
_VALOR_BR = _re.compile(r"\d{1,3}(\.\d{3})+,\d{1,2}|\d+,\d{1,2}", _re.ASCII)
_VALOR_EN = _re.compile(r"\d{1,3}(,\d{3})+\.\d{1,2}", _re.ASCII)      # 1,234.56: só no idioma inglês
_VALOR_PONTO = _re.compile(r"\d+(\.\d{1,2})?", _re.ASCII)


def _ler_valor(x, moeda):
    """(centavos, None) ou (None, motivo)."""
    casas = _MOEDAS[moeda][1]
    if _eh_inteiro(x):
        return x * 10 ** casas, None
    if isinstance(x, float):
        d = Decimal(repr(float(x)))
        if not d.is_finite():
            return None, _t("{0} não é um valor em dinheiro", _mostrar(x))
        if d != d.quantize(Decimal(1).scaleb(-casas)):
            return None, (_t("{0} tem mais casas do que {1} aceita. Isso costuma ser sobra de conta "
                             "com número quebrado", _mostrar(x), moeda))
        return int(d.scaleb(casas)), None
    if not isinstance(x, str):
        return None, _t("esperava texto ou número, mas veio {0}", _mostrar(x))
    t = x.replace("\u00a0", " ").strip()
    sinal = -1 if t.startswith("-") else 1
    t = t[1:].strip() if sinal < 0 else t
    simbolo = _MOEDAS[moeda][0]
    if t.startswith(simbolo):
        t = t[len(simbolo):].strip()
    if not casas and _re.fullmatch(r"\d{1,3}(,\d{3})+" if EM_INGLES else r"\d{1,3}(\.\d{3})+", t, _re.ASCII):
        t = t.replace("," if EM_INGLES else ".", "")                # sem centavos na moeda, o ponto só pode ser milhar
    if EM_INGLES and _VALOR_EN.fullmatch(t):
        t = t.replace(",", "")
    if _VALOR_BR.fullmatch(t):
        t = t.replace(".", "").replace(",", ".")
    elif not _VALOR_PONTO.fullmatch(t):
        if _re.fullmatch(r"\d{1,3}([.,]\d{3})+", t, _re.ASCII):
            return None, (_t('"{0}" tem dois sentidos: o separador é de milhar ou de centavo? '
                             'Escreva com os centavos, ex.: "1.234,00"', x))
        return None, _t('"{0}" não é um valor em dinheiro (ex.: "1.234,56" ou "1234.56")', x)
    d = Decimal(t).scaleb(casas)
    if d != int(d):
        return None, _t("{0} não tem centavos", moeda)
    return sinal * int(d), None


def dinheiro(valor, moeda="BRL"):
    """Dinheiro de um valor que está no seu programa. Para com erro se não for valor."""
    m = _moeda(moeda)
    c, motivo = _ler_valor(valor, m)
    if motivo:
        raise _erro(motivo + ".", _t('Exemplo: fin.dinheiro("10,50", "BRL")'))
    return Dinheiro(c, m)


def reais(valor):
    """fin.reais("1.234,56"), fin.reais(10) ou fin.reais(10.5)."""
    return dinheiro(valor, "BRL")


def ler_dinheiro(texto, moeda="BRL"):
    """O mesmo que dinheiro(), pra texto que veio de fora: devolve Ok ou Err."""
    m = _moeda(moeda)
    c, motivo = _ler_valor(texto, m)
    return _err(motivo) if motivo else _ok(Dinheiro(c, m))


def centavos(n, moeda="BRL"):
    """Dinheiro a partir de centavos inteiros: fin.centavos(1050) é R$ 10,50."""
    m = _moeda(moeda)
    if not _eh_inteiro(n):
        raise _erro(_t("centavos() recebe um número inteiro, mas veio {0}.", _mostrar(n)),
                    _t("Exemplo: fin.centavos(1050)"))
    return Dinheiro(n, m)


def somar(lista):
    """Soma uma lista de dinheiro da mesma moeda."""
    if not isinstance(lista, list) or not lista:
        raise _erro(_t("somar() recebe uma lista com pelo menos um valor."),
                    _t("Dica: lista vazia não diz a moeda; use fin.reais(0) nesse caso."))
    return _somar(lista)


def _somar(lista):
    total = _quantia(lista[0], _t("somar()"))
    for x in lista[1:]:
        total = total + x
    return total


def _quantia(x, onde, positivo=False):
    if not isinstance(x, Dinheiro):
        raise _erro(_t("{0} recebe dinheiro, mas veio {1}.", onde, _mostrar(x)),
                    _t('Dica: fin.reais("100,00")'))
    if positivo and x._c <= 0:
        raise _erro(_t("{0} precisa de um valor maior que zero, mas veio {1}.", onde, x))
    return x


# ── Taxas e juros ────────────────────────────────────────────────────────────

# quantos períodos cabem num ano (dia útil: convenção de 252 do mercado brasileiro)
_POR_ANO = {"mes": 12, "ano": 1, "dia util": 252}
_PERIODO_EN = {"month": "mes", "year": "ano", "business day": "dia util"}
_NOME_PERIODO = {"mes": _t("ao mês"), "ano": _t("ao ano"), "dia util": _t("ao dia útil")}


def _periodo(p):
    t = p.strip().lower().replace("ê", "e").replace("ú", "u") if isinstance(p, str) else p
    t = _PERIODO_EN.get(t, t) if isinstance(t, str) else t
    if t not in _POR_ANO:
        raise _erro(_t("Não conheço o período {0}.", _mostrar(p)), _t('Use "mes", "ano" ou "dia util".'))
    return t


class Taxa:
    """Uma taxa em % que sabe o período dela: 2% ao mês não se mistura com 2% ao ano."""

    __slots__ = ("_f", "_p")

    def __init__(self, fracao, periodo):
        self._f = fracao           # 2% -> Decimal("0.02")
        self._p = periodo

    @property
    def valor(self):
        """A taxa em %, como número."""
        return float(self._f * 100)

    @property
    def periodo(self):
        return _t(self._p)

    def em(self, periodo):
        """A taxa equivalente em outro período, por juros compostos."""
        p = _periodo(periodo)
        if p == self._p:
            return self
        with localcontext() as c:
            c.prec = 40
            expoente = Decimal(_POR_ANO[self._p]) / Decimal(_POR_ANO[p])
            return Taxa((1 + self._f) ** expoente - 1, p)

    def __str__(self):
        with localcontext() as c:
            c.prec = 60
            p = (self._f * 100).quantize(Decimal("0.000001"))
        t = format(p, "f").rstrip("0").rstrip(".")
        inteiro, _, resto = t.partition(".")
        return f"{inteiro}{'.' if EM_INGLES else ','}{resto.ljust(2, '0')}% {_NOME_PERIODO[self._p]}"

    __repr__ = __str__

    def __eq__(self, o):
        return isinstance(o, Taxa) and (self._f, self._p) == (o._f, o._p)

    def __hash__(self):
        return hash((self._f, self._p))

    def _nao(self, o):
        raise _erro(_t("Não dá pra fazer conta direto com a taxa {0}.", self),
                    _t("Dica: use fin.juros_compostos(valor, taxa, periodos), ou taxa.valor se quer "
                       "só o número."))

    __add__ = __radd__ = __sub__ = __rsub__ = __mul__ = __rmul__ = __truediv__ = __rtruediv__ = _nao

    def _comparar(self, o):
        if not isinstance(o, Taxa):
            raise _erro(_t("Só dá pra comparar taxa com taxa, mas veio {0}.", _mostrar(o)))
        if o._p != self._p:
            raise _erro(_t("Não dá pra comparar {0} com {1}: os períodos são diferentes.", self, o),
                        _t('Dica: converta antes, ex.: taxa.em("{0}").', self._p))
        return o._f

    def __lt__(self, o): return self._f < self._comparar(o)
    def __le__(self, o): return self._f <= self._comparar(o)
    def __gt__(self, o): return self._f > self._comparar(o)
    def __ge__(self, o): return self._f >= self._comparar(o)


def taxa(porcento, periodo):
    """fin.taxa(1.99, "mes") é 1,99% ao mês."""
    ex = _t('fin.taxa(1.99, "mes")')
    d = _decimal(porcento, _t("A taxa"), ex)
    if d <= -100:
        raise _erro(_t("A taxa precisa ser maior que -100%, mas veio {0}.", _mostrar(porcento)), _t("Exemplo: {0}",
                                                                                              ex))
    return Taxa(d / 100, _periodo(periodo))


def _taxa(t, onde, periodo=None):
    if not isinstance(t, Taxa):
        raise _erro(_t("{0} recebe uma taxa com período, mas veio {1}.", onde, _mostrar(t)),
                    _t('Dica: fin.taxa(2, "mes") é 2% ao mês.'))
    if periodo and t._p != periodo:
        raise _erro(_t("{0} precisa de taxa {1}, mas veio {2}.", onde, _NOME_PERIODO[periodo], t),
                    _t('Dica: taxa.em("{0}") dá a taxa equivalente.', periodo))
    return t


def juros_simples(valor, taxa, periodos):
    """Quanto o valor vira a juros simples. Os períodos são os da taxa."""
    _quantia(valor, _t("juros_simples()"))
    _taxa(taxa, _t("juros_simples()"))
    n = _inteiro(periodos, _t("O número de períodos"), 0, _t("fin.juros_simples(valor, taxa, 3)"))
    with localcontext() as c:
        c.prec = 60
        return Dinheiro(_arredondar(valor._c * (1 + taxa._f * n)), valor._m)


def juros_compostos(valor, taxa, periodos):
    """Quanto o valor vira a juros compostos. Os períodos são os da taxa."""
    _quantia(valor, _t("juros_compostos()"))
    _taxa(taxa, _t("juros_compostos()"))
    n = _inteiro(periodos, _t("O número de períodos"), 0, _t("fin.juros_compostos(valor, taxa, 12)"))
    with localcontext() as c:
        c.prec = 60
        return Dinheiro(_arredondar(valor._c * (1 + taxa._f) ** n), valor._m)


def cdi(valor, taxa_cdi, porcento_do_cdi, dias_uteis):
    """Rendimento bruto por X% do CDI, com o CDI parado na mesma taxa o tempo todo.

    A taxa diária do CDI é arredondada em 8 casas, como na divulgação. É antes de
    imposto: não desconta IR nem IOF.
    """
    _quantia(valor, "cdi()")
    _taxa(taxa_cdi, "cdi()", "ano")
    ex = _t('fin.cdi(valor, fin.taxa(14.9, "ano"), 100, 21)')
    pct = _decimal(porcento_do_cdi, _t("A porcentagem do CDI"), ex)
    n = _inteiro(dias_uteis, _t("O número de dias úteis"), 0, ex)
    with localcontext() as c:
        c.prec = 60
        diaria = taxa_cdi.em("dia util")._f.quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP)
        return Dinheiro(_arredondar(valor._c * (1 + diaria * pct / 100) ** n), valor._m)


def _parcelas(valor, t, n, amortizacao_de):
    linhas, saldo, moeda = [], valor._c, valor._m
    for i in range(1, n + 1):
        juros = _arredondar(saldo * t._f)
        amort = saldo if i == n else amortizacao_de(i, saldo, juros)
        saldo -= amort
        linhas.append(_chaves({"numero": i, "parcela": Dinheiro(juros + amort, moeda),
                       "juros": Dinheiro(juros, moeda), "amortizacao": Dinheiro(amort, moeda),
                       "saldo": Dinheiro(saldo, moeda)}))
    return linhas


def price(valor, taxa, parcelas):
    """Tabela Price: parcela fixa. A última acerta os centavos e zera o saldo."""
    _quantia(valor, "price()", positivo=True)
    _taxa(taxa, "price()", "mes")
    n = _inteiro(parcelas, _t("O número de parcelas"), 1, _t('fin.price(valor, fin.taxa(2, "mes"), 12)'))
    if taxa._f < 0:
        raise _erro(_t("A taxa do empréstimo não pode ser negativa."))
    with localcontext() as c:
        c.prec = 60
        if taxa._f == 0:
            fixa = _arredondar(Decimal(valor._c) / n)
        else:
            fixa = _arredondar(valor._c * taxa._f / (1 - (1 + taxa._f) ** -n))
        if fixa <= _arredondar(valor._c * taxa._f) and n > 1:
            raise _erro(_t("{0} é pouco pra {1} parcelas: arredondada no centavo, a parcela não "
                           "paga nem os juros.", valor, n), _t("Dica: use menos parcelas."))
        # valor pequeno demais: a parcela arredondada não pode pagar mais que o saldo
        return _parcelas(valor, taxa, n, lambda i, saldo, juros: min(max(fixa - juros, 0), saldo))


def sac(valor, taxa, parcelas):
    """Tabela SAC: amortização constante, parcela que diminui."""
    _quantia(valor, "sac()", positivo=True)
    _taxa(taxa, "sac()", "mes")
    n = _inteiro(parcelas, _t("O número de parcelas"), 1, _t('fin.sac(valor, fin.taxa(1, "mes"), 12)'))
    if taxa._f < 0:
        raise _erro(_t("A taxa do empréstimo não pode ser negativa."))
    partes = [p._c for p in valor.dividir(n)]
    with localcontext() as c:
        c.prec = 60
        return _parcelas(valor, taxa, n, lambda i, saldo, juros: partes[i - 1])


def cet(recebido, data, pagamentos):
    """Custo efetivo total, ao ano: a taxa que iguala o que a pessoa recebeu ao que ela paga.

    pagamentos é uma lista de {"data": "AAAA-MM-DD", "valor": dinheiro}. Conta dias
    corridos sobre 365. `recebido` já é sem tarifa, IOF e seguro que saíram do valor.
    """
    _quantia(recebido, _t("cet()"), positivo=True)
    inicio = _data(data)
    ex = _t('fin.cet(liquido, "2027-01-10", [{"data": "2027-02-10", "valor": fin.reais("550,00")}])')
    if not isinstance(pagamentos, list) or not pagamentos:
        raise _erro(_t("cet() recebe a lista de pagamentos."), _t("Exemplo: {0}", ex))
    fluxo = []
    for p in pagamentos:
        if isinstance(p, dict):                # {"date": ..., "value": ...} também vale
            p = {{"date": "data", "value": "valor"}.get(k, k): v for k, v in p.items()}
        if not isinstance(p, dict) or "data" not in p or "valor" not in p:
            raise _erro(_t('Cada pagamento precisa de "data" e "valor".'), _t("Exemplo: {0}", ex))
        v = recebido._mesma_moeda(_quantia(p["valor"], _t("O pagamento"), positivo=True), _t("comparar"))
        dias = (_data(p["data"]) - inicio).days
        if dias <= 0:
            raise _erro(_t("O pagamento de {0} não é depois de {1}, o dia em que o dinheiro saiu.",
                           p['data'], data))
        fluxo.append((dias, v._c))
    if sum(v for _, v in fluxo) < recebido._c:
        raise _erro(_t("Os pagamentos somam menos do que a pessoa recebeu: não há custo pra calcular."))

    def falta(x):
        return sum(Decimal(v) / (1 + x) ** (Decimal(d) / 365) for d, v in fluxo) - recebido._c

    with localcontext() as c:
        c.prec = 28
        baixo, alto = Decimal(0), Decimal(1)
        while falta(alto) > 0:
            alto *= 4
            if alto > Decimal(10) ** 12:
                raise _erro(_t("O custo passou de qualquer taxa razoável. Confira os valores e as datas."))
        for _ in range(90):
            meio = (baixo + alto) / 2
            if falta(meio) > 0:
                baixo = meio
            else:
                alto = meio
        return Taxa(alto.quantize(Decimal("0.000001")), "ano")


def atraso(valor, multa, juros_ao_mes, dias):
    """Conta em atraso: multa uma vez e juros simples por dia (mês de 30 dias)."""
    ex = _t("fin.atraso(valor, 2, 1, 15)   // 2% de multa, 1% ao mês, 15 dias")
    _quantia(valor, _t("atraso()"), positivo=True)
    m = _decimal(multa, _t("A multa em %"), ex)
    j = _decimal(juros_ao_mes, _t("O juro ao mês em %"), ex)
    n = _inteiro(dias, _t("O número de dias"), 0, ex)
    if m < 0 or j < 0:
        raise _erro(_t("Multa e juros não podem ser negativos."), _t("Exemplo: {0}", ex))
    with localcontext() as c:
        c.prec = 60
        vm = Dinheiro(_arredondar(valor._c * m / 100) if n else 0, valor._m)
        vj = Dinheiro(_arredondar(valor._c * j * n / 3000), valor._m)
    return _chaves({"multa": vm, "juros": vj, "total": valor + vm + vj})


# ── CPF, CNPJ e chave Pix ────────────────────────────────────────────────────

def _dv11(valores, pesos):
    resto = sum(v * p for v, p in zip(valores, pesos)) % 11
    return 0 if resto < 2 else 11 - resto


def _limpar(texto):
    return _re.sub(r"[.\-/\s]", "", texto).upper()


def _cpf_certo(d):
    if not _re.fullmatch(r"\d{11}", d, _re.ASCII) or len(set(d)) == 1:
        return False
    v = [int(x) for x in d]
    return (_dv11(v[:9], range(10, 1, -1)) == v[9] and _dv11(v[:10], range(11, 1, -1)) == v[10])


def _cnpj_certo(d):
    if not _re.fullmatch(r"[0-9A-Z]{12}\d{2}", d, _re.ASCII) or len(set(d)) == 1:
        return False
    v = [ord(x) - 48 for x in d]              # regra da Receita: 0-9 valem 0-9, A vale 17, Z vale 42
    pesos = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    return _dv11(v[:12], pesos[1:]) == v[12] and _dv11(v[:13], pesos) == v[13]


def cpf(texto):
    """Ok com o CPF formatado, ou Err. Confere a conta, não se o CPF existe na Receita."""
    if not isinstance(texto, str):
        return _err(_t("o CPF precisa vir como texto: número perde o zero da frente"))
    d = _limpar(texto)
    if not _re.fullmatch(r"\d{11}", d, _re.ASCII):
        return _err(_t("o CPF tem 11 números"))
    if not _cpf_certo(d):
        return _err(_t("os dígitos do CPF não conferem"))
    return _ok(f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}")


def cnpj(texto):
    """Ok com o CNPJ formatado, ou Err. Aceita o CNPJ com letras, que existe desde 2026."""
    if not isinstance(texto, str):
        return _err(_t("o CNPJ precisa vir como texto: número perde o zero da frente"))
    d = _limpar(texto)
    if not _re.fullmatch(r"[0-9A-Z]{12}\d{2}", d, _re.ASCII):
        return _err(_t("o CNPJ tem 12 letras ou números e mais 2 números no fim"))
    if not _cnpj_certo(d):
        return _err(_t("os dígitos do CNPJ não conferem"))
    return _ok(f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}")


def esconder(documento):
    """O documento pra mostrar em tela e log: ***.982.247-** ou **.222.333/0001-**."""
    d = _limpar(documento) if isinstance(documento, str) else ""
    if _cpf_certo(d):
        return f"***.{d[3:6]}.{d[6:9]}-**"
    if _cnpj_certo(d):
        return f"**.{d[2:5]}.{d[5:8]}/{d[8:12]}-**"
    return "***"                              # não repete na tela o que não reconheceu


_EMAIL = _re.compile(r"[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-z0-9-]+(\.[a-z0-9-]+)+", _re.ASCII)
_UUID = _re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", _re.ASCII)


def _chave_ok(tipo, chave):
    return _ok(_chaves({"tipo": _t(tipo), "chave": chave}))


def chave_pix(texto):
    """Ok({"tipo", "chave"}) com a chave do jeito que o Pix guarda, ou Err.

    Confere o formato. Se a chave existe, só o banco sabe.
    """
    if not isinstance(texto, str) or not texto.strip():
        return _err(_t("a chave Pix precisa vir como texto"))
    t = texto.strip()
    if "@" in t:
        e = t.lower()
        if len(e) <= 77 and _EMAIL.fullmatch(e):
            return _chave_ok("email", e)
        return _err(_t("o e-mail da chave Pix não está certo"))
    if t.startswith("+"):
        f = "+" + _re.sub(r"[()\s\-]", "", t[1:])
        if _re.fullmatch(r"\+55[1-9]\d9\d{8}", f, _re.ASCII):
            return _chave_ok("telefone", f)
        return _err(_t("o celular da chave Pix é +55, DDD e 9 números (ex.: +5543999998888)"))
    if _UUID.fullmatch(t.lower()):
        return _chave_ok("aleatoria", t.lower())
    d = _limpar(t)
    if _cpf_certo(d):
        return _chave_ok("cpf", d)
    if _cnpj_certo(d):
        return _chave_ok("cnpj", d)
    return _err(_t("não é CPF, CNPJ, e-mail, celular com +55 nem chave aleatória"))


# ── Pix copia e cola (BR Code, padrão EMV) ───────────────────────────────────

def _crc16(texto):
    c = 0xFFFF
    for b in texto.encode("utf-8"):
        c ^= b << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021 if c & 0x8000 else c << 1) & 0xFFFF
    return f"{c:04X}"


def _campo(numero, valor):
    return f"{numero}{len(valor):02d}{valor}"


def _sem_acento(texto):
    t = _unicodedata.normalize("NFD", texto)
    t = "".join(c for c in t if not _unicodedata.combining(c))
    return " ".join(_re.sub(r"[^\x20-\x7e]", "", t).split())


def pix_copia_e_cola(chave, nome, cidade, valor=None, identificador=None):
    """Ok(texto) do Pix estático, pronto pra colar no banco ou virar QR Code; ou Err.

    Sem valor, quem paga escolhe quanto. O identificador aparece no extrato de quem
    recebe: até 25 letras e números, sem espaço.
    """
    r = chave_pix(chave)
    if type(r).__name__ == "FujiErr":
        return r
    if not isinstance(nome, str) or not _sem_acento(nome):
        return _err(_t("falta o nome de quem recebe"))
    if not isinstance(cidade, str) or not _sem_acento(cidade):
        return _err(_t("falta a cidade de quem recebe"))
    # O padrão limita nome a 25 e cidade a 15 caracteres.
    n, cid = _sem_acento(nome)[:25].strip(), _sem_acento(cidade)[:15].strip()
    corpo = (_campo("00", "01")
             + _campo("26", _campo("00", "br.gov.bcb.pix") + _campo("01", r.value[_t("chave")]))
             + _campo("52", "0000") + _campo("53", "986"))
    if not _vazio(valor):
        _quantia(valor, _t("pix_copia_e_cola()"))
        if valor._m != "BRL":
            return _err(_t("Pix é em reais, mas o valor veio em {0}", valor._m))
        if valor._c <= 0:
            return _err(_t("o valor do Pix precisa ser maior que zero"))
        if len(valor.decimal) > 13:
            return _err(_t("o valor não cabe no código do Pix"))
        corpo += _campo("54", valor.decimal)
    tx = "***" if _vazio(identificador) else identificador
    if tx != "***" and not (isinstance(tx, str) and _re.fullmatch(r"[A-Za-z0-9]{1,25}", tx, _re.ASCII)):
        return _err(_t("o identificador do Pix tem de 1 a 25 letras e números, sem espaço nem acento"))
    corpo += _campo("58", "BR") + _campo("59", n) + _campo("60", cid) + _campo("62", _campo("05", tx))
    corpo += "6304"
    return _ok(corpo + _crc16(corpo))


def _ler_campos(texto):
    """{"00": "01", ...} ou None se os tamanhos não fecham."""
    campos, i = {}, 0
    while i < len(texto):
        cab = texto[i:i + 4]
        if not _re.fullmatch(r"\d{4}", cab, _re.ASCII):
            return None
        tam = int(cab[2:])
        v = texto[i + 4:i + 4 + tam]
        if len(v) != tam or cab[:2] in campos:
            return None
        campos[cab[:2]] = v
        i += 4 + tam
    return campos


def ler_pix(texto):
    """Abre um Pix copia e cola: Ok({tipo, chave, link, valor, nome, cidade, identificador}).

    O código traz o nome que quem gerou escreveu, e ele pode mentir. Quem recebe de
    verdade é o que o banco mostra na hora de confirmar.
    """
    if not isinstance(texto, str):
        return _err(_t("o Pix copia e cola precisa vir como texto"))
    t = texto.strip()
    if not t.startswith("000201") or t[-8:-4] != "6304":
        return _err(_t("isso não é um Pix copia e cola"))
    if _crc16(t[:-4]) != t[-4:].upper():
        return _err(_t("o código de conferência não bate: o Pix foi cortado ou alterado"))
    c = _ler_campos(t)
    if c is None:
        return _err(_t("os campos do código não fecham"))
    conta = None
    for i in range(26, 52):
        sub = _ler_campos(c.get(str(i), "")) or {}
        if sub.get("00", "").lower() == "br.gov.bcb.pix":
            conta = sub
            break
    if conta is None or not (conta.get("01") or conta.get("25")):
        return _err(_t("o código não é de Pix"))
    if c.get("53") != "986":
        return _err(_t("o código não está em reais"))
    valor = None
    if "54" in c:
        if not _re.fullmatch(r"\d+(\.\d{1,2})?", c["54"], _re.ASCII):
            return _err(_t("o valor dentro do código não está certo"))
        valor = Dinheiro(int(Decimal(c["54"]).scaleb(2)), "BRL")
        if valor._c == 0:
            valor = None                     # 0.00 quer dizer "quem paga escolhe"
    tx = (_ler_campos(c.get("62", "")) or {}).get("05")
    from fuji.interpreter import NULL
    return _ok(_chaves({"tipo": _t("dinamico") if conta.get("25") else _t("estatico"),
                "chave": conta.get("01") or NULL, "link": conta.get("25") or NULL,
                "valor": valor or NULL, "nome": c.get("59", ""), "cidade": c.get("60", ""),
                "identificador": NULL if tx in (None, "***") else tx}))


# ── Boleto ───────────────────────────────────────────────────────────────────

def _mod10(d):
    soma, peso = 0, 2
    for x in reversed(d):
        v = int(x) * peso
        soma += v // 10 + v % 10
        peso = 3 - peso
    return (10 - soma % 10) % 10


def _soma_mod11(d):
    return sum(int(x) * (2 + i % 8) for i, x in enumerate(reversed(d)))


def _mod11_banco(d):
    r = 11 - _soma_mod11(d) % 11
    return 1 if r in (0, 10, 11) else r


def _mod11_conta(d):
    resto = _soma_mod11(d) % 11
    return 0 if resto in (0, 1) else 11 - resto


def _vencimento(fator, hoje):
    """O fator de vencimento tem 4 dígitos e recomeçou em 1000 no dia 22/02/2025.

    O mesmo fator serve pra datas separadas por 9000 dias: vale a mais perto de hoje.
    """
    if fator == 0:
        return None                            # boleto sem vencimento no código
    base = _dt.date(1997, 10, 7) + _dt.timedelta(days=fator)
    if fator < 1000:
        return base
    voltas = [base + _dt.timedelta(days=9000 * k) for k in range(0, 6)]
    return min(voltas, key=lambda d: abs((d - hoje).days))


def boleto(codigo, hoje=None):
    """Lê a linha digitável ou o código de barras: Ok({tipo, banco, valor, vencimento, ...}).

    Serve pra boleto de banco (47 números) e conta de consumo ou imposto (48 números).
    Confere todos os dígitos. Não diz se o boleto é verdadeiro nem se já foi pago.
    """
    if not isinstance(codigo, str):
        return _err(_t("o boleto precisa vir como texto"))
    dia = _dt.date.today() if _vazio(hoje) else _data(hoje)
    d = _re.sub(r"[.\-\s]", "", codigo)
    if not _re.fullmatch(r"\d+", d, _re.ASCII) or len(d) not in (44, 47, 48):
        return _err(_t("o boleto tem 47 números (banco), 48 (conta de consumo) ou 44 (código de barras)"))
    if len(d) == 48 or (len(d) == 44 and d[0] == "8"):
        return _conta_de_consumo(d)
    if len(d) == 47:
        for nome, campo in ((_t("primeiro"), d[0:10]), (_t("segundo"), d[10:21]), (_t("terceiro"), d[21:32])):
            if _mod10(campo[:-1]) != int(campo[-1]):
                return _err(_t("o {0} bloco do boleto tem número errado", nome))
        barras = d[0:4] + d[32] + d[33:47] + d[4:9] + d[10:20] + d[21:31]
    else:
        barras = d
    if _mod11_banco(barras[:4] + barras[5:]) != int(barras[4]):
        return _err(_t("o dígito geral do boleto não confere"))
    if barras[3] != "9":
        return _err(_t("o boleto não está em reais"))
    livre = barras[19:]
    a, b, c = barras[:4] + livre[:5], livre[5:15], livre[15:]
    linha = (f"{a[:5]}.{a[5:]}{_mod10(a)} {b[:5]}.{b[5:]}{_mod10(b)} "
             f"{c[:5]}.{c[5:]}{_mod10(c)} {barras[4]} {barras[5:19]}")
    venc = _vencimento(int(barras[5:9]), dia)
    from fuji.interpreter import NULL
    return _ok(_chaves({"tipo": _t("banco"), "banco": barras[:3],
                "valor": Dinheiro(int(barras[9:19]), "BRL") if int(barras[9:19]) else NULL,
                "vencimento": venc.isoformat() if venc else NULL,
                "codigo_de_barras": barras, "linha": linha}))


_SEGMENTOS = {"1": _t("prefeitura"), "2": _t("agua e esgoto"), "3": _t("energia e gas"), "4": _t("telefonia"),
              "5": _t("orgao publico"), "6": _t("empresa (CNPJ)"), "7": _t("multa de transito"), "9": _t("banco")}


def _conta_de_consumo(d):
    if d[0] != "8" or d[2] not in "6789":
        return _err(_t("não é uma conta de consumo: o começo do código não é o esperado"))
    dv = _mod10 if d[2] in "67" else _mod11_conta
    if len(d) == 48:
        blocos = [d[i:i + 12] for i in range(0, 48, 12)]
        for i, b in enumerate(blocos):
            if dv(b[:11]) != int(b[11]):
                return _err(_t("o {0}º bloco da conta tem número errado", i + 1))
        barras = "".join(b[:11] for b in blocos)
    else:
        barras = d
    if dv(barras[:3] + barras[4:]) != int(barras[3]):
        return _err(_t("o dígito geral da conta não confere"))
    blocos = [barras[i:i + 11] for i in range(0, 44, 11)]
    from fuji.interpreter import NULL
    return _ok(_chaves({"tipo": _t("conta"), "segmento": _SEGMENTOS.get(barras[1], _t("outro")),
                # 7 e 9 trazem quantidade de referência, não o valor em reais
                "valor": Dinheiro(int(barras[4:15]), "BRL") if d[2] in "68" else NULL,
                "vencimento": NULL,             # cada empresa põe num lugar: não dá pra ler com certeza
                "codigo_de_barras": barras, "linha": " ".join(f"{b}-{dv(b)}" for b in blocos)}))


# ── Dia útil bancário ────────────────────────────────────────────────────────

def _data(x):
    if isinstance(x, str) and _re.fullmatch(r"\d{4}-\d{2}-\d{2}", x, _re.ASCII):
        try:
            return _dt.date.fromisoformat(x)
        except ValueError:
            pass
    raise _erro(_t("{0} não é uma data.", _mostrar(x)), _t('Escreva ano-mês-dia, ex.: "2027-01-15"'))


def _pascoa(ano):
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = divmod(b, 4)
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes, dia = divmod(h + l - 7 * m + 114, 31)
    return _dt.date(ano, mes, dia + 1)


_FERIADOS = {}


def _feriados(ano):
    if ano not in _FERIADOS:
        if ano < 2001:
            raise _erro(_t("O calendário bancário da Fuji começa em 2001, mas veio {0}.", ano))
        p = _pascoa(ano)
        dias = {
            _dt.date(ano, 1, 1): _t("Confraternização Universal"),
            p - _dt.timedelta(days=48): _t("Carnaval"),
            p - _dt.timedelta(days=47): _t("Carnaval"),
            p - _dt.timedelta(days=2): _t("Paixão de Cristo"),
            _dt.date(ano, 4, 21): _t("Tiradentes"),
            _dt.date(ano, 5, 1): _t("Dia do Trabalho"),
            p + _dt.timedelta(days=60): "Corpus Christi",
            _dt.date(ano, 9, 7): _t("Independência"),
            _dt.date(ano, 10, 12): _t("Nossa Senhora Aparecida"),
            _dt.date(ano, 11, 2): _t("Finados"),
            _dt.date(ano, 11, 15): _t("Proclamação da República"),
            _dt.date(ano, 12, 25): _t("Natal"),
        }
        if ano >= 2024:                        # feriado nacional pela Lei 14.759/2023
            dias[_dt.date(ano, 11, 20)] = _t("Consciência Negra")
        _FERIADOS[ano] = dias
    return _FERIADOS[ano]


def _util(d):
    return d.weekday() < 5 and d not in _feriados(d.year)


def feriados(ano):
    """Os feriados bancários nacionais do ano. Não tem os de estado nem de cidade."""
    _inteiro(ano, _t("O ano"), 2001, _t("fin.feriados(2027)"))
    return [_chaves({"data": d.isoformat(), "nome": n}) for d, n in sorted(_feriados(ano).items())]


def dia_util(data):
    return _util(_data(data))


def proximo_dia_util(data):
    """A própria data, se for dia útil; senão o próximo dia útil."""
    d = _data(data)
    while not _util(d):
        d += _dt.timedelta(days=1)
    return d.isoformat()


def somar_dias_uteis(data, quantos):
    """D+n: fin.somar_dias_uteis("2027-02-05", 1) pula o fim de semana e o Carnaval."""
    d = _data(data)
    if not _eh_inteiro(quantos) or abs(quantos) > 100_000:
        raise _erro(_t("O número de dias precisa ser inteiro, mas veio {0}.", _mostrar(quantos)),
                    _t('Exemplo: fin.somar_dias_uteis("2027-01-15", 2)'))
    passo = _dt.timedelta(days=1 if quantos >= 0 else -1)
    falta = abs(quantos)
    while falta:
        d += passo
        falta -= _util(d)
    return d.isoformat()


def dias_uteis(de, ate):
    """Dias úteis entre as datas: conta o primeiro dia e não conta o último."""
    a, b = _data(de), _data(ate)
    if b < a:
        raise _erro(_t("A primeira data ({0}) vem depois da segunda ({1}).", de, ate))
    n = 0
    while a < b:
        n += _util(a)
        a += _dt.timedelta(days=1)
    return n


# ── Livro-razão (partidas dobradas) ──────────────────────────────────────────

# tipo da conta -> sinal do saldo: ativo e despesa crescem no débito; o resto, no crédito
_TIPOS_EN = {"asset": "ativo", "expense": "despesa", "liability": "passivo", "equity": "patrimonio",
             "income": "receita"}                # no arquivo do livro fica sempre em português
_TIPOS = {"ativo": 1, "despesa": 1, "passivo": -1, "patrimonio": -1, "receita": -1}
_SELO_ZERO = "0" * 64


def _selo(anterior, corpo):
    texto = _json.dumps(corpo, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return _hashlib.sha256((anterior + texto).encode("utf-8")).hexdigest()


class _Recusado(Exception):
    pass


class Razao:
    """Livro de partidas dobradas: o que sai de uma conta entra em outra, ou nada é gravado.

    Nada se apaga nem se corrige por cima: erro se conserta com estorno. Cada linha
    leva o hash da anterior, então mexer no meio do arquivo aparece em conferir().
    """

    def __init__(self):
        self._contas, self._saldos = {}, {}
        self._linhas, self._por_id, self._estornados = [], {}, {}
        self._ultimo = _SELO_ZERO
        self._caminho = None
        self._tamanho = 0
        self._trava = _threading.RLock()

    # ── por dentro ──
    def _aplicar(self, corpo):
        """Confere e aplica uma linha na memória. Levanta _Recusado se não puder."""
        if corpo["tipo"] == "conta":
            self._contas[corpo["nome"]] = {"tipo": corpo["conta"], "moeda": corpo["moeda"],
                                           "negativo": corpo["negativo"]}
            self._saldos[corpo["nome"]] = 0
            return
        for p in corpo["partidas"]:
            self._saldos[p["conta"]] += p["centavos"]
        self._por_id[corpo["id"]] = corpo
        if corpo.get("estorna"):
            self._estornados[corpo["estorna"]] = corpo["id"]

    def _conferir_conta(self, c):
        if c["nome"] in self._contas:
            raise _Recusado(_t("a conta '{0}' já existe", c['nome']))
        if c["conta"] not in _TIPOS or c["moeda"] not in _MOEDAS or not isinstance(c["negativo"], bool):
            raise _Recusado(_t("a conta '{0}' tem tipo ou moeda que não existe", c['nome']))

    def _conferir_partidas(self, corpo):
        if corpo["id"] in self._por_id:
            raise _Recusado(_t("o lançamento '{0}' já existe", corpo['id']))
        alvo = corpo.get("estorna")
        if alvo:
            original = self._por_id.get(alvo)
            if original is None:
                raise _Recusado(_t("o lançamento '{0}' não existe", alvo))
            if original.get("estorna"):
                raise _Recusado(_t("'{0}' já é um estorno: faça um lançamento novo", alvo))
            if alvo in self._estornados:
                raise _Recusado(_t("'{0}' já foi estornado por '{1}'", alvo, self._estornados[alvo]))
            if corpo["partidas"] != [{"conta": p["conta"], "centavos": -p["centavos"]}
                                     for p in original["partidas"]]:
                raise _Recusado(_t("o estorno não é o contrário exato de '{0}'", alvo))
        somas, mexidas = {}, {}
        for p in corpo["partidas"]:
            c = self._contas.get(p["conta"])
            if c is None:
                raise _Recusado(_t("a conta '{0}' não existe no livro", p['conta']))
            if not _eh_inteiro(p["centavos"]) or p["centavos"] == 0:
                raise _Recusado(_t("tem partida com valor zero ou que não é dinheiro"))
            somas[c["moeda"]] = somas.get(c["moeda"], 0) + p["centavos"]
            mexidas[p["conta"]] = mexidas.get(p["conta"], 0) + p["centavos"]
        for moeda, s in somas.items():
            if s:
                raise _Recusado(_t("débito e crédito não batem: diferença de {0}", Dinheiro(abs(s), moeda)))
        for nome, v in mexidas.items():
            c = self._contas[nome]
            antes = self._saldos[nome] * _TIPOS[c["tipo"]]
            depois = antes + v * _TIPOS[c["tipo"]]
            if not c["negativo"] and depois < 0 and depois < antes:
                raise _Recusado(_t("saldo insuficiente em '{0}': tem {1}, e o lançamento tira {2}",
                                   nome, Dinheiro(antes, c['moeda']), Dinheiro(antes - depois, c['moeda'])))

    def _conferir(self, corpo):
        (self._conferir_conta if corpo["tipo"] == "conta" else self._conferir_partidas)(corpo)

    def _gravar(self, corpo):
        self._conferir(corpo)
        selo = _selo(self._ultimo, corpo)
        linha = {"anterior": self._ultimo, "corpo": corpo, "selo": selo}
        if self._caminho:                     # primeiro o disco, depois a memória
            self._no_disco(linha)
        self._aplicar(corpo)
        self._linhas.append(linha)
        self._ultimo = selo

    def _no_disco(self, linha):
        dados = (_json.dumps(linha, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                 + "\n").encode("utf-8")
        try:
            with open(self._caminho, "r+b", buffering=0) as f:
                if f.seek(0, 2) != self._tamanho:
                    raise _Recusado(_t("outro programa mexeu no arquivo do livro: abra de novo "
                                       "antes de lançar"))
                try:
                    escrito = 0
                    while escrito < len(dados):
                        escrito += f.write(dados[escrito:])
                    _os.fsync(f.fileno())
                except OSError:
                    f.truncate(self._tamanho)   # meia linha não fica pra trás
                    raise
        except OSError as e:
            raise _Recusado(_t("não deu pra gravar no arquivo do livro ({0})", e.strerror or e)) from None
        self._tamanho += len(dados)

    def _tentar(self, corpo):
        try:
            self._gravar(corpo)
            return _ok(corpo["id"] if "id" in corpo else corpo["nome"])
        except _Recusado as e:
            return _err(str(e))

    def _a_conta(self, nome):
        c = self._contas.get(nome) if isinstance(nome, str) else None
        if c is None:
            raise _erro(_t("A conta {0} não existe no livro.", _mostrar(nome)),
                        _t('Dica: crie antes com livro.conta("caixa", "ativo").'))
        return c

    @staticmethod
    def _nome(x, oque):
        if not isinstance(x, str) or not x.strip():
            raise _erro(_t("{0} precisa ser um texto, mas veio {1}.", oque, _mostrar(x)))
        return x

    # ── o que o programa usa ──
    def conta(self, nome, tipo, pode_negativo=False, moeda="BRL"):
        """Cria uma conta: ativo, passivo, patrimonio, receita ou despesa."""
        self._nome(nome, _t("O nome da conta"))
        tipo = _TIPOS_EN.get(tipo, tipo) if isinstance(tipo, str) else tipo
        if tipo not in _TIPOS:
            raise _erro(_t("Não conheço o tipo de conta {0}.", _mostrar(tipo)),
                        _t("Os tipos: ativo, passivo, patrimonio, receita, despesa."),
                        _t("Saldo de cliente é passivo: é dinheiro que a empresa deve a ele."))
        if not isinstance(pode_negativo, bool):
            raise _erro(_t("O terceiro valor de conta() diz se ela pode ficar negativa: true ou false."))
        with self._trava:
            if self._contas.get(nome) == {"tipo": tipo, "moeda": _moeda(moeda), "negativo": pode_negativo}:
                return _ok(nome)              # o programa rodou de novo com o mesmo livro
            return self._tentar({"tipo": "conta", "nome": nome, "conta": tipo,
                                 "moeda": moeda, "negativo": pode_negativo})

    def tem_conta(self, nome):
        return isinstance(nome, str) and nome in self._contas

    def lancar(self, id, descricao, debitos, creditos, data=None):
        """Grava um lançamento. debitos e creditos são {"conta": dinheiro}.

        Repetir o mesmo id com os mesmos dados não lança de novo (devolve Ok): dá pra
        tentar outra vez depois de uma queda. O mesmo id com dados diferentes é Err.
        """
        return self._lancar(id, descricao, debitos, creditos, data, None)

    def _lancar(self, id, descricao, debitos, creditos, data, estorna):
        self._nome(id, _t("O id do lançamento"))
        self._nome(descricao, _t("A descrição"))
        dia = None if _vazio(data) else _data(data).isoformat()
        partidas = []
        for lado, sinal in ((debitos, 1), (creditos, -1)):
            if not isinstance(lado, dict) or not lado:
                raise _erro(_t("Débitos e créditos são dicionários com pelo menos uma conta."),
                            _t('Exemplo: livro.lancar("dep-1", "Depósito", {"caixa": v}, '
                               '{"cliente:ana": v})'))
            for nome, v in lado.items():
                _quantia(v, _t("O lançamento"))
                if not self.tem_conta(nome):
                    return _err(_t("a conta {0} não existe no livro", _mostrar(nome)))
                if v._c <= 0:
                    return _err(_t("o valor precisa ser maior que zero, mas veio {0}", v))
                c = self._contas[nome]
                if v._m != c["moeda"]:
                    return _err(_t("a conta '{0}' é em {1}, mas o valor é {2}", nome, c['moeda'], v))
                partidas.append({"conta": nome, "centavos": sinal * v._c})
        with self._trava:
            antigo = self._por_id.get(id)
            if antigo is not None:
                igual = (antigo["descricao"] == descricao and antigo["partidas"] == partidas
                         and not antigo.get("estorna") and (dia is None or antigo["data"] == dia))
                return _ok(id) if igual else _err(
                    _t("o lançamento '{0}' já existe com outros dados", id))
            return self._tentar({"tipo": "lancamento", "id": id, "descricao": descricao,
                                 "data": dia or _dt.date.today().isoformat(), "partidas": partidas})

    def transferir(self, id, de, para, valor, descricao=_t("Transferência")):
        """Passa dinheiro entre duas contas do mesmo lado (dois clientes, por exemplo)."""
        for nome in (de, para):
            if not self.tem_conta(nome):
                return _err(_t("a conta {0} não existe no livro", _mostrar(nome)))
        if de == para:
            return _err(_t("a transferência sai e entra na mesma conta ('{0}')", de))
        a, b = self._contas[de], self._contas[para]
        if _TIPOS[a["tipo"]] != _TIPOS[b["tipo"]]:
            raise _erro(_t("'{0}' é {1} e '{2}' é {3}: entre elas, tirar de uma não é pôr na outra.",
                           de, _t(a['tipo']), para, _t(b['tipo'])), _t("Dica: use livro.lancar(id, descricao, debitos, creditos)."))
        if _TIPOS[a["tipo"]] > 0:
            return self.lancar(id, descricao, {para: valor}, {de: valor})
        return self.lancar(id, descricao, {de: valor}, {para: valor})

    def estornar(self, id, novo_id, motivo):
        """Desfaz um lançamento com outro ao contrário. O original continua no livro."""
        self._nome(id, _t("O id do lançamento"))
        self._nome(novo_id, _t("O id do estorno"))
        self._nome(motivo, _t("O motivo"))
        with self._trava:
            original, ja = self._por_id.get(id), self._por_id.get(novo_id)
            if ja is not None:
                if ja.get("estorna") == id and ja["descricao"] == motivo:
                    return _ok(novo_id)
                return _err(_t("o lançamento '{0}' já existe com outros dados", novo_id))
            if original is None:
                return _err(_t("o lançamento '{0}' não existe", id))
            return self._tentar({
                "tipo": "lancamento", "id": novo_id, "descricao": motivo, "estorna": id,
                "data": _dt.date.today().isoformat(),
                "partidas": [{"conta": p["conta"], "centavos": -p["centavos"]}
                             for p in original["partidas"]]})

    def saldo(self, nome):
        with self._trava:
            c = self._a_conta(nome)
            return Dinheiro(self._saldos[nome] * _TIPOS[c["tipo"]], c["moeda"])

    def extrato(self, nome):
        """[{"data", "id", "descricao", "valor", "saldo"}], do mais velho pro mais novo."""
        with self._trava:
            c = self._a_conta(nome)
            sinal, saldo, saida = _TIPOS[c["tipo"]], 0, []
            for corpo in self._por_id.values():
                v = sum(p["centavos"] for p in corpo["partidas"] if p["conta"] == nome) * sinal
                if any(p["conta"] == nome for p in corpo["partidas"]):
                    saldo += v
                    saida.append(_chaves({"data": corpo["data"], "id": corpo["id"], "descricao": corpo["descricao"],
                                  "valor": Dinheiro(v, c["moeda"]), "saldo": Dinheiro(saldo, c["moeda"])}))
            return saida

    def balancete(self):
        """{"conta": saldo} de todas as contas."""
        with self._trava:
            return {n: self.saldo(n) for n in self._contas}

    @property
    def selo(self):
        """O hash da última linha. Guarde fora do arquivo: prova que ninguém cortou o fim."""
        return self._ultimo

    def conferir(self, selo=None):
        """Refaz o livro do zero. Ok(quantas linhas) ou Err(onde está errado)."""
        with self._trava:
            linhas = self._linhas
            if self._caminho:
                try:
                    linhas = _linhas_do_arquivo(self._caminho)[0]
                except _Recusado as e:
                    return _err(str(e))
            try:
                outro = _refazer(linhas)
            except _Recusado as e:
                return _err(str(e))
            if outro._ultimo != self._ultimo:
                return _err(_t("o arquivo não é mais o que este livro gravou"))
            if not _vazio(selo) and outro._ultimo != selo:
                return _err(_t("o livro não termina no selo que você guardou"))
            return _ok(len(linhas))

    def __str__(self):
        return _t("Razao({0} contas, {1} lançamentos)", len(self._contas), len(self._por_id))

    __repr__ = __str__


def _corpo_certo(c):
    """O formato de uma linha que veio do arquivo (que alguém pode ter editado)."""
    if not isinstance(c, dict):
        return False
    texto = lambda k: isinstance(c.get(k), str) and c[k] != ""
    if c.get("tipo") == "conta":
        return texto("nome") and texto("conta") and texto("moeda") and "negativo" in c
    return (c.get("tipo") == "lancamento" and texto("id") and texto("descricao") and texto("data")
            and isinstance(c.get("partidas"), list) and len(c["partidas"]) >= 2
            and all(isinstance(p, dict) and set(p) == {"conta", "centavos"} and isinstance(p["conta"], str)
                    for p in c["partidas"]))


def _refazer(linhas):
    r = Razao()
    for i, l in enumerate(linhas, 1):
        if not isinstance(l, dict) or set(l) != {"anterior", "corpo", "selo"} or not _corpo_certo(l["corpo"]):
            raise _Recusado(_t("linha {0}: não é uma linha de livro-razão", i))
        if l["anterior"] != r._ultimo:
            raise _Recusado(_t("linha {0}: não continua a anterior (alguém tirou, pôs ou trocou linha)", i))
        if _selo(l["anterior"], l["corpo"]) != l["selo"]:
            raise _Recusado(_t("linha {0}: o conteúdo foi alterado depois de gravado", i))
        try:
            r._conferir(l["corpo"])
        except _Recusado as e:
            raise _Recusado(_t("linha {0}: {1}", i, e)) from None
        r._aplicar(l["corpo"])
        r._linhas.append(l)
        r._ultimo = l["selo"]
    return r


def _linhas_do_arquivo(caminho):
    """(linhas, bytes inteiros, bytes que sobraram de uma linha cortada no fim)."""
    try:
        with open(caminho, "rb") as f:
            dados = f.read()
    except OSError as e:
        raise _Recusado(_t("não deu pra ler o arquivo do livro ({0})", e.strerror or e)) from None
    inteiro = dados.rfind(b"\n") + 1
    linhas = []
    for i, l in enumerate(dados[:inteiro].split(b"\n")[:-1], 1):
        try:
            linhas.append(_json.loads(l.decode("utf-8")))
        except (ValueError, RecursionError):
            raise _Recusado(_t("linha {0}: não dá pra ler", i)) from None
    return linhas, inteiro, len(dados) - inteiro


def razao():
    """Livro-razão novo, só na memória."""
    return Razao()


def abrir_razao(caminho, descartar_linha_cortada=False):
    """Ok(livro) gravado num arquivo, ou Err. Cria o arquivo se não existir.

    Cada lançamento vai pro disco antes de valer. Um programa por vez por arquivo.
    """
    Razao._nome(caminho, _t("O caminho do livro"))
    try:
        with open(caminho, "ab"):
            pass
    except OSError as e:
        return _err(_t("não deu pra abrir o arquivo do livro ({0})", e.strerror or e))
    try:
        linhas, inteiro, sobra = _linhas_do_arquivo(caminho)
        r = _refazer(linhas)
        if sobra:
            if descartar_linha_cortada is not True:
                return _err(_t("a última linha foi cortada no meio (queda de energia?). Ela não "
                               "chegou a valer: abra com fin.abrir_razao(caminho, true) pra tirar "
                               "só essa linha"))
            with open(caminho, "r+b") as f:
                f.truncate(inteiro)
    except _Recusado as e:
        return _err(str(e))
    except OSError as e:
        return _err(_t("não deu pra consertar o arquivo do livro ({0})", e.strerror or e))
    r._caminho, r._tamanho = _os.path.abspath(caminho), inteiro
    return _ok(r)


MODULE = {
    "dinheiro": dinheiro,
    "reais": reais,
    "ler_dinheiro": ler_dinheiro,
    "centavos": centavos,
    "somar": somar,
    "taxa": taxa,
    "juros_simples": juros_simples,
    "juros_compostos": juros_compostos,
    "cdi": cdi,
    "price": price,
    "sac": sac,
    "cet": cet,
    "atraso": atraso,
    "cpf": cpf,
    "cnpj": cnpj,
    "esconder": esconder,
    "chave_pix": chave_pix,
    "pix_copia_e_cola": pix_copia_e_cola,
    "ler_pix": ler_pix,
    "boleto": boleto,
    "feriados": feriados,
    "dia_util": dia_util,
    "proximo_dia_util": proximo_dia_util,
    "somar_dias_uteis": somar_dias_uteis,
    "dias_uteis": dias_uteis,
    "razao": razao,
    "abrir_razao": abrir_razao,
}

_apelidar(globals())          # os nomes em inglês (fuji/idiomas/nomes.py)
