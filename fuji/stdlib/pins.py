"""
fuji/stdlib/pins.py: the pins (GPIO) of the Raspberry Pi

Turns an LED on, reads a button, controls brightness and speed (PWM), a servo in
degrees and a motor through a driver. On the Raspberry Pi it uses gpiozero (already
part of Raspberry Pi OS). On any other computer you can practice with a SIMULATED
board:

    import fuji.pins as pins
    pins.simulated()                 // delete this line on a real Raspberry
    let led = pins.output(17)        // GPIO17 (BCM number)
    let button = pins.input(27)      // button between GPIO27 and GND
    led.on()
    pins.press(27)                   // simulated only: presses the make-believe button
    print(button.pressed)            // true
    print(pins.state())

Rules:
  - A pin is its GPIO number (BCM), from 2 to 27, not its position on the
    connector. GPIO17, for example, is at physical position 11.
  - PWM and motors go from 0 to 1 (0.5 = half). A servo goes from 0 deg to 180 deg.
  - Time and angle carry a unit: pins.pause(500 ms), servo.move(90 deg).
  - In the simulation the clock is make-believe too: pins.pause() does not hold the
    program, it only moves the clock forward (so tests run right away).

What it is NOT:
  - It is not real time: Linux may delay a command by some milliseconds. No brakes,
    airbags or machines that hurt someone if they are late.
  - A Raspberry pin has 3.3 V and stands little current: always drive a motor
    through a driver (L298N, TB6612...), never straight from the pin.
"""

import math as _math
import sys as _sys
import time as _time
import warnings as _warnings

from ..legacy import RESISTOR as _OLD_RESISTOR, add_old_names as _add_old_names
from fuji.interpreter import show_inside as _show
from fuji.stdlib.units import Measure, measure as _measure, _TIME, _ANGLE

_FREQUENCY = tuple(-e for e in _TIME)          # 1/s

PIN_MIN, PIN_MAX = 2, 27
_MAX_HISTORY = 10_000


def _error(*lines):
    body = "\n".join(f"║  {l}" for l in lines)
    return RuntimeError(
        ("\n"
         "╔══ FUJI ERROR — Pins ══════════════════════\n"
         "{0}\n"
         "╚═══════════════════════════════════════════").format(body)
    )


def _fmt(x):
    return f"{round(x, 6):g}"


# ── Checking the values ─────────────────────────────────────────────────────

def _check_pin(pin, example):
    if isinstance(pin, str) and pin.upper().startswith("GPIO") and pin[4:].isdigit():
        raise _error('Write only the pin number: {0}, without "GPIO".'.format(int(pin[4:])),
                    "Example: {0}".format(example))
    if isinstance(pin, bool) or not isinstance(pin, int):
        raise _error("The pin is a whole number (the GPIO number), but got {0}.".format(_show(pin)),
                    "Example: {0}".format(example))
    if not PIN_MIN <= pin <= PIN_MAX:
        raise _error("GPIO{0} does not exist on the Raspberry Pi connector: use 2 to 27.".format(pin),
                    "Fuji uses the GPIO number (BCM), not the position on the connector.",
                    "E.g. GPIO17 is at physical position 11.")
    return pin


def _fraction(value, name, example):
    if isinstance(value, Measure):
        raise _error("'{0}' is a number from 0 to 1, without a unit, but got {1}.".format(name, value),
                    "Example: {0}".format(example))
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise _error("'{0}' is a number from 0 to 1, but got {1}.".format(name, _show(value)),
                    "Example: {0}".format(example))
    if not 0 <= value <= 1:          # nan ends up here too
        raise _error("'{0}' goes from 0 to 1, but got {1}.".format(name, _show(value)),
                    "0 is nothing, 0.5 is half and 1 is everything. For 75%, write 0.75.")
    return float(value)


def _si(value, dim, name, example, kind):
    if isinstance(value, Measure) and value._dim == dim:
        return float(value._si)
    if isinstance(value, Measure):
        raise _error("'{0}' must be {1}, but got {2} ({3}).".format(name, kind, value, value.kind),
                    "Example: {0}".format(example))
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        raise _error("'{0}' came as a number without a unit ({1}).".format(name, _show(value)),
                    "Write the unit with it. Example: {0}".format(example))
    raise _error("'{0}' must be {1}, but got {2}.".format(name, kind, _show(value)),
                "Example: {0}".format(example))


# ── The board (simulated or a real Raspberry) ───────────────────────────────

