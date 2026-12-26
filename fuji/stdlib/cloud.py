"""
fuji/stdlib/cloud.py: a cloud service, the front door of a Fuji program

A Fuji program that answers requests over the network (HTTP + JSON), ready to run on
the computer or on any cloud service that takes containers:

    import fuji.cloud as cloud

    let app = cloud.server("greenhouse")

    fn read(request) {
        return {"sensor": request.params.get("id"), "temperature": 24.5}
    }
    app.route("GET", "/sensors/:id", read)

    print(app.simulate("GET", "/sensors/7").body)    // tests without opening a port
    app.open()                                       // answers until Ctrl+C

What the route function returns becomes the response:
  dictionary, list, number, bool -> JSON, 200      Ok(value) -> 200 with the value
  text                           -> text, 200      Err(text) -> 400 {"error": text}
  null                           -> 204, empty     cloud.response(404, ...) -> your choice

The other side (robot, watch, sensor) talks to the service with cloud.fetch(url) and
cloud.send(url, value), which return Ok(value) or Err(reason).

Security decisions:
  - without the PORT variable (the one cloud services set), only this computer
    reaches the service (127.0.0.1);
  - the request body is limited (1 MB) and an idle connection is dropped (15 s);
  - an error inside a route goes to the log, and the caller only sees "internal error";
  - the log does not keep the body, the query or the key;
  - the routes (and the tasks of every) run one at a time: two people at the same
    moment can't damage the same dictionary.

It does not do HTTPS by itself: in the cloud, the platform in front of it does. It does
not store anything either: memory is gone when the service restarts (use fuji.db).
"""

import datetime as _dt
import hmac as _hmac
import json as _json
import os as _os
import signal as _signal
import sys as _sys
import threading as _threading
import time as _time
from urllib import error as _uerror, parse as _uparse, request as _urequest

from ..legacy import HEALTH_PATH as _OLD_HEALTH_PATH, add_old_names as _add_old_names
from fuji.bridges.python_bridge import fuji_to_py, py_to_fuji
from fuji.interpreter import FujiErr, FujiFunction, FujiOk, show_inside as _show, kind_name

METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE")
MAX_BODY = 1_000_000          # bytes
MAX_RESPONSE = 10_000_000      # bytes that fetch/send accept to read
MAX_CONNECTIONS = 64
BACKLOG = 128                     # arrived but not answered yet (Python's default, 5, turns people away)
CONNECTION_TIMEOUT = 15            # seconds without sending anything
CLIENT_TIMEOUT = 30
DEFAULT_PORT = 8080
MIN_KEY = 16
_LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1")


def _error(*lines):
    body = "\n".join(f"║  {l}" for l in lines)
    return RuntimeError(
        ("\n"
         "╔══ FUJI ERROR — Cloud ═════════════════════\n"
         "{0}\n"
         "╚═══════════════════════════════════════════").format(body)
    )


# ── JSON on both sides ──────────────────────────────────────────────────────

def _to_json(value):
    """The JSON text of the value, or an error saying what does not fit (measure, function...)."""
    if isinstance(value, (FujiOk, FujiErr)):
        raise _error("Ok/Err does not go inside the response: return the whole Ok or Err, or only its value.")
    try:
        return _json.dumps(fuji_to_py(value), ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError):
        raise _error("Can't send {0} as JSON.".format(_show(value)),
                    "Text, number, bool, null, list and dictionary are fine.",
                    'A measurement goes as a number or text: v.to("m/s")  or  str(v)') from None


def _read_json(text):
    try:
        return FujiOk(py_to_fuji(_json.loads(text)))
    except (ValueError, RecursionError):
        return FujiErr("the body is not valid JSON")


# ── Request and response ────────────────────────────────────────────────────

class ServiceRequest:
    """What arrived: method, path, params, query, headers, body and json()."""

    __slots__ = ("method", "path", "params", "query", "headers", "body")

    def __init__(self, method, path, params, query, headers, body):
        self.method = method
        self.path = path
        self.params = params     # {"id": "7"} from /sensors/:id
        self.query = query         # {"day": "today"} from ?day=today
        self.headers = headers     # names in lowercase
        self.body = body               # text

    def json(self):
        """Ok(value) of the body, or Err(reason)."""
        if not self.body.strip():
            return FujiErr("the request came without a body")
        return _read_json(self.body)

    def __repr__(self):
        return "Request({0} {1})".format(self.method, self.path)


