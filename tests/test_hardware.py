"""tests/test_hardware.py — Raspberry Pi pins and Arduino serial
Everything runs without a board: the simulated board (fuji.pins), the pretend
Arduino and pyserial's loopback (fuji.serial). The real Raspberry path is
tested with gpiozero's MockFactory, when gpiozero is installed.
What matters here: the error always explains, never a traceback or INTERNAL ERROR.
"""
import io
import os
import subprocess
import sys
import types

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from fuji.lexer       import Lexer
from fuji.parser      import Parser
from fuji.interpreter import Interpreter, FujiOutput, FujiOk, FujiErr
import fuji.stdlib.pins as pins_mod
import fuji.stdlib.serial as serial_mod

HEADER = "import fuji.pins as pins\nimport fuji.serial as serial\n"
PYTHON = ("Traceback", "INTERNAL ERROR", "NoneType", "Error:", "File \"")


@pytest.fixture(autouse=True)
def clean_board():
    pins_mod._board = None
    yield
    try:
        pins_mod.close()
    finally:
        pins_mod._board = None


def run(src):
    out = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(HEADER + src).tokenize()).parse())
    return out.getvalue().strip()


def error(src) -> str:
    with pytest.raises(RuntimeError) as exc:
        run(src)
    msg = str(exc.value)
    assert "FUJI ERROR" in msg, msg
    for p in PYTHON:
        assert p not in msg, msg
    return msg


# ── Pins: simulated board ───────────────────────────────────────────────────

def test_led_turns_on_and_off():
    assert run("pins.simulated()\nlet led = pins.output(17)\nprint(led.is_on)\n"
               "led.on()\nprint(led.is_on, led)\nled.off()\nprint(led.is_on)") == \
        "false\ntrue Output(GPIO17, on)\nfalse"


def test_pretend_button():
    out = run("pins.simulated()\nlet b = pins.input(27)\nprint(b.is_pressed)\n"
                "pins.press(27)\nprint(b.is_pressed, b.level)\npins.release(27)\nprint(b.is_pressed)")
    assert out == "false\ntrue 0\nfalse"


def test_button_with_pull_down_resistor():
    out = run('pins.simulated()\nlet b = pins.input(22, resistor = "down")\n'
                "print(b.level)\npins.press(22)\nprint(b.is_pressed, b.level)")
    assert out == "0\ntrue 1"


def test_pwm_servo_motor_and_state():
    out = run("pins.simulated()\nlet light = pins.pwm(18, frequency = 1000 Hz)\n"
                "light.set(0.75)\nlet arm = pins.servo(12)\narm.move(90 deg)\n"
                "let m = pins.motor(23, 24)\nm.backward(0.5)\nprint(light.value, arm.angle, m.speed)\n"
                "print(pins.state())")
    lines = out.splitlines()
    assert lines[0] == "0.75 90 deg -0.5"
    assert "GPIO18" in out and "75% (1000 Hz)" in out
    assert "90 deg" in lines[2] and "backward 50%" in out


def test_pause_in_simulated_mode_does_not_block(monkeypatch):
    import time
    monkeypatch.setattr(time, "sleep", lambda s: pytest.fail("it really slept"))
    assert run("pins.simulated()\npins.pause(1 h)\nprint(pins.time())") == "3600 s"


def test_simulated_again_starts_a_new_board():
    msg = error("pins.simulated()\nlet led = pins.output(17)\npins.simulated()\nled.on()")
    assert "old board" in msg
    # and pin 17 is free on the new board
    assert run("pins.simulated()\nlet a = pins.output(17)\npins.simulated()\n"
               "let b = pins.output(17)\nb.on()\nprint(b.is_on)") == "true"


def test_close_releases_the_pin():
    assert run("pins.simulated()\nlet a = pins.output(17)\na.close()\n"
               "let b = pins.output(17)\nprint(pins.mode())") == "simulated"
    assert "was already closed" in error("pins.simulated()\nlet a = pins.output(17)\na.close()\na.on()")


