"""
fuji/stdlib/crypto.py: cryptography for engineering

Pieces every connected system needs: checking that a file (firmware, for example)
was not changed, making sure a command came from someone who has the key, storing
passwords the right way and generating random secrets.

In Fuji:
    import fuji.crypto as crypto

    crypto.hash("text")                        // SHA-256 in hexadecimal
    crypto.hash_file("firmware.bin")           // SHA-256 of the file

    let key = crypto.generate_key()            // 64 random hex characters
    let sig = crypto.sign("forward", key)      // HMAC-SHA256
    crypto.check_signature("forward", sig, key)      // true

    let stored = crypto.hash_password("my password")
    crypto.check_password("my password", stored)     // true

    crypto.token()                             // short random secret
    crypto.equal(a, b)                         // compares without leaking time
    let root = crypto.merkle_root(["a", "b", "c"])   // one fingerprint of many items
    let p = crypto.merkle_proof(["a", "b", "c"], 1)  // proof that "b" is there
    crypto.check_merkle_proof("b", p, root)          // true, without the list

    let hidden = crypto.encrypt("wi-fi password", key)   // AES-256-GCM
    crypto.decrypt(hidden, key)                          // Ok("wi-fi password")
    let kept = crypto.encrypt_with_password(pair.private, "a phrase I remember")  // scrypt
    crypto.decrypt_with_password(kept, "a phrase I remember")                     // Ok(private)

    let pair = crypto.generate_pair()                    // Ed25519
    let s = crypto.sign_with_private("firmware v2", pair.private)
    crypto.check_with_public("firmware v2", s, pair.public)   // true

Design rules:
  - Only standard algorithms and audited libraries (hashlib, hmac and secrets from
    Python itself; AES-GCM and Ed25519 come from the 'cryptography' library).
    No invented ciphers: homemade cryptography is the surest way to have a flaw.
  - 'cryptography' is only loaded when encryption or the key pair is used. Without
    it the rest of the module works, and these functions explain how to install it.
  - MD5 and SHA-1 are not offered on purpose: they are broken.
  - Every comparison of secrets takes constant time.
  - A hash and a signature do NOT hide the message: whoever intercepts it reads all of
    it. They prove that nobody changed it and who sent it. To hide it, use encrypt.
  - Decrypting and checking don't say WHY they failed (wrong key or changed text):
    that detail would only help an attacker.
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
from ..legacy import add_old_names as _add_old_names

_PASSWORD_ITERATIONS = 600_000      # PBKDF2-SHA256, as OWASP recommends (2023)
_MIN_KEY_SIZE = 16
_MAX_ITERATIONS = 2_000_000      # a tampered stored text can't freeze the program
_STORED_FORMAT = _re.compile(r"pbkdf2_sha256\$([0-9]{1,7})\$([0-9a-f]{16,64})\$([0-9a-f]{64})")
_ENCRYPTED_PREFIX = "aesgcm$"     # formato: aesgcm$ + base64url(nonce + cifra + tag)
_NONCE_SIZE = 12             # bytes, the GCM default
_TAG_SIZE = 16               # bytes
_HEX_64 = _re.compile(r"[0-9a-fA-F]{64}")
_HEX_128 = _re.compile(r"[0-9a-fA-F]{128}")
_BASE64_URL = _re.compile(r"[A-Za-z0-9_-]+")


def _error(*lines):
    body = "\n".join(f"║  {l}" for l in lines)
    return RuntimeError(
        ("\n"
         "╔══ FUJI ERROR — Crypto ════════════════════\n"
         "{0}\n"
         "╚═══════════════════════════════════════════").format(body)
    )


def _text(value, name, example):
    if isinstance(value, str):
        return value
    raise _error("'{0}' must be a text, but got {1}.".format(name, _describe(value)),
                "Example: {0}".format(example))


def _describe(value):
    if value is None or type(value).__name__ == "FujiNull":
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return "the number {0}".format(value)
    from fuji.interpreter import kind_name
    return "a value of type {0}".format(kind_name(value))


def _key(key):
    key = _text(key, "key", "crypto.sign(message, crypto.generate_key())")
    if len(key) < _MIN_KEY_SIZE:
        raise _error("The key has only {0} characters: it is easy to guess.".format(len(key)),
                    "Use at least {0}. The best is crypto.generate_key().".format(_MIN_KEY_SIZE))
    return key.encode("utf-8")


# ── Hash ─────────────────────────────────────────────────────────────────────

def hash(text):
    """SHA-256 of the text, in hexadecimal (64 characters)."""
    t = _text(text, "text", 'crypto.hash("abc")  // for a number: crypto.hash(str(42))')
    return _hashlib.sha256(t.encode("utf-8")).hexdigest()


def normalize(text):
    """The text in Unicode NFC: the same name always has the same bytes.

    "Zoë" may come with the ë as one character or as e + a separate accent; both look
    the same but give different hashes. Normalize before hashing, signing or comparing
    a name.
    """
    import unicodedata
    t = _text(text, "text", 'crypto.normalize("Zoë")')
    return unicodedata.normalize("NFC", t)


def hash_file(path):
    """SHA-256 of the contents of a file, read in pieces (fine for large files)."""
    c = _text(path, "path", 'crypto.hash_file("firmware.bin")')
    if _os.path.isdir(c):
        raise _error("{0} is a folder, not a file.".format(c),
                    "A hash is for one file. For a folder, hash each file.")
    if not _os.path.isfile(c):
        raise _error("File not found: {0}".format(c),
                    "Check the path. A relative path starts in the folder where you ran fuji.")
    h = _hashlib.sha256()
    try:
        with open(c, "rb") as f:
            for piece in iter(lambda: f.read(1 << 16), b""):
                h.update(piece)
    except FileNotFoundError:                # gone between the check and the read
        raise _error("File not found: {0}".format(c),
                    "It existed a moment ago: check if another program deleted or moved it.") from None
    except PermissionError:
        raise _error("No permission to read {0}.".format(c),
                    ("The file exists, but the system does not let this program read it. Check "
                     "the permissions or if another program has it open.")) from None
    except OSError:                          # the system's own text can be in any language: we don't show it
        raise _error("The system did not allow reading {0}.".format(c),
                    "Check if the file is on a disk, USB drive or network folder that went away.") from None
    return h.hexdigest()


def equal(a, b):
    """Compares two texts in constant time (does not leak how much of them matches)."""
    a = _text(a, "a", "crypto.equal(received_hash, expected_hash)")
    b = _text(b, "b", "crypto.equal(received_hash, expected_hash)")
    return _hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


# ── Signature (HMAC) ─────────────────────────────────────────────────────────

def sign(message, key):
    """HMAC-SHA256: proves the message came from someone who has the key and did not change."""
    m = _text(message, "message", 'crypto.sign("forward", key)')
    return _hmac.new(_key(key), m.encode("utf-8"), _hashlib.sha256).hexdigest()


def check_signature(message, signature, key):
    m = _text(message, "message", "crypto.check_signature(message, signature, key)")
    s = _text(signature, "signature", "crypto.check_signature(message, signature, key)")
    expected = _hmac.new(_key(key), m.encode("utf-8"), _hashlib.sha256).hexdigest()
    return _hmac.compare_digest(expected.encode("ascii"), s.encode("utf-8"))


# ── Random secrets ───────────────────────────────────────────────────────────

def generate_key():
    """256 random bits from the operating system, in hexadecimal."""
    return _secrets.token_hex(32)


def token(size=16):
    """A random secret in hexadecimal; size in bytes (8 to 64)."""
    if not isinstance(size, int) or isinstance(size, bool) or not 8 <= size <= 64:
        raise _error("The token size goes from 8 to 64 bytes, but got {0}.".format(_describe(size)),
                    "Example: crypto.token(16)  // 32 characters")
    return _secrets.token_hex(size)


# ── Passwords ────────────────────────────────────────────────────────────────

def hash_password(password):
    """Turns the password into something safe to store (PBKDF2-SHA256 with salt).

    Never store the password itself, nor a plain hash of it: with a plain hash an
    attacker tries billions of passwords per second. PBKDF2 with a salt and many
    rounds makes each try slow and prevents the use of ready-made tables.
    """
    s = _text(password, "password", 'crypto.hash_password("my password")')
    if not s:
        raise _error("An empty password can't be stored.")
    salt = _secrets.token_hex(16)
    h = _hashlib.pbkdf2_hmac("sha256", s.encode("utf-8"), salt.encode("ascii"), _PASSWORD_ITERATIONS)
    return f"pbkdf2_sha256${_PASSWORD_ITERATIONS}${salt}${h.hex()}"


def check_password(password, stored):
    s = _text(password, "password", "crypto.check_password(typed_password, stored)")
    g = _text(stored, "stored", "crypto.check_password(typed_password, stored)")
    format_ = _STORED_FORMAT.fullmatch(g)
    if not format_:
        raise _error("This text did not come from crypto.hash_password (or it was changed).",
                    "Store the result of hash_password and pass it here in full.")
    iterations, salt, expected = format_.groups()
    if not 1 <= int(iterations) <= _MAX_ITERATIONS:
        raise _error(("The stored text asks for {0} iterations, outside what is acceptable (1 to "
                     "{1}).").format(int(iterations), _MAX_ITERATIONS),
                    "Either it was changed, or it did not come from crypto.hash_password.")
    h = _hashlib.pbkdf2_hmac("sha256", s.encode("utf-8"), salt.encode("ascii"), int(iterations))
    return _hmac.compare_digest(h.hex().encode("ascii"), expected.encode("ascii"))


# ── Merkle ───────────────────────────────────────────────────────────────────

def _h(prefix, data):
    return _hashlib.sha256(prefix + data).hexdigest()


def merkle_root(items):
    """One fingerprint (hash) that stands for a whole list of items.

    If any item, the order or the count changes, the root changes. It can check a
    whole folder at once (put the hash of each file in the list). Leaves and nodes
    get different prefixes, and an item without a pair goes up alone instead of being
    repeated, so ["a","b","c"] and ["a","b","c","c"] give different roots.
    """
    if not isinstance(items, list) or not items:
        raise _error("merkle_root takes a list with at least one text.",
                    'Example: crypto.merkle_root(["a", "b", "c"])')
    level = [_h(b"\x00", _text(i, "item", 'crypto.merkle_root(["a", "b"])').encode("utf-8"))
             for i in items]
    while len(level) > 1:
        next_one = []
        for i in range(0, len(level) - 1, 2):
            next_one.append(_h(b"\x01", (level[i] + level[i + 1]).encode("ascii")))
        if len(level) % 2:
            next_one.append(level[-1])
        level = next_one
    return level[0]


_PROOF_STEP = _re.compile(r"[lred]:[0-9a-f]{64}")
_MAX_PROOF_STEPS = 64          # 64 levels = 2^64 items; more than that is garbage


def merkle_proof(items, index):
    """The proof that items[index] is in the root, without the whole list.

    It is the list of "sibling" hashes on the way from the leaf to the root, each one
    with its side: "l:<hash>" (left) or "r:<hash>" (right). Whoever has only the root,
    the item and the proof checks it with check_merkle_proof. Same rules as
    merkle_root: an item without a pair goes up alone, with no step.
    """
    ex = "crypto.merkle_proof(list, 0)"
    if not isinstance(items, list) or not items:
        raise _error("merkle_proof takes a list with at least one text.",
                    "Example: {0}".format(ex))
    if not isinstance(index, int) or isinstance(index, bool):
        raise _error("The index must be a whole number, but got {0}.".format(_describe(index)),
                    "Example: {0}  // the first item is 0".format(ex))
    if not 0 <= index < len(items):
        raise _error("The index {0} is outside the list, which has {1} items.".format(index, len(items)),
                    "It goes from 0 to {0}.".format(len(items) - 1))
    level = [_h(b"\x00", _text(i, "item", ex).encode("utf-8")) for i in items]
    i = index
    proof = []
    while len(level) > 1:
        if i % 2:
            proof.append("l:" + level[i - 1])
        elif i + 1 < len(level):
            proof.append("r:" + level[i + 1])
        next_one = []
        for j in range(0, len(level) - 1, 2):
            next_one.append(_h(b"\x01", (level[j] + level[j + 1]).encode("ascii")))
        if len(level) % 2:
            next_one.append(level[-1])
        level = next_one
        i //= 2
    return proof


def check_merkle_proof(item, proof, root):
    """true if the item, with this proof, gets to exactly this root.

    A damaged proof (a step in the wrong format, too long) gives false, same as a
    forged one. It proves the item IS in the list, not at which position nor how many
    items the list has.
    """
    ex = "crypto.check_merkle_proof(item, proof, root)"
    t = _text(item, "item", ex)
    r = _text(root, "root", ex)
    if not isinstance(proof, list):
        raise _error("The proof must be a list, but got {0}.".format(_describe(proof)),
                    "Use the list that came from crypto.merkle_proof(items, index).")
    if len(proof) > _MAX_PROOF_STEPS:
        return False
    h = _h(b"\x00", t.encode("utf-8"))
    for step in proof:
        if not isinstance(step, str) or not _PROOF_STEP.fullmatch(step):
            return False
        sibling = step[2:]
        pair = sibling + h if step[0] in "le" else h + sibling   # "e" e "d": provas antigas
        h = _h(b"\x01", pair.encode("ascii"))
    return _hmac.compare_digest(h.encode("ascii"), r.encode("utf-8"))


# ── Audited library (cryptography), loaded only when needed ─────────────────

def _cryptography():
    """Loads the 'cryptography' library when it is used.

    It is in here (and not at the top of the file) so that hash, HMAC, passwords and
    Merkle keep working on an installation that does not have it.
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
            raise _error("This fuji.exe was built without the 'cryptography' library,",
                        "which Fuji uses to encrypt and to sign with a key pair.",
                        "Get the newest version at https://github.com/NovaDev27/fuji/releases") from None
        raise _error("To encrypt and to sign with a key pair, Fuji uses the audited",
                    "library 'cryptography', which is not installed in this Python.",
                    "Install it with:  python -m pip install cryptography",
                    "(hash, signing with a key, passwords and Merkle work without it)") from None
    return _SimpleNamespace(AESGCM=AESGCM, InvalidTag=InvalidTag,
                            InvalidSignature=InvalidSignature, serialization=serialization,
                            Scrypt=Scrypt,
                            Ed25519PrivateKey=Ed25519PrivateKey,
                            Ed25519PublicKey=Ed25519PublicKey)