class Response:
    """status (number), kind ("json", "text" or "html") and body (text)."""

    __slots__ = ("status", "kind", "body")
    _KINDS = {"json": "application/json; charset=utf-8",
              "text": "text/plain; charset=utf-8",
              "html": "text/html; charset=utf-8"}

    def __init__(self, status, kind, body):
        self.status = status
        self.kind = kind
        self.body = body

    def json(self):
        return _read_json(self.body)

    def __repr__(self):
        return "Response({0}, {1})".format(self.status, _show(self.body))


def response(status, value=None):
    """A response with the status you choose: cloud.response(404, {"error": "not found"})."""
    if isinstance(status, bool) or not isinstance(status, int) or not 200 <= status <= 599:
        raise _error("The response status is a number from 200 to 599, but got {0}.".format(_show(status)),
                    'Example: cloud.response(404, {"error": "not found"})')
    value = fuji_to_py(value)
    if value is None:
        return Response(status, "text", "")
    if isinstance(value, str):
        return Response(status, "text", value)
    return Response(status, "json", _to_json(value))


def html(text):
    """A response the browser shows as a page."""
    if not isinstance(text, str):
        raise _error("html() takes the text of the page, but got {0}.".format(_show(text)))
    return Response(200, "html", text)


def _failure(status, reason):
    return Response(status, "json", _json.dumps({"error": reason}, ensure_ascii=False))


def _to_response(value):
    if isinstance(value, Response):
        return value
    if isinstance(value, FujiErr):
        reason = fuji_to_py(value.value)
        return _failure(400, reason if isinstance(reason, str) else _show(value.value))
    if isinstance(value, FujiOk):
        value = value.value
    if fuji_to_py(value) is None:
        return Response(204, "text", "")
    return response(200, value)


# ── Servidor ────────────────────────────────────────────────────────────────

def _parts(path):
    return [p for p in path.split("/") if p]