def test_with_closes_the_pin():
    assert run("pins.simulated()\nwith pins.output(17) as led {\n  led.on()\n}\n"
               "print(pins.state())") == "Simulated board (Raspberry Pi): no pin in use."


# ── Pins: checks ────────────────────────────────────────────────────────────

@pytest.mark.parametrize("src, piece", [
    ("pins.output(40)", "GPIO40 does not exist"),
    ("pins.output(1)", "use 2 to 27"),
    ('pins.output("GPIO17")', "Write only the pin number: 17"),
    ("pins.output(17.5)", "whole number"),
    ("pins.output(true)", "whole number"),
    ("pins.output(17)\npins.input(17)", "GPIO17 is already in use"),
    ("pins.motor(23, 23)", "showed up twice"),
    ("pins.pwm(18).set(1.5)", "goes from 0 to 1"),
    ("pins.pwm(18).set(50)", "For 75%, write 0.75"),
    ("pins.pwm(18).set(0.5 m)", "without a unit"),
    ("pins.pwm(18, frequency = 1000)", "without a unit"),
    ("pins.pwm(18, frequency = 50 m)", "must be a frequency"),
    ("pins.pwm(18, frequency = 20000 Hz)", "from 1 Hz to 10000 Hz"),
    ("pins.servo(12).move(200 deg)", "from 0 deg to 180 deg"),
    ("pins.servo(12).move(90)", "without a unit"),
    ("pins.servo(12).move(90 m)", "must be an angle"),
    ("pins.servo(12, pulse_min = 3 ms, pulse_max = 1 ms)", "minimum comes before"),
    ("pins.motor(23, 24).forward(-1)", "goes from 0 to 1"),
    ("pins.pause(500)", "without a unit"),
    ("pins.pause(-1 s)", "negative"),
    ('pins.input(27, resistor = "middle")', '"up" or "down"'),
    ("pins.output(17)\npins.press(17)", "GPIO17 is an output"),
    ("pins.press(27)", "GPIO27 was not created"),
])
def test_checks_with_a_message(src, piece):
    assert piece in error("pins.simulated()\n" + src)


def test_simulated_after_a_real_pin(monkeypatch):
    pins_mod.simulated()
    pins_mod.output(17)
    pins_mod._board.simulated = False      # pretends that 17 was created on the Raspberry
    assert "must come before" in error("pins.simulated()")


def test_press_without_simulated_mode():
    pins_mod._board = pins_mod._Board(simulated=False)
    assert "only exists on the simulated board" in error("pins.press(27)")


# ── Pins: no Raspberry, no gpiozero ─────────────────────────────────────────

def test_no_gpiozero_and_no_raspberry(monkeypatch):
    monkeypatch.setitem(sys.modules, "gpiozero", None)
    monkeypatch.setattr(pins_mod, "_is_raspberry", lambda: False)
    msg = error("let led = pins.output(17)")
    assert "must run on a Raspberry Pi" in msg and "pins.simulated()" in msg


def test_no_gpiozero_on_a_raspberry(monkeypatch):
    monkeypatch.setitem(sys.modules, "gpiozero", None)
    monkeypatch.setattr(pins_mod, "_is_raspberry", lambda: True)
    assert "sudo apt install python3-gpiozero" in error("let led = pins.output(17)")


def _fake_gpiozero(exception):
    def explode(*a, **k):
        raise exception
    return types.SimpleNamespace(DigitalOutputDevice=explode, DigitalInputDevice=explode,
                                 PWMOutputDevice=explode, AngularServo=explode, Motor=explode)


def test_gpiozero_without_a_board(monkeypatch):
    BadPinFactory = type("BadPinFactory", (ImportError,), {})
    monkeypatch.setitem(sys.modules, "gpiozero",
                        _fake_gpiozero(BadPinFactory("Unable to load any default pin factory!")))
    monkeypatch.setattr(pins_mod, "_is_raspberry", lambda: False)
    msg = error("let led = pins.output(17)")
    assert "must run on a Raspberry Pi" in msg
    # the pin didn't get stuck: you can go to simulated mode and use 17
    assert run("pins.simulated()\nlet led = pins.output(17)\nprint(led.is_on)") == "false"


