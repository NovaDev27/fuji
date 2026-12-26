"""
fuji/stdlib/db.py: databases with Result
Wraps sqlite3 and psycopg2 in Ok/Err so that no raw Python exception shows up.
"""
import functools as _functools
import sqlite3 as _sqlite3
import queue as _queue
from fuji.bridges.python_bridge import py_to_fuji
from fuji.interpreter import FujiOk, FujiErr, NULL


def _ok(value):
    return FujiOk(py_to_fuji(value))      # .value does not convert: None becomes null here

def _err(msg):
    return FujiErr(msg)


def _opens_first(open_name, arg):
    """For people who forget the ?: the value is still inside the Ok (or never came: Err)."""
    def decorate(fn):
        @_functools.wraps(fn)
        def checked(first, *rest, **named):
            if isinstance(first, (FujiOk, FujiErr)):
                return _err(f"{fn.__name__}: open the result first, with ? at the end: "
                            f"let {arg} = db.{open_name}(...)?")
            return fn(first, *rest, **named)
        return checked
    return decorate


# ── sqlite ──────────────────────────────────────────────────────────────────

def sqlite_connect(database: str, check_same_thread: bool = True) -> object:
    try:
        conn = _sqlite3.connect(database, check_same_thread=check_same_thread)
        return _ok(conn)
    except Exception as e:
        return _err(f"sqlite_connect: {e}")


@_opens_first("sqlite_connect", "conn")
def sqlite_close(conn) -> object:
    try:
        conn.close()
        return _ok(NULL)
    except Exception as e:
        return _err(f"sqlite_close: {e}")


@_opens_first("sqlite_connect", "conn")
def sqlite_execute(conn, sql: str, params: tuple | None = None) -> object:
    try:
        cursor = conn.cursor()
        if params is None:
            cursor.execute(sql)
        else:
            cursor.execute(sql, params)
        return _ok(cursor)
    except Exception as e:
        return _err(f"sqlite_execute: {e}")


@_opens_first("sqlite_execute", "cursor")
def sqlite_fetchone(cursor) -> object:
    try:
        row = cursor.fetchone()
        return _ok(row)
    except Exception as e:
        return _err(f"sqlite_fetchone: {e}")


@_opens_first("sqlite_execute", "cursor")
def sqlite_fetchall(cursor) -> object:
    try:
        rows = cursor.fetchall()
        return _ok(rows)
    except Exception as e:
        return _err(f"sqlite_fetchall: {e}")


@_opens_first("sqlite_connect", "conn")
def sqlite_commit(conn) -> object:
    try:
        conn.commit()
        return _ok(NULL)
    except Exception as e:
        return _err(f"sqlite_commit: {e}")


@_opens_first("sqlite_connect", "conn")
def sqlite_rollback(conn) -> object:
    try:
        conn.rollback()
        return _ok(NULL)
    except Exception as e:
        return _err(f"sqlite_rollback: {e}")


# ── psycopg2 ─────────────────────────────────────────────────────────────────

def pg_connect(dsn: str) -> object:
    try:
        import psycopg2 as _pg
        conn = _pg.connect(dsn)
        return _ok(conn)
    except Exception as e:
        return _err(f"pg_connect: {e}")


@_opens_first("pg_connect", "conn")
def pg_close(conn) -> object:
    try:
        conn.close()
        return _ok(NULL)
    except Exception as e:
        return _err(f"pg_close: {e}")


@_opens_first("pg_connect", "conn")
def pg_execute(conn, sql: str, params: tuple | None = None) -> object:
    try:
        cursor = conn.cursor()
        if params is None:
            cursor.execute(sql)
        else:
            cursor.execute(sql, params)
        return _ok(cursor)
    except Exception as e:
        return _err(f"pg_execute: {e}")


@_opens_first("pg_execute", "cursor")
def pg_fetchone(cursor) -> object:
    try:
        row = cursor.fetchone()
        return _ok(row)
    except Exception as e:
        return _err(f"pg_fetchone: {e}")


