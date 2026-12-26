"""tests/test_robotics.py — A unit written in the code and the simulated robot
ERROR cases (which `fuji --test` doesn't test yet), the lexer of the unit next
to the number and the two missions running from end to end.
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer       import Lexer
from fuji.parser      import Parser, ParseError
from fuji.interpreter import Interpreter, FujiOutput
from fuji.token       import TokenType

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEADER = "import fuji.robot as robot\n"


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


def types(src):
    return [(t.type, t.value) for t in Lexer(src).tokenize()
            if t.type not in (TokenType.NEWLINE, TokenType.EOF)]


# ── Unit next to the number ─────────────────────────────────────────────────

@pytest.mark.parametrize("src, unit", [
    ("2 m/s", "m/s"),
    ("9.8 m/s2", "m/s2"),      # the longest wins
    ("500ms", "ms"),           # without a space works too
    ("90 deg", "deg"),
    ("5 min", "min"),
    ("3 kWh", "kWh"),
    ("60 rpm", "rpm"),
])
def test_lexer_recognizes_a_unit(src, unit):
    assert types(src)[1] == (TokenType.UNIT, unit)


def test_lexer_does_not_swallow_a_name_that_starts_with_a_unit():
    # "minutes" starts with "min" and with "m", but it isn't a unit
    assert types("5 minutos")[1] == (TokenType.IDENT, "minutos")


def test_lexer_unit_does_not_jump_lines():
    assert types("let x = 5\nm = 2")[3][0] == TokenType.INT
    assert (TokenType.UNIT, "m") not in types("let x = 5\nm = 2")


def test_variable_m_still_works():
    assert run("let m = 3\nprint(2 * m)") == "6"


def test_division_after_the_unit():
    assert run("print(10 m / 2)") == "5 m"


def test_method_right_on_the_literal():
    assert run('print(1 km.to("m"))') == "1000 m"


def test_negative_with_a_unit():
    assert run("print(-5 m + 2 m)") == "-3 m"


def test_unknown_unit_explains():
    with pytest.raises(ParseError) as exc:
        Parser(Lexer("let t = 5 minutos").tokenize()).parse()
    msg = str(exc.value)
    assert "'minutos'" in msg and "is not a unit" in msg
    assert "min" in msg and "5 * minutos" in msg


def test_unit_literal_checks_the_math():
    msg = error("let x = 2 m/s + 3 s")
    assert "speed" in msg and "time" in msg


# ── Arena and robot: errors ──────────────────────────────────────────────────

def test_number_without_a_unit_in_the_robot():
    msg = error("let a = robot.arena(3 m, 2 m)\nlet r = robot.robot(a, 1 m, 1 m, 0 deg)\nr.wheels(0.3, 0.3)")
    assert "without a unit" in msg and "m/s" in msg


def test_wrong_kind_in_the_robot():
    msg = error("let a = robot.arena(3 m, 2 m)\nlet r = robot.robot(a, 1 m, 1 m, 0 deg)\nr.step(1 m)")
    assert "time" in msg and "length" in msg


def test_dt_too_big():
    msg = error("let a = robot.arena(3 m, 2 m)\nlet r = robot.robot(a, 1 m, 1 m, 0 deg)\nr.step(5 s)")
    assert "too large" in msg


def test_dt_zero():
    msg = error("let a = robot.arena(3 m, 2 m)\nlet r = robot.robot(a, 1 m, 1 m, 0 deg)\nr.step(0 s)")
    assert "greater than zero" in msg


def test_robot_is_born_inside_the_box():
    msg = error("let a = robot.arena(3 m, 2 m)\na.box(1 m, 1 m, 50 cm, 50 cm)\nrobot.robot(a, 1.2 m, 1.2 m, 0 deg)")
    assert "touching" in msg


def test_robot_is_born_against_the_wall():
    msg = error("let a = robot.arena(3 m, 2 m)\nrobot.robot(a, 5 cm, 1 m, 0 deg)")
    assert "touching" in msg


def test_arena_smaller_than_the_robot():
    assert "smaller than the robot" in error("robot.arena(10 cm, 2 m)")


def test_no_target():
    msg = error("let a = robot.arena(3 m, 2 m)\nlet r = robot.robot(a, 1 m, 1 m, 0 deg)\nr.angle_to_target()")
    assert "has no target" in msg


def test_first_argument_has_to_be_an_arena():
    assert "arena" in error("robot.robot(3 m, 1 m, 1 m, 0 deg)")


def test_animate_needs_html():
    msg = error('let a = robot.arena(3 m, 2 m)\nlet r = robot.robot(a, 1 m, 1 m, 0 deg)\nr.animate("x.txt")')
    assert ".html" in msg


# ── Physics and sensors ──────────────────────────────────────────────────────

def test_sensor_sees_the_box():
    out = run("let a = robot.arena(3 m, 2 m)\na.box(2 m, 0.5 m, 20 cm, 1 m)\n"
                "let r = robot.robot(a, 1 m, 1 m, 0 deg)\nprint(r.distance())")
    assert out == "0.9 m"


def test_sensor_has_a_2_m_range():
    out = run("let a = robot.arena(10 m, 2 m)\nlet r = robot.robot(a, 1 m, 1 m, 0 deg)\nprint(r.distance())")
    assert out == "2 m"


def test_loose_wall_blocks():
    out = run("let a = robot.arena(3 m, 2 m)\na.wall(1.5 m, 0 m, 1.5 m, 2 m)\n"
                "let r = robot.robot(a, 0.5 m, 1 m, 0 deg)\nr.wheels(0.5 m/s, 0.5 m/s)\n"
                "r.step(1 s)\nr.step(1 s)\nprint(r.crashed)\nprint(r.x < 1.5 m)")
    assert out.splitlines() == ["true", "true"]


def test_after_a_crash_it_does_not_move_anymore():
    out = run("let a = robot.arena(3 m, 2 m)\na.target(0.5 m, 0.5 m)\nlet r = robot.robot(a, 2.5 m, 1 m, 0 deg)\n"
                "r.wheels(0.5 m/s, 0.5 m/s)\nr.step(1 s)\nlet x1 = r.x\n"
                "r.wheels(0.5 m/s, 0.5 m/s)\nr.step(1 s)\nprint(r.x == x1)\nprint(robot.check(r))")
    lines = out.splitlines()
    assert lines[0] == "true"
    assert lines[1].startswith('Err("Crashed at')


def test_curve_with_different_wheels():
    # right wheel faster -> turns left (y goes up)
    out = run("let a = robot.arena(4 m, 4 m)\nlet r = robot.robot(a, 1 m, 1 m, 0 deg)\n"
                "r.wheels(0.2 m/s, 0.3 m/s)\nr.step(1 s)\nprint(r.y > 1 m)\nprint(r.compass() > 0 deg)")
    assert out.splitlines() == ["true", "true"]


def test_compass_returns_between_0_and_360():
    out = run("let a = robot.arena(3 m, 2 m)\nlet r = robot.robot(a, 1 m, 1 m, -90 deg)\nprint(r.compass())")
    assert out == "270 deg"


def test_angle_to_a_target_behind_and_to_the_right():
    out = run("let a = robot.arena(3 m, 2 m)\na.target(1 m, 0.3 m)\n"
                "let r = robot.robot(a, 1 m, 1 m, 0 deg)\nprint(r.angle_to_target())")
    assert out == "-90 deg"


def test_animate_saves_html(tmp_path):
    file = tmp_path / "anim.html"
    run(f'let a = robot.arena(3 m, 2 m)\na.target(2 m, 1 m)\nlet r = robot.robot(a, 1 m, 1 m, 0 deg)\n'
        f'r.wheels(0.3 m/s, 0.3 m/s)\nr.step(1 s)\nr.animate("{file.as_posix()}")')
    html = file.read_text(encoding="utf-8")
    assert html.startswith("<!DOCTYPE html>")
    assert '"frames":[[0.0,1.0,1.0' in html
    assert "__DATA__" not in html and "__TITLE__" not in html
    assert "<script src" not in html  # works offline, with nothing from outside


def test_robot_module_does_not_use_the_network():
    src = open(os.path.join(ROOT, "fuji", "stdlib", "robot.py"), encoding="utf-8").read()
    for forbidden in ("import socket", "import urllib", "import requests", "http://", "https://"):
        assert forbidden not in src


# ── The two missions, from end to end ────────────────────────────────────────

def _run_mission(rel, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)   # the animation goes to the temporary folder
    src = open(os.path.join(ROOT, rel), encoding="utf-8").read()
    out = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(src).tokenize()).parse())
    return out.getvalue().strip().splitlines()


@pytest.mark.parametrize("mission, html", [
    ("tracks/robotics/examples/go-to-target.fj", "go-to-target.html"),
    ("tracks/robotics/examples/follow-wall.fj", "follow-wall.html"),
])
def test_mission_arrives_without_a_crash(mission, html, tmp_path, monkeypatch):
    lines = _run_mission(mission, tmp_path, monkeypatch)
    assert lines[0].startswith('Ok("Reached the target at '), lines
    assert (tmp_path / html).exists()


# ── Fixes from the review ────────────────────────────────────────────────────

def test_target_outside_the_arena():
    assert "outside the arena" in error("let a = robot.arena(2 m, 2 m)\na.target(5 m, 5 m)")


def test_target_inside_a_box():
    msg = error("let a = robot.arena(3 m, 2 m)\na.box(1 m, 1 m, 50 cm, 50 cm)\na.target(1.2 m, 1.2 m)")
    assert "inside a box" in msg


def test_box_on_top_of_the_target():
    msg = error("let a = robot.arena(3 m, 2 m)\na.target(1.2 m, 1.2 m)\na.box(1 m, 1 m, 50 cm, 50 cm)")
    assert "covers the target" in msg


def test_check_without_a_target():
    msg = error("let a = robot.arena(3 m, 2 m)\nlet r = robot.robot(a, 1 m, 1 m, 0 deg)\nrobot.check(r)")
    assert "has no target" in msg


def test_being_born_on_the_target_counts():
    out = run("let a = robot.arena(3 m, 2 m)\na.target(1 m, 1 m)\n"
                "let r = robot.robot(a, 1.05 m, 1 m, 0 deg)\nprint(r.arrived)\nprint(robot.check(r))")
    assert out.splitlines() == ["true", 'Ok("Reached the target at 0.0 s, moved 0.00 m")']


def test_unit_with_a_variable_name_is_an_error():
    msg = error("let t = 3 s\nprint(2 t)")
    assert "ambiguous" in msg and "tonne" in msg and "2 * t" in msg


def test_parameter_with_a_unit_name_is_an_error():
    msg = error("fn f(m) { return 2 m }\nprint(f(3))")
    assert "ambiguous" in msg and "meter" in msg


def test_variable_created_later_does_not_get_in_the_way():
    assert run("let m = 2 m\nprint(m)") == "2 m"


def test_explicit_math_with_a_variable_named_like_a_unit():
    assert run("let t = 3\nprint(2 * t)") == "6"


def test_compound_unit_with_a_space_is_an_error():
    with pytest.raises(ParseError) as exc:
        Parser(Lexer("print(2 m / s)").tokenize()).parse()
    msg = str(exc.value)
    assert "without spaces" in msg and "(2 m) / s" in msg


def test_division_between_parentheses_is_still_valid():
    assert run("let s = 4\nprint((10 m) / s)") == "2.5 m"


def test_loose_unit_after_parentheses_has_a_tip():
    with pytest.raises(ParseError) as exc:
        Parser(Lexer("print((2) m)").tokenize()).parse()
    assert "only goes with a number written in the code" in str(exc.value)


def test_cut_animation_warns(tmp_path, monkeypatch):
    import fuji.stdlib.robot as mod
    monkeypatch.setattr(mod, "_MAX_FRAMES", 5)
    file = tmp_path / "a.html"
    run(f'let a = robot.arena(3 m, 2 m)\nlet r = robot.robot(a, 1 m, 1 m, 0 deg)\n'
        f'r.step(1 s)\nr.animate("{file.as_posix()}")')
    assert "shows only the first" in file.read_text(encoding="utf-8")


def test_track_readme_separates_sensor_from_answer_key():
    txt = open(os.path.join(ROOT, "tracks", "robotics", "README.md"), encoding="utf-8").read()
    assert "Sensors: what a real robot would also have" in txt
    assert "The simulation's truth" in txt
    assert "cone" in txt


def test_main_readme_says_the_limit_up_front():
    txt = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
    top = txt[:txt.index("## Install")]
    assert "simulated" in top and "does not run on microcontrollers" in top


# On the site, the animation runs in a frame (iframe) that sometimes has no size
# yet: the window width arrives as 0. The drawing has to wait for the real width,
# instead of stopping with a negative radius and staying blank.
_FAKE_BROWSER = """
const errors = [], frames = [], listeners = {}, els = {};
let drawings = 0;
const pen = new Proxy({}, { get: (o, k) => k in o ? o[k] : (...a) => {
    if (k === "arc") { if (a[2] < 0) throw new Error("negative radius " + a[2]); drawings++; }
}, set: (o, k, v) => { o[k] = v; return true; } });
const el = () => ({ style: {}, getContext: () => pen, value: 0, width: 300, height: 150 });
globalThis.document = { getElementById: (i) => els[i] ??= el(), documentElement: {} };
globalThis.getComputedStyle = () => ({ getPropertyValue: () => "#fff" });
globalThis.window = globalThis;
globalThis.innerWidth = 0; globalThis.innerHeight = 0; globalThis.devicePixelRatio = 1;
globalThis.requestAnimationFrame = (f) => frames.push(f);
globalThis.addEventListener = (n, f) => { listeners[n] = f; };
const tick = (ts) => { for (const f of frames.splice(0)) f(ts); };
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
def test_animation_waits_for_the_window_to_have_a_width(tmp_path):
    file = tmp_path / "lap.html"
    run('let a = robot.arena(3 m, 2 m)\na.target(2 m, 1 m)\nlet r = robot.robot(a, 1 m, 1 m, 0 deg)\n'
       f'r.wheels(0.3 m/s, 0.3 m/s)\nr.step(1 s)\nr.animate("{file.as_posix()}")')
    script = re.search(r"<script>(.*)</script>", file.read_text(encoding="utf-8"), re.S).group(1)
    proof = tmp_path / "proof.js"
    proof.write_text(_FAKE_BROWSER + script + """
tick(0); tick(16);
const before = drawings;
innerWidth = 940; tick(32);
const width = els.c.width, after = drawings;
innerWidth = 340; listeners.resize?.();
console.log(JSON.stringify({ before, after, width, narrow: els.c.width }));
""", encoding="utf-8")
    r = subprocess.run(["node", str(proof)], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    v = json.loads(r.stdout)
    assert v["before"] == 0 and v["after"] > 0
    assert v["width"] == pytest.approx(840) and v["narrow"] == pytest.approx(300)
