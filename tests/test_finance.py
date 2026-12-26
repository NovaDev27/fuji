"""tests/test_finance.py — fuji.finance
Published examples (Brazil's Central Bank, tax office, ANBIMA), math that can't
lose a cent and a ledger that someone tries to spoil.
"""
import datetime as dt
import io
import json
import os
import random
import re
import sys
import threading

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.interpreter import FujiErr, FujiOk, FujiOutput, Interpreter
from fuji.lexer import Lexer
from fuji.parser import Parser
from fuji.stdlib import finance as fin

HEADER = "import fuji.finance as fin\n"


def run(src):
    out = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(HEADER + src).tokenize()).parse())
    return out.getvalue().strip()


def error(src):
    with pytest.raises(RuntimeError) as exc:
        run(src)
    msg = str(exc.value)
    assert "FUJI ERROR" in msg and "INTERNAL ERROR" not in msg, msg
    return msg


def ok(r):
    assert isinstance(r, FujiOk), r
    return r.value


def err(r):
    assert isinstance(r, FujiErr), r
    return r.value if hasattr(r, "value") else r.error


# ── money ───────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("entry, cents", [
    ("1.234,56", 123456), ("1234,56", 123456), ("1234.56", 123456), ("R$ 1.234,56", 123456),
    ("R$\u00a010,00", 1000), ("-0,05", -5), ("-R$ 3,00", -300), ("10", 1000), ("10,5", 1050),
    (10, 1000), (10.5, 1050), (0.1, 10), (1.1, 110), (19.99, 1999), ("1.234.567,89", 123456789),
])
def test_reads_a_value(entry, cents):
    assert fin.reais(entry).cents == cents


@pytest.mark.parametrize("entry", [
    "1.234", "1,234", "", "abc", "1,2,3", "1.23,45", "10,555", "1e5", "٣,00", "--1", "- -1", None, True, [], "1_000",
    float("inf"), float("nan"), 0.1 + 0.2, 10.555,
])
def test_refuses_a_crooked_or_ambiguous_value(entry):
    err(fin.read_money(entry))
    with pytest.raises(RuntimeError, match="FUJI ERROR"):
        fin.reais(entry)


def test_shows_and_returns_the_decimal():
    assert str(fin.reais("1234567,8")) == "R$ 1,234,567.80"
    assert (str(fin.cents(-5)), fin.cents(-5).decimal) == ("-R$ 0.05", "-0.05")
    assert (str(fin.money(1500, "JPY")), fin.money(1500, "JPY").cents) == ("¥ 1,500", 1500)
    err(fin.read_money("1,50", "JPY"))


def test_decimal_text_comes_back_the_same():
    r = random.Random(1)
    for _ in range(3000):
        m = r.choice(list(fin._CURRENCIES))
        v = fin.cents(r.randint(-10**12, 10**12), m)
        assert fin.money(v.decimal, m) == v == fin.money(str(v), m)


def test_split_never_loses_a_cent():
    r = random.Random(2)
    for _ in range(3000):
        v = fin.cents(r.randint(-10**7, 10**7))
        parts = v.allocate([r.choice([0, 1, 3, 0.5, 33.3, 7]) for _ in range(r.randint(1, 9))] + [1])
        assert fin.total(parts) == v
        equal = v.split(r.randint(1, 50))
        assert fin.total(equal) == v
        assert max(p.cents for p in equal) - min(p.cents for p in equal) <= 1


def test_half_cent_rounding():
    v = fin.cents(5)
    assert [v.times(0.5, m).cents for m in ("even", "up", "truncate")] == [2, 3, 2]
    assert (-v).times(0.5, "up").cents == -3
    assert fin.reais("10,00").percent(2.5) == fin.reais("0,25")


def test_math_in_fuji():
    assert run('print(3 * fin.reais(2), fin.reais(10) / 4, fin.reais(10) / fin.reais(4), -fin.reais(1))') \
        == "R$ 6.00 R$ 2.50 2.5 -R$ 1.00"
    assert run('print(fin.reais(1) == fin.reais("1,00"), fin.reais(1) != fin.money(1, "USD"), fin.reais(1) == 1)') \
        == "true true false"
    assert run('print(type(fin.reais(1)), fin.money(2, "USD").convert("BRL", 5.435))') == "Money R$ 10.87"


