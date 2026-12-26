"""
fuji/stdlib/finance.py: money, interest, Pix, boleto, documents, business days and a ledger

There is one design rule: no cent goes missing and none appears. Money is kept in
whole cents (never in a float), every calculation that has to round says how it
rounds, and what comes from outside (document, Pix, boleto) returns Ok or Err.

Nothing here talks to a bank or moves money: these are the calculations, the
formats and the records around it.

    import fuji.finance as fin
    let total = fin.reais("100.00")
    print(total.split(3))          // [R$ 33.34, R$ 33.33, R$ 33.33]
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
from ..legacy import (ACCOUNT_KINDS as _OLD_KINDS, PAYMENT_FIELDS as _OLD_FIELDS, PERIODS as _OLD_PERIODS,
                       ROUNDING as _OLD_ROUNDING,
                      add_old_names as _add_old_names, current_ledger_line as _current_ledger_line)


def _error(*lines):
    body = "\n".join(f"║  {l}" for l in lines)
    return RuntimeError(
        ("\n"
         "╔══ FUJI ERROR — Finance ═══════════════════\n"
         "{0}\n"
         "╚═══════════════════════════════════════════").format(body))


def _ok(value):
    from fuji.interpreter import FujiOk
    return FujiOk(value)


def _err(reason):
    from fuji.interpreter import FujiErr
    return FujiErr(reason)


def _show(x):
    from fuji.interpreter import show_inside
    return show_inside(x)


def _empty(x):
    return x is None or type(x).__name__ == "FujiNull"


def _is_whole(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _whole(x, name, minimum, example):
    if not _is_whole(x) or x < minimum:
        raise _error("{0} must be a whole number starting at {1}, but got {2}.".format(name, minimum, _show(x)),
                    "Example: {0}".format(example))
    return x


def _decimal(x, name, example):
    """A Fuji number -> Decimal with the digits the person wrote (1.99 is 1.99)."""
    d = None
    if _is_whole(x):
        d = Decimal(x)
    elif isinstance(x, float):
        d = Decimal(repr(float(x)))
    elif isinstance(x, str):
        t = x.strip()
        if _re.fullmatch(r"[+-]?\d+([.,]\d+)?", t, _re.ASCII):
            d = Decimal(t.replace(",", "."))
    if d is None or not d.is_finite():
        raise _error("{0} must be a number, but got {1}.".format(name, _show(x)), "Example: {0}".format(example))
    return d


# ── Money ────────────────────────────────────────────────────────────────────

# symbol and decimal places of each currency
_CURRENCIES = {"BRL": ("R$", 2), "USD": ("US$", 2), "EUR": ("€", 2), "GBP": ("£", 2), "JPY": ("¥", 0)}

_ROUNDING = {"even": ROUND_HALF_EVEN, "up": ROUND_HALF_UP, "truncate": ROUND_DOWN}


def _round_to(d, mode="even"):
    """Decimal of cents -> whole cents."""
    mode = _OLD_ROUNDING.get(mode, mode) if isinstance(mode, str) else mode
    if mode not in _ROUNDING:
        raise _error("Unknown rounding {0}.".format(_show(mode)),
                    ('Use "even" (half a cent goes to the even one, default), "up" (half a cent '
                     'goes up) or "truncate" (cuts).'))
    with localcontext() as c:
        c.prec = 60
        return int(d.quantize(Decimal(1), rounding=_ROUNDING[mode]))


class Money:
    """An amount in a currency, kept in whole cents. It never changes after it is created."""

    __slots__ = ("_c", "_m")

    def __init__(self, cents, currency="BRL"):
        object.__setattr__(self, "_c", cents)
        object.__setattr__(self, "_m", currency)

    def __setattr__(self, name, value):
        raise _error("Money does not change after it is created (tried to change '{0}').".format(name),
                    "Tip: do the math and store it in a new name.")

    # ── what can be read ──
    @property
    def cents(self):
        return self._c

    @property
    def currency(self):
        return self._m

    @property
    def decimal(self):
        """Text with a point, the way APIs and databases ask for it: "1234.56"."""
        places = _CURRENCIES[self._m][1]
        s = str(abs(self._c)).rjust(places + 1, "0")
        body = f"{s[:-places]}.{s[-places:]}" if places else s
        return ("-" if self._c < 0 else "") + body

    def __str__(self):
        whole, _, rest = self.decimal.lstrip("-").partition(".")
        return (("-" if self._c < 0 else "") + _CURRENCIES[self._m][0] + f" {int(whole):,}"
                + ("." + rest if rest else ""))

    __repr__ = __str__

    # ── math ──
    def _same_currency(self, other_one, verb):
        if not isinstance(other_one, Money):
            raise _error("Can't {0} money ({1}) and {2}.".format(verb, self, _show(other_one)),
                        'Tip: turn it into money first, e.g. fin.reais("10.00").')
        if other_one._m != self._m:
            raise _error("Can't {0} {1} and {2}: {3} and {4}.".format(verb, self._m, other_one._m, self, other_one),
                        ("Tip: convert it first, with the exchange rate you chose: "
                         'value.convert("{0}", exchange_rate).').format(self._m))
        return other_one

    def __add__(self, o):
        return Money(self._c + self._same_currency(o, "add")._c, self._m)

    def __radd__(self, o):
        self._same_currency(o, "add")

    def __sub__(self, o):
        return Money(self._c - self._same_currency(o, "subtract")._c, self._m)

    def __rsub__(self, o):
        self._same_currency(o, "subtract")

    def __mul__(self, n):
        if isinstance(n, Money):
            raise _error("Can't multiply money by money ({0} * {1}).".format(self, n))
        if not _is_whole(n):
            raise _error("{0} * {1} may not give an exact cent, and Fuji does not round silently.".format(self, _show(n)),
                        ("Tip: use value.times({0}), which rounds to the cent, or "
                         "value.percent(10).").format(_show(n)))
        return Money(self._c * n, self._m)

    __rmul__ = __mul__

    def __truediv__(self, o):
        if isinstance(o, Money):
            self._same_currency(o, "compare")
            if o._c == 0:
                raise _error("Can't divide {0} by {1}: it is a division by zero.".format(self, o))
            return self._c / o._c
        if _is_whole(o) and o != 0 and self._c % o == 0:
            return Money(self._c // o, self._m)
        if _is_whole(o) and o > 0:
            raise _error(("{0} divided by {1} does not give an exact cent: cents would be left "
                         "over.").format(self, o),
                        "Tip: value.split({0}) returns {1} parts that add up to the total.".format(o, o))
        raise _error("Can't divide money ({0}) by {1}.".format(self, _show(o)),
                    "Tip: value.split(3) splits it in 3; value.times(0.5) multiplies and rounds.")

    def _whole_or_none(self, o):
        raise _error("'%' and 'div' do not exist for money.",
                    "Tip: value.split(3) splits it without losing a cent.")

    __mod__ = __rmod__ = __floordiv__ = __rfloordiv__ = __pow__ = _whole_or_none

    def __rtruediv__(self, o):
        raise _error("Can't divide {0} by money ({1}).".format(_show(o), self))

    def __neg__(self):
        return Money(-self._c, self._m)

    def __abs__(self):
        return Money(abs(self._c), self._m)

    def __lt__(self, o):
        return self._c < self._same_currency(o, "compare")._c

    def __le__(self, o):
        return self._c <= self._same_currency(o, "compare")._c

    def __gt__(self, o):
        return self._c > self._same_currency(o, "compare")._c

    def __ge__(self, o):
        return self._c >= self._same_currency(o, "compare")._c

    def __eq__(self, o):
        return isinstance(o, Money) and (self._c, self._m) == (o._c, o._m)

    def __ne__(self, o):
        return not self == o

    def __hash__(self):
        return hash((self._c, self._m))

    def __copy__(self):
        return self

    def __deepcopy__(self, memo):
        return self

    def times(self, number, rounding="even"):
        """Multiplies by a fractional number and rounds to the cent."""
        d = _decimal(number, "The number in times()", "value.times(1.05)")
        with localcontext() as c:
            c.prec = 60
            return Money(_round_to(Decimal(self._c) * d, rounding), self._m)

    def percent(self, p, rounding="even"):
        """value.percent(10) is 10% of the value."""
        d = _decimal(p, "The percentage", "value.percent(2.5)")
        with localcontext() as c:
            c.prec = 60
            return Money(_round_to(Decimal(self._c) * d / 100, rounding), self._m)

    def split(self, parts):
        """Splits into equal parts. The first ones take the leftover cents; the sum matches."""
        n = _whole(parts, "The number of parts", 1, "value.split(3)")
        return self.allocate([1] * n)

    def allocate(self, weights):
        """Shares by weight without losing a cent (largest remainder method)."""
        ex = "value.allocate([70, 20, 10])"
        if not isinstance(weights, list) or not weights:
            raise _error("allocate() takes a list of weights.", "Example: {0}".format(ex))
        ps = [_decimal(p, "The weight", ex) for p in weights]
        with localcontext() as c:
            c.prec = 60
            sum_ = sum(ps)
            if any(p < 0 for p in ps) or sum_ == 0:
                raise _error("The weights can't be negative or add up to zero.", "Example: {0}".format(ex))
            total, sign_of = abs(self._c), -1 if self._c < 0 else 1
            exact = [Decimal(total) * p / sum_ for p in ps]
            whole_part = [int(e) for e in exact]
            missing = total - sum(whole_part)
            order = sorted(range(len(ps)), key=lambda i: (-(exact[i] - whole_part[i]), i))
            for i in order[:missing]:
                whole_part[i] += 1
        return [Money(sign_of * v, self._m) for v in whole_part]

    def convert(self, currency, exchange_rate, rounding="even"):
        """Changes the currency. rate = how much 1 unit of this currency costs in the other."""
        m = _currency(currency)
        d = _decimal(exchange_rate, "The exchange rate", 'value.convert("BRL", 5.43)')
        if d <= 0:
            raise _error("The exchange rate must be greater than zero.")
        with localcontext() as c:
            c.prec = 60
            setting = Decimal(10) ** (_CURRENCIES[m][1] - _CURRENCIES[self._m][1])
            return Money(_round_to(Decimal(self._c) * d * setting, rounding), m)


def _currency(m):
    if not isinstance(m, str) or m not in _CURRENCIES:
        raise _error("Unknown currency {0}.".format(_show(m)), "The ones that exist: " + ", ".join(_CURRENCIES))
    return m


# "1,234.56", "1234.56" (APIs) and the Brazilian way: "1.234,56" and "1234,56"
_BRAZILIAN_VALUE = _re.compile(r"\d{1,3}(\.\d{3})+,\d{1,2}|\d+,\d{1,2}", _re.ASCII)
_COMMA_VALUE = _re.compile(r"\d{1,3}(,\d{3})+\.\d{1,2}", _re.ASCII)
_POINT_VALUE = _re.compile(r"\d+(\.\d{1,2})?", _re.ASCII)


def _read_value(x, currency):
    """(cents, None) or (None, reason)."""
    places = _CURRENCIES[currency][1]
    if _is_whole(x):
        return x * 10 ** places, None
    if isinstance(x, float):
        d = Decimal(repr(float(x)))
        if not d.is_finite():
            return None, "{0} is not a money value".format(_show(x))
        if d != d.quantize(Decimal(1).scaleb(-places)):
            return None, (("{0} has more decimal places than {1} accepts. That is usually left "
                           "over from math with decimals").format(_show(x), currency))
        return int(d.scaleb(places)), None
    if not isinstance(x, str):
        return None, "expected a text or a number, but got {0}".format(_show(x))
    t = x.replace("\u00a0", " ").strip()
    sign_of = -1 if t.startswith("-") else 1
    t = t[1:].strip() if sign_of < 0 else t
    symbol = _CURRENCIES[currency][0]
    if t.startswith(symbol):
        t = t[len(symbol):].strip()
    if not places and _re.fullmatch(r"\d{1,3}(,\d{3})+", t, _re.ASCII):
        t = t.replace(",", "")        # the currency has no cents: the comma can only mark thousands
    if _COMMA_VALUE.fullmatch(t):
        t = t.replace(",", "")
    if _BRAZILIAN_VALUE.fullmatch(t):
        t = t.replace(".", "").replace(",", ".")
    elif not _POINT_VALUE.fullmatch(t):
        if _re.fullmatch(r"\d{1,3}([.,]\d{3})+", t, _re.ASCII):
            return None, (('"{0}" can be read in two ways: does the separator mark thousands or '
                           'cents? Write it with the cents, e.g. "1,234.00"').format(x))
        return None, '"{0}" is not a money value (e.g. "1,234.56" or "1234.56")'.format(x)
    d = Decimal(t).scaleb(places)
    if d != int(d):
        return None, "{0} has no cents".format(currency)
    return sign_of * int(d), None


def money(value, currency="BRL"):
    """Money from a value in your program. Stops with an error if it is not a value."""
    m = _currency(currency)
    c, reason = _read_value(value, m)
    if reason:
        raise _error(reason + ".", 'Example: fin.money("10.50", "BRL")')
    return Money(c, m)


def reais(value):
    """fin.reais("1,234.56"), fin.reais(10) or fin.reais(10.5)."""
    return money(value, "BRL")


def read_money(text, currency="BRL"):
    """Same as money(), for text that came from outside: returns Ok or Err."""
    m = _currency(currency)
    c, reason = _read_value(text, m)
    return _err(reason) if reason else _ok(Money(c, m))


def cents(n, currency="BRL"):
    """Money from whole cents: fin.cents(1050) is R$ 10.50."""
    m = _currency(currency)
    if not _is_whole(n):
        raise _error("cents() takes a whole number, but got {0}.".format(_show(n)),
                    "Example: fin.cents(1050)")
    return Money(n, m)


def total(items_):
    """Adds up a list of money of the same currency."""
    if not isinstance(items_, list) or not items_:
        raise _error("total() takes a list with at least one value.",
                    "Tip: an empty list does not say the currency; use fin.reais(0) in that case.")
    return _add(items_)


def _add(items_):
    total = _amount(items_[0], "total()")
    for x in items_[1:]:
        total = total + x
    return total


def _amount(x, where, positive=False):
    if not isinstance(x, Money):
        raise _error("{0} takes money, but got {1}.".format(where, _show(x)),
                    'Tip: fin.reais("100.00")')
    if positive and x._c <= 0:
        raise _error("{0} needs a value greater than zero, but got {1}.".format(where, x))
    return x


# ── Rates and interest ───────────────────────────────────────────────────────

# how many periods fit in a year (business day: the Brazilian convention of 252)
_PER_YEAR = {"month": 12, "year": 1, "business day": 252}


def _period(p):
    t = p.strip().lower() if isinstance(p, str) else p
    t = _OLD_PERIODS.get(t, t) if isinstance(t, str) else t
    if t not in _PER_YEAR:
        raise _error("Unknown period {0}.".format(_show(p)), 'Use "month", "year" or "business day".')
    return t


class Rate:
    """A rate in % that knows its period: 2% per month does not mix with 2% per year."""

    __slots__ = ("_f", "_p")

    def __init__(self, fraction, period):
        self._f = fraction           # 2% -> Decimal("0.02")
        self._p = period

    @property
    def value(self):
        """The rate in %, as a number."""
        return float(self._f * 100)

    @property
    def period(self):
        return self._p

    def to(self, period):
        """The equivalent rate in another period, by compound interest."""
        p = _period(period)
        if p == self._p:
            return self
        with localcontext() as c:
            c.prec = 40
            exponent = Decimal(_PER_YEAR[self._p]) / Decimal(_PER_YEAR[p])
            return Rate((1 + self._f) ** exponent - 1, p)

    def __str__(self):
        with localcontext() as c:
            c.prec = 60
            p = (self._f * 100).quantize(Decimal("0.000001"))
        t = format(p, "f").rstrip("0").rstrip(".")
        whole, _, rest = t.partition(".")
        return f"{whole}.{rest.ljust(2, '0')}% per {self._p}"

    __repr__ = __str__

    def __eq__(self, o):
        return isinstance(o, Rate) and (self._f, self._p) == (o._f, o._p)

    def __hash__(self):
        return hash((self._f, self._p))

    def _no(self, o):
        raise _error("Can't do math directly with the rate {0}.".format(self),
                    ("Tip: use fin.compound_interest(value, rate, periods), or rate.value if you "
                     "only want the number."))

    __add__ = __radd__ = __sub__ = __rsub__ = __mul__ = __rmul__ = __truediv__ = __rtruediv__ = _no

    def _compare(self, o):
        if not isinstance(o, Rate):
            raise _error("You can only compare a rate with a rate, but got {0}.".format(_show(o)))
        if o._p != self._p:
            raise _error("Can't compare {0} with {1}: the periods are different.".format(self, o),
                        'Tip: convert it first, e.g. rate.to("{0}").'.format(self._p))
        return o._f

    def __lt__(self, o): return self._f < self._compare(o)
    def __le__(self, o): return self._f <= self._compare(o)
    def __gt__(self, o): return self._f > self._compare(o)
    def __ge__(self, o): return self._f >= self._compare(o)


def rate(percent, period):
    """fin.rate(1.99, "month") is 1.99% per month."""
    ex = 'fin.rate(1.99, "month")'
    d = _decimal(percent, "The rate", ex)
    if d <= -100:
        raise _error("The rate must be greater than -100%, but got {0}.".format(_show(percent)), "Example: {0}".format(ex))
    return Rate(d / 100, _period(period))


def _rate(t, where, period=None):
    if not isinstance(t, Rate):
        raise _error("{0} takes a rate with a period, but got {1}.".format(where, _show(t)),
                    'Tip: fin.rate(2, "month") is 2% per month.')
    if period and t._p != period:
        raise _error("{0} needs a rate {1}, but got {2}.".format(where, "per " + period, t),
                    'Tip: rate.to("{0}") gives the equivalent rate.'.format(period))
    return t


def simple_interest(value, rate, periods):
    """What the value becomes with simple interest. The periods are those of the rate."""
    _amount(value, "simple_interest()")
    _rate(rate, "simple_interest()")
    n = _whole(periods, "The number of periods", 0, "fin.simple_interest(value, rate, 3)")
    with localcontext() as c:
        c.prec = 60
        return Money(_round_to(value._c * (1 + rate._f * n)), value._m)


def compound_interest(value, rate, periods):
    """What the value becomes with compound interest. The periods are those of the rate."""
    _amount(value, "compound_interest()")
    _rate(rate, "compound_interest()")
    n = _whole(periods, "The number of periods", 0, "fin.compound_interest(value, rate, 12)")
    with localcontext() as c:
        c.prec = 60
        return Money(_round_to(value._c * (1 + rate._f) ** n), value._m)


def cdi(value, cdi_rate, percent_of_cdi, business_days):
    """Gross return at X% of the CDI, with the CDI at the same rate the whole time.

    The daily CDI rate is rounded to 8 places, as it is published. It is before
    taxes: Brazilian income tax and IOF are not taken out.
    """
    _amount(value, "cdi()")
    _rate(cdi_rate, "cdi()", "year")
    ex = 'fin.cdi(value, fin.rate(14.9, "year"), 100, 21)'
    pct = _decimal(percent_of_cdi, "The percentage of the CDI", ex)
    n = _whole(business_days, "The number of business days", 0, ex)
    with localcontext() as c:
        c.prec = 60
        daily = cdi_rate.to("business day")._f.quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP)
        return Money(_round_to(value._c * (1 + daily * pct / 100) ** n), value._m)


def _installments(value, t, n, principal_of):
    lines, balance, currency = [], value._c, value._m
    for i in range(1, n + 1):
        interest = _round_to(balance * t._f)
        principal_part = balance if i == n else principal_of(i, balance, interest)
        balance -= principal_part
        lines.append({"number": i, "installment": Money(interest + principal_part, currency),
                       "interest": Money(interest, currency), "principal": Money(principal_part, currency),
                       "balance": Money(balance, currency)})
    return lines


def price(value, rate, installments):
    """Price table: equal payments. The last one settles the cents and brings the balance to zero."""
    _amount(value, "price()", positive=True)
    _rate(rate, "price()", "month")
    n = _whole(installments, "The number of installments", 1, 'fin.price(value, fin.rate(2, "month"), 12)')
    if rate._f < 0:
        raise _error("The loan rate can't be negative.")
    with localcontext() as c:
        c.prec = 60
        if rate._f == 0:
            fixed = _round_to(Decimal(value._c) / n)
        else:
            fixed = _round_to(value._c * rate._f / (1 - (1 + rate._f) ** -n))
        if fixed <= _round_to(value._c * rate._f) and n > 1:
            raise _error(("{0} is too little for {1} installments: rounded to the cent, the "
                         "installment does not even pay the interest.").format(value, n), "Tip: use fewer installments.")
        # value too small: the rounded payment can't pay more than the balance
        return _installments(value, rate, n, lambda i, balance, interest: min(max(fixed - interest, 0), balance))


def sac(value, rate, installments):
    """SAC table: constant principal, payments that get smaller."""
    _amount(value, "sac()", positive=True)
    _rate(rate, "sac()", "month")
    n = _whole(installments, "The number of installments", 1, 'fin.sac(value, fin.rate(1, "month"), 12)')
    if rate._f < 0:
        raise _error("The loan rate can't be negative.")
    parts = [p._c for p in value.split(n)]
    with localcontext() as c:
        c.prec = 60
        return _installments(value, rate, n, lambda i, balance, interest: parts[i - 1])


def total_cost(received, data, payments):
    """Total effective cost, per year: the rate that makes what was received equal what is paid.

    payments is a list of {"date": "YYYY-MM-DD", "value": money}. Counts calendar days
    over 365. `received` is already without fees, IOF and insurance taken from the value.
    """
    _amount(received, "total_cost()", positive=True)
    start = _date_text(data)
    ex = 'fin.total_cost(received, "2027-01-10", [{"date": "2027-02-10", "value": fin.reais("550.00")}])'
    if not isinstance(payments, list) or not payments:
        raise _error("total_cost() takes the list of payments.", "Example: {0}".format(ex))
    stream = []
    for p in payments:
        if isinstance(p, dict):                # old names of the two keys
            p = {_OLD_FIELDS.get(k, k): v for k, v in p.items()}
        if not isinstance(p, dict) or "date" not in p or "value" not in p:
            raise _error('Each payment needs a "date" and a "value".', "Example: {0}".format(ex))
        v = received._same_currency(_amount(p["value"], "The payment", positive=True), "compare")
        days = (_date_text(p["date"]) - start).days
        if days <= 0:
            raise _error("The payment on {0} is not after {1}, the day the money went out.".format(p['date'], data))
        stream.append((days, v._c))
    if sum(v for _, v in stream) < received._c:
        raise _error("The payments add up to less than the person received: there is no cost to calculate.")

    def missing(x):
        return sum(Decimal(v) / (1 + x) ** (Decimal(d) / 365) for d, v in stream) - received._c

    with localcontext() as c:
        c.prec = 28
        low, high = Decimal(0), Decimal(1)
        while missing(high) > 0:
            high *= 4
            if high > Decimal(10) ** 12:
                raise _error("The cost went over any reasonable rate. Check the values and the dates.")
        for _ in range(90):
            middle = (low + high) / 2
            if missing(middle) > 0:
                low = middle
            else:
                high = middle
        return Rate(high.quantize(Decimal("0.000001")), "year")


def late_fee(value, fine, monthly_interest, days):
    """An overdue bill: a one-time fine and simple interest per day (30-day month)."""
    ex = "fin.late_fee(value, 2, 1, 15)   // 2% fine, 1% per month, 15 days"
    _amount(value, "late_fee()", positive=True)
    m = _decimal(fine, "The fine in %", ex)
    j = _decimal(monthly_interest, "The monthly interest in %", ex)
    n = _whole(days, "The number of days", 0, ex)
    if m < 0 or j < 0:
        raise _error("The fine and the interest can't be negative.", "Example: {0}".format(ex))
    with localcontext() as c:
        c.prec = 60
        vm = Money(_round_to(value._c * m / 100) if n else 0, value._m)
        vj = Money(_round_to(value._c * j * n / 3000), value._m)
    return {"fine": vm, "interest": vj, "total": value + vm + vj}


# ── CPF, CNPJ and Pix keys ───────────────────────────────────────────────────

def _dv11(values, weights):
    rest = sum(v * p for v, p in zip(values, weights)) % 11
    return 0 if rest < 2 else 11 - rest


def _clean(text):
    return _re.sub(r"[.\-/\s]", "", text).upper()


def _valid_cpf(d):
    if not _re.fullmatch(r"\d{11}", d, _re.ASCII) or len(set(d)) == 1:
        return False
    v = [int(x) for x in d]
    return (_dv11(v[:9], range(10, 1, -1)) == v[9] and _dv11(v[:10], range(11, 1, -1)) == v[10])


def _valid_cnpj(d):
    if not _re.fullmatch(r"[0-9A-Z]{12}\d{2}", d, _re.ASCII) or len(set(d)) == 1:
        return False
    v = [ord(x) - 48 for x in d]              # rule of the Brazilian tax office: 0-9 are worth 0-9, A is 17, Z is 42
    weights = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    return _dv11(v[:12], weights[1:]) == v[12] and _dv11(v[:13], weights) == v[13]


def cpf(text):
    """Ok with the formatted CPF, or Err. Checks the digits, not whether the CPF exists."""
    if not isinstance(text, str):
        return _err("the CPF must come as text: a number loses the leading zero")
    d = _clean(text)
    if not _re.fullmatch(r"\d{11}", d, _re.ASCII):
        return _err("a CPF has 11 digits")
    if not _valid_cpf(d):
        return _err("the check digits of the CPF do not match")
    return _ok(f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}")


def cnpj(text):
    """Ok with the formatted CNPJ, or Err. Accepts the CNPJ with letters, in use since 2026."""
    if not isinstance(text, str):
        return _err("the CNPJ must come as text: a number loses the leading zero")
    d = _clean(text)
    if not _re.fullmatch(r"[0-9A-Z]{12}\d{2}", d, _re.ASCII):
        return _err("a CNPJ has 12 letters or digits plus 2 digits at the end")
    if not _valid_cnpj(d):
        return _err("the check digits of the CNPJ do not match")
    return _ok(f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}")


def mask(document):
    """The document for screens and logs: ***.982.247-** or **.222.333/0001-**."""
    d = _clean(document) if isinstance(document, str) else ""
    if _valid_cpf(d):
        return f"***.{d[3:6]}.{d[6:9]}-**"
    if _valid_cnpj(d):
        return f"**.{d[2:5]}.{d[5:8]}/{d[8:12]}-**"
    return "***"                              # does not repeat on the screen what it did not recognize


_EMAIL = _re.compile(r"[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-z0-9-]+(\.[a-z0-9-]+)+", _re.ASCII)
_UUID = _re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", _re.ASCII)


def _check_key(kind, key):
    return _ok({"kind": kind, "key": key})


def pix_key(text):
    """Ok({"kind", "key"}) with the key the way Pix stores it, or Err.

    It checks the format. Only the bank knows whether the key exists.
    """
    if not isinstance(text, str) or not text.strip():
        return _err("the Pix key must come as text")
    t = text.strip()
    if "@" in t:
        e = t.lower()
        if len(e) <= 77 and _EMAIL.fullmatch(e):
            return _check_key("email", e)
        return _err("the email of the Pix key is not right")
    if t.startswith("+"):
        f = "+" + _re.sub(r"[()\s\-]", "", t[1:])
        if _re.fullmatch(r"\+55[1-9]\d9\d{8}", f, _re.ASCII):
            return _check_key("phone", f)
        return _err("a mobile Pix key is +55, area code and 9 digits (e.g. +5543999998888)")
    if _UUID.fullmatch(t.lower()):
        return _check_key("random", t.lower())
    d = _clean(t)
    if _valid_cpf(d):
        return _check_key("cpf", d)
    if _valid_cnpj(d):
        return _check_key("cnpj", d)
    return _err("not a CPF, CNPJ, email, mobile number with +55 or random key")


# ── Pix code (BR Code, EMV standard) ─────────────────────────────────────────

def _crc16(text):
    c = 0xFFFF
    for b in text.encode("utf-8"):
        c ^= b << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021 if c & 0x8000 else c << 1) & 0xFFFF
    return f"{c:04X}"


def _field(number, value):
    return f"{number}{len(value):02d}{value}"


def _without_accents(text):
    t = _unicodedata.normalize("NFD", text)
    t = "".join(c for c in t if not _unicodedata.combining(c))
    return " ".join(_re.sub(r"[^\x20-\x7e]", "", t).split())


def pix_code(key, name, city, value=None, id=None):
    """Ok(text) of a static Pix, ready to paste in a bank app or turn into a QR Code; or Err.

    With no value, the payer chooses how much. The id shows up on the statement of the
    person who receives: up to 25 letters and digits, no spaces.
    """
    r = pix_key(key)
    if type(r).__name__ == "FujiErr":
        return r
    if not isinstance(name, str) or not _without_accents(name):
        return _err("the name of who receives is missing")
    if not isinstance(city, str) or not _without_accents(city):
        return _err("the city of who receives is missing")
    # The standard limits the name to 25 and the city to 15 characters.
    n, cid = _without_accents(name)[:25].strip(), _without_accents(city)[:15].strip()
    body = (_field("00", "01")
             + _field("26", _field("00", "br.gov.bcb.pix") + _field("01", r.value["key"]))
             + _field("52", "0000") + _field("53", "986"))
    if not _empty(value):
        _amount(value, "pix_code()")
        if value._m != "BRL":
            return _err("Pix is in reais, but the value came in {0}".format(value._m))
        if value._c <= 0:
            return _err("the Pix value must be greater than zero")
        if len(value.decimal) > 13:
            return _err("the value does not fit in the Pix code")
        body += _field("54", value.decimal)
    tx = "***" if _empty(id) else id
    if tx != "***" and not (isinstance(tx, str) and _re.fullmatch(r"[A-Za-z0-9]{1,25}", tx, _re.ASCII)):
        return _err("the Pix id has 1 to 25 letters and digits, with no spaces or accents")
    body += _field("58", "BR") + _field("59", n) + _field("60", cid) + _field("62", _field("05", tx))
    body += "6304"
    return _ok(body + _crc16(body))


def _read_fields(text):
    """{"00": "01", ...} or None if the sizes don't add up."""
    fields, i = {}, 0
    while i < len(text):
        header = text[i:i + 4]
        if not _re.fullmatch(r"\d{4}", header, _re.ASCII):
            return None
        size = int(header[2:])
        v = text[i + 4:i + 4 + size]
        if len(v) != size or header[:2] in fields:
            return None
        fields[header[:2]] = v
        i += 4 + size
    return fields


