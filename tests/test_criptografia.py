"""tests/test_criptografia.py — fuji.criptografia

Valores oficiais (vetores de teste), casos de erro e as regras de projeto:
só biblioteca auditada, nada de MD5/SHA-1, comparação de tempo constante.
"""
import hashlib
import hmac
import io
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer       import Lexer
from fuji.parser      import Parser
from fuji.interpreter import Interpreter, FujiOutput

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAB = "import fuji.criptografia as cripto\n"
CHAVE = "chave-de-teste-com-mais-de-16-caracteres"


def run(src):
    out = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(CAB + src).tokenize()).parse())
    return out.getvalue().strip()


def erro(src):
    with pytest.raises(RuntimeError) as exc:
        run(src)
    msg = str(exc.value)
    assert "ERRO INTERNO" not in msg, msg
    return msg


# ── valores oficiais ────────────────────────────────────────────────────────

@pytest.mark.parametrize("texto, esperado", [
    ("", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
    ("abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
])
def test_sha256_vetores_oficiais(texto, esperado):
    assert run(f'print(cripto.hash("{texto}"))') == esperado


def test_hash_usa_utf8():
    assert run('print(cripto.hash("ç"))') == hashlib.sha256("ç".encode()).hexdigest()


def test_assinatura_e_hmac_sha256_padrao():
    esperado = hmac.new(CHAVE.encode(), b"frente", hashlib.sha256).hexdigest()
    assert run(f'print(cripto.assinar("frente", "{CHAVE}"))') == esperado


def test_hash_arquivo(tmp_path):
    arq = tmp_path / "firmware.bin"
    arq.write_bytes(bytes(range(256)) * 1000)
    assert run(f'print(cripto.hash_arquivo("{arq.as_posix()}"))') == \
        hashlib.sha256(arq.read_bytes()).hexdigest()


@pytest.mark.parametrize("falha, trecho", [
    (PermissionError(13, "Permission denied"), "Sem permissão para ler"),
    (OSError(5, "Input/output error"), "O sistema não deixou ler"),
    (FileNotFoundError(2, "No such file or directory"), "Arquivo não encontrado"),
])
def test_hash_arquivo_sem_leitura_explica(tmp_path, monkeypatch, falha, trecho):
    # o arquivo existe na checagem, mas a leitura falha: nada de ERRO INTERNO,
    # número de erro nem texto do sistema em inglês na mensagem inteira
    import fuji.stdlib.criptografia as mod
    arq = tmp_path / "travado.bin"
    arq.write_bytes(b"x")
    def recusa(*a, **k):
        raise falha
    monkeypatch.setattr(mod, "open", recusa, raising=False)
    msg = erro(f'cripto.hash_arquivo("{arq.as_posix()}")')
    assert trecho in msg and "travado.bin" in msg
    sem_linha = "\n".join(l for l in msg.splitlines() if not l.startswith("║  Linha "))
    for vazamento in ("Errno", "[", str(falha.errno), falha.strerror, type(falha).__name__):
        assert vazamento not in sem_linha.replace(arq.as_posix(), ""), vazamento


def test_hash_arquivo_de_pasta_diz_que_e_pasta(tmp_path):
    msg = erro(f'cripto.hash_arquivo("{tmp_path.as_posix()}")')
    assert "é uma pasta, não um arquivo" in msg


def test_senha_guardada_tem_formato_e_iteracoes():
    # Senha com letras que não existem em hexadecimal: "abc" às vezes aparecia
    # por acaso no sal ou no hash (só tem 0-9 e a-f) e o teste falhava (~2%).
    g = run('print(cripto.guardar_senha("minha senha"))')
    alg, it, sal, h = g.split("$")
    assert alg == "pbkdf2_sha256" and int(it) >= 600_000
    assert len(sal) == 32 and len(h) == 64
    assert "senha" not in g


def test_senha_guardada_por_outro_sistema_com_mesmo_formato():
    sal = "00" * 16
    h = hashlib.pbkdf2_hmac("sha256", b"segredo", sal.encode(), 1000).hex()
    assert run(f'print(cripto.conferir_senha("segredo", "pbkdf2_sha256$1000${sal}${h}"))') == "true"


# ── erros ───────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("src, trecho", [
    ("cripto.hash(42)", "precisa ser texto"),
    ("cripto.hash(null)", "null"),
    (f'cripto.assinar(1, "{CHAVE}")', "'mensagem' precisa ser texto"),
    ('cripto.assinar("x", "curta")', "fácil de adivinhar"),
    ('cripto.assinar("x", 123)', "'chave' precisa ser texto"),
    ('cripto.hash_arquivo("nao/existe.bin")', "Arquivo não encontrado: nao/existe.bin"),
    ("cripto.token(2)", "de 8 a 64 bytes"),
    ('cripto.guardar_senha("")', "Senha vazia"),
    ('cripto.conferir_senha("a", "qualquer coisa")', "não foi gerado por cripto.guardar_senha"),
    ("cripto.raiz_merkle([])", "pelo menos um texto"),
    ('cripto.raiz_merkle(["a", 2])', "'item' precisa ser texto"),
])
def test_erros_em_portugues(src, trecho):
    assert trecho in erro(src)


