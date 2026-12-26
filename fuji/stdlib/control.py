"""
fuji/stdlib/control.py: control systems

Pieces found in every robot, car and drone: the PID controller, which corrects
the error between what you want (target) and what the sensor measures, and two
helper functions.

In Fuji:
    import fuji.control
    let pid = fuji.control.pid(0.8, 0.1, 0.0)
    pid.limits(-100.0, 100.0)                    // the output never goes past this
    let output = pid.step(target, measured, 0.1) // 0.1 = seconds since the last step

    fuji.control.clamp(150, 0, 100)              // 100 (takes 3 measures too)
    fuji.control.interpolate(5, 0, 0, 10, 100)   // 50.0

Target and measured can be numbers or measures from fuji.units, as long as they
are of the same kind. dt can also be a measure of time.
The output is always a number: what it means (force, motor percentage, steering
angle) is up to you, through the gains.
"""

from ..legacy import add_old_names as _add_old_names
from fuji.stdlib.units import Measure, _TIME, _error as _units_error


def _error(*lines):
    body = "\n".join(f"║  {l}" for l in lines)
    return RuntimeError(
        ("\n"
         "╔══ FUJI ERROR — Control ═══════════════════\n"
         "{0}\n"
         "╚═══════════════════════════════════════════").format(body)
    )


def _is_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _number(x, name):
    if _is_number(x):
        return float(x)
    raise _error("'{0}' must be a number, but got '{1}'.".format(name, x))


def _target_error(target, measured):
    if isinstance(target, Measure) or isinstance(measured, Measure):
        if not (isinstance(target, Measure) and isinstance(measured, Measure)):
            raise _error(
                "The target and the measured value must both be measurements, or both be numbers.",
                "Tip: create both with fuji.units.measure(...).",
            )
        return (target - measured)._si  # checks the kind and returns SI
    return _number(target, "target") - _number(measured, "measured")


def _seconds(dt):
    if isinstance(dt, Measure):
        if dt._dim != _TIME:
            raise _units_error(
                "The dt of the PID must be a time, but got {0}.".format(dt),
                'Example: fuji.units.measure(100, "ms")',
            )
        s = dt._si
    else:
        s = _number(dt, "dt")
    if s <= 0:
        raise _error(
            "dt must be greater than zero (got {0}).".format(s),
            "Tip: dt is the time since the last step.",
        )
    return s


class PID:
    __slots__ = ("kp", "ki", "kd", "_integral", "_last_error", "_min", "_max", "_first")

    def __init__(self, kp, ki, kd):
        self.kp = _number(kp, "kp")
        self.ki = _number(ki, "ki")
        self.kd = _number(kd, "kd")
        self._min = None
        self._max = None
        self.reset()

    def reset(self):
        self._integral = 0.0
        self._last_error = 0.0
        self._first = True

    def limits(self, minimum, maximum):
        mn, mx = _number(minimum, "minimum"), _number(maximum, "maximum")
        if mn >= mx:
            raise _error("The minimum ({0}) must be less than the maximum ({1}).".format(mn, mx))
        self._min, self._max = mn, mx

    def step(self, target, measured, dt):
        error = _target_error(target, measured)
        s = _seconds(dt)
        derivative = 0.0 if self._first else (error - self._last_error) / s
        new_integral = self._integral + error * s
        output = self.kp * error + self.ki * new_integral + self.kd * derivative

        # Anti-windup: when the output hits the limit, the integral only grows until the output
        # is exactly at the limit (never past it).
        p_plus_d = self.kp * error + self.kd * derivative
        if self._max is not None and output > self._max:
            output = self._max
            if self.ki > 0:
                ceiling = (self._max - p_plus_d) / self.ki
                new_integral = max(self._integral, min(new_integral, ceiling))
            else:
                new_integral = self._integral
        elif self._min is not None and output < self._min:
            output = self._min
            if self.ki > 0:
                floor = (self._min - p_plus_d) / self.ki
                new_integral = min(self._integral, max(new_integral, floor))
            else:
                new_integral = self._integral
        self._integral = new_integral

        self._last_error = error
        self._first = False
        return output

    def __str__(self):
        return f"PID(kp={self.kp:g}, ki={self.ki:g}, kd={self.kd:g})"

    __repr__ = __str__


def pid(kp, ki, kd):
    return PID(kp, ki, kd)


def clamp(x, minimum, maximum):
    measures = [isinstance(v, Measure) for v in (x, minimum, maximum)]
    if any(measures):
        if not all(measures):
            raise _error(
                "clamp takes three numbers, or three measurements of the same kind.",
                "Example: fuji.control.clamp(v, 0 km/h, 120 km/h)",
            )
        if not (x._dim == minimum._dim == maximum._dim):
            raise _error(
                "clamp got measurements of different kinds: {0}, {1} and {2}.".format(x, minimum, maximum),
                "Tip: the value and both limits must be of the same kind.",
            )
    else:
        for v, name in ((x, "x"), (minimum, "minimum"), (maximum, "maximum")):
            _number(v, name)
    if minimum > maximum:
        raise _error("The minimum ({0}) must be less than or equal to the maximum ({1}).".format(minimum, maximum))
    if x < minimum:
        return minimum
    if x > maximum:
        return maximum
    return x


def interpolate(x, x0, y0, x1, y1):
    """The line between (x0, y0) and (x1, y1): returns the y that goes with x."""
    for v, name in ((x, "x"), (x0, "x0"), (y0, "y0"), (x1, "x1"), (y1, "y1")):
        _number(v, name)
    if x1 == x0:
        raise _error("x0 and x1 can't be equal (the line would be vertical).")
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


MODULE = {
    "pid": pid,
    "clamp": clamp,
    "interpolate": interpolate,
}

_add_old_names(globals())          # names from before 2.0 (fuji/legacy.py)
