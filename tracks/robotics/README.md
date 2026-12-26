# Robotics track: program a robot and watch it drive

> **Before this track:** preferably the [Engineering track](../engineering/README.md),
> which explains units and PID. The whole syntax is in
> [Fuji on one page](../../docs/reference.md).
> Never programmed before? Start with [Getting started](../../docs/getting-started.md).

A two-wheeled robot (the same design as a robot vacuum or an Arduino car) in an
arena with walls and boxes. You write the control in Fuji, the physics runs
underneath and at the end you get an animation that opens in the browser.

```fuji
import fuji.robot as robot

let arena = robot.arena(3 m, 2 m)
arena.box(1.2 m, 0.6 m, 40 cm, 80 cm)
arena.target(2.6 m, 1.6 m)

let r = robot.robot(arena, 0.3 m, 0.3 m, 0 deg)
r.wheels(0.3 m/s, 0.3 m/s)
r.step(100 ms)
print(r.distance())           // how far until it hits something, by ultrasound
```

Notice: **everything physical has a unit**. `r.wheels(0.3, 0.3)` gives an error
and explains why, because on a real robot a number without a unit is a bug waiting
to happen.

## What is here

| File | What it is |
|---|---|
| `examples/go-to-target.fj` | Mission 1: a PID points the robot at the target and the side sensors steer around two boxes. |
| `examples/follow-wall.fj` | Mission 2: a U-shaped corridor. The robot doesn't know where the target is, it only follows the wall on the left with a PID on the diagonal sensor (sensors only, no answer key). |
| `examples/robotics_tests.fj` | 12 native tests: units on numbers, movement, sensor, crash, saturation and target. |
| `examples/raspberry-pins.fj` | Raspberry Pi: blinks an LED, fades another one in (PWM), moves a servo and waits for the button. On a PC it runs on the simulated board. |
| `examples/arduino-serial.fj` | Arduino over USB: automatic light (reads the sensor, turns the LED on if it is dark). On a PC it talks to a pretend Arduino. |
| `arduino/fuji_serial/fuji_serial.ino` | The program that goes INSIDE the Arduino (C++), the other side of the conversation. |
| `examples/hardware_tests.fj` | 9 native tests of the pins and the serial port, with no board at all. |

The examples come with Fuji. Get them once and go into the folder:

```bash
fuji examples
cd fuji-examples
```

You don't need to clone anything from GitHub. (If you already cloned the Fuji
source code you can run from its folder: the paths are the same.) Then:

```bash
fuji tracks/robotics/examples/go-to-target.fj
# Ok("Reached the target at 16.0 s, moved 4.02 m")
# animation: .../go-to-target.html      <- open it in the browser

fuji --test tracks/robotics/examples
# 2 suites, 21 cases, 0 failures
```

The animation is an HTML file that works offline. It has play, pause, speed (1x to
8x) and a timeline, and shows the trail, the sensor beam and the position, heading
and speed of each wheel at every moment.

## The API

**Arena**
- `robot.arena(width, height)` creates the arena with the four walls around it (up to 50 m x 50 m).
- `arena.box(x, y, width, height)` adds an obstacle; `x, y` is the bottom left corner.
- `arena.wall(x1, y1, x2, y2)` adds a thin wall between two points.
- `arena.target(x, y)` marks the target (15 cm radius).

The target has to be inside the arena and outside the boxes; if it isn't, Fuji
tells you right away, instead of letting the robot look for an impossible target.

**Robot** (a 20 cm circle, wheels 18 cm apart)
- `robot.robot(arena, x, y, heading)` creates the robot. If it starts touching something, that is an error.
- `r.wheels(left, right)` sets the speed of each wheel, from -0.5 m/s to 0.5 m/s. Above that it saturates at the limit and `r.saturated` becomes `true`.
- `r.stop()` stops both wheels.
- `r.step(dt)` moves the physics forward (up to 1 s at a time; 50 to 200 ms is typical).

**Sensors: what a real robot would also have**
- `r.distance()` is the front ultrasound: from 0 to 2 m, measured from the front of the robot.
- `r.distance(-90 deg)` points the sensor to another side (positive = left).
- `r.compass()` gives the robot's heading from 0 to 360 deg.
- `r.crashed`: the bumper. If it touched something, the robot stops and doesn't move again.

**The simulation's truth: the answer key, for checking and debugging**

