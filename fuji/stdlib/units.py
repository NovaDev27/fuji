"""
fuji/stdlib/units.py: measures with a unit

A Measure keeps a number together with its unit. Fuji checks the unit in every
calculation: adding meters to seconds is an error right there, instead of a wrong
number nobody notices.

In Fuji:
    import fuji.units
    let v = fuji.units.measure(80, "km/h")
    let t = fuji.units.measure(30, "min")
    let d = v * t                 // 40 km (it comes in meters: 40000 m)
    print(d.to("km"))             // 40 km
    print(d.value_in("km"))       // 40.0

Rules:
    +  and  -  only between measures of the same kind (length with length...).
               The result has the unit of the measure on the left.
    *  and  /  combine the units (m / s = m/s, kg * m/s2 = N).
               If the units cancel out, the result is a plain number.
    number * measure and measure / number change only the value.
    < > <= >= == !=   only between measures of the same kind (comparing meters with
               seconds is an error, not "false").
    %          does not exist for measures (it is an error).

Angle: "rad", "deg", "rad/s", "deg/s", "rpm". The functions sin, cos and tan take an
angle; arcsin, arccos, arctan and direction(x, y) return an angle in degrees;
arc(angle, radius) gives the length of the arc.

Temperature: "K", "°C" (or "C") and "°F" (or "F"). Celsius and Fahrenheit have an
offset (0 °C is not "zero heat"), so:
    t + 5 K        goes up 5 degrees (5 K is the same difference as 5 °C)
    t2 - t1        gives the difference, in K
    t1 + t2        is an error: adding two temperatures has no physical meaning
    2 * t, t / 2   is an error with °C and °F: convert first, t.to("K")
    mean([t1, t2]) gives the right average.

Inside, everything is kept in the International System (m, kg, s, rad).
"""

import math as _math
from ..legacy import UNITS as _OLD_UNITS, add_old_names as _add_old_names

