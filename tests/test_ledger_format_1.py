"""Contribution ledger, format 1: the example in Fuji and the reference
verifier in Python (tracks/crypto/verifier) have to agree.
- the ledger Fuji writes passes the Python verifier;
- a ledger written here, in plain Python, passes Fuji's check();
- on each tampering, both refuse at the same entry, for the same reason.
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

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLE = os.path.join(ROOT, "tracks", "crypto", "examples", "ledger-format-1.fj")
sys.path.insert(0, os.path.join(ROOT, "tracks", "crypto", "verifier"))
import verify_ledger as ref  # noqa: E402


# ── Run the example once, in a temporary folder ────────────────────────────

@pytest.fixture(scope="module")
def example(tmp_path_factory):
    folder = tmp_path_factory.mktemp("ledger")
    before = os.getcwd()
    os.chdir(folder)
    try:
        out = io.StringIO()
        interp = Interpreter(output=FujiOutput(file=out))
        interp.run(Parser(Lexer(open(EXAMPLE, encoding="utf-8").read()).tokenize()).parse())
    finally:
        os.chdir(before)
    return interp, out.getvalue(), folder / "club-ledger.jsonl"


def check_fuji(interp, lines, root=""):
    """Calls the example's check() and returns (ok, reason) in the Python format."""
    r = interp.globals.get("check")(lines, root)
    if isinstance(r, FujiOk):
        return True, r.value
    assert isinstance(r, FujiErr), r
    return False, r.value


def check_ref(lines, root=None):
    r = ref.check_ledger(lines, root)
    if r.ok:
        return True, r.entries
    return False, (f"entry {r.entry}: " if r.entry else "") + r.reason


def test_example_output(example):
    interp, out, _ = example
    lines = [l for l in out.strip().splitlines() if not l.strip().startswith("test ")]
    assert lines == [
        "club ledger (read from the file): OK, 13 entries",
        "intruder enrolls themselves: REFUSED, entry 4: the signature doesn't match the coordinator's key",
        "contribution with no enrollment: REFUSED, entry 6: the author has no active enrollment (key not enrolled or revoked)",
        "Ben's revoked key: REFUSED, entry 8: the author has no active enrollment (key not enrolled or revoked)",
        "Ben repeats the repair: REFUSED, entry 10: this contribution by this member was already counted",
        "old coordinator after the rotation: REFUSED, entry 11: the signature doesn't match the coordinator's key",
        "Carla's work swapped: REFUSED, entry 12: the signature doesn't match the author's key",
        "entry with an extra space: REFUSED, entry 4: not in canonical form",
        "last three cut, without the published root: OK, 10 entries",
        "last three cut, with the published root: REFUSED, no closing with the published root: "
        "the ledger was cut or it is another one",
        "Carla's proof: 3 hashes, does it match root 2? true",
        "does the same proof match root 1? false",
        "check it without Fuji: python tracks/crypto/verifier/verify_ledger.py club-ledger.jsonl",
    ]
    assert len(interp.test_results) == 9 and all(interp.test_results)


def test_fuji_ledger_passes_the_python_verifier(example, capsys):
    _, _, file = example
    lines = ref.read_lines(str(file))
    assert len(lines) == 13
    root_2 = json.loads(lines[-1])["root"]
    root_1 = json.loads(lines[5])["root"]
    assert ref.main([str(file), "--root", root_2]) == 0
    assert ref.main([str(file), "--root", root_1]) == 0
    assert "OK, 13 entries, 3 active members; last closing at entry 13" in capsys.readouterr().out
    # the Merkle proof Fuji makes passes the Python check, and vice versa
    proof = ref.merkle_proof(lines[:12], 11)
    assert ref.check_merkle_proof(lines[11], proof, root_2)
    assert not ref.check_merkle_proof(lines[10], proof, root_2)