A real robot **doesn't know** where it is or where the target is, unless it has
GPS, a camera or a map. These functions are the simulation giving you the answer.
Using them at first helps you learn (mission 1 uses `angle_to_target`); a control
that depends on them isn't ready for a real robot yet.
- `r.x`, `r.y`: the exact position.
- `r.angle_to_target()`: how much to turn to face the target, from -180 to 180 deg (positive = left).
- `r.distance_to_target()`, `r.odometer` (how far it has moved) and `r.time`.
- `r.arrived` and `robot.check(r)`, which returns `Ok("Reached the target at ...")` or an `Err` with what went wrong.
- `r.animate("file.html")` writes the animation and returns the path of the file. It keeps up to ~33 simulated minutes; past that, the page says so.

**Coordinates:** `x` grows to the right, `y` grows up, and the origin is the bottom
left corner. Heading `0 deg` looks right and `90 deg` looks up.

## Limits (up front)

- It is a **simulation**. It doesn't run on a microcontroller and it isn't real time.
- The physics is ideal: no slipping, no motor inertia, **no sensor noise**. The
  ultrasound is a single ray; a real one is a cone of about 15 to 30 degrees and
  sees corners and side obstacles that this one doesn't. A real robot makes more
  mistakes, and a control that only works in the clean simulation isn't ready yet.
- There is no camera, lidar, separate encoder per wheel or multiple robots yet.
- The hardware modules (`fuji.pins` and `fuji.serial`) were tested on the simulated
  board, with gpiozero's mock board and with pyserial's loopback. **They haven't
  been tested on a real board yet** (see below).

## From the simulator to real hardware

Two modules take your program off the screen:

- `fuji.pins`: the pins (GPIO) of the **Raspberry Pi**. Fuji runs on the Pi itself.
- `fuji.serial`: an **Arduino** (or ESP32, or any board) plugged into USB. Fuji runs
  on the PC or on the Pi and sends lines of text; the `.ino` sketch on the Arduino
  obeys.

Both have a **simulated** mode, which runs on any computer. That is how the
examples start (`let SIMULATED = true`) and how the tests run with no board.

