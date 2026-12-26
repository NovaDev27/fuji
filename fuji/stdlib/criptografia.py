"""
fuji/stdlib/criptografia.py — Criptografia para engenharia (objetivo: tecnologia)

Peças que todo sistema conectado precisa: conferir se um arquivo (um
firmware, por exemplo) não foi alterado, garantir que um comando veio de
quem tem a chave, guardar senha do jeito certo e gerar segredo aleatório.

Uso no Fuji:
    import fuji.criptografia as cripto

    cripto.hash("texto")                       // SHA-256 em hexadecimal
    cripto.hash_arquivo("firmware.bin")        // SHA-256 do arquivo

    let chave = cripto.gerar_chave()           // 64 caracteres hex, aleatórios
    let sig = cripto.assinar("frente", chave)  // HMAC-SHA256
    cripto.conferir_assinatura("frente", sig, chave)   // true

    let guardada = cripto.guardar_senha("minha senha")
    cripto.conferir_senha("minha senha", guardada)     // true

    cripto.token()                             // segredo aleatório curto
    cripto.iguais(a, b)                        // compara sem vazar tempo
    let raiz = cripto.raiz_merkle(["a", "b", "c"])     // uma impressão de vários itens
    let p = cripto.prova_merkle(["a", "b", "c"], 1)        // prova de que "b" está lá
    cripto.conferir_prova_merkle("b", p, raiz)             // true, sem a lista

    let cifrado = cripto.cifrar("senha do wi-fi", chave)   // AES-256-GCM
    cripto.decifrar(cifrado, chave)                        // Ok("senha do wi-fi")
    let guardado = cripto.cifrar_com_senha(par.privada, "frase que eu lembro")  // scrypt
    cripto.decifrar_com_senha(guardado, "frase que eu lembro")          // Ok(privada)

    let par = cripto.gerar_par()                           // Ed25519
    let s = cripto.assinar_com_privada("firmware v2", par.privada)
    cripto.conferir_com_publica("firmware v2", s, par.publica)   // true

Regras de projeto:
  - Só algoritmos padrão e bibliotecas auditadas (hashlib, hmac, secrets do
    próprio Python; AES-GCM e Ed25519 vêm da biblioteca 'cryptography').
    Nada de cifra inventada: criptografia feita em casa é o jeito mais
    garantido de ter uma falha.
  - A 'cryptography' só é carregada quando cifrar ou o par de chaves é usado.
    Sem ela, o resto do módulo funciona e essas funções explicam como instalar.
  - MD5 e SHA-1 não são oferecidos de propósito: estão quebrados.
  - Toda comparação de segredo usa comparação de tempo constante.
  - Hash e assinatura NÃO escondem a mensagem: quem intercepta lê tudo. Elas
    provam que ninguém mexeu nela e quem mandou. Pra esconder, use cifrar.
  - Decifrar e conferir não contam POR QUE falhou (chave errada ou texto
    adulterado): esse detalhe só ajudaria quem está atacando.
"""

import base64 as _base64
import binascii as _binascii
import hashlib as _hashlib
import hmac as _hmac
import os as _os
import re as _re
import secrets as _secrets
import sys as _sys
from types import SimpleNamespace as _SimpleNamespace
from ..idiomas import t as _t
from ..idiomas.nomes import apelidar as _apelidar

_ITERACOES_SENHA = 600_000      # PBKDF2-SHA256, recomendação da OWASP (2023)
_TAMANHO_MIN_CHAVE = 16
_TETO_ITERACOES = 2_000_000      # texto guardado adulterado não trava o programa
_FORMATO_GUARDADA = _re.compile(r"pbkdf2_sha256\$([0-9]{1,7})\$([0-9a-f]{16,64})\$([0-9a-f]{64})")
_PREFIXO_CIFRADO = "aesgcm$"     # formato: aesgcm$ + base64url(nonce + cifra + tag)
_TAMANHO_NONCE = 12             # bytes, o padrão do GCM
_TAMANHO_TAG = 16               # bytes
_HEX_64 = _re.compile(r"[0-9a-fA-F]{64}")
_HEX_128 = _re.compile(r"[0-9a-fA-F]{128}")
_BASE64_URL = _re.compile(r"[A-Za-z0-9_-]+")


