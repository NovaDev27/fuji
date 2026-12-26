"""
fuji/stdlib/robot.py: a simulated robot

A two-wheeled robot (differential drive, like a robot vacuum or an Arduino car)
moving in a 2D arena with walls and boxes. You write the control in Fuji, the
physics runs here, and in the end you get an animation in HTML.

In Fuji:
    import fuji.robot as robot
    let arena = robot.arena(3 m, 2 m)         // walls all around
    arena.box(1.2 m, 0.6 m, 0.4 m, 0.8 m)     // x, y, width, height
    arena.target(2.6 m, 1.6 m)

    let r = robot.robot(arena, 0.3 m, 0.3 m, 0 deg)
    while r.time < 30 s and not r.arrived and not r.crashed {
        if r.distance() < 40 cm {
            r.wheels(-0.1 m/s, 0.1 m/s)       // turns in place
        } else {
            r.wheels(0.3 m/s, 0.3 m/s)        // straight ahead
        }
        r.step(100 ms)
    }
    print(robot.check(r))                     // Ok("Arrived ...") or Err("Crashed ...")
    r.animate("robot.html")                   // open it in the browser

Rules:
  - Everything physical takes a unit: wheel speed in m/s, time in s/ms, position in
    m/cm, angle in deg/rad. A bare number is an error with a tip, because that is how
    real robots get lost.
  - Coordinates: x to the right, y up, origin at the bottom left corner. Heading
    0 deg = facing right, 90 deg = facing up.
  - Each wheel goes from -0.5 m/s to 0.5 m/s. Asking for more stays at the limit
    (a real motor has a maximum too) and r.saturated becomes true.
  - Touching a wall or a box: the robot stops there and r.crashed becomes true.
  - The distance sensor is an ultrasonic one: it measures from 0 to 2 m from the front
    of the robot, with no noise (a clean simulation, on purpose). It is a single ray;
    a real ultrasonic sensor is a cone of about 15 to 30 degrees and sees things this
    one does not.
  - Sensors (what a real robot would have): distance() and compass().
    Truth of the simulation (the answer key, for checking and debugging): x, y,
    odometer, angle_to_target() and distance_to_target(). A real robot does not know
    where it is, or where the target is, without GPS, a camera or a map.

What it is NOT:
  - It is not real time and does not run on a microcontroller. It is a simulator for
    learning control and testing the logic before moving to the hardware.
  - It does not simulate wheel slip, motor inertia or sensor noise.
"""

import html as _html
import json as _json
import math as _math
import os as _os

from ..legacy import add_old_names as _add_old_names
from fuji.interpreter import FujiOk, FujiErr
from fuji.stdlib.units import Measure, measure as _measure

from fuji.stdlib.units import _LENGTH, _TIME, _SPEED, _ANGLE

RADIUS = 0.10            # m: the robot is a 20 cm circle
WHEEL_BASE = 0.18     # m
MAX_SPEED = 0.5          # m/s per wheel
RANGE = 2.0          # m: range of the distance sensor
TARGET_RADIUS = 0.15       # m
_SUBSTEP = 0.01       # s: the physics moves in 10 ms steps
_RECORD_EVERY = 0.05  # s: one animation frame every 50 ms
_MAX_FRAMES = 40_000  # ~33 minutos simulados


def _error(*lines):
    body = "\n".join(f"║  {l}" for l in lines)
    return RuntimeError(
        ("\n"
         "╔══ FUJI ERROR — Robot ═════════════════════\n"
         "{0}\n"
         "╚═══════════════════════════════════════════").format(body)
    )


def _si(value, dim, name, example):
    """Turns a Measure of the right kind into a float in SI, or explains the error."""
    if isinstance(value, Measure):
        if value._dim == dim:
            return float(value._si)
        raise _error(
            "'{0}' must be {1}, but got {2} ({3}).".format(name, _KIND[dim], value, value.kind),
            "Example: {0}".format(example),
        )
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        raise _error(
            "'{0}' came as a number without a unit ({1}).".format(name, value),
            "In the robot everything physical has a unit. Example: {0}".format(example),
        )
    raise _error("'{0}' must be {1}, but got '{2}'.".format(name, _KIND[dim], value),
                "Example: {0}".format(example))