def _hex_32_bytes(value, name, example, source):
    """A text with exactly 64 hexadecimal characters -> 32 bytes."""
    v = _text(value, name, example)
    if not _HEX_64.fullmatch(v):
        raise _error("The {0} must have 64 hexadecimal characters (0-9 and a-f),".format(name),
                    "but got a text with {0} characters".format(len(v))
                    + ("." if len(v) != 64 else " with a character that is not hexadecimal."),
                    "Use the one that comes from {0}.".format(source))
    return bytes.fromhex(v)


def _ok(value):
    from fuji.interpreter import FujiOk
    return FujiOk(value)


def _err(reason):
    from fuji.interpreter import FujiErr
    return FujiErr(reason)


# ── Encrypting (AES-256-GCM) ─────────────────────────────────────────────────

def encrypt(text, key):
    """Hides the text with AES-256-GCM. Only someone with the key can read it.

    The result is a text "aesgcm$..." that can be stored or sent over the radio. Each
    call draws a new nonce (12 bytes), so encrypting the same thing twice gives
    different results and an eavesdropper can't tell it was repeated. GCM also adds a
    seal (tag): if anyone changes the encrypted text, decrypt refuses it.
    """
    t = _text(text, "text", 'crypto.encrypt("wifi password", key)')
    c = _cryptography()
    k = _hex_32_bytes(key, "key", "crypto.encrypt(text, crypto.generate_key())",
                         "crypto.generate_key()")
    nonce = _secrets.token_bytes(_NONCE_SIZE)
    body = c.AESGCM(k).encrypt(nonce, t.encode("utf-8"), None)
    return _ENCRYPTED_PREFIX + _base64.urlsafe_b64encode(nonce + body).decode("ascii").rstrip("=")