def test_verifier_accepts_windows_line_endings(example, tmp_path):
    _, _, file = example
    # On Windows Fuji writes \r\n; the verifier accepts both line endings.
    lf = file.read_bytes().replace(b"\r\n", b"\n")
    for name, content in [("lf.jsonl", lf), ("crlf.jsonl", lf.replace(b"\n", b"\r\n")),
                           ("no-break-at-the-end.jsonl", lf[:-1])]:
        path = tmp_path / name
        path.write_bytes(content)
        r = ref.check_ledger(ref.read_lines(str(path)))
        assert r.ok and r.entries == 13, name


def test_cut_with_a_published_root_exits_with_1(example, tmp_path, capsys):
    _, _, file = example
    lines = ref.read_lines(str(file))
    cut = tmp_path / "cut.jsonl"
    cut.write_text("\n".join(lines[:10]) + "\n", encoding="utf-8")
    assert ref.main([str(cut)]) == 0
    assert ref.main([str(cut), "--root", json.loads(lines[-1])["root"]]) == 1
    assert "REFUSED" in capsys.readouterr().out


# ── A ledger written in plain Python, without Fuji ─────────────────────────

def _pair():
    k = Ed25519PrivateKey.generate()
    pub = k.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return k, pub.hex()


class Writer:
    def __init__(self):
        self.lines = []

    def write_it(self, kind, private, **fields):
        e = dict(fields, format=1, n=len(self.lines) + 1, type=kind,
                 previous=ref.hash_text(self.lines[-1]) if self.lines else ref.ZEROS)
        e["signature"] = private.sign(ref.canonical(e).encode("utf-8")).hex()
        self.lines.append(ref.canonical(e))
        return self

    def close(self, private):
        return self.write_it("closing", private, entries=len(self.lines),
                             root=ref.merkle_root(self.lines))


@pytest.fixture(scope="module")
def python_ledger():
    coord, coord_pub = _pair()
    coord2, coord2_pub = _pair()
    zed, zed_pub = _pair()
    mia, mia_pub = _pair()
    mia2, mia2_pub = _pair()
    w = Writer()
    w.write_it("opening", coord, ledger="Electronics workshop, class B", coordinator=coord_pub)
    w.write_it("enrollment", coord, name="Zoë Ávila", key=zed_pub)
    w.write_it("enrollment", coord, name="Mia", key=mia_pub)
    w.write_it("contribution", zed, author=zed_pub, work=ref.hash_text("soldered the board"))
    w.write_it("contribution", mia, author=mia_pub, work=ref.hash_text("measured the resistor"))
    w.close(coord)
    w.write_it("revocation", coord, key=mia_pub, reason="stolen phone")
    w.write_it("enrollment", coord, name="Mia", key=mia2_pub)
    w.write_it("rotation", coord, new=coord2_pub)
    w.write_it("contribution", mia2, author=mia2_pub, work=ref.hash_text("redrew the diagram"))
    w.close(coord2)
    return w.lines


def test_python_ledger_passes_both(example, python_ledger):
    interp = example[0]
    root = json.loads(python_ledger[-1])["root"]
    assert check_ref(python_ledger, root) == (True, 11)
    assert check_fuji(interp, python_ledger, root) == (True, 11)


_L = 2**252 + 27742317777372353535851937790883648493   # order of the Ed25519 group


def _malleable(signature_hex):
    """The same signature with S + L: mathematically it 'matches', but RFC 8032 says to refuse."""
    b = bytes.fromhex(signature_hex)
    s = int.from_bytes(b[32:], "little") + _L
    return (b[:32] + s.to_bytes(32, "little")).hex()


def _swap_field(line, field, value):
    e = json.loads(line)
    e[field] = value
    return ref.canonical(e)