def test_fuji_without_python_on_a_raspberry_does_not_say_to_use_apt(monkeypatch):
    # The installer's fuji doesn't see the system's Python: apt install doesn't solve it.
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(pins_mod, "_is_raspberry", lambda: True)
    monkeypatch.setitem(sys.modules, "gpiozero", None)
    msg = error("let led = pins.output(17)")
    assert "linux-arm64" in msg and "apt install" not in msg

    BadPinFactory = type("BadPinFactory", (ImportError,), {})
    monkeypatch.setitem(sys.modules, "gpiozero",
                        _fake_gpiozero(BadPinFactory("Unable to load any default pin factory!")))
    msg = error("let led = pins.output(17)")
    assert "gpio group" in msg and "apt install" not in msg


def test_pin_in_use_by_another_program(monkeypatch):
    GPIOPinInUse = type("GPIOPinInUse", (Exception,), {})
    monkeypatch.setitem(sys.modules, "gpiozero", _fake_gpiozero(GPIOPinInUse("pin 17 in use")))
    assert "in use by another program" in error("let led = pins.output(17)")


def test_refused_pwm_does_not_suggest_the_same_pin(monkeypatch):
    PinPWMUnsupported = type("PinPWMUnsupported", (Exception,), {})
    monkeypatch.setitem(sys.modules, "gpiozero", _fake_gpiozero(PinPWMUnsupported("no pwm")))
    msg = error("let m = pins.pwm(18)")
    assert "GPIO18" in msg
    assert "GPIO12, 13 or 19" in msg and "18 or" not in msg and ", 18" not in msg
    # on a pin without hardware PWM, all four are still the suggestion
    msg = error("let m = pins.pwm(17)")
    assert "GPIO12, 13, 18 or 19" in msg


def test_no_permission(monkeypatch):
    monkeypatch.setitem(sys.modules, "gpiozero", _fake_gpiozero(PermissionError(13, "negado")))
    assert "gpio group" in error("let led = pins.output(17)")


def test_cli_without_a_raspberry_shows_no_traceback(tmp_path):
    prog = tmp_path / "led.fj"
    prog.write_text("import fuji.pins as pins\nlet led = pins.output(17)\nled.on()\n",
                    encoding="utf-8")
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, os.path.join(ROOT, "main.py"), str(prog)],
                       capture_output=True, text=True, encoding="utf-8", env=env, timeout=60)
    out = r.stdout + r.stderr
    assert r.returncode == 1
    assert "FUJI ERROR — Pins" in out and "Raspberry Pi" in out
    assert "Traceback" not in out and "INTERNAL ERROR" not in out


# ── Pins: the real Raspberry path, with gpiozero's MockFactory ─────────────

@pytest.fixture
def mock_gpio():
    gz = pytest.importorskip("gpiozero")
    from gpiozero.pins.mock import MockFactory, MockPWMPin
    before = gz.Device.pin_factory
    gz.Device.pin_factory = MockFactory(pin_class=MockPWMPin)
    yield gz.Device.pin_factory
    pins_mod.close()
    gz.Device.pin_factory.reset()
    gz.Device.pin_factory = before