@pytest.mark.parametrize("src, piece", [
    ('fin.reais(1) + fin.money(1, "USD")', "BRL and USD"),
    ("fin.reais(1) + 1", "add money"),
    ("1 + fin.reais(1)", "add money"),
    ("fin.reais(1) - 1", "subtract"),
    ("fin.reais(1) < 2", "compare"),
    ("fin.reais(1) * 1.5", "does not round silently"),
    ("fin.reais(1) * fin.reais(1)", "money by money"),
    ("fin.reais(10) / 3", "split(3)"),
    ("fin.reais(10) / fin.reais(0)", "division by zero"),
    ("fin.reais(10) / 0", "Division by zero"),
    ("fin.reais(10) % 3", "do not exist for money"),
    ("fin.reais(10).split(0)", "starting at 1"),
    ("fin.reais(10).allocate([0, 0])", "add up to zero"),
    ('fin.reais(10).times(2, "down")', "rounding"),
    ('fin.money(1, "XYZ")', "currency"),
    ("fin.total([])", "at least one value"),
    ("fin.compound_interest(fin.reais(1), 2, 3)", "a rate with a period"),
    ('fin.price(fin.reais(1), fin.rate(20, "year"), 3)', "per month"),
    ('fin.price(fin.cents(3), fin.rate(2, "month"), 100)', "does not even pay the interest"),
    ('fin.rate(2, "week")', "period"),
    ('fin.rate(2, "month") + 1', "do math directly"),
    ('fin.rate(2, "month") < fin.rate(20, "year")', "the periods are different"),
    ('fin.is_business_day("15/01/2027")', "year-month-day"),
    ('fin.is_business_day("2027-02-30")', "is not a date"),
])
def test_error_explains(src, piece):
    assert piece in error(src)


def test_money_does_not_change():
    with pytest.raises(RuntimeError, match="does not change"):
        fin.reais(1)._c = 5


# ── interest ────────────────────────────────────────────────────────────────

def test_equivalent_rate():
    assert round(fin.rate(1, "month").to("year").value, 6) == 12.682503
    assert round(fin.rate(14.9, "year").to("business day").value, 6) == 0.055131
    assert str(fin.rate(1.99, "month")) == "1.99% per month"
    assert str(fin.rate(2, "month")) == "2.00% per month"
    assert round(fin.rate(3, "month").to("year").to("month").value, 10) == 3


def test_interest():
    v, t = fin.reais(1000), fin.rate(2, "month")
    assert fin.simple_interest(v, t, 3) == fin.reais(1060)
    assert fin.compound_interest(v, t, 3) == fin.reais("1061,21")
    assert fin.compound_interest(v, t, 0) == v
    assert fin.cdi(v, fin.rate(14.9, "year"), 100, 252) == fin.reais(1149)
    assert fin.cdi(v, fin.rate(14.9, "year"), 100, 0) == v


def test_textbook_price_loan():
    # 1000 at 2% in 12 installments: PMT = 94.5596...
    t = fin.price(fin.reais(1000), fin.rate(2, "month"), 12)
    assert t[0]["installment"] == fin.reais("94,56") and t[0]["interest"] == fin.reais(20)
    assert t[-1]["balance"].cents == 0 and abs(t[-1]["installment"].cents - 9456) < 12


def test_tables_close_to_the_cent():
    r = random.Random(3)
    for _ in range(300):
        v, n = fin.cents(r.randint(10_000, 10**8)), r.randint(1, 60)
        t = fin.rate(r.choice([0, 0.5, 1.99, 4, 12]), "month")
        for table in (fin.price(v, t, n), fin.sac(v, t, n)):
            assert len(table) == n and table[-1]["balance"].cents == 0
            assert fin.total([l["principal"] for l in table]) == v
            assert all(l["installment"] == l["interest"] + l["principal"] and l["balance"].cents >= 0
                       for l in table)