_KIND = {
    _LENGTH: "a length",
    _TIME: "a time",
    _SPEED: "a speed",
    _ANGLE: "an angle",
}


def _m(x):
    return _measure(round(x, 4), "m")


def _normalize(a):
    """An angle in rad brought into (-pi, pi]."""
    a = (a + _math.pi) % (2 * _math.pi) - _math.pi
    return _math.pi if a == -_math.pi else a


def _point_segment_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    comp2 = dx * dx + dy * dy
    t = 0.0 if comp2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / comp2))
    cx, cy = ax + t * dx, ay + t * dy
    return _math.hypot(px - cx, py - cy)


def _ray_hits(ox, oy, ux, uy, ax, ay, bx, by):
    """Distance along the ray (ox,oy)+t(ux,uy) to the segment AB, or None."""
    ex, ey = bx - ax, by - ay
    den = ux * ey - uy * ex
    if abs(den) < 1e-12:
        return None
    wx, wy = ax - ox, ay - oy
    t = (wx * ey - wy * ex) / den
    s = (wx * uy - wy * ux) / den
    if t >= 0 and 0 <= s <= 1:
        return t
    return None


# ── Arena ────────────────────────────────────────────────────────────────────

class Arena:
    def __init__(self, width, height):
        self.width_m = _si(width, _LENGTH, "width", "robot.arena(3 m, 2 m)")
        self.height_m = _si(height, _LENGTH, "height", "robot.arena(3 m, 2 m)")
        if self.width_m <= 2 * RADIUS or self.height_m <= 2 * RADIUS:
            raise _error("The arena is smaller than the robot (it is 20 cm wide).")
        if self.width_m > 50 or self.height_m > 50:
            raise _error("Arena up to 50 m x 50 m.")
        w, h = self.width_m, self.height_m
        self._segments = [(0, 0, w, 0), (w, 0, w, h), (w, h, 0, h), (0, h, 0, 0)]
        self._boxes = []
        self._walls = []
        self._target = None

    @property
    def width(self):
        return _m(self.width_m)

    @property
    def height(self):
        return _m(self.height_m)

    def wall(self, x1, y1, x2, y2):
        ex = "arena.wall(1 m, 0 m, 1 m, 1.5 m)"
        p = tuple(_si(v, _LENGTH, n, ex) for v, n in
                  ((x1, "x1"), (y1, "y1"), (x2, "x2"), (y2, "y2")))
        self._walls.append(p)
        self._segments.append(p)

    def box(self, x, y, width, height):
        ex = "arena.box(1 m, 0.5 m, 40 cm, 40 cm)  // bottom left corner, width, height"
        x = _si(x, _LENGTH, "x", ex)
        y = _si(y, _LENGTH, "y", ex)
        w = _si(width, _LENGTH, "width", ex)
        h = _si(height, _LENGTH, "height", ex)
        if w <= 0 or h <= 0:
            raise _error("The width and height of the box must be greater than zero.")
        if self._target and x <= self._target[0] <= x + w and y <= self._target[1] <= y + h:
            raise _error(("This box covers the target at ({0} m, {1} m): the robot would never "
                         "arrive.").format(format(self._target[0], "g"), format(self._target[1], "g")), "Move the box or the target.")
        self._boxes.append((x, y, w, h))
        self._segments += [(x, y, x + w, y), (x + w, y, x + w, y + h),
                            (x + w, y + h, x, y + h), (x, y + h, x, y)]

    def target(self, x, y):
        ex = "arena.target(2.5 m, 1.5 m)"
        ax, ay = _si(x, _LENGTH, "x", ex), _si(y, _LENGTH, "y", ex)
        if not (0 < ax < self.width_m and 0 < ay < self.height_m):
            raise _error("The target at ({0} m, {1} m) is outside the arena ({2} m x {3} m).".format(format(ax, "g"), format(ay, "g"), format(self.width_m, "g"), format(self.height_m, "g")),
                        "x goes from 0 to the width and y from 0 to the height.")
        for cx, cy, w, h in self._boxes:
            if cx <= ax <= cx + w and cy <= ay <= cy + h:
                raise _error(("The target at ({0} m, {1} m) is inside a box: the robot would never "
                             "arrive.").format(format(ax, "g"), format(ay, "g")), "Move the target or the box.")
        self._target = (ax, ay)

    def _is_free(self, x, y):
        if not (RADIUS <= x <= self.width_m - RADIUS and RADIUS <= y <= self.height_m - RADIUS):
            return False
        for cx, cy, w, h in self._boxes:
            if cx <= x <= cx + w and cy <= y <= cy + h:
                return False
        return all(_point_segment_dist(x, y, *s) >= RADIUS for s in self._segments)

    def __str__(self):
        return "Arena({0} m x {1} m, {2} boxes)".format(format(self.width_m, "g"), format(self.height_m, "g"), len(self._boxes))

    __repr__ = __str__


