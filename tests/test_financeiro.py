"""tests/test_financeiro.py — fuji.financeiro

Exemplos publicados (Banco Central, Receita, ANBIMA), contas que não podem perder
centavo e um livro-razão que alguém tenta estragar.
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
from fuji.stdlib import financeiro as fin

CAB = "import fuji.financeiro as fin\n"


def run(src):
    out = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(CAB + src).tokenize()).parse())
    return out.getvalue().strip()


def erro(src):
    with pytest.raises(RuntimeError) as exc:
        run(src)
    msg = str(exc.value)
    assert "ERRO FUJI" in msg and "ERRO INTERNO" not in msg, msg
    return msg


def ok(r):
    assert isinstance(r, FujiOk), r
    return r.value


def err(r):
    assert isinstance(r, FujiErr), r
    return r.value if hasattr(r, "value") else r.error


# ── dinheiro ────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("entrada, centavos", [
    ("1.234,56", 123456), ("1234,56", 123456), ("1234.56", 123456), ("R$ 1.234,56", 123456),
    ("R$\u00a010,00", 1000), ("-0,05", -5), ("-R$ 3,00", -300), ("10", 1000), ("10,5", 1050),
    (10, 1000), (10.5, 1050), (0.1, 10), (1.1, 110), (19.99, 1999), ("1.234.567,89", 123456789),
])
def test_le_valor(entrada, centavos):
    assert fin.reais(entrada).centavos == centavos


@pytest.mark.parametrize("entrada", [
    "1.234", "1,234", "", "abc", "1,2,3", "1.23,45", "10,555", "1e5", "٣,00", "--1", "- -1", None, True, [], "1_000",
    float("inf"), float("nan"), 0.1 + 0.2, 10.555,
])
def test_recusa_valor_torto_ou_ambiguo(entrada):
    err(fin.ler_dinheiro(entrada))
    with pytest.raises(RuntimeError, match="ERRO FUJI"):
        fin.reais(entrada)


def test_mostra_e_devolve_o_decimal():
    assert str(fin.reais("1234567,8")) == "R$ 1.234.567,80"
    assert (str(fin.centavos(-5)), fin.centavos(-5).decimal) == ("-R$ 0,05", "-0.05")
    assert (str(fin.dinheiro(1500, "JPY")), fin.dinheiro(1500, "JPY").centavos) == ("¥ 1.500", 1500)
    err(fin.ler_dinheiro("1,50", "JPY"))


def test_texto_do_decimal_volta_igual():
    r = random.Random(1)
    for _ in range(3000):
        m = r.choice(list(fin._MOEDAS))
        v = fin.centavos(r.randint(-10**12, 10**12), m)
        assert fin.dinheiro(v.decimal, m) == v == fin.dinheiro(str(v), m)


def test_repartir_nunca_perde_centavo():
    r = random.Random(2)
    for _ in range(3000):
        v = fin.centavos(r.randint(-10**7, 10**7))
        partes = v.repartir([r.choice([0, 1, 3, 0.5, 33.3, 7]) for _ in range(r.randint(1, 9))] + [1])
        assert fin.somar(partes) == v
        iguais = v.dividir(r.randint(1, 50))
        assert fin.somar(iguais) == v
        assert max(p.centavos for p in iguais) - min(p.centavos for p in iguais) <= 1


def test_arredondamento_do_meio_centavo():
    v = fin.centavos(5)
    assert [v.vezes(0.5, m).centavos for m in ("par", "cima", "truncar")] == [2, 3, 2]
    assert (-v).vezes(0.5, "cima").centavos == -3
    assert fin.reais("10,00").porcento(2.5) == fin.reais("0,25")


def test_contas_na_fuji():
    assert run('print(3 * fin.reais(2), fin.reais(10) / 4, fin.reais(10) / fin.reais(4), -fin.reais(1))') \
        == "R$ 6,00 R$ 2,50 2.5 -R$ 1,00"
    assert run('print(fin.reais(1) == fin.reais("1,00"), fin.reais(1) != fin.dinheiro(1, "USD"), fin.reais(1) == 1)') \
        == "true true false"
    assert run('print(type(fin.reais(1)), fin.dinheiro(2, "USD").converter("BRL", 5.435))') == "Dinheiro R$ 10,87"


@pytest.mark.parametrize("src, trecho", [
    ('fin.reais(1) + fin.dinheiro(1, "USD")', "BRL com USD"),
    ("fin.reais(1) + 1", "somar dinheiro"),
    ("1 + fin.reais(1)", "somar dinheiro"),
    ("fin.reais(1) - 1", "subtrair"),
    ("fin.reais(1) < 2", "comparar"),
    ("fin.reais(1) * 1.5", "não arredonda calada"),
    ("fin.reais(1) * fin.reais(1)", "dinheiro por dinheiro"),
    ("fin.reais(10) / 3", "dividir(3)"),
    ("fin.reais(10) / fin.reais(0)", "divisão por zero"),
    ("fin.reais(10) / 0", "Divisão por zero"),
    ("fin.reais(10) % 3", "não existem pra dinheiro"),
    ("fin.reais(10).dividir(0)", "a partir de 1"),
    ("fin.reais(10).repartir([0, 0])", "somar zero"),
    ('fin.reais(10).vezes(2, "baixo")', "arredondamento"),
    ('fin.dinheiro(1, "XYZ")', "moeda"),
    ("fin.somar([])", "pelo menos um valor"),
    ("fin.juros_compostos(fin.reais(1), 2, 3)", "taxa com período"),
    ('fin.price(fin.reais(1), fin.taxa(20, "ano"), 3)', "ao mês"),
    ('fin.price(fin.centavos(3), fin.taxa(2, "mes"), 100)', "nem os juros"),
    ('fin.taxa(2, "semana")', "período"),
    ('fin.taxa(2, "mes") + 1', "conta direto"),
    ('fin.taxa(2, "mes") < fin.taxa(20, "ano")', "períodos são diferentes"),
    ('fin.dia_util("15/01/2027")', "ano-mês-dia"),
    ('fin.dia_util("2027-02-30")', "não é uma data"),
])
def test_erro_explica(src, trecho):
    assert trecho in erro(src)


def test_dinheiro_nao_muda():
    with pytest.raises(RuntimeError, match="não muda"):
        fin.reais(1)._c = 5


# ── juros ───────────────────────────────────────────────────────────────────

def test_taxa_equivalente():
    assert round(fin.taxa(1, "mes").em("ano").valor, 6) == 12.682503
    assert round(fin.taxa(14.9, "ano").em("dia util").valor, 6) == 0.055131
    assert str(fin.taxa(1.99, "mês")) == "1,99% ao mês"
    assert str(fin.taxa(2, "mes")) == "2,00% ao mês"
    assert round(fin.taxa(3, "mes").em("ano").em("mes").valor, 10) == 3


def test_juros():
    v, t = fin.reais(1000), fin.taxa(2, "mes")
    assert fin.juros_simples(v, t, 3) == fin.reais(1060)
    assert fin.juros_compostos(v, t, 3) == fin.reais("1061,21")
    assert fin.juros_compostos(v, t, 0) == v
    assert fin.cdi(v, fin.taxa(14.9, "ano"), 100, 252) == fin.reais(1149)
    assert fin.cdi(v, fin.taxa(14.9, "ano"), 100, 0) == v


def test_price_do_livro():
    # 1000 a 2% em 12 vezes: PMT = 94,5596...
    t = fin.price(fin.reais(1000), fin.taxa(2, "mes"), 12)
    assert t[0]["parcela"] == fin.reais("94,56") and t[0]["juros"] == fin.reais(20)
    assert t[-1]["saldo"].centavos == 0 and abs(t[-1]["parcela"].centavos - 9456) < 12


def test_tabelas_fecham_no_centavo():
    r = random.Random(3)
    for _ in range(300):
        v, n = fin.centavos(r.randint(10_000, 10**8)), r.randint(1, 60)
        t = fin.taxa(r.choice([0, 0.5, 1.99, 4, 12]), "mes")
        for tabela in (fin.price(v, t, n), fin.sac(v, t, n)):
            assert len(tabela) == n and tabela[-1]["saldo"].centavos == 0
            assert fin.somar([l["amortizacao"] for l in tabela]) == v
            assert all(l["parcela"] == l["juros"] + l["amortizacao"] and l["saldo"].centavos >= 0
                       for l in tabela)


def test_cet_e_a_taxa_quando_nao_tem_tarifa():
    um = fin.cet(fin.reais(1000), "2027-01-10", [{"data": "2028-01-10", "valor": fin.reais(1200)}])
    assert str(um) == "20,00% ao ano"
    com_tarifa = fin.cet(fin.reais(950), "2027-01-10", [{"data": "2028-01-10", "valor": fin.reais(1200)}])
    assert com_tarifa > um
    with pytest.raises(RuntimeError, match="não é depois"):
        fin.cet(fin.reais(1), "2027-01-10", [{"data": "2027-01-10", "valor": fin.reais(2)}])
    with pytest.raises(RuntimeError, match="somam menos"):
        fin.cet(fin.reais(10), "2027-01-10", [{"data": "2027-02-10", "valor": fin.reais(2)}])


def test_atraso():
    a = fin.atraso(fin.reais(100), 2, 1, 15)
    assert (a["multa"], a["juros"], a["total"]) == (fin.reais(2), fin.reais("0,50"), fin.reais("102,50"))
    assert fin.atraso(fin.reais(100), 2, 1, 0)["total"] == fin.reais(100)


# ── documento e chave ───────────────────────────────────────────────────────

def test_cpf_e_cnpj():
    assert ok(fin.cpf("52998224725")) == "529.982.247-25"
    assert ok(fin.cnpj("11.222.333/0001-81")) == "11.222.333/0001-81"
    assert ok(fin.cnpj("12.abc.345/01de-35")) == "12.ABC.345/01DE-35"      # exemplo da Receita


@pytest.mark.parametrize("f, x", [
    (fin.cpf, "111.111.111-11"), (fin.cpf, "529.982.247-24"), (fin.cpf, 52998224725), (fin.cpf, ""),
    (fin.cpf, "٥٢٩٩٨٢٢٤٧٢٥"), (fin.cnpj, "00.000.000/0000-00"), (fin.cnpj, "12.ABC.345/01DE-36"),
    (fin.cnpj, "11222333000180"), (fin.cnpj, "12.ABÇ.345/01DE-35"), (fin.cnpj, None),
])
def test_documento_errado(f, x):
    err(f(x))


def test_um_digito_trocado_sempre_aparece():
    # No CNPJ com letras isso não vale: A (17) e 6 dão o mesmo resto por 11. É da regra da Receita.
    assert ok(fin.cnpj("126BC34501DE35"))
    for f, doc in ((fin.cpf, "52998224725"), (fin.cnpj, "11222333000181")):
        for i, atual in enumerate(doc):
            for novo in "0123456789":
                if novo != atual:
                    err(f(doc[:i] + novo + doc[i + 1:]))


def test_esconder():
    assert fin.esconder("52998224725") == "***.982.247-**"
    assert fin.esconder("11222333000181") == "**.222.333/0001-**"
    assert fin.esconder("senha123") == fin.esconder(None) == "***"


@pytest.mark.parametrize("texto, tipo, chave", [
    ("529.982.247-25", "cpf", "52998224725"), ("12.ABC.345/01DE-35", "cnpj", "12ABC34501DE35"),
    (" Ana@Exemplo.com.br ", "email", "ana@exemplo.com.br"),
    ("+55 (43) 99999-8888", "telefone", "+5543999998888"),
    ("123E4567-e89b-12d3-a456-426655440000", "aleatoria", "123e4567-e89b-12d3-a456-426655440000"),
])
def test_chave_pix(texto, tipo, chave):
    assert ok(fin.chave_pix(texto)) == {"tipo": tipo, "chave": chave}


@pytest.mark.parametrize("texto", ["43999998888", "+1 555 0100", "ana@", "", None, "529.982.247-24", "abc"])
def test_chave_pix_errada(texto):
    err(fin.chave_pix(texto))


# ── Pix ─────────────────────────────────────────────────────────────────────

# exemplo do Manual de Padrões para Iniciação do Pix, do Banco Central
BCB = ("00020126580014br.gov.bcb.pix0136123e4567-e12b-12d1-a456-4266554400005204000053039865802BR"
       "5913Fulano de Tal6008BRASILIA62070503***63041D3D")


def test_exemplo_do_banco_central():
    assert ok(fin.pix_copia_e_cola("123e4567-e12b-12d1-a456-426655440000", "Fulano de Tal", "BRASILIA")) == BCB
    lido = ok(fin.ler_pix(BCB))
    assert (lido["tipo"], lido["nome"], lido["cidade"]) == ("estatico", "Fulano de Tal", "BRASILIA")
    assert fin._crc16("123456789") == "29B1"                 # valor de conferência do CRC-16/CCITT-FALSE


def test_pix_ida_e_volta():
    p = ok(fin.pix_copia_e_cola("ana@exemplo.com.br", "José Conceição da Silva Sauro Neto", "São José dos Pinhais",
                                fin.reais("1.234,50"), "PED42"))
    l = ok(fin.ler_pix(p))
    assert (l["valor"], l["identificador"], l["chave"]) == (fin.reais("1234,50"), "PED42", "ana@exemplo.com.br")
    assert l["nome"] == "Jose Conceicao da Silva S" and l["cidade"] == "Sao Jose dos Pi"
    assert "54071234.50" in p


def test_pix_adulterado_ou_cortado():
    for i in range(len(BCB) - 8):
        trocado = BCB[:i] + ("1" if BCB[i] != "1" else "2") + BCB[i + 1:]
        err(fin.ler_pix(trocado))
        err(fin.ler_pix(BCB[:i]))


def test_pix_com_conferencia_certa_mas_miolo_torto():
    for miolo in ("0002012699", "000201", "00020100", "0002015303986", "0002012614" + "0010br.gov.xxx",
                  "000201265800" + "9" * 40):
        s = miolo + "6304"
        err(fin.ler_pix(s + fin._crc16(s)))


def test_pix_dinamico():
    link = "pix.exemplo.com.br/v2/9d36b84fc70b478fb95c12729b90ca25"
    corpo = ("000201" + fin._campo("26", fin._campo("00", "br.gov.bcb.pix") + fin._campo("25", link))
             + "520400005303986" + "5802BR5903ANA6008LONDRINA62070503***6304")
    l = ok(fin.ler_pix(corpo + fin._crc16(corpo)))
    assert l["tipo"] == "dinamico" and l["link"] == link


def test_pix_recusa():
    c = "ana@exemplo.com.br"
    err(fin.pix_copia_e_cola("nada", "Ana", "Londrina"))
    err(fin.pix_copia_e_cola(c, "", "Londrina"))
    err(fin.pix_copia_e_cola(c, "Ana", "日本"))
    err(fin.pix_copia_e_cola(c, "Ana", "Londrina", fin.reais(0)))
    err(fin.pix_copia_e_cola(c, "Ana", "Londrina", fin.dinheiro(1, "USD")))
    err(fin.pix_copia_e_cola(c, "Ana", "Londrina", fin.reais(1), "com espaço"))


# ── boleto ──────────────────────────────────────────────────────────────────

LINHA = "00190.50095 40144.816069 06809.350314 3 37370000000100"
CONTA = "846700000017435900240209024050002435842210108119"


def test_boleto_de_banco():
    b = ok(fin.boleto(LINHA, "2007-12-01"))
    assert (b["banco"], b["valor"], b["vencimento"]) == ("001", fin.reais(1), "2007-12-31")
    assert b["linha"] == LINHA
    assert ok(fin.boleto(b["codigo_de_barras"], "2007-12-01")) == b


def test_conta_de_consumo():
    c = ok(fin.boleto(CONTA))
    assert (c["tipo"], c["segmento"], c["valor"]) == ("conta", "telefonia", fin.reais("143,59"))
    assert ok(fin.boleto(c["codigo_de_barras"])) == c
    assert re.sub(r"\D", "", c["linha"]) == CONTA


def test_um_numero_trocado_no_boleto_aparece():
    for linha in (re.sub(r"\D", "", LINHA), CONTA):
        for i, atual in enumerate(linha):
            for novo in "0123456789":
                if novo != atual:
                    err(fin.boleto(linha[:i] + novo + linha[i + 1:]))


@pytest.mark.parametrize("x", ["", "123", None, 846, "a" * 47, "0" * 47, "0" * 44, "8" * 48])
def test_nao_e_boleto(x):
    err(fin.boleto(x))


def test_fator_recomecou_em_2025():
    v = lambda f, hoje: fin._vencimento(f, dt.date.fromisoformat(hoje)).isoformat()
    assert v(9999, "2025-02-01") == "2025-02-21"
    assert v(1000, "2025-02-01") == "2025-02-22"
    assert v(1002, "2026-12-24") == "2025-02-24"
    assert v(1000, "2000-06-01") == "2000-07-03"


# ── dia útil ────────────────────────────────────────────────────────────────

# lista publicada pela ANBIMA (anbima.com.br/feriados), consultada em 24/12/2026
ANBIMA = {
    2025: "01-01 03-03 03-04 04-18 04-21 05-01 06-19 09-07 10-12 11-02 11-15 11-20 12-25",
    2026: "01-01 02-16 02-17 04-03 04-21 05-01 06-04 09-07 10-12 11-02 11-15 11-20 12-25",
    2027: "01-01 02-08 02-09 03-26 04-21 05-01 05-27 09-07 10-12 11-02 11-15 11-20 12-25",
}


@pytest.mark.parametrize("ano", ANBIMA)
def test_feriados_batem_com_a_anbima(ano):
    assert [f["data"] for f in fin.feriados(ano)] == [f"{ano}-{d}" for d in ANBIMA[ano].split()]


def test_dias_uteis():
    assert "2023-11-20" not in [f["data"] for f in fin.feriados(2023)]
    assert fin.dias_uteis("2026-01-01", "2027-01-01") == 249
    assert fin.dias_uteis("2027-01-15", "2027-01-15") == 0
    assert fin.proximo_dia_util("2027-02-06") == "2027-02-10"
    assert fin.somar_dias_uteis("2027-02-10", -1) == "2027-02-05"
    assert fin.somar_dias_uteis("2027-02-06", 0) == "2027-02-06"
    r = random.Random(4)
    for _ in range(300):
        d = (dt.date(2025, 1, 1) + dt.timedelta(days=r.randint(0, 900)))
        while not fin.dia_util(d.isoformat()):
            d += dt.timedelta(days=1)
        n = r.randint(0, 60)
        assert fin.dias_uteis(d.isoformat(), fin.somar_dias_uteis(d.isoformat(), n)) == n


# ── livro-razão ─────────────────────────────────────────────────────────────

R = fin.reais


def livro_novo(caminho=None):
    l = ok(fin.abrir_razao(str(caminho))) if caminho else fin.razao()
    ok(l.conta("banco", "ativo"))
    ok(l.conta("ana", "passivo"))
    ok(l.conta("bia", "passivo"))
    ok(l.lancar("dep", "Depósito", {"banco": R(100)}, {"ana": R(100)}))
    return l


def test_saldo_extrato_e_equilibrio():
    l = livro_novo()
    ok(l.conta("tarifas", "receita"))
    ok(l.lancar("t1", "Transferência com tarifa", {"ana": R(31)}, {"bia": R(30), "tarifas": R(1)}, "2027-01-04"))
    assert (l.saldo("ana"), l.saldo("bia"), l.saldo("tarifas")) == (R(69), R(30), R(1))
    assert [x["saldo"] for x in l.extrato("ana")] == [R(100), R(69)]
    assert l.extrato("bia")[0]["data"] == "2027-01-04"
    assert sum(l._saldos.values()) == 0


def test_recusa_e_nao_grava_nada():
    l = livro_novo()
    antes, selo = dict(l._saldos), l.selo
    assert "não batem" in err(l.lancar("x", "x", {"ana": R(10)}, {"bia": R(9)}))
    assert "insuficiente" in err(l.transferir("x", "ana", "bia", R("100,01")))
    assert "não existe" in err(l.transferir("x", "ana", "zeca", R(1)))
    assert "não existe" in err(l.lancar("x", "x", {"zeca": R(1)}, {"ana": R(1)}))
    assert "mesma conta" in err(l.transferir("x", "ana", "ana", R(1)))
    assert "maior que zero" in err(l.transferir("x", "bia", "ana", R(-5)))
    assert "maior que zero" in err(l.transferir("x", "ana", "bia", R(0)))
    assert "é em BRL" in err(l.transferir("x", "ana", "bia", fin.dinheiro(1, "USD")))
    assert (dict(l._saldos), l.selo) == (antes, selo)
    with pytest.raises(RuntimeError, match="recebe dinheiro"):
        l.transferir("x", "ana", "bia", 10)
    with pytest.raises(RuntimeError, match="não é pôr na outra"):
        l.transferir("x", "banco", "ana", R(1))


def test_mesmo_id_nao_paga_duas_vezes():
    l = livro_novo()
    for _ in range(3):
        assert ok(l.transferir("t", "ana", "bia", R(10))) == "t"
    assert l.saldo("bia") == R(10)
    assert "outros dados" in err(l.transferir("t", "ana", "bia", R(11)))


def test_estorno():
    l = livro_novo()
    ok(l.transferir("t", "ana", "bia", R(10)))
    ok(l.estornar("t", "e", "engano"))
    ok(l.estornar("t", "e", "engano"))                       # pedido repetido
    assert l.saldo("ana") == R(100) and len(l.extrato("ana")) == 3
    assert "já foi estornado" in err(l.estornar("t", "e2", "de novo"))
    assert "já é um estorno" in err(l.estornar("e", "e3", "x"))
    assert "não existe" in err(l.estornar("nada", "e4", "x"))
    ok(l.transferir("t2", "ana", "bia", R(10)))
    ok(l.transferir("t3", "bia", "ana", R(10)))
    assert "insuficiente" in err(l.estornar("t2", "e5", "a Bia já gastou"))


def test_conta_que_pode_ficar_negativa():
    l = livro_novo()
    ok(l.conta("cheque-especial", "passivo", True))
    ok(l.transferir("t", "cheque-especial", "ana", R(10)))
    assert l.saldo("cheque-especial") == R(-10)


def test_conta_repetida():
    l = livro_novo()
    ok(l.conta("ana", "passivo"))
    assert "já existe" in err(l.conta("ana", "ativo"))
    assert "já existe" in err(l.conta("ana", "passivo", True))


def test_arquivo_volta_igual(tmp_path):
    arq = tmp_path / "livro.jsonl"
    l = livro_novo(arq)
    ok(l.transferir("t", "ana", "bia", R(10), "Açaí"))
    ok(l.estornar("t", "e", "engano"))
    outro = ok(fin.abrir_razao(str(arq)))
    assert outro.selo == l.selo and outro._saldos == l._saldos
    assert outro.extrato("ana") == l.extrato("ana")
    assert ok(outro.transferir("t", "ana", "bia", R(10), "Açaí")) == "t"      # lembra depois de reiniciar
    assert ok(outro.conferir(l.selo)) == 6


def _mexer(arq, f):
    linhas = arq.read_text(encoding="utf-8").splitlines()
    arq.write_text("\n".join(f(linhas)) + "\n", encoding="utf-8", newline="\n")


@pytest.mark.parametrize("fraude", [
    lambda l: l[:3] + [l[3].replace("10000", "90000")] + l[4:],
    lambda l: l[:3] + l[4:],
    lambda l: l[:3] + [l[4], l[3]] + l[5:],
    lambda l: l + [l[-1]],
    lambda l: l[:-1] + ["{}"],
    lambda l: l[:-1] + ["isso não é json"],
    lambda l: l[:-1] + ["[" * 5000],
])
def test_arquivo_adulterado(tmp_path, fraude):
    arq = tmp_path / "livro.jsonl"
    l = livro_novo(arq)
    ok(l.transferir("t", "ana", "bia", R(10)))
    _mexer(arq, fraude)
    assert re.search(r"linha \d", err(fin.abrir_razao(str(arq))))
    err(l.conferir())
    if arq.stat().st_size != l._tamanho:                     # do mesmo tamanho, só conferir() pega
        assert "outro programa" in err(l.transferir("t2", "ana", "bia", R(1)))


def test_cortar_o_fim_so_aparece_com_o_selo(tmp_path):
    arq = tmp_path / "livro.jsonl"
    l = livro_novo(arq)
    ok(l.transferir("t", "ana", "bia", R(10)))
    _mexer(arq, lambda x: x[:-1])
    outro = ok(fin.abrir_razao(str(arq)))
    ok(outro.conferir())
    assert "selo" in err(outro.conferir(l.selo))


def test_linha_refeita_com_hash_certo_mas_conta_errada(tmp_path):
    # quem refaz os hashes ainda não consegue pôr dinheiro do nada
    arq = tmp_path / "livro.jsonl"
    l = livro_novo(arq)
    for partidas in ([{"conta": "ana", "centavos": -5}, {"conta": "bia", "centavos": -5}],
                     [{"conta": "ana", "centavos": 99999}, {"conta": "bia", "centavos": -99999}],
                     [{"conta": "ana", "centavos": 1.5}, {"conta": "bia", "centavos": -1.5}],
                     [{"conta": "ana", "centavos": True}, {"conta": "bia", "centavos": -1}]):
        corpo = {"tipo": "lancamento", "id": "f", "descricao": "f", "data": "2027-01-01", "partidas": partidas}
        linha = {"anterior": l.selo, "corpo": corpo, "selo": fin._selo(l.selo, corpo)}
        falso = tmp_path / "falso.jsonl"
        falso.write_bytes(arq.read_bytes() + (json.dumps(linha) + "\n").encode())
        assert "linha 5" in err(fin.abrir_razao(str(falso)))


def test_queda_no_meio_da_gravacao(tmp_path):
    arq = tmp_path / "livro.jsonl"
    l = livro_novo(arq)
    inteiro = arq.read_bytes()
    ok(l.transferir("t", "ana", "bia", R(10)))
    completo = arq.read_bytes()
    for corte in (len(inteiro) + 1, (len(inteiro) + len(completo)) // 2, len(completo) - 1):
        arq.write_bytes(completo[:corte])
        assert "cortada" in err(fin.abrir_razao(str(arq)))
        assert arq.read_bytes() == completo[:corte]           # não mexe sem mandar
        r = ok(fin.abrir_razao(str(arq), True))
        assert arq.read_bytes() == inteiro and r.saldo("ana") == R(100)
        ok(r.transferir("t", "ana", "bia", R(10)))            # tentar de novo é seguro


def test_disco_que_falha_nao_deixa_lancamento_pela_metade(tmp_path, monkeypatch):
    arq = tmp_path / "livro.jsonl"
    l = livro_novo(arq)
    antes = arq.read_bytes()

    def sem_espaco(fd):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(fin._os, "fsync", sem_espaco)
    assert "não deu pra gravar" in err(l.transferir("t", "ana", "bia", R(10)))
    assert arq.read_bytes() == antes and l.saldo("bia") == R(0)
    monkeypatch.undo()
    ok(l.transferir("t", "ana", "bia", R(10)))
    assert ok(ok(fin.abrir_razao(str(arq))).conferir()) == 5


def test_dois_programas_no_mesmo_arquivo(tmp_path):
    arq = tmp_path / "livro.jsonl"
    a = livro_novo(arq)
    b = ok(fin.abrir_razao(str(arq)))
    ok(a.transferir("t", "ana", "bia", R(100)))
    assert "outro programa" in err(b.transferir("t2", "ana", "bia", R(100)))
    assert b.saldo("bia") == R(0)


def test_muita_gente_ao_mesmo_tempo():
    l = livro_novo()

    def pagar(k):
        for i in range(50):
            l.transferir(f"p{i}", "ana", "bia", R(1))          # todos tentam os mesmos 50
            l.transferir(f"q{k}-{i}", "ana", "bia", R(1))      # e disputam o resto
    ts = [threading.Thread(target=pagar, args=(k,)) for k in range(8)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert l.saldo("ana") == R(0) and l.saldo("bia") == R(100) and sum(l._saldos.values()) == 0
    ok(l.conferir())


def test_livro_na_fuji(tmp_path):
    caminho = str(tmp_path / "l.jsonl").replace("\\", "/")
    src = f'''
let livro = fin.abrir_razao("{caminho}")?
livro.conta("banco", "ativo")
livro.conta("ana", "passivo")
let r = livro.lancar("d", "Depósito", {{"banco": fin.reais(5)}}, {{"ana": fin.reais(5)}}, null)
print(r, livro.saldo("ana"), livro.tem_conta("bia"), livro.balancete())
'''
    assert run(src) == 'Ok("d") R$ 5,00 false {"banco": R$ 5,00, "ana": R$ 5,00}'


def test_exemplos_da_trilha(capsys):
    raiz = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "trilhas", "financeiro", "exemplos")
    for nome, trecho in (("conta-digital", "livro confere: Ok(6)"), ("emprestimo", "Custo efetivo:"),
                         ("cobranca", "vence 2007-12-31")):
        src = open(os.path.join(raiz, nome + ".fj"), encoding="utf-8").read()
        out = io.StringIO()
        Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(src).tokenize()).parse())
        assert trecho in out.getvalue()
