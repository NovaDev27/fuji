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
CHAVE_AES = "00112233445566778899aabbccddeeff00112233445566778899aabbccddeeff"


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


def test_docs_nao_prometem_o_que_ja_existe_e_falam_do_que_falta():
    # Cifrar e Ed25519 já existem: os docs não podem continuar dizendo que não.
    # O que continua faltando (cofre de chaves) tem que estar escrito.
    for caminho in (("trilhas", "criptografia", "README.md"), ("docs", "objetivos.md")):
        texto = open(os.path.join(RAIZ, *caminho), encoding="utf-8").read().lower()
        assert "ainda não cifra" not in texto, caminho
        assert "ed25519) está no caminho" not in texto, caminho
        assert "cofre" in texto, caminho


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


# ── cifrar (AES-256-GCM) ────────────────────────────────────────────────────

import base64


def _bytes_do_cifrado(cifrado):
    miolo = cifrado.removeprefix("aesgcm$")
    return base64.urlsafe_b64decode(miolo + "=" * (-len(miolo) % 4))


def _cifrar(texto, chave=CHAVE_AES):
    return run(f'print(cripto.cifrar("{texto}", "{chave}"))')


@pytest.mark.parametrize("texto", ["senha do wi-fi", "", "ação, robô e 日本 🚀"])
def test_cifrar_e_decifrar_ida_e_volta(texto):
    saida = run(f'let c = cripto.cifrar("{texto}", "{CHAVE_AES}")\n'
                f'match cripto.decifrar(c, "{CHAVE_AES}") {{\n'
                f'    Ok(t) -> print(t == "{texto}")\n'
                f'    Err(e) -> print(e)\n'
                f'}}')
    assert saida == "true"


def test_cifrado_tem_formato_claro_e_nao_mostra_o_texto():
    c = _cifrar("frente")
    assert c.startswith("aesgcm$") and "frente" not in c
    assert len(_bytes_do_cifrado(c)) == 12 + len("frente") + 16      # nonce + cifra + tag


def test_cifrar_e_aes_gcm_padrao():
    # Outro programa, com a mesma biblioteca e a mesma chave, lê o cifrado.
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    dados = _bytes_do_cifrado(_cifrar("motor ligado"))
    claro = AESGCM(bytes.fromhex(CHAVE_AES)).decrypt(dados[:12], dados[12:], None)
    assert claro == "motor ligado".encode()


def test_nonce_diferente_a_cada_cifrar():
    saidas = [_cifrar("igual") for _ in range(20)]
    nonces = {_bytes_do_cifrado(c)[:12] for c in saidas}
    assert len(set(saidas)) == 20 and len(nonces) == 20


def test_chave_errada_da_err_sem_detalhe():
    saida = run(f'let c = cripto.cifrar("segredo", "{CHAVE_AES}")\n'
                f'print(cripto.decifrar(c, cripto.gerar_chave()))')
    assert saida.startswith("Err(") and "chave está errada ou alguém mexeu" in saida
    assert "InvalidTag" not in saida and "segredo" not in saida


@pytest.mark.parametrize("posicao", [0, 11, 12, 15, -16, -1])   # nonce, cifra e tag
def test_cifrado_adulterado_da_err(posicao):
    dados = bytearray(_bytes_do_cifrado(_cifrar("frente devagar")))
    dados[posicao] ^= 0x01
    mexido = "aesgcm$" + base64.urlsafe_b64encode(bytes(dados)).decode().rstrip("=")
    saida = run(f'print(cripto.decifrar("{mexido}", "{CHAVE_AES}"))')
    assert saida.startswith("Err(") and "alguém mexeu" in saida


@pytest.mark.parametrize("cifrado", [
    "", "lixo", "aesgcm$", "aesgcm$!!!!", "aesgcm$AAAA", "AESGCM$" + "A" * 40,
    "aesgcm$" + "A" * 37,                       # tamanho impossível em base64
    "aesgcm$" + "A" * 40 + "=",                 # forma diferente da que cifrar escreve
])
def test_decifrar_formato_invalido_da_err(cifrado):
    saida = run(f'print(cripto.decifrar("{cifrado}", "{CHAVE_AES}"))')
    assert saida.startswith("Err(") and "não é um texto de cripto.cifrar" in saida


