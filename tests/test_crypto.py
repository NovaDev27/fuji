"""tests/test_crypto.py — fuji.crypto
Official values (test vectors), error cases and the project rules:
only an audited library, no MD5/SHA-1, constant-time comparison.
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

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEADER = "import fuji.crypto as crypto\n"
KEY = "test-key-with-more-than-16-characters"
AES_KEY = "00112233445566778899aabbccddeeff00112233445566778899aabbccddeeff"


def run(src):
    out = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(HEADER + src).tokenize()).parse())
    return out.getvalue().strip()


def error(src):
    with pytest.raises(RuntimeError) as exc:
        run(src)
    msg = str(exc.value)
    assert "INTERNAL ERROR" not in msg, msg
    return msg


# ── official values ────────────────────────────────────────────────────────

@pytest.mark.parametrize("text, expected", [
    ("", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
    ("abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
])
def test_sha256_official_vectors(text, expected):
    assert run(f'print(crypto.hash("{text}"))') == expected


def test_hash_uses_utf8():
    assert run('print(crypto.hash("ç"))') == hashlib.sha256("ç".encode()).hexdigest()


def test_signature_is_standard_hmac_sha256():
    expected = hmac.new(KEY.encode(), b"forward", hashlib.sha256).hexdigest()
    assert run(f'print(crypto.sign("forward", "{KEY}"))') == expected


def test_hash_file(tmp_path):
    file = tmp_path / "firmware.bin"
    file.write_bytes(bytes(range(256)) * 1000)
    assert run(f'print(crypto.hash_file("{file.as_posix()}"))') == \
        hashlib.sha256(file.read_bytes()).hexdigest()


@pytest.mark.parametrize("failure, piece", [
    (PermissionError(13, "Permission denied"), "No permission to read"),
    (OSError(5, "Input/output error"), "The system did not allow reading"),
    (FileNotFoundError(2, "No such file or directory"), "File not found"),
])
def test_hash_file_without_reading_explains(tmp_path, monkeypatch, failure, piece):
    # the file exists when checked, but reading it fails: no INTERNAL ERROR,
    # error number or operating system text in the whole message
    import fuji.stdlib.crypto as mod
    file = tmp_path / "locked.bin"
    file.write_bytes(b"x")
    def refusal(*a, **k):
        raise failure
    monkeypatch.setattr(mod, "open", refusal, raising=False)
    msg = error(f'crypto.hash_file("{file.as_posix()}")')
    assert piece in msg and "locked.bin" in msg
    without_line = "\n".join(l for l in msg.splitlines() if not l.startswith("║  Line "))
    for leak in ("Errno", "[", str(failure.errno), failure.strerror, type(failure).__name__):
        assert leak not in without_line.replace(file.as_posix(), ""), leak


def test_hash_file_of_a_folder_says_it_is_a_folder(tmp_path):
    msg = error(f'crypto.hash_file("{tmp_path.as_posix()}")')
    assert "is a folder, not a file" in msg


def test_stored_password_has_format_and_iterations():
    # A password with letters that don't exist in hexadecimal: "abc" sometimes
    # showed up by chance in the salt or hash (only 0-9 and a-f) and the test failed (~2%).
    g = run('print(crypto.hash_password("my password"))')
    alg, it, salt, h = g.split("$")
    assert alg == "pbkdf2_sha256" and int(it) >= 600_000
    assert len(salt) == 32 and len(h) == 64
    assert "password" not in g


def test_password_stored_by_another_system_with_the_same_format():
    salt = "00" * 16
    h = hashlib.pbkdf2_hmac("sha256", b"secret", salt.encode(), 1000).hex()
    assert run(f'print(crypto.check_password("secret", "pbkdf2_sha256$1000${salt}${h}"))') == "true"


# ── errors ──────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("src, piece", [
    ("crypto.hash(42)", "must be a text"),
    ("crypto.hash(null)", "null"),
    (f'crypto.sign(1, "{KEY}")', "'message' must be a text"),
    ('crypto.sign("x", "short")', "easy to guess"),
    ('crypto.sign("x", 123)', "'key' must be a text"),
    ('crypto.hash_file("no/exists.bin")', "File not found: no/exists.bin"),
    ("crypto.token(2)", "from 8 to 64 bytes"),
    ('crypto.hash_password("")', "An empty password"),
    ('crypto.check_password("a", "any thing")', "did not come from crypto.hash_password"),
    ("crypto.merkle_root([])", "at least one text"),
    ('crypto.merkle_root(["a", 2])', "'item' must be a text"),
])
def test_errors_explain(src, piece):
    assert piece in error(src)


# ── project rules ───────────────────────────────────────────────────────────

def _code():
    return open(os.path.join(ROOT, "fuji", "stdlib", "crypto.py"), encoding="utf-8").read()


def test_no_broken_algorithm_or_weak_random():
    code = _code()
    for forbidden in ("hashlib.md5", "hashlib.sha1", "md5(", "sha1(", '"md5"', '"sha1"',
                     "import random", "random."):
        assert forbidden not in code.lower()


def test_secret_comparisons_in_constant_time():
    code = _code()
    assert code.count("compare_digest") >= 3


def test_merkle_without_repeated_item_ambiguity():
    a = run('print(crypto.merkle_root(["a", "b", "c"]))')
    b = run('print(crypto.merkle_root(["a", "b", "c", "c"]))')
    assert a != b


def test_merkle_of_one_item_is_not_the_plain_hash():
    # a leaf takes a prefix: the root of ["a"] isn't sha256("a")
    assert run('print(crypto.merkle_root(["a"]))') != hashlib.sha256(b"a").hexdigest()


def test_docs_do_not_deny_what_exists_and_mention_what_is_missing():
    # Encryption and Ed25519 already exist: the docs can't keep saying they don't.
    # What is still missing (a key vault) has to be written down.
    for path in (("tracks", "crypto", "README.md"), ("docs", "goals.md")):
        text = open(os.path.join(ROOT, *path), encoding="utf-8").read().lower()
        assert "does not encrypt yet" not in text, path
        assert "ed25519) is on the way" not in text, path
        assert "vault" in text, path


# ── example ─────────────────────────────────────────────────────────────────

def test_signed_command_example():
    src = open(os.path.join(ROOT, "tracks", "crypto", "examples", "signed-command.fj"),
               encoding="utf-8").read()
    out = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(src).tokenize()).parse())
    lines = out.getvalue().strip().splitlines()
    assert lines[0].startswith("accepted: forward")
    assert lines[2].startswith("refused:  the signature doesn't match")
    assert lines[3].startswith("refused:  counter 1 was already used")
    assert lines[4].startswith("accepted: stop")


@pytest.mark.parametrize("value, kind", [("[1]", "List"), ("Ok(1)", "Ok"), ('{"a": 1}', "Dict")])
def test_type_error_uses_the_fuji_name(value, kind):
    out = error(f"import fuji.crypto as crypto\ncrypto.hash({value})")
    assert f"type {kind}" in out
    assert "list" not in out and "FujiOk" not in out and "dict" not in out


@pytest.mark.parametrize("stored", [
    "pbkdf2_sha256$600000$abcdefabcdefabcd$" + "é" * 64,            # non-ASCII
    "pbkdf2_sha256$999999999999$abcdefabcdefabcd$" + "0" * 64,       # giant iterations
    "pbkdf2_sha256$²$abcdefabcdefabcd$" + "0" * 64,                  # unicode digit
    "pbkdf2_sha256$600000$salt with space$" + "0" * 64,
    "pbkdf2_sha256$0$abcdefabcdefabcd$" + "0" * 64,
    "pbkdf2_sha256$600000$abcdefabcdefabcd$" + "0" * 63,
])
def test_check_password_refuses_tampered_text(stored):
    import time
    start = time.monotonic()
    out = error(f'import fuji.crypto as crypto\ncrypto.check_password("x", "{stored}")')
    assert time.monotonic() - start < 10
    assert "FUJI ERROR" in out and "INTERNAL" not in out
    assert "hash_password" in out


def test_readme_warns_about_the_counter_in_memory():
    text = open(os.path.join(ROOT, "tracks", "crypto", "README.md"), encoding="utf-8").read()
    assert "survive" in text and "restart" in text


# ── encrypting (AES-256-GCM) ────────────────────────────────────────────────

import base64


def _encrypted_bytes(encrypted):
    inside = encrypted.removeprefix("aesgcm$")
    return base64.urlsafe_b64decode(inside + "=" * (-len(inside) % 4))


def _encrypt(text, key=AES_KEY):
    return run(f'print(crypto.encrypt("{text}", "{key}"))')


@pytest.mark.parametrize("text", ["wifi password", "", "Zoë, café and 日本 🚀"])
def test_encrypt_and_decrypt_round_trip(text):
    out = run(f'let c = crypto.encrypt("{text}", "{AES_KEY}")\n'
                f'match crypto.decrypt(c, "{AES_KEY}") {{\n'
                f'    Ok(t) -> print(t == "{text}")\n'
                f'    Err(e) -> print(e)\n'
                f'}}')
    assert out == "true"


def test_encrypted_text_has_a_clear_format_and_does_not_show_the_text():
    c = _encrypt("forward")
    assert c.startswith("aesgcm$") and "forward" not in c
    assert len(_encrypted_bytes(c)) == 12 + len("forward") + 16      # nonce + cifra + tag


def test_encrypt_is_standard_aes_gcm():
    # Another program, with the same library and key, reads the encrypted text.
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    data = _encrypted_bytes(_encrypt("motor on"))
    plain = AESGCM(bytes.fromhex(AES_KEY)).decrypt(data[:12], data[12:], None)
    assert plain == "motor on".encode()


def test_different_nonce_on_each_encrypt():
    outs = [_encrypt("same") for _ in range(20)]
    nonces = {_encrypted_bytes(c)[:12] for c in outs}
    assert len(set(outs)) == 20 and len(nonces) == 20


def test_wrong_key_gives_err_without_detail():
    out = run(f'let c = crypto.encrypt("secret", "{AES_KEY}")\n'
                f'print(crypto.decrypt(c, crypto.generate_key()))')
    assert out.startswith("Err(") and "key is wrong or someone changed" in out
    assert "InvalidTag" not in out and "secret" not in out


@pytest.mark.parametrize("position", [0, 11, 12, 15, -16, -1])   # nonce, cifra e tag
def test_tampered_encrypted_text_gives_err(position):
    data = bytearray(_encrypted_bytes(_encrypt("forward slowly")))
    data[position] ^= 0x01
    tampered = "aesgcm$" + base64.urlsafe_b64encode(bytes(data)).decode().rstrip("=")
    out = run(f'print(crypto.decrypt("{tampered}", "{AES_KEY}"))')
    assert out.startswith("Err(") and "someone changed" in out


@pytest.mark.parametrize("encrypted", [
    "", "garbage", "aesgcm$", "aesgcm$!!!!", "aesgcm$AAAA", "AESGCM$" + "A" * 40,
    "aesgcm$" + "A" * 37,                       # impossible size in base64
    "aesgcm$" + "A" * 40 + "=",                 # different form from the one encrypt writes
])
def test_decrypt_invalid_format_gives_err(encrypted):
    out = run(f'print(crypto.decrypt("{encrypted}", "{AES_KEY}"))')
    assert out.startswith("Err(") and "not a text from crypto.encrypt" in out


def test_decrypt_refuses_non_canonical_base64():
    # The last letter has spare bits: changing only those gives the same bytes,
    # but it isn't the text encrypt wrote, so it is refused.
    c = _encrypt("abcd")                         # 12 + 4 + 16 = 32 bytes: 2 bits left over
    inside = c.removeprefix("aesgcm$")
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
    last = alphabet[alphabet.index(inside[-1]) ^ 1]
    twin = "aesgcm$" + inside[:-1] + last
    assert _encrypted_bytes(twin) == _encrypted_bytes(c)
    assert run(f'print(crypto.decrypt("{twin}", "{AES_KEY}"))').startswith("Err(")


@pytest.mark.parametrize("src, piece", [
    ('crypto.encrypt("x", "short")', "64 hexadecimal characters"),
    (f'crypto.encrypt("x", "{KEY}")', "64 hexadecimal characters"),
    ('crypto.encrypt("x", "' + "g" * 64 + '")', "not hexadecimal"),
    ('crypto.encrypt("x", 42)', "'key' must be a text"),
    (f'crypto.encrypt(42, "{AES_KEY}")', "'text' must be a text"),
    (f'crypto.decrypt(null, "{AES_KEY}")', "'encrypted' must be a text"),
    ('crypto.decrypt("aesgcm$AAAA", "short")', "crypto.generate_key()"),
])
def test_encrypt_bad_inputs_explain(src, piece):
    assert piece in error(src)


# ── key pair (Ed25519) ──────────────────────────────────────────────────────

# RFC 8032, section 7.1, TEST 1 (empty message)
RFC_PRIVATE = "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"
RFC_PUBLIC = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
RFC_SIGNATURE = ("e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
                  "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")


def test_ed25519_official_vector_rfc8032():
    assert run(f'print(crypto.sign_with_private("", "{RFC_PRIVATE}"))') == RFC_SIGNATURE
    assert run(f'print(crypto.check_with_public("", "{RFC_SIGNATURE}", "{RFC_PUBLIC}"))') == "true"


def test_generate_pair_has_private_and_public_in_hex():
    out = run('let pair = crypto.generate_pair()\n'
                'print(type(pair))\nprint(pair.private)\nprint(pair.public)').splitlines()
    kind, private, public = out
    assert kind == "KeyPair"
    for key in (private, public):
        assert len(key) == 64 and int(key, 16) >= 0
    assert private != public


def test_printing_the_pair_hides_the_private_key():
    out = run('let pair = crypto.generate_pair()\nprint(pair)\nprint(pair.private)').splitlines()
    assert out[1] not in out[0] and "private=hidden" in out[0]


def _signed(message="firmware v2"):
    return (f'let pair = crypto.generate_pair()\n'
            f'let sig = crypto.sign_with_private("{message}", pair.private)\n')


def test_valid_signature_checks():
    assert run(_signed() + 'print(crypto.check_with_public("firmware v2", sig, pair.public))') == "true"


def test_signature_has_128_hex_and_is_deterministic():
    out = run(_signed() + 'print(sig)\n'
                'print(sig == crypto.sign_with_private("firmware v2", pair.private))').splitlines()
    assert len(out[0]) == 128 and int(out[0], 16) >= 0 and out[1] == "true"


def test_signature_of_another_message_gives_false():
    assert run(_signed() + 'print(crypto.check_with_public("firmware v3", sig, pair.public))') == "false"


def test_public_key_of_another_pair_gives_false():
    assert run(_signed() + 'print(crypto.check_with_public("firmware v2", sig, '
                             'crypto.generate_pair().public))') == "false"


@pytest.mark.parametrize("sig", [
    "", "zz", "not a signature", "0" * 127, "0" * 129, "0" * 128, "g" * 128,
    RFC_SIGNATURE[:-2] + "00", RFC_SIGNATURE.upper()[:-1] + "!",
])
def test_malformed_signature_gives_false_without_error(sig):
    assert run(f'print(crypto.check_with_public("", "{sig}", "{RFC_PUBLIC}"))') == "false"


def test_uppercase_signature_matches():
    assert run(f'print(crypto.check_with_public("", "{RFC_SIGNATURE.upper()}", '
               f'"{RFC_PUBLIC}"))') == "true"


@pytest.mark.parametrize("src, piece", [
    (f'crypto.check_with_public("x", "{RFC_SIGNATURE}", "short")', "public key must have 64"),
    (f'crypto.check_with_public("x", "{RFC_SIGNATURE}", "{"z" * 64}")', "not hexadecimal"),
    (f'crypto.check_with_public("x", "{RFC_SIGNATURE}", 7)', "'public key' must be a text"),
    (f'crypto.check_with_public("x", 7, "{RFC_PUBLIC}")', "'signature' must be a text"),
    (f'crypto.check_with_public(7, "{RFC_SIGNATURE}", "{RFC_PUBLIC}")', "'message' must be a text"),
    ('crypto.sign_with_private("x", "short")', "private key must have 64"),
    ('crypto.sign_with_private("x", null)', "'private key' must be a text"),
    (f'crypto.sign_with_private(1, "{RFC_PRIVATE}")', "'message' must be a text"),
])
def test_ed25519_bad_inputs_explain(src, piece):
    assert piece in error(src)


def test_pair_has_no_made_up_attribute():
    assert "'secret' does not exist in KeyPair" in error('let pair = crypto.generate_pair()\nprint(pair.secret)')


# ── without the cryptography library ────────────────────────────────────────

@pytest.fixture
def without_cryptography(monkeypatch):
    for name in [n for n in sys.modules if n == "cryptography" or n.startswith("cryptography.")]:
        monkeypatch.setitem(sys.modules, name, None)
    monkeypatch.setitem(sys.modules, "cryptography", None)


@pytest.mark.parametrize("src", [
    f'crypto.encrypt("x", "{AES_KEY}")',
    f'crypto.decrypt("aesgcm$AAAA", "{AES_KEY}")',
    "crypto.generate_pair()",
    f'crypto.sign_with_private("x", "{RFC_PRIVATE}")',
    f'crypto.check_with_public("x", "{RFC_SIGNATURE}", "{RFC_PUBLIC}")',
])
def test_without_cryptography_explains_how_to_install(without_cryptography, src):
    msg = error(src)
    assert "python -m pip install cryptography" in msg
    assert "Traceback" not in msg and "ModuleNotFoundError" not in msg


def test_without_cryptography_the_rest_works(without_cryptography):
    assert run('print(crypto.hash("abc"))').startswith("ba7816bf")
    assert run(f'print(crypto.check_signature("a", crypto.sign("a", "{KEY}"), "{KEY}"))') == "true"


def test_without_cryptography_the_executable_does_not_say_to_use_pip(without_cryptography, monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    msg = error("crypto.generate_pair()")
    assert "pip" not in msg and "releases" in msg


def test_cryptography_only_loads_when_used():
    # The top of the module doesn't import cryptography (otherwise the whole
    # module would break on an installation without it).
    top = _code().split("def _error")[0]
    assert "cryptography" not in top.replace("'cryptography'", "").split('"""')[-1]