def read_pix(text):
    """Opens a Pix code: Ok({kind, key, link, value, name, city, id}).

    The code carries the name typed by whoever generated it, and it may lie. The one
    who really receives is the name the bank shows at the moment of confirming.
    """
    if not isinstance(text, str):
        return _err("the Pix code must come as text")
    t = text.strip()
    if not t.startswith("000201") or t[-8:-4] != "6304":
        return _err("this is not a Pix code")
    if _crc16(t[:-4]) != t[-4:].upper():
        return _err("the check code does not match: the Pix code was cut or changed")
    c = _read_fields(t)
    if c is None:
        return _err("the fields of the code do not add up")
    account = None
    for i in range(26, 52):
        sub = _read_fields(c.get(str(i), "")) or {}
        if sub.get("00", "").lower() == "br.gov.bcb.pix":
            account = sub
            break
    if account is None or not (account.get("01") or account.get("25")):
        return _err("the code is not a Pix one")
    if c.get("53") != "986":
        return _err("the code is not in reais")
    value = None
    if "54" in c:
        if not _re.fullmatch(r"\d+(\.\d{1,2})?", c["54"], _re.ASCII):
            return _err("the value inside the code is not right")
        value = Money(int(Decimal(c["54"]).scaleb(2)), "BRL")
        if value._c == 0:
            value = None                     # 0.00 means "the payer chooses"
    tx = (_read_fields(c.get("62", "")) or {}).get("05")
    from fuji.interpreter import NULL
    return _ok({"kind": "dynamic" if account.get("25") else "static",
                "key": account.get("01") or NULL, "link": account.get("25") or NULL,
                "value": value or NULL, "name": c.get("59", ""), "city": c.get("60", ""),
                "id": NULL if tx in (None, "***") else tx})