def _erro(*linhas):
    corpo = "\n".join(f"║  {l}" for l in linhas)
    return RuntimeError(
        _t("\n"
           "╔══ ERRO FUJI — Criptografia ═══════════════\n"
           "{0}\n"
           "╚═══════════════════════════════════════════", corpo)
    )


def _texto(valor, nome, exemplo):
    if isinstance(valor, str):
        return valor
    raise _erro(_t("'{0}' precisa ser texto, mas veio {1}.", nome, _descrever(valor)),
                _t("Exemplo: {0}", exemplo))


def _descrever(valor):
    if valor is None or type(valor).__name__ == "FujiNull":
        return "null"
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, (int, float)):
        return _t("o número {0}", valor)
    from fuji.interpreter import nome_do_tipo
    return _t("um valor do tipo {0}", nome_do_tipo(valor))


def _chave(chave):
    chave = _texto(chave, _t("chave"), _t("cripto.assinar(mensagem, cripto.gerar_chave())"))
    if len(chave) < _TAMANHO_MIN_CHAVE:
        raise _erro(_t("A chave tem só {0} caracteres: é fácil de adivinhar.", len(chave)),
                    _t("Use pelo menos {0}. O melhor é cripto.gerar_chave().", _TAMANHO_MIN_CHAVE))
    return chave.encode("utf-8")


# ── Hash ─────────────────────────────────────────────────────────────────────

def hash(texto):
    """SHA-256 do texto, em hexadecimal (64 caracteres)."""
    t = _texto(texto, _t("texto"), _t('cripto.hash("abc")  // para número: cripto.hash(str(42))'))
    return _hashlib.sha256(t.encode("utf-8")).hexdigest()


def normalizar(texto):
    """O texto em Unicode NFC: o mesmo nome sempre com os mesmos bytes.

    "José" pode vir com o é num caractere só ou com e + acento separado; os
    dois parecem iguais mas dão hashes diferentes. Normalize antes de tirar
    hash, assinar ou comparar nome.
    """
    import unicodedata
    t = _texto(texto, _t("texto"), _t('cripto.normalizar("José")'))
    return unicodedata.normalize("NFC", t)


def hash_arquivo(caminho):
    """SHA-256 do conteúdo de um arquivo, lido em pedaços (serve pra arquivo grande)."""
    c = _texto(caminho, _t("caminho"), _t('cripto.hash_arquivo("firmware.bin")'))
    if _os.path.isdir(c):
        raise _erro(_t("{0} é uma pasta, não um arquivo.", c),
                    _t("O hash é de um arquivo só. Para uma pasta, faça o hash de cada arquivo."))
    if not _os.path.isfile(c):
        raise _erro(_t("Arquivo não encontrado: {0}", c),
                    _t("Confira o caminho. Caminho relativo começa na pasta onde você rodou o fuji."))
    h = _hashlib.sha256()
    try:
        with open(c, "rb") as f:
            for pedaco in iter(lambda: f.read(1 << 16), b""):
                h.update(pedaco)
    except FileNotFoundError:                # sumiu entre a checagem e a leitura
        raise _erro(_t("Arquivo não encontrado: {0}", c),
                    _t("Ele existia agora há pouco: confira se outro programa não o apagou ou moveu.")) from None
    except PermissionError:
        raise _erro(_t("Sem permissão para ler {0}.", c),
                    _t("O arquivo existe, mas o sistema não deixa este programa ler. Confira as "
                       "permissões ou se outro programa está com ele aberto.")) from None
    except OSError:                          # o texto do sistema vem em inglês: não mostramos
        raise _erro(_t("O sistema não deixou ler {0}.", c),
                    _t("Confira se o arquivo não está num disco, pendrive ou pasta de rede que caiu.")) from None
    return h.hexdigest()


def iguais(a, b):
    """Compara dois textos em tempo constante (não vaza quanto deles bate)."""
    a = _texto(a, "a", _t("cripto.iguais(hash_recebido, hash_esperado)"))
    b = _texto(b, "b", _t("cripto.iguais(hash_recebido, hash_esperado)"))
    return _hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


# ── Assinatura (HMAC) ────────────────────────────────────────────────────────

def assinar(mensagem, chave):
    """HMAC-SHA256: prova que a mensagem veio de quem tem a chave e não mudou."""
    m = _texto(mensagem, _t("mensagem"), _t('cripto.assinar("frente", chave)'))
    return _hmac.new(_chave(chave), m.encode("utf-8"), _hashlib.sha256).hexdigest()