def test_decifrar_recusa_forma_nao_canonica_do_base64():
    # A última letra tem bits que sobram: trocar só eles dá os mesmos bytes,
    # mas não é o texto que cifrar escreveu, então é recusado.
    c = _cifrar("abcd")                         # 12 + 4 + 16 = 32 bytes: sobram 2 bits
    miolo = c.removeprefix("aesgcm$")
    alfabeto = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
    ultima = alfabeto[alfabeto.index(miolo[-1]) ^ 1]
    gemeo = "aesgcm$" + miolo[:-1] + ultima
    assert _bytes_do_cifrado(gemeo) == _bytes_do_cifrado(c)
    assert run(f'print(cripto.decifrar("{gemeo}", "{CHAVE_AES}"))').startswith("Err(")


@pytest.mark.parametrize("src, trecho", [
    ('cripto.cifrar("x", "curta")', "64 caracteres hexadecimais"),
    (f'cripto.cifrar("x", "{CHAVE}")', "64 caracteres hexadecimais"),
    ('cripto.cifrar("x", "' + "g" * 64 + '")', "não é hexadecimal"),
    ('cripto.cifrar("x", 42)', "'chave' precisa ser texto"),
    (f'cripto.cifrar(42, "{CHAVE_AES}")', "'texto' precisa ser texto"),
    (f'cripto.decifrar(null, "{CHAVE_AES}")', "'cifrado' precisa ser texto"),
    ('cripto.decifrar("aesgcm$AAAA", "curta")', "cripto.gerar_chave()"),
])
def test_cifrar_entradas_ruins_explicam(src, trecho):
    assert trecho in erro(src)


# ── par de chaves (Ed25519) ─────────────────────────────────────────────────

# RFC 8032, seção 7.1, TEST 1 (mensagem vazia)
RFC_PRIVADA = "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"
RFC_PUBLICA = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
RFC_ASSINATURA = ("e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
                  "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")


def test_ed25519_vetor_oficial_rfc8032():
    assert run(f'print(cripto.assinar_com_privada("", "{RFC_PRIVADA}"))') == RFC_ASSINATURA
    assert run(f'print(cripto.conferir_com_publica("", "{RFC_ASSINATURA}", "{RFC_PUBLICA}"))') == "true"


def test_gerar_par_tem_privada_e_publica_em_hex():
    saida = run('let par = cripto.gerar_par()\n'
                'print(type(par))\nprint(par.privada)\nprint(par.publica)').splitlines()
    tipo, privada, publica = saida
    assert tipo == "ParDeChaves"
    for chave in (privada, publica):
        assert len(chave) == 64 and int(chave, 16) >= 0
    assert privada != publica


def test_print_do_par_esconde_a_privada():
    saida = run('let par = cripto.gerar_par()\nprint(par)\nprint(par.privada)').splitlines()
    assert saida[1] not in saida[0] and "privada=escondida" in saida[0]


def _assinado(mensagem="firmware v2"):
    return (f'let par = cripto.gerar_par()\n'
            f'let sig = cripto.assinar_com_privada("{mensagem}", par.privada)\n')


def test_assinatura_valida_confere():
    assert run(_assinado() + 'print(cripto.conferir_com_publica("firmware v2", sig, par.publica))') == "true"


def test_assinatura_tem_128_hex_e_e_deterministica():
    saida = run(_assinado() + 'print(sig)\n'
                'print(sig == cripto.assinar_com_privada("firmware v2", par.privada))').splitlines()
    assert len(saida[0]) == 128 and int(saida[0], 16) >= 0 and saida[1] == "true"


def test_assinatura_de_outra_mensagem_da_false():
    assert run(_assinado() + 'print(cripto.conferir_com_publica("firmware v3", sig, par.publica))') == "false"


def test_publica_de_outro_par_da_false():
    assert run(_assinado() + 'print(cripto.conferir_com_publica("firmware v2", sig, '
                             'cripto.gerar_par().publica))') == "false"


