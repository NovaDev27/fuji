"""
fuji/stdlib/cripto.py — Blocos de construção de cripto (objetivo: cripto)

Para entender e testar como uma blockchain funciona por dentro: hash,
prova de trabalho, raiz de Merkle e conta de satoshi sem erro de float.

Regra de projeto: este módulo NÃO acessa a internet, NÃO guarda chave
privada e NÃO manda ordem para corretora. Tudo roda no seu computador,
no papel. Isso é de propósito.

Uso no Fuji:
    import fuji.cripto
    fuji.cripto.sha256("ola")                     // "e0ee..."(64 letras)
    let m = fuji.cripto.minerar("bloco 1", 3)     // hash começando com "000"
    print(m.nonce)
    print(m.hash)
    fuji.cripto.merkle(["tx1", "tx2", "tx3"])     // raiz da árvore (veja o limite em merkle)
    fuji.cripto.btc_para_sats("0,00065")          // Ok(65000)
    fuji.cripto.sats_para_btc(65000)              // "0.00065000"
"""

import hashlib as _hashlib
from fuji.interpreter import FujiOk, FujiErr

SATS_POR_BTC = 100_000_000
MAX_BTC = 21_000_000                     # nunca vai existir mais que isso
MAX_SATS = MAX_BTC * SATS_POR_BTC
_MAX_ZEROS = 5  # 5 zeros = ~1 milhão de tentativas em média; mais que isso trava


def _erro(*linhas):
    corpo = "\n".join(f"║  {l}" for l in linhas)
    return RuntimeError(
        "\n╔══ ERRO FUJI — Cripto ═════════════════════\n"
        f"{corpo}\n"
        "╚═══════════════════════════════════════════"
    )


def _texto(x, nome):
    if not isinstance(x, str):
        raise _erro(
            f"'{nome}' precisa ser texto (str), mas veio '{x}'.",
            "Dica: para hash de número, transforme em texto antes: str(42).",
        )
    return x


def sha256(texto):
    return _hashlib.sha256(_texto(texto, "texto").encode("utf-8")).hexdigest()


class Mineracao:
    __slots__ = ("dados", "nonce", "hash", "tentativas")

    def __init__(self, dados, nonce, h):
        self.dados = dados
        self.nonce = nonce
        self.hash = h
        self.tentativas = nonce + 1

    def __str__(self):
        return f"Mineracao(nonce={self.nonce}, hash={self.hash})"

    __repr__ = __str__


def _hash_com_nonce(dados, nonce):
    return sha256(f"{dados}|{nonce}")


def minerar(dados, zeros):
    """Procura o primeiro nonce em que sha256("dados|nonce") começa com N zeros."""
    _texto(dados, "dados")
    if not isinstance(zeros, int) or isinstance(zeros, bool) or zeros < 0:
        raise _erro(f"'zeros' precisa ser um inteiro de 0 a {_MAX_ZEROS}, mas veio '{zeros}'.")
    if zeros > _MAX_ZEROS:
        raise _erro(
            f"{zeros} zeros é difícil demais para um computador comum "
            f"(cada zero a mais multiplica o trabalho por 16).",
            f"Dica: use de 1 a {_MAX_ZEROS}. O Bitcoin real usa outra escala, "
            "com máquinas dedicadas.",
        )
    alvo = "0" * zeros
    nonce = 0
    while True:
        h = _hash_com_nonce(dados, nonce)
        if h.startswith(alvo):
            return Mineracao(dados, nonce, h)
        nonce += 1


def conferir(dados, nonce, h, zeros):
    """True se o hash bate com dados+nonce e tem os zeros pedidos."""
    _texto(dados, "dados")
    _texto(h, "hash")
    return _hash_com_nonce(dados, nonce) == h and h.startswith("0" * zeros)


def merkle(itens):
    """Raiz de Merkle didática: folhas = sha256 de cada item; cada nível junta
    os hashes de dois em dois (se sobrar um, ele é repetido, como no Bitcoin).
    Não é byte a byte igual ao Bitcoin (que usa SHA-256 duplo em binário).

    LIMITE CONHECIDO (o mesmo do Bitcoin): como o último item ímpar é
    repetido, merkle(["a","b","c"]) == merkle(["a","b","c","c"]). A raiz
    sozinha não prova quantos itens a lista tinha; guarde também a
    quantidade. No Bitcoin isso já virou falha de segurança (CVE-2012-2459)."""
    if not isinstance(itens, list) or not itens:
        raise _erro("merkle precisa de uma lista com pelo menos 1 item.")
    nivel = [sha256(_texto(i, "item")) for i in itens]
    while len(nivel) > 1:
        if len(nivel) % 2 == 1:
            nivel.append(nivel[-1])
        nivel = [sha256(nivel[i] + nivel[i + 1]) for i in range(0, len(nivel), 2)]
    return nivel[0]


def btc_para_sats(texto):
    """Converte "0.00065" (ou "0,00065") em 65000 satoshis, sem passar por float."""
    if not isinstance(texto, str):
        return FujiErr("Passe o valor em BTC como texto, ex.: \"0.00065\" (evita erro de arredondamento)")
    t = texto.strip().replace(",", ".")
    negativo = t.startswith("-")
    if negativo:
        return FujiErr("Valor em BTC não pode ser negativo")
    inteiro, _, frac = t.partition(".")
    if inteiro == "":
        inteiro = "0"
    if not inteiro.isdigit() or (frac and not frac.isdigit()):
        return FujiErr(f"'{texto}' não é um valor em BTC válido")
    if len(frac) > 8:
        return FujiErr(f"'{texto}' tem mais de 8 casas decimais (1 satoshi = 0.00000001 BTC)")
    sats = int(inteiro) * SATS_POR_BTC + int(frac.ljust(8, "0") or "0")
    if sats > MAX_SATS:
        return FujiErr(f"'{texto}' é mais BTC do que vai existir (o limite é 21 milhões)")
    return FujiOk(sats)


def sats_para_btc(sats):
    if not isinstance(sats, int) or isinstance(sats, bool):
        raise _erro(f"Satoshis precisam ser inteiros, mas veio '{sats}'.")
    if sats < 0:
        raise _erro(f"Satoshis não podem ser negativos (veio {sats}).",
                    "Dica: para saída de dinheiro, guarde o valor positivo e o sentido à parte.")
    if sats > MAX_SATS:
        raise _erro(f"{sats} satoshis é mais BTC do que vai existir (o limite é 21 milhões).")
    return f"{sats // SATS_POR_BTC}.{sats % SATS_POR_BTC:08d}"


MODULE = {
    "sha256": sha256,
    "minerar": minerar,
    "conferir": conferir,
    "merkle": merkle,
    "btc_para_sats": btc_para_sats,
    "sats_para_btc": sats_para_btc,
    "SATS_POR_BTC": SATS_POR_BTC,
    "MAX_BTC": MAX_BTC,
}