# ── firmware example ────────────────────────────────────────────────────────

def test_signed_firmware_example():
    src = open(os.path.join(ROOT, "tracks", "crypto", "examples", "signed-firmware.fj"),
               encoding="utf-8").read()
    out = io.StringIO()
    interp = Interpreter(output=FujiOutput(file=out))
    interp.run(Parser(Lexer(src).tokenize()).parse())
    lines = out.getvalue().strip().splitlines()
    assert lines[0] == "installed: version 2"
    assert lines[1].startswith("refused:   the firmware doesn't match the signed hash")
    assert lines[2].startswith("refused:   the signature doesn't match")
    assert lines[3].startswith("refused:   version 1 is not newer than 2")
    assert lines[4] == "installed: version 3"
    assert interp.test_results and all(interp.test_results)


# ── Merkle proof (1.1) ──────────────────────────────────────────────────────

from fuji.stdlib import crypto as _C


@pytest.mark.parametrize("n", range(1, 12))
def test_merkle_proof_matches_every_item_of_every_list(n):
    items = [f"item {i}" for i in range(n)]
    root = _C.merkle_root(items)
    for i, item in enumerate(items):
        proof = _C.merkle_proof(items, i)
        assert _C.check_merkle_proof(item, proof, root)
        assert not _C.check_merkle_proof(item + "!", proof, root)
        other = _C.merkle_root(items + ["one more"])
        assert not _C.check_merkle_proof(item, proof, other)