# Dimension = exponents of (length, mass, time, angle, temperature, current). E.g. m/s2 = (1, 0,
# -2, 0, 0, 0)
_UNITS = {
    # comprimento
    "mm": (0.001, (1, 0, 0, 0, 0, 0)),
    "cm": (0.01, (1, 0, 0, 0, 0, 0)),
    "m": (1.0, (1, 0, 0, 0, 0, 0)),
    "km": (1000.0, (1, 0, 0, 0, 0, 0)),
    # mass
    "mg": (0.000001, (0, 1, 0, 0, 0, 0)),
    "g": (0.001, (0, 1, 0, 0, 0, 0)),
    "kg": (1.0, (0, 1, 0, 0, 0, 0)),
    "t": (1000.0, (0, 1, 0, 0, 0, 0)),
    # time
    "ms": (0.001, (0, 0, 1, 0, 0, 0)),
    "s": (1.0, (0, 0, 1, 0, 0, 0)),
    "min": (60.0, (0, 0, 1, 0, 0, 0)),
    "h": (3600.0, (0, 0, 1, 0, 0, 0)),
    # frequency
    "Hz": (1.0, (0, 0, -1, 0, 0, 0)),
    # area and volume
    "mm2": (0.000001, (2, 0, 0, 0, 0, 0)),
    "m2": (1.0, (2, 0, 0, 0, 0, 0)),
    "cm2": (0.0001, (2, 0, 0, 0, 0, 0)),
    "m3": (1.0, (3, 0, 0, 0, 0, 0)),
    "mL": (0.000001, (3, 0, 0, 0, 0, 0)),
    "L": (0.001, (3, 0, 0, 0, 0, 0)),
    # speed and acceleration
    "m/s": (1.0, (1, 0, -1, 0, 0, 0)),
    "km/h": (1 / 3.6, (1, 0, -1, 0, 0, 0)),
    "m/s2": (1.0, (1, 0, -2, 0, 0, 0)),
    # force, energy, power
    "N": (1.0, (1, 1, -2, 0, 0, 0)),
    "kN": (1000.0, (1, 1, -2, 0, 0, 0)),
    "J": (1.0, (2, 1, -2, 0, 0, 0)),
    "kJ": (1000.0, (2, 1, -2, 0, 0, 0)),
    "Wh": (3600.0, (2, 1, -2, 0, 0, 0)),
    "kWh": (3_600_000.0, (2, 1, -2, 0, 0, 0)),
    "W": (1.0, (2, 1, -3, 0, 0, 0)),
    "kW": (1000.0, (2, 1, -3, 0, 0, 0)),
    "MW": (1_000_000.0, (2, 1, -3, 0, 0, 0)),
    "cv": (735.49875, (2, 1, -3, 0, 0, 0)),
    # pressure
    "Pa": (1.0, (-1, 1, -2, 0, 0, 0)),
    "kPa": (1000.0, (-1, 1, -2, 0, 0, 0)),
    "MPa": (1_000_000.0, (-1, 1, -2, 0, 0, 0)),
    "bar": (100_000.0, (-1, 1, -2, 0, 0, 0)),
    # electrical
    "A": (1.0, (0, 0, 0, 0, 0, 1)),
    "mA": (0.001, (0, 0, 0, 0, 0, 1)),
    "V": (1.0, (2, 1, -3, 0, 0, -1)),
    "mV": (0.001, (2, 1, -3, 0, 0, -1)),
    "kV": (1000.0, (2, 1, -3, 0, 0, -1)),
    "ohm": (1.0, (2, 1, -3, 0, 0, -2)),
    "kohm": (1000.0, (2, 1, -3, 0, 0, -2)),
    "Ah": (3600.0, (0, 0, 1, 0, 0, 1)),
    "mAh": (3.6, (0, 0, 1, 0, 0, 1)),
    # angle and rotation
    "rad": (1.0, (0, 0, 0, 1, 0, 0)),
    "deg": (_math.pi / 180, (0, 0, 0, 1, 0, 0)),
    "rad/s": (1.0, (0, 0, -1, 1, 0, 0)),
    "deg/s": (_math.pi / 180, (0, 0, -1, 1, 0, 0)),
    "rpm": (2 * _math.pi / 60, (0, 0, -1, 1, 0, 0)),
    # temperature: K is the absolute scale (0 K = zero heat) and works in any calculation. °C
    # and °F have an offset (see _OFFSET); C and F are the same without the °, for people who
    # can't find the ° on the keyboard.
    "K": (1.0, (0, 0, 0, 0, 1, 0)),
    "°C": (1.0, (0, 0, 0, 0, 1, 0)),
    "C": (1.0, (0, 0, 0, 0, 1, 0)),
    "°F": (5 / 9, (0, 0, 0, 0, 1, 0)),
    "F": (5 / 9, (0, 0, 0, 0, 1, 0)),
}
_UNITS |= {old: _UNITS[unit] for old, unit in _OLD_UNITS.items()}

# How much to add (in K) after multiplying by the scale: 0 °C = 273.15 K and 0 °F = 459.67 × 5/9
# K. Only temperature has this.
_OFFSET = {
    "°C": 273.15,
    "C": 273.15,
    "°F": 459.67 * 5 / 9,
    "F": 459.67 * 5 / 9,
}

# SI unit used when a calculation creates a new dimension
_SI_OF_DIMENSION = {
    (1, 0, 0, 0, 0, 0): "m",
    (0, 1, 0, 0, 0, 0): "kg",
    (0, 0, 1, 0, 0, 0): "s",
    (0, 0, -1, 0, 0, 0): "Hz",
    (2, 0, 0, 0, 0, 0): "m2",
    (3, 0, 0, 0, 0, 0): "m3",
    (1, 0, -1, 0, 0, 0): "m/s",
    (1, 0, -2, 0, 0, 0): "m/s2",
    (1, 1, -2, 0, 0, 0): "N",
    (2, 1, -2, 0, 0, 0): "J",
    (2, 1, -3, 0, 0, 0): "W",
    (-1, 1, -2, 0, 0, 0): "Pa",
    (0, 0, 0, 0, 0, 1): "A",
    (2, 1, -3, 0, 0, -1): "V",
    (2, 1, -3, 0, 0, -2): "ohm",
    (0, 0, 0, 1, 0, 0): "rad",
    (0, 0, -1, 1, 0, 0): "rad/s",
    (0, 0, 0, 0, 1, 0): "K",
}

