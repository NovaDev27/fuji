# Contribution ledger format, version 1

This document says exactly how a contribution ledger is written to a file and
how to check it. It exists so that **anyone can check a ledger without running
Fuji**: the [reference verifier](verifier/verify_ledger.py) is a Python program
that only uses the standard library and `cryptography`, and the example
[`ledger-format-1.fj`](examples/ledger-format-1.fj) writes and checks the same
format in Fuji. The two have to agree on every ledger.

The simpler example, [`contribution-ledger.fj`](examples/contribution-ledger.fj),
shows the ideas (hash chain, signature, closing and Merkle proof), but there the
signer's key comes inside the entry itself: it proves that the entry was signed
by **some** key, not by **who** it claims to be. Format 1 closes that gap with
enrollment: a contribution only counts if the author's key was enrolled before,
in the ledger itself, by the coordinator.

## The file

- UTF-8 text, **one entry per line**, each line ending in `\n` (a `\r` right
  before it is ignored, for files saved on Windows).
- Each line is a JSON object in **canonical form** (below). A line that isn't in
  canonical form is refused, even if the JSON "means" the same thing: this way
  there is only one possible text for each entry, and its hash doesn't depend on
  who wrote it.
- Suggested extension: `.jsonl`.

### Canonical form

- A flat object: the values are only **text** or **whole numbers**. No decimals,
  `true`/`false`, `null`, lists or objects inside.
- Keys in increasing Unicode code order (every key in this format is lowercase
  ASCII, so it is plain alphabetical order).
- No spaces at all: `{"a":1,"b":"x"}`. `,` between pairs and `:` between key and
  value.