def test_merkle_proof_size_is_one_per_level():
    items = [str(i) for i in range(8)]
    assert all(len(_C.merkle_proof(items, i)) == 3 for i in range(8))
    assert _C.merkle_proof(["alone"], 0) == []


def test_tampered_merkle_proof_gives_false():
    items = ["a", "b", "c", "d", "e"]
    root = _C.merkle_root(items)
    proof = _C.merkle_proof(items, 2)
    swapped = [("d" if p[0] == "e" else "e") + p[1:] for p in proof]
    assert not _C.check_merkle_proof("c", swapped, root)
    tampered = list(proof)
    tampered[0] = tampered[0][:-1] + ("0" if tampered[0][-1] != "0" else "1")
    assert not _C.check_merkle_proof("c", tampered, root)
    for garbage in (["x:" + "0" * 64], [42], ["e:" + "0" * 63], ["E:" + "0" * 64]):
        assert not _C.check_merkle_proof("c", garbage, root)
    assert not _C.check_merkle_proof("c", proof * 30, root)    # too long
    assert not _C.check_merkle_proof("c", proof, "not a hash")


def test_merkle_proof_of_an_item_from_another_position_does_not_pass():
    items = ["a", "b", "c", "d"]
    root = _C.merkle_root(items)
    assert not _C.check_merkle_proof("a", _C.merkle_proof(items, 1), root)


