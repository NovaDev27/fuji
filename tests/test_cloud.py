"""Tests of fuji.cloud: routes, answers, key, limits and the talk over the network (only on this computer)."""
import http.client
import io
import json
import os
import signal
import socket
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from fuji.interpreter import FujiErr, FujiOk, FujiOutput, Interpreter
from fuji.lexer import Lexer
from fuji.parser import Parser
from fuji.stdlib import cloud

ROOT = os.path.join(os.path.dirname(__file__), "..")
KEY = "test-key-0123456789"


def run_program(code):
    out = io.StringIO()
    interp = Interpreter(output=FujiOutput(file=out))
    interp.run(Parser(Lexer("import fuji.cloud as cloud\n" + code).tokenize()).parse())
    return out.getvalue().strip()


def error(code):
    with pytest.raises(RuntimeError) as e:
        run_program(code)
    return str(e.value)


@pytest.fixture
def opened(monkeypatch):
    """Opens a service made in Python and closes it at the end. Returns (app, address)."""
    monkeypatch.delenv("PORT", raising=False)
    apps = []

    def open_(*routes):
        app = cloud.server("test")
        for r in routes:
            app.route(*r)
        apps.append(app)
        return app, app.open_in_background()
    yield open_
    for a in apps:
        a.close()


def raw(app, method, path, body=None, headers=None):
    con = http.client.HTTPConnection("127.0.0.1", app.port, timeout=10)
    try:
        con.request(method, path, body, headers or {})
        r = con.getresponse()
        return r.status, r.read().decode("utf-8"), dict(r.getheaders())
    finally:
        con.close()


# ── no network: simulate ────────────────────────────────────────────────────

def test_what_the_route_returns_becomes_an_answer():
    out = run_program('''
let app = cloud.server("t")
app.route("GET", "/dict", |p| ({"a": 1, "name": "Zoë"}))
app.route("GET", "/list", |p| [1, null, true])
app.route("GET", "/text", |p| "hi")
app.route("GET", "/null", |p| null)
app.route("GET", "/ok", |p| Ok({"x": 2}))
app.route("GET", "/err", |p| Err("the name is missing"))
app.route("GET", "/mine", |p| cloud.response(201, {"id": 7}))
app.route("GET", "/page", |p| cloud.html("<h1>hi</h1>"))
for c in ["/dict", "/list", "/text", "/null", "/ok", "/err", "/mine", "/page"] {
    let r = app.simulate("GET", c)
    print(r.status, r.kind, r.body)
}
''')
    assert out.splitlines() == [
        '200 json {"a": 1, "name": "Zoë"}', "200 json [1, null, true]", "200 text hi", "204 text ",
        '200 json {"x": 2}', '400 json {"error": "the name is missing"}', '201 json {"id": 7}', "200 html <h1>hi</h1>",
    ]


def test_parameter_query_body_and_json():
    out = run_program('''
let app = cloud.server("t")
fn f(p) {
    let body = p.json()?
    return {"id": p.params.get("id"), "day": p.query.get("day"), "v": body.get("v"), "m": p.method, "c": p.path}
}
app.route("POST", "/robots/:id", f)
print(app.simulate("POST", "/robots/zo%C3%AB%207?day=today", {"v": 3}).body)
print(app.simulate("POST", "/robots/1", "{{broken").body)
print(app.simulate("POST", "/robots/1").body)
''')
    assert out.splitlines() == [
        '{"id": "zoë 7", "day": "today", "v": 3, "m": "POST", "c": "/robots/zoë 7"}',
        '{"error": "the body is not valid JSON"}',
        '{"error": "the request came without a body"}',
    ]


