# Crypto track: security for people who build connected things

> **The language on one page:** [Fuji on one page](../../docs/reference.md) has all
> the syntax (variables, functions, `type`, `Result`, tests, units) with examples
> that run. Keep it open on the side.
> Never programmed before? Start with [Getting started](../../docs/getting-started.md).

Robots, sensors, drones and boards that talk by radio or over the network share a
problem: **anyone can listen and anyone can transmit**. This track teaches the pieces
that solve it, using only standard algorithms and an audited library.

```fuji
import fuji.crypto as crypto

let key = crypto.generate_key()                   // 256 random bits
let sig = crypto.sign("forward", key)             // HMAC-SHA256
print(crypto.check_signature("forward", sig, key))   // true
print(crypto.check_signature("turn", sig, key))      // false: someone changed it

let encrypted = crypto.encrypt("wi-fi password", key)      // AES-256-GCM
print(crypto.decrypt(encrypted, key))                      // Ok("wi-fi password")

let pair = crypto.generate_pair()                          // Ed25519
let s = crypto.sign_with_private("firmware v2", pair.private)
print(crypto.check_with_public("firmware v2", s, pair.public))   // true
```

## What is here

| File | What it is |
|---|---|
| `examples/signed-command.fj` | A control center drives the simulated robot by radio. The robot only obeys a signed command with a new counter: it refuses the command changed by an intruder and the old command sent again (replay attack). |
| `examples/signed-firmware.fj` | A firmware update signed with a key pair (Ed25519). The robot only has the public key: it checks the manufacturer's announcement, the firmware hash and the version, and refuses swapped firmware, an announcement signed by another pair and an old version (downgrade). It has 5 native tests at the end. |
| `examples/contribution-ledger.fj` | A robotics club records who contributed what. Each member signs their own entry (Ed25519), each entry points to the hash of the previous one and the coordinator signs the closing of the period (count + Merkle root). It refuses swapped work, a signature in someone else's name, a deleted entry, a contribution counted twice and a ledger cut at the end. Ana's key is stored with a password, and Ben proves his contribution with only the root (Merkle proof). It has 7 native tests at the end. |
| `examples/ledger-format-1.fj` | The same ledger in [format 1](ledger-format.md): each entry is a line of canonical JSON, written to `club-ledger.jsonl`. Now the coordinator **enrolls** each member's key, and a contribution from a key that isn't enrolled doesn't count (in the previous example, generating a pair and signing was enough). It has revocation of a lost key, a change of the coordinator's key and the closing inside the ledger, with the root published outside. It refuses 8 frauds. It has 9 native tests at the end. |
| `ledger-format.md` | The specification of format 1: fields, canonical form, signature, checking rules and Merkle. |
| `verifier/verify_ledger.py` | Reference verifier in Python (only the standard library + `cryptography`): checks a ledger without Fuji. Fuji and the verifier are tested together and have to agree on every ledger. |
| `examples/crypto_tests.fj` | 20 native tests: official SHA-256, signatures, keys, passwords, Merkle, encryption and key pairs. |

The examples come with Fuji. Get them once and go into the folder:

```bash
fuji examples
cd fuji-examples
```

You don't need to clone anything from GitHub. (If you already cloned the Fuji source
code you can run from its folder: the paths are the same.) Then:

```bash
fuji tracks/crypto/examples/signed-command.fj
# accepted: forward  -> robot at x = 0.8 m
# accepted: forward  -> robot at x = 1.1 m
# refused:  the signature doesn't match: someone changed the message or doesn't have the key
# refused:  counter 1 was already used: it is a repeated message
# accepted: stop  -> robot at x = 1.1 m

fuji tracks/crypto/examples/signed-firmware.fj
# installed: version 2
# refused:   the firmware doesn't match the signed hash: someone changed it
# refused:   the signature doesn't match: it wasn't the manufacturer who signed
# refused:   version 1 is not newer than 2: downgrade
# installed: version 3

fuji tracks/crypto/examples/contribution-ledger.fj
# original ledger: OK, 3 entries
# swapped work: REFUSED, entry 2: the signature doesn't match the author's key
# ... and 8 more lines, one for each fraud attempt and proof, then the tests

fuji tracks/crypto/examples/ledger-format-1.fj
# club ledger (read from the file): OK, 13 entries
# intruder enrolls themselves: REFUSED, entry 4: the signature doesn't match the coordinator's key
# ... and 11 more lines

python tracks/crypto/verifier/verify_ledger.py club-ledger.jsonl
# OK, 13 entries, 3 active members; last closing at entry 13

fuji --test tracks/crypto/examples
# 4 suites, 41 cases, 0 failures
```

## The API (`import fuji.crypto as crypto`)

**Integrity: "did anyone change this?"**
- `crypto.hash(text)`: SHA-256 in hexadecimal (64 characters).
- `crypto.hash_file(path)`: SHA-256 of a file, read in pieces. Good for checking firmware before writing it.
- `crypto.normalize(text)`: the text in Unicode NFC. "Zoë" can arrive with the `ë` as one character or as `e` + a separate accent; on screen it is the same, but the hash changes. Normalize names and text before hashing or signing.
- `crypto.merkle_root(list)`: a single hash that represents a whole list (for example, the hashes of every file in a folder). If an item, the order or the count changes, the root changes.
- `crypto.merkle_proof(list, index)`: the proof that `list[index]` is in the root, a short list of hashes (one per level: 10 hashes for a thousand items). Whoever only has the root can check it without the whole list.
- `crypto.check_merkle_proof(item, proof, root)`: `true` or `false`. A broken proof gives `false`. It proves that the item **is** in the list, not at which position or how many items the list has: for that, publish the count along with the root, like the closing in `contribution-ledger.fj`.
- `crypto.equal(a, b)`: compares two texts in constant time. Use it to compare hashes and tokens.