def conferir_assinatura(mensagem, assinatura, chave):
    m = _texto(mensagem, _t("mensagem"), _t("cripto.conferir_assinatura(mensagem, assinatura, chave)"))
    s = _texto(assinatura, _t("assinatura"), _t("cripto.conferir_assinatura(mensagem, assinatura, chave)"))
    esperada = _hmac.new(_chave(chave), m.encode("utf-8"), _hashlib.sha256).hexdigest()
    return _hmac.compare_digest(esperada.encode("ascii"), s.encode("utf-8"))


# ── Segredos aleatórios ──────────────────────────────────────────────────────

def gerar_chave():
    """256 bits aleatórios do sistema operacional, em hexadecimal."""
    return _secrets.token_hex(32)


def token(tamanho=16):
    """Segredo aleatório em hexadecimal; tamanho em bytes (8 a 64)."""
    if not isinstance(tamanho, int) or isinstance(tamanho, bool) or not 8 <= tamanho <= 64:
        raise _erro(_t("O tamanho do token vai de 8 a 64 bytes, mas veio {0}.", _descrever(tamanho)),
                    _t("Exemplo: cripto.token(16)  // 32 caracteres"))
    return _secrets.token_hex(tamanho)


# ── Senhas ───────────────────────────────────────────────────────────────────

def guardar_senha(senha):
    """Transforma a senha em algo que dá pra guardar (PBKDF2-SHA256 com sal).

    Nunca guarde a senha em si, nem o hash simples dela: com o hash simples,
    um atacante testa bilhões de senhas por segundo. O PBKDF2 com sal e muitas
    iterações deixa cada tentativa lenta e impede usar tabela pronta.
    """
    s = _texto(senha, _t("senha"), _t('cripto.guardar_senha("minha senha")'))
    if not s:
        raise _erro(_t("Senha vazia não dá pra guardar."))
    sal = _secrets.token_hex(16)
    h = _hashlib.pbkdf2_hmac("sha256", s.encode("utf-8"), sal.encode("ascii"), _ITERACOES_SENHA)
    return f"pbkdf2_sha256${_ITERACOES_SENHA}${sal}${h.hex()}"


def conferir_senha(senha, guardada):
    s = _texto(senha, _t("senha"), _t("cripto.conferir_senha(senha_digitada, guardada)"))
    g = _texto(guardada, _t("guardada"), _t("cripto.conferir_senha(senha_digitada, guardada)"))
    formato = _FORMATO_GUARDADA.fullmatch(g)
    if not formato:
        raise _erro(_t("Esse texto não foi gerado por cripto.guardar_senha (ou foi alterado)."),
                    _t("Guarde o resultado de guardar_senha e passe ele aqui inteiro."))
    iteracoes, sal, esperado = formato.groups()
    if not 1 <= int(iteracoes) <= _TETO_ITERACOES:
        raise _erro(_t("O texto guardado pede {0} iterações, fora do aceitável (de 1 a {1}).",
                       int(iteracoes), _TETO_ITERACOES),
                    _t("Ou ele foi alterado, ou não veio de cripto.guardar_senha."))
    h = _hashlib.pbkdf2_hmac("sha256", s.encode("utf-8"), sal.encode("ascii"), int(iteracoes))
    return _hmac.compare_digest(h.hex().encode("ascii"), esperado.encode("ascii"))


# ── Merkle ───────────────────────────────────────────────────────────────────

def _h(prefixo, dados):
    return _hashlib.sha256(prefixo + dados).hexdigest()


def raiz_merkle(itens):
    """Uma impressão (hash) que representa uma lista inteira de itens.

    Mudou qualquer item, a ordem ou a quantidade, a raiz muda. Serve pra
    conferir uma pasta de arquivos de uma vez (guarde o hash de cada arquivo
    na lista). Folha e nó levam prefixos diferentes, e um item sem par sobe
    sozinho em vez de ser repetido, então ["a","b","c"] e ["a","b","c","c"]
    dão raízes diferentes.
    """
    if not isinstance(itens, list) or not itens:
        raise _erro(_t("raiz_merkle recebe uma lista com pelo menos um texto."),
                    _t('Exemplo: cripto.raiz_merkle(["a", "b", "c"])'))
    nivel = [_h(b"\x00", _texto(i, _t("item"), _t('cripto.raiz_merkle(["a", "b"])')).encode("utf-8"))
             for i in itens]
    while len(nivel) > 1:
        proximo = []
        for i in range(0, len(nivel) - 1, 2):
            proximo.append(_h(b"\x01", (nivel[i] + nivel[i + 1]).encode("ascii")))
        if len(nivel) % 2:
            proximo.append(nivel[-1])
        nivel = proximo
    return nivel[0]