# ── Boleto ───────────────────────────────────────────────────────────────────

def _mod10(d):
    sum_, weight = 0, 2
    for x in reversed(d):
        v = int(x) * weight
        sum_ += v // 10 + v % 10
        weight = 3 - weight
    return (10 - sum_ % 10) % 10


def _mod11_sum(d):
    return sum(int(x) * (2 + i % 8) for i, x in enumerate(reversed(d)))


def _mod11_bank(d):
    r = 11 - _mod11_sum(d) % 11
    return 1 if r in (0, 10, 11) else r


def _mod11_bill(d):
    rest = _mod11_sum(d) % 11
    return 0 if rest in (0, 1) else 11 - rest


def _due_date(factor, today):
    """The due date factor has 4 digits and started again at 1000 on 2025-02-22.

    The same factor stands for dates 9000 days apart: the one closest to today counts.
    """
    if factor == 0:
        return None                            # a boleto with no due date in the code
    base = _dt.date(1997, 10, 7) + _dt.timedelta(days=factor)
    if factor < 1000:
        return base
    turns = [base + _dt.timedelta(days=9000 * k) for k in range(0, 6)]
    return min(turns, key=lambda d: abs((d - today).days))


def boleto(code, today=None):
    """Reads the typed line or the bar code: Ok({kind, bank, value, due, ...}).

    Works for bank boletos (47 digits) and for utility and tax bills (48 digits).
    Checks every check digit. Does not say if the boleto is real or already paid.
    """
    if not isinstance(code, str):
        return _err("the boleto must come as text")
    day = _dt.date.today() if _empty(today) else _date_text(today)
    d = _re.sub(r"[.\-\s]", "", code)
    if not _re.fullmatch(r"\d+", d, _re.ASCII) or len(d) not in (44, 47, 48):
        return _err("a boleto has 47 digits (bank), 48 (utility bill) or 44 (barcode)")
    if len(d) == 48 or (len(d) == 44 and d[0] == "8"):
        return _utility_bill(d)
    if len(d) == 47:
        for name, field in (("first", d[0:10]), ("second", d[10:21]), ("third", d[21:32])):
            if _mod10(field[:-1]) != int(field[-1]):
                return _err("the {0} block of the boleto has a wrong digit".format(name))
        bars = d[0:4] + d[32] + d[33:47] + d[4:9] + d[10:20] + d[21:31]
    else:
        bars = d
    if _mod11_bank(bars[:4] + bars[5:]) != int(bars[4]):
        return _err("the general digit of the boleto does not match")
    if bars[3] != "9":
        return _err("the boleto is not in reais")
    free = bars[19:]
    a, b, c = bars[:4] + free[:5], free[5:15], free[15:]
    line = (f"{a[:5]}.{a[5:]}{_mod10(a)} {b[:5]}.{b[5:]}{_mod10(b)} "
             f"{c[:5]}.{c[5:]}{_mod10(c)} {bars[4]} {bars[5:19]}")
    due = _due_date(int(bars[5:9]), day)
    from fuji.interpreter import NULL
    return _ok({"kind": "bank", "bank": bars[:3],
                "value": Money(int(bars[9:19]), "BRL") if int(bars[9:19]) else NULL,
                "due_date": due.isoformat() if due else NULL,
                "barcode": bars, "line": line})