@pytest.mark.parametrize("sig", [
    "", "zz", "não é assinatura", "0" * 127, "0" * 129, "0" * 128, "g" * 128,
    RFC_ASSINATURA[:-2] + "00", RFC_ASSINATURA.upper()[:-1] + "!",
])
def test_assinatura_malformada_da_false_sem_erro(sig):
    assert run(f'print(cripto.conferir_com_publica("", "{sig}", "{RFC_PUBLICA}"))') == "false"


def test_assinatura_em_maiusculas_confere():
    assert run(f'print(cripto.conferir_com_publica("", "{RFC_ASSINATURA.upper()}", '
               f'"{RFC_PUBLICA}"))') == "true"


@pytest.mark.parametrize("src, trecho", [
    (f'cripto.conferir_com_publica("x", "{RFC_ASSINATURA}", "curta")', "chave pública precisa ter 64"),
    (f'cripto.conferir_com_publica("x", "{RFC_ASSINATURA}", "{"z" * 64}")', "não é hexadecimal"),
    (f'cripto.conferir_com_publica("x", "{RFC_ASSINATURA}", 7)', "'chave pública' precisa ser texto"),
    (f'cripto.conferir_com_publica("x", 7, "{RFC_PUBLICA}")', "'assinatura' precisa ser texto"),
    (f'cripto.conferir_com_publica(7, "{RFC_ASSINATURA}", "{RFC_PUBLICA}")', "'mensagem' precisa ser texto"),
    ('cripto.assinar_com_privada("x", "curta")', "chave privada precisa ter 64"),
    ('cripto.assinar_com_privada("x", null)', "'chave privada' precisa ser texto"),
    (f'cripto.assinar_com_privada(1, "{RFC_PRIVADA}")', "'mensagem' precisa ser texto"),
])
def test_ed25519_entradas_ruins_explicam(src, trecho):
    assert trecho in erro(src)


def test_par_nao_tem_atributo_inventado():
    assert "'segredo' não existe em ParDeChaves" in erro('let par = cripto.gerar_par()\nprint(par.segredo)')


# ── sem a biblioteca cryptography ───────────────────────────────────────────

@pytest.fixture
def sem_cryptography(monkeypatch):
    for nome in [n for n in sys.modules if n == "cryptography" or n.startswith("cryptography.")]:
        monkeypatch.setitem(sys.modules, nome, None)
    monkeypatch.setitem(sys.modules, "cryptography", None)


@pytest.mark.parametrize("src", [
    f'cripto.cifrar("x", "{CHAVE_AES}")',
    f'cripto.decifrar("aesgcm$AAAA", "{CHAVE_AES}")',
    "cripto.gerar_par()",
    f'cripto.assinar_com_privada("x", "{RFC_PRIVADA}")',
    f'cripto.conferir_com_publica("x", "{RFC_ASSINATURA}", "{RFC_PUBLICA}")',
])
def test_sem_cryptography_explica_como_instalar(sem_cryptography, src):
    msg = erro(src)
    assert "python -m pip install cryptography" in msg
    assert "Traceback" not in msg and "ModuleNotFoundError" not in msg


def test_sem_cryptography_o_resto_funciona(sem_cryptography):
    assert run('print(cripto.hash("abc"))').startswith("ba7816bf")
    assert run(f'print(cripto.conferir_assinatura("a", cripto.assinar("a", "{CHAVE}"), "{CHAVE}"))') == "true"