# ── The robot ────────────────────────────────────────────────────────────────

class Robot:
    def __init__(self, arena, x, y, heading):
        if not isinstance(arena, Arena):
            raise _error("The first argument of robot.robot is the arena.",
                        "Example: let r = robot.robot(arena, 0.3 m, 0.3 m, 0 deg)")
        ex = "robot.robot(arena, 0.3 m, 0.3 m, 0 deg)"
        self._arena = arena
        self._x = _si(x, _LENGTH, "x", ex)
        self._y = _si(y, _LENGTH, "y", ex)
        self._th = _normalize(_si(heading, _ANGLE, "heading", ex))
        if not arena._is_free(self._x, self._y):
            raise _error("The robot starts touching something at ({0} m, {1} m).".format(format(self._x, "g"), format(self._y, "g")),
                        "It is a 20 cm circle: leave at least 10 cm to walls and boxes.")
        self._ve = 0.0
        self._vd = 0.0
        self._t = 0.0
        self._odometer = 0.0
        self.crashed = False
        self.arrived = False
        self.saturated = False
        self._crash_point = None
        self._arrival_time = None
        self._next_frame = 0.0
        self._frames = []
        self._dropped_frames = False
        target = arena._target
        if target and _math.hypot(target[0] - self._x, target[1] - self._y) <= TARGET_RADIUS:
            self.arrived = True
            self._arrival_time = 0.0
        self._record()

    # ── reading ───
    @property
    def x(self):
        return _m(self._x)

    @property
    def y(self):
        return _m(self._y)

    @property
    def time(self):
        return _measure(round(self._t, 4), "s")

    @property
    def odometer(self):
        return _m(self._odometer)

    def compass(self):
        """Heading of the robot, from 0 to 360 deg (0 = right, 90 = up)."""
        return _measure(round(_math.degrees(self._th) % 360, 3), "deg")

    def distance(self, angle=None):
        """Ultrasonic sensor: free distance ahead (or at the given angle, relative to the front)."""
        rel = 0.0 if angle is None else _si(
            angle, _ANGLE, "sensor angle", "r.distance(-90 deg)  // looks to the right")
        return _m(self._read_sensor(self._th + rel))

    def angle_to_target(self):
        """How much the robot has to turn to face the target, from -180 to 180 deg.
        Positive = target on the left, negative = on the right.
        """
        if self._arena._target is None:
            raise _error("The arena has no target.", "Create one with arena.target(2.5 m, 1.5 m)")
        ax, ay = self._arena._target
        rel = _normalize(_math.atan2(ay - self._y, ax - self._x) - self._th)
        return _measure(round(_math.degrees(rel), 3), "deg")

    def distance_to_target(self):
        if self._arena._target is None:
            raise _error("The arena has no target.", "Create one with arena.target(2.5 m, 1.5 m)")
        ax, ay = self._arena._target
        return _m(_math.hypot(ax - self._x, ay - self._y))

    # ── the command ───
    def wheels(self, left, right):
        ex = "r.wheels(0.3 m/s, 0.3 m/s)"
        ve = _si(left, _SPEED, "left wheel", ex)
        vr = _si(right, _SPEED, "right wheel", ex)
        if abs(ve) > MAX_SPEED or abs(vr) > MAX_SPEED:
            self.saturated = True
        self._ve = max(-MAX_SPEED, min(MAX_SPEED, ve))
        self._vd = max(-MAX_SPEED, min(MAX_SPEED, vr))

    def stop(self):
        self._ve = self._vd = 0.0

    def step(self, dt):
        """Moves the physics forward by dt (e.g. 100 ms), in 10 ms substeps."""
        seconds = _si(dt, _TIME, "dt", "r.step(100 ms)")
        if seconds <= 0:
            raise _error("dt must be greater than zero, but got {0}.".format(dt))
        if seconds > 1.0:
            raise _error("dt of {0} is too large: the robot would move blind.".format(dt),
                        "Use up to 1 s per step; 50 ms to 200 ms is the usual.")
        end = self._t + seconds
        while self._t < end - 1e-9:
            h = min(_SUBSTEP, end - self._t)
            self._integrate(h)
            self._t += h
            if self._t + 1e-9 >= self._next_frame:
                self._record()
        self._record(force=True)

    def _integrate(self, h):
        if self.crashed:
            return
        v = (self._ve + self._vd) / 2
        w = (self._vd - self._ve) / WHEEL_BASE
        nx = self._x + v * _math.cos(self._th + w * h / 2) * h
        ny = self._y + v * _math.sin(self._th + w * h / 2) * h
        nth = _normalize(self._th + w * h)
        if not self._arena._is_free(nx, ny):
            self.crashed = True
            self._crash_point = (self._x, self._y, self._t)
            self._ve = self._vd = 0.0
            return
        self._odometer += _math.hypot(nx - self._x, ny - self._y)
        self._x, self._y, self._th = nx, ny, nth
        target = self._arena._target
        if target and not self.arrived and _math.hypot(target[0] - nx, target[1] - ny) <= TARGET_RADIUS:
            self.arrived = True
            self._arrival_time = self._t + h

    def _read_sensor(self, heading):
        ux, uy = _math.cos(heading), _math.sin(heading)
        smallest = None
        for s in self._arena._segments:
            t = _ray_hits(self._x, self._y, ux, uy, *s)
            if t is not None and (smallest is None or t < smallest):
                smallest = t
        if smallest is None:
            return RANGE
        return max(0.0, min(RANGE, smallest - RADIUS))

    def _record(self, force=False):
        if len(self._frames) >= _MAX_FRAMES:
            self._dropped_frames = True
            return
        if self._frames and self._frames[-1][0] == round(self._t, 3):
            if not force:
                return
            self._frames.pop()
        self._frames.append((round(self._t, 3), round(self._x, 4), round(self._y, 4),
                              round(self._th, 4), round(self._read_sensor(self._th), 3),
                              round(self._ve, 3), round(self._vd, 3)))
        self._next_frame = self._t + _RECORD_EVERY

    # ── output ──
    def summary(self):
        moved = "moved {0} m".format(format(self._odometer, ".2f"))
        if self.crashed:
            bx, by, bt = self._crash_point
            return "Crashed at ({0} m, {1} m) at {2} s, {3}".format(format(bx, ".2f"), format(by, ".2f"), format(bt, ".1f"), moved)
        if self.arrived:
            return "Reached the target at {0} s, {1}".format(format(self._arrival_time, ".1f"), moved)
        return "Did not reach the target in {0} s, {1}".format(format(self._t, ".1f"), moved)

    def animate(self, path="robot.html"):
        """Saves an HTML animation of the path and returns the path of the file."""
        if not isinstance(path, str) or not path.endswith(".html"):
            raise _error("The animation file must end in .html",
                        'Example: r.animate("robot.html")')
        a = self._arena
        data = {
            "w": a.width_m, "h": a.height_m,
            "boxes": a._boxes, "walls": a._walls, "target": a._target,
            "radius": RADIUS, "targetRadius": TARGET_RADIUS,
            "frames": self._frames, "summary": self.summary(),
            "status": "crashed" if self.crashed else ("arrived" if self.arrived else "moving"),
            "notice": (("The animation shows only the first {0} simulated minutes; the summary "
                       "above is for the whole simulation.").format(format(_MAX_FRAMES * _RECORD_EVERY / 60, ".0f")))
                     if self._dropped_frames else "",
        }
        folder = _os.path.dirname(_os.path.abspath(path))
        _os.makedirs(folder, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(_PAGE.replace("__TITLE__", _html.escape(self.summary()))
                    .replace("__DATA__", _json.dumps(data, separators=(",", ":"), ensure_ascii=False)
                             .replace("</", "<\\/")))
        return _os.path.abspath(path)

    def __str__(self):
        return ("Robot(x={0} m, y={1} m, heading={2} deg)".format(format(self._x, ".2f"), format(self._y, ".2f"), format(_math.degrees(self._th) % 360, ".0f")))

    __repr__ = __str__


def arena(width, height):
    return Arena(width, height)


def robot(arena, x, y, heading):
    return Robot(arena, x, y, heading)


def check(r):
    """Ok(summary) if it reached the target without crashing; Err(summary) if not."""
    if not isinstance(r, Robot):
        raise _error("robot.check takes a robot.", "Example: robot.check(r)")
    if r._arena._target is None:
        raise _error("The arena has no target, so there is nothing to check.",
                    "Create one with arena.target(2.5 m, 1.5 m) before creating the robot.")
    if r.arrived and not r.crashed:
        return FujiOk(r.summary())
    return FujiErr(r.summary())


_PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Fuji · robot — __TITLE__</title>
<style>
  :root{--background:#0f1419;--panel:#171d24;--line:#2a333d;--text:#e6e9ec;--weak:#8a96a3;
        --robot:#4fb3ff;--target:#3ecf8e;--box:#3a4552;--trail:#4fb3ff55;--error:#ff6b6b;--beam:#ffd166}
  *{box-sizing:border-box}
  body{margin:0;background:var(--background);color:var(--text);font:15px/1.4 system-ui,sans-serif;
       display:flex;flex-direction:column;align-items:center;gap:12px;padding:20px}
  h1{font-size:17px;font-weight:600;margin:0}
  #status{font-size:14px;color:var(--weak)}
  #notice{font-size:13px;color:var(--beam)} #notice:empty{display:none}
  #status.arrived{color:var(--target)} #status.crashed{color:var(--error)}
  canvas{background:var(--panel);border:1px solid var(--line);border-radius:8px;max-width:100%}
  .bar{display:flex;gap:10px;align-items:center;flex-wrap:wrap;justify-content:center}
  button{background:var(--panel);color:var(--text);border:1px solid var(--line);border-radius:6px;
         padding:6px 14px;font:inherit;cursor:pointer} button:hover{border-color:var(--robot)}
  input[type=range]{width:min(520px,70vw)}
  .info{font:13px ui-monospace,monospace;color:var(--weak);min-width:330px;text-align:center}
</style></head><body>
<h1>Fuji · robot</h1>
<div id="status"></div>
<div id="notice"></div>
<canvas id="c"></canvas>
<div class="bar">
  <button id="play">⏸ pause</button><button id="speed">1x</button><button id="restart">↺ restart</button>
</div>
<input id="line" type="range" min="0" value="0">
<div class="info" id="info"></div>
<script>
const D=__DATA__;
const c=document.getElementById('c'),g=c.getContext('2d');
let scale=0;
// In a freshly opened iframe the window may still have width 0: wait.
function measure(){
  const width=Math.min(900,window.innerWidth-40);
  if(width<=0) return false;
  scale=Math.min(width/D.w,560/D.h);
  const dpr=window.devicePixelRatio||1;
  c.width=D.w*scale*dpr; c.height=D.h*scale*dpr; c.style.width=D.w*scale+'px'; c.style.height=D.h*scale+'px';
  g.setTransform(dpr,0,0,dpr,0,0);
  return true;
}
const X=x=>x*scale, Y=y=>(D.h-y)*scale;
const st=document.getElementById('status'); st.textContent=D.summary; st.className=D.status;
document.getElementById('notice').textContent=D.notice;
const line=document.getElementById('line'); line.max=D.frames.length-1;
let i=0,playing=true,speed=1,elapsed=0,last=null;
const css=n=>getComputedStyle(document.documentElement).getPropertyValue(n);
function draw(){
  if(!scale&&!measure()) return;
  g.clearRect(0,0,D.w*scale,D.h*scale);
  g.strokeStyle=css('--line'); g.lineWidth=1;
  for(let x=0;x<=D.w+1e-9;x+=0.5){g.beginPath();g.moveTo(X(x),0);g.lineTo(X(x),D.h*scale);g.stroke()}
  for(let y=0;y<=D.h+1e-9;y+=0.5){g.beginPath();g.moveTo(0,Y(y));g.lineTo(D.w*scale,Y(y));g.stroke()}
  g.fillStyle=css('--box'); for(const [x,y,w,h] of D.boxes) g.fillRect(X(x),Y(y+h),w*scale,h*scale);
  g.strokeStyle=css('--box'); g.lineWidth=6; g.lineCap='round';
  for(const [a,b,c2,d] of D.walls){g.beginPath();g.moveTo(X(a),Y(b));g.lineTo(X(c2),Y(d));g.stroke()}
  if(D.target){g.fillStyle=css('--target')+'33';g.strokeStyle=css('--target');g.lineWidth=2;
    g.beginPath();g.arc(X(D.target[0]),Y(D.target[1]),D.targetRadius*scale,0,7);g.fill();g.stroke()}
  g.strokeStyle=css('--trail'); g.lineWidth=2; g.beginPath();
  for(let k=0;k<=i;k++){const q=D.frames[k]; k?g.lineTo(X(q[1]),Y(q[2])):g.moveTo(X(q[1]),Y(q[2]))} g.stroke();
  const [t,x,y,th,s,ve,vd]=D.frames[i];
  const fx=x+Math.cos(th)*D.radius, fy=y+Math.sin(th)*D.radius;
  g.strokeStyle=css('--beam'); g.setLineDash([4,4]); g.lineWidth=1.5; g.beginPath();
  g.moveTo(X(fx),Y(fy)); g.lineTo(X(fx+Math.cos(th)*s),Y(fy+Math.sin(th)*s)); g.stroke(); g.setLineDash([]);
  const crashed=D.status==='crashed'&&i===D.frames.length-1;
  g.fillStyle=crashed?css('--error'):css('--robot');
  g.beginPath(); g.arc(X(x),Y(y),D.radius*scale,0,7); g.fill();
  g.strokeStyle=css('--background'); g.lineWidth=3; g.beginPath(); g.moveTo(X(x),Y(y)); g.lineTo(X(fx),Y(fy)); g.stroke();
  line.value=i;
  document.getElementById('info').textContent=
    `t ${t.toFixed(2)} s · x ${x.toFixed(2)} m · y ${y.toFixed(2)} m · ${((th*180/Math.PI)%360+360)%360|0}° · sensor ${s.toFixed(2)} m · wheels ${ve} / ${vd} m/s`;
}
function frame(ts){
  if(!scale){draw(); requestAnimationFrame(frame); return}
  if(last===null) last=ts; const dt=(ts-last)/1000; last=ts;
  if(playing&&i<D.frames.length-1){elapsed+=dt*speed;
    while(i<D.frames.length-1&&D.frames[i+1][0]-D.frames[i][0]<=elapsed){elapsed-=D.frames[i+1][0]-D.frames[i][0];i++}
    draw();}
  requestAnimationFrame(frame);
}
document.getElementById('play').onclick=e=>{playing=!playing;e.target.textContent=playing?'⏸ pause':'▶ play'};
document.getElementById('speed').onclick=e=>{speed=speed>=8?1:speed*2;e.target.textContent=speed+'x'};
document.getElementById('restart').onclick=()=>{i=0;elapsed=0;draw()};
line.oninput=()=>{i=+line.value;elapsed=0;draw()};
window.addEventListener('resize',()=>{if(measure()) draw()});
draw(); requestAnimationFrame(frame);
</script></body></html>
"""


MODULE = {
    "arena": arena,
    "robot": robot,
    "check": check,
    "MAX_SPEED": _measure(MAX_SPEED, "m/s"),
    "RANGE": _measure(RANGE, "m"),
}

_add_old_names(globals())          # names from before 2.0 (fuji/legacy.py)