_SEGMENTS = {"1": "city hall", "2": "water and sewage", "3": "power and gas", "4": "phone",
              "5": "public agency", "6": "company (CNPJ)", "7": "traffic fine", "9": "bank"}


def _utility_bill(d):
    if d[0] != "8" or d[2] not in "6789":
        return _err("not a utility bill: the start of the code is not the expected one")
    dv = _mod10 if d[2] in "67" else _mod11_bill
    if len(d) == 48:
        blocks = [d[i:i + 12] for i in range(0, 48, 12)]
        for i, b in enumerate(blocks):
            if dv(b[:11]) != int(b[11]):
                return _err("block {0} of the bill has a wrong digit".format(i + 1))
        bars = "".join(b[:11] for b in blocks)
    else:
        bars = d
    if dv(bars[:3] + bars[4:]) != int(bars[3]):
        return _err("the general digit of the bill does not match")
    blocks = [bars[i:i + 11] for i in range(0, 44, 11)]
    from fuji.interpreter import NULL
    return _ok({"kind": "bill", "segment": _SEGMENTS.get(bars[1], "other"),
                # 7 and 9 carry a reference quantity, not the value in reais
                "value": Money(int(bars[4:15]), "BRL") if d[2] in "68" else NULL,
                "due_date": NULL,             # each company puts it in a different place: it can't be read with certainty
                "barcode": bars, "line": " ".join(f"{b}-{dv(b)}" for b in blocks)})