def _tampered_cases(lines):
    """(name, tampered ledger, published root or None)."""
    root = json.loads(lines[-1])["root"]
    cases = [
        ("empty", [], None),
        ("line that is not JSON", lines[:2] + ["hi"], None),
        ("list instead of an object", lines[:2] + ["[1,2]"], None),
        ("JSON with a space", lines[:2] + [lines[2].replace(",", ", ", 1)], None),
        ("keys out of order", lines[:1] + [json.dumps(dict(reversed(list(json.loads(lines[1]).items()))),
                                                          ensure_ascii=False, separators=(",", ":"))], None),
        ("escaped accent", lines[:1] + [json.dumps(json.loads(lines[1]), sort_keys=True,
                                                     separators=(",", ":"))], None),
        ("formato 2", lines[:3] + [_swap_field(lines[3], "format", 2)], None),
        ("format as text", lines[:3] + [_swap_field(lines[3], "format", "1")], None),
        ("number with a decimal point", lines[:3] + [_swap_field(lines[3], "n", 4.0)], None),
        ("bool in place of the number", lines[:3] + [_swap_field(lines[3], "n", True)], None),
        ("null", lines[:3] + [_swap_field(lines[3], "work", None)], None),
        ("object inside", lines[:3] + [_swap_field(lines[3], "work", {"a": 1})], None),
        ("skipped n", lines[:3] + [_swap_field(lines[3], "n", 5)], None),
        ("unknown type", lines[:3] + [_swap_field(lines[3], "type", "gift")], None),
        ("one field too many", lines[:3] + [_swap_field(lines[3], "note", "10")], None),
        ("one field missing", lines[:3] + [ref.canonical({k: v for k, v in json.loads(lines[3]).items()
                                                      if k != "work"})], None),
        ("uppercase hex", lines[:3] + [_swap_field(lines[3], "work",
                                                      json.loads(lines[3])["work"].upper())], None),
        ("name with quotes", lines[:1] + [_swap_field(lines[1], "name", 'Zoë "Ace"')], None),
        ("name with a space at the end", lines[:1] + [_swap_field(lines[1], "name", "Zoë ")], None),
        ("long name", lines[:1] + [_swap_field(lines[1], "name", "x" * 81)], None),
        ("name not in NFC", lines[:1] + [_swap_field(lines[1], "name", "Zoe\u0308 Ávila")], None),
        ("integer above 2^53", lines[:5] + [_swap_field(lines[5], "entries", 2**53)], None),
        ("negative number", lines[:5] + [_swap_field(lines[5], "entries", -5)], None),
        ("repeated key in the JSON", lines[:3] + [lines[3][:-1] + ',"n":4}'], None),
        ("malleable signature (S + L)", lines[:3] + [_swap_field(lines[3], "signature",
                                                                    _malleable(json.loads(lines[3])["signature"]))], None),
        ("short signature", lines[:3] + [_swap_field(lines[3], "signature", "ab")], None),
        ("wrong previous", lines[:3] + [_swap_field(lines[3], "previous", "1" * 64)], None),
        ("middle entry deleted", lines[:3] + lines[4:], None),
        ("two swapped", lines[:3] + [lines[4], lines[3]] + lines[5:], None),
        ("no opening", lines[1:], None),
        ("swapped work", lines[:3] + [_swap_field(lines[3], "work", ref.hash_text("x"))], None),
        ("closing with the wrong count", lines[:5] + [_swap_field(lines[5], "entries", 4)], None),
        ("cut, with the root", lines[:-1], root),
        ("root of another ledger", lines, "a" * 64),
    ]
    # Swapping any character of any line (one at a time) breaks something.
    for i, line in enumerate(lines):
        for j in range(0, len(line), 37):
            c = line[j]
            new = "0" if c != "0" else "1"
            cases.append((f"line {i + 1}, character {j}", lines[:i] + [line[:j] + new + line[j + 1:]]
                          + lines[i + 1:], None))
    return cases


def test_fuji_and_python_refuse_the_same(example, python_ledger):
    interp = example[0]
    cases = _tampered_cases(python_ledger)
    assert len(cases) > 80
    for name, lines, root in cases:
        expected = check_ref(lines, root)
        got = check_fuji(interp, lines, root or "")
        assert got == expected, name
        assert expected[0] is False, name