def test_total_cost_is_the_rate_when_there_is_no_fee():
    um = fin.total_cost(fin.reais(1000), "2027-01-10", [{"data": "2028-01-10", "value": fin.reais(1200)}])
    assert str(um) == "20.00% per year"
    with_fee = fin.total_cost(fin.reais(950), "2027-01-10", [{"data": "2028-01-10", "value": fin.reais(1200)}])
    assert with_fee > um
    with pytest.raises(RuntimeError, match="is not after"):
        fin.total_cost(fin.reais(1), "2027-01-10", [{"data": "2027-01-10", "value": fin.reais(2)}])
    with pytest.raises(RuntimeError, match="add up to less"):
        fin.total_cost(fin.reais(10), "2027-01-10", [{"data": "2027-02-10", "value": fin.reais(2)}])


def test_late_payment():
    a = fin.late_fee(fin.reais(100), 2, 1, 15)
    assert (a["fine"], a["interest"], a["total"]) == (fin.reais(2), fin.reais("0,50"), fin.reais("102,50"))
    assert fin.late_fee(fin.reais(100), 2, 1, 0)["total"] == fin.reais(100)


# ── document and key ────────────────────────────────────────────────────────

def test_cpf_e_cnpj():
    assert ok(fin.cpf("52998224725")) == "529.982.247-25"
    assert ok(fin.cnpj("11.222.333/0001-81")) == "11.222.333/0001-81"
    assert ok(fin.cnpj("12.abc.345/01de-35")) == "12.ABC.345/01DE-35"      # the tax office's example


@pytest.mark.parametrize("f, x", [
    (fin.cpf, "111.111.111-11"), (fin.cpf, "529.982.247-24"), (fin.cpf, 52998224725), (fin.cpf, ""),
    (fin.cpf, "٥٢٩٩٨٢٢٤٧٢٥"), (fin.cnpj, "00.000.000/0000-00"), (fin.cnpj, "12.ABC.345/01DE-36"),
    (fin.cnpj, "11222333000180"), (fin.cnpj, "12.ABÉ.345/01DE-35"), (fin.cnpj, None),
])
def test_wrong_document(f, x):
    err(f(x))


def test_one_swapped_digit_always_shows():
    # On a CNPJ with letters this isn't true: A (17) and 6 give the same remainder by 11. It
    # comes from the tax office's rule.
    assert ok(fin.cnpj("126BC34501DE35"))
    for f, doc in ((fin.cpf, "52998224725"), (fin.cnpj, "11222333000181")):
        for i, current in enumerate(doc):
            for new in "0123456789":
                if new != current:
                    err(f(doc[:i] + new + doc[i + 1:]))


def test_hide():
    assert fin.mask("52998224725") == "***.982.247-**"
    assert fin.mask("11222333000181") == "**.222.333/0001-**"
    assert fin.mask("password123") == fin.mask(None) == "***"


@pytest.mark.parametrize("text, kind, key", [
    ("529.982.247-25", "cpf", "52998224725"), ("12.ABC.345/01DE-35", "cnpj", "12ABC34501DE35"),
    (" Ana@Example.com ", "email", "ana@example.com"),
    ("+55 (43) 99999-8888", "phone", "+5543999998888"),
    ("123E4567-e89b-12d3-a456-426655440000", "random", "123e4567-e89b-12d3-a456-426655440000"),
])
def test_pix_key(text, kind, key):
    assert ok(fin.pix_key(text)) == {"kind": kind, "key": key}


@pytest.mark.parametrize("text", ["43999998888", "+1 555 0100", "ana@", "", None, "529.982.247-24", "abc"])
def test_wrong_pix_key(text):
    err(fin.pix_key(text))


# ── Pix ─────────────────────────────────────────────────────────────────────

# example from the Central Bank's Pix initiation standards manual (kept as published)
BCB = ("00020126580014br.gov.bcb.pix0136123e4567-e12b-12d1-a456-4266554400005204000053039865802BR"
       "5913Fulano de Tal6008BRASILIA62070503***63041D3D")