# ── Bank business days ───────────────────────────────────────────────────────

def _date_text(x):
    if isinstance(x, str) and _re.fullmatch(r"\d{4}-\d{2}-\d{2}", x, _re.ASCII):
        try:
            return _dt.date.fromisoformat(x)
        except ValueError:
            pass
    raise _error("{0} is not a date.".format(_show(x)), 'Write year-month-day, e.g. "2027-01-15"')


def _easter(year):
    a, b, c = year % 19, year // 100, year % 100
    d, e = divmod(b, 4)
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return _dt.date(year, month, day + 1)


_HOLIDAYS = {}


def _holidays_of(year):
    if year not in _HOLIDAYS:
        if year < 2001:
            raise _error("Fuji's bank calendar starts in 2001, but got {0}.".format(year))
        p = _easter(year)
        days = {
            _dt.date(year, 1, 1): "New Year's Day",
            p - _dt.timedelta(days=48): "Carnival",
            p - _dt.timedelta(days=47): "Carnival",
            p - _dt.timedelta(days=2): "Good Friday",
            _dt.date(year, 4, 21): "Tiradentes Day",
            _dt.date(year, 5, 1): "Labor Day",
            p + _dt.timedelta(days=60): "Corpus Christi",
            _dt.date(year, 9, 7): "Independence Day",
            _dt.date(year, 10, 12): "Our Lady of Aparecida",
            _dt.date(year, 11, 2): "All Souls' Day",
            _dt.date(year, 11, 15): "Republic Day",
            _dt.date(year, 12, 25): "Christmas",
        }
        if year >= 2024:                        # national holiday under Brazilian Law 14.759/2023
            days[_dt.date(year, 11, 20)] = "Black Awareness Day"
        _HOLIDAYS[year] = days
    return _HOLIDAYS[year]