def test_real_gpiozero_with_mock(mock_gpio):
    led = pins_mod.output(17)
    assert pins_mod.mode() == "raspberry"
    led.on()
    assert mock_gpio.pin(17).state == 1 and led.is_on
    led.off()
    assert mock_gpio.pin(17).state == 0

    button = pins_mod.input_(27)
    assert button.is_pressed is False and button.level == 1
    mock_gpio.pin(27).drive_low()
    assert button.is_pressed is True and button.level == 0

    light = pins_mod.pwm(18)
    light.set(0.25)
    assert mock_gpio.pin(18).state == pytest.approx(0.25)

    m = pins_mod.motor(23, 24)
    m.forward(0.6)
    assert mock_gpio.pin(23).state == pytest.approx(0.6) and mock_gpio.pin(24).state == 0
    m.backward(0.3)
    assert mock_gpio.pin(24).state == pytest.approx(0.3) and mock_gpio.pin(23).state == 0

    from fuji.stdlib.units import measure
    arm = pins_mod.servo(12)
    arm.move(measure(90, "deg"))
    # 90 deg = 1.5 ms in a 20 ms frame
    assert mock_gpio.pin(12).state == pytest.approx(1.5 / 20, rel=1e-3)
    arm.release()
    assert arm.angle is None

    assert "Raspberry Pi," in pins_mod.state()


def test_gpiozero_mock_pin_without_pwm(mock_gpio):
    from gpiozero.pins.mock import MockFactory
    import gpiozero
    gpiozero.Device.pin_factory = MockFactory()       # pins without PWM
    msg = str(pytest.raises(RuntimeError, pins_mod.pwm, 18).value)
    assert "has no PWM" in msg and "FUJI ERROR" in msg


# ── Serial: pretend Arduino ─────────────────────────────────────────────────

def test_arduino_simulated_talks():
    out = run("let ard = serial.simulated(sensor = 300)\nprint(ard.read_line())\n"
                'print(ard.ask("LED 1"), ard.arduino.led)\n'
                'print(ard.ask("READ", 500 ms))\nprint(ard.read_line(200 ms))\n'
                "print(ard.arduino.received)")
    assert out.splitlines() == ['Ok("READY")', 'Ok("OK") 1', 'Ok("SENSOR 300")',
                                  'Err("Nothing arrived in 200 ms.")', '["LED 1", "READ"]']


@pytest.mark.parametrize("src, piece", [
    ("serial.simulated().read_line(2)", "without a unit"),
    ("serial.simulated().read_line(2 m)", "must be a time"),
    ("serial.simulated().read_line(2 h)", "too long"),
    ("serial.simulated().send(5)", "send() sends text"),
    ("serial.simulated(sensor = 2000)", "0 to 1023"),
    ("let a = serial.simulated()\na.arduino.sensor = 1.5", "0 to 1023"),
    ("let a = serial.simulated()\na.close()\na.send(\"LED 1\")", "was already closed"),
    ('serial.open("COM3", 1234)', "is not a common one"),
    ("serial.open(3)", "text with its name"),
    ('serial.open("loop://", 9600, wait = 1)', "without a unit"),
])
def test_serial_checks(src, piece):
    assert piece in error(src)


class _DroppingConnection:
    timeout = 1
    def write(self, data): raise OSError(5, "device is gone")
    def readline(self): raise OSError(5, "device is gone")
    def flush(self): pass
    def close(self): pass


def test_dropped_connection_explains():
    port = serial_mod.Port(_DroppingConnection(), "COM3", 9600)
    msg = str(pytest.raises(RuntimeError, port.send, "LED 1").value)
    assert "dropped while trying to send" in msg and "cable" in msg
    msg = str(pytest.raises(RuntimeError, port.read_line).value)
    assert "dropped while trying to read" in msg


def test_stuck_send_explains():
    SerialTimeoutException = type("SerialTimeoutException", (Exception,), {})

    class Stuck(_DroppingConnection):
        def write(self, data): raise SerialTimeoutException("Write timeout")

    msg = str(pytest.raises(RuntimeError, serial_mod.Port(Stuck(), "COM3", 9600).send, "x").value)
    assert "is not receiving" in msg


# ── Serial: real pyserial (loopback and a port that doesn't exist) ──────────

def test_loopback_round_trip():
    pytest.importorskip("serial")
    out = run('with serial.open("loop://", 115200) as p {\n'
                '  p.send("hi, Arduino")\n  print(p.read_line(500 ms))\n'
                '  print(p.ask("LED 1"))\n  print(p.read_line(100 ms))\n'
                "  print(p)\n}")
    assert out.splitlines() == ['Ok("hi, Arduino")', 'Ok("LED 1")', 'Err("Nothing arrived in 100 ms.")',
                                  'Port("loop://", 115200, open)']


