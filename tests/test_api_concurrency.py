#!/usr/bin/env python3
"""
test_api_concurrency.py — Concurrency test of the Fuji API + SQLite.
Simulates many simultaneous HTTP requests (POST /items + GET /items) and
checks that the server handles them without corrupting data.
Scenarios:
  1. Concurrent writes — 50 simultaneous POST threads
  2. Reads during writes — GETs mixed with POSTs
  3. Integrity check — count, uniqueness, sequence
Needs: pip install flask (without it, these tests are skipped)
Usage: pytest tests/test_api_concurrency.py -v
"""
import subprocess
import sys
import os
import time
import json
import urllib.request
import urllib.error
import unittest
from importlib.util import find_spec
from concurrent.futures import ThreadPoolExecutor, as_completed

FUJI_MAIN = os.path.join(os.path.dirname(__file__), "..", "main.py")
API_SCRIPT = os.path.join(os.path.dirname(__file__), "examples", "api_concurrency.fj")
DB_PATH = os.path.join(os.path.dirname(__file__), "..", "test_concurrency.db")
BASE = "http://127.0.0.1:5001"
TIMEOUT = 10

# ── Helpers HTTP ─────────────────────────────────────────────────────────────

def req(method, path, body=None):
    url = BASE + path
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, method=method)
    if body is not None:
        r.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(r, timeout=TIMEOUT) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())
    except urllib.error.URLError:
        return 0, {"error": "connection refused"}


def post_item(name):
    """Tries to create an item. Returns (success: bool, id: int|None, error: str|None)."""
    status, body = req("POST", "/items", {"name": name})
    if status == 201:
        return True, body.get("id"), None
    return False, None, body.get("error", str(body))


# ── Fixture: servidor ────────────────────────────────────────────────────────

def start_server():
    """Starts the Fuji server in a separate process. Returns the process."""
    if find_spec("flask") is None:
        raise unittest.SkipTest("Flask is not installed (pip install flask)")
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    proc = subprocess.Popen(
        [sys.executable, FUJI_MAIN, API_SCRIPT],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    time.sleep(4)
    if proc.poll() is not None:
        raise RuntimeError("The Fuji server did not start")
    # Wait until it is ready
    for _ in range(10):
        status, _ = req("GET", "/items/count")
        if status == 200:
            break
        time.sleep(0.5)
    else:
        proc.terminate()
        raise RuntimeError("The server did not answer after the attempts")
    return proc


def stop_server(proc):
    """Stops the server and cleans the database."""
    proc.terminate()
    try:
        proc.wait(5)
    except subprocess.TimeoutExpired:
        proc.kill()
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                       capture_output=True)
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)


# ── Tests ────────────────────────────────────────────────────────────────────

def test_concurrent_writes():
    """50 POSTs at the same time — checks count, unique IDs and integrity."""
    proc = start_server()
    TOTAL = 50

    try:
        print(f"\n  Sending {TOTAL} POSTs at the same time ... ", end="", flush=True)
        start = time.perf_counter()

        successes = []
        failures = []
        with ThreadPoolExecutor(max_workers=TOTAL) as pool:
            futures = {
                pool.submit(post_item, f"Item-{i:04d}"): i for i in range(TOTAL)
            }
            for future in as_completed(futures):
                ok, item_id, error = future.result()
                if ok:
                    successes.append((futures[future], item_id))
                else:
                    failures.append((futures[future], error))

        elapsed = time.perf_counter() - start
        print(f"done in {elapsed:.2f}s")
        print(f"  Successes: {len(successes)} / Failures: {len(failures)}")

        # 1. Check the count in the database
        status, body = req("GET", "/items/count")
        assert status == 200, f"GET /items/count failed: {body}"
        db_total = body["total"]
        assert db_total == len(successes), (
            f"Count in the database ({db_total}) differs from successful POSTs "
            f"({len(successes)})"
        )
        print(f"  Count OK: {db_total} records")

        # 2. Check that IDs are unique
        ids = [sid for _, sid in successes]
        assert len(ids) == len(set(ids)), "Duplicate IDs found!"
        print(f"  Unique OK: {len(ids)} unique IDs")

        # 3. Check the sequence (IDs must be increasing)
        sorted_ids = sorted(ids)
        for i in range(1, len(sorted_ids)):
            assert sorted_ids[i] > sorted_ids[i - 1], (
                f"IDs out of order: {sorted_ids}"
            )
        print(f"  Sequence OK: IDs from {sorted_ids[0]} a {sorted_ids[-1]}")

        # 4. Check the data in the database
        status, rows = req("GET", "/items")
        assert status == 200
        # rows is a list of arrays [id, name, created_at]
        db_names = {r[0]: r[1] for r in rows}
        for idx, item_id in successes:
            expected_name = f"Item-{idx:04d}"
            assert item_id in db_names, f"Item {item_id} not found in the database"
            assert db_names[item_id] == expected_name, (
                f"Item {item_id}: expected '{expected_name}', "
                f"got '{db_names[item_id]}'"
            )
        print(f"  Integrity OK: {len(successes)} names checked")

        # 5. Failure report
        if failures:
            count_errors = {}
            for _, error in failures:
                count_errors[error] = count_errors.get(error, 0) + 1
            print(f"\n  ── Failures ({len(failures)}) ──")
            for error, count in sorted(count_errors.items(), key=lambda x: -x[1]):
                print(f"    {count:3d}x {error}")

        print(f"\n  >>> {len(successes)}/{TOTAL} concurrent operations OK")

    finally:
        stop_server(proc)