def test_merkle_proof_from_fuji():
    out = run('let l = ["ana", "ben", "caio"]\n'
                'let root = crypto.merkle_root(l)\n'
                'let p = crypto.merkle_proof(l, 1)\n'
                'print(len(p), crypto.check_merkle_proof("ben", p, root), '
                'crypto.check_merkle_proof("caio", p, root))')
    assert out == "2 true false"


@pytest.mark.parametrize("src, piece", [
    ('crypto.merkle_proof([], 0)', "at least one text"),
    ('crypto.merkle_proof(["a"], 1)', "outside the list"),
    ('crypto.merkle_proof(["a"], -1)', "outside the list"),
    ('crypto.merkle_proof(["a"], 0.5)', "whole number"),
    ('crypto.merkle_proof(["a"], true)', "whole number"),
    ('crypto.merkle_proof(["a", 3], 0)', "must be a text"),
    ('crypto.check_merkle_proof("a", "e:00", "r")', "must be a list"),
])
def test_merkle_proof_errors_explain(src, piece):
    assert piece in error(src)


# ── encrypt with a password (1.1) ───────────────────────────────────────────

PASSWORD = "horse battery staple"


@pytest.fixture(scope="module")
def stored():
    return _C.encrypt_with_password("the private key", PASSWORD)


