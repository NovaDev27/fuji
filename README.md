# 富士 Fuji Language

> A friendly language for your first programs. It understands units, explains every error, and takes you from `print` to robots.

[Website](https://novadev27.github.io/fuji/) · [Getting started](docs/getting-started.md) · [Fuji on one page](docs/reference.md)

**Fuji is for sale:** the name, this repository, the website and my rights to the code. [See the details](#for-sale).

```fuji
let name = "Ana"
print("Hello, {name}!")

let speed = 100 m / 9.58 s
print("That is {speed.to("km/h")}")
```

```
Hello, Ana!
That is 37.5783 km/h
```

## Why it is good for beginners

**Errors tell you what to do.** They show the line and the way out:

```
╔══ FUJI ERROR — Parser ════════════════════
║  Fuji does not have 'def': use fn.
║  Example: fn add(a, b) { return a + b }
║  Line 1, Column 1
╚═══════════════════════════════════════════
```

**Units are part of the language.** `2 m/s * 3 s` is `6 m`. Adding meters to
seconds is an error, and Fuji finds it before running the program:

```
╔══ FUJI ERROR — Units ══════════════════
║  Can't add length (m) and time (s).
║  Tip: this only works with measurements of the same kind. Check if the math makes sense.
║  (Fuji found this before running: no line of the program ran.)
║  Line 1
╚═══════════════════════════════════════════
```

**You can grow without changing language.** The same Fuji that prints your name
runs a simulated robot, keeps a ledger, signs messages and answers web requests.

## From the first line to a web service

Nine short programs, in order. Copy them with `fuji examples`:

| Program | What you learn |
|---|---|
| [`01-hello.fj`](examples/01-hello.fj) | variables and text |
| [`02-decisions.fj`](examples/02-decisions.fj) | `if`, `else`, `for` |
| [`03-functions.fj`](examples/03-functions.fj) | functions, lists, dictionaries |
| [`04-units.fj`](examples/04-units.fj) | math with meters, seconds and newtons |
| [`05-types-and-errors.fj`](examples/05-types-and-errors.fj) | your own types, `Ok`, `Err` and `match` |
| [`06-robot.fj`](examples/06-robot.fj) | a simulated robot that goes around boxes |
| [`07-money.fj`](examples/07-money.fj) | money, interest and a ledger |
| [`08-signed-messages.fj`](examples/08-signed-messages.fj) | signing a message with a key |
| [`09-web-service.fj`](examples/09-web-service.fj) | a small web service |

## Tracks

Longer lessons, each with programs that run and tests:

| Track | What you build |
|---|---|
| [Robotics](tracks/robotics/README.md) | a robot that reaches a target and follows a wall; Raspberry Pi and Arduino |
| [Engineering](tracks/engineering/README.md) | cruise control and a water heater, with units and PID |
| [Crypto](tracks/crypto/README.md) | signed commands, signed firmware and a contribution ledger |
| [Finance](tracks/finance/README.md) | a digital account, a loan and billing, exact to the cent |

## What comes with it

| Module | What it does |
|---|---|
| `fuji.units` | sine, cosine, angles, mean and sums of measurements |
| `fuji.robot` | a two-wheeled robot in a simulated arena, with an animation for the browser |
| `fuji.control` | PID control, clamp and interpolation |
| `fuji.pins`, `fuji.serial` | Raspberry Pi pins and Arduino over USB, both with a simulated mode |
| `fuji.finance` | money in exact cents, interest, installments, a double-entry ledger, and Brazilian Pix and boleto |
| `fuji.crypto` | hashes, signatures, encryption and passwords |
| `fuji.cloud` | a small web service and requests to other services |
| `fuji.math`, `fuji.io`, `fuji.json`, `fuji.datetime`, `fuji.validate`, `fuji.log`, `fuji.http`, `fuji.db`, `fuji.ml` | the everyday tools |
| `py.*` | Python's standard library (and any Python package, in the Python install) |

## Limits, up front

- The robot is **simulated**, with ideal physics: no sensor noise, no slipping.
- Fuji does not run on microcontrollers and is not real time. The Raspberry Pi and
  Arduino modules have not been tested on a physical board yet, only on simulated ones.
- Fuji is an interpreter written in Python. It is slower than Python, so it is not
  the choice for heavy computation.
- `fuji.finance` does the math and the records. It does not talk to any bank.

## Install

You do not need Python. The command downloads Fuji, checks the file's SHA-256 and
adds the `fuji` command to your terminal. It does not ask for administrator rights.

**Windows** (PowerShell):

```powershell
irm https://raw.githubusercontent.com/NovaDev27/fuji/master/install.ps1 | iex
```

Without a terminal: download `fuji-<version>-windows-x64-installer.exe` from the
[releases page](https://github.com/NovaDev27/fuji/releases) and open it. The installer has
no digital signature, so Windows may warn about it or block it. If it does, use the command
above. There is no need to turn any protection off.

**macOS, Linux and 64-bit Raspberry Pi OS:**

```bash
curl -fsSL https://raw.githubusercontent.com/NovaDev27/fuji/master/install.sh | sh
```

Check it with `fuji --version`. All versions are on the
[releases page](https://github.com/NovaDev27/fuji/releases).

**From the source code** (Python 3.12 or newer):

```bash
git clone https://github.com/NovaDev27/fuji.git
cd fuji
sh install-dev.sh               # Windows: .\install-dev.ps1
```

## Commands

| Command | What it does |
|---|---|
| `fuji program.fj` | runs a program |
| `fuji` | opens the interactive mode |
| `fuji --test [folder]` | runs the tests in the folder |
| `fuji --check-types program.fj` | checks the types before running |
| `fuji examples [folder]` | copies the example programs and the tracks |
| `fuji --version` | shows the version |

## A bit more of the language

```fuji
fn add(a: int, b: int) -> int {
    return a + b
}

type User {
    name: str
    email: str
    age: int?
}

let user = User(name = "Ana", email = "ana@example.com")
print(user.age ?? "age not given")

let status = 404
match status {
    200 -> print("OK")
    404 -> print("Not found")
    _   -> print("Something else")
}

test "add works" {
    expect(add(2, 3)).to_be(5)
}
```

## For sale

I made Fuji and I'm selling the whole project, not looking for a partnership.

**What you get**

- The Fuji name as I use it today, this repository and the [website](https://novadev27.github.io/fuji/) with its browser playground
- My rights to the code: the language, the modules, the install scripts and the website builder
- The docs, the examples and the four tracks
- 1,283 automated tests, run on Windows, macOS and Linux at every change

**What you should know first**

- Fuji has no customers, no revenue and no known users.
- The published versions are open source under Apache 2.0 and stay that way. The sale is for the
  name, the repository, the website and my rights to the code, so the buyer decides what comes next.
- I built it with a lot of help from an AI coding tool (Claude), and the commit history shows it.
- The Fuji name is not a registered trademark.
- The [limits above](#limits-up-front) still apply.

**How to evaluate it in ten minutes**

1. Run a program in the [browser playground](https://novadev27.github.io/fuji/try.html). Make a mistake on purpose and read the error.
2. Read [what Fuji does and does not do](docs/goals.md).
3. Look at the [test results](https://github.com/NovaDev27/fuji/actions/workflows/ci.yml) and the [CHANGELOG](CHANGELOG.md).

**Contact:** write to José at [josehenriquenunesrufini10@gmail.com](mailto:josehenriquenunesrufini10@gmail.com)
for the price and the full list. Please don't use the issues for this, because they are public.

## License

[Apache License 2.0](LICENSE). What changed in each version is in the
[CHANGELOG](CHANGELOG.md).