def test_loopback_piece_without_end_of_line():
    pytest.importorskip("serial")
    p = serial_mod.open_("loop://")
    p._con.write(b"middle")
    r = p.read_line()
    assert isinstance(r, FujiErr) and "piece" in r.value
    p.close()
    assert not p.is_open


def test_with_closes_a_real_port():
    pytest.importorskip("serial")
    assert "was already closed" in error('let stored = null\nwith serial.open("loop://") as p {\n'
                                    "  stored = p\n}\nstored.send(\"hi\")")


def test_port_that_does_not_exist():
    pytest.importorskip("serial")
    name = "COM250" if sys.platform == "win32" else "/dev/ttyFujiDoesNotExist"
    msg = error(f'serial.open("{name}", 9600)')
    assert f'The port "{name}"' in msg


def test_busy_port(monkeypatch):
    ps = pytest.importorskip("serial")
    def busy(*a, **k):
        raise ps.SerialException("could not open port 'COM3': PermissionError(13, 'Access is denied.', None, 5)")
    monkeypatch.setattr(ps, "serial_for_url", busy)
    msg = error('serial.open("COM3", 9600)')
    assert "busy" in msg and "Serial Monitor" in msg


def test_ports_returns_a_list_of_text():
    pytest.importorskip("serial")
    ports = serial_mod.ports()
    assert isinstance(ports, list) and all(isinstance(p, str) for p in ports)


@pytest.mark.parametrize("src", ['serial.open("COM3", 9600)', "serial.ports()"])
def test_without_pyserial(monkeypatch, src):
    for name in ("serial", "serial.tools", "serial.tools.list_ports"):
        monkeypatch.setitem(sys.modules, name, None)
    msg = error(src)
    assert "pyserial is missing" in msg and "serial.simulated()" in msg


def test_simulated_mode_does_not_need_pyserial(monkeypatch):
    monkeypatch.setitem(sys.modules, "serial", None)
    assert run('print(serial.simulated().read_line())') == 'Ok("READY")'


# ── The track examples, from end to end ─────────────────────────────────────

def _example(name):
    src = open(os.path.join(ROOT, "tracks", "robotics", "examples", name), encoding="utf-8").read()
    out = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(src).tokenize()).parse())
    return out.getvalue().strip().splitlines()


def test_raspberry_pins_example():
    lines = _example("raspberry-pins.fj")
    assert "pressed: LED on GPIO17 is on" in lines
    assert any("GPIO18" in l and "100%" in l for l in lines)


def test_arduino_serial_example():
    assert _example("arduino-serial.fj") == [
        "Arduino: READY", "light 512 -> LED false", "light 512 -> LED false", "light 120 -> LED true"]


def test_examples_start_simulated_and_say_how_to_connect():
    for name in ("raspberry-pins.fj", "arduino-serial.fj"):
        txt = open(os.path.join(ROOT, "tracks", "robotics", "examples", name), encoding="utf-8").read()
        assert "let SIMULATED = true" in txt


def test_arduino_sketch_speaks_the_same_protocol():
    ino = open(os.path.join(ROOT, "tracks", "robotics", "arduino", "fuji_serial", "fuji_serial.ino"),
               encoding="utf-8").read()
    for piece in ('"READY"', '"LED 1"', '"LED 0"', '"READ"', '"SENSOR "', "Serial.begin(9600)",
                   '"ERROR unknown command"'):
        assert piece in ino


def test_modules_load_gpiozero_and_pyserial_only_when_needed():
    for file in ("pins.py", "serial.py"):
        src = open(os.path.join(ROOT, "fuji", "stdlib", file), encoding="utf-8").read()
        top = [l for l in src.splitlines() if l.startswith(("import ", "from "))]
        assert not any("gpiozero" in l or l.startswith("import serial") for l in top), file