class _Board:
    def __init__(self, simulated):
        self.simulated = simulated
        self.used = {}             # pin number -> device
        self.time = 0.0             # make-believe clock (simulated only)
        self.start = _time.monotonic()
        self.history = []

    def now(self):
        return self.time if self.simulated else _time.monotonic() - self.start

    def record(self, text):
        if len(self.history) < _MAX_HISTORY:
            self.history.append(f"{_fmt(self.now())} s: {text}")

    def devices(self):
        seen = []
        for d in self.used.values():
            if d not in seen:
                seen.append(d)
        return sorted(seen, key=lambda d: d._pins[0])

    def close_all(self):
        for d in self.devices():
            d._free()


_board = None


def _board_to_create():
    """The current board; without pins.simulated(), it is the real Raspberry."""
    global _board
    if _board is None:
        _gpiozero()                  # no gpiozero / no Raspberry: explains and stops here
        _board = _Board(simulated=False)
    return _board


def _is_raspberry():
    try:
        with open("/proc/device-tree/model", "rb") as f:
            return b"Raspberry Pi" in f.read()
    except OSError:
        return False


def _no_raspberry():
    return _error("This must run on a Raspberry Pi: this computer does not have the pins (GPIO).",
                 "To practice on a PC, call pins.simulated() before creating the first pin.",
                 "Fuji simulates the board and you see everything with print(pins.state()).")


def _without_python():
    """True in the fuji of the installer (PyInstaller): it can't see the system's Python."""
    return bool(getattr(_sys, "frozen", False))


def _gpiozero():
    try:
        import gpiozero
    except ImportError:
        if _is_raspberry() and _without_python():
            raise _error("This fuji (installed without Python) does not include gpiozero for the pins.",
                        "Only the linux-arm64 package has it: use the 64-bit Raspberry Pi OS",
                        "and reinstall with the installer, or install Fuji through Python.")
        if _is_raspberry():
            raise _error("gpiozero is missing, the library Fuji uses to control the pins.",
                        "On Raspberry Pi OS: sudo apt install python3-gpiozero",
                        "(if Fuji is in a virtual environment: pip install gpiozero)")
        raise _no_raspberry()
    return gpiozero


def _translate(e, pins):
    name = type(e).__name__
    which = "/".join(f"GPIO{p}" for p in pins)
    if name == "BadPinFactory":
        if _is_raspberry() and _without_python():
            # lgpio already comes in the package: what is usually missing is the permission
            return _error("Fuji could not access the pins of this Raspberry Pi.",
                         "Check if your user is in the gpio group:",
                         "sudo usermod -a -G gpio $USER  (then log out and log in again)")
        if _is_raspberry():
            return _error("Fuji could not access the pins of this Raspberry Pi.",
                         "Install the pin library: sudo apt install python3-lgpio",
                         "and check if your user is in the gpio group.")
        return _no_raspberry()
    if name == "GPIOPinInUse":
        return _error("{0} is already in use by another program.".format(which),
                     "Close the other program (or the other terminal) that uses this pin.")
    if name in ("PinInvalidPin", "PinUnknownPi", "PinNoPins"):
        return _error("This Raspberry Pi did not accept {0}.".format(which),
                     "Check the GPIO number (BCM) on the connector drawing: pinout.xyz")
    if name in ("PinPWMUnsupported", "PinPWMError"):
        others = [p for p in (12, 13, 18, 19) if p not in pins]
        items_ = ", ".join(str(p) for p in others[:-1]) + " or {0}".format(others[-1])
        if len(others) < 4:
            # the pin itself already does hardware PWM: suggesting it again does not help
            return _error("{0} has no PWM on this Raspberry Pi right now.".format(which),
                         "It has hardware PWM: check if the audio or another program",
                         "is using the PWM, or try GPIO{0}.".format(items_))
        return _error("{0} has no PWM on this Raspberry Pi.".format(which),
                     "Try GPIO{0}, which have hardware PWM.".format(items_))
    if isinstance(e, PermissionError):
        return _error("No permission to use the pins.",
                     "Put your user in the gpio group: sudo usermod -a -G gpio $USER",
                     "then log out and log in again.")
    return _error("The Raspberry Pi refused the command on {0}.".format(which),
                 "Technical detail: {0}".format(e))