class Server:
    def __init__(self, name):
        self.name = name
        self.port = None                # only after opening
        self._routes = []                 # (method, parts, function)
        self._tasks = []               # (seconds, function)
        self._stop = _threading.Event()
        self._key = None
        self._turn = _threading.Lock()    # one route at a time
        self._http = None

    # ── montar ──────────────────────────────────────────────────────────────

    def route(self, method, path, function):
        """route("POST", "/tasks/:id", function): the function receives the request."""
        if not isinstance(method, str) or method.upper() not in METHODS:
            raise _error("Unknown method: {0}.".format(_show(method)), "The ones that exist: {0}".format(', '.join(METHODS)))
        if not isinstance(path, str) or not path.startswith("/") or "?" in path:
            raise _error("The path starts with / and has no ?, but got {0}.".format(_show(path)),
                        'Example: app.route("GET", "/sensors/:id", read)')
        if not callable(function):
            raise _error("The route needs a function, but got {0} ({1}).".format(_show(function), kind_name(function)),
                        'Pass only its name, without parentheses: app.route("GET", "/", home)')
        if isinstance(function, FujiFunction):
            required = [p for p in function.decl.params if not p.default]
            if not function.decl.params or len(required) > 1:
                raise _error("The function of the route {0} must take only the request.".format(path),
                            "Example: fn {0}(request) {{ ... }}".format(function.decl.name or "home"))
        parts = _parts(path)
        names = [p[1:] for p in parts if p.startswith(":")]
        if "" in names or len(set(names)) != len(names):
            raise _error("The parameters of {0} need names, all different from each other.".format(_show(path)),
                        "Example: /robots/:robot/sensors/:sensor")
        method = method.upper()
        form = [":" if p.startswith(":") else p for p in parts]
        for m, others, _ in self._routes:
            if m == method and [":" if p.startswith(":") else p for p in others] == form:
                raise _error("The route {0} {1} already exists.".format(method, path))
        self._routes.append((method, parts, function))
        return self

    def require_key(self, variable):
        """Only answers whoever sends the key kept in this environment variable (except /health)."""
        value = secret(variable)
        if isinstance(value, FujiErr):
            raise _error(str(value.value), ("Without the key, the service does not open. Set the "
                                           "variable before running."),
                        "Never write the key inside the program.")
        if len(value.value) < MIN_KEY:
            raise _error("The key in {0} is too short: use {1} characters or more.".format(variable, MIN_KEY),
                        "Tip: fuji.crypto has generate_key().")
        self._key = value.value.encode("utf-8")
        return self

    def every(self, time, function):
        """every(5 s, work): runs the function by itself while the service is open."""
        seconds = time.value_in("s") if type(time).__name__ == "Measure" else None
        if seconds is None or seconds <= 0:
            raise _error("every() takes a time greater than zero, but got {0}.".format(_show(time)),
                        "Example: app.every(5 s, work)")
        if not callable(function) or (isinstance(function, FujiFunction)
                                    and any(not p.default for p in function.decl.params)):
            raise _error("every() needs a function that takes nothing.", "Example: app.every(5 s, work)")
        if self._http is not None:
            raise _error("Use every() before opening the service.")
        self._tasks.append((seconds, function))
        return self

    def _repeat(self, seconds, function, stop):
        while not stop.wait(seconds):
            try:
                with self._turn:                   # never together with a route
                    function()
            except Exception as e:
                print("[{0}] error in the repeating task: {1}".format(self.name, e), file=_sys.stderr, flush=True)

    # ── responder ───────────────────────────────────────────────────────────

    def _find(self, method, path):
        """(function, params, methods the path accepts). A fixed route wins over a :param one."""
        parts = [_uparse.unquote(p) for p in _parts(path)]
        best, accepted = None, set()
        for m, template, function in self._routes:
            if len(template) != len(parts):
                continue
            if any(not a.startswith(":") and a != b for a, b in zip(template, parts)):
                continue
            accepted.add(m)
            if m != method:
                continue
            weight = [p.startswith(":") for p in template]     # False (fixed) comes first
            if best is None or weight < best[0]:
                best = (weight, function, {a[1:]: b for a, b in zip(template, parts) if a.startswith(":")})
        return (best[1], best[2], accepted) if best else (None, {}, accepted)

    def _authorized(self, headers):
        if self._key is None:
            return True
        kind, _, key = headers.get("authorization", "").partition(" ")
        return kind.lower() == "bearer" and _hmac.compare_digest(key.strip().encode("utf-8"), self._key)

    def _answer(self, method, target, headers, body):
        path, _, query = target.partition("?")
        function, params, accepted = self._find(method, path)
        if path in ("/health", _OLD_HEALTH_PATH) and not accepted and method == "GET":
            return Response(200, "json", '{"ok": true}')
        if not self._authorized(headers):
            return _failure(401, "the key is missing or does not match")
        if function is None:
            return _failure(405, "this path does not accept that method") if accepted else _failure(404, "path not found")
        request = ServiceRequest(method, _uparse.unquote(path), params,
                        dict(_uparse.parse_qsl(query, keep_blank_values=True)), headers, body)
        try:
            with self._turn:
                if isinstance(function, FujiFunction) and function._interp is not None:
                    value = function._interp._call_fuji_fn(function, [request])
                else:
                    value = function(request)
            return _to_response(value)
        except Exception as e:
            print("[{0}] error in {1} {2}: {3}".format(self.name, method, path, e), file=_sys.stderr, flush=True)
            return _failure(500, "internal error")

    def simulate(self, method, path, value=None, key=None):
        """A make-believe request, no network: returns the Response. This is how to test a service."""
        if not isinstance(method, str) or method.upper() not in METHODS:
            raise _error("Unknown method: {0}.".format(_show(method)), "The ones that exist: {0}".format(', '.join(METHODS)))
        if not isinstance(path, str) or not path.startswith("/"):
            raise _error("The path starts with /, but got {0}.".format(_show(path)))
        raw = fuji_to_py(value)
        body = "" if raw is None else raw if isinstance(raw, str) else _to_json(value)
        raw_key = fuji_to_py(key)
        headers = {} if raw_key is None else {"authorization": f"Bearer {raw_key}"}
        return self._answer(method.upper(), path, headers, body)

    # ── rede ────────────────────────────────────────────────────────────────

    def _turn_on(self, port):
        in_cloud = _os.environ.get("PORT", "").strip()
        port = fuji_to_py(port)
        if port is None:
            port = in_cloud or DEFAULT_PORT
            if isinstance(port, str):
                if not port.isdigit():
                    raise _error("The PORT variable must be a number, but got {0}.".format(_show(port)))
                port = int(port)
        if isinstance(port, bool) or not isinstance(port, int) or not 0 <= port <= 65535:
            raise _error("The port is a number from 0 to 65535, but got {0}.".format(_show(port)), "Example: app.open(8080)")
        address = "0.0.0.0" if in_cloud else "127.0.0.1"
        if self._http is not None:
            raise _error("The service {0} is already open on port {1}.".format(self.name, self.port))
        try:
            self._http = _make_http(self, address, port)
        except OSError as e:
            raise _error("Could not open port {0}: another program is using it, or it is reserved.".format(port),
                        "Pick another one: app.open(8081)", "Technical detail: {0}".format(e)) from None
        self.port = self._http.server_address[1]
        self._stop = _threading.Event()
        for seconds, function in self._tasks:
            _threading.Thread(target=self._repeat, args=(seconds, function, self._stop), daemon=True).start()

    def open(self, port=None):
        """Answers until Ctrl+C (or until the cloud says stop). No port given: PORT, or 8080."""
        self._turn_on(port)
        before = None
        if _threading.current_thread() is _threading.main_thread():
            # The cloud warns with SIGTERM: finish what is being done and leave.
            before = _signal.signal(_signal.SIGTERM, lambda *_: _threading.Thread(target=self._http.shutdown).start())
        print("{0}: running at http://localhost:{1}  (Ctrl+C to stop)".format(self.name, self.port), flush=True)
        try:
            self._http.serve_forever(poll_interval=0.2)
        except KeyboardInterrupt:
            pass
        finally:
            if before is not None:
                _signal.signal(_signal.SIGTERM, before)
            self._turn_off()
        print("{0}: stopped.".format(self.name), flush=True)

    def open_in_background(self, port=0):
        """Answers without holding the program (port 0 picks a free one). Returns the address."""
        self._turn_on(port)
        _threading.Thread(target=self._http.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        return f"http://127.0.0.1:{self.port}"

    def _turn_off(self):
        http, self._http, self.port = self._http, None, None
        self._stop.set()
        with self._turn:                           # waits for the task that is halfway
            pass
        if http is not None:
            http.server_close()

    def close(self):
        """Stops the service opened with open_in_background."""
        if self._http is not None:
            self._http.shutdown()
            self._turn_off()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
        return False

    def __repr__(self):
        return 'Server("{0}", {1} route(s), {2})'.format(self.name, len(self._routes), "open" if self._http else "closed")


def server(name):
    """A new service with no routes (only /health, which answers {"ok": true})."""
    if not isinstance(name, str) or not name.strip():
        raise _error("The service needs a name as text, but got {0}.".format(_show(name)),
                    'Example: let app = cloud.server("greenhouse")')
    return Server(name.strip())


def _make_http(app, address, port):
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    slots = _threading.BoundedSemaphore(MAX_CONNECTIONS)

    class Connection(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        timeout = CONNECTION_TIMEOUT

        def version_string(self):
            return "Fuji"

        def log_message(self, *_):
            pass                                  # the log is the one of _record

        def _log_request(self, status, start):
            print(_json.dumps({
                "hour": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
                "service": app.name, "method": self.command, "path": self.path.partition("?")[0],
                "status": status, "ms": round((_time.perf_counter() - start) * 1000)}, ensure_ascii=False), flush=True)

        def _send_out(self, r, start, close=False):
            data = r.body.encode("utf-8", errors="replace")
            self.send_response(r.status)
            if r.status not in (204, 304):
                self.send_header("Content-Type", Response._KINDS[r.kind])
                self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            if r.status == 401:
                self.send_header("WWW-Authenticate", "Bearer")
            if close:
                self.send_header("Connection", "close")
                self.close_connection = True
            self.end_headers()
            if self.command != "HEAD" and r.status not in (204, 304):
                self.wfile.write(data)
            self._log_request(r.status, start)

        def _handle(self):
            start = _time.perf_counter()
            size = self.headers.get("Content-Length", "0").strip()
            # Refusals before reading the body: they close the connection, because part of the
            # body is still in it.
            if self.headers.get("Transfer-Encoding"):
                return self._send_out(_failure(411, "send the size of the body (Content-Length)"), start, True)
            if not (size.isascii() and size.isdigit()):
                return self._send_out(_failure(400, "invalid Content-Length"), start, True)
            if len(size) > 12 or int(size) > MAX_BODY:
                return self._send_out(_failure(413, "body too large"), start, True)
            data = self.rfile.read(int(size))
            if len(data) != int(size):
                self.close_connection = True
                return None
            try:
                body = data.decode("utf-8")
            except UnicodeDecodeError:
                return self._send_out(_failure(400, "the body is not UTF-8 text"), start)
            method = "GET" if self.command == "HEAD" else self.command
            headers = {k.lower(): v for k, v in self.headers.items()}
            return self._send_out(app._answer(method, self.path, headers, body), start)

        do_GET = do_HEAD = do_POST = do_PUT = do_PATCH = do_DELETE = _handle

    class Http(ThreadingHTTPServer):
        daemon_threads = False         # when stopping, waits for what is being answered
        block_on_close = True
        request_queue_size = BACKLOG
        # On Windows, SO_REUSEADDR would allow two programs on the same port.
        allow_reuse_address = _sys.platform != "win32"

        def process_request(self, request, client_address):
            if not slots.acquire(blocking=False):
                try:
                    request.sendall(b"HTTP/1.1 503 Service Unavailable\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
                except OSError:
                    pass
                self.shutdown_request(request)
                return
            try:
                super().process_request(request, client_address)
            except BaseException:
                slots.release()
                raise

        def process_request_thread(self, request, client_address):
            try:
                super().process_request_thread(request, client_address)
            finally:
                slots.release()

        def handle_error(self, request, client_address):
            e = _sys.exc_info()[1]
            if not isinstance(e, (ConnectionError, TimeoutError)):     # a client that gave up is not an error
                print("[{0}] connection error: {1}: {2}".format(app.name, type(e).__name__, e), file=_sys.stderr, flush=True)

    return Http((address, port), Connection)


# ── The other side: talking to a service ────────────────────────────────────

class _NoRedirect(_urequest.HTTPRedirectHandler):
    """Does not follow redirects: the key can't end up at another address."""

    def redirect_request(self, *_):
        return None


_opener = _urequest.build_opener(_NoRedirect)


def _talk(method, url, body, key):
    where = "cloud.send" if body is not None else "cloud.fetch"
    if not isinstance(url, str):
        raise _error("The address is a text, but got {0}.".format(_show(url)))
    parts = _uparse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return FujiErr("{0}: the address must start with https:// (or http:// on this computer)".format(where))
    headers = {"Accept": "application/json", "User-Agent": "Fuji"}
    key = fuji_to_py(key)
    if key is not None:
        if not isinstance(key, str) or "\n" in key or "\r" in key:
            raise _error("The key is a text with a single line.")
        if parts.scheme == "http" and parts.hostname not in _LOCAL_HOSTS:
            return FujiErr(("{0}: the key is not sent over http://, anyone on the network could "
                            "read it. Use https://").format(where))
        headers["Authorization"] = f"Bearer {key}"
    data = None
    if body is not None:
        data = body.encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"
    try:
        req = _urequest.Request(url, data=data, method=method, headers=headers)
        with _opener.open(req, timeout=CLIENT_TIMEOUT) as r:
            raw = r.read(MAX_RESPONSE + 1)
            kind = r.headers.get("Content-Type", "")
    except _uerror.HTTPError as e:
        reason = ""
        try:
            read_value = _json.loads(e.read(MAX_BODY).decode("utf-8"))
            reason = read_value.get("error", "") if isinstance(read_value, dict) else ""
        except (ValueError, OSError):
            pass
        return FujiErr("{0}: the service answered {1}".format(where, e.code) + (f": {reason}" if reason else ""))
    except (OSError, ValueError) as e:
        reason = getattr(e, "reason", None) or e
        return FujiErr("{0}: could not reach {1} ({2})".format(where, parts.hostname, reason))
    if len(raw) > MAX_RESPONSE:
        return FujiErr("{0}: response too large".format(where))
    text = raw.decode("utf-8", errors="replace")
    if "json" not in kind:
        return FujiOk(text)
    value = _read_json(text)
    return value if isinstance(value, FujiOk) else FujiErr("{0}: the response is not valid JSON".format(where))


def fetch(url, key=None):
    """GET on a service: Ok(value) or Err(reason)."""
    return _talk("GET", url, None, key)


def send(url, value, key=None):
    """POST with the value in JSON: Ok(response) or Err(reason)."""
    return _talk("POST", url, _to_json(value), key)


def secret(variable):
    """Reads a secret from an environment variable: Ok(text) or Err(reason)."""
    if not isinstance(variable, str) or not variable.strip():
        raise _error("secret() takes the name of the variable, but got {0}.".format(_show(variable)),
                    'Example: cloud.secret("GREENHOUSE_KEY")')
    value = _os.environ.get(variable, "").strip()
    return FujiOk(value) if value else FujiErr("the environment variable {0} is not set".format(variable))


MODULE = {
    "server": server,
    "response": response,
    "html":     html,
    "fetch":   fetch,
    "send":   send,
    "secret":  secret,
}

_add_old_names(globals())          # names from before 2.0 (fuji/legacy.py)