def test_central_bank_example():
    assert ok(fin.pix_code("123e4567-e12b-12d1-a456-426655440000", "Fulano de Tal", "BRASILIA")) == BCB
    read_value = ok(fin.read_pix(BCB))
    assert (read_value["kind"], read_value["name"], read_value["city"]) == ("static", "Fulano de Tal", "BRASILIA")
    assert fin._crc16("123456789") == "29B1"                 # check value of CRC-16/CCITT-FALSE


def test_pix_round_trip():
    p = ok(fin.pix_code("ana@example.com", "José Conceição da Silva Sauro Neto", "São José dos Pinhais",
                                fin.reais("1.234,50"), "PED42"))
    l = ok(fin.read_pix(p))
    assert (l["value"], l["id"], l["key"]) == (fin.reais("1234,50"), "PED42", "ana@example.com")
    assert l["name"] == "Jose Conceicao da Silva S" and l["city"] == "Sao Jose dos Pi"
    assert "54071234.50" in p


def test_tampered_or_cut_pix():
    for i in range(len(BCB) - 8):
        swapped = BCB[:i] + ("1" if BCB[i] != "1" else "2") + BCB[i + 1:]
        err(fin.read_pix(swapped))
        err(fin.read_pix(BCB[:i]))


def test_pix_with_the_right_check_but_a_crooked_inside():
    for inside in ("0002012699", "000201", "00020100", "0002015303986", "0002012614" + "0010br.gov.xxx",
                  "000201265800" + "9" * 40):
        s = inside + "6304"
        err(fin.read_pix(s + fin._crc16(s)))


def test_pix_dynamic():
    link = "pix.example.com/v2/9d36b84fc70b478fb95c12729b90ca25"
    body = ("000201" + fin._field("26", fin._field("00", "br.gov.bcb.pix") + fin._field("25", link))
             + "520400005303986" + "5802BR5903ANA6008LONDRINA62070503***6304")
    l = ok(fin.read_pix(body + fin._crc16(body)))
    assert l["kind"] == "dynamic" and l["link"] == link


def test_pix_refuses():
    c = "ana@example.com"
    err(fin.pix_code("nothing", "Ana", "Londrina"))
    err(fin.pix_code(c, "", "Londrina"))
    err(fin.pix_code(c, "Ana", "日本"))
    err(fin.pix_code(c, "Ana", "Londrina", fin.reais(0)))
    err(fin.pix_code(c, "Ana", "Londrina", fin.money(1, "USD")))
    err(fin.pix_code(c, "Ana", "Londrina", fin.reais(1), "with space"))


# ── boleto ──────────────────────────────────────────────────────────────────

LINE = "00190.50095 40144.816069 06809.350314 3 37370000000100"
ACCOUNT = "846700000017435900240209024050002435842210108119"


def test_bank_boleto():
    b = ok(fin.boleto(LINE, "2007-12-01"))
    assert (b["bank"], b["value"], b["due_date"]) == ("001", fin.reais(1), "2007-12-31")
    assert b["line"] == LINE
    assert ok(fin.boleto(b["barcode"], "2007-12-01")) == b


def test_utility_bill():
    c = ok(fin.boleto(ACCOUNT))
    assert (c["kind"], c["segment"], c["value"]) == ("bill", "phone", fin.reais("143,59"))
    assert ok(fin.boleto(c["barcode"])) == c
    assert re.sub(r"\D", "", c["line"]) == ACCOUNT


def test_one_swapped_number_in_the_boleto_shows():
    for line in (re.sub(r"\D", "", LINE), ACCOUNT):
        for i, current in enumerate(line):
            for new in "0123456789":
                if new != current:
                    err(fin.boleto(line[:i] + new + line[i + 1:]))


@pytest.mark.parametrize("x", ["", "123", None, 846, "a" * 47, "0" * 47, "0" * 44, "8" * 48])
def test_not_a_boleto(x):
    err(fin.boleto(x))


