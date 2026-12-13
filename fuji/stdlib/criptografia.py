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
    cripto.raiz_merkle(["a", "b", "c"])        // uma impressão de vários itens

Regras de projeto:
  - Só algoritmos padrão e bibliotecas auditadas (hashlib, hmac, secrets do
    próprio Python). Nada de cifra inventada: criptografia feita em casa é o
    jeito mais garantido de ter uma falha.
  - MD5 e SHA-1 não são oferecidos de propósito: estão quebrados.
  - Toda comparação de segredo usa comparação de tempo constante.
  - Hash e assinatura NÃO escondem a mensagem: quem intercepta lê tudo. Elas
    provam que ninguém mexeu nela e quem mandou. Esconder (cifrar) ainda não
    tem: vai entrar usando uma biblioteca auditada, não código próprio.
"""

import hashlib as _hashlib
import hmac as _hmac
import os as _os
import re as _re
import secrets as _secrets

_ITERACOES_SENHA = 600_000      # PBKDF2-SHA256, recomendação da OWASP (2023)
_TAMANHO_MIN_CHAVE = 16
_TETO_ITERACOES = 2_000_000      # texto guardado adulterado não trava o programa
_FORMATO_GUARDADA = _re.compile(r"pbkdf2_sha256\$([0-9]{1,7})\$([0-9a-f]{16,64})\$([0-9a-f]{64})")


def _erro(*linhas):
    corpo = "\n".join(f"║  {l}" for l in linhas)
    return RuntimeError(
        "\n╔══ ERRO FUJI — Criptografia ═══════════════\n"
        f"{corpo}\n"
        "╚═══════════════════════════════════════════"
    )


def _texto(valor, nome, exemplo):
    if isinstance(valor, str):
        return valor
    raise _erro(f"'{nome}' precisa ser texto, mas veio {_descrever(valor)}.",
                f"Exemplo: {exemplo}")


def _descrever(valor):
    if valor is None or type(valor).__name__ == "FujiNull":
        return "null"
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, (int, float)):
        return f"o número {valor}"
    from fuji.interpreter import nome_do_tipo
    return f"um valor do tipo {nome_do_tipo(valor)}"


def _chave(chave):
    chave = _texto(chave, "chave", "cripto.assinar(mensagem, cripto.gerar_chave())")
    if len(chave) < _TAMANHO_MIN_CHAVE:
        raise _erro(f"A chave tem só {len(chave)} caracteres: é fácil de adivinhar.",
                    f"Use pelo menos {_TAMANHO_MIN_CHAVE}. O melhor é cripto.gerar_chave().")
    return chave.encode("utf-8")


# ── Hash ─────────────────────────────────────────────────────────────────────

def hash(texto):
    """SHA-256 do texto, em hexadecimal (64 caracteres)."""
    t = _texto(texto, "texto", 'cripto.hash("abc")  // para número: cripto.hash(str(42))')
    return _hashlib.sha256(t.encode("utf-8")).hexdigest()


def hash_arquivo(caminho):
    """SHA-256 do conteúdo de um arquivo, lido em pedaços (serve pra arquivo grande)."""
    c = _texto(caminho, "caminho", 'cripto.hash_arquivo("firmware.bin")')
    if _os.path.isdir(c):
        raise _erro(f"{c} é uma pasta, não um arquivo.",
                    "O hash é de um arquivo só. Para uma pasta, faça o hash de cada arquivo.")
    if not _os.path.isfile(c):
        raise _erro(f"Arquivo não encontrado: {c}",
                    "Confira o caminho. Caminho relativo começa na pasta onde você rodou o fuji.")
    h = _hashlib.sha256()
    try:
        with open(c, "rb") as f:
            for pedaco in iter(lambda: f.read(1 << 16), b""):
                h.update(pedaco)
    except FileNotFoundError:                # sumiu entre a checagem e a leitura
        raise _erro(f"Arquivo não encontrado: {c}",
                    "Ele existia agora há pouco: confira se outro programa não o apagou ou moveu.") from None
    except PermissionError:
        raise _erro(f"Sem permissão para ler {c}.",
                    "O arquivo existe, mas o sistema não deixa este programa ler. "
                    "Confira as permissões ou se outro programa está com ele aberto.") from None
    except OSError:                          # o texto do sistema vem em inglês: não mostramos
        raise _erro(f"O sistema não deixou ler {c}.",
                    "Confira se o arquivo não está num disco, pendrive ou pasta de rede que caiu.") from None
    return h.hexdigest()


def iguais(a, b):
    """Compara dois textos em tempo constante (não vaza quanto deles bate)."""
    a = _texto(a, "a", "cripto.iguais(hash_recebido, hash_esperado)")
    b = _texto(b, "b", "cripto.iguais(hash_recebido, hash_esperado)")
    return _hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


# ── Assinatura (HMAC) ────────────────────────────────────────────────────────

def assinar(mensagem, chave):
    """HMAC-SHA256: prova que a mensagem veio de quem tem a chave e não mudou."""
    m = _texto(mensagem, "mensagem", 'cripto.assinar("frente", chave)')
    return _hmac.new(_chave(chave), m.encode("utf-8"), _hashlib.sha256).hexdigest()


def conferir_assinatura(mensagem, assinatura, chave):
    m = _texto(mensagem, "mensagem", "cripto.conferir_assinatura(mensagem, assinatura, chave)")
    s = _texto(assinatura, "assinatura", "cripto.conferir_assinatura(mensagem, assinatura, chave)")
    esperada = _hmac.new(_chave(chave), m.encode("utf-8"), _hashlib.sha256).hexdigest()
    return _hmac.compare_digest(esperada.encode("ascii"), s.encode("utf-8"))


# ── Segredos aleatórios ──────────────────────────────────────────────────────

def gerar_chave():
    """256 bits aleatórios do sistema operacional, em hexadecimal."""
    return _secrets.token_hex(32)


def token(tamanho=16):
    """Segredo aleatório em hexadecimal; tamanho em bytes (8 a 64)."""
    if not isinstance(tamanho, int) or isinstance(tamanho, bool) or not 8 <= tamanho <= 64:
        raise _erro(f"O tamanho do token vai de 8 a 64 bytes, mas veio {_descrever(tamanho)}.",
                    "Exemplo: cripto.token(16)  // 32 caracteres")
    return _secrets.token_hex(tamanho)


# ── Senhas ───────────────────────────────────────────────────────────────────

def guardar_senha(senha):
    """Transforma a senha em algo que dá pra guardar (PBKDF2-SHA256 com sal).

    Nunca guarde a senha em si, nem o hash simples dela: com o hash simples,
    um atacante testa bilhões de senhas por segundo. O PBKDF2 com sal e muitas
    iterações deixa cada tentativa lenta e impede usar tabela pronta.
    """
    s = _texto(senha, "senha", 'cripto.guardar_senha("minha senha")')
    if not s:
        raise _erro("Senha vazia não dá pra guardar.")
    sal = _secrets.token_hex(16)
    h = _hashlib.pbkdf2_hmac("sha256", s.encode("utf-8"), sal.encode("ascii"), _ITERACOES_SENHA)
    return f"pbkdf2_sha256${_ITERACOES_SENHA}${sal}${h.hex()}"


def conferir_senha(senha, guardada):
    s = _texto(senha, "senha", "cripto.conferir_senha(senha_digitada, guardada)")
    g = _texto(guardada, "guardada", "cripto.conferir_senha(senha_digitada, guardada)")
    formato = _FORMATO_GUARDADA.fullmatch(g)
    if not formato:
        raise _erro("Esse texto não foi gerado por cripto.guardar_senha (ou foi alterado).",
                    "Guarde o resultado de guardar_senha e passe ele aqui inteiro.")
    iteracoes, sal, esperado = formato.groups()
    if not 1 <= int(iteracoes) <= _TETO_ITERACOES:
        raise _erro(f"O texto guardado pede {int(iteracoes)} iterações, fora do aceitável "
                    f"(de 1 a {_TETO_ITERACOES}).",
                    "Ou ele foi alterado, ou não veio de cripto.guardar_senha.")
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
        raise _erro("raiz_merkle recebe uma lista com pelo menos um texto.",
                    'Exemplo: cripto.raiz_merkle(["a", "b", "c"])')
    nivel = [_h(b"\x00", _texto(i, "item", 'cripto.raiz_merkle(["a", "b"])').encode("utf-8"))
             for i in itens]
    while len(nivel) > 1:
        proximo = []
        for i in range(0, len(nivel) - 1, 2):
            proximo.append(_h(b"\x01", (nivel[i] + nivel[i + 1]).encode("ascii")))
        if len(nivel) % 2:
            proximo.append(nivel[-1])
        nivel = proximo
    return nivel[0]


MODULE = {
    "hash": hash,
    "hash_arquivo": hash_arquivo,
    "iguais": iguais,
    "assinar": assinar,
    "conferir_assinatura": conferir_assinatura,
    "gerar_chave": gerar_chave,
    "token": token,
    "guardar_senha": guardar_senha,
    "conferir_senha": conferir_senha,
    "raiz_merkle": raiz_merkle,
}
