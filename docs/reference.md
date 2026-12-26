# Fuji on one page

The whole language, straight to the point, for people who have programmed in something
before or are arriving now from engineering. It isn't a course: it is the page you keep open
on the side while you program the robot.

Never programmed before? Start with [Getting started](getting-started.md), which goes from
math on paper to a robot.

Every block of code on this page really runs: the test `tests/test_reference.py` runs each
one and checks what is written after `// →`.

## Running

```
fuji program.fj                 # runs it
fuji --test folder              # runs the test blocks of the .fj files in the folder
fuji --check-types program.fj   # checks the type annotations before running
```

The `fuji` command shows up after you install, and it doesn't need Python: it is a single
command, in [Install in the README](../README.md#install). If you have the Fuji source code
and Python 3.12+ you can also run, from inside the Fuji folder, `python main.py program.fj`.

## Values and variables

```fuji
let speed = 2.5                // float
let laps = 3                   // int
let name = "R2"                // str
let running = true             // bool
let sensor = null              // no value

let immut GRAVITY = 9.8        // immut: can't change later
laps = laps + 1

let reading = sensor ?? 0      // ?? uses the right side when the left side is null
print(laps, reading)           // → 4 0
print(type(speed))             // → float
```

Writing the type is optional: `let x: float = 1.5`, `fn f(a: int) -> str`. In a normal run the
annotation is documentation; with `--check-types` Fuji checks it before running: the variables with
a type, and the arguments and the result of the functions in the file. A value that comes from a
module or from Python is not checked.

## Units: write the unit right on the number

```fuji
let v = 72 km/h
print(v.to("m/s"))             // → 20 m/s
print(v.value_in("m/s"))       // → 20.0
print((v * 30 min).to("km"))   // → 36 km
print(1200 kg * 2 m/s2)        // → 2400 N
print(1 m + 50 cm)             // → 1.5 m
print(10 m / 2 m)              // → 5.0
print(100 km/h > 20 m/s)       // → true
print(v.kind)                  // → speed
```

Adding things that don't match stops the program, and before it even starts: Fuji checks the
units of the whole code before running the first line. Here not even the first `print` shows
up:

```fuji-error
print("started")
let distance = 1 m
print(distance + 2 s)
// error: Can't add length (m) and time (s)
// (and it says: no line of the program ran)
```

The check before running only complains about what it is sure of (a number written in the code,
a `let` variable that doesn't change). The rest is still checked while the program runs, one
calculation at a time. What is inside a `try` (and the functions called from there) is also
only checked when it happens, because the `catch` may be there exactly to catch that error.

The check reads the whole code, including a function nobody calls and an `if` that is never
true: a calculation with the wrong unit is an error even if it doesn't run yet, like in a
compiler. To leave a wrong calculation on purpose (in an example of an error, say), put it
inside a `try`.

Units that Fuji knows:

| Quantity | Units |
|---|---|
| length, area, volume | `mm` `cm` `m` `km`, `mm2` `cm2` `m2`, `mL` `L` `m3` |
| mass | `mg` `g` `kg` `t` |
| time, frequency | `ms` `s` `min` `h`, `Hz` |
| speed, acceleration | `m/s` `km/h`, `m/s2` |
| force, energy, power | `N` `kN`, `J` `kJ` `Wh` `kWh`, `W` `kW` `MW` `cv` |
| pressure | `Pa` `kPa` `MPa` `bar` |
| electric (current, voltage, resistance, charge) | `A` `mA`, `V` `mV` `kV`, `ohm` `kohm`, `Ah` `mAh` |
| angle, rotation | `rad` `deg`, `rad/s` `deg/s` `rpm` |
| temperature | `K`, `°C` `C`, `°F` `F` |

`cv` is metric horsepower (735.5 W).

The unit goes right on the number or after one space (`2 m/s`), but with no spaces inside it:
`2 m / s` is an error. Sine, cosine and arc with angles are in `fuji.units` (see Modules).

### Roots, powers and electricity

```fuji
import fuji.math
import fuji.units

let fall = fuji.math.sqrt(2 * (9.8 m/s2) * 20 m)       // speed after falling 20 m
print(fall)                                            // → 19.799 m/s
print(fuji.math.pow(3 m, 2))                           // → 9 m2
print(10 N * 0.5 m * 100 rpm)                          // → 52.3599 W
print((12 V / 220 ohm).to("mA"))                       // → 54.5455 mA
print(fuji.math.sum([1 m, 2 m, 30 cm]))                // → 3.3 m
print(fuji.units.direction(3 m, 3 m))                  // → 45 deg
```

- A root only exists when the unit is squared (`m2`, `m2/s2`). The root of `3 m` is an error,
  and it usually shows that a term is missing from the calculation.
- The radian goes away when rotation becomes another quantity: torque × rotation is power (W)
  and rotation × radius is speed (m/s).
- `direction(x, y)` is the angle of a point seen from the origin, which is what a robot uses to
  know where to turn.

### Temperature

`C` and `F` are the same as `°C` and `°F`, for people who can't find `°` on the keyboard.
Celsius and Fahrenheit have an offset (0 °C isn't "zero heat"), so:

```fuji
let water = 25 °C
print(water.to("K"), water.to("°F"))   // → 298.15 K 77 °F
print(80 C - 20 C)                     // → 60 K
print(water + 5 K, water - 5 K)        // → 30 °C 20 °C
print(-10 C, 0 C == 32 F)              // → -10 C true
```

- Temperature minus temperature gives the difference, in `K` (a difference of 1 K is the same
  as 1 °C). To go up 5 degrees, add `5 K`.
- Adding two temperatures (`20 C + 30 C`) is an error: it has no physical meaning. For the mean,
  use `fuji.units.mean([t1, t2])`.
- Multiplying or dividing `°C`/`°F` is an error. Convert first: `t.to("K") * 2`. In kelvin any
  calculation works, for example heat, `Q = m · c · ΔT`:

```fuji
let c = 4186 J / (1 kg * 1 K)          // specific heat of water
print(2 kg * c * (80 C - 20 C))        // → 502320 J
```

## Math, comparisons and logic

```fuji
print(7 / 2, 7 div 2, 7 % 2)        // → 3.5 3 1
print(2 * 3 - 1, -7 div 2)          // → 5 -4
print(3 == 3, 3 != 4, 2 <= 1)       // → true true false
print(true and not false, false or true)   // → true true
print(2 in [1, 2, 3], "Fu" in "Fuji")      // → true true
```

- `div` is whole-number division: how many times it fits, rounding down (`-7 div 2` is `-4`,
  and `a == (a div b) * b + a % b`). With measures, only between two of the same kind:
  `10 m div 3 m` is `3`. `//` is a comment, not a division.
- `not` applies to the whole comparison (`not x == 3` is `not (x == 3)`), and `and` comes before
  `or`. Use parentheses when in doubt.
- `true` and `false` aren't numbers: `true + 1` is an error and `1 == true` is `false`.

## Text

```fuji
let s = "Mini Fuji"
print(s.upper(), s.len(), s[0:4])       // → MINI FUJI 9 Mini
print(s.contains("Fuji"), s.starts_with("M"))   // → true true
print("a,b,c".split(","))               // → ["a", "b", "c"]
print("  hi  ".trim() + "!")            // → hi!
print("reading: " + str(42))            // → reading: 42
print(int("42") + 1, float("2.5"))      // → 43 2.5
print("a-b".replace("-", "+"))          // → a+b
print("-".join(["x", "y", "z"]))        // → x-y-z
```

There is also `lower()` and `ends_with(x)`. Escapes: `\n`, `\t`, `\"`, `\\`.

### Values inside text

Between braces, inside the text, you can put any value: a variable, a calculation or a call.
Fuji replaces it with the value when it runs.

```fuji
let name = "Fuji"
let v = 80 km/h
print("Hello, {name}!")                // → Hello, Fuji!
print("v = {v.to("m/s")}, twice that is {v * 2}")   // → v = 22.2222 m/s, twice that is 160 km/h
print("$ {12.5 * 2}")                  // → $ 25.0
print("a real brace: {{x}}")           // → a real brace: {x}
```

To write a real brace, use `{{` and `}}` (or `\{` and `\}`). So text with JSON inside becomes
`"{{\"a\": 1}}"`. Inside the braces `\"` works for text (`"{d[\"name\"]}"`), but comments don't:
`//` there is an error (whole-number division is `div`). There is no format for decimal places
inside the braces: use `"{fuji.math.round(x, 2)}"`.

## Lists, dictionaries and tuples

```fuji
let l = [10, 20, 30]
l.push(40)
print(l[0], l[-1], len(l))      // → 10 40 4
print(l[1:3], l[::2])           // → [20, 30] [10, 30]
print(l.pop(), l.first(), l.last(), l.contains(20))   // → 40 10 30 true

let d = {"kp": 0.5, "ki": 0.1}
d["kd"] = 0.02
print(d["kp"], len(d))          // → 0.5 3
print(d.keys())                 // → ["kp", "ki", "kd"]
print("kp" in d, "z" in d)      // → true false
for key, value in d {
    print(key, value)           // → kp 0.5
    break
}

print(d.get("kp"), d.get("z"), d.get("z", 0))   // → 0.5 null 0

let grades = [3, 1, 2]
grades.sort()                   // sorts the list itself
print(grades)                   // → [1, 2, 3]
grades.reverse()
print(grades)                   // → [3, 2, 1]

let double = grades.map(|x| x * 2)      // applies it to each item
let big = grades.filter(|x| x > 1)      // keeps only the ones that pass
print(double, big)                      // → [6, 4, 2] [3, 2]

let point = (1.5, 2.0)
print(point[0])                 // → 1.5
```

Lists and text start at 0; `-1` is the last one. A slice is `[start:end:step]`, without the
`end`. `|x| x * 2` is a short function (`x` is the current item); you can pass one of your own
`fn` instead. `for a, b in ...` also opens pairs, like the ones in `d.items()` or a list of
tuples.

Careful with three that return `null` instead of complaining:

- `sort()` and `reverse()` change the list and return `null`, so `print(l.sort())` shows `null`.
  Sort on one line and use the list on the next.
- `pop()` on an empty list returns `null`, with no error. If the list may be empty, check
  `len(l) > 0` first.
- `d.get("key")` returns `null` when the key doesn't exist. `d["key"]`, on the other hand, stops
  the program with an error.

## Deciding and repeating

```fuji
let distance = 0.3
if distance < 0.2 {
    print("stop")
} else if distance < 0.5 {
    print("slow")               // → slow
} else {
    print("clear")
}

let i = 0
while i < 3 {
    i = i + 1
}

for k in range(5) {             // 0, 1, 2, 3, 4
    if k == 1 { continue }
    if k == 3 { break }
    print(k)                    // → 0
                                // → 2
}
```

`range(end)`, `range(start, end)` and `range(start, end, step)`, without the `end`.

`loop { ... }` repeats until a `break`.

`match` chooses by the shape of the value:

```fuji
fn describe(n) {
    match n {
        0 -> return "zero"
        1 | 2 -> return "a few"
        x if x < 0 -> return "negative"
        _ -> return "many"
    }
}
print(describe(2), describe(-5), describe(9))   // → a few negative many
```

## Functions

```fuji
fn area(width: float, height: float) -> float {
    return width * height
}

fn greet(name = "world") {      // default value
    return "hello, " + name
}

print(area(2.0, 3.0))                       // → 6.0
print(area(height = 3.0, width = 2.0))      // → 6.0
print(greet(), greet("robot"))              // → hello, world hello, robot

let double = |x| x * 2          // anonymous function
print(double(21))               // → 42
```

If you call it with too many values, too few or a name that doesn't exist, Fuji explains the
right way.

## Your own types

```fuji
type Reading {
    sensor: str
    amount: float
}

let a = Reading(sensor = "front", amount = 0.8)
let b = Reading("side", 1.2)
a.amount = 0.75
print(a)              // → Reading { sensor: "front", amount: 0.75 }
print(type(b))        // → Reading
```

## Errors without the scare: `Result`

A function that can fail returns `Ok(value)` or `Err(reason)`.

```fuji
fn divide(a, b) {
    if b == 0 { return Err("division by zero") }
    return Ok(a / b)
}

match divide(10, 0) {
    Ok(v) -> print("got", v)
    Err(e) -> print("failed:", e)     // → failed: division by zero
}

let r = divide(10, 4)
print(r, r.value, type(r))            // → Ok(2.5) 2.5 Ok

// the pattern also opens what is inside the Ok
match Ok([3, 4]) {
    Ok([a, b]) -> print(a + b)         // → 7
    Err(e) -> print(e)
}

// ? returns the Err right away and carries on with the value when it is Ok
fn half_of_division(a, b) {
    let v = divide(a, b)?
    return Ok(v / 2)
}
print(half_of_division(8, 2), half_of_division(1, 0))   // → Ok(2.0) Err("division by zero")
```

`.value` gets what is inside an `Ok` or an `Err`.

When the error comes from someone else's code or from a library and stops the program, wrap it
in `try`/`catch`:

```fuji
try {
    let n = int("twelve")
} catch e {
    print("not a number")             // → not a number
}

try { print(1 / 0) } catch e { print("error: {e}") }   // → error: Division by zero is not allowed.
```

`e` is the sentence of the error, plain text. The whole box, with the tip and the line, is in
`e.full`.

If you can choose, prefer `Result`: whoever calls it sees that it can fail.

## Tests

A test lives in the file itself or in `*_tests.fj`, and runs with `fuji --test folder` (with no
folder, the current one).

```fuji
fn average_speed(d, t) {
    return d / t
}

test "100 m in 20 s is 5 m/s" {
    expect(average_speed(100 m, 20 s)).to_be(5 m/s)
}
```

When it fails, you see `FAILED` with what was expected and what came out.

## Modules

```fuji
import fuji.math
import fuji.control as control

print(fuji.math.sqrt(16), fuji.math.round(3.14159, 2))   // → 4.0 3.14
let clamped = control.clamp(150, 0, 100)
print(clamped)                                           // → 100
```

| Module | What it is for |
|---|---|
| `fuji.robot` | Simulated two-wheeled robot, arena, sensors, animation. [Robotics track](../tracks/robotics/README.md) |
| `fuji.pins` | Raspberry Pi pins: LED, button, PWM, servo in degrees and motor through a driver; `pins.simulated()` lets you practice on a PC. [Robotics track](../tracks/robotics/README.md#from-the-simulator-to-real-hardware) |
| `fuji.serial` | Talks to an Arduino over USB (lines of text, `Ok`/`Err` with a time limit); `serial.simulated()` is a pretend Arduino |
| `fuji.control` | PID with anti-windup, `clamp`, `interpolate`. [Engineering track](../tracks/engineering/README.md) |
| `fuji.units` | `measure(value, "unit")`, `sin`, `cos`, `tan` and `arc` with angles, `arcsin`, `arccos`, `arctan` and `direction(x, y)`, which return an angle, `mean` (of temperatures too) and `list()` of the units. [Engineering track](../tracks/engineering/README.md) |
| `fuji.crypto` | Hash, Merkle (root and proof), signatures (HMAC and Ed25519 key pairs), encryption (AES-256-GCM, with a key or a password), passwords, keys and tokens. [Crypto track](../tracks/crypto/README.md) |
| `fuji.finance` | Money in exact cents, rates with a period, loan tables, a ledger, and Brazil's CPF, CNPJ, Pix, boleto and business days. [Finance track](../tracks/finance/README.md) |
| `fuji.math` | `abs` `min` `max` `sum` `pow` `sqrt` `exp` `log` `log10` `floor` `ceil` `round`, `PI` and `E`. All but `exp`, `log` and `log10` accept a measure with a unit |
| `fuji.io`, `fuji.json` | Read and write files, text, CSV and JSON (they return `Ok`/`Err`); `json.canonical` gives the JSON in one single form, for hashing or signing |
| `fuji.cloud` | A service on the network (HTTP + JSON) and talking to one: routes, key, repeating tasks. [Example](#a-service-in-the-cloud) |
| `fuji.validate`, `fuji.ml` | Check a form (`email`, `positive_number`, `min_length`) and the data of a machine learning model before training |
| `fuji.datetime`, `fuji.log`, `fuji.http`, `fuji.db` | Date and time, logging, HTTP requests (`get`, `post`) and SQLite databases |

Hiding a text and signing with a key pair:

```fuji
import fuji.crypto as crypto

let key = crypto.generate_key()                          // 64 hex characters
let encrypted = crypto.encrypt("wi-fi password", key)    // "aesgcm$...", different every time
print(crypto.decrypt(encrypted, key))                    // → Ok("wi-fi password")
print(type(crypto.decrypt(encrypted, crypto.generate_key())))   // → Err

let pair = crypto.generate_pair()                        // pair.private signs, pair.public checks
let sig = crypto.sign_with_private("firmware v2", pair.private)
print(crypto.check_with_public("firmware v2", sig, pair.public))   // → true
print(crypto.check_with_public("firmware v3", sig, pair.public))   // → false
```

Money doesn't mix with plain numbers, and cents don't disappear:

```fuji
import fuji.finance as fin

let bill = fin.money("100.00", "USD")
print(bill.split(3))                                     // → [US$ 33.34, US$ 33.33, US$ 33.33]
print(fin.money(0.1, "USD") + fin.money(0.2, "USD"))     // → US$ 0.30
print(fin.add_business_days("2027-02-05", 1))            // → 2027-02-10
print(fin.read_money("1,234.56", "USD"))                 // → Ok(US$ 1,234.56)
```

(February 8 and 9, 2027 are Carnival: the business days follow Brazil's bank calendar.)

### More than one file

A program can use another `.fj` file. The path starts from the folder of the file that imports
it, and the `as` is required:

```text
import "motor.fj" as motor
import "parts/wheel.fj" as wheel

print(motor.speed(wheel.RADIUS))
```

The file runs only once, without its `test` blocks, and it doesn't see the variables of the file
that imports it. An error in there shows the line and the name of the file.

## A service in the cloud

`fuji.cloud` makes a Fuji program answer requests over the network. What the route's function
returns becomes the response:

```fuji
import fuji.cloud as cloud

let app = cloud.server("greenhouse")
let readings = {}

fn save(request) {
    let body = request.json()?                  // a broken body becomes a 400 error by itself
    readings[request.params["sensor"]] = body["degrees"]
    return Ok({"saved": len(readings)})
}
app.route("POST", "/sensors/:sensor", save)

let r = app.simulate("POST", "/sensors/north", {"degrees": 24.5})   // tests without a network
print(r.status, r.body)                         // → 200 {"saved": 1}
print(app.simulate("GET", "/nothing").status)   // → 404
```

After you set up the routes, `app.open()` answers until Ctrl+C. Whoever talks to it uses
`cloud.fetch(url)` and `cloud.send(url, value)`, which give `Ok` or `Err`.

| What | How |
|---|---|
| The function returns | dictionary, list, number → JSON; text → text; `null` → 204; `Err(reason)` → 400; `cloud.response(404, value)` → whatever you choose; `cloud.html(text)` → a page |
| The request brings | `method`, `path`, `params`, `query`, `headers`, `body` and `json()` |
| Port | The `PORT` variable, which cloud services set; without it, 8080, and **only this computer** can reach it |
| Key | `app.require_key("MY_KEY")` reads the key from the environment variable and refuses whoever doesn't send it; `cloud.send(url, value, key)` sends it |
| Repeating task | `app.every(5 s, function)`, while the service is open |
| Is it alive? | `GET /health` answers `{"ok": true}` without asking for a key |

Limits: the routes run one at a time (the math is right, but it isn't for thousands of requests
per second); HTTPS is done by the cloud service, in front; and the memory disappears when the
service restarts, so store what matters with `fuji.db`.

## A robot in 21 lines

The robot leaves from a corner, points at the target with a PID and drives until it arrives.

```fuji
import fuji.robot as robot
import fuji.control

let arena = robot.arena(3 m, 2 m)
arena.target(2.5 m, 1.5 m)

let r = robot.robot(arena, 0.4 m, 0.4 m, 0 deg)
let pid = fuji.control.pid(0.3, 0.0, 0.0)
pid.limits(-0.2, 0.2)
let dt = 100 ms

while r.time < 30 s and not r.arrived and not r.crashed {
    let turn = pid.step(r.angle_to_target(), 0 deg, dt) * 1 m/s
    r.wheels(0.25 m/s - turn, 0.25 m/s + turn)
    r.step(dt)
}

match robot.check(r) {
    Ok(msg) -> print("arrived")       // → arrived
    Err(msg) -> print(msg)
}
```

With `r.animate("robot.html")` at the end, the path opens in the browser. `angle_to_target` is
the simulation's answer key, which a real robot doesn't have: the
[Robotics track](../tracks/robotics/README.md) explains the difference and shows the robot
steering around obstacles with sensors only.

## Raspberry Pi and Arduino

On a PC, the board is simulated; on a Raspberry Pi, delete the `simulated()` line.

```fuji
import fuji.pins as pins
import fuji.serial as serial

pins.simulated()
let led = pins.output(17)              // GPIO17
led.on()
pins.pause(500 ms)
print(led.is_on, pins.time())          // → true 0.5 s

let ard = serial.simulated()           // for real: serial.open("COM3", 9600)
print(ard.read_line(1 s))              // → Ok("READY")
print(ard.ask("LED 1"))                // → Ok("OK")
```

`read_line` never hangs forever: if nothing arrives in time, it returns `Err`. Wiring, the
Arduino sketch and safety notes are in the
[Robotics track](../tracks/robotics/README.md#from-the-simulator-to-real-hardware).

## Built-in functions

| Function | What it does |
|---|---|
| `print(a, b, ...)` | Shows the values separated by spaces |
| `input("question")` | Reads what the person types (text) |
| `len(x)` | Size of a text, list, dictionary or tuple |
| `range(...)` | List of whole numbers, without the end |
| `int(x)`, `float(x)`, `str(x)`, `bool(x)` | Converts |
| `type(x)` | Name of the type: `int`, `float`, `str`, `bool`, `null`, `List`, `Dict`, `Tuple`, `Ok`, `Err`, `fn`, `Measure` or your own `type` |
| `Ok(v)`, `Err(e)` | Result of something that can fail; the content comes out with `.value` |
| `expect(v).to_be(x)` | Inside a `test`: checks that `v` is `x` |

## What it doesn't have (yet)

- Choosing the decimal places inside a text (`{x:.2}`): round first, with
  `fuji.math.round(x, 2)`.
- Classes: data goes in a `type` and behavior in functions that take that `type`.
- Running inside a microcontroller (Arduino, ESP32) or in real time. The full limits are in
  [goals](goals.md).
