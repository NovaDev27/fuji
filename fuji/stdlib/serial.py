"""
fuji/stdlib/serial.py: talks to an Arduino (and other boards) through the serial port

The Arduino is plugged into USB. Fuji sends a line of text ("LED 1") and reads the
answer ("OK"). What obeys is the program that runs INSIDE the Arduino (the .ino
sketch, in C++); Fuji does not run on the microcontroller.

    import fuji.serial as serial
    print(serial.ports())                    // ["COM3"] on Windows
    let ard = serial.open("COM3", 9600)      // Linux/Raspberry: "/dev/ttyACM0"
    print(ard.read_line(3 s))                // Ok("READY")
    ard.send("LED 1")
    match ard.read_line(1 s) {
        Ok(answer) -> print("the Arduino said", answer)
        Err(reason) -> print("nothing:", reason)
    }
    ard.close()

read_line returns Ok(text) or Err(reason) and never hangs: if nothing arrives in
time, you get Err("Nothing arrived in 1 s ...").

To practice without a board:
  - serial.simulated() is a make-believe Arduino that speaks the same protocol as the
    sketch tracks/robotics/arduino/fuji_serial/fuji_serial.ino;
  - serial.open("loop://") is a port where everything you send comes back.

Uses pyserial (only loaded when you open a real port).
"""

import time as _time

from ..legacy import SERIAL_COMMANDS as _OLD_COMMANDS, add_old_names as _add_old_names
from fuji.interpreter import FujiOk, FujiErr, show_inside as _show
from fuji.stdlib.units import Measure, _TIME

DEFAULT_BAUD = 9600
_BAUDS = (300, 600, 1200, 2400, 4800, 9600, 14400, 19200, 28800, 31250, 38400,
          57600, 74880, 115200, 230400, 250000, 460800, 500000, 921600, 1000000, 2000000)


def _error(*lines):
    body = "\n".join(f"║  {l}" for l in lines)
    return RuntimeError(
        ("\n"
         "╔══ FUJI ERROR — Serial ════════════════════\n"
         "{0}\n"
         "╚═══════════════════════════════════════════").format(body)
    )


def _clock(value, name, example, maximum):
    if isinstance(value, Measure) and value._dim == _TIME:
        s = float(value._si)
        if s < 0:
            raise _error("'{0}' can't be negative ({1}).".format(name, value))
        if s > maximum:
            raise _error("'{0}' of {1} is too long: the maximum is {2} s.".format(name, value, format(maximum, "g")))
        return s
    if isinstance(value, Measure):
        raise _error("'{0}' must be a time, but got {1} ({2}).".format(name, value, value.kind),
                    "Example: {0}".format(example))
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        raise _error("'{0}' came as a number without a unit ({1}).".format(name, _show(value)),
                    "Write the unit with it. Example: {0}".format(example))
    raise _error("'{0}' must be a time, but got {1}.".format(name, _show(value)),
                "Example: {0}".format(example))


def _pyserial():
    try:
        import serial as ps
        import serial.tools.list_ports  # noqa: F401
    except ImportError:
        raise _error("pyserial is missing, the library Fuji uses to talk over USB.",
                    "If you installed Fuji with pip: pip install pyserial",
                    "To practice without a board: serial.simulated()")
    return ps


def _list(ps):
    return sorted(ps.tools.list_ports.comports(), key=lambda p: p.device)


def ports():
    """Names of the serial ports that exist right now (e.g. ["COM3"])."""
    ps = _pyserial()
    try:
        return [p.device for p in _list(ps)]
    except Exception as e:
        raise _error("Could not list the serial ports of this computer.",
                    "Technical detail: {0}".format(e))


def _ports_now(ps):
    try:
        found = _list(ps)
    except Exception:
        return "Could not list the ports of this computer."
    if not found:
        return ("No serial port showed up: is the Arduino on USB? Is it a data cable? (some cables only charge)")
    names = ", ".join(p.device + (f" ({p.description})"
                                  if p.description and p.description not in ("n/a", p.device)
                                  else "")
                      for p in found)
    return "Ports that exist now: {0}".format(names)


