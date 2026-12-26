# Engineering track: cars, drones and machines

> **The language on one page:** [Fuji on one page](../../docs/reference.md) has all
> the syntax (variables, functions, `type`, `Result`, tests, units) with examples
> that run. Keep it open on the side.
> Never programmed before? Start with [Getting started](../../docs/getting-started.md).

Programming physical things has a trap that has taken down even NASA: **the wrong
unit**. In Fuji, every measure carries its unit, and the language checks every
calculation.

```fuji
let v = 80 km/h
let t = 30 min
print((v * t).to("km"))       // 40 km

let wrong = v + t
```

The unit goes right on the number, with no import: `2 m/s`, `500 ms`, `90 deg`,
`1200 kg`. The ones that exist are listed below. If you write one that doesn't exist
(`5 minutes`), Fuji stops and lists the ones it knows.
`fuji.units.measure(80, "km/h")` also works, and it is how you create a measure when
the unit comes from a variable.

> **Careful: after a number, the name of a unit is always the unit.**
> `2 t` is two tonnes, even if you have a variable called `t`. So this doesn't go
> unnoticed, Fuji **stops with an error** when the unit has the same name as one of
> your variables, and asks for `2 * t`. The names that catch people most are the ones
> physics students use: `t`, `m`, `g`, `h`, `s`, `L`, `N`, `J`, `W`. Prefer `time`,
> `mass`, `height`.
>
> **A compound unit has no spaces:** `2 m/s` is a speed; `2 m / s` would be dividing
> by a variable `s`, and Fuji stops and asks. If you did mean the division, use
> parentheses: `(2 m) / s`.

Because of the last line, that program doesn't even start: Fuji checks the units of
the whole file before running, and not even the `40 km` is printed. Delete the
`wrong` line and it runs.

```
╔══ FUJI ERROR — Units ══════════════════
║  Can't add speed (km/h) and time (min).
║  Tip: this only works with measurements of the same kind. Check if the math makes sense.
║  (Fuji found this before running: no line of the program ran.)
║  Line 5
╚═══════════════════════════════════════════
```

## What is here

| File | What it is |
|---|---|
| `examples/cruise-control.fj` | A 1200 kg car starts from rest and a PID controller takes it to 80 km/h, with air drag. All the physics has units. |
| `examples/water-heater.fj` | How long a kettle and a shower take to heat the water (Q = m · c · ΔT), with temperature in °C, °F and K, and `div`. It has 5 native tests at the end. |
| `examples/engineering_tests.fj` | 14 native tests of units, angles and the PID. |

The examples come with Fuji. Get them once and go into the folder:

```bash
fuji examples
cd fuji-examples
```

You don't need to clone anything from GitHub. (If you already cloned the Fuji source
code you can run from its folder: the paths are the same.) Then:

```bash
fuji tracks/engineering/examples/cruise-control.fj
fuji tracks/engineering/examples/water-heater.fj
fuji --test tracks/engineering/examples
```

Expected output of the last command: `2 suites, 19 cases, 0 failures`.

## `fuji.units`

- `fuji.units.measure(value, "unit")` creates a measure.
- `m.to("km")` converts; `m.value_in("km")` returns just the number.
- `m.value`, `m.unit` and `m.kind` ("length", "speed", ...).
- `+`, `-`, `<`, `>`, `==` and `!=` only between measures of the same kind. Comparing
  meters with seconds is an error, not "false". The result of `+` and `-` stays in the
  unit on the left. `%` and `**` don't exist for measures (you get an error that says
  what to do). For a power, use `fuji.math.pow(3 m, 2)`.
- `*` and `/` combine the units: `kg * m/s2` becomes `N`, `kW * h` becomes energy. The
  result comes in the International System (use `.to(...)` to change it). If the units
  cancel out (`m / m`), it becomes a plain number.
- Units: `mm cm m km`, `g kg t`, `ms s min h`, `Hz`, `m2 cm2 m3 L`, `m/s km/h m/s2`,
  `N kN`, `J kJ Wh kWh`, `W kW MW cv`, `Pa kPa MPa bar`, `V mV kV`, `A mA`, `ohm kohm`,
  `Ah mAh`, `rad deg rad/s deg/s rpm`, `K °C C °F F`. Full list: `fuji.units.list()`.
  `cv` is metric horsepower (735.5 W).
- Angles: `fuji.units.sin(a)`, `cos(a)` and `tan(a)` take an angle (`30 deg`), and
  `fuji.units.arc(angle, radius)` gives the length of the arc. An angle is its own kind:
  it can't be added to a plain number.
- `fuji.math.round(m, 1)` and `fuji.math.abs(m)` work and keep the unit.
- **Temperature:** `25 °C` (or `25 C`), `77 °F`, `298.15 K`. Convert with `.to("K")`.
  Temperature minus temperature gives the difference in `K`; to go up 5 degrees add
  `5 K`. Adding two temperatures or multiplying `°C` is an error (0 °C isn't zero heat):
  convert to `K` first. Mean: `fuji.units.mean([t1, t2])`.
- **Checked before running:** a calculation whose units certainly don't match
  (`2 m + 3 s`, `20 C * 2`) stops the program before the first line runs, with the line
  of the error. Inside a `try` (and in the functions called from there) the calculation
  is only checked when it happens, so `catch` can catch the error.
- `a div b` is whole-number division; between measures of the same kind it says how many
  times one fits: `10 m div 3 m` is `3`.

## `fuji.control`

- `fuji.control.pid(kp, ki, kd)` creates a PID controller.
  - `pid.step(target, measured, dt)` returns the output (a number). Target and measured
    can be numbers or measures of the same kind; `dt` can be a number (seconds) or a time
    measure. With measures, the PID calculates the error in SI units (m/s, not km/h):
    choose the gain with that in mind.
  - `pid.limits(min, max)` clamps the output. It has anti-windup: the integral part
    doesn't keep growing while the output is clamped.
  - `pid.reset()` starts over.
- `fuji.control.clamp(x, min, max)` keeps a value in range. It takes three numbers or
  three measures of the same kind.
- `fuji.control.interpolate(x, x0, y0, x1, y1)` finds the point on the line (for example,
  turning a sensor reading into a distance).

## Honest limits

Fuji runs on a computer (and on a Raspberry Pi, which is a computer), not inside an
Arduino or a car's control unit, and it isn't real time. Use it to learn, to simulate and
to test the logic before building. There are examples that drive the pins of a prototype
(`fuji.pins` and `fuji.serial`, in the [Robotics track](../robotics/README.md)), tested
only without a board. More in [`docs/goals.md`](../../docs/goals.md).