def decrypt(encrypted, key):
    """Ok(text) if the key is right and nobody changed it; otherwise Err(reason)."""
    s = _text(encrypted, "encrypted", "crypto.decrypt(encrypted, key)")
    c = _cryptography()
    k = _hex_32_bytes(key, "key", "crypto.decrypt(encrypted, key)",
                         "crypto.generate_key()")
    bad_format = _err(("This is not a text from crypto.encrypt (the start 'aesgcm$' is missing, "
                         "or it was cut in the middle)."))
    if not s.startswith(_ENCRYPTED_PREFIX):
        return bad_format
    core = s[len(_ENCRYPTED_PREFIX):]
    if not _BASE64_URL.fullmatch(core):
        return bad_format
    try:
        data = _base64.urlsafe_b64decode(core + "=" * (-len(core) % 4))
    except (ValueError, _binascii.Error):
        return bad_format
    # Only accepts the exact form encrypt writes: the last letter of base64 has spare bits, and
    # without this check two different texts would give the same bytes.
    if _base64.urlsafe_b64encode(data).decode("ascii").rstrip("=") != core:
        return bad_format
    if len(data) < _NONCE_SIZE + _TAG_SIZE:
        return bad_format
    try:
        plain = c.AESGCM(k).decrypt(data[:_NONCE_SIZE], data[_NONCE_SIZE:], None)
        return _ok(plain.decode("utf-8"))
    except (c.InvalidTag, UnicodeDecodeError):
        # We don't say which of the two: telling would help an attacker.
        return _err("Could not decrypt: the key is wrong or someone changed the encrypted text.")