# ── regras de projeto ───────────────────────────────────────────────────────

def _codigo():
    return open(os.path.join(RAIZ, "fuji", "stdlib", "criptografia.py"), encoding="utf-8").read()


def test_sem_algoritmo_quebrado_nem_aleatorio_fraco():
    codigo = _codigo()
    for proibido in ("hashlib.md5", "hashlib.sha1", "md5(", "sha1(", '"md5"', '"sha1"',
                     "import random", "random."):
        assert proibido not in codigo.lower()


def test_comparacoes_de_segredo_em_tempo_constante():
    codigo = _codigo()
    assert codigo.count("compare_digest") >= 3


def test_merkle_sem_ambiguidade_de_item_repetido():
    a = run('print(cripto.raiz_merkle(["a", "b", "c"]))')
    b = run('print(cripto.raiz_merkle(["a", "b", "c", "c"]))')
    assert a != b


def test_merkle_de_um_item_nao_e_o_hash_simples():
    # folha leva prefixo: a raiz de ["a"] não é sha256("a")
    assert run('print(cripto.raiz_merkle(["a"]))') != hashlib.sha256(b"a").hexdigest()


def test_docs_dizem_que_ainda_nao_cifra():
    readme = open(os.path.join(RAIZ, "trilhas", "criptografia", "README.md"), encoding="utf-8").read()
    assert "ainda não" in readme.lower() and "cifr" in readme.lower()


# ── exemplo ─────────────────────────────────────────────────────────────────

def test_exemplo_comando_assinado():
    src = open(os.path.join(RAIZ, "trilhas", "criptografia", "exemplos", "comando-assinado.fj"),
               encoding="utf-8").read()
    out = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(src).tokenize()).parse())
    linhas = out.getvalue().strip().splitlines()
    assert linhas[0].startswith("aceito:   frente")
    assert linhas[2].startswith("recusado: assinatura não confere")
    assert linhas[3].startswith("recusado: contador 1 já foi usado")
    assert linhas[4].startswith("aceito:   parar")


@pytest.mark.parametrize("valor, tipo", [("[1]", "List"), ("Ok(1)", "Ok"), ('{"a": 1}', "Dict")])
def test_erro_de_tipo_usa_nome_fuji(valor, tipo):
    saida = erro(f"import fuji.criptografia as cripto\ncripto.hash({valor})")
    assert f"tipo {tipo}" in saida
    assert "list" not in saida and "FujiOk" not in saida and "dict" not in saida


@pytest.mark.parametrize("guardada", [
    "pbkdf2_sha256$600000$abcdefabcdefabcd$" + "é" * 64,            # não-ASCII
    "pbkdf2_sha256$999999999999$abcdefabcdefabcd$" + "0" * 64,       # iterações gigantes
    "pbkdf2_sha256$²$abcdefabcdefabcd$" + "0" * 64,                  # dígito unicode
    "pbkdf2_sha256$600000$sal com espaço$" + "0" * 64,
    "pbkdf2_sha256$0$abcdefabcdefabcd$" + "0" * 64,
    "pbkdf2_sha256$600000$abcdefabcdefabcd$" + "0" * 63,
])
def test_conferir_senha_recusa_texto_adulterado(guardada):
    import time
    inicio = time.monotonic()
    saida = erro(f'import fuji.criptografia as cripto\ncripto.conferir_senha("x", "{guardada}")')
    assert time.monotonic() - inicio < 10
    assert "ERRO FUJI" in saida and "INTERNO" not in saida
    assert "guardar_senha" in saida


def test_readme_avisa_do_contador_em_memoria():
    texto = open(os.path.join(RAIZ, "trilhas", "criptografia", "README.md"), encoding="utf-8").read()
    assert "sobrevive" in texto and "reinicia" in texto
