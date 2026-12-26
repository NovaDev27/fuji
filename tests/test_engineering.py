"""tests/test_engineering.py — Modules of the engineering track
fuji.units and fuji.control.
Here are mostly the ERROR cases, which `fuji --test` can't test yet, and
some calculations checked by hand.
"""
import io
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer       import Lexer
from fuji.parser      import Parser
from fuji.interpreter import Interpreter, FujiOutput

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

HEADER = """
import fuji.units
import fuji.control
fn measure(value: float, unit: str) {
    return fuji.units.measure(value, unit)
}
"""


def run(src):
    tokens = Lexer(HEADER + src).tokenize()
    prog   = Parser(tokens).parse()
    out    = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(prog)
    return out.getvalue().strip()


def error(src) -> str:
    with pytest.raises(RuntimeError) as exc:
        run(src)
    msg = str(exc.value)
    assert "INTERNAL ERROR" not in msg, msg
    return msg


# ── units: right answers ─────────────────────────────────────────────────

def test_speed_times_time():
    assert run('print(measure(80, "km/h") * measure(30, "min"))') == "40000 m"


def test_division_creates_speed():
    assert run('print(measure(100, "m") / measure(10, "s"))') == "10 m/s"


def test_number_times_measurement_keeps_the_unit():
    assert run('print(3 * measure(2, "km"))') == "6 km"


def test_measurement_divided_by_a_number():
    assert run('print(measure(10, "min") / 4)') == "2.5 min"


def test_compound_unit_without_a_name():
    # kg / m has no name: it shows as a compound
    assert run('print(measure(0.4, "kg") / measure(1, "m"))') == "0.4 kg/m"


def test_drag_becomes_newton():
    src = 'let k = measure(0.4, "kg") / measure(1, "m")\nlet v = measure(10, "m/s")\nprint(k * v * v)'
    assert run(src) == "40 N"


def test_equality_between_units():
    assert run('print(measure(1, "km") == measure(1000, "m"))') == "true"
    assert run('print(measure(1, "km") != measure(999, "m"))') == "true"


def test_equality_between_different_kinds_is_an_error():
    # For a project that sells unit safety, == can't quietly say "false"
    # when the comparison makes no sense.
    msg = error('let x = measure(1, "km") == measure(1, "s")')
    assert "compare length (km) and time (s)" in msg


def test_equality_with_a_number_is_an_error():
    msg = error('let x = measure(1, "m") == 1')
    assert "number without a unit" in msg


def test_equality_with_text_is_an_error():
    msg = error('let x = measure(1, "m") == "a"')
    assert "not a measurement" in msg


def test_equality_with_null_is_false():
    assert run('print(measure(1, "m") == null)') == "false"


@pytest.mark.parametrize("expr,piece", [
    ('measure(5, "m") % 3', "remainder"),
    ('7 % measure(5, "m")', "remainder"),
    ('float(measure(1, "m"))', "float()"),
    ('int(measure(1, "m"))', "int()"),
])
def test_operations_that_do_not_exist(expr, piece):
    msg = error(f"let x = {expr}")
    assert "FUJI ERROR — Units" in msg
    assert piece in msg


def test_range_with_a_measurement_explains():
    msg = error('let x = range(measure(3, "m"))')
    assert "range() takes whole numbers" in msg and "Measure (3 m)" in msg


def test_round_and_abs_keep_the_unit():
    src = 'import fuji.math\nprint(fuji.math.round(measure(22.2222, "m/s"), 1))\nprint(fuji.math.abs(measure(-3, "km")))'
    assert run(src).splitlines() == ["22.2 m/s", "3 km"]


# ── units: angle ────────────────────────────────────────────────────────────

def test_degree_to_rad():
    assert run('print(measure(180, "deg").value_in("rad"))') == "3.141592653589793"


def test_rpm_to_rad_s():
    assert float(run('print(measure(60, "rpm").value_in("rad/s"))')) == pytest.approx(6.283185307)


def test_sine_cosine_tangent():
    src = """
print(fuji.units.sin(measure(30, "deg")))
print(fuji.units.cos(measure(60, "deg")))
print(fuji.units.tan(measure(45, "deg")))
"""
    values = [float(v) for v in run(src).splitlines()]
    assert values == pytest.approx([0.5, 0.5, 1.0])


def test_arc():
    assert run('print(fuji.units.arc(measure(90, "deg"), measure(2, "m")))') == "3.14159 m"


def test_angle_divided_by_time_becomes_angular_speed():
    assert run('print((measure(3.14, "rad") / measure(2, "s")).kind)') == "angular speed"


def test_sine_of_a_bare_number_is_an_error():
    msg = error("let x = fuji.units.sin(30)")
    assert "takes an angle" in msg


def test_adding_angle_and_length_is_an_error():
    msg = error('let x = measure(30, "deg") + measure(1, "m")')
    assert "angle (deg)" in msg


def test_arc_with_a_wrong_radius():
    msg = error('let x = fuji.units.arc(measure(90, "deg"), measure(2, "s"))')
    assert "radius of the arc" in msg


def test_temperature_exists_with_an_offset():
    assert run('print(measure(25, "C").to("K"))') == "298.15 K"
    assert run('print(measure(25, "°C").to("°F"))') == "77 °F"


def test_negative():
    assert run('print(-measure(5, "m"))') == "-5 m"


# ── units: errors ─────────────────────────────────────────────────────────

def test_adding_length_and_time():
    msg = error('let x = measure(1, "m") + measure(1, "s")')
    assert "Units" in msg
    assert "length (m)" in msg and "time (s)" in msg


def test_adding_a_measurement_and_a_number():
    msg = error('let x = measure(1, "m") + 5')
    assert "number without a unit" in msg