@_opens_first("pg_execute", "cursor")
def pg_fetchall(cursor) -> object:
    try:
        rows = cursor.fetchall()
        return _ok(rows)
    except Exception as e:
        return _err(f"pg_fetchall: {e}")


@_opens_first("pg_connect", "conn")
def pg_commit(conn) -> object:
    try:
        conn.commit()
        return _ok(NULL)
    except Exception as e:
        return _err(f"pg_commit: {e}")


@_opens_first("pg_connect", "conn")
def pg_rollback(conn) -> object:
    try:
        conn.rollback()
        return _ok(NULL)
    except Exception as e:
        return _err(f"pg_rollback: {e}")


# ── SQLite connection pool ──────────────────────────────────────────────────

_SQLITE_POOLS: dict[int, _queue.Queue] = {}
_POOL_CONFIGS: dict[int, dict] = {}
_NEXT_POOL_ID: int = 0


def sqlite_pool_init(max_size: int, database: str,
                     check_same_thread: bool = True) -> object:
    global _NEXT_POOL_ID
    pool_id = _NEXT_POOL_ID
    _NEXT_POOL_ID += 1
    try:
        q = _queue.Queue(maxsize=max_size)
        for _ in range(max_size):
            conn = _sqlite3.connect(database,
                                    check_same_thread=check_same_thread)
            conn.execute("PRAGMA busy_timeout = 5000")
            q.put(conn)
        _SQLITE_POOLS[pool_id] = q
        _POOL_CONFIGS[pool_id] = {
            "database": database,
            "check_same_thread": check_same_thread,
        }
        return _ok(pool_id)
    except Exception as e:
        return _err(f"sqlite_pool_init: {e}")


def sqlite_pool_acquire(pool_id: int, timeout: float = 30.0) -> object:
    try:
        q = _SQLITE_POOLS.get(pool_id)
        if q is None:
            return _err("sqlite_pool_acquire: pool not found")
        conn = q.get(timeout=timeout)
        return _ok(conn)
    except Exception as e:
        return _err(f"sqlite_pool_acquire: {e}")


def sqlite_pool_release(pool_id: int, conn) -> object:
    try:
        q = _SQLITE_POOLS.get(pool_id)
        if q is None:
            return _err("sqlite_pool_release: pool not found")
        q.put(conn)
        return _ok(NULL)
    except Exception as e:
        return _err(f"sqlite_pool_release: {e}")


def sqlite_pool_close(pool_id: int) -> object:
    try:
        q = _SQLITE_POOLS.pop(pool_id, None)
        if q is None:
            return _err("sqlite_pool_close: pool not found")
        while not q.empty():
            conn = q.get_nowait()
            conn.close()
        _POOL_CONFIGS.pop(pool_id, None)
        return _ok(NULL)
    except Exception as e:
        return _err(f"sqlite_pool_close: {e}")


MODULE = {
    "sqlite_connect":  sqlite_connect,
    "sqlite_close":    sqlite_close,
    "sqlite_execute":  sqlite_execute,
    "sqlite_fetchone": sqlite_fetchone,
    "sqlite_fetchall": sqlite_fetchall,
    "sqlite_commit":   sqlite_commit,
    "sqlite_rollback":     sqlite_rollback,
    "sqlite_pool_init":    sqlite_pool_init,
    "sqlite_pool_acquire": sqlite_pool_acquire,
    "sqlite_pool_release": sqlite_pool_release,
    "sqlite_pool_close":   sqlite_pool_close,
    "pg_connect":          pg_connect,
    "pg_close":         pg_close,
    "pg_execute":       pg_execute,
    "pg_fetchone":      pg_fetchone,
    "pg_fetchall":      pg_fetchall,
    "pg_commit":        pg_commit,
    "pg_rollback":      pg_rollback,
}