def test_404_405_health_and_fixed_route_beats_the_parameter():
    app = cloud.server("t")
    app.route("GET", "/x/:id", lambda p: "param").route("GET", "/x/new", lambda p: "fixed")
    assert app.simulate("GET", "/nothing").status == 404
    assert app.simulate("DELETE", "/x/1").status == 405
    assert app.simulate("GET", "/x/new").body == "fixed"
    assert app.simulate("GET", "/x/other").body == "param"
    assert app.simulate("GET", "/health").body == '{"ok": true}'
    # %2F inside the parameter doesn't become another slash
    assert app.simulate("GET", "/x/a%2Fb").body == "param"


def test_error_in_the_route_becomes_500_without_leaking_the_reason(capsys):
    app = cloud.server("t")

    def breaks(p):
        raise RuntimeError("database password: abc123")
    app.route("GET", "/", breaks)
    r = app.simulate("GET", "/")
    assert (r.status, r.body) == (500, '{"error": "internal error"}')
    assert "abc123" in capsys.readouterr().err
    app.route("GET", "/after", lambda p: "alive")          # the lock was released
    assert app.simulate("GET", "/after").body == "alive"


def test_measurement_in_the_answer_explains_in_the_log(capsys):
    assert run_program('''
let app = cloud.server("t")
app.route("GET", "/", |p| ({"v": 3 m/s}))
print(app.simulate("GET", "/").status)
''') == "500"
    assert 'to("m/s")' in capsys.readouterr().err


def test_key(monkeypatch):
    monkeypatch.setenv("TIME_KEY", KEY)
    app = cloud.server("t").require_key("TIME_KEY").route("GET", "/", lambda p: "secret")
    assert app.simulate("GET", "/").status == 401
    assert app.simulate("GET", "/", None, "wrong").status == 401
    assert app.simulate("GET", "/", None, "is-áccent").status == 401
    assert app.simulate("GET", "/", None, KEY).body == "secret"
    assert app.simulate("GET", "/does-not-exist").status == 401      # doesn't tell which routes exist
    assert app.simulate("GET", "/health").status == 200


def test_without_a_key_set_the_service_does_not_open(monkeypatch):
    monkeypatch.delenv("TIME_KEY", raising=False)
    assert "TIME_KEY is not set" in error('cloud.server("t").require_key("TIME_KEY")')
    monkeypatch.setenv("TIME_KEY", "short")
    text = error('cloud.server("t").require_key("TIME_KEY")')
    assert "too short" in text


@pytest.mark.parametrize("code, piece", [
    ('cloud.server("")', "needs a name"),
    ('cloud.server("t").route("FETCH", "/", |p| 1)', "Unknown method"),
    ('cloud.server("t").route("GET", "x", |p| 1)', "starts with /"),
    ('cloud.server("t").route("GET", "/", 3)', "needs a function"),
    ('cloud.server("t").route("GET", "/", || 1)', "take only the request"),
    ('cloud.server("t").route("GET", "/", |a, b| 1)', "take only the request"),
    ('cloud.server("t").route("GET", "/:a/:a", |p| 1)', "different from each other"),
    ('cloud.server("t").route("GET", "/:a", |p| 1).route("GET", "/:b", |p| 1)', "already exists"),
    ('cloud.server("t").every(5, || 1)', "a time greater than zero"),
    ('cloud.server("t").every(5 s, |x| 1)', "takes nothing"),
    ('cloud.response(99, "x")', "from 200 to 599"),
    ('cloud.server("t").open_in_background(99999)', "from 0 to 65535"),
    ('cloud.send("http://127.0.0.1:1", 3 m)', "as JSON"),
])
def test_errors_explain(code, piece):
    text = error(code)
    assert piece in text
    assert "Traceback" not in text and "NoneType" not in text


# ── over the network ────────────────────────────────────────────────────────

def test_round_trip_over_the_network(opened):
    app, url = opened(("POST", "/add", lambda p: {"r": sum(p.json().value["n"])}), ("GET", "/oi", lambda p: "hëllo"))
    assert cloud.send(url + "/add", {"n": [1, 2, 3]}) == FujiOk({"r": 6})
    assert cloud.fetch(url + "/oi") == FujiOk("hëllo")
    assert cloud.fetch(url + "/nothing") == FujiErr("cloud.fetch: the service answered 404: path not found")