def _real(pins, action):
    """Runs a gpiozero call and turns any error into a clear message."""
    try:
        with _warnings.catch_warnings():
            _warnings.simplefilter("ignore")   # gpiozero's "fallback" warnings
            return action()
    except RuntimeError as e:
        if "FUJI ERROR" in str(e):
            raise
        raise _translate(e, pins)
    except Exception as e:
        raise _translate(e, pins)


# ── Devices ─────────────────────────────────────────────────────────────────

class _Device:
    _kind = "pin"

    def __init__(self, pins, example):
        board = _board_to_create()
        seen = []
        for p in pins:
            _check_pin(p, example)
            if p in seen:
                raise _error("GPIO{0} showed up twice: each wire goes to a different pin.".format(p),
                            "Example: {0}".format(example))
            seen.append(p)
            if p in board.used:
                already = board.used[p]
                raise _error("GPIO{0} is already in use ({1}).".format(p, already),
                            "Use the same variable, or close the other one first with .close().")
        self._board = board
        self._pins = list(pins)
        self._dev = None
        self._closed = False
        for p in pins:
            board.used[p] = self

    @property
    def _which(self):
        return "/".join(f"GPIO{p}" for p in self._pins)

    def _create(self, factory):
        if self._board.simulated:
            return
        try:
            gz = _gpiozero()
            self._dev = _real(self._pins, lambda: factory(gz))
        except RuntimeError:
            self._free()
            raise

    def _check(self):
        if self._board is not _board:
            raise _error(("{0} belongs to an old board: after creating this pin you called "
                         "pins.simulated() or pins.close().").format(self._which),
                        "Create the pin again after that.")
        if self._closed:
            raise _error("{0} was already closed.".format(self._which),
                        "Create the pin again if you need it.")

    def _make(self, action):
        if self._dev is not None:
            _real(self._pins, action)

    def _free(self):
        if self._closed:
            return
        self._closed = True
        for p in self._pins:
            if self._board.used.get(p) is self:
                del self._board.used[p]
        if self._dev is not None:
            try:
                self._dev.close()
            except Exception:
                pass

    def close(self):
        """Lets go of the pin (turns it off and frees it for another use)."""
        if not self._closed:
            self._board.record("{0} closed".format(self._which))
        self._free()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
        return False

    def _state(self):
        return ""

    def __str__(self):
        return f"{type(self).__name__}({self._which}, {self._state()})"

    __repr__ = __str__


class Output(_Device):
    """Digital output: LED, relay (through a module), active buzzer, driver input."""
    _kind = "output"

    def __init__(self, pin):
        super().__init__([pin], "let led = pins.output(17)")
        self._value = 0
        self._create(lambda gz: gz.DigitalOutputDevice(pin, initial_value=False))

    @property
    def is_on(self):
        return self._value == 1

    def on(self):
        self._set(1)

    def off(self):
        self._set(0)

    def toggle(self):
        """If it is on, turns it off; if it is off, turns it on."""
        self._set(1 - self._value)

    def _set(self, v):
        self._check()
        self._make(lambda: self._dev.on() if v else self._dev.off())
        self._value = v
        self._board.record(f"{self._which} {self._state()}")

    def _state(self):
        return "on" if self._value else "off"


class Input(_Device):
    """Digital input: button, limit switch, presence sensor."""
    _kind = "input"

    def __init__(self, pin, resistor="up"):
        resistor = _OLD_RESISTOR.get(resistor, resistor) if isinstance(resistor, str) else resistor
        if resistor not in ("up", "down"):
            raise _error('resistor is "up" or "down", but got {0}.'.format(_show(resistor)),
                        '"up" (default): button between the pin and GND.',
                        '"down": button between the pin and 3.3 V.')
        super().__init__([pin], "let button = pins.input(27)")
        self._up = resistor == "up"
        self._sim_level = 1 if self._up else 0
        self._create(lambda gz: gz.DigitalInputDevice(pin, pull_up=self._up))

    @property
    def level(self):
        """What the pin reads: 1 (3.3 V) or 0 (GND)."""
        self._check()
        if self._dev is not None:
            return int(_real(self._pins, lambda: self._dev.pin.state))
        return self._sim_level

    @property
    def is_pressed(self):
        """true while the button is pressed (already takes the resistor into account)."""
        n = self.level
        return n == 0 if self._up else n == 1

    def _simulate(self, is_pressed):
        self._check()
        self._sim_level = (0 if is_pressed else 1) if self._up else (1 if is_pressed else 0)
        self._board.record(f"{self._which} {self._state()}")

    def _state(self):
        if self._closed:
            return "closed"
        return "{0} (level {1})".format("pressed" if self.is_pressed else "released", self.level)