_PASSO_PROVA = _re.compile(r"[ed]:[0-9a-f]{64}")
_TETO_PASSOS_PROVA = 64          # 64 níveis = 2^64 itens; mais que isso é lixo


def prova_merkle(itens, indice):
    """A prova de que itens[indice] está na raiz, sem precisar da lista toda.

    É a lista dos hashes "irmãos" no caminho da folha até a raiz, cada um com
    o lado em que fica: "e:<hash>" (à esquerda) ou "d:<hash>" (à direita).
    Quem tem só a raiz, o item e a prova confere com conferir_prova_merkle.
    Mesmas regras da raiz_merkle: item sem par sobe sozinho, sem passo.
    """
    ex = _t("cripto.prova_merkle(lista, 0)")
    if not isinstance(itens, list) or not itens:
        raise _erro(_t("prova_merkle recebe uma lista com pelo menos um texto."),
                    _t("Exemplo: {0}", ex))
    if not isinstance(indice, int) or isinstance(indice, bool):
        raise _erro(_t("O índice precisa ser um número inteiro, mas veio {0}.", _descrever(indice)),
                    _t("Exemplo: {0}  // o primeiro item é o 0", ex))
    if not 0 <= indice < len(itens):
        raise _erro(_t("O índice {0} está fora da lista, que tem {1} itens.", indice, len(itens)),
                    _t("Vai de 0 a {0}.", len(itens) - 1))
    nivel = [_h(b"\x00", _texto(i, _t("item"), ex).encode("utf-8")) for i in itens]
    i = indice
    prova = []
    while len(nivel) > 1:
        if i % 2:
            prova.append("e:" + nivel[i - 1])
        elif i + 1 < len(nivel):
            prova.append("d:" + nivel[i + 1])
        proximo = []
        for j in range(0, len(nivel) - 1, 2):
            proximo.append(_h(b"\x01", (nivel[j] + nivel[j + 1]).encode("ascii")))
        if len(nivel) % 2:
            proximo.append(nivel[-1])
        nivel = proximo
        i //= 2
    return prova


def conferir_prova_merkle(item, prova, raiz):
    """true se o item, com essa prova, chega exatamente nessa raiz.

    Prova estragada (passo com formato errado, comprida demais) dá false,
    igual a uma prova falsa. Ela prova que o item ESTÁ na lista, não em que
    posição nem quantos itens a lista tem.
    """
    ex = _t("cripto.conferir_prova_merkle(item, prova, raiz)")
    t = _texto(item, _t("item"), ex)
    r = _texto(raiz, _t("raiz"), ex)
    if not isinstance(prova, list):
        raise _erro(_t("A prova precisa ser uma lista, mas veio {0}.", _descrever(prova)),
                    _t("Use a lista que saiu de cripto.prova_merkle(itens, indice)."))
    if len(prova) > _TETO_PASSOS_PROVA:
        return False
    h = _h(b"\x00", t.encode("utf-8"))
    for passo in prova:
        if not isinstance(passo, str) or not _PASSO_PROVA.fullmatch(passo):
            return False
        irmao = passo[2:]
        par = irmao + h if passo[0] == "e" else h + irmao
        h = _h(b"\x01", par.encode("ascii"))
    return _hmac.compare_digest(h.encode("ascii"), r.encode("utf-8"))


# ── Biblioteca auditada (cryptography), carregada só quando precisa ─────────