def _open_error(name, e, ps):
    text = str(e)
    if any(x in text for x in ("FileNotFoundError", "No such file", "could not find")) \
            or getattr(e, "errno", None) == 2:
        return _error('The port "{0}" was not found.'.format(name),
                     _ports_now(ps),
                     "On Windows the port is COMn; on Linux and Raspberry, /dev/ttyACM0 or /dev/ttyUSB0.")
    if any(x in text for x in ("PermissionError", "Permission denied", "Access is denied",
                                "Acesso negado", "busy", "Errno 13", "Errno 16")) \
            or getattr(e, "errno", None) in (13, 16):
        return _error('The port "{0}" is busy or has no permission.'.format(name),
                     "Close the Serial Monitor of the Arduino IDE (or another program using the port).",
                     "On Linux/Raspberry: sudo usermod -a -G dialout $USER then log out and log in again.")
    return _error('Could not open the port "{0}".'.format(name),
                 _ports_now(ps),
                 "Technical detail: {0}".format(text))


def open_(port, baud=DEFAULT_BAUD, wait=None):
    """Opens the port (e.g. "COM3", "/dev/ttyACM0" or "loop://") and returns a Port.

    wait: how long to wait after opening. The Arduino restarts when the port opens and
    takes about 2 s to be ready, so the default is 2 s ("loop://": 0).
    """
    if not isinstance(port, str) or not port.strip():
        raise _error("The port is a text with its name, but got {0}.".format(_show(port)),
                    'Example: serial.open("COM3", 9600)  // Linux: "/dev/ttyACM0"',
                    "To see the ones that exist: print(serial.ports())")
    port = port.strip()
    if isinstance(baud, bool) or not isinstance(baud, int) or baud not in _BAUDS:
        raise _error("The speed (baud) {0} is not a common one.".format(_show(baud)),
                    "Use the same as Serial.begin(...) on the Arduino: 9600 or 115200 are the most used.")
    loop = port.startswith("loop://")
    if wait is None:
        special = 0.0 if loop else 2.0
    else:
        special = _clock(wait, "wait", 'serial.open("COM3", 9600, wait = 2 s)', 10)
    ps = _pyserial()
    try:
        con = ps.serial_for_url(port, baudrate=baud, timeout=1, write_timeout=2)
    except Exception as e:
        raise _open_error(port, e, ps)
    if special:
        _time.sleep(special)
    return Port(con, port, baud)


def simulated(sensor=512):
    """A Port connected to a make-believe Arduino (same protocol as fuji_serial.ino)."""
    board = SimulatedArduino(sensor)
    return Port(board, "simulated", DEFAULT_BAUD, board)


# ── An open port ────────────────────────────────────────────────────────────