def test_factor_started_over_in_2025():
    v = lambda f, today: fin._due_date(f, dt.date.fromisoformat(today)).isoformat()
    assert v(9999, "2025-02-01") == "2025-02-21"
    assert v(1000, "2025-02-01") == "2025-02-22"
    assert v(1002, "2026-12-24") == "2025-02-24"
    assert v(1000, "2000-06-01") == "2000-07-03"


# ── business day ────────────────────────────────────────────────────────────

# list published by ANBIMA (anbima.com.br/feriados), read on 2026-12-24
ANBIMA = {
    2025: "01-01 03-03 03-04 04-18 04-21 05-01 06-19 09-07 10-12 11-02 11-15 11-20 12-25",
    2026: "01-01 02-16 02-17 04-03 04-21 05-01 06-04 09-07 10-12 11-02 11-15 11-20 12-25",
    2027: "01-01 02-08 02-09 03-26 04-21 05-01 05-27 09-07 10-12 11-02 11-15 11-20 12-25",
}


@pytest.mark.parametrize("year", ANBIMA)
def test_holidays_match_anbima(year):
    assert [f["date"] for f in fin.holidays(year)] == [f"{year}-{d}" for d in ANBIMA[year].split()]


def test_business_days():
    assert "2023-11-20" not in [f["date"] for f in fin.holidays(2023)]
    assert fin.business_days("2026-01-01", "2027-01-01") == 249
    assert fin.business_days("2027-01-15", "2027-01-15") == 0
    assert fin.next_business_day("2027-02-06") == "2027-02-10"
    assert fin.add_business_days("2027-02-10", -1) == "2027-02-05"
    assert fin.add_business_days("2027-02-06", 0) == "2027-02-06"
    r = random.Random(4)
    for _ in range(300):
        d = (dt.date(2025, 1, 1) + dt.timedelta(days=r.randint(0, 900)))
        while not fin.is_business_day(d.isoformat()):
            d += dt.timedelta(days=1)
        n = r.randint(0, 60)
        assert fin.business_days(d.isoformat(), fin.add_business_days(d.isoformat(), n)) == n


# ── ledger ──────────────────────────────────────────────────────────────────

R = fin.reais


def new_ledger(path=None):
    l = ok(fin.open_ledger(str(path))) if path else fin.ledger()
    ok(l.account("bank", "asset"))
    ok(l.account("ana", "liability"))
    ok(l.account("bea", "liability"))
    ok(l.post("dep", "Deposit", {"bank": R(100)}, {"ana": R(100)}))
    return l


def test_balance_statement_and_trial_balance():
    l = new_ledger()
    ok(l.account("fees", "income"))
    ok(l.post("t1", "Transfer with a fee", {"ana": R(31)}, {"bea": R(30), "fees": R(1)}, "2027-01-04"))
    assert (l.balance("ana"), l.balance("bea"), l.balance("fees")) == (R(69), R(30), R(1))
    assert [x["balance"] for x in l.statement("ana")] == [R(100), R(69)]
    assert l.statement("bea")[0]["date"] == "2027-01-04"
    assert sum(l._balances.values()) == 0


def test_refuses_and_records_nothing():
    l = new_ledger()
    before, seal = dict(l._balances), l.seal
    assert "do not match" in err(l.post("x", "x", {"ana": R(10)}, {"bea": R(9)}))
    assert "not enough" in err(l.transfer("x", "ana", "bea", R("100,01")))
    assert "does not exist" in err(l.transfer("x", "ana", "zack", R(1)))
    assert "does not exist" in err(l.post("x", "x", {"zack": R(1)}, {"ana": R(1)}))
    assert "same account" in err(l.transfer("x", "ana", "ana", R(1)))
    assert "greater than zero" in err(l.transfer("x", "bea", "ana", R(-5)))
    assert "greater than zero" in err(l.transfer("x", "ana", "bea", R(0)))
    assert "is in BRL" in err(l.transfer("x", "ana", "bea", fin.money(1, "USD")))
    assert (dict(l._balances), l.seal) == (before, seal)
    with pytest.raises(RuntimeError, match="takes money"):
        l.transfer("x", "ana", "bea", 10)
    with pytest.raises(RuntimeError, match="is not putting in the other"):
        l.transfer("x", "bank", "ana", R(1))