def _cryptography():
    """Carrega a biblioteca 'cryptography' na hora do uso.

    Fica aqui dentro (e não no topo do arquivo) pra hash, HMAC, senha e
    Merkle continuarem funcionando numa instalação que não tem ela.
    """
    try:
        from cryptography.exceptions import InvalidSignature, InvalidTag
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric.ed25519 import (
            Ed25519PrivateKey, Ed25519PublicKey)
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    except ImportError:
        if getattr(_sys, "frozen", False):
            raise _erro(_t("Este fuji.exe foi montado sem a biblioteca 'cryptography',"),
                        _t("que a Fuji usa pra cifrar e pra assinar com par de chaves."),
                        _t("Baixe a versão mais nova em https://github.com/NovaDev27/fuji/releases")) from None
        raise _erro(_t("Pra cifrar e assinar com par de chaves, a Fuji usa a biblioteca"),
                    _t("auditada 'cryptography', que não está instalada neste Python."),
                    _t("Instale com:  python -m pip install cryptography"),
                    _t("(hash, assinar com chave, senha e Merkle funcionam sem ela)")) from None
    return _SimpleNamespace(AESGCM=AESGCM, InvalidTag=InvalidTag,
                            InvalidSignature=InvalidSignature, serialization=serialization,
                            Scrypt=Scrypt,
                            Ed25519PrivateKey=Ed25519PrivateKey,
                            Ed25519PublicKey=Ed25519PublicKey)


def _hex_de_32_bytes(valor, nome, exemplo, de_onde):
    """Texto com exatamente 64 caracteres hexadecimais -> 32 bytes."""
    v = _texto(valor, nome, exemplo)
    if not _HEX_64.fullmatch(v):
        raise _erro(_t("A {0} precisa ter 64 caracteres hexadecimais (0-9 e a-f),", nome),
                    _t("mas veio um texto de {0} caracteres", len(v))
                    + ("." if len(v) != 64 else _t(" com algum caractere que não é hexadecimal.")),
                    _t("O certo é usar a que sai de {0}.", de_onde))
    return bytes.fromhex(v)


def _ok(valor):
    from fuji.interpreter import FujiOk
    return FujiOk(valor)


def _err(motivo):
    from fuji.interpreter import FujiErr
    return FujiErr(motivo)


# ── Cifrar (AES-256-GCM) ─────────────────────────────────────────────────────

def cifrar(texto, chave):
    """Esconde o texto com AES-256-GCM. Só quem tem a chave consegue ler.

    Sai um texto "aesgcm$..." que dá pra guardar ou mandar pelo rádio. Cada
    chamada sorteia um nonce novo (12 bytes), então cifrar a mesma coisa duas
    vezes dá resultados diferentes e quem escuta não sabe que é repetida. O
    GCM também põe um selo (tag): se alguém mexer no cifrado, decifrar recusa.
    """
    t = _texto(texto, _t("texto"), _t('cripto.cifrar("senha do wi-fi", chave)'))
    c = _cryptography()
    k = _hex_de_32_bytes(chave, _t("chave"), _t("cripto.cifrar(texto, cripto.gerar_chave())"),
                         _t("cripto.gerar_chave()"))
    nonce = _secrets.token_bytes(_TAMANHO_NONCE)
    corpo = c.AESGCM(k).encrypt(nonce, t.encode("utf-8"), None)
    return _PREFIXO_CIFRADO + _base64.urlsafe_b64encode(nonce + corpo).decode("ascii").rstrip("=")


def decifrar(cifrado, chave):
    """Ok(texto) se a chave é a certa e ninguém mexeu; senão Err(motivo)."""
    s = _texto(cifrado, _t("cifrado"), _t("cripto.decifrar(cifrado, chave)"))
    c = _cryptography()
    k = _hex_de_32_bytes(chave, _t("chave"), _t("cripto.decifrar(cifrado, chave)"),
                         _t("cripto.gerar_chave()"))
    formato_ruim = _err(_t("Isso não é um texto de cripto.cifrar (falta o começo 'aesgcm$', ou foi "
                           "cortado no meio)."))
    if not s.startswith(_PREFIXO_CIFRADO):
        return formato_ruim
    miolo = s[len(_PREFIXO_CIFRADO):]
    if not _BASE64_URL.fullmatch(miolo):
        return formato_ruim
    try:
        dados = _base64.urlsafe_b64decode(miolo + "=" * (-len(miolo) % 4))
    except (ValueError, _binascii.Error):
        return formato_ruim
    # Só aceita a forma exata que cifrar escreve: a última letra do base64 tem
    # bits que sobram, e sem esta conferência dois textos diferentes dariam os
    # mesmos bytes.
    if _base64.urlsafe_b64encode(dados).decode("ascii").rstrip("=") != miolo:
        return formato_ruim
    if len(dados) < _TAMANHO_NONCE + _TAMANHO_TAG:
        return formato_ruim
    try:
        claro = c.AESGCM(k).decrypt(dados[:_TAMANHO_NONCE], dados[_TAMANHO_NONCE:], None)
        return _ok(claro.decode("utf-8"))
    except (c.InvalidTag, UnicodeDecodeError):
        # Não dizemos qual dos dois: contar ajudaria quem está atacando.
        return _err(_t("Não deu pra decifrar: a chave está errada ou alguém mexeu no texto cifrado."))