def _util(d):
    return d.weekday() < 5 and d not in _holidays_of(d.year)


def holidays(year):
    """The national bank holidays of the year. State and city holidays are not included."""
    _whole(year, "The year", 2001, "fin.holidays(2027)")
    return [{"date": d.isoformat(), "name": n} for d, n in sorted(_holidays_of(year).items())]


def is_business_day(data):
    return _util(_date_text(data))


def next_business_day(data):
    """The date itself, if it is a business day; otherwise the next business day."""
    d = _date_text(data)
    while not _util(d):
        d += _dt.timedelta(days=1)
    return d.isoformat()


def add_business_days(data, days):
    """D+n: fin.add_business_days("2027-02-05", 1) skips the weekend and Carnival."""
    d = _date_text(data)
    if not _is_whole(days) or abs(days) > 100_000:
        raise _error("The number of days must be whole, but got {0}.".format(_show(days)),
                    'Example: fin.add_business_days("2027-01-15", 2)')
    step = _dt.timedelta(days=1 if days >= 0 else -1)
    missing = abs(days)
    while missing:
        d += step
        missing -= _util(d)
    return d.isoformat()


def business_days(from_, until):
    """Business days between the dates: counts the first day and not the last."""
    a, b = _date_text(from_), _date_text(until)
    if b < a:
        raise _error("The first date ({0}) comes after the second ({1}).".format(from_, until))
    n = 0
    while a < b:
        n += _util(a)
        a += _dt.timedelta(days=1)
    return n


# ── Ledger (double entry) ────────────────────────────────────────────────────

# account type -> sign of the balance: asset and expense grow with debits; the rest, with
# credits
_KINDS = {"asset": 1, "expense": 1, "liability": -1, "equity": -1, "income": -1}
_ZERO_SEAL = "0" * 64


def _seal(previous, body):
    text = _json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return _hashlib.sha256((previous + text).encode("utf-8")).hexdigest()


class _Refused(Exception):
    pass


