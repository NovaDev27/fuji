"""Verificador de referência do livro de contribuições, formato 1.

Confere um livro escrito no formato de ../formato-do-livro.md sem precisar da
Fuji: só a biblioteca padrão do Python e a `cryptography` (pra Ed25519).

Uso:
    python verificar_livro.py livro.jsonl
    python verificar_livro.py livro.jsonl --raiz <raiz publicada do fechamento>

Sai com 0 se o livro está OK e 1 se foi recusado (ou 2 se o arquivo não abre).

Como módulo:
    from verificar_livro import conferir_livro, raiz_merkle, conferir_prova_merkle
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field

FORMATO = 1
ZEROS = "0" * 64

_HEX_64 = re.compile(r"[0-9a-f]{64}")
_HEX_128 = re.compile(r"[0-9a-f]{128}")
_PASSO = re.compile(r"[ed]:[0-9a-f]{64}")
_TETO_PASSOS = 64
_TEXTO_MAX = 80
_INTEIRO_MAX = 2**53 - 1

_COMUNS = {"formato", "n", "tipo", "anterior", "assinatura"}
_CAMPOS = {
    "abertura": {"livro": "texto", "coordenacao": "hex"},
    "cadastro": {"nome": "texto", "chave": "hex"},
    "revogacao": {"chave": "hex", "motivo": "texto"},
    "rotacao": {"nova": "hex"},
    "contribuicao": {"autor": "hex", "trabalho": "hex"},
    "fechamento": {"entradas": "inteiro", "raiz": "hex"},
}


# ── Forma canônica, hash e Merkle ──────────────────────────────────────────

def canonico(obj: dict) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def hash_texto(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def _h(prefixo: bytes, dados: bytes) -> str:
    return hashlib.sha256(prefixo + dados).hexdigest()


def raiz_merkle(linhas: list[str]) -> str:
    if not linhas:
        raise ValueError("raiz_merkle precisa de pelo menos uma linha")
    nivel = [_h(b"\x00", l.encode("utf-8")) for l in linhas]
    while len(nivel) > 1:
        proximo = [_h(b"\x01", (nivel[i] + nivel[i + 1]).encode("ascii"))
                   for i in range(0, len(nivel) - 1, 2)]
        if len(nivel) % 2:
            proximo.append(nivel[-1])
        nivel = proximo
    return nivel[0]


def prova_merkle(linhas: list[str], indice: int) -> list[str]:
    if not 0 <= indice < len(linhas):
        raise ValueError("índice fora do livro")
    nivel = [_h(b"\x00", l.encode("utf-8")) for l in linhas]
    i, passos = indice, []
    while len(nivel) > 1:
        if i % 2:
            passos.append("e:" + nivel[i - 1])
        elif i + 1 < len(nivel):
            passos.append("d:" + nivel[i + 1])
        proximo = [_h(b"\x01", (nivel[k] + nivel[k + 1]).encode("ascii"))
                   for k in range(0, len(nivel) - 1, 2)]
        if len(nivel) % 2:
            proximo.append(nivel[-1])
        nivel, i = proximo, i // 2
    return passos


def conferir_prova_merkle(linha: str, prova: list[str], raiz: str) -> bool:
    if not isinstance(prova, list) or len(prova) > _TETO_PASSOS:
        return False
    h = _h(b"\x00", linha.encode("utf-8"))
    for passo in prova:
        if not isinstance(passo, str) or not _PASSO.fullmatch(passo):
            return False
        irmao = passo[2:]
        par = irmao + h if passo[0] == "e" else h + irmao
        h = _h(b"\x01", par.encode("ascii"))
    return hmac.compare_digest(h, raiz)


# ── Assinatura ─────────────────────────────────────────────────────────────

def conferir_assinatura(mensagem: str, assinatura: str, publica: str) -> bool:
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    if not _HEX_128.fullmatch(assinatura) or not _HEX_64.fullmatch(publica):
        return False
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(publica)).verify(
            bytes.fromhex(assinatura), mensagem.encode("utf-8"))
        return True
    except (InvalidSignature, ValueError):
        return False


# ── Conferência ────────────────────────────────────────────────────────────

@dataclass
class Resultado:
    ok: bool
    entradas: int = 0
    entrada: int | None = None          # número da entrada recusada
    motivo: str = ""
    membros: dict = field(default_factory=dict)       # chave -> nome (ativos)
    fechamentos: list = field(default_factory=list)   # [(n, raiz)]

    def __str__(self) -> str:
        if not self.ok:
            onde = f"entrada {self.entrada}: " if self.entrada else ""
            return f"RECUSADO, {onde}{self.motivo}"
        ultimo = (f"; último fechamento na entrada {self.fechamentos[-1][0]}"
                  if self.fechamentos else "; nenhum fechamento ainda")
        return f"OK, {self.entradas} entradas, {len(self.membros)} membros ativos{ultimo}"


def _mostrar(v) -> str:
    """Como o valor aparece na mensagem (igual ao str() da Fuji)."""
    return "null" if v is None else str(v)


def _texto_valido(v) -> bool:
    return (isinstance(v, str) and 1 <= len(v) <= _TEXTO_MAX and v == v.strip()
            and not any(ord(c) < 0x20 or c in '"\\' for c in v)
            and unicodedata.is_normalized("NFC", v))


def _valor_valido(tipo_campo: str, v) -> bool:
    if tipo_campo == "hex":
        return isinstance(v, str) and bool(_HEX_64.fullmatch(v))
    if tipo_campo == "texto":
        return _texto_valido(v)
    return isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= _INTEIRO_MAX


def conferir_livro(linhas: list[str], raiz_publicada: str | None = None) -> Resultado:
    coordenacao = None
    ativos: dict[str, str] = {}       # chave -> nome
    nome_ativo: dict[str, str] = {}   # nome -> chave
    vistas: set[str] = set()          # toda chave que já apareceu
    contados: set[tuple[str, str]] = set()
    fechamentos: list[tuple[int, str]] = []
    anterior = ZEROS

    def recusar(n, motivo):
        return Resultado(False, entrada=n, motivo=motivo)

    for pos, linha in enumerate(linhas, start=1):
        try:
            e = json.loads(linha)
        except (json.JSONDecodeError, RecursionError):
            return recusar(pos, "não é JSON válido")
        if not isinstance(e, dict):
            return recusar(pos, "não é um objeto JSON")
        if any(isinstance(v, (dict, list, float, bool)) or v is None for v in e.values()):
            return recusar(pos, "só pode ter texto e número inteiro")
        if canonico(e) != linha:
            return recusar(pos, "não está na forma canônica")
        if e.get("formato") != FORMATO or isinstance(e.get("formato"), bool):
            return recusar(pos, "formato desconhecido (este verificador lê o formato 1)")
        if e.get("n") != pos:
            return recusar(pos, f"número fora de ordem (veio {_mostrar(e.get('n'))})")
        tipo = e.get("tipo")
        if tipo not in _CAMPOS:
            return recusar(pos, f"tipo desconhecido: {_mostrar(tipo)}")
        proprios = _CAMPOS[tipo]
        if set(e) != _COMUNS | set(proprios):
            return recusar(pos, f"campos errados para '{tipo}'")
        for nome_campo, tipo_campo in {"anterior": "hex", **proprios}.items():
            if not _valor_valido(tipo_campo, e[nome_campo]):
                return recusar(pos, f"campo '{nome_campo}' inválido")
        if not isinstance(e["assinatura"], str) or not _HEX_128.fullmatch(e["assinatura"]):
            return recusar(pos, "campo 'assinatura' inválido")
        if e["anterior"] != anterior:
            return recusar(pos, "não aponta pra anterior (tiraram ou trocaram alguma)")
        if (pos == 1) != (tipo == "abertura"):
            return recusar(pos, "o livro começa com uma abertura, e só tem uma")

        if tipo == "abertura":
            assinante = e["coordenacao"]
        elif tipo == "contribuicao":
            assinante = e["autor"]
        else:
            assinante = coordenacao
        corpo = canonico({k: v for k, v in e.items() if k != "assinatura"})
        if not conferir_assinatura(corpo, e["assinatura"], assinante):
            quem = "do autor" if tipo == "contribuicao" else "da coordenação"
            return recusar(pos, f"assinatura não confere com a chave {quem}")

        if tipo == "abertura":
            coordenacao = e["coordenacao"]
            vistas.add(coordenacao)
        elif tipo == "cadastro":
            if e["chave"] in vistas:
                return recusar(pos, "essa chave já apareceu no livro")
            if e["nome"] in nome_ativo:
                return recusar(pos, f"'{e['nome']}' já tem chave ativa (revogue antes)")
            ativos[e["chave"]] = e["nome"]
            nome_ativo[e["nome"]] = e["chave"]
            vistas.add(e["chave"])
        elif tipo == "revogacao":
            if e["chave"] not in ativos:
                return recusar(pos, "essa chave não é de membro ativo")
            del nome_ativo[ativos.pop(e["chave"])]
        elif tipo == "rotacao":
            if e["nova"] in vistas:
                return recusar(pos, "a nova chave da coordenação já apareceu no livro")
            coordenacao = e["nova"]
            vistas.add(coordenacao)
        elif tipo == "contribuicao":
            if e["autor"] not in ativos:
                return recusar(pos, "autor sem cadastro ativo (chave não cadastrada ou revogada)")
            par = (ativos[e["autor"]], e["trabalho"])
            if par in contados:
                return recusar(pos, "essa contribuição desse membro já foi contada")
            contados.add(par)
        elif tipo == "fechamento":
            if e["entradas"] != pos - 1:
                return recusar(pos, f"o fechamento diz {e['entradas']} entradas, mas vêm {pos - 1} antes dele")
            if not hmac.compare_digest(raiz_merkle(linhas[:pos - 1]), e["raiz"]):
                return recusar(pos, "a raiz do fechamento não bate com as entradas antes dele")
            fechamentos.append((pos, e["raiz"]))

        anterior = hash_texto(linha)

    if not linhas:
        return Resultado(False, motivo="o livro está vazio")
    if raiz_publicada is not None and not any(
            hmac.compare_digest(r, raiz_publicada) for _, r in fechamentos):
        return Resultado(False, motivo="nenhum fechamento com a raiz publicada: "
                                       "cortaram o livro ou ele é outro")
    return Resultado(True, entradas=len(linhas), membros=dict(ativos), fechamentos=fechamentos)


def ler_linhas(caminho: str) -> list[str]:
    """As linhas do arquivo, sem o \\n (e sem um \\r antes dele, de arquivo salvo
    no Windows). A quebra depois da última linha é opcional."""
    with open(caminho, "r", encoding="utf-8", newline="") as f:
        texto = f.read()
    if texto.endswith("\n"):
        texto = texto[:-1]
    if not texto:
        return []
    return [l[:-1] if l.endswith("\r") else l for l in texto.split("\n")]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Confere um livro de contribuições (formato 1).")
    p.add_argument("livro", help="arquivo .jsonl do livro")
    p.add_argument("--raiz", help="raiz publicada de um fechamento; exige que ela esteja no livro")
    a = p.parse_args(argv)
    try:
        linhas = ler_linhas(a.livro)
    except (OSError, UnicodeDecodeError) as erro:
        print(f"não deu pra ler {a.livro}: {erro}", file=sys.stderr)
        return 2
    r = conferir_livro(linhas, a.raiz)
    print(r)
    return 0 if r.ok else 1


if __name__ == "__main__":
    sys.exit(main())