def test_adding_a_number_and_a_measurement():
    msg = error('let x = 5 + measure(1, "m")')
    assert "number without a unit" in msg


def test_comparing_different_kinds():
    msg = error('let x = measure(1, "m") < measure(1, "kg")')
    assert "compare" in msg


def test_converting_to_the_wrong_kind():
    msg = error('let x = measure(1, "m").to("s")')
    assert "convert" in msg


def test_unknown_unit():
    msg = error('let x = measure(1, "feet")')
    assert "does not exist" in msg and "km/h" in msg


def test_non_numeric_value():
    msg = error('let x = fuji.units.measure("80", "km/h")')
    assert "must be a number" in msg


def test_measurement_division_by_zero():
    msg = error('let x = measure(1, "m") / measure(0, "s")')
    assert "Division by zero" in msg


# ── controle ────────────────────────────────────────────────────────────────

def test_pid_with_integral_and_derivative():
    # error 4 -> 2 with dt 0.5: P=1*2, I=1*(4*0.5+2*0.5)=3, D=0.5*(2-4)/0.5=-2
    src = """
let pid = fuji.control.pid(1.0, 1.0, 0.5)
let a = pid.step(10.0, 6.0, 0.5)
print(pid.step(10.0, 8.0, 0.5))
"""
    assert run(src) == "3.0"


def test_pid_anti_windup_does_not_accumulate_when_saturated():
    src = """
let pid = fuji.control.pid(0.0, 1.0, 0.0)
pid.limits(-1.0, 1.0)
for i in range(100) { pid.step(10.0, 0.0, 1.0) }
print(pid.step(0.0, 1.0, 1.0))
"""
    # Without anti-windup the integral would reach 1000 and, with the error turning
    # to -1, the output would stay stuck at 1. With anti-windup the integral stopped
    # at 1 (output at the limit) and an error of -1 already brings the output to 0.
    assert run(src) == "0.0"


def test_integral_only_pid_rises_to_the_limit():
    src = """
let pid = fuji.control.pid(0.0, 1.0, 0.0)
pid.limits(-1.0, 1.0)
print(pid.step(0.5, 0.0, 1.0))
print(pid.step(0.5, 0.0, 1.0))
print(pid.step(0.5, 0.0, 1.0))
"""
    assert run(src).splitlines() == ["0.5", "1.0", "1.0"]


def test_pid_with_measurements():
    src = """
let pid = fuji.control.pid(1.0, 0.0, 0.0)
print(pid.step(measure(72, "km/h"), measure(10, "m/s"), measure(100, "ms")))
"""
    assert float(run(src)) == pytest.approx(10.0)


def test_pid_target_and_measured_of_different_kinds():
    msg = error('let pid = fuji.control.pid(1.0, 0.0, 0.0)\npid.step(measure(1, "m"), measure(1, "s"), 0.1)')
    assert "subtract" in msg


def test_pid_dt_that_is_not_a_time():
    msg = error('let pid = fuji.control.pid(1.0, 0.0, 0.0)\npid.step(1.0, 0.0, measure(1, "m"))')
    assert "dt" in msg


def test_pid_dt_zero():
    msg = error('let pid = fuji.control.pid(1.0, 0.0, 0.0)\npid.step(1.0, 0.0, 0)')
    assert "greater than zero" in msg


def test_pid_swapped_limits():
    msg = error('let pid = fuji.control.pid(1.0, 0.0, 0.0)\npid.limits(5.0, -5.0)')
    assert "less than the maximum" in msg


def test_clamp_with_measurements():
    src = 'print(fuji.control.clamp(measure(150, "km/h"), measure(0, "km/h"), measure(120, "km/h")))'
    assert run(src) == "120 km/h"


def test_clamp_mixing_a_measurement_and_a_number():
    msg = error('let x = fuji.control.clamp(measure(5, "m"), 0, 10)')
    assert "three numbers, or three measurements" in msg
    assert "compare" not in msg


def test_clamp_measurements_of_different_kinds():
    msg = error('let x = fuji.control.clamp(measure(5, "m"), measure(0, "s"), measure(9, "s"))')
    assert "different kinds" in msg


def test_clamp_with_text():
    msg = error('let x = fuji.control.clamp("5", 0, 10)')
    assert "must be a number" in msg


def test_interpolate_a_vertical_line():
    msg = error('let y = fuji.control.interpolate(1, 2, 0, 2, 10)')
    assert "x0 and x1" in msg


def test_docs_do_not_promise_what_does_not_exist():
    obj = open(os.path.join(ROOT, "docs", "goals.md"), encoding="utf-8").read()
    down = " ".join(obj.lower().split())
    # Raspberry/Arduino exist, but without a test on a real board: the text says so
    assert "haven't been tested on a real raspberry pi or arduino yet" in down
    assert "torque with names of their own" in down     # known absence on record


# ── the track examples run from start to end ────────────────────────────────

def _run_file(rel):
    src = open(os.path.join(ROOT, rel), encoding="utf-8").read()
    tokens = Lexer(src).tokenize()
    prog   = Parser(tokens).parse()
    out    = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(prog)
    return out.getvalue()


def test_cruise_control_example_gets_close_to_80():
    out = _run_file("tracks/engineering/examples/cruise-control.fj")
    last = out.strip().splitlines()[-1]
    assert last.startswith("60 s")
    kmh = float(last.split()[2])
    assert 79.5 < kmh < 80.5


def test_water_heater_example_uses_temperature_and_interpolation():
    out = _run_file("tracks/engineering/examples/water-heater.fj")
    assert "from 22 °C to 100 °C with 2 kW: 4.08135 min" in out
    assert "water boils at 212 °F" in out
    assert "13 kettles" in out