_DIMENSION_NAME = {
    (1, 0, 0, 0, 0, 0): "length",
    (0, 1, 0, 0, 0, 0): "mass",
    (0, 0, 1, 0, 0, 0): "time",
    (0, 0, -1, 0, 0, 0): "frequency",
    (2, 0, 0, 0, 0, 0): "area",
    (3, 0, 0, 0, 0, 0): "volume",
    (1, 0, -1, 0, 0, 0): "speed",
    (1, 0, -2, 0, 0, 0): "acceleration",
    (1, 1, -2, 0, 0, 0): "force",
    (2, 1, -2, 0, 0, 0): "energy",
    (2, 1, -3, 0, 0, 0): "power",
    (-1, 1, -2, 0, 0, 0): "pressure",
    (0, 0, 0, 0, 0, 1): "electric current",
    (2, 1, -3, 0, 0, -1): "voltage",
    (2, 1, -3, 0, 0, -2): "electric resistance",
    (0, 0, 1, 0, 0, 1): "electric charge",
    (0, 0, 0, 1, 0, 0): "angle",
    (0, 0, -1, 1, 0, 0): "angular speed",
    (0, 0, 0, 0, 1, 0): "temperature",
}

_NO_DIMENSION = (0, 0, 0, 0, 0, 0)
_TIME = (0, 0, 1, 0, 0, 0)
_ANGLE = (0, 0, 0, 1, 0, 0)
_LENGTH = (1, 0, 0, 0, 0, 0)
_SPEED = (1, 0, -1, 0, 0, 0)
_TEMPERATURE = (0, 0, 0, 0, 1, 0)

# A radian is meter over meter: it goes away when the rotation becomes another quantity. Torque
# × rotation is power (N·m × rad/s = W), rotation × radius is speed.
_RAD_VANISHES_IN = {
    (1, 0, 0, 0, 0, 0), (1, 0, -1, 0, 0, 0), (1, 0, -2, 0, 0, 0),
    (1, 1, -2, 0, 0, 0), (2, 1, -2, 0, 0, 0), (2, 1, -3, 0, 0, 0),
}


def _without_rad(dim):
    """The dimension without the radian, if without it it is a known quantity."""
    if dim[3] and dim not in _SI_OF_DIMENSION:
        clean = dim[:3] + (0,) + dim[4:]
        if clean in _RAD_VANISHES_IN:
            return clean
    return dim


def _floor_without_noise(q):
    """A floor that does not fall for float noise: 0.3 / 0.1 = 2.9999999999999996 → 3.

    It only rounds to the nearest whole number when the distance fits the error of a few
    float operations (some ulps). A fixed relative tolerance (1e-9) swallowed a real
    difference in large numbers: 10000000000.7 div 1.0 gave 10000000001.
    """
    near = round(q)
    if abs(q - near) <= 8 * _math.ulp(near):
        return int(near)
    return _math.floor(q)


def _error(*lines):
    body = "\n".join(f"║  {l}" for l in lines)
    return RuntimeError(
        ("\n"
         "╔══ FUJI ERROR — Units ═════════════════════\n"
         "{0}\n"
         "╚═══════════════════════════════════════════").format(body)
    )


def _compound(dim):
    """Writes a dimension that has no known name, e.g. m2·kg/s3."""
    symbols = ("m", "kg", "s", "rad", "K", "A")
    up, low = [], []
    for symbol, exp in zip(symbols, dim):
        if exp == 0:
            continue
        txt = symbol if abs(exp) == 1 else f"{symbol}{abs(exp)}"
        (up if exp > 0 else low).append(txt)
    num = "·".join(up) if up else "1"
    return num + ("/" + "·".join(low) if low else "")


# Caches of the Measure math: a program has few different dimensions, and the same m/s × s shows
# up thousands of times in a loop.
_UNIT_OF_DIM: dict = {}
_COMBINED_DIM: dict = {}


def _si_unit(dim):
    """Name of the SI unit of a dimension (m/s, N, ...) or the compound m2·kg/s3."""
    u = _UNIT_OF_DIM.get(dim)
    if u is None:
        u = _SI_OF_DIMENSION.get(dim) or _compound(dim)
        _UNIT_OF_DIM[dim] = u
    return u


def _combine_dim(a, b, sign_of):
    key = (a, b, sign_of)
    dim = _COMBINED_DIM.get(key)
    if dim is None:
        dim = _without_rad(tuple(x + sign_of * y for x, y in zip(a, b)))
        _COMBINED_DIM[key] = dim
    return dim


def _describe(dim, unit):
    name = _DIMENSION_NAME.get(dim)
    return f"{name} ({unit})" if name else f"'{unit}'"