def test_same_id_does_not_pay_twice():
    l = new_ledger()
    for _ in range(3):
        assert ok(l.transfer("t", "ana", "bea", R(10))) == "t"
    assert l.balance("bea") == R(10)
    assert "other data" in err(l.transfer("t", "ana", "bea", R(11)))


def test_reversal():
    l = new_ledger()
    ok(l.transfer("t", "ana", "bea", R(10)))
    ok(l.reverse("t", "e", "mistake"))
    ok(l.reverse("t", "e", "mistake"))                       # repeated request
    assert l.balance("ana") == R(100) and len(l.statement("ana")) == 3
    assert "was already reversed" in err(l.reverse("t", "e2", "again"))
    assert "is already a reversal" in err(l.reverse("e", "e3", "x"))
    assert "does not exist" in err(l.reverse("nothing", "e4", "x"))
    ok(l.transfer("t2", "ana", "bea", R(10)))
    ok(l.transfer("t3", "bea", "ana", R(10)))
    assert "not enough" in err(l.reverse("t2", "e5", "Bea already spent it"))


def test_account_that_can_go_negative():
    l = new_ledger()
    ok(l.account("overdraft", "liability", True))
    ok(l.transfer("t", "overdraft", "ana", R(10)))
    assert l.balance("overdraft") == R(-10)


def test_repeated_account():
    l = new_ledger()
    ok(l.account("ana", "liability"))
    assert "already exists" in err(l.account("ana", "asset"))
    assert "already exists" in err(l.account("ana", "liability", True))


def test_file_comes_back_the_same(tmp_path):
    file = tmp_path / "ledger.jsonl"
    l = new_ledger(file)
    ok(l.transfer("t", "ana", "bea", R(10), "Café"))
    ok(l.reverse("t", "e", "mistake"))
    other = ok(fin.open_ledger(str(file)))
    assert other.seal == l.seal and other._balances == l._balances
    assert other.statement("ana") == l.statement("ana")
    assert ok(other.transfer("t", "ana", "bea", R(10), "Café")) == "t"      # remembers after a restart
    assert ok(other.check(l.seal)) == 6


def _tamper(file, f):
    lines = file.read_text(encoding="utf-8").splitlines()
    file.write_text("\n".join(f(lines)) + "\n", encoding="utf-8", newline="\n")


@pytest.mark.parametrize("fraud", [
    lambda l: l[:3] + [l[3].replace("10000", "90000")] + l[4:],
    lambda l: l[:3] + l[4:],
    lambda l: l[:3] + [l[4], l[3]] + l[5:],
    lambda l: l + [l[-1]],
    lambda l: l[:-1] + ["{}"],
    lambda l: l[:-1] + ["this is not json"],
    lambda l: l[:-1] + ["[" * 5000],
])
def test_tampered_file(tmp_path, fraud):
    file = tmp_path / "ledger.jsonl"
    l = new_ledger(file)
    ok(l.transfer("t", "ana", "bea", R(10)))
    _tamper(file, fraud)
    assert re.search(r"line \d", err(fin.open_ledger(str(file))))
    err(l.check())
    if file.stat().st_size != l._size:                     # same size, only check() catches it
        assert "another program" in err(l.transfer("t2", "ana", "bea", R(1)))


def test_cutting_the_end_only_shows_with_the_seal(tmp_path):
    file = tmp_path / "ledger.jsonl"
    l = new_ledger(file)
    ok(l.transfer("t", "ana", "bea", R(10)))
    _tamper(file, lambda x: x[:-1])
    other = ok(fin.open_ledger(str(file)))
    ok(other.check())
    assert "seal" in err(other.check(l.seal))