# ── Encrypting with a password (scrypt + AES-256-GCM) ───────────────────────

_PASSWORD_PREFIX = "scrypt"
_SCRYPT_LOG_N, _SCRYPT_R, _SCRYPT_P = 17, 8, 1    # OWASP: N=2^17, r=8, p=1 (128 MiB)
_SCRYPT_MAX_LOG_N = 18                            # a tampered text can't eat all the memory
_PASSWORD_MIN = 8
_PASSWORD_FORMAT = _re.compile(r"scrypt\$([0-9]{1,2})\$([0-9]{1,2})\$([0-9])\$([A-Za-z0-9_-]{22})\$([A-Za-z0-9_-]+)")


def _b64(data):
    return _base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _from_b64(text):
    """bytes, or None if the text is not the exact form _b64 writes."""
    try:
        data = _base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
    except (ValueError, _binascii.Error):
        return None
    return data if _b64(data) == text else None


def _key_from_password(c, password, salt, log_n, r, p):
    return c.Scrypt(salt=salt, length=32, n=2 ** log_n, r=r, p=p).derive(password.encode("utf-8"))


def encrypt_with_password(text, password):
    """Hides the text with a password a person can remember.

    The password becomes an AES-256 key through scrypt (with a random salt and a high
    memory cost, so that guessing is expensive), and the text is encrypted with
    AES-256-GCM. It is a way to keep the private key of a pair in a file.
    The result is a text "scrypt$..." that carries the salt and the cost used.
    """
    ex = 'crypto.encrypt_with_password(pair.private, "a long password")'
    t = _text(text, "text", ex)
    s = _text(password, "password", ex)
    if len(s) < _PASSWORD_MIN:
        raise _error("The password has only {0} characters: it is easy to guess.".format(len(s)),
                    "Use at least {0}. A whole sentence is even better.".format(_PASSWORD_MIN))
    c = _cryptography()
    salt = _secrets.token_bytes(16)
    head = f"{_PASSWORD_PREFIX}${_SCRYPT_LOG_N}${_SCRYPT_R}${_SCRYPT_P}${_b64(salt)}"
    k = _key_from_password(c, s, salt, _SCRYPT_LOG_N, _SCRYPT_R, _SCRYPT_P)
    nonce = _secrets.token_bytes(_NONCE_SIZE)
    body = c.AESGCM(k).encrypt(nonce, t.encode("utf-8"), head.encode("ascii"))
    return head + "$" + _b64(nonce + body)