- Text with the characters as they are (UTF-8, no `\u` for accents). Since no
  field accepts quotes (`"`), backslashes (`\`) or control characters (line
  break, tab and the others below U+0020), the canonical form never has an
  escape: each text appears between quotes exactly as it is.
- Text in **Unicode NFC**. "Zoë" can be written with the `ë` as one character
  (NFC) or as `e` + a separate diaeresis (NFD): they look the same, but the bytes
  are different, and without this rule the same name could get in twice. Whoever
  writes normalizes to NFC; whoever checks refuses text outside NFC. In Fuji:
  `crypto.normalize(text)`.
- Whole numbers in decimal, with no leading zero, no `+` sign, no point and no
  exponent, from 0 to 9007199254740991 (2^53 − 1, the largest that every
  language stores without losing precision).
- A **repeated key** in the same object (`{"n":1,"n":2}`) is refused. A verifier
  that reads the line, writes it again in canonical form and compares byte by
  byte already catches this (reading drops one of the two); one that doesn't has
  to check it separately.

In Python: `json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))`.
In Fuji: `json.canonical(obj)`.

### Hash of an entry

`hash(entry)` = SHA-256 of the UTF-8 bytes of the line **without the line
ending** (neither the `\n` nor the `\r` before it), in lowercase hexadecimal (64
characters). The same ledger saved on Windows and on Linux has the same hashes.
In Fuji: `crypto.hash(line)`, with the line from `io.read_lines`, which already
removes both.

### Signature

Every entry has the `signature` field: Ed25519 (128 lowercase hexadecimal
characters) over the UTF-8 bytes of the canonical form of the **same entry
without the `signature` field**. Who has to sign depends on the type (table
below).

The check is the **strict** one from RFC 8032 (section 5.1.7): a signature with
`S` greater than or equal to the group order is refused, and "fixing" a signature
that doesn't match isn't allowed. Without this, the same signature would have
more than one written form. The reference verifier uses `cryptography`, which
checks it this way.

## Fields

Every entry has these five fields:

| Field | Value |
|---|---|
| `format` | the whole number `1` |
| `n` | position of the entry in the ledger: 1, 2, 3... with no gaps |
| `type` | one of the six types below |
| `previous` | `hash` of the previous entry; in entry 1, 64 zeros |
| `signature` | the signature described above |

Plus the fields of the type, **not one more and not one less**:

| Type | Own fields | Who signs |
|---|---|---|
| `opening` | `ledger` (name of the ledger), `coordinator` (public key) | the key in `coordinator` |
| `enrollment` | `name` (the member's public name), `key` (their public key) | the current coordinator |
| `revocation` | `key` (the key that stops working), `reason` | the current coordinator |
| `rotation` | `new` (the coordinator's new public key) | the current coordinator (the one leaving) |
| `contribution` | `author` (public key of who contributed), `work` (hash of the work) | the key in `author` |
| `closing` | `entries` (how many entries come before it), `root` (their Merkle root) | the current coordinator |

Format of each value:

- public key, `previous`, `work` and `root`: 64 lowercase hexadecimal characters
  (`0-9a-f`);
- `ledger`, `name` and `reason`: text in NFC, 1 to 80 characters, with no quotes,
  no backslash, no control characters and no space at the start or end;
- `format`, `n` and `entries`: whole numbers from 0 to 2^53 − 1 (see the
  canonical form).

`work` is the hash of what was done, not the work itself: the ledger stays short
and doesn't expose the content. So that everyone gets the same hash: if the work
is a file, it is the SHA-256 of the bytes of the file, as they are
(`crypto.hash_file`); if it is text, it is the SHA-256 of the UTF-8 bytes of the
text in NFC (`crypto.hash(crypto.normalize(text))`).

## How to check

The verifier reads the lines in order, keeping:

- the **current coordinator** (public key);
- the **active members** (key → name) and every key that has appeared;
- the (name, work) pairs already counted.

For each line, in this order, stopping at the first problem and saying the number
of the entry:

1. It is a JSON object in canonical form.
2. `format` is 1.
3. `n` is the position of the line (the first is 1).
4. `type` is known and the fields are exactly those of the type, each in the
   right format.
5. `previous` is the hash of the previous line (64 zeros in the first).
6. Entry 1 is an `opening`, and only entry 1.
7. The signature matches the key of whoever has to sign.
8. The rule of the type:
   - `opening`: the current coordinator becomes `coordinator`.
   - `enrollment`: the `key` never appeared before in the ledger (neither as a
     member nor as coordinator), and the `name` has no active key. The member
     becomes active.
   - `revocation`: the `key` belongs to an active member. They stop being active.
     What they contributed before still counts: it was signed when the key was
     valid, and the position in the chain is the clock.
   - `rotation`: `new` never appeared before in the ledger. It becomes the
     current coordinator; the old one signs nothing more.
   - `contribution`: the `author` is an active member, and the pair (author's
     name, `work`) wasn't counted yet. Using the name, not the key, makes the rule
     hold also for someone who lost their key and was enrolled again.
   - `closing`: `entries` is `n - 1`, and `root` is the Merkle root of all the
     lines before it.

If the file ends with no problem, the ledger is OK.

### Who is trusted

The opening is signed by the very key it presents. So a whole made-up ledger,
with a made-up coordinator, passes every rule inside the ledger. What says that
**this** is the club's ledger comes from outside:

- the coordinator publishes, in a place the club controls (the website, the
  notice board), their public key and the `root` of each closing;
- whoever checks compares the `coordinator` of the opening with the published key
  and gives the published root to the verifier.

If the coordinator's private key **is lost** (and not leaked), nobody can sign
anything inside the ledger. The way out also comes from outside: the coordinator
publishes the root of the last closing as final and starts a new ledger, with a
new opening, publishing the new key along with it.

### The published root

A perfect chain doesn't show that someone cut the last entries, and anyone can
write a new ledger, with their own opening, from scratch. That is why the
coordinator **publishes outside the ledger** (on the website, on the club's notice
board) the `root` of each closing. Whoever checks gives that root to the verifier,
which requires a closing with it to exist in the ledger. Since the opening is the
first Merkle leaf, the published root also pins down which ledger this is.

Entries after the last closing are in the chain, but they aren't sealed yet: they
can be cut without anyone noticing until the next closing.

## Merkle root and proof

The leaves are the lines of the ledger (text, without the `\n`):

- leaf = SHA-256( `0x00` + UTF-8 bytes of the line ), in hexadecimal;
- node = SHA-256( `0x01` + ASCII bytes of (left hex + right hex) ), in
  hexadecimal;
- on a level with an odd count, the last one goes up alone, without being
  repeated;
- the root is what is left when the level has only one. With a single line, the
  root is its leaf.

The odd rule matters: there is a construction that repeats the last node, and it
gives a different root. Values to check a new implementation:

| Lines | Root |
|---|---|
| `a` | `022a6979e6dab7aa5ae4c3e5e45f7e977112a7e63593820dbec1ec738a24f93c` |
| `a`, `b`, `c` | `506ca1fda9c643406e0ab9eb83a0c9db7dff8727f286af947eefc74aa9eb1df9` |
| `a`, `b`, `c`, `c` | `d7c20f0abcde6851382762e1059ec0a93f002a23d4a524e6696c82b7e0b15b3d` |

The proof of `c` in `a`, `b`, `c` is a single step,
`l:4c64254e6636add7f281ff49278beceb26378bd0021d1809974994e6e233ec35` (`c` goes up
alone from the first level, and on the second its sibling, on the left, is the
node of `a` and `b`).

The `0x00` and `0x01` prefixes keep leaves and nodes apart: a leaf can't pass as a
node.

The proof that line `i` is in the root is a list of steps, from the bottom up.
Each step is `"l:<hex>"` (the sibling is on the left) or `"r:<hex>"` (the sibling
is on the right). When the current node goes up alone, there is no step. To check:
start from the leaf of the line and, at each step, combine it with the sibling on
the given side; at the end it has to give the root. A proof with more than 64
steps is refused. In Fuji: `crypto.merkle_proof(lines, i)` and
`crypto.check_merkle_proof(line, proof, root)`.

## What this format doesn't solve

- **The coordinator's key is the point of trust.** Whoever has the private key
  enrolls, revokes and closes. If it leaks, the way out is a `rotation` signed
  before the leak is used. Separate keys for enrolling and closing are left for a
  future version.
- **Who the person behind a name is** gets proved outside the ledger (a public
  profile with the key). The ledger records the link name → key.
- **Keeping the private key safe** is up to each member. Fuji has
  `crypto.encrypt_with_password` to store the private key in a file.
- **Date and time** are not included: the order in the chain, sealed by the
  closings, is the ledger's clock.
