"""Reference verifier for the contribution ledger, format 1.

Checks a ledger written in the format of ../ledger-format.md without needing
Fuji: only the Python standard library and `cryptography` (for Ed25519).

Usage:
    python verify_ledger.py ledger.jsonl
    python verify_ledger.py ledger.jsonl --root <published root of the closing>

Exits with 0 if the ledger is OK and 1 if it was refused (or 2 if the file
can't be opened).

As a module:
    from verify_ledger import check_ledger, merkle_root, check_merkle_proof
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

FORMAT = 1
ZEROS = "0" * 64

_HEX_64 = re.compile(r"[0-9a-f]{64}")
_HEX_128 = re.compile(r"[0-9a-f]{128}")
_STEP = re.compile(r"[lr]:[0-9a-f]{64}")
_MAX_STEPS = 64
_MAX_TEXT = 80
_MAX_INTEGER = 2**53 - 1

_COMMON = {"format", "n", "type", "previous", "signature"}
_FIELDS = {
    "opening": {"ledger": "text", "coordinator": "hex"},
    "enrollment": {"name": "text", "key": "hex"},
    "revocation": {"key": "hex", "reason": "text"},
    "rotation": {"new": "hex"},
    "contribution": {"author": "hex", "work": "hex"},
    "closing": {"entries": "integer", "root": "hex"},
}


# ── Canonical form, hash and Merkle ────────────────────────────────────────

def canonical(obj: dict) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def hash_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _h(prefix: bytes, data: bytes) -> str:
    return hashlib.sha256(prefix + data).hexdigest()


def merkle_root(lines: list[str]) -> str:
    if not lines:
        raise ValueError("merkle_root needs at least one line")
    level = [_h(b"\x00", l.encode("utf-8")) for l in lines]
    while len(level) > 1:
        above = [_h(b"\x01", (level[i] + level[i + 1]).encode("ascii"))
                 for i in range(0, len(level) - 1, 2)]
        if len(level) % 2:
            above.append(level[-1])
        level = above
    return level[0]


def merkle_proof(lines: list[str], index: int) -> list[str]:
    if not 0 <= index < len(lines):
        raise ValueError("index outside the ledger")
    level = [_h(b"\x00", l.encode("utf-8")) for l in lines]
    i, steps = index, []
    while len(level) > 1:
        if i % 2:
            steps.append("l:" + level[i - 1])
        elif i + 1 < len(level):
            steps.append("r:" + level[i + 1])
        above = [_h(b"\x01", (level[k] + level[k + 1]).encode("ascii"))
                 for k in range(0, len(level) - 1, 2)]
        if len(level) % 2:
            above.append(level[-1])
        level, i = above, i // 2
    return steps


def check_merkle_proof(line: str, proof: list[str], root: str) -> bool:
    if not isinstance(proof, list) or len(proof) > _MAX_STEPS:
        return False
    h = _h(b"\x00", line.encode("utf-8"))
    for step in proof:
        if not isinstance(step, str) or not _STEP.fullmatch(step):
            return False
        sibling = step[2:]
        pair = sibling + h if step[0] == "l" else h + sibling
        h = _h(b"\x01", pair.encode("ascii"))
    return hmac.compare_digest(h, root)


# ── Signature ──────────────────────────────────────────────────────────────

def check_signature(message: str, signature: str, public: str) -> bool:
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    if not _HEX_128.fullmatch(signature) or not _HEX_64.fullmatch(public):
        return False
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(public)).verify(
            bytes.fromhex(signature), message.encode("utf-8"))
        return True
    except (InvalidSignature, ValueError):
        return False


# ── Checking ───────────────────────────────────────────────────────────────

@dataclass
class Result:
    ok: bool
    entries: int = 0
    entry: int | None = None            # number of the refused entry
    reason: str = ""
    members: dict = field(default_factory=dict)     # key -> name (active)
    closings: list = field(default_factory=list)    # [(n, root)]

    def __str__(self) -> str:
        if not self.ok:
            where = f"entry {self.entry}: " if self.entry else ""
            return f"REFUSED, {where}{self.reason}"
        last = (f"; last closing at entry {self.closings[-1][0]}"
                if self.closings else "; no closing yet")
        return f"OK, {self.entries} entries, {len(self.members)} active members{last}"


def _show(v) -> str:
    """How the value looks in the message (same as Fuji's str())."""
    return "null" if v is None else str(v)


def _valid_text(v) -> bool:
    return (isinstance(v, str) and 1 <= len(v) <= _MAX_TEXT and v == v.strip()
            and not any(ord(c) < 0x20 or c in '"\\' for c in v)
            and unicodedata.is_normalized("NFC", v))


def _valid_value(field_type: str, v) -> bool:
    if field_type == "hex":
        return isinstance(v, str) and bool(_HEX_64.fullmatch(v))
    if field_type == "text":
        return _valid_text(v)
    return isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= _MAX_INTEGER


def check_ledger(lines: list[str], published_root: str | None = None) -> Result:
    coordinator = None
    active: dict[str, str] = {}        # key -> name
    active_name: dict[str, str] = {}   # name -> key
    seen: set[str] = set()             # every key that has appeared
    counted: set[tuple[str, str]] = set()
    closings: list[tuple[int, str]] = []
    previous = ZEROS

    def refuse(n, reason):
        return Result(False, entry=n, reason=reason)

    for pos, line in enumerate(lines, start=1):
        try:
            e = json.loads(line)
        except (json.JSONDecodeError, RecursionError):
            return refuse(pos, "not valid JSON")
        if not isinstance(e, dict):
            return refuse(pos, "not a JSON object")
        if any(isinstance(v, (dict, list, float, bool)) or v is None for v in e.values()):
            return refuse(pos, "only text and whole numbers are allowed")
        if canonical(e) != line:
            return refuse(pos, "not in canonical form")
        if e.get("format") != FORMAT or isinstance(e.get("format"), bool):
            return refuse(pos, "unknown format (this verifier reads format 1)")
        if e.get("n") != pos:
            return refuse(pos, f"number out of order (got {_show(e.get('n'))})")
        entry_type = e.get("type")
        if entry_type not in _FIELDS:
            return refuse(pos, f"unknown type: {_show(entry_type)}")
        own = _FIELDS[entry_type]
        if set(e) != _COMMON | set(own):
            return refuse(pos, f"wrong fields for '{entry_type}'")
        for name, field_type in {"previous": "hex", **own}.items():
            if not _valid_value(field_type, e[name]):
                return refuse(pos, f"invalid field '{name}'")
        if not isinstance(e["signature"], str) or not _HEX_128.fullmatch(e["signature"]):
            return refuse(pos, "invalid field 'signature'")
        if e["previous"] != previous:
            return refuse(pos, "doesn't point to the previous one (one was removed or swapped)")
        if (pos == 1) != (entry_type == "opening"):
            return refuse(pos, "the ledger starts with one opening, and has only one")

        if entry_type == "opening":
            signer = e["coordinator"]
        elif entry_type == "contribution":
            signer = e["author"]
        else:
            signer = coordinator
        body = canonical({k: v for k, v in e.items() if k != "signature"})
        if not check_signature(body, e["signature"], signer):
            who = "author" if entry_type == "contribution" else "coordinator"
            return refuse(pos, f"the signature doesn't match the {who}'s key")

        if entry_type == "opening":
            coordinator = e["coordinator"]
            seen.add(coordinator)
        elif entry_type == "enrollment":
            if e["key"] in seen:
                return refuse(pos, "this key has already appeared in the ledger")
            if e["name"] in active_name:
                return refuse(pos, f"'{e['name']}' already has an active key (revoke it first)")
            active[e["key"]] = e["name"]
            active_name[e["name"]] = e["key"]
            seen.add(e["key"])
        elif entry_type == "revocation":
            if e["key"] not in active:
                return refuse(pos, "this key doesn't belong to an active member")
            del active_name[active.pop(e["key"])]
        elif entry_type == "rotation":
            if e["new"] in seen:
                return refuse(pos, "the coordinator's new key has already appeared in the ledger")
            coordinator = e["new"]
            seen.add(coordinator)
        elif entry_type == "contribution":
            if e["author"] not in active:
                return refuse(pos, "the author has no active enrollment (key not enrolled or revoked)")
            pair = (active[e["author"]], e["work"])
            if pair in counted:
                return refuse(pos, "this contribution by this member was already counted")
            counted.add(pair)
        elif entry_type == "closing":
            if e["entries"] != pos - 1:
                return refuse(pos, f"the closing says {e['entries']} entries, but {pos - 1} come before it")
            if not hmac.compare_digest(merkle_root(lines[:pos - 1]), e["root"]):
                return refuse(pos, "the root of the closing doesn't match the entries before it")
            closings.append((pos, e["root"]))

        previous = hash_text(line)

    if not lines:
        return Result(False, reason="the ledger is empty")
    if published_root is not None and not any(
            hmac.compare_digest(r, published_root) for _, r in closings):
        return Result(False, reason="no closing with the published root: "
                                    "the ledger was cut or it is another one")
    return Result(True, entries=len(lines), members=dict(active), closings=closings)


def read_lines(path: str) -> list[str]:
    """The lines of the file, without the \\n (and without a \\r before it, from a
    file saved on Windows). The line break after the last line is optional."""
    with open(path, "r", encoding="utf-8", newline="") as f:
        text = f.read()
    if text.endswith("\n"):
        text = text[:-1]
    if not text:
        return []
    return [l[:-1] if l.endswith("\r") else l for l in text.split("\n")]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Checks a contribution ledger (format 1).")
    p.add_argument("ledger", help="the ledger's .jsonl file")
    p.add_argument("--root", help="published root of a closing; requires it to be in the ledger")
    a = p.parse_args(argv)
    try:
        lines = read_lines(a.ledger)
    except (OSError, UnicodeDecodeError) as error:
        print(f"could not read {a.ledger}: {error}", file=sys.stderr)
        return 2
    r = check_ledger(lines, a.root)
    print(r)
    return 0 if r.ok else 1


if __name__ == "__main__":
    sys.exit(main())
