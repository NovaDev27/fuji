# Changes in Fuji

Newest first. **⚠ Breaks old code** marks what makes a program that ran on the previous
version stop or show something else.

The trial versions (`-rc`) are on the [releases page](https://github.com/NovaDev27/fuji/releases).
0.1.0, 0.2.0 and 0.2.1 have no tag: the commit of each one is in parentheses.

## 2.1.1 (2026-12-26)

- Windows: Fuji now runs on the official Python that comes inside the package, signed by the Python
  Software Foundation. The old `fuji.exe` had no signature, and Windows 11 with Smart App Control
  blocked it. Encryption and key pairs work as before.
- Windows: the program in the installation folder is now `fuji.cmd`. The command is still `fuji`.
- The two-click installer still has no signature, and Windows may block it. If it does, use the
  one-line command.

## 2.1.0 (2026-12-26)

**New**

- Everything is in English: website, reference, lessons, installers and source code.
- `fuji examples` also copies the four tracks (robotics, engineering, crypto and finance).
- Merkle proofs use `l:` and `r:` for the side of the sibling. Older proofs still check.

**⚠ Breaks old code**

- `--lang` and `FUJI_LANG` are gone: Fuji speaks English only.
- The installers take `FUJI_VERSION`, `FUJI_DEST`, `FUJI_NO_PATH` and `FUJI_UNINSTALL`, and the
  Windows file is now called `fuji-<version>-windows-x64-installer.exe`.
- The contribution ledger of the crypto track (format 1) has its field names in English.
- `not x == 3` is now `not (x == 3)`, and `and` comes before `or`: `true or false and false` is
  `true`. It used to give the opposite answer with no warning.
- `=` in the middle of a calculation (`print(1 = 1)`, `let y = (x = 3)`) is now an error: to
  compare, use `==`.
- An option that doesn't exist (`--check-type`) is now an error. It used to be ignored.

**Fixed**

- `r.saturated` didn't exist on the robot under that name.
- Uninstalling with `install.sh` and `FUJI_DEST` (Mac and Linux) deleted the whole chosen folder,
  with whatever else was in it. Now it only deletes Fuji.
- `--check-types` refused correct programs (`let a: float = 7 / 2`, `let xs: List = [1, 2]`,
  `let x: int? = null`) and let wrong ones pass. Now it also checks the arguments and the result of
  the functions in the file.
- `len()` works with numpy arrays and pandas tables.
- `impl`, `interface`, `input()` with no answer, `return` and `?` outside a function, and a forgotten
  `?` in `fuji.db` have messages that say what to do.

## 2.0.0 (2026-12-26)

**New**

- **⚠ Breaks old code:** Fuji now speaks **English** by default, in the messages, in the number
  format (`R$ 1,234.56`) and in the keys of the dictionaries that the library returns
  (`r["installment"]`).
- Modules, functions and parameters have English names (`fuji.finance`, `fuji.robot`,
  `money.split`). Programs written with the earlier names still run.
- `expect(x).to_be(y)`, `let immut` and the units `deg` and `deg/s`.
- `fuji examples` copies nine programs, from the first `print` to a web service.

**Fixed**

- The website footer said "MIT license". The license is, and always was, Apache 2.0.

## 1.4.0 (2026-12-25)

- `fuji.finance`: money in exact cents, rates with a period, interest, loan tables and total
  effective cost, CPF and CNPJ (with letters too), Pix codes, boleto, bank business days and a
  double-entry ledger. It doesn't talk to a bank.
- Finance track, with three examples and tests.

## 1.3.2 (2026-12-24)

**Fixed**

- `fn main() { ... }` without `main()` at the end of the file finished in silence. Now a notice
  says the line and what to write.
- **⚠ Breaks old code:** `==` and `!=` with a pandas column or a numpy array stopped with an
  error. Now they answer item by item, and `df[df.city == "NY"]` works. Comparing a one-item
  array used to give `true` or `false`, and now gives an array.
- `await` inside an `async fn` stopped with an error. Now it works, one task at a time;
  `asyncio.gather` says it can't be done and what to do instead. It also works on the
  Playground page.
- An error from a Python library (bad JSON in `py.json`, for example) said "error inside Fuji
  itself". Now it says which library stopped and why.

**Documentation**

- The pages about Python libraries and servers were rewritten, and their examples became tests.

## 1.3.1 (2026-12-24)

**Fixed**

- **⚠ Breaks old code:** `r.value["b"] = 2`, `r.value.push(2)` and `r.value.sort()` didn't change
  the `Ok` or the `Err`, and gave no error: `.value` returned a copy. Now it is the same list or
  dictionary, as in `list[0]`.
- **⚠ Breaks old code:** the same happened with `d.get("a")`, `d.a`, `d.values()`, `d.pop("a")`,
  `d.setdefault("a", [])`, with the slice `list[1:]`, with what `append`, `insert`, `extend` and
  `update` stored and with the item that `map` and `filter` hand over. To separate them on
  purpose, use `.copy()`, which still copies every level.
- `null` stored with `append`, `insert`, `update` or `setdefault`, or returned in a `map`, wasn't
  equal to `null`. Now it is. And `filter` with a function that returns `null` kept the item; now
  it drops it.
- Adding or removing a key of a dictionary inside the `for` that goes through it stopped with an
  error. Now it works: the `for` goes through the keys that were there at the start.
- `print` of a list or dictionary that contains itself crashed. Now it shows `[...]`.
- `d.pop` of a missing key, `popitem` on an empty dictionary, `index` and `remove` of something
  that isn't there, `split("")` and `sort` with mixed types now say what happened and what to do.

## 1.3.0 (2026-12-24)

**New**

- `fuji.cloud`: a Fuji program answers requests over the network, with nothing to install. It has
  routes, JSON, an access key, repeating tasks, a size limit, logs without sensitive data and
  `simulate` to test without a network.
- `import "motor.fj" as motor`: a program in more than one file.

**Fixed**

- The robot animation sometimes opened blank on the Playground page.
- `"a" in dictionary` and `x in tuple` answered `false` even when it was there. Now they really
  look; in a dictionary, they look for the key.
- **⚠ Breaks old code:** `in` where there is nothing to look through (`1 in 5`, `x in null`)
  answered `false` in silence. Now it is an error, and the message says what to do.

## 1.2.0 (2026-12-20)

**New**

- Two-click installer for Windows, with no Python, no terminal and no administrator: Start Menu,
  the `fuji` command, right-click **Run in Fuji** on `.fj` files and uninstalling in Settings >
  Apps. It tests the new version before replacing the old one.
- Units of pressure (`Pa` `kPa` `MPa` `bar`) and electricity (`V` `mV` `kV`, `A` `mA`, `ohm`
  `kohm`, `Ah` `mAh`), plus `kN`, `MW`, `mg`, `mL` and `mm2`.
- `fuji.math.sqrt` and `fuji.math.pow` accept measures; `fuji.math` has `sum`, `exp`, `log` and
  `log10`; `fuji.units` has `arcsin`, `arccos`, `arctan` and `direction(x, y)`.
- Torque × rotation gives power: `10 N * 0.5 m * 100 rpm` is `52.3599 W`. Rotation × radius gives
  `m/s`.

**⚠ Breaks old code**

- In `catch e`, `e` is only the sentence of the error. It used to be the whole box, which is now in
  `e.full`.
- A line like `print "hi"` (no parentheses) showed nothing and gave no warning. Now it is an error,
  like any loose name followed by something else and any value left over at the end of a line.
- Pressure without a name showed up as `50 kg/m·s2`; now it is `50 Pa`.

**Fixed**

- People coming from another language get the translation: `def`, `elif`, `var`, `class`, `switch`,
  `from ... import`, `+=`, `++`, `&&`, `||`, `#`, single quotes, `True`, `None`, `=>`, `f"..."`,
  `if x:` and others.
- `print(7 // 2)` said a `)` was missing. Now it says that `//` is a comment and that whole-number
  division is `div`.
- A module or function that doesn't exist suggests a similar name or lists the ones there are.
- `s[0] = "x"` on a text did nothing and gave no warning. Now it is an error.
- Uninstalling with `install.ps1` and `FUJI_DEST` deleted the whole chosen folder, with whatever
  else was in it. Now it only deletes Fuji.
- `fuji.math.max([])` and `min([])` gave an internal error.
- `50 N/m` and `2 N·m` now say how to write it.

## 1.1.1 (2026-12-20)

**New**

- `json.canonical(value)`: JSON in canonical form, the same text on any machine, for hashing or
  signing. A number with decimals gives `Err`.
- `crypto.normalize(text)`: the text in Unicode NFC, so the same name always gives the same hash.
- Crypto track: the specification of format 1 of the contribution ledger, a reference verifier in
  Python that checks a ledger without Fuji, and an example with 8 frauds refused.

**Fixed**

- `match` with a `{ }` block in the last arm didn't open.
- `print` of a decimal from numpy 2 showed `np.float64(1.5)` or gave an internal error.
- `fuji.ml.check_no_nan` asked for pandas even without using a pandas table.

## 1.1.0 (2026-12-18)

- Crypto: `merkle_proof` and `check_merkle_proof`, to prove that an item is in a Merkle root without
  showing the whole list; `encrypt_with_password` and `decrypt_with_password` (scrypt +
  AES-256-GCM), to store a private key in a file.
- New example: a contribution ledger signed by each author, in a hash chain.

## 1.0.5 (2026-12-18)

**New**

- The Fuji website, with the **Playground**: the real Fuji running in the browser (Pyodide), with
  the examples, the robot animation and a Stop button.

**Fixed**

- `and` and `or` stop halfway, as in Python, C and JavaScript. **⚠ Breaks old code** only if the
  right side had an effect (a `print`, a call) that needed to run every time.

**Performance**

- Units 1.5× faster, lists 1.3×, number loops 1.2×, function calls 1.1× (measured against 1.0.4,
  best of 20 runs). `tests/test_fast_engine.py` locks what these changes could break.

## 1.0.4 (2026-12-17)

**Tests**

- Windows with Defender on: the one-line command installed in 11 s, `fuji.exe` opened in 0.3 s and
  Defender didn't warn or block anything.
- New **Simulated board** workflow: the Raspberry Pi runs on ARM Linux with a GPIO chip simulated by
  the kernel (gpio-sim), and the Arduino Uno runs the compiled `fuji_serial.ino` on an emulated
  ATmega328P (simavr). The electrical part is still untested.

**Fixed**

- A list inside a list is now the same list. Before, `grid[0][1] = 5` changed nothing and gave no
  error. **⚠ Breaks old code** only if the program depended on the copy.
- `list[5] = 3` on a shorter list now says the index is out of range and suggests `push`.
- `raspberry-pins.fj`: the LED went off too fast to see when the button was pressed.

**Performance**

- `len`, `push`, `map`, `filter` and the other built-ins no longer copy the whole list on every
  call. A bubble sort of 300 items went from 9.4 s to 1.3 s.

## 1.0.3 (2026-12-16)

- `;` at the end or in the middle of a line now says that Fuji doesn't use `;` and that each command
  goes on its own line.
- CI: the watcher that repeats a macOS job left without a machine no longer repeats an old run.

## 1.0.2 (2026-12-16)

- `fuji examples`: copies the examples to a folder, with the same paths as the repository. It never
  deletes or overwrites what the student changed. The packages without Python now include them.

## 1.0.1 (2026-12-16)

- `div` with a large number rounded up: `10000000000.7 div 1.0` gave `10000000001`.
- `for a, a in ...` ran in silence; now it is an error (`_` can repeat).
- A Python format inside the braces (`"{x:.2f}"`) now says that Fuji doesn't have it and shows
  `fuji.math.round(x, 2)`.

## 1.0.0 (2026-12-15)

1.0.0 is 0.3.0-rc4 with the fixes below. There was no final 0.3.0.

**New**

- The package without Python for Raspberry Pi (`linux-arm64`) comes with gpiozero and lgpio.
- `LICENSE` file with the text of Apache 2.0 (the license already declared).

**Fixed**

- The unit check no longer refuses a correct program when the wrong calculation is in a function
  that only runs inside a `try`.
- `"{x // 2}"` showed `x` with no warning; now it stops with an error and points to `div`.
- `\"` inside the braces (`"{d[\"a\"]}"`) works.
- A name that doesn't exist inside a text (`"/products/{id}"`) suggests `{{id}}`.
- A `div` that overflows (`1e308 div 1e-10`) gave an internal error; now it explains.

## 0.3.0-rc4 (2026-12-15)

**⚠ Breaks old code**

- **`{` inside text opens a value.** `"v = {v}"` shows the value of `v`. Text with a real brace uses
  `{{` and `}}`.
- **`div` became a reserved word** (whole-number division).
- **`K`, `C` and `F` right after a number are a unit** (temperature).
- **`-40 C .to("F")`**: the `-` is now part of the number.
- **A unit error shows up before running** when it is certain.

**New**

- Values inside text, `list.map(|x| ...)` and `list.filter(|x| ...)`, `for key, value in d` and
  `a div b`.
- Temperature: `K`, `°C`/`C`, `°F`/`F`, with the offset handled.
- Units checked in the whole code before the first line runs.
- Crypto: `encrypt`/`decrypt` (AES-256-GCM) and key pairs (Ed25519), with a signed firmware example.
- Robotics: `fuji.pins` (Raspberry Pi) and `fuji.serial` (Arduino over USB), with a simulated mode.
  Not tested on a real board yet.

## 0.3.0-rc3 (2026-12-14)

- Error messages for people who have never programmed: a similar name is suggested, a loose word
  suggests quotes, curly quotes and `^` are explained, and every runtime error shows the line.
- Installers: plan B through `releases.atom` when the GitHub API refuses.

## 0.3.0-rc2 (2026-12-14)

- Windows: installs by pasting `irm ... | iex` straight into PowerShell.
- A `.fj` saved with BOM, in UTF-16 or in ANSI opens normally.
- File not found: Fuji shows the folder where it looked and warns about `hello.fj.txt`.

## 0.3.0-rc1 (2026-12-13)

First Fuji without Python: `fuji.exe` (and its equivalents on Mac and Linux), built and tested in CI
on 5 systems, with `SHA256SUMS.txt`.

**⚠ Breaks old code**

- `fuji file.fj` that hits a Fuji error exits with code 1 (it was 0).
- `fuji --test` without a folder tests the current one, and a folder with no tests is an error.

**New**

- `fuji --version`. `install-dev.sh` and `install-dev.ps1` install the real `fuji` command.

## 0.2.1 (2026-12-13, commit 03d8a84)

- [Fuji on one page](docs/reference.md) and [Getting started](docs/getting-started.md), with every
  example tested.
- Naming an argument in a Fuji function (`f(n = 1)`) works; it used to be ignored.
- `match` with `Ok(v)` / `Err(e)` creates `v` and `e`, including `Ok([a, b])`.

**⚠ Breaks old code:** the same name twice (`f(a = 1, a = 2)`) is an error.

## 0.2.0 (2026-12-12, commit 001bad4)

Focus on robotics, engineering and crypto.

- Units in the syntax: `2 m/s`, `500 ms`, `90 deg`, `1200 kg`.
- `fuji.robot`, `fuji.control`, `fuji.units` and `fuji.crypto`.

**⚠ Breaks old code** (Fuji stopped looking like Python):

| What | 0.1 | 0.2 |
|---|---|---|
| `type()` of a result | `"FujiOk"`, `"FujiErr"` | `"Ok"`, `"Err"` |
| `type()` of other values | `"NoneType"`, `"list"`, `"dict"`, `"tuple"`, `"FujiFunction"`, `"FujiInstance"` | `"null"`, `"List"`, `"Dict"`, `"Tuple"`, `"fn"`, the name of the `type` |
| Text inside `Ok`, `Err`, fields, lists and dictionaries | `Ok('hi')`, `[a, b]` | `Ok("hi")`, `["a", "b"]` |
| Number with an exponent | `1e-05`, `1e+20` | `1e-5`, `1e20` |
| `d.keys()`, `d.values()`, `d.items()` | Python object | list |
| `len()` of a number | `null` | an error that explains |
| `range()` with a fraction (`range(2.5)`) | rounded down | error (`range(4 / 2)` still works) |
| `true` and `false` in math (`true + 1`) | became 1 and 0 | error; `1 == true` is `false` |
| Function called with too many or too few values | ignored | an error saying how many it expects |
| Deep recursion | stopped at ~150 levels | reaches a few thousand levels and explains |

## 0.1.0 (2026-12-10, commit d22d301)

First commit of the repository: lexer, parser, interpreter, type checking, command line with REPL and
`--test`, standard library, bridge to Python (`py.numpy` and friends), examples and tests.