def decrypt_with_password(encrypted, password):
    """Ok(text) if the password is right and nobody changed it; otherwise Err(reason)."""
    ex = "crypto.decrypt_with_password(encrypted, password)"
    t = _text(encrypted, "encrypted", ex)
    s = _text(password, "password", ex)
    c = _cryptography()
    format_ = _PASSWORD_FORMAT.fullmatch(t)
    bad_format = _err(("This is not a text from crypto.encrypt_with_password (the start "
                         "'scrypt$' is missing, or it was cut in the middle)."))
    if not format_:
        return bad_format
    log_n, r, p = (int(x) for x in format_.group(1, 2, 3))
    if not (10 <= log_n <= _SCRYPT_MAX_LOG_N and 1 <= r <= 16 and 1 <= p <= 4):
        return _err(("The text asks for a scrypt cost outside what is acceptable: either it was "
                     "changed, or it did not come from crypto.encrypt_with_password."))
    salt = _from_b64(format_.group(4))
    data = _from_b64(format_.group(5))
    if salt is None or len(salt) != 16 or data is None or len(data) < _NONCE_SIZE + _TAG_SIZE:
        return bad_format
    head = t[:t.rindex("$")]
    k = _key_from_password(c, s, salt, log_n, r, p)
    try:
        plain = c.AESGCM(k).decrypt(data[:_NONCE_SIZE], data[_NONCE_SIZE:],
                                    head.encode("ascii"))
        return _ok(plain.decode("utf-8"))
    except (c.InvalidTag, UnicodeDecodeError):
        return _err("Could not decrypt: the password is wrong or someone changed the encrypted text.")