def test_sem_cryptography_no_executavel_nao_manda_usar_pip(sem_cryptography, monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    msg = erro("cripto.gerar_par()")
    assert "pip" not in msg and "releases" in msg


def test_cryptography_so_carrega_quando_usa():
    # O topo do módulo não importa a cryptography (senão o módulo inteiro
    # quebraria numa instalação sem ela).
    topo = _codigo().split("def _erro")[0]
    assert "cryptography" not in topo.replace("'cryptography'", "").split('"""')[-1]


# ── exemplo do firmware ─────────────────────────────────────────────────────

def test_exemplo_firmware_assinado():
    src = open(os.path.join(RAIZ, "trilhas", "criptografia", "exemplos", "firmware-assinado.fj"),
               encoding="utf-8").read()
    out = io.StringIO()
    interp = Interpreter(output=FujiOutput(file=out))
    interp.run(Parser(Lexer(src).tokenize()).parse())
    linhas = out.getvalue().strip().splitlines()
    assert linhas[0] == "instalado: versão 2"
    assert linhas[1].startswith("recusado:  o firmware não bate com o hash")
    assert linhas[2].startswith("recusado:  assinatura não confere")
    assert linhas[3].startswith("recusado:  versão 1 não é mais nova que a 2")
    assert linhas[4] == "instalado: versão 3"
    assert interp.test_results and all(interp.test_results)


# ── prova de Merkle (1.1) ───────────────────────────────────────────────────

from fuji.stdlib import criptografia as _C


@pytest.mark.parametrize("n", range(1, 12))
def test_prova_merkle_confere_todo_item_de_toda_lista(n):
    itens = [f"item {i}" for i in range(n)]
    raiz = _C.raiz_merkle(itens)
    for i, item in enumerate(itens):
        prova = _C.prova_merkle(itens, i)
        assert _C.conferir_prova_merkle(item, prova, raiz)
        assert not _C.conferir_prova_merkle(item + "!", prova, raiz)
        outra = _C.raiz_merkle(itens + ["mais um"])
        assert not _C.conferir_prova_merkle(item, prova, outra)


def test_prova_merkle_tamanho_e_um_por_nivel():
    itens = [str(i) for i in range(8)]
    assert all(len(_C.prova_merkle(itens, i)) == 3 for i in range(8))
    assert _C.prova_merkle(["só"], 0) == []


def test_prova_merkle_adulterada_da_false():
    itens = ["a", "b", "c", "d", "e"]
    raiz = _C.raiz_merkle(itens)
    prova = _C.prova_merkle(itens, 2)
    trocada = [("d" if p[0] == "e" else "e") + p[1:] for p in prova]
    assert not _C.conferir_prova_merkle("c", trocada, raiz)
    mexida = list(prova)
    mexida[0] = mexida[0][:-1] + ("0" if mexida[0][-1] != "0" else "1")
    assert not _C.conferir_prova_merkle("c", mexida, raiz)
    for lixo in (["x:" + "0" * 64], [42], ["e:" + "0" * 63], ["E:" + "0" * 64]):
        assert not _C.conferir_prova_merkle("c", lixo, raiz)
    assert not _C.conferir_prova_merkle("c", prova * 30, raiz)    # comprida demais
    assert not _C.conferir_prova_merkle("c", prova, "não é hash")


def test_prova_merkle_item_de_outra_posicao_nao_passa():
    itens = ["a", "b", "c", "d"]
    raiz = _C.raiz_merkle(itens)
    assert not _C.conferir_prova_merkle("a", _C.prova_merkle(itens, 1), raiz)


def test_prova_merkle_pela_fuji():
    saida = run('let l = ["ana", "bruno", "caio"]\n'
                'let raiz = cripto.raiz_merkle(l)\n'
                'let p = cripto.prova_merkle(l, 1)\n'
                'print(len(p), cripto.conferir_prova_merkle("bruno", p, raiz), '
                'cripto.conferir_prova_merkle("caio", p, raiz))')
    assert saida == "2 true false"


@pytest.mark.parametrize("src, trecho", [
    ('cripto.prova_merkle([], 0)', "pelo menos um texto"),
    ('cripto.prova_merkle(["a"], 1)', "fora da lista"),
    ('cripto.prova_merkle(["a"], -1)', "fora da lista"),
    ('cripto.prova_merkle(["a"], 0.5)', "número inteiro"),
    ('cripto.prova_merkle(["a"], true)', "número inteiro"),
    ('cripto.prova_merkle(["a", 3], 0)', "precisa ser texto"),
    ('cripto.conferir_prova_merkle("a", "e:00", "r")', "precisa ser uma lista"),
])
def test_prova_merkle_erros_explicam(src, trecho):
    assert trecho in erro(src)


# ── cifrar com senha (1.1) ──────────────────────────────────────────────────

SENHA = "cavalo bateria grampo"


@pytest.fixture(scope="module")
def guardado():
    return _C.cifrar_com_senha("a chave privada", SENHA)


def test_cifrar_com_senha_ida_e_volta(guardado):
    assert guardado.startswith("scrypt$17$8$1$")
    r = _C.decifrar_com_senha(guardado, SENHA)
    assert type(r).__name__ == "FujiOk" and r.value == "a chave privada"


def test_cifrar_com_senha_usa_scrypt_e_aes_gcm_padrao(guardado):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    cab, corpo = guardado.rsplit("$", 1)
    sal = _C._de_b64(cab.split("$")[4])
    dados = _C._de_b64(corpo)
    k = hashlib.scrypt(SENHA.encode(), salt=sal, n=2 ** 17, r=8, p=1, maxmem=256 * 2 ** 20, dklen=32)
    assert AESGCM(k).decrypt(dados[:12], dados[12:], cab.encode()) == b"a chave privada"


def test_senha_errada_da_err(guardado):
    r = _C.decifrar_com_senha(guardado, SENHA + "x")
    assert type(r).__name__ == "FujiErr" and "senha está errada" in r.value


def test_qualquer_letra_mexida_da_err(guardado):
    cab, corpo = guardado.rsplit("$", 1)
    meio = len(corpo) // 2
    mexido = cab + "$" + corpo[:meio] + ("A" if corpo[meio] != "A" else "B") + corpo[meio + 1:]
    assert type(_C.decifrar_com_senha(mexido, SENHA)).__name__ == "FujiErr"
    # custo trocado no cabeçalho: a chave muda e o selo do GCM também cobre o cabeçalho
    assert type(_C.decifrar_com_senha(guardado.replace("$17$", "$16$", 1), SENHA)).__name__ == "FujiErr"


@pytest.mark.parametrize("texto", [
    "aesgcm$abc", "scrypt$17$8$1$curto$abc", "", "scrypt$30$8$1$" + "A" * 22 + "$" + "A" * 40,
    "scrypt$17$99$1$" + "A" * 22 + "$" + "A" * 40,
])
def test_texto_que_nao_veio_de_cifrar_com_senha_da_err_rapido(texto):
    assert type(_C.decifrar_com_senha(texto, SENHA)).__name__ == "FujiErr"


def test_cifrar_com_senha_muda_a_cada_vez():
    assert _C.cifrar_com_senha("x", SENHA) != _C.cifrar_com_senha("x", SENHA)


def test_senha_curta_da_erro():
    assert "pelo menos 8" in erro('cripto.cifrar_com_senha("x", "1234")')


def test_cifrar_com_senha_pela_fuji():
    saida = run(f'let g = cripto.cifrar_com_senha("ola", "{SENHA}")\n'
                f'print(cripto.decifrar_com_senha(g, "{SENHA}"), '
                f'type(cripto.decifrar_com_senha(g, "outra senha qualquer")))')
    assert saida == 'Ok("ola") Err'


# ── exemplo do livro de contribuições (1.1) ─────────────────────────────────

def test_exemplo_livro_de_contribuicoes():
    src = open(os.path.join(RAIZ, "trilhas", "criptografia", "exemplos", "livro-de-contribuicoes.fj"),
               encoding="utf-8").read()
    out = io.StringIO()
    interp = Interpreter(output=FujiOutput(file=out))
    interp.run(Parser(Lexer(src).tokenize()).parse())
    linhas = [l for l in out.getvalue().strip().splitlines() if not l.strip().startswith("teste ")]
    assert linhas == [
        "livro original: OK, 3 entradas",
        "trabalho trocado: RECUSADO, entrada 2: assinatura não confere com a chave do autor",
        "no nome da Ana: RECUSADO, entrada 2: assinatura não confere com a chave do autor",
        "entrada do meio apagada: RECUSADO, entrada 2: número fora de ordem (veio 3)",
        "mesma contribuição de novo: RECUSADO, entrada 4: essa contribuição desse autor já foi contada",
        "última cortada, sem fechamento: OK, 2 entradas",
        "última cortada, com fechamento: RECUSADO, o livro não bate com o fechamento "
        "(3 entradas): cortaram ou mudaram algo",
        "cofre com senha errada abre? false",
        "prova do Bruno: 2 hashes, confere? true",
        "mesma prova com a entrada trocada confere? false",
    ]
    assert len(interp.test_results) == 7 and all(interp.test_results)