def test_enrollment_rules_in_both(example):
    interp = example[0]
    coord, coord_pub = _pair()
    a, a_pub = _pair()
    b, b_pub = _pair()

    def base():
        w = Writer()
        w.write_it("opening", coord, ledger="Test", coordinator=coord_pub)
        w.write_it("enrollment", coord, name="A", key=a_pub)
        return w

    cases = {
        "same key enrolled twice": base().write_it("enrollment", coord, name="B", key=a_pub),
        "coordinator enrolled as a member": base().write_it("enrollment", coord, name="B", key=coord_pub),
        "name with an active key": base().write_it("enrollment", coord, name="A", key=b_pub),
        "revoking someone who is not a member": base().write_it("revocation", coord, key=b_pub, reason="x"),
        "revoked key enrolled again": base().write_it("revocation", coord, key=a_pub, reason="x")
                                                   .write_it("enrollment", coord, name="A", key=a_pub),
        "rotation to a member's key": base().write_it("rotation", coord, new=a_pub),
        "two openings": base().write_it("opening", coord, ledger="Other", coordinator=coord_pub),
    }
    for name, w in cases.items():
        expected = check_ref(w.lines)
        assert expected[0] is False, name
        assert check_fuji(interp, w.lines) == expected, name

    ok = base().write_it("revocation", coord, key=a_pub, reason="x") \
               .write_it("enrollment", coord, name="A", key=b_pub) \
               .write_it("contribution", b, author=b_pub, work=ref.hash_text("t"))
    assert check_ref(ok.lines) == check_fuji(interp, ok.lines) == (True, 5)


def test_canonical_json():
    def run_program(code):
        out = io.StringIO()
        Interpreter(output=FujiOutput(file=out)).run(
            Parser(Lexer("import fuji.json as json\n" + code).tokenize()).parse())
        return out.getvalue().strip()

    assert run_program('print(json.canonical({"b": 1, "a": "naïve", "c": [true, null]}).value)') == \
        '{"a":"naïve","b":1,"c":[true,null]}'
    assert run_program('print(type(json.canonical({"x": 0.1})))') == "Err"
    assert "number with a decimal point" in run_program('print(json.canonical([1.5]).value)')


def test_merkle_values_of_the_specification():
    """The values of the table in ledger-format.md, checked with plain hashlib and with Fuji."""
    import hashlib
    leaf = lambda t: hashlib.sha256(b"\x00" + t.encode()).hexdigest()
    node = lambda l, r: hashlib.sha256(b"\x01" + (l + r).encode()).hexdigest()
    a, b, c = leaf("a"), leaf("b"), leaf("c")
    expected = {
        ("a",): a,
        ("a", "b", "c"): node(node(a, b), c),
        ("a", "b", "c", "c"): node(node(a, b), node(c, c)),
    }
    spec = open(os.path.join(ROOT, "tracks", "crypto", "ledger-format.md"), encoding="utf-8").read()
    for lines, root in expected.items():
        assert ref.merkle_root(list(lines)) == root
        assert f"`{root}`" in spec, lines
        out = io.StringIO()
        items = "[" + ", ".join(f'"{l}"' for l in lines) + "]"
        Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(
            f"import fuji.crypto as crypto\nprint(crypto.merkle_root({items}))").tokenize()).parse())
        assert out.getvalue().strip() == root
    assert ref.merkle_proof(["a", "b", "c"], 2) == ["l:" + node(a, b)]
    assert "l:" + node(a, b) in spec


def test_malleable_signature_is_refused_by_cryptography():
    k, pub = _pair()
    s = k.sign(b"hi").hex()
    assert ref.check_signature("hi", s, pub)
    assert not ref.check_signature("hi", _malleable(s), pub)


def test_normalize():
    out = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(
        'import fuji.crypto as crypto\nlet n = crypto.normalize("Zoe\u0308")\n'
        'print(len("Zoe\u0308"), len(n), n == "Zoë")').tokenize()).parse())
    assert out.getvalue().strip() == "4 3 true"