# ── Cifrar com senha (scrypt + AES-256-GCM) ─────────────────────────────────

_PREFIXO_SENHA = "scrypt"
_SCRYPT_LOG_N, _SCRYPT_R, _SCRYPT_P = 17, 8, 1    # OWASP: N=2^17, r=8, p=1 (128 MiB)
_SCRYPT_TETO_LOG_N = 18                            # texto adulterado não come a memória toda
_SENHA_MIN = 8
_FORMATO_SENHA = _re.compile(r"scrypt\$([0-9]{1,2})\$([0-9]{1,2})\$([0-9])\$([A-Za-z0-9_-]{22})\$([A-Za-z0-9_-]+)")


def _b64(dados):
    return _base64.urlsafe_b64encode(dados).decode("ascii").rstrip("=")


def _de_b64(texto):
    """bytes, ou None se o texto não é a forma exata que _b64 escreve."""
    try:
        dados = _base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))
    except (ValueError, _binascii.Error):
        return None
    return dados if _b64(dados) == texto else None


def _chave_da_senha(c, senha, sal, log_n, r, p):
    return c.Scrypt(salt=sal, length=32, n=2 ** log_n, r=r, p=p).derive(senha.encode("utf-8"))


def cifrar_com_senha(texto, senha):
    """Esconde o texto com uma senha que uma pessoa consegue lembrar.

    A senha vira uma chave AES-256 pelo scrypt (com sal sorteado e custo alto
    de memória, pra adivinhar senha ficar caro), e o texto é cifrado com
    AES-256-GCM. Serve pra guardar a chave privada de um par num arquivo.
    Sai um texto "scrypt$..." que leva junto o sal e o custo usados.
    """
    ex = _t('cripto.cifrar_com_senha(par.privada, "uma senha comprida")')
    t = _texto(texto, _t("texto"), ex)
    s = _texto(senha, _t("senha"), ex)
    if len(s) < _SENHA_MIN:
        raise _erro(_t("A senha tem só {0} caracteres: é fácil de adivinhar.", len(s)),
                    _t("Use pelo menos {0}. Uma frase inteira é melhor ainda.", _SENHA_MIN))
    c = _cryptography()
    sal = _secrets.token_bytes(16)
    cabeca = f"{_PREFIXO_SENHA}${_SCRYPT_LOG_N}${_SCRYPT_R}${_SCRYPT_P}${_b64(sal)}"
    k = _chave_da_senha(c, s, sal, _SCRYPT_LOG_N, _SCRYPT_R, _SCRYPT_P)
    nonce = _secrets.token_bytes(_TAMANHO_NONCE)
    corpo = c.AESGCM(k).encrypt(nonce, t.encode("utf-8"), cabeca.encode("ascii"))
    return cabeca + "$" + _b64(nonce + corpo)


def decifrar_com_senha(cifrado, senha):
    """Ok(texto) se a senha é a certa e ninguém mexeu; senão Err(motivo)."""
    ex = _t("cripto.decifrar_com_senha(cifrado, senha)")
    t = _texto(cifrado, _t("cifrado"), ex)
    s = _texto(senha, _t("senha"), ex)
    c = _cryptography()
    formato = _FORMATO_SENHA.fullmatch(t)
    formato_ruim = _err(_t("Isso não é um texto de cripto.cifrar_com_senha (falta o começo "
                           "'scrypt$', ou foi cortado no meio)."))
    if not formato:
        return formato_ruim
    log_n, r, p = (int(x) for x in formato.group(1, 2, 3))
    if not (10 <= log_n <= _SCRYPT_TETO_LOG_N and 1 <= r <= 16 and 1 <= p <= 4):
        return _err(_t("O texto pede um custo de scrypt fora do aceitável: ou foi alterado, ou não "
                       "veio de cripto.cifrar_com_senha."))
    sal = _de_b64(formato.group(4))
    dados = _de_b64(formato.group(5))
    if sal is None or len(sal) != 16 or dados is None or len(dados) < _TAMANHO_NONCE + _TAMANHO_TAG:
        return formato_ruim
    cabeca = t[:t.rindex("$")]
    k = _chave_da_senha(c, s, sal, log_n, r, p)
    try:
        claro = c.AESGCM(k).decrypt(dados[:_TAMANHO_NONCE], dados[_TAMANHO_NONCE:],
                                    cabeca.encode("ascii"))
        return _ok(claro.decode("utf-8"))
    except (c.InvalidTag, UnicodeDecodeError):
        return _err(_t("Não deu pra decifrar: a senha está errada ou alguém mexeu no texto cifrado."))