def test_reads_during_writes():
    """Concurrent GETs during POSTs — checks that reads are consistent."""
    proc = start_server()
    POSTS = 30
    READS = 20

    try:
        # Mix of concurrent POSTs + GETs
        print(f"\n  Running {POSTS} POSTs + {READS} GETs at the same time ... ",
              end="", flush=True)
        start = time.perf_counter()

        def read_all():
            status, body = req("GET", "/items")
            return status == 200, body

        successes = []
        with ThreadPoolExecutor(max_workers=POSTS + READS) as pool:
            futures = {}
            for i in range(POSTS):
                futures[pool.submit(post_item, f"Leitura-{i:04d}")] = f"POST-{i}"
            for i in range(READS):
                futures[pool.submit(read_all)] = f"GET-{i}"

            for future in as_completed(futures):
                label = futures[future]
                try:
                    result = future.result()
                    if label.startswith("POST"):
                        ok, item_id, error = result
                        if ok:
                            successes.append(item_id)
                except Exception as e:
                    print(f"\n  ERROR in {label}: {e}")

        elapsed = time.perf_counter() - start
        print(f"done in {elapsed:.2f}s")

        # Check the final count
        status, body = req("GET", "/items/count")
        assert status == 200
        assert body["total"] == len(successes), (
            f"Count {body['total']} != successes {len(successes)}"
        )
        print(f"  OK: {body['total']} records apos {POSTS} POSTs + {READS} GETs")

    finally:
        stop_server(proc)


def test_wal_mode():
    """SQLite WAL mode — success rate comparison."""
    proc = start_server()
    TOTAL = 30

    try:
        # Turn on WAL mode with a direct connection
        import sqlite3
        conn = sqlite3.connect(DB_PATH)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.close()

        print(f"\n  WAL mode: {TOTAL} POSTs at the same time ... ", end="", flush=True)
        start = time.perf_counter()

        successes = 0
        failures = 0
        with ThreadPoolExecutor(max_workers=TOTAL) as pool:
            futures = {
                pool.submit(post_item, f"WAL-Item-{i:04d}"): i
                for i in range(TOTAL)
            }
            for future in as_completed(futures):
                ok, _, _ = future.result()
                if ok:
                    successes += 1
                else:
                    failures += 1

        elapsed = time.perf_counter() - start
        rate = successes / TOTAL * 100
        print(f"done in {elapsed:.2f}s")
        print(f"  Success: {successes}/{TOTAL} ({rate:.0f}%)")
        print(f"  Failures:  {failures}")
        print(f"\n  >>> WAL mode: {rate:.0f}% success in concurrent writes")
        print(f"  (For comparison: the default journal mode usually has a lower rate)")

    finally:
        stop_server(proc)


if __name__ == "__main__":
    test_concurrent_writes()
    print()
    test_reads_during_writes()
    print()
    test_wal_mode()