> **Up front:** tested on the simulated board, with gpiozero's mock board (the same
> library that drives the real pins) and with pyserial's loopback. **Not tested yet
> on a real Raspberry Pi or a real Arduino.** If you try it, tell us what happened in
> the [issues](https://github.com/NovaDev27/fuji/issues).

### Safety before connecting wires

- **A Raspberry Pi pin is 3.3 V.** Never connect 5 V to a pin (it burns the Pi). A
  sensor that returns 5 V (the echo of the HC-SR04 ultrasound, for example) needs a
  voltage divider.
- **A pin gives little current.** Always use a resistor (330 ohm) with an LED. A
  motor, relay or solenoid **never goes straight to the pin**: use a driver (L298N,
  TB6612) or a relay module, with its own supply and its GND joined to the Pi's.
- **Servo:** a small one (SG90) can use the Pi's 5 V; anything bigger needs a
  separate 5 V supply.
- **Turn the board off before touching the wires.**
- **It isn't real time.** Linux can delay a command by milliseconds and the PWM is
  done in software: the servo may shake a little. It is good for prototypes and for
  learning, not for anything that hurts someone if it is late.

### Raspberry Pi: `fuji.pins`

1. Use the **64-bit** Raspberry Pi OS (Bookworm or newer).
2. Install Fuji on the Pi with the installer that doesn't need Python (README,
   [Install](../../README.md#install) section): the `linux-arm64` package already
   comes with gpiozero and lgpio, which drive the pins and do PWM (on the Pi 5 too).
   The build checks this with gpiozero's mock board; it hasn't been tested on a real
   Pi yet.
   Prefer Python, or running the 32-bit Raspberry Pi OS? Clone the repository and,
   inside it, run `pip install -e ".[raspberry]"`.
   Either way, your user has to be in the `gpio` group (on Raspberry Pi OS it
   already is).
3. With the Pi turned off, build the circuit described at the top of `examples/raspberry-pins.fj`.
4. In the file, change `let SIMULATED = true` to `false` and run:
   `fuji tracks/robotics/examples/raspberry-pins.fj`

```fuji
import fuji.pins as pins

pins.simulated()                   // on a real Raspberry Pi, delete this line
let led = pins.output(17)          // GPIO17
let button = pins.input(27)        // button between GPIO27 and GND
let motor = pins.motor(23, 24)     // IN1 and IN2 wires of the driver

pins.press(27)                     // only when simulated: the pretend finger
if button.is_pressed {
    led.on()
    motor.forward(0.6)             // 60% forward
}
print(pins.state())
```

A pin is always the **GPIO number** (BCM), from 2 to 27, not the position on the
header: GPIO17 is at physical position 11. The header diagram is at
[pinout.xyz](https://pinout.xyz).

| What | How |
|---|---|
| Output (LED, relay through a module) | `let led = pins.output(17)`, `led.on()`, `led.off()`, `led.toggle()`, `led.is_on` |
| Input (button, limit switch) | `let b = pins.input(27)`, `b.is_pressed`, `b.level` (1 or 0). Default: button to GND, no resistor. Button to 3.3 V: `pins.input(27, resistor = "down")` |
| PWM (brightness, speed) | `let light = pins.pwm(18)`, `light.set(0.5)` (from 0 to 1; 75% is 0.75), `light.value`. Motor: `pins.pwm(18, frequency = 1000 Hz)` |
| Servo | `let arm = pins.servo(12)`, `arm.move(90 deg)` (from 0 to 180 deg), `arm.angle`, `arm.release()`. If it buzzes at the ends: `pins.servo(12, pulse_min = 1 ms, pulse_max = 2 ms)` |
| Motor through a driver | `let m = pins.motor(23, 24)`, `m.forward(0.6)`, `m.backward(0.6)`, `m.stop()`, `m.speed` (from -1 to 1). With an enable pin: `pins.motor(23, 24, enable = 25)` |
| Wait | `pins.pause(500 ms)`. When simulated the clock is pretend: it doesn't block, it only moves `pins.time()` forward |
| See everything | `print(pins.state())`, `pins.history()` (a list of what happened, with the time) |
| Only when simulated | `pins.simulated()` at the start; `pins.press(27)` and `pins.release(27)` |
| Finish | `led.close()` or `pins.close()` (turns off and releases everything). `with pins.output(17) as led { ... }` closes by itself |

Without `pins.simulated()` on a computer that isn't a Raspberry Pi, Fuji stops with
an explanation (and says how to practice on the PC) instead of pretending that it
turned something on.

### Arduino over USB: `fuji.serial`

1. Open `arduino/fuji_serial/fuji_serial.ino` in the Arduino IDE and upload it to the board.
2. **Close the Serial Monitor** in the IDE (only one program can use the port at a time).
3. Find the port: `print(serial.ports())`. On Windows it is `COM3`, `COM4`...; on Linux
   and Raspberry Pi, `/dev/ttyACM0` or `/dev/ttyUSB0`.
4. In `examples/arduino-serial.fj`, change `SIMULATED` to `false`, put the port in
   `PORT` and run it.

```fuji
import fuji.serial as serial

let ard = serial.simulated()         // for real: serial.open("COM3", 9600)
print(ard.read_line(3 s))            // Ok("READY"): the Arduino is on
match ard.ask("READ", 1 s) {
    Ok(answer) -> print(answer)      // SENSOR 512
    Err(reason) -> print("nothing:", reason)
}
ard.close()
```

| What | How |
|---|---|
| Open | `serial.open("COM3", 9600)`. The speed is the same as in the sketch's `Serial.begin(...)`. It waits 2 s after opening, because the Arduino restarts when the port opens (`wait = 0 s` changes that) |
| Send | `ard.send("LED 1")`: just the text; Fuji adds the line ending |
| Receive | `ard.read_line(1 s)` returns `Ok(text)`, or `Err(reason)` if nothing arrives in time. It never hangs forever |
| Send and wait for the answer | `ard.ask("READ", 1 s)` |
| Throw away what arrived | `ard.clear()` |
| Close | `ard.close()`, or `with serial.open("COM3", 9600) as ard { ... }` |
| Practice with no board | `serial.simulated()` imitates `fuji_serial.ino`; `ard.arduino.sensor = 700` changes the pretend reading and `ard.arduino.led` shows the LED. `serial.open("loop://")` returns everything you send |

If the port doesn't exist, is busy or has no permission (Linux:
`sudo usermod -a -G dialout $USER`), Fuji explains what to do and lists the ports
that exist right now.
