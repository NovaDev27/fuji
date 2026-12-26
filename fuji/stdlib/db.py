"""
fuji/stdlib/db.py — Acesso a banco de dados Fuji com Result<T,E>
Envolve chamadas sqlite3 e psycopg2 em Ok/Err para evitar exceções Python cruas.
"""
import sqlite3 as _sqlite3
import queue as _queue
from ..idiomas import t as _t
from fuji.bridges.python_bridge import py_to_fuji
from fuji.interpreter import FujiOk, FujiErr, NULL


def _ok(value):
    return FujiOk(py_to_fuji(value))      # .valor não converte: None vira null aqui

def _err(msg):
    return FujiErr(msg)


# ── sqlite ──────────────────────────────────────────────────────────────────

def sqlite_connect(database: str, check_same_thread: bool = True) -> object:
    try:
        conn = _sqlite3.connect(database, check_same_thread=check_same_thread)
        return _ok(conn)
    except Exception as e:
        return _err(f"sqlite_connect: {e}")


def sqlite_close(conn) -> object:
    try:
        conn.close()
        return _ok(NULL)
    except Exception as e:
        return _err(f"sqlite_close: {e}")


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


def sqlite_fetchone(cursor) -> object:
    try:
        row = cursor.fetchone()
        return _ok(row)
    except Exception as e:
        return _err(f"sqlite_fetchone: {e}")


def sqlite_fetchall(cursor) -> object:
    try:
        rows = cursor.fetchall()
        return _ok(rows)
    except Exception as e:
        return _err(f"sqlite_fetchall: {e}")


def sqlite_commit(conn) -> object:
    try:
        conn.commit()
        return _ok(NULL)
    except Exception as e:
        return _err(f"sqlite_commit: {e}")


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


def pg_close(conn) -> object:
    try:
        conn.close()
        return _ok(NULL)
    except Exception as e:
        return _err(f"pg_close: {e}")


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


def pg_fetchone(cursor) -> object:
    try:
        row = cursor.fetchone()
        return _ok(row)
    except Exception as e:
        return _err(f"pg_fetchone: {e}")


def pg_fetchall(cursor) -> object:
    try:
        rows = cursor.fetchall()
        return _ok(rows)
    except Exception as e:
        return _err(f"pg_fetchall: {e}")


def pg_commit(conn) -> object:
    try:
        conn.commit()
        return _ok(NULL)
    except Exception as e:
        return _err(f"pg_commit: {e}")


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
            return _err(_t("sqlite_pool_acquire: pool nao encontrado"))
        conn = q.get(timeout=timeout)
        return _ok(conn)
    except Exception as e:
        return _err(f"sqlite_pool_acquire: {e}")


def sqlite_pool_release(pool_id: int, conn) -> object:
    try:
        q = _SQLITE_POOLS.get(pool_id)
        if q is None:
            return _err(_t("sqlite_pool_release: pool nao encontrado"))
        q.put(conn)
        return _ok(NULL)
    except Exception as e:
        return _err(f"sqlite_pool_release: {e}")


def sqlite_pool_close(pool_id: int) -> object:
    try:
        q = _SQLITE_POOLS.pop(pool_id, None)
        if q is None:
            return _err(_t("sqlite_pool_close: pool nao encontrado"))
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
