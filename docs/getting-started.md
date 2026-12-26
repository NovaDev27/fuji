# Getting started: from math on paper to a program

This page is for people who have never programmed. It isn't a programming course. It
shows that a calculation you already do on paper becomes a program, and that a robot is
that same calculation repeated at every step in time.

It is six ideas and half an hour of reading. Every block of code here really runs: the test
`tests/test_reference.py` runs each one and checks what is written after `// →`, which is
what shows up on the screen.

## 0. Install and run

**Install.** You don't need Python: it is a single command, copied from
[Install in the README](../README.md#install). Check it with `fuji --version`; if the
terminal says it doesn't know `fuji`, **close the terminal and open another one**.

**A folder for your programs.** In the terminal, create a folder and go into it (the
terminal always starts in your user folder):

```
mkdir my-fuji
cd my-fuji
```

**The first program.** Still in the terminal, open a file called `hello.fj` in the editor:

- **Windows:** `notepad hello.fj` and answer **Yes** when it asks if you want to create the
  file. Opened this way, Notepad saves it with the right name; from the "Save as" menu it
  usually saves `hello.fj.txt`, and Fuji doesn't find it.
- **Mac and Linux:** `nano hello.fj`. To save, Ctrl+O and Enter; to leave, Ctrl+X. (On a
  Mac, avoid TextEdit: it swaps `"` quotes for curly quotes, and Fuji doesn't understand
  them.)

Write this line and save:

```fuji
print("Hello, Fuji")     // → Hello, Fuji
```

Go back to the terminal and run it:

```
fuji hello.fj
```

Next time you open the terminal, go into the folder again with `cd my-fuji` before running.
If Fuji says it didn't find the file, it shows the folder where it looked and what it found
there.

What comes after `//` is a comment: Fuji ignores it. On this page it shows what the program
prints.

## 1. A calculation is a sequence of lines

On paper you write "let m = 1200 kg". In Fuji it is `let` too, and the unit goes with the
number:

```fuji
let mass = 1200 kg
let speed = 72 km/h
let energy = mass * speed * speed / 2

print(energy)              // → 240000 J
print(energy.to("kJ"))     // → 240 kJ
```

The program runs from top to bottom, one line at a time, the way you would read the
calculation. Each command goes on its own line, with no `;` at the end. If you come from C,
Java or MATLAB you will add the `;` out of habit: Fuji stops and tells you where it is.
Notice that you didn't convert km/h to m/s: Fuji converts by itself and got to joules. You
can choose any variable name, as long as it has no spaces and doesn't start with a number.
Prefer `speed` to `v`, because a week from now you will read it again.

Careful with one detail: the name of a unit right after a number is the unit. `2 t` is "two
tonnes", not "2 times t". Math with a variable always takes `*`: `2 * t`. If you have a
variable `t` and write `2 t`, Fuji stops and asks which one you meant:

```fuji-error
let t = 3 s
print(2 t)
// error: '2 t' is ambiguous: after a number, 't' is the unit tonne (t), but you also have a variable called 't'.
```

That is why names like `time`, `mass` and `height` are better than `t`, `m` and `h`.

## 2. Units check the math for you

If the units don't match, the program stops and explains where:

```fuji-error
let mass = 1200 kg
print(mass + 5)
// error: Can't add mass (kg) and a number without a unit (5).
```

This is good. The error shows up before the program starts, with the reason and the line,
instead of becoming a wrong number that nobody notices. Read the whole message: the last line
almost always says what to do.

## 3. Deciding: `if`

Can the car stop before the obstacle? The braking distance is v²/(2a):

```fuji
let speed = 72 km/h
let deceleration = 6 m/s2
let braking = speed * speed / (2 * deceleration)
let obstacle = 40 m

print(braking)                      // → 33.3333 m
if braking < obstacle {
    print("stops in time")          // → stops in time
} else {
    print("crashes")
}
```

The block between `{ }` only runs if the condition is true; otherwise the `else` block runs.
Comparing `33.3333 m` with `40 m` works because both are lengths. Comparing a length with a
time would be an error, as in item 2.

## 4. A formula with a name: functions

When the same calculation shows up several times, give it a name:

```fuji
fn braking(speed, deceleration) {
    return speed * speed / (2 * deceleration)
}

for v in [36 km/h, 72 km/h, 108 km/h] {
    print(v, braking(v, 6 m/s2))
}
// → 36 km/h 8.33333 m
// → 72 km/h 33.3333 m
// → 108 km/h 75 m
```

`fn` defines the formula, which takes values and gives the result back with `return`. The
`for` repeats the block once for each item in the list `[ ... ]`. Doubling the speed makes the
braking distance four times longer: the program shows what the formula already said.

## 5. Repeating in time: `while`, and this is how a robot thinks

Many things have no closed formula: friction that changes, a motor that saturates, a robot
going around an obstacle. In those cases you simulate. Instead of calculating the end in one
go, you move forward a small step in time `dt` and update the state, as many times as you
need. Example: a ball falling from 20 m.

```fuji
fn fall_time(height, dt) {
    let g = 9.8 m/s2
    let v = 0 m/s
    let t = 0 s
    while height > 0 m {
        v = v + g * dt            // the speed changes a little
        height = height - v * dt  // the position changes a little
        t = t + dt
    }
    return t
}

print(fall_time(20 m, 100 ms))   // → 2 s
print(fall_time(20 m, 10 ms))    // → 2.02 s
```

`while` repeats the block as long as the condition is true. The formula √(2h/g) gives 2.02 s.
With a step of 100 ms the simulation is a little off; with 10 ms it gets it right. This is
Euler's method, and it is exactly what Fuji's simulated robot does: at every `dt` it reads the
sensors, decides the speed of the wheels and moves a little.

## 6. Checking against a case you know: `test`

Engineers check their math against a case with a known answer. In Fuji that is a `test`:

```fuji
fn braking(speed, deceleration) {
    return speed * speed / (2 * deceleration)
}

test "20 m/s at 5 m/s2 stops in 40 m" {
    expect(braking(20 m/s, 5 m/s2)).to_be(40 m)
}
```

Run it with `fuji --test folder`. If someone touches the formula and breaks the math, you see
`FAILED` with what was expected and what came out. Write the test while you are sure of the
answer, not after the program has grown.

## What now

The examples come with Fuji: run `fuji examples` and it creates the folder `fuji-examples`
with everything. Go into it (`cd fuji-examples`) and pick a path.

- [First examples](../examples/README.md): nine short programs, from the first line to a web
  service. The best place to go next.
- [Robotics track](../tracks/robotics/README.md): the simulated two-wheeled robot. It is the
  same idea as item 5 with sensors and motors, and you watch the path in the browser. It is a
  simulation: the physics is ideal (no slipping, no sensor noise). It teaches the logic of
  control; a real robot makes more mistakes. The track also shows how to light an LED on a
  Raspberry Pi and talk to an Arduino (with a simulated mode, not tested on a real board yet).
- [Engineering track](../tracks/engineering/README.md): units, PID and control.
- [Crypto track](../tracks/crypto/README.md): protecting the command a robot receives, signing
  firmware with a key pair (the public key stays in the robot) and hiding a text with
  encryption. The functions there that can fail return `Ok` or `Err`: see the
  [Result section of the reference](reference.md#errors-without-the-scare-result) first.
- [Finance track](../tracks/finance/README.md): money in exact cents, loans and a ledger.
- [Fuji on one page](reference.md): everything the language has, to keep open on the side while
  you program.

Stuck on an error you didn't understand? The message says the line and almost always gives the
tip. If it still makes no sense, open an issue at https://github.com/NovaDev27/fuji/issues with
the code and the message. A confusing error is a Fuji bug, not yours.