class Ledger:
    """A double-entry ledger: what leaves one account enters another, or nothing is saved.

    Nothing is erased or corrected in place: a mistake is fixed with a reversal. Each
    line carries the hash of the previous one, so tampering with the middle of the
    file shows up in check().
    """

    def __init__(self):
        self._accounts, self._balances = {}, {}
        self._lines, self._by_id, self._reversed = [], {}, {}
        self._last = _ZERO_SEAL
        self._path = None
        self._size = 0
        self._lock = _threading.RLock()

    # ── inside ──────
    def _apply(self, body):
        """Checks and applies a line in memory. Raises _Refused if it can't."""
        if body["type"] == "account":
            self._accounts[body["name"]] = {k: body[k] for k in ("kind", "currency", "can_go_negative")}
            self._balances[body["name"]] = 0
            return
        for p in body["postings"]:
            self._balances[p["account"]] += p["cents"]
        self._by_id[body["id"]] = body
        if body.get("reverses"):
            self._reversed[body["reverses"]] = body["id"]

    def _check_math(self, c):
        if c["name"] in self._accounts:
            raise _Refused("the account '{0}' already exists".format(c['name']))
        if c["kind"] not in _KINDS or c["currency"] not in _CURRENCIES or not isinstance(c["can_go_negative"], bool):
            raise _Refused("the account '{0}' has a type or currency that does not exist".format(c['name']))

    def _check_entries(self, body):
        if body["id"] in self._by_id:
            raise _Refused("the entry '{0}' already exists".format(body['id']))
        target = body.get("reverses")
        if target:
            original = self._by_id.get(target)
            if original is None:
                raise _Refused("the entry '{0}' does not exist".format(target))
            if original.get("reverses"):
                raise _Refused("'{0}' is already a reversal: post a new entry".format(target))
            if target in self._reversed:
                raise _Refused("'{0}' was already reversed by '{1}'".format(target, self._reversed[target]))
            if body["postings"] != [{"account": p["account"], "cents": -p["cents"]}
                                     for p in original["postings"]]:
                raise _Refused("the reversal is not the exact opposite of '{0}'".format(target))
        sums, changed = {}, {}
        for p in body["postings"]:
            c = self._accounts.get(p["account"])
            if c is None:
                raise _Refused("the account '{0}' does not exist in the ledger".format(p['account']))
            if not _is_whole(p["cents"]) or p["cents"] == 0:
                raise _Refused("there is a posting with value zero or that is not money")
            sums[c["currency"]] = sums.get(c["currency"], 0) + p["cents"]
            changed[p["account"]] = changed.get(p["account"], 0) + p["cents"]
        for currency, s in sums.items():
            if s:
                raise _Refused("debit and credit do not match: difference of {0}".format(Money(abs(s), currency)))
        for name, v in changed.items():
            c = self._accounts[name]
            before = self._balances[name] * _KINDS[c["kind"]]
            after = before + v * _KINDS[c["kind"]]
            if not c["can_go_negative"] and after < 0 and after < before:
                raise _Refused("not enough balance in '{0}': it has {1}, and the entry takes {2}".format(name, Money(before, c['currency']), Money(before - after, c['currency'])))

    def _check(self, body):
        (self._check_math if body["type"] == "account" else self._check_entries)(body)

    def _record(self, body):
        self._check(body)
        seal = _seal(self._last, body)
        line = {"previous": self._last, "body": body, "seal": seal}
        if self._path:                     # the disk first, then memory
            self._on_disk(line)
        self._apply(body)
        self._lines.append(line)
        self._last = seal

    def _on_disk(self, line):
        data = (_json.dumps(line, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                 + "\n").encode("utf-8")
        try:
            with open(self._path, "r+b", buffering=0) as f:
                if f.seek(0, 2) != self._size:
                    raise _Refused("another program changed the ledger file: open it again before posting")
                try:
                    written = 0
                    while written < len(data):
                        written += f.write(data[written:])
                    _os.fsync(f.fileno())
                except OSError:
                    f.truncate(self._size)   # half a line is not left behind
                    raise
        except OSError as e:
            raise _Refused("could not write to the ledger file ({0})".format(e.strerror or e)) from None
        self._size += len(data)

    def _try(self, body):
        try:
            self._record(body)
            return _ok(body["id"] if "id" in body else body["name"])
        except _Refused as e:
            return _err(str(e))

    def _the_account(self, name):
        c = self._accounts.get(name) if isinstance(name, str) else None
        if c is None:
            raise _error("The account {0} does not exist in the ledger.".format(_show(name)),
                        'Tip: create it first with ledger.account("cash", "asset").')
        return c

    @staticmethod
    def _name(x, what):
        if not isinstance(x, str) or not x.strip():
            raise _error("{0} must be a text, but got {1}.".format(what, _show(x)))
        return x

    # ── what the program uses ──
    def account(self, name, kind, can_go_negative=False, currency="BRL"):
        """Creates an account: asset, liability, equity, income or expense."""
        self._name(name, "The account name")
        kind = _OLD_KINDS.get(kind, kind) if isinstance(kind, str) else kind
        if kind not in _KINDS:
            raise _error("Unknown account type {0}.".format(_show(kind)),
                        "The types: asset, liability, equity, income, expense.",
                        "A customer balance is a liability: it is money the company owes them.")
        if not isinstance(can_go_negative, bool):
            raise _error("The third value of account() says if it can go negative: true or false.")
        with self._lock:
            if self._accounts.get(name) == {"kind": kind, "currency": _currency(currency),
                                             "can_go_negative": can_go_negative}:
                return _ok(name)              # the program ran again with the same ledger
            return self._try({"type": "account", "name": name, "kind": kind,
                              "currency": currency, "can_go_negative": can_go_negative})

    def has_account(self, name):
        return isinstance(name, str) and name in self._accounts

    def post(self, id, description, debits, credits, data=None):
        """Saves an entry. debits and credits are {"account": money}.

        Repeating the same id with the same data does not post again (returns Ok): it is
        safe to try again after a crash. The same id with different data is Err.
        """
        return self._post(id, description, debits, credits, data, None)

    def _post(self, id, description, debits, credits, data, reverses):
        self._name(id, "The entry id")
        self._name(description, "The description")
        day = None if _empty(data) else _date_text(data).isoformat()
        entries = []
        for side, sign_of in ((debits, 1), (credits, -1)):
            if not isinstance(side, dict) or not side:
                raise _error("Debits and credits are dictionaries with at least one account.",
                            'Example: ledger.post("dep-1", "Deposit", {"cash": v}, {"customer:ana": v})')
            for name, v in side.items():
                _amount(v, "The entry")
                if not self.has_account(name):
                    return _err("the account {0} does not exist in the ledger".format(_show(name)))
                if v._c <= 0:
                    return _err("the value must be greater than zero, but got {0}".format(v))
                c = self._accounts[name]
                if v._m != c["currency"]:
                    return _err("the account '{0}' is in {1}, but the value is {2}".format(name, c['currency'], v))
                entries.append({"account": name, "cents": sign_of * v._c})
        with self._lock:
            old = self._by_id.get(id)
            if old is not None:
                same = (old["description"] == description and old["postings"] == entries
                         and not old.get("reverses") and (day is None or old["date"] == day))
                return _ok(id) if same else _err(
                    "the entry '{0}' already exists with other data".format(id))
            return self._try({"type": "entry", "id": id, "description": description,
                                 "date": day or _dt.date.today().isoformat(), "postings": entries})

    def transfer(self, id, from_, to, value, description="Transfer"):
        """Moves money between two accounts on the same side (two customers, for example)."""
        for name in (from_, to):
            if not self.has_account(name):
                return _err("the account {0} does not exist in the ledger".format(_show(name)))
        if from_ == to:
            return _err("the transfer leaves and enters the same account ('{0}')".format(from_))
        a, b = self._accounts[from_], self._accounts[to]
        if _KINDS[a["kind"]] != _KINDS[b["kind"]]:
            raise _error(("'{0}' is {1} and '{2}' is {3}: between them, taking from one is not "
                         "putting in the other.").format(from_, a['kind'], to, b['kind']), ("Tip: use ledger.post(id, description, "
                                                                     "debits, credits)."))
        if _KINDS[a["kind"]] > 0:
            return self.post(id, description, {to: value}, {from_: value})
        return self.post(id, description, {from_: value}, {to: value})

    def reverse(self, id, new_id, reason):
        """Undoes an entry with another one the other way around. The original stays in the ledger."""
        self._name(id, "The entry id")
        self._name(new_id, "The reversal id")
        self._name(reason, "The reason")
        with self._lock:
            original, already = self._by_id.get(id), self._by_id.get(new_id)
            if already is not None:
                if already.get("reverses") == id and already["description"] == reason:
                    return _ok(new_id)
                return _err("the entry '{0}' already exists with other data".format(new_id))
            if original is None:
                return _err("the entry '{0}' does not exist".format(id))
            return self._try({
                "type": "entry", "id": new_id, "description": reason, "reverses": id,
                "date": _dt.date.today().isoformat(),
                "postings": [{"account": p["account"], "cents": -p["cents"]}
                             for p in original["postings"]]})

    def balance(self, name):
        with self._lock:
            c = self._the_account(name)
            return Money(self._balances[name] * _KINDS[c["kind"]], c["currency"])

    def statement(self, name):
        """[{"date", "id", "description", "value", "balance"}], from oldest to newest."""
        with self._lock:
            c = self._the_account(name)
            sign_of, balance, output = _KINDS[c["kind"]], 0, []
            for body in self._by_id.values():
                v = sum(p["cents"] for p in body["postings"] if p["account"] == name) * sign_of
                if any(p["account"] == name for p in body["postings"]):
                    balance += v
                    output.append({"date": body["date"], "id": body["id"], "description": body["description"],
                                  "value": Money(v, c["currency"]), "balance": Money(balance, c["currency"])})
            return output

    def trial_balance(self):
        """{"account": balance} of every account."""
        with self._lock:
            return {n: self.balance(n) for n in self._accounts}

    @property
    def seal(self):
        """The hash of the last line. Keep it outside the file: it proves nobody cut the end off."""
        return self._last

    def check(self, seal=None):
        """Rebuilds the ledger from zero. Ok(how many lines) or Err(where it is wrong)."""
        with self._lock:
            lines = self._lines
            if self._path:
                try:
                    lines = _file_lines(self._path)[0]
                except _Refused as e:
                    return _err(str(e))
            try:
                other_one = _replay(lines)
            except _Refused as e:
                return _err(str(e))
            if other_one._last != self._last:
                return _err("the file is no longer what this ledger wrote")
            if not _empty(seal) and other_one._last != seal:
                return _err("the ledger does not end in the seal you kept")
            return _ok(len(lines))

    def __str__(self):
        return "Ledger({0} accounts, {1} entries)".format(len(self._accounts), len(self._by_id))

    __repr__ = __str__


def _valid_body(c):
    """The format of a line that came from the file (which someone may have edited)."""
    if not isinstance(c, dict):
        return False
    text = lambda k: isinstance(c.get(k), str) and c[k] != ""
    if c.get("type") == "account":
        return text("name") and text("kind") and text("currency") and "can_go_negative" in c
    return (c.get("type") == "entry" and text("id") and text("description") and text("date")
            and isinstance(c.get("postings"), list) and len(c["postings"]) >= 2
            and all(isinstance(p, dict) and set(p) == {"account", "cents"} and isinstance(p["account"], str)
                    for p in c["postings"]))


def _replay(lines):
    r = Ledger()
    for i, l in enumerate(lines, 1):
        written = l["corpo"] if isinstance(l, dict) and "corpo" in l else None    # file from 1.4 or 2.0
        l = _current_ledger_line(l)
        if not isinstance(l, dict) or set(l) != {"previous", "body", "seal"} or not _valid_body(l["body"]):
            raise _Refused("line {0}: it is not a ledger line".format(i))
        if l["previous"] != r._last:
            raise _Refused(("line {0}: it does not continue the previous one (someone removed, "
                             "added or swapped a line)").format(i))
        if _seal(l["previous"], written or l["body"]) != l["seal"]:
            raise _Refused("line {0}: the content was changed after it was saved".format(i))
        try:
            r._check(l["body"])
        except _Refused as e:
            raise _Refused("line {0}: {1}".format(i, e)) from None
        r._apply(l["body"])
        r._lines.append(l)
        r._last = l["seal"]
    return r


def _file_lines(path):
    """(lines, whole bytes, leftover bytes of a line cut at the end)."""
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError as e:
        raise _Refused("could not read the ledger file ({0})".format(e.strerror or e)) from None
    whole = data.rfind(b"\n") + 1
    lines = []
    for i, l in enumerate(data[:whole].split(b"\n")[:-1], 1):
        try:
            lines.append(_json.loads(l.decode("utf-8")))
        except (ValueError, RecursionError):
            raise _Refused("line {0}: can't be read".format(i)) from None
    return lines, whole, len(data) - whole


def ledger():
    """A new ledger, in memory only."""
    return Ledger()


def open_ledger(path, drop_cut_line=False):
    """Ok(ledger) saved in a file, or Err. Creates the file if it does not exist.

    Each entry goes to the disk before it counts. One program at a time per file.
    """
    Ledger._name(path, "The ledger path")
    try:
        with open(path, "ab"):
            pass
    except OSError as e:
        return _err("could not open the ledger file ({0})".format(e.strerror or e))
    try:
        lines, whole, leftover = _file_lines(path)
        r = _replay(lines)
        if leftover:
            if drop_cut_line is not True:
                return _err(("the last line was cut in the middle (power outage?). It never "
                             "counted: open it with fin.open_ledger(path, true) to remove only "
                             "that line"))
            with open(path, "r+b") as f:
                f.truncate(whole)
    except _Refused as e:
        return _err(str(e))
    except OSError as e:
        return _err("could not repair the ledger file ({0})".format(e.strerror or e))
    r._path, r._size = _os.path.abspath(path), whole
    return _ok(r)


MODULE = {
    "money": money,
    "reais": reais,
    "read_money": read_money,
    "cents": cents,
    "total": total,
    "rate": rate,
    "simple_interest": simple_interest,
    "compound_interest": compound_interest,
    "cdi": cdi,
    "price": price,
    "sac": sac,
    "total_cost": total_cost,
    "late_fee": late_fee,
    "cpf": cpf,
    "cnpj": cnpj,
    "mask": mask,
    "pix_key": pix_key,
    "pix_code": pix_code,
    "read_pix": read_pix,
    "boleto": boleto,
    "holidays": holidays,
    "is_business_day": is_business_day,
    "next_business_day": next_business_day,
    "add_business_days": add_business_days,
    "business_days": business_days,
    "ledger": ledger,
    "open_ledger": open_ledger,
}

_add_old_names(globals())          # names from before 2.0 (fuji/legacy.py)