# ── Key pair (Ed25519) ───────────────────────────────────────────────────────

class KeyPair:
    """A private key (signs, stays hidden) and a public one (checks, can be shared)."""

    __slots__ = ("private", "public")

    def __init__(self, private, public):
        self.private = private
        self.public = public

    def __str__(self):
        # print(pair) does not show the private key: secrets don't end up in a log by accident.
        return "KeyPair(public={0}, private=hidden)".format(self.public)

    __repr__ = __str__


def generate_pair():
    """A new Ed25519 pair: pair.private and pair.public, 64 hex characters each."""
    c = _cryptography()
    priv = c.Ed25519PrivateKey.generate()
    raw = c.serialization.Encoding.Raw
    private = priv.private_bytes(raw, c.serialization.PrivateFormat.Raw,
                                 c.serialization.NoEncryption()).hex()
    public = priv.public_key().public_bytes(raw, c.serialization.PublicFormat.Raw).hex()
    return KeyPair(private, public)


def sign_with_private(message, private):
    """An Ed25519 signature (128 hex characters). Only the private key can make it."""
    m = _text(message, "message", "crypto.sign_with_private(message, pair.private)")
    c = _cryptography()
    k = _hex_32_bytes(private, "private key",
                         "crypto.sign_with_private(message, pair.private)",
                         "crypto.generate_pair() (the .private)")
    return c.Ed25519PrivateKey.from_private_bytes(k).sign(m.encode("utf-8")).hex()


def check_with_public(message, signature, public):
    """true if the signature is of this message and was made with the private key of the pair.

    A damaged signature (wrong size, a letter that is not hex) gives false, same as a
    forged one: for whoever checks, both mean "do not accept".
    """
    ex = "crypto.check_with_public(message, signature, pair.public)"
    m = _text(message, "message", ex)
    s = _text(signature, "signature", ex)
    c = _cryptography()
    k = _hex_32_bytes(public, "public key", ex, "crypto.generate_pair() (the .public)")
    try:
        key = c.Ed25519PublicKey.from_public_bytes(k)
    except ValueError:
        raise _error("This public key has the right size, but it is not a valid Ed25519 key.",
                    "Use the .public that came from crypto.generate_pair().") from None
    if not _HEX_128.fullmatch(s):
        return False
    try:
        key.verify(bytes.fromhex(s), m.encode("utf-8"))
        return True
    except c.InvalidSignature:
        return False


MODULE = {
    "hash": hash,
    "hash_file": hash_file,
    "normalize": normalize,
    "equal": equal,
    "sign": sign,
    "check_signature": check_signature,
    "generate_key": generate_key,
    "token": token,
    "hash_password": hash_password,
    "check_password": check_password,
    "merkle_root": merkle_root,
    "merkle_proof": merkle_proof,
    "check_merkle_proof": check_merkle_proof,
    "encrypt": encrypt,
    "decrypt": decrypt,
    "encrypt_with_password": encrypt_with_password,
    "decrypt_with_password": decrypt_with_password,
    "generate_pair": generate_pair,
    "sign_with_private": sign_with_private,
    "check_with_public": check_with_public,
}

_add_old_names(globals())          # names from before 2.0 (fuji/legacy.py)