def test_line_redone_with_the_right_hash_but_wrong_math(tmp_path):
    # whoever redoes the hashes still can't put in money from nowhere
    file = tmp_path / "ledger.jsonl"
    l = new_ledger(file)
    for postings in ([{"account": "ana", "cents": -5}, {"account": "bea", "cents": -5}],
                     [{"account": "ana", "cents": 99999}, {"account": "bea", "cents": -99999}],
                     [{"account": "ana", "cents": 1.5}, {"account": "bea", "cents": -1.5}],
                     [{"account": "ana", "cents": True}, {"account": "bea", "cents": -1}]):
        body = {"kind": "entry", "id": "f", "description": "f", "date": "2027-01-01", "postings": postings}
        line = {"previous": l.seal, "body": body, "seal": fin._seal(l.seal, body)}
        fake = tmp_path / "fake.jsonl"
        fake.write_bytes(file.read_bytes() + (json.dumps(line) + "\n").encode())
        assert "line 5" in err(fin.open_ledger(str(fake)))


def test_crash_in_the_middle_of_writing(tmp_path):
    file = tmp_path / "ledger.jsonl"
    l = new_ledger(file)
    whole = file.read_bytes()
    ok(l.transfer("t", "ana", "bea", R(10)))
    full = file.read_bytes()
    for cut in (len(whole) + 1, (len(whole) + len(full)) // 2, len(full) - 1):
        file.write_bytes(full[:cut])
        assert "cut" in err(fin.open_ledger(str(file)))
        assert file.read_bytes() == full[:cut]           # touches nothing without being told
        r = ok(fin.open_ledger(str(file), True))
        assert file.read_bytes() == whole and r.balance("ana") == R(100)
        ok(r.transfer("t", "ana", "bea", R(10)))            # trying again is safe


def test_disk_that_fails_leaves_no_half_entry(tmp_path, monkeypatch):
    file = tmp_path / "ledger.jsonl"
    l = new_ledger(file)
    before = file.read_bytes()

    def without_space(fd):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(fin._os, "fsync", without_space)
    assert "could not write" in err(l.transfer("t", "ana", "bea", R(10)))
    assert file.read_bytes() == before and l.balance("bea") == R(0)
    monkeypatch.undo()
    ok(l.transfer("t", "ana", "bea", R(10)))
    assert ok(ok(fin.open_ledger(str(file))).check()) == 5


def test_two_programs_on_the_same_file(tmp_path):
    file = tmp_path / "ledger.jsonl"
    a = new_ledger(file)
    b = ok(fin.open_ledger(str(file)))
    ok(a.transfer("t", "ana", "bea", R(100)))
    assert "another program" in err(b.transfer("t2", "ana", "bea", R(100)))
    assert b.balance("bea") == R(0)


def test_many_people_at_the_same_time():
    l = new_ledger()

    def pay(k):
        for i in range(50):
            l.transfer(f"p{i}", "ana", "bea", R(1))          # everybody tries the same 50
            l.transfer(f"q{k}-{i}", "ana", "bea", R(1))      # and race for the rest
    ts = [threading.Thread(target=pay, args=(k,)) for k in range(8)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert l.balance("ana") == R(0) and l.balance("bea") == R(100) and sum(l._balances.values()) == 0
    ok(l.check())


def test_ledger_in_fuji(tmp_path):
    path = str(tmp_path / "l.jsonl").replace("\\", "/")
    src = f'''
let ledger = fin.open_ledger("{path}")?
ledger.account("bank", "asset")
ledger.account("ana", "liability")
let r = ledger.post("d", "Deposit", {{"bank": fin.reais(5)}}, {{"ana": fin.reais(5)}}, null)
print(r, ledger.balance("ana"), ledger.has_account("bea"), ledger.trial_balance())
'''
    assert run(src) == 'Ok("d") R$ 5.00 false {"bank": R$ 5.00, "ana": R$ 5.00}'


def test_track_examples(capsys):
    root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "tracks", "finance", "examples")
    for name, piece in (("digital-account", "ledger checks out: Ok(6)"), ("loan", "Real cost:"),
                         ("billing", "due 2007-12-31")):
        src = open(os.path.join(root, name + ".fj"), encoding="utf-8").read()
        out = io.StringIO()
        Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(src).tokenize()).parse())
        assert piece in out.getvalue()