class PWM(_Device):
    """PWM output: LED brightness, motor speed (through the driver)."""
    _kind = "pwm"

    def __init__(self, pin, frequency=None):
        ex = "let motor = pins.pwm(18, frequency = 1000 Hz)"
        f = 100.0 if frequency is None else _si(frequency, _FREQUENCY, "frequency",
                                                 ex, "a frequency")
        if not 1 <= f <= 10_000:
            raise _error("The PWM frequency goes from 1 Hz to 10000 Hz, but got {0}.".format(frequency),
                        "LED: 100 Hz (the default) no longer flickers. Motor: about 1000 Hz.")
        super().__init__([pin], ex)
        self._f = f
        self._value = 0.0
        self._create(lambda gz: gz.PWMOutputDevice(pin, initial_value=0, frequency=f))

    @property
    def value(self):
        return self._value

    def set(self, value):
        """From 0 to 1: 0 off, 0.5 half, 1 full."""
        v = _fraction(value, "value", "motor.set(0.5)  // half")
        self._check()
        self._make(lambda: setattr(self._dev, "value", v))
        self._value = v
        self._board.record(f"{self._which} {self._state()}")

    def on(self):
        self.set(1)

    def off(self):
        self.set(0)

    def _state(self):
        return f"{_fmt(self._value * 100)}% ({_fmt(self._f)} Hz)"


class Servo(_Device):
    """Hobby servo (SG90, MG996R...) from 0 deg to 180 deg."""
    _kind = "servo"

    def __init__(self, pin, pulse_min=None, pulse_max=None):
        ex = "let s = pins.servo(12, pulse_min = 1 ms, pulse_max = 2 ms)"
        pmin = 0.0005 if pulse_min is None else _si(pulse_min, _TIME, "pulse_min", ex, "a time")
        pmax = 0.0025 if pulse_max is None else _si(pulse_max, _TIME, "pulse_max", ex, "a time")
        if not 0.0003 <= pmin < pmax <= 0.003:
            raise _error("The servo pulse is between 0.3 ms and 3 ms, and the minimum comes before the maximum.",
                        "The usual is 0.5 ms to 2.5 ms (the default) or 1 ms to 2 ms.")
        super().__init__([pin], "let s = pins.servo(12)")
        self._pmin, self._pmax = pmin, pmax
        self._degrees = None
        self._create(lambda gz: gz.AngularServo(
            pin, initial_angle=None, min_angle=0, max_angle=180,
            min_pulse_width=pmin, max_pulse_width=pmax))

    @property
    def angle(self):
        """Where the servo was told to stay (null if it was not told yet)."""
        return None if self._degrees is None else _measure(self._degrees, "deg")

    def move(self, angle):
        rad = _si(angle, _ANGLE, "angle", "s.move(90 deg)", "an angle")
        degrees = round(_math.degrees(rad), 6)
        if not 0 <= degrees <= 180:
            raise _error("The servo goes from 0 deg to 180 deg, but got {0}.".format(angle),
                        "Example: s.move(90 deg)  // middle")
        self._check()
        self._make(lambda: setattr(self._dev, "angle", degrees))
        self._degrees = degrees
        self._board.record(f"{self._which} {self._state()}")

    def release(self):
        """Stops sending pulses: the servo goes loose (and stops buzzing)."""
        self._check()
        self._make(lambda: self._dev.detach())
        self._degrees = None
        self._board.record(f"{self._which} {self._state()}")

    def _state(self):
        return "released" if self._degrees is None else "{0} deg".format(_fmt(self._degrees))


class Motor(_Device):
    """DC motor through a driver (L298N, TB6612, L9110...): two direction wires."""
    _kind = "motor"

    def __init__(self, forward, re, enable=None):
        pins = [forward, re] + ([] if enable is None else [enable])
        super().__init__(pins, "let m = pins.motor(23, 24)  // IN1 and IN2 wires of the driver")
        self._speed = 0.0
        self._create(lambda gz: gz.Motor(forward=forward, backward=re, enable=enable, pwm=True))

    @property
    def speed(self):
        """From -1 (full backward) to 1 (full forward); 0 is stopped."""
        return self._speed

    def forward(self, speed=1):
        v = _fraction(speed, "speed", "m.forward(0.6)")
        self._check()
        self._make(lambda: self._dev.forward(v))
        self._speed = v
        self._board.record(f"{self._which} {self._state()}")

    def backward(self, speed=1):
        v = _fraction(speed, "speed", "m.backward(0.6)")
        self._check()
        self._make(lambda: self._dev.backward(v))
        self._speed = -v
        self._board.record(f"{self._which} {self._state()}")

    def stop(self):
        self._check()
        self._make(lambda: self._dev.stop())
        self._speed = 0.0
        self._board.record(f"{self._which} {self._state()}")

    def _state(self):
        if self._speed > 0:
            return "forward {0}%".format(_fmt(self._speed * 100))
        if self._speed < 0:
            return "backward {0}%".format(_fmt(-self._speed * 100))
        return "stopped"