**Authenticity: "did it come from someone who has the key?"**
- `crypto.sign(message, key)`: HMAC-SHA256.
- `crypto.check_signature(message, signature, key)`: `true` or `false`, in constant time.
- A key with fewer than 16 characters is an error. The right one is `crypto.generate_key()`.

**Signing with a key pair (Ed25519): "did it come from the manufacturer?"**
- `crypto.generate_pair()`: a new pair. `pair.private` signs and is kept safe; `pair.public` only checks and can be spread around (stored in every robot, published on the website). Both are 64 hex characters. `print(pair)` shows only the public one, on purpose.
- `crypto.sign_with_private(message, pair.private)`: a signature with 128 hex characters.
- `crypto.check_with_public(message, signature, pair.public)`: `true` or `false`. A broken signature or one from another message gives `false`, never an error. A public key of the wrong size gives an error that explains.
- **Which one to use:** HMAC (`sign`) when both ends are yours and can share a key. A key pair when many devices check and only one can sign: opening a robot and taking its public key doesn't let anyone sign.

**Hiding: "only someone with the key can read it"**
- `crypto.encrypt(text, key)`: AES-256-GCM. The key comes from `crypto.generate_key()` (64 hex characters = 32 bytes); anything else is an error. You get a text `aesgcm$...` (a random 12-byte nonce + encrypted text + a 16-byte seal, in URL-safe base64). Encrypting the same thing twice gives different results.
- `crypto.decrypt(encrypted, key)`: `Ok(text)` if the key is right and nobody changed it; `Err(reason)` if the key is wrong, if a single letter was changed or if the text didn't come from `encrypt`. The reason doesn't say which of the first two it was: that would only help an attacker.

**Secrets and passwords**
- `crypto.generate_key()`: 256 bits from the operating system's secure generator.
- `crypto.token(16)`: a random secret (8 to 64 bytes).
- `crypto.hash_password(password)`: PBKDF2-SHA256 with salt and 600 thousand iterations (the OWASP recommendation). Store this, never the password.
- `crypto.check_password(typed_password, stored)`: `true` or `false`.
- `crypto.encrypt_with_password(text, password)`: hides a text with a password that a person remembers. The password becomes a key through scrypt (random salt, 128 MiB of memory per attempt, the cost OWASP recommends) and the text is encrypted with AES-256-GCM. Good for storing a pair's `private` key in a file. A password with fewer than 8 characters is an error. It takes a few tenths of a second on purpose: that is what makes guessing passwords expensive.
- `crypto.decrypt_with_password(encrypted, password)`: `Ok(text)` or `Err(reason)`, without saying whether it was the password or a changed text.

## What this track does NOT do (up front)

- **Hashes and signatures don't hide anything.** They prove that nobody changed it and
  who sent it, but anyone listening reads everything. To hide, use `encrypt`.
- **Signing with a shared key (HMAC):** whoever checks can also sign. For many robots
  listening to one center, use a key pair (`sign_with_private` and `check_with_public`).
- **Keeping the key safe is up to you.** Fuji generates and uses keys and encrypts the
  `private` one with a password (`encrypt_with_password`), but it has no key vault and
  doesn't remember the password for you: a key or password written in the code, as in the
  examples, is only for learning. Whoever has the `encrypt` key reads everything; whoever
  has the `private` key signs as if they were you.
- **It doesn't agree on a key over the network.** Both ends need to receive the same
  `encrypt` key beforehand (at the factory, by cable). Agreeing on a key over a channel
  that someone is listening to (what HTTPS does) isn't here.
- **Encrypting doesn't prevent repetition.** An encrypted text that is recorded and sent
  again decrypts again. Put a counter inside the text, as in `signed-command.fj`.
- **Encrypting is for text.** A large binary file (a whole firmware, for example) has no
  function of its own; to check a file, use `hash_file` and sign the hash, as in
  `signed-firmware.fj`.
- **Change the `encrypt` key well before 4 billion messages.** The nonce is random, and
  the standard (NIST SP 800-38D) limits how many times the same key can be used this way.
  A robot sending 10 messages per second takes more than 10 years to get there.
- **Encryption and key pairs use the `cryptography` library** (audited, the most used one
  in Python), which already comes in the package without Python and in the installation
  with Python. If it is missing, those functions tell you how to install it; the rest of
  the module works without it.
- **The counter against repetition lives in memory.** In the example, if the robot
  restarts, `last_counter` goes back to 0 and an old recorded message passes again. A real
  robot stores the last counter in memory that survives a shutdown (EEPROM, flash, a file)
  and writes it before obeying. The same goes for `installed_version` in
  `signed-firmware.fj`: if it isn't stored, the downgrade passes after a restart.
- MD5 and SHA-1 don't exist here on purpose: they are broken.