class Port:
    def __init__(self, con, name, baud, arduino=None):
        self._con = con
        self.name = name
        self.baud = baud
        self.arduino = arduino       # simulated only: the make-believe Arduino
        self._is_open = True

    @property
    def is_open(self):
        return self._is_open

    def _check(self):
        if not self._is_open:
            raise _error('The port "{0}" was already closed.'.format(self.name),
                        'Open it again: serial.open("{0}", {1})'.format(self.name, self.baud))

    def _io(self, action, verb):
        try:
            return action()
        except RuntimeError:
            raise
        except Exception as e:
            if type(e).__name__ == "SerialTimeoutException":
                raise _error('The board on "{0}" is not receiving (sending got stuck).'.format(self.name),
                            "It froze or its program does not read the serial. Press its reset button.")
            raise _error('The connection with "{0}" dropped while trying to {1}.'.format(self.name, verb),
                        "Did the cable come out or the board restart? Close the port and open it again.",
                        "Technical detail: {0}".format(e))

    def send(self, text):
        """Sends a line of text (Fuji adds the line ending "\\n")."""
        if not isinstance(text, str):
            raise _error("send() sends text, but got {0}.".format(_show(text)),
                        'Example: ard.send("LED 1")  or  ard.send("V " + str(120))')
        self._check()
        data = (text + "\n").encode("utf-8")
        self._io(lambda: (self._con.write(data), self._con.flush()), "send")

    def read_line(self, timeout=None):
        """Waits for a line. Returns Ok(text), or Err(reason) if time runs out."""
        if timeout is None:
            t, label = 1.0, "1 s"
        else:
            t = _clock(timeout, "timeout", "ard.read_line(2 s)", 60)
            label = str(timeout)
        self._check()

        def read():
            self._con.timeout = t
            return self._con.readline()

        raw = self._io(read, "read")
        if not raw:
            return FujiErr("Nothing arrived in {0}.".format(label))
        text = bytes(raw).decode("utf-8", errors="replace")
        if not text.endswith("\n"):
            return FujiErr("Only a piece arrived, without an end of line: {0}".format(_show(text)))
        return FujiOk(text.rstrip("\r\n"))

    def ask(self, text, timeout=None):
        """send(text) and then read_line(timeout): Ok(answer) or Err(reason)."""
        self.send(text)
        return self.read_line(timeout)

    def clear(self):
        """Throws away what arrived and was not read yet."""
        self._check()
        self._io(lambda: self._con.reset_input_buffer(), "clear")

    def close(self):
        if self._is_open:
            self._is_open = False
            try:
                self._con.close()
            except Exception:
                pass

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
        return False

    def __str__(self):
        return 'Port("{0}", {1}, {2})'.format(self.name, self.baud, "open" if self._is_open else "closed")

    __repr__ = __str__


# ── A make-believe Arduino ──────────────────────────────────────────────────

class SimulatedArduino:
    """Pretends to be an Arduino running fuji_serial.ino:

      power on  -> "READY"
      "LED 1"   -> turns the LED on, answers "OK"
      "LED 0"   -> turns the LED off, answers "OK"
      "READ"    -> answers "SENSOR 512" (reading of A0, from 0 to 1023)
      other     -> "ERROR unknown command"
    """

    def __init__(self, sensor=512):
        self.led = 0
        self.sensor = sensor
        self.received = []          # commands that arrived, in order
        self.timeout = 1
        self._entry = bytearray()
        self._output_text = bytearray("READY".encode() + b"\r\n")

    @property
    def sensor(self):
        return self._sensor

    @sensor.setter
    def sensor(self, value):
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 1023:
            raise _error("The Arduino sensor reads 0 to 1023 (whole number), but got {0}.".format(_show(value)),
                        "Example: ard.arduino.sensor = 700")
        self._sensor = value

    def _reply(self, cmd):
        self.received.append(cmd)
        if cmd in ("LED 1", "LED 0"):
            self.led = int(cmd[-1])
            response = "OK"
        elif _OLD_COMMANDS.get(cmd, cmd) == "READ":
            response = f"SENSOR {self._sensor}"
        else:
            response = "ERROR unknown command"
        self._output_text += response.encode() + b"\r\n"

    # looks the same as a pyserial port (what Port uses)
    def write(self, data):
        self._entry += data
        while b"\n" in self._entry:
            line, _, rest = bytes(self._entry).partition(b"\n")
            self._entry = bytearray(rest)
            self._reply(line.decode("utf-8", errors="replace").strip())
        return len(data)

    def flush(self):
        pass

    def readline(self):
        end = self._output_text.find(b"\n")
        if end < 0:                  # no complete line: the time limit "ran out" right away
            data, self._output_text = bytes(self._output_text), bytearray()
            return data
        data = bytes(self._output_text[:end + 1])
        del self._output_text[:end + 1]
        return data

    def reset_input_buffer(self):
        self._output_text.clear()

    def close(self):
        pass

    def __str__(self):
        return "SimulatedArduino(led={0}, sensor={1})".format(self.led, self._sensor)

    __repr__ = __str__


MODULE = {
    "ports": ports,
    "open": open_,
    "simulated": simulated,
    "DEFAULT_BAUD": DEFAULT_BAUD,
}

_add_old_names(globals())          # names from before 2.0 (fuji/legacy.py)