def test_headers_and_head(opened):
    app, _ = opened(("GET", "/", lambda p: {"a": 1}))
    status, body, header = raw(app, "GET", "/")
    assert (status, body) == (200, '{"a": 1}')
    assert header["Server"] == "Fuji" and header["X-Content-Type-Options"] == "nosniff" and header["Cache-Control"] == "no-store"
    status, body, header = raw(app, "HEAD", "/")
    assert (status, body, header["Content-Length"]) == (200, "", "8")


def test_body_limits(opened):
    app, _ = opened(("POST", "/", lambda p: len(p.body)))
    assert raw(app, "POST", "/", "a" * cloud.MAX_BODY)[1] == str(cloud.MAX_BODY)
    assert raw(app, "POST", "/", None, {"Content-Length": str(cloud.MAX_BODY + 1)})[0] == 413
    assert raw(app, "POST", "/", None, {"Content-Length": "-5"})[0] == 400
    assert raw(app, "POST", "/", b"\xff\xfe")[0] == 400
    assert raw(app, "POST", "/", iter([b"abc"]), {"Transfer-Encoding": "chunked"})[0] == 411


def test_idle_connection_drops(opened, monkeypatch):
    monkeypatch.setattr(cloud, "CONNECTION_TIMEOUT", 0.5)
    app, _ = opened(("GET", "/", lambda p: "ok"))
    with socket.create_connection(("127.0.0.1", app.port), timeout=5) as s:
        s.sendall(b"GET / HTT")
        assert s.recv(100) == b""                 # the server gave up
    assert raw(app, "GET", "/")[0] == 200


def test_one_route_at_a_time(opened):
    """Reading, waiting and writing in the same dictionary: without the lock, counts get lost."""
    count = {"n": 0}

    def add(p):
        n = count["n"]
        time.sleep(0.002)
        count["n"] = n + 1
        return count["n"]
    app, _ = opened(("POST", "/", add))
    with ThreadPoolExecutor(20) as ex:
        status = [r[0] for r in ex.map(lambda _: raw(app, "POST", "/", "x"), range(60))]
    assert status == [200] * 60
    assert count["n"] == 60


def test_many_people_arriving_together_wait_in_line():
    """Python's default queue is 5: with a busy server, the system dropped the sixth client."""
    app = cloud.server("queue")
    app.route("GET", "/", lambda p: "ok")
    http_ = cloud._make_http(app, "127.0.0.1", 0)
    queue = []
    try:
        for _ in range(60):                       # nobody serving yet
            queue.append(socket.create_connection(http_.server_address, timeout=1))
        for s in queue:
            s.sendall(b"GET / HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n")
        threading.Thread(target=http_.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        assert [s.recv(12) for s in queue] == [b"HTTP/1.1 200"] * 60
        http_.shutdown()
    finally:
        for s in queue:
            s.close()
        http_.server_close()


def test_endless_recursion_in_the_route_does_not_bring_down_the_service():
    """Runs in a separate process: if the stack really overflows, only that one falls."""
    code = r'''
import io, sys
from fuji.interpreter import Interpreter, FujiOutput
from fuji.lexer import Lexer
from fuji.parser import Parser
Interpreter().run(Parser(Lexer("""
import fuji.cloud as cloud
let app = cloud.server("t")
fn endless(n) { return endless(n + 1) }
app.route("GET", "/", |p| endless(0))
app.route("GET", "/alive", |p| "alive")
let url = app.open_in_background()
print(cloud.fetch(url + "/"))
print(cloud.fetch(url + "/alive"))
app.close()
""").tokenize()).parse())
'''
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONPATH": ROOT}
    env.pop("PORT", None)
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, encoding="utf-8", timeout=60, env=env)
    assert r.returncode == 0, r.stderr[-800:]
    assert "answered 500: internal error" in r.stdout and 'Ok("alive")' in r.stdout


