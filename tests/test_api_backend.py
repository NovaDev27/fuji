#!/usr/bin/env python3
"""Test harness for api_backend.fj — starts server, sends requests, checks responses."""
import subprocess
import sys
import time
import urllib.request
import urllib.error
import json
import os

FUJI_MAIN = os.path.join(os.path.dirname(__file__), "..", "main.py")
API_SCRIPT = os.path.join(os.path.dirname(__file__), "examples", "api_backend.fj")
BASE = "http://127.0.0.1:5000"

def request(method, path, body=None):
    url = BASE + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if body is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())
    except urllib.error.URLError:
        return 0, {"error": "connection refused"}

def main():
    proc = subprocess.Popen(
        [sys.executable, FUJI_MAIN, API_SCRIPT],
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    time.sleep(4)

    if proc.poll() is not None:
        err = proc.stderr.read()
        sys.stderr.buffer.write(err)
        print("Server failed to start")
        return 1

    passed = 0
    failed = 0

    def check(name, actual, expected_status, check_key=None):
        nonlocal passed, failed
        status, body = actual
        ok = True
        if status != expected_status:
            print(f"  FAIL [{name}] status={status}, want {expected_status}")
            ok = False
        if check_key and check_key not in body:
            print(f"  FAIL [{name}] key '{check_key}' not in {body}")
            ok = False
        label = "OK" if ok else "FAIL"
        print(f"  {label:4s} [{name}]  -> {status} {body}")
        if ok:
            passed += 1
        else:
            failed += 1

    print("=== API tests with validation ===")
    print()

    # 1. GET /tasks (200, list)
    check("GET /tasks", request("GET", "/tasks"), 200)

    # 2. POST with a valid title (201)
    check("POST valid title", request("POST", "/tasks", {"title": "Study Fuji"}), 201, "title")

    # 3. POST without a title (400)
    check("POST without title", request("POST", "/tasks", {}), 400, "error")

    # 4. POST with an empty title (400)
    check("POST empty title", request("POST", "/tasks", {"title": ""}), 400, "error")

    # 5. POST with an invalid email (400)
    check("POST invalid email", request("POST", "/tasks", {"title": "x", "email": "invalid"}), 400, "error")

    # 6. POST with a valid email (201)
    check("POST valid email", request("POST", "/tasks", {"title": "Buy bread", "email": "user@example.com"}), 201, "email")

    # 7. POST with a numeric title (400 — not a string)
    check("POST number title", request("POST", "/tasks", {"title": 123}), 400, "error")

    # 8. GET /tasks after the inserts (200, 4 items)
    status, body = request("GET", "/tasks")
    check("GET final 4 items", (status, body), 200)
    if status == 200 and len(body) != 4:
        print(f"  FAIL [GET final] expected 4 items, got {len(body)}")
        failed += 1
    else:
        print(f"  OK   [GET final] 4 items confirmed")
        passed += 1

    # 9. GET /tasks/999 (404)
    check("GET id 999", request("GET", "/tasks/999"), 404, "error")

    # 10. POST valid email — checks the email in the answer
    status, body = request("POST", "/tasks", {"title": "Email task", "email": "a@b.com"})
    check("POST email no response", (status, body), 201, "email")
    if status == 201 and body.get("email") != "a@b.com":
        print(f"  FAIL [POST email] expected 'a@b.com', got {body.get('email')}")
        failed += 1

    proc.terminate()
    proc.wait(3)

    # Cleanup
    import signal
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    else:
        proc.send_signal(signal.SIGTERM)

    print()
    print(f"Result: {passed} passed, {failed} failed")
    return 0 if failed == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