def test_encrypt_with_password_round_trip(stored):
    assert stored.startswith("scrypt$17$8$1$")
    r = _C.decrypt_with_password(stored, PASSWORD)
    assert type(r).__name__ == "FujiOk" and r.value == "the private key"


def test_encrypt_with_password_uses_standard_scrypt_and_aes_gcm(stored):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    header, body = stored.rsplit("$", 1)
    salt = _C._from_b64(header.split("$")[4])
    data = _C._from_b64(body)
    k = hashlib.scrypt(PASSWORD.encode(), salt=salt, n=2 ** 17, r=8, p=1, maxmem=256 * 2 ** 20, dklen=32)
    assert AESGCM(k).decrypt(data[:12], data[12:], header.encode()) == b"the private key"


def test_wrong_password_gives_err(stored):
    r = _C.decrypt_with_password(stored, PASSWORD + "x")
    assert type(r).__name__ == "FujiErr" and "password is wrong" in r.value


def test_any_changed_letter_gives_err(stored):
    header, body = stored.rsplit("$", 1)
    middle = len(body) // 2
    tampered = header + "$" + body[:middle] + ("A" if body[middle] != "A" else "B") + body[middle + 1:]
    assert type(_C.decrypt_with_password(tampered, PASSWORD)).__name__ == "FujiErr"
    # cost changed in the header: the key changes and the GCM seal covers the header too
    assert type(_C.decrypt_with_password(stored.replace("$17$", "$16$", 1), PASSWORD)).__name__ == "FujiErr"