def test_every_repeats_survives_an_error_and_stops_on_close(monkeypatch, capsys):
    monkeypatch.delenv("PORT", raising=False)
    from fuji.stdlib.units import measure
    laps = []

    def work():
        laps.append(1)
        if len(laps) == 1:
            raise RuntimeError("first one failed")
    app = cloud.server("t").every(measure(20, "ms"), work)
    time.sleep(0.1)
    assert laps == []                          # closed doesn't work
    app.open_in_background()
    end = time.time() + 5
    while len(laps) < 3 and time.time() < end:
        time.sleep(0.01)
    app.close()
    time.sleep(0.05)                           # a lap that had already started may finish
    total = len(laps)
    assert total >= 3 and "first one failed" in capsys.readouterr().err
    time.sleep(0.1)
    assert len(laps) == total


def test_log_keeps_no_query_body_or_key(opened, capsys):
    app, _ = opened(("POST", "/login", lambda p: "ok"))
    raw(app, "POST", "/login?token=SECRET1", '{"password": "SECRET2"}', {"Authorization": "Bearer SECRET3"})
    time.sleep(0.1)
    out = capsys.readouterr().out
    line = json.loads(out.strip().splitlines()[-1])
    assert (line["method"], line["path"], line["status"]) == ("POST", "/login", 200)
    assert "SECRET" not in out


def test_only_the_cloud_opens_to_the_outside(monkeypatch):
    seen = []
    monkeypatch.setattr(cloud, "_make_http", lambda app, e, p: seen.append((e, p)) or (_ for _ in ()).throw(OSError("x")))
    for port_env in (None, "9000"):
        monkeypatch.delenv("PORT", raising=False)
        if port_env:
            monkeypatch.setenv("PORT", port_env)
        with pytest.raises(RuntimeError):
            cloud.server("t").open()
    assert seen == [("127.0.0.1", 8080), ("0.0.0.0", 9000)]


def test_client_protects_the_key(opened):
    r = cloud.send("http://example.invalid/x", {}, KEY)
    assert isinstance(r, FujiErr) and "Use https://" in r.value and KEY not in r.value
    for url in ("file:///etc/passwd", "ftp://x/y", "nothing"):
        assert "must start with https://" in cloud.fetch(url).value

    # a redirect is not followed: the key doesn't end up at another address
    received = []
    target, target_url = opened(("GET", "/", lambda p: received.append(1)))
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class Redirects(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(302)
            self.send_header("Location", target_url + "/")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *_):
            pass
    s = HTTPServer(("127.0.0.1", 0), Redirects)
    threading.Thread(target=s.handle_request, daemon=True).start()
    r = cloud.fetch(f"http://127.0.0.1:{s.server_address[1]}/", KEY)
    s.server_close()
    assert "302" in r.value and received == []


def test_service_out_of_the_air_is_err():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    assert "could not reach 127.0.0.1" in cloud.fetch(f"http://127.0.0.1:{port}/").value


def test_busy_port_explains(opened):
    app, _ = opened(("GET", "/", lambda p: 1))
    with pytest.raises(RuntimeError, match="another program is using"):
        cloud.server("other").open_in_background(app.port)


@pytest.mark.skipif(sys.platform == "win32", reason="Windows doesn't deliver SIGTERM to another process")
def test_sigterm_ends_cleanly(tmp_path):
    file = tmp_path / "s.fj"
    file.write_text('import fuji.cloud as cloud\ncloud.server("s").open()\n', encoding="utf-8")
    env = {**os.environ, "PORT": "0", "PYTHONUTF8": "1"}
    p = subprocess.Popen([sys.executable, os.path.join(ROOT, "main.py"), str(file)], stdout=subprocess.PIPE, env=env, encoding="utf-8")
    assert "running" in p.stdout.readline()
    p.send_signal(signal.SIGTERM)
    assert p.wait(10) == 0
    assert "stopped" in p.stdout.read()