def _format(number):
    if not _is_number(number):
        return str(number)
    if isinstance(number, float) and number.is_integer() and abs(number) < 1e15:
        return str(int(number))
    return f"{number:.6g}"


def _is_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


class Measure:
    """A number with a unit. Keeps the value in SI and the unit it is shown in."""

    __slots__ = ("_si", "_dim", "_unit", "_scale", "_offset")

    def __init__(self, si, dim, unit, scale, offset=0.0):
        self._si = float(si)
        self._dim = tuple(dim)
        self._unit = unit
        self._scale = scale
        self._offset = offset      # only °C and °F: SI (kelvin) = value × scale + offset

    # ── reading ─────────────────────────────────────────────────────────
    @property
    def value(self):
        return (self._si - self._offset) / self._scale

    @property
    def unit(self):
        return self._unit

    @property
    def kind(self):
        return _DIMENSION_NAME.get(self._dim, _compound(self._dim))

    def to(self, unit):
        scale, dim = _take_unit(unit)
        if dim != self._dim:
            raise _error(
                "Can't convert {0} to {1}.".format(_describe(self._dim, self._unit), _describe(dim, unit)),
                "Tip: you can only convert between units of the same kind (e.g. km/h to m/s, min to s).",
            )
        return Measure(self._si, dim, unit, scale, _OFFSET.get(unit, 0.0))

    def value_in(self, unit):
        return self.to(unit).value

    # ── math ───────────────────────────────────────────────────────────
    def _same_kind(self, other, verb):
        if not isinstance(other, Measure) and not _is_number(other):
            raise _error(
                "Can't {0} {1} and '{2}', which is not a measurement.".format(verb, _describe(self._dim, self._unit), _format(other)),
                "Tip: this only works between measurements of the same kind.",
            )
        if not isinstance(other, Measure):
            raise _error(
                "Can't {0} {1} and a number without a unit ({2}).".format(verb, _describe(self._dim, self._unit), _format(other)),
                ("Tip: write the unit right after the number ({0} {1}). If the number comes from "
                 "a variable, create it with the unit, e.g. let x = {2} {3}.").format(_format(other), self._unit, _format(other), self._unit),
            )
        if other._dim != self._dim:
            raise _error(
                "Can't {0} {1} and {2}.".format(verb, _describe(self._dim, self._unit), _describe(other._dim, other._unit)),
                "Tip: this only works with measurements of the same kind. Check if the math makes sense.",
            )

    def __add__(self, other):
        self._same_kind(other, "add")
        if self._offset and other._offset:
            raise _error(
                "Can't add two temperatures ({0} + {1}).".format(self, other),
                ("Tip: 0 °C is not zero heat, so the sum makes no sense. To raise a temperature, "
                 "add a difference in K: t + 5 K (5 K is the same difference as 5 °C). For the "
                 "average, use fuji.units.mean([t1, t2])."),
            )
        base = other if other._offset else self
        return Measure(self._si + other._si, self._dim, base._unit, base._scale, base._offset)

    def __radd__(self, other):
        # Only gets here with number + measure (measure + measure uses __add__)
        self._same_kind(other, "add")

    def __sub__(self, other):
        self._same_kind(other, "subtract")
        if self._offset and other._offset:
            # Difference between two temperatures: stays in K (a difference of 1 K = 1 °C)
            return Measure(self._si - other._si, self._dim, "K", 1.0)
        if other._offset:
            raise _error(
                "Can't subtract the temperature {0} from {1}.".format(other, self),
                ("Tip: you can do temperature - difference (t - 5 K) or temperature - temperature "
                 "(t2 - t1, which gives the difference in K)."),
            )
        return Measure(self._si - other._si, self._dim, self._unit, self._scale, self._offset)

    def __rsub__(self, other):
        self._same_kind(other, "subtract")

    def __neg__(self):
        # -10 °C is ten below the zero of its own scale (not -10 × 273 K)
        return Measure(2 * self._offset - self._si, self._dim, self._unit,
                      self._scale, self._offset)

    def _without_offset(self, other, verb):
        for m in (self, other):
            if isinstance(m, Measure) and m._offset:
                raise _error(
                    "Can't {0} the temperature {1} directly: 0 {2} is not zero heat.".format(verb, m, m._unit),
                    'Tip: convert to kelvin first: t.to("K"). For the average, use fuji.units.mean([t1, t2]).',
                )

    def _combine(self, other, sign_of):
        self._without_offset(other, "multiply" if sign_of == 1 else "divide")
        if _is_number(other):
            factor = other if sign_of == 1 else 1 / other
            return Measure(self._si * factor, self._dim, self._unit, self._scale)
        if not isinstance(other, Measure):
            return NotImplemented
        dim = _combine_dim(self._dim, other._dim, sign_of)
        si = self._si * other._si if sign_of == 1 else self._si / other._si
        if dim == _NO_DIMENSION:
            return si
        unit = _si_unit(dim)
        return Measure(si, dim, unit, 1.0)

    def __mul__(self, other):
        return self._combine(other, 1)

    def __rmul__(self, other):
        return self._combine(other, 1)

    def __truediv__(self, other):
        if _is_number(other) and other == 0:
            raise _error("Division by zero is not allowed.")
        if isinstance(other, Measure) and other._si == 0:
            raise _error("Division by zero: the divisor is 0 {0}.".format(other._unit))
        return self._combine(other, -1)

    def __rtruediv__(self, other):
        if not _is_number(other):
            return NotImplemented
        self._without_offset(other, "divide by")
        if self._si == 0:
            raise _error("Division by zero: the divisor is 0 {0}.".format(self._unit))
        dim = tuple(-d for d in self._dim)
        unit = _si_unit(dim)
        return Measure(other / self._si, dim, unit, 1.0)

    def __floordiv__(self, other):
        """a div b: how many whole times b fits in a (10 m div 3 m == 3)."""
        if not isinstance(other, Measure) or other._dim != self._dim or self._offset or other._offset:
            raise _error(
                "div on measurements only works between two of the same kind ({0} div {1}).".format(self, _format(other)),
                ("Tip: 10 m div 3 m gives 3 (how many times it fits). To divide a measurement by "
                 "a number, use /."),
            )
        if other._si == 0:
            raise _error("Division by zero: the divisor is 0 {0}.".format(other._unit))
        q = self._si / other._si
        if not _math.isfinite(q):
            raise _error(("The result of '{0} div {1}' is not a whole number: the math gave "
                         "infinity (or undefined).").format(self, other),
                        "Tip: check if one of the measurements got too big.")
        return _floor_without_noise(q)

    def __rfloordiv__(self, other):
        raise _error(
            "div on measurements only works between two of the same kind ({0} div {1}).".format(_format(other), self),
            "Tip: 10 m div 3 m gives 3 (how many times it fits).",
        )

    # ── comparing ───────────────────────────────────────────────────────
    def __lt__(self, other):
        self._same_kind(other, "compare")
        return self._si < other._si

    def __le__(self, other):
        self._same_kind(other, "compare")
        return self._si <= other._si

    def __gt__(self, other):
        self._same_kind(other, "compare")
        return self._si > other._si

    def __ge__(self, other):
        self._same_kind(other, "compare")
        return self._si >= other._si

    def __eq__(self, other):
        self._same_kind(other, "compare")
        return _math.isclose(self._si, other._si, rel_tol=1e-9, abs_tol=1e-12)

    def __ne__(self, other):
        return not self.__eq__(other)

    # ── operations that don't exist for measures ────────────────────────
    def _doesnt_exist(self, what, tip):
        raise _error("{0} does not exist for measurements ({1}).".format(what, self), "Tip: {0}".format(tip))

    def __mod__(self, other):
        self._doesnt_exist("The remainder (%)",
                         'use m.value_in("unit") % n if you need the remainder of a number.')

    def __rmod__(self, other):
        self._doesnt_exist("The remainder (%)",
                         'use m.value_in("unit") % n if you need the remainder of a number.')

    def __pow__(self, exponent):
        """measure ** 2, through fuji.math.pow: 3 m squared is 9 m2."""
        if not _is_number(exponent) or not float(exponent).is_integer():
            self._doesnt_exist("A power with exponent {0}".format(_format(exponent)),
                             ("the exponent is a whole number (2, 3, -1). For the square root, "
                              "use fuji.math.sqrt."))
        self._without_offset(self, "raise")
        n = int(exponent)
        if n == 1:
            return self
        if n < 0 and self._si == 0:
            raise _error("Division by zero: {0} to the power of {1}.".format(self, n))
        dim = _without_rad(tuple(d * n for d in self._dim))
        try:
            si = self._si ** n
        except OverflowError:
            raise _error("{0} to the power of {1} got too big for Fuji to calculate.".format(self, n)) from None
        if dim == _NO_DIMENSION:
            return si
        return Measure(si, dim, _si_unit(dim), 1.0)

    def __rpow__(self, base):
        raise _error("The exponent is a number without a unit, but got {0}.".format(self),
                    "Tip: divide by the unit first, e.g. pow(2, t / (1 s)).")

    def root(self):
        """Square root, through fuji.math.sqrt: the root of 400 m2/s2 is 20 m/s."""
        self._without_offset(self, "take the root of")
        if self._si < 0:
            raise _error("There is no square root of a negative measurement ({0}).".format(self),
                        "Tip: check the sign of the math that came before.")
        if any(d % 2 for d in self._dim):
            raise _error("The square root of {0} does not give a unit that exists.".format(self),
                        ("Tip: a root needs a squared unit: the root of m2 is m, of m2/s2 is m/s. "
                         "Check if a multiplication is missing."))
        dim = tuple(d // 2 for d in self._dim)
        return Measure(_math.sqrt(self._si), dim, _si_unit(dim), 1.0)

    def __floor__(self):
        return self._round_to(_math.floor)

    def __ceil__(self):
        return self._round_to(_math.ceil)

    def _round_to(self, f):
        return Measure(f(self.value) * self._scale + self._offset, self._dim, self._unit,
                      self._scale, self._offset)

    def __float__(self):
        self._doesnt_exist("Turning it into a number with float()",
                         'use m.value (in its unit) or m.value_in("unit").')

    def __int__(self):
        self._doesnt_exist("Turning it into a number with int()",
                         'use int(m.value_in("unit")).')

    def __index__(self):
        self._doesnt_exist("Using a measurement as an index or a count",
                         'use int(m.value_in("unit")).')

    def __abs__(self):
        return -self if self.value < 0 else self

    def __round__(self, places=None):
        v = round(self.value, places) if places is not None else round(self.value)
        return Measure(v * self._scale + self._offset, self._dim, self._unit,
                      self._scale, self._offset)

    def __hash__(self):
        return hash((round(self._si, 9), self._dim))

    def __str__(self):
        return f"{_format(self.value)} {self._unit}"

    __repr__ = __str__


def _take_unit(unit):
    if not isinstance(unit, str) or unit not in _UNITS:
        raise _error(
            "The unit '{0}' does not exist in Fuji.".format(unit),
            "Available units: " + ", ".join(unit_names()),
        )
    return _UNITS[unit]


_FULL_NAMES = {
    "mm": "millimeter", "cm": "centimeter", "m": "meter", "km": "kilometer",
    "g": "gram", "kg": "kilogram", "t": "tonne",
    "ms": "millisecond", "s": "second", "min": "minute", "h": "hour",
    "Hz": "hertz", "L": "liter", "N": "newton", "J": "joule", "W": "watt",
    "rad": "radian", "deg": "degree", "rpm": "revolution per minute",
    "K": "kelvin", "°C": "degree Celsius", "C": "degree Celsius",
    "°F": "degree Fahrenheit", "F": "degree Fahrenheit",
    "mg": "milligram", "mL": "milliliter", "kN": "kilonewton", "MW": "megawatt",
    "Pa": "pascal", "kPa": "kilopascal", "MPa": "megapascal",
    "A": "ampere", "mA": "milliampere", "V": "volt", "mV": "millivolt", "kV": "kilovolt",
    "kohm": "kiloohm", "Ah": "ampere-hour", "mAh": "milliampere-hour",
}


def unit_names():
    """Every unit, without the old spelling of deg and deg/s."""
    return [u for u in _UNITS if u not in _OLD_UNITS]


def unit_name(unit):
    """'t' -> "tonne (t)"; for compound units, only the symbol."""
    name = _FULL_NAMES.get(unit)
    return f"{name} ({unit})" if name and name != unit else f"'{unit}'"


def measure(value, unit):
    if not _is_number(value):
        raise _error(
            "The value of a measurement must be a number, but got '{0}'.".format(value),
            'Example: fuji.units.measure(80, "km/h")',
        )
    scale, dim = _take_unit(unit)
    offset = _OFFSET.get(unit, 0.0)
    return Measure(value * scale + offset, dim, unit, scale, offset)


def _angle_in_rad(angle, function):
    if not isinstance(angle, Measure) or angle._dim != _ANGLE:
        raise _error(
            "{0}() takes an angle, but got {1}.".format(function, _format(angle)),
            "Example: fuji.units.{0}(30 deg)".format(function),
        )
    return angle._si


def sin(angle):
    return _math.sin(_angle_in_rad(angle, "sin"))


def cos(angle):
    return _math.cos(_angle_in_rad(angle, "cos"))


def tan(angle):
    return _math.tan(_angle_in_rad(angle, "tan"))


def _ratio(x, function):
    if isinstance(x, Measure):
        raise _error(
            "{0}() takes a number without a unit, but got {1}.".format(function, x),
            "Tip: divide two measurements of the same kind, e.g. height / hypotenuse.")
    if not _is_number(x):
        raise _error("{0}() takes a number, but got {1}.".format(function, _format(x)))
    return x


def _in_degrees(rad):
    scale, dim = _UNITS["deg"]
    return Measure(rad, dim, "deg", scale)


def _sine_or_cosine(x, function):
    x = _ratio(x, function)
    if not -1 - 1e-12 <= x <= 1 + 1e-12:
        raise _error(
            "{0}() only exists between -1 and 1, but got {1}.".format(function, _format(x)),
            "Tip: in a triangle, it is one leg divided by the hypotenuse, which is always the longest side.")
    return max(-1.0, min(1.0, x))


def arcsin(x):
    """The angle that has this sine, in degrees."""
    return _in_degrees(_math.asin(_sine_or_cosine(x, "arcsin")))


def arccos(x):
    """The angle that has this cosine, in degrees."""
    return _in_degrees(_math.acos(_sine_or_cosine(x, "arccos")))


def arctan(x):
    """The angle that has this tangent, in degrees."""
    return _in_degrees(_math.atan(_ratio(x, "arctan")))


def direction(x, y):
    """Angle of the point (x, y) seen from the origin, from -180 to 180 degrees.

    It is what a robot uses to know where to turn. Unlike arctan(y / x), it gets the
    quadrant right and accepts x = 0.
    """
    if isinstance(x, Measure) and isinstance(y, Measure) and x._dim == y._dim:
        x._without_offset(y, "use in direction()")
        return _in_degrees(_math.atan2(y._si, x._si))
    if _is_number(x) and _is_number(y):
        return _in_degrees(_math.atan2(y, x))
    raise _error(
        ("direction(x, y) takes two numbers or two measurements of the same kind, but got {0} and "
         "{1}.").format(_format(x), _format(y)),
        "Example: fuji.units.direction(3 m, 4 m)")


def arc(angle, radius):
    """Length of the arc: angle (in rad) times the radius."""
    rad = _angle_in_rad(angle, "arc")
    if not isinstance(radius, Measure) or radius._dim != _LENGTH:
        raise _error(
            "The radius of the arc must be a length, but got {0}.".format(_format(radius)),
            "Example: fuji.units.arc(90 deg, 2 m)",
        )
    return Measure(rad * radius._si, _LENGTH, radius._unit, radius._scale)


def mean(items):
    """Average of numbers or of measures of the same kind (temperature too)."""
    items_ = list(items) if isinstance(items, (list, tuple)) else None
    if not items_:
        raise _error(
            "mean() takes a list with at least one value.",
            "Example: fuji.units.mean([20 °C, 30 °C])",
        )
    if all(_is_number(x) for x in items_):
        return sum(items_) / len(items_)
    first = items_[0]
    for x in items_:
        if not isinstance(x, Measure) or not isinstance(first, Measure) or x._dim != first._dim:
            raise _error(
                "mean() needs values of the same kind: only numbers, or only measurements of the same kind.",
                "Got {0} together with {1}.".format(_format(first), _format(x)),
            )
    si = sum(x._si for x in items_) / len(items_)
    return Measure(si, first._dim, first._unit, first._scale, first._offset)


def is_measure(x):
    return isinstance(x, Measure)


def items_():
    return unit_names()


MODULE = {
    "measure": measure,
    "is_measure": is_measure,
    "sin": sin,
    "cos": cos,
    "tan": tan,
    "arcsin": arcsin,
    "arccos": arccos,
    "arctan": arctan,
    "direction": direction,
    "arc": arc,
    "mean": mean,
    "list": items_,
}

_add_old_names(globals())          # names from before 2.0 (fuji/legacy.py)