@pytest.mark.parametrize("text", [
    "aesgcm$abc", "scrypt$17$8$1$short$abc", "", "scrypt$30$8$1$" + "A" * 22 + "$" + "A" * 40,
    "scrypt$17$99$1$" + "A" * 22 + "$" + "A" * 40,
])
def test_text_not_from_encrypt_with_password_gives_err_fast(text):
    assert type(_C.decrypt_with_password(text, PASSWORD)).__name__ == "FujiErr"


def test_encrypt_with_password_changes_every_time():
    assert _C.encrypt_with_password("x", PASSWORD) != _C.encrypt_with_password("x", PASSWORD)


def test_short_password_gives_error():
    assert "at least 8" in error('crypto.encrypt_with_password("x", "1234")')


def test_encrypt_with_password_from_fuji():
    out = run(f'let g = crypto.encrypt_with_password("hello", "{PASSWORD}")\n'
                f'print(crypto.decrypt_with_password(g, "{PASSWORD}"), '
                f'type(crypto.decrypt_with_password(g, "some other password")))')
    assert out == 'Ok("hello") Err'


# ── contribution ledger example (1.1) ───────────────────────────────────────

def test_contribution_ledger_example():
    src = open(os.path.join(ROOT, "tracks", "crypto", "examples", "contribution-ledger.fj"),
               encoding="utf-8").read()
    out = io.StringIO()
    interp = Interpreter(output=FujiOutput(file=out))
    interp.run(Parser(Lexer(src).tokenize()).parse())
    lines = [l for l in out.getvalue().strip().splitlines() if not l.strip().startswith("test ")]
    assert lines == [
        "original ledger: OK, 3 entries",
        "swapped work: REFUSED, entry 2: the signature doesn't match the author's key",
        "in Ana's name: REFUSED, entry 2: the signature doesn't match the author's key",
        "middle entry deleted: REFUSED, entry 2: number out of order (got 3)",
        "same contribution again: REFUSED, entry 4: this contribution by this author was already counted",
        "last one cut, no closing: OK, 2 entries",
        "last one cut, with closing: REFUSED, the ledger doesn't match the closing "
        "(3 entries): something was cut or changed",
        "does a wrong password open the vault? false",
        "Ben's proof: 2 hashes, does it match? true",
        "same proof with the swapped entry, does it match? false",
    ]
    assert len(interp.test_results) == 7 and all(interp.test_results)
