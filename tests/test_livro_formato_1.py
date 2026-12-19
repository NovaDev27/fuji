"""Livro de contribuições, formato 1: o exemplo em Fuji e o verificador de
referência em Python (trilhas/criptografia/verificador) têm que concordar.

- o livro que a Fuji grava passa no verificador em Python;
- um livro escrito aqui, em Python puro, passa no conferir() da Fuji;
- em cada adulteração, os dois recusam na mesma entrada, com o mesmo motivo.
"""
import io
import json
import os
import sys

import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization

from fuji.lexer       import Lexer
from fuji.parser      import Parser
from fuji.interpreter import Interpreter, FujiOutput, FujiOk, FujiErr

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXEMPLO = os.path.join(RAIZ, "trilhas", "criptografia", "exemplos", "livro-formato-1.fj")
sys.path.insert(0, os.path.join(RAIZ, "trilhas", "criptografia", "verificador"))
import verificar_livro as ref  # noqa: E402


# ── Rodar o exemplo uma vez, numa pasta temporária ─────────────────────────

@pytest.fixture(scope="module")
def exemplo(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("livro")
    antes = os.getcwd()
    os.chdir(pasta)
    try:
        out = io.StringIO()
        interp = Interpreter(output=FujiOutput(file=out))
        interp.run(Parser(Lexer(open(EXEMPLO, encoding="utf-8").read()).tokenize()).parse())
    finally:
        os.chdir(antes)
    return interp, out.getvalue(), pasta / "livro-do-clube.jsonl"


def conferir_fuji(interp, linhas, raiz=""):
    """Chama o conferir() do exemplo e devolve (ok, motivo) no formato do Python."""
    r = interp.globals.get("conferir")(linhas, raiz)
    if isinstance(r, FujiOk):
        return True, r.value
    assert isinstance(r, FujiErr), r
    return False, r.value


def conferir_ref(linhas, raiz=None):
    r = ref.conferir_livro(linhas, raiz)
    if r.ok:
        return True, r.entradas
    return False, (f"entrada {r.entrada}: " if r.entrada else "") + r.motivo


def test_saida_do_exemplo(exemplo):
    interp, saida, _ = exemplo
    linhas = [l for l in saida.strip().splitlines() if not l.strip().startswith("teste ")]
    assert linhas == [
        "livro do clube (lido do arquivo): OK, 13 entradas",
        "intruso se cadastra sozinho: RECUSADO, entrada 4: assinatura não confere com a chave da coordenação",
        "contribuição sem cadastro: RECUSADO, entrada 6: autor sem cadastro ativo (chave não cadastrada ou revogada)",
        "chave revogada do Bruno: RECUSADO, entrada 8: autor sem cadastro ativo (chave não cadastrada ou revogada)",
        "Bruno repete o conserto: RECUSADO, entrada 10: essa contribuição desse membro já foi contada",
        "coordenação antiga depois da rotação: RECUSADO, entrada 11: assinatura não confere com a chave da coordenação",
        "trabalho da Carla trocado: RECUSADO, entrada 12: assinatura não confere com a chave do autor",
        "entrada com espaço a mais: RECUSADO, entrada 4: não está na forma canônica",
        "três últimas cortadas, sem a raiz publicada: OK, 10 entradas",
        "três últimas cortadas, com a raiz publicada: RECUSADO, nenhum fechamento com a raiz "
        "publicada: cortaram o livro ou ele é outro",
        "prova da Carla: 3 hashes, confere com a raiz 2? true",
        "a mesma prova confere com a raiz 1? false",
        "confira sem a Fuji: python trilhas/criptografia/verificador/verificar_livro.py livro-do-clube.jsonl",
    ]
    assert len(interp.test_results) == 9 and all(interp.test_results)


def test_livro_da_fuji_passa_no_verificador_python(exemplo, capsys):
    _, _, arquivo = exemplo
    linhas = ref.ler_linhas(str(arquivo))
    assert len(linhas) == 13
    raiz_2 = json.loads(linhas[-1])["raiz"]
    raiz_1 = json.loads(linhas[5])["raiz"]
    assert ref.main([str(arquivo), "--raiz", raiz_2]) == 0
    assert ref.main([str(arquivo), "--raiz", raiz_1]) == 0
    assert "OK, 13 entradas, 3 membros ativos; último fechamento na entrada 13" in capsys.readouterr().out
    # a prova Merkle que a Fuji gera passa na conferência do Python, e vice-versa
    prova = ref.prova_merkle(linhas[:12], 11)
    assert ref.conferir_prova_merkle(linhas[11], prova, raiz_2)
    assert not ref.conferir_prova_merkle(linhas[10], prova, raiz_2)


def test_verificador_aceita_final_de_linha_do_windows(exemplo, tmp_path):
    _, _, arquivo = exemplo
    # No Windows a Fuji grava \r\n; o verificador aceita os dois finais de linha.
    lf = arquivo.read_bytes().replace(b"\r\n", b"\n")
    for nome, conteudo in [("lf.jsonl", lf), ("crlf.jsonl", lf.replace(b"\n", b"\r\n")),
                           ("sem-quebra-no-fim.jsonl", lf[:-1])]:
        caminho = tmp_path / nome
        caminho.write_bytes(conteudo)
        r = ref.conferir_livro(ref.ler_linhas(str(caminho)))
        assert r.ok and r.entradas == 13, nome


def test_cortado_com_raiz_publicada_sai_com_1(exemplo, tmp_path, capsys):
    _, _, arquivo = exemplo
    linhas = ref.ler_linhas(str(arquivo))
    cortado = tmp_path / "cortado.jsonl"
    cortado.write_text("\n".join(linhas[:10]) + "\n", encoding="utf-8")
    assert ref.main([str(cortado)]) == 0
    assert ref.main([str(cortado), "--raiz", json.loads(linhas[-1])["raiz"]]) == 1
    assert "RECUSADO" in capsys.readouterr().out


# ── Um livro escrito em Python puro, sem a Fuji ────────────────────────────

def _par():
    k = Ed25519PrivateKey.generate()
    pub = k.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return k, pub.hex()


class Escritor:
    def __init__(self):
        self.linhas = []

    def escrever(self, tipo, privada, **campos):
        e = dict(campos, formato=1, n=len(self.linhas) + 1, tipo=tipo,
                 anterior=ref.hash_texto(self.linhas[-1]) if self.linhas else ref.ZEROS)
        e["assinatura"] = privada.sign(ref.canonico(e).encode("utf-8")).hex()
        self.linhas.append(ref.canonico(e))
        return self

    def fechar(self, privada):
        return self.escrever("fechamento", privada, entradas=len(self.linhas),
                             raiz=ref.raiz_merkle(self.linhas))


@pytest.fixture(scope="module")
def livro_python():
    coord, coord_pub = _par()
    coord2, coord2_pub = _par()
    ze, ze_pub = _par()
    lia, lia_pub = _par()
    lia2, lia2_pub = _par()
    w = Escritor()
    w.escrever("abertura", coord, livro="Oficina de eletrônica, turma B", coordenacao=coord_pub)
    w.escrever("cadastro", coord, nome="Zé Ávila", chave=ze_pub)
    w.escrever("cadastro", coord, nome="Lia", chave=lia_pub)
    w.escrever("contribuicao", ze, autor=ze_pub, trabalho=ref.hash_texto("soldei a placa"))
    w.escrever("contribuicao", lia, autor=lia_pub, trabalho=ref.hash_texto("medi o resistor"))
    w.fechar(coord)
    w.escrever("revogacao", coord, chave=lia_pub, motivo="celular roubado")
    w.escrever("cadastro", coord, nome="Lia", chave=lia2_pub)
    w.escrever("rotacao", coord, nova=coord2_pub)
    w.escrever("contribuicao", lia2, autor=lia2_pub, trabalho=ref.hash_texto("refiz o esquema"))
    w.fechar(coord2)
    return w.linhas


def test_livro_python_passa_nos_dois(exemplo, livro_python):
    interp = exemplo[0]
    raiz = json.loads(livro_python[-1])["raiz"]
    assert conferir_ref(livro_python, raiz) == (True, 11)
    assert conferir_fuji(interp, livro_python, raiz) == (True, 11)


_L = 2**252 + 27742317777372353535851937790883648493   # ordem do grupo do Ed25519


def _maleavel(assinatura_hex):
    """A mesma assinatura com S + L: matematicamente 'confere', mas o RFC 8032 manda recusar."""
    b = bytes.fromhex(assinatura_hex)
    s = int.from_bytes(b[32:], "little") + _L
    return (b[:32] + s.to_bytes(32, "little")).hex()


def _trocar_campo(linha, campo, valor):
    e = json.loads(linha)
    e[campo] = valor
    return ref.canonico(e)


def _adulteracoes(linhas):
    """(nome, livro adulterado, raiz publicada ou None)."""
    raiz = json.loads(linhas[-1])["raiz"]
    casos = [
        ("vazio", [], None),
        ("linha que não é JSON", linhas[:2] + ["oi"], None),
        ("lista em vez de objeto", linhas[:2] + ["[1,2]"], None),
        ("JSON com espaço", linhas[:2] + [linhas[2].replace(",", ", ", 1)], None),
        ("chaves fora de ordem", linhas[:1] + [json.dumps(dict(reversed(list(json.loads(linhas[1]).items()))),
                                                          ensure_ascii=False, separators=(",", ":"))], None),
        ("acento escapado", linhas[:1] + [json.dumps(json.loads(linhas[1]), sort_keys=True,
                                                     separators=(",", ":"))], None),
        ("formato 2", linhas[:3] + [_trocar_campo(linhas[3], "formato", 2)], None),
        ("formato como texto", linhas[:3] + [_trocar_campo(linhas[3], "formato", "1")], None),
        ("número com vírgula", linhas[:3] + [_trocar_campo(linhas[3], "n", 4.0)], None),
        ("bool no lugar do número", linhas[:3] + [_trocar_campo(linhas[3], "n", True)], None),
        ("null", linhas[:3] + [_trocar_campo(linhas[3], "trabalho", None)], None),
        ("objeto dentro", linhas[:3] + [_trocar_campo(linhas[3], "trabalho", {"a": 1})], None),
        ("n pulado", linhas[:3] + [_trocar_campo(linhas[3], "n", 5)], None),
        ("tipo desconhecido", linhas[:3] + [_trocar_campo(linhas[3], "tipo", "presente")], None),
        ("campo a mais", linhas[:3] + [_trocar_campo(linhas[3], "nota", "10")], None),
        ("campo a menos", linhas[:3] + [ref.canonico({k: v for k, v in json.loads(linhas[3]).items()
                                                      if k != "trabalho"})], None),
        ("hex maiúsculo", linhas[:3] + [_trocar_campo(linhas[3], "trabalho",
                                                      json.loads(linhas[3])["trabalho"].upper())], None),
        ("nome com aspas", linhas[:1] + [_trocar_campo(linhas[1], "nome", 'Zé "Bala"')], None),
        ("nome com espaço na ponta", linhas[:1] + [_trocar_campo(linhas[1], "nome", "Zé ")], None),
        ("nome comprido", linhas[:1] + [_trocar_campo(linhas[1], "nome", "x" * 81)], None),
        ("nome fora de NFC", linhas[:1] + [_trocar_campo(linhas[1], "nome", "Ze\u0301 Ávila")], None),
        ("inteiro acima de 2^53", linhas[:5] + [_trocar_campo(linhas[5], "entradas", 2**53)], None),
        ("inteiro negativo", linhas[:5] + [_trocar_campo(linhas[5], "entradas", -5)], None),
        ("chave repetida no JSON", linhas[:3] + [linhas[3][:-1] + ',"n":4}'], None),
        ("assinatura maleável (S + L)", linhas[:3] + [_trocar_campo(linhas[3], "assinatura",
                                                                    _maleavel(json.loads(linhas[3])["assinatura"]))], None),
        ("assinatura curta", linhas[:3] + [_trocar_campo(linhas[3], "assinatura", "ab")], None),
        ("anterior errado", linhas[:3] + [_trocar_campo(linhas[3], "anterior", "1" * 64)], None),
        ("entrada do meio apagada", linhas[:3] + linhas[4:], None),
        ("duas trocadas de lugar", linhas[:3] + [linhas[4], linhas[3]] + linhas[5:], None),
        ("sem abertura", linhas[1:], None),
        ("trabalho trocado", linhas[:3] + [_trocar_campo(linhas[3], "trabalho", ref.hash_texto("x"))], None),
        ("fechamento contando errado", linhas[:5] + [_trocar_campo(linhas[5], "entradas", 4)], None),
        ("cortado com raiz", linhas[:-1], raiz),
        ("raiz de outro livro", linhas, "a" * 64),
    ]
    # Trocar qualquer caractere de qualquer linha (um de cada vez) quebra algo.
    for i, linha in enumerate(linhas):
        for j in range(0, len(linha), 37):
            c = linha[j]
            novo = "0" if c != "0" else "1"
            casos.append((f"linha {i + 1}, caractere {j}", linhas[:i] + [linha[:j] + novo + linha[j + 1:]]
                          + linhas[i + 1:], None))
    return casos


def test_fuji_e_python_recusam_igual(exemplo, livro_python):
    interp = exemplo[0]
    casos = _adulteracoes(livro_python)
    assert len(casos) > 80
    for nome, linhas, raiz in casos:
        esperado = conferir_ref(linhas, raiz)
        obtido = conferir_fuji(interp, linhas, raiz or "")
        assert obtido == esperado, nome
        assert esperado[0] is False, nome


def test_regras_do_cadastro_nos_dois(exemplo):
    interp = exemplo[0]
    coord, coord_pub = _par()
    a, a_pub = _par()
    b, b_pub = _par()

    def base():
        w = Escritor()
        w.escrever("abertura", coord, livro="Teste", coordenacao=coord_pub)
        w.escrever("cadastro", coord, nome="A", chave=a_pub)
        return w

    casos = {
        "mesma chave cadastrada duas vezes": base().escrever("cadastro", coord, nome="B", chave=a_pub),
        "coordenação cadastrada como membro": base().escrever("cadastro", coord, nome="B", chave=coord_pub),
        "nome com chave ativa": base().escrever("cadastro", coord, nome="A", chave=b_pub),
        "revogar quem não é membro": base().escrever("revogacao", coord, chave=b_pub, motivo="x"),
        "chave revogada cadastrada de novo": base().escrever("revogacao", coord, chave=a_pub, motivo="x")
                                                   .escrever("cadastro", coord, nome="A", chave=a_pub),
        "rotação pra chave de membro": base().escrever("rotacao", coord, nova=a_pub),
        "duas aberturas": base().escrever("abertura", coord, livro="Outro", coordenacao=coord_pub),
    }
    for nome, w in casos.items():
        esperado = conferir_ref(w.linhas)
        assert esperado[0] is False, nome
        assert conferir_fuji(interp, w.linhas) == esperado, nome

    ok = base().escrever("revogacao", coord, chave=a_pub, motivo="x") \
               .escrever("cadastro", coord, nome="A", chave=b_pub) \
               .escrever("contribuicao", b, autor=b_pub, trabalho=ref.hash_texto("t"))
    assert conferir_ref(ok.linhas) == conferir_fuji(interp, ok.linhas) == (True, 5)


def test_json_canonico():
    def rodar(codigo):
        out = io.StringIO()
        Interpreter(output=FujiOutput(file=out)).run(
            Parser(Lexer("import fuji.json as json\n" + codigo).tokenize()).parse())
        return out.getvalue().strip()

    assert rodar('print(json.canonico({"b": 1, "a": "ação", "c": [true, null]}).valor)') == \
        '{"a":"ação","b":1,"c":[true,null]}'
    assert rodar('print(type(json.canonico({"x": 0.1})))') == "Err"
    assert "número com vírgula" in rodar('print(json.canonico([1.5]).valor)')


def test_valores_de_merkle_da_especificacao():
    """Os valores da tabela do formato-do-livro.md, conferidos com hashlib puro e com a Fuji."""
    import hashlib
    folha = lambda t: hashlib.sha256(b"\x00" + t.encode()).hexdigest()
    no = lambda e, d: hashlib.sha256(b"\x01" + (e + d).encode()).hexdigest()
    a, b, c = folha("a"), folha("b"), folha("c")
    esperado = {
        ("a",): a,
        ("a", "b", "c"): no(no(a, b), c),
        ("a", "b", "c", "c"): no(no(a, b), no(c, c)),
    }
    spec = open(os.path.join(RAIZ, "trilhas", "criptografia", "formato-do-livro.md"), encoding="utf-8").read()
    for linhas, raiz in esperado.items():
        assert ref.raiz_merkle(list(linhas)) == raiz
        assert f"`{raiz}`" in spec, linhas
        out = io.StringIO()
        lista = "[" + ", ".join(f'"{l}"' for l in linhas) + "]"
        Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(
            f"import fuji.criptografia as cripto\nprint(cripto.raiz_merkle({lista}))").tokenize()).parse())
        assert out.getvalue().strip() == raiz
    assert ref.prova_merkle(["a", "b", "c"], 2) == ["e:" + no(a, b)]
    assert "e:" + no(a, b) in spec


def test_assinatura_maleavel_e_recusada_pela_cryptography():
    k, pub = _par()
    s = k.sign(b"oi").hex()
    assert ref.conferir_assinatura("oi", s, pub)
    assert not ref.conferir_assinatura("oi", _maleavel(s), pub)


def test_normalizar():
    out = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(
        'import fuji.criptografia as cripto\nlet n = cripto.normalizar("Jose\u0301")\n'
        'print(len("Jose\u0301"), len(n), n == "José")').tokenize()).parse())
    assert out.getvalue().strip() == "5 4 true"