# ── Functions of the module ─────────────────────────────────────────────────

def output(pin):
    return Output(pin)


def input_(pin, resistor="up"):
    return Input(pin, resistor)


def pwm(pin, frequency=None):
    return PWM(pin, frequency)


def servo(pin, pulse_min=None, pulse_max=None):
    return Servo(pin, pulse_min, pulse_max)


def motor(forward, re, enable=None):
    return Motor(forward, re, enable)


def simulated():
    """Starts a new simulated board, with every pin free."""
    global _board
    if _board is not None and not _board.simulated and _board.used:
        raise _error("pins.simulated() must come before creating the first pin.",
                    "Put it at the start of the program.")
    if _board is not None:
        _board.close_all()
    _board = _Board(simulated=True)


def mode():
    """"simulated", "raspberry" or "none" (no pin created yet)."""
    if _board is None:
        return "none"
    return "simulated" if _board.simulated else "raspberry"


def _simulated_input(pin, verb):
    if _board is None or not _board.simulated:
        raise _error("pins.{0}() only exists on the simulated board.".format(verb),
                    "On a real Raspberry, press the button with your finger.",
                    "To practice on a PC, call pins.simulated() at the start.")
    _check_pin(pin, "pins.{0}(27)".format(verb))
    d = _board.used.get(pin)
    if not isinstance(d, Input):
        has = "GPIO{0} is {1} {2}".format(pin, "an" if d._kind[0] in "aeio" else "a", d._kind) if d else "GPIO{0} was not created".format(pin)
        raise _error("pins.{0}({1}) needs an input on that pin, but {2}.".format(verb, pin, has),
                    "Create it first: let button = pins.input({0})".format(pin))
    return d


def press(pin):
    """Simulated: presses the make-believe button on this pin."""
    _simulated_input(pin, "press")._simulate(True)


def release(pin):
    """Simulated: releases the make-believe button on this pin."""
    _simulated_input(pin, "release")._simulate(False)


def pause(time):
    """Waits for some time (e.g. 500 ms). In the simulation it only moves the clock."""
    s = _si(time, _TIME, "time", "pins.pause(500 ms)", "a time")
    if s < 0:
        raise _error("Can't pause for a negative time ({0}).".format(time))
    if s > 3600:
        raise _error("A pause of {0} is too long: the maximum is 1 h at a time.".format(time))
    if _board is not None and _board.simulated:
        _board.time += s
    else:
        _time.sleep(s)


def time():
    """Time since the board started (in the simulation, the make-believe clock)."""
    return _measure(round(_board.now(), 6) if _board else 0.0, "s")


def state():
    """A text with each pin in use and what it is doing."""
    if _board is None:
        return "No pin in use yet."
    name = "Simulated board (Raspberry Pi)" if _board.simulated else "Raspberry Pi"
    disp = _board.devices()
    if not disp:
        return "{0}: no pin in use.".format(name)
    lines = [f"{name}, {_fmt(_board.now())} s:"]
    for d in disp:
        lines.append(f"  {d._which:<16}{d._kind:<9}{d._state()}")
    return "\n".join(lines)


def history():
    """A list of what happened on the pins, with the time of each thing."""
    return list(_board.history) if _board else []


def close():
    """Lets go of every pin. After this, create the pins again.

    A simulated board stays simulated (a new one, with the clock at zero).
    """
    global _board
    if _board is None:
        return
    _board.close_all()
    _board = _Board(simulated=True) if _board.simulated else None


MODULE = {
    "output": output,
    "input": input_,
    "pwm": pwm,
    "servo": servo,
    "motor": motor,
    "simulated": simulated,
    "mode": mode,
    "press": press,
    "release": release,
    "pause": pause,
    "time": time,
    "state": state,
    "history": history,
    "close": close,
}

_add_old_names(globals())          # names from before 2.0 (fuji/legacy.py)