# ── Par de chaves (Ed25519) ──────────────────────────────────────────────────

class ParDeChaves:
    """Chave privada (assina, fica guardada) e pública (confere, pode espalhar)."""

    __slots__ = ("privada", "publica")

    def __init__(self, privada, publica):
        self.privada = privada
        self.publica = publica

    def __str__(self):
        # print(par) não mostra a privada: segredo não vai parar em log por acidente.
        return _t("ParDeChaves(publica={0}, privada=escondida)", self.publica)

    __repr__ = __str__


def gerar_par():
    """Um par Ed25519 novo: par.privada e par.publica, 64 caracteres hex cada."""
    c = _cryptography()
    priv = c.Ed25519PrivateKey.generate()
    bruto = c.serialization.Encoding.Raw
    privada = priv.private_bytes(bruto, c.serialization.PrivateFormat.Raw,
                                 c.serialization.NoEncryption()).hex()
    publica = priv.public_key().public_bytes(bruto, c.serialization.PublicFormat.Raw).hex()
    return ParDeChaves(privada, publica)


def assinar_com_privada(mensagem, privada):
    """Assinatura Ed25519 (128 caracteres hex). Só quem tem a privada consegue fazer."""
    m = _texto(mensagem, _t("mensagem"), _t("cripto.assinar_com_privada(mensagem, par.privada)"))
    c = _cryptography()
    k = _hex_de_32_bytes(privada, _t("chave privada"),
                         _t("cripto.assinar_com_privada(mensagem, par.privada)"),
                         _t("cripto.gerar_par() (o .privada)"))
    return c.Ed25519PrivateKey.from_private_bytes(k).sign(m.encode("utf-8")).hex()


def conferir_com_publica(mensagem, assinatura, publica):
    """true se a assinatura é dessa mensagem e foi feita com a privada do par.

    Assinatura estragada (tamanho errado, letra que não é hex) dá false, igual
    a uma assinatura falsa: pra quem confere, as duas coisas são "não aceite".
    """
    ex = _t("cripto.conferir_com_publica(mensagem, assinatura, par.publica)")
    m = _texto(mensagem, _t("mensagem"), ex)
    s = _texto(assinatura, _t("assinatura"), ex)
    c = _cryptography()
    k = _hex_de_32_bytes(publica, _t("chave pública"), ex, _t("cripto.gerar_par() (o .publica)"))
    try:
        chave = c.Ed25519PublicKey.from_public_bytes(k)
    except ValueError:
        raise _erro(_t("Essa chave pública tem o tamanho certo, mas não é uma chave Ed25519 válida."),
                    _t("Use o .publica que saiu de cripto.gerar_par().")) from None
    if not _HEX_128.fullmatch(s):
        return False
    try:
        chave.verify(bytes.fromhex(s), m.encode("utf-8"))
        return True
    except c.InvalidSignature:
        return False


MODULE = {
    "hash": hash,
    "hash_arquivo": hash_arquivo,
    "normalizar": normalizar,
    "iguais": iguais,
    "assinar": assinar,
    "conferir_assinatura": conferir_assinatura,
    "gerar_chave": gerar_chave,
    "token": token,
    "guardar_senha": guardar_senha,
    "conferir_senha": conferir_senha,
    "raiz_merkle": raiz_merkle,
    "prova_merkle": prova_merkle,
    "conferir_prova_merkle": conferir_prova_merkle,
    "cifrar": cifrar,
    "decifrar": decifrar,
    "cifrar_com_senha": cifrar_com_senha,
    "decifrar_com_senha": decifrar_com_senha,
    "gerar_par": gerar_par,
    "assinar_com_privada": assinar_com_privada,
    "conferir_com_publica": conferir_com_publica,
}

_apelidar(globals())          # os nomes em inglês (fuji/idiomas/nomes.py)
