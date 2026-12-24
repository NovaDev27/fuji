#!/usr/bin/env python3
"""
test_concorrencia_api.py — Teste de concorrencia na API Fuji + SQLite.

Simula multiplas requisicoes HTTP simultaneas (POST /itens + GET /itens)
verificando que o servidor processa requisicoes concorrentes sem corromper dados.

Cenarios:
  1. Escrita concorrente — 50 threads POST simultaneas
  2. Leitura durante escrita — GETs intercalados com POSTs
  3. Verificacao de integridade — contagem, unicidade, sequencia

Requer: pip install flask (sem ele, estes testes são pulados)
Uso: pytest tests/test_concorrencia_api.py -v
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
API_SCRIPT = os.path.join(os.path.dirname(__file__), "examples", "api_concorrencia.fj")
DB_PATH = os.path.join(os.path.dirname(__file__), "..", "test_concorrencia.db")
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
        return 0, {"erro": "connection refused"}


def post_item(nome):
    """Tenta criar um item. Retorna (sucesso: bool, id: int|None, erro: str|None)."""
    status, body = req("POST", "/itens", {"nome": nome})
    if status == 201:
        return True, body.get("id"), None
    return False, None, body.get("erro", str(body))


# ── Fixture: servidor ────────────────────────────────────────────────────────

def start_server():
    """Inicia servidor Fuji em processo separado. Retorna o processo."""
    if find_spec("flask") is None:
        raise unittest.SkipTest("Flask não instalado (pip install flask)")
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    proc = subprocess.Popen(
        [sys.executable, FUJI_MAIN, API_SCRIPT],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    time.sleep(4)
    if proc.poll() is not None:
        raise RuntimeError("Servidor Fuji nao iniciou")
    # Aguarda ready
    for _ in range(10):
        status, _ = req("GET", "/itens/contagem")
        if status == 200:
            break
        time.sleep(0.5)
    else:
        proc.terminate()
        raise RuntimeError("Servidor nao respondeu apos tentativas")
    return proc


def stop_server(proc):
    """Finaliza o servidor e limpa o banco."""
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


# ── Testes ───────────────────────────────────────────────────────────────────

def test_escrita_concorrente():
    """50 POSTs simultaneos — verifica contagem, unicidade e integridade."""
    proc = start_server()
    TOTAL = 50

    try:
        print(f"\n  Enviando {TOTAL} POSTs simultaneos ... ", end="", flush=True)
        start = time.perf_counter()

        sucessos = []
        falhas = []
        with ThreadPoolExecutor(max_workers=TOTAL) as pool:
            futures = {
                pool.submit(post_item, f"Item-{i:04d}"): i for i in range(TOTAL)
            }
            for future in as_completed(futures):
                ok, item_id, erro = future.result()
                if ok:
                    sucessos.append((futures[future], item_id))
                else:
                    falhas.append((futures[future], erro))

        elapsed = time.perf_counter() - start
        print(f"concluido em {elapsed:.2f}s")
        print(f"  Sucessos: {len(sucessos)} / Falhas: {len(falhas)}")

        # 1. Verifica contagem no banco
        status, body = req("GET", "/itens/contagem")
        assert status == 200, f"GET /itens/contagem falhou: {body}"
        total_bd = body["total"]
        assert total_bd == len(sucessos), (
            f"Contagem no banco ({total_bd}) difere de POSTs bem-sucedidos "
            f"({len(sucessos)})"
        )
        print(f"  Contagem OK: {total_bd} registros")

        # 2. Verifica unicidade de IDs
        ids = [sid for _, sid in sucessos]
        assert len(ids) == len(set(ids)), "IDs duplicados encontrados!"
        print(f"  Unicidade OK: {len(ids)} IDs unicos")

        # 3. Verifica sequencia monotona (IDs devem ser crescentes)
        ids_ordenados = sorted(ids)
        for i in range(1, len(ids_ordenados)):
            assert ids_ordenados[i] > ids_ordenados[i - 1], (
                f"IDs fora de ordem: {ids_ordenados}"
            )
        print(f"  Sequencia OK: IDs de {ids_ordenados[0]} a {ids_ordenados[-1]}")

        # 4. Verifica dados no banco
        status, rows = req("GET", "/itens")
        assert status == 200
        # rows eh uma lista de arrays [id, nome, criado_em]
        nomes_bd = {r[0]: r[1] for r in rows}
        for idx, item_id in sucessos:
            nome_esperado = f"Item-{idx:04d}"
            assert item_id in nomes_bd, f"Item {item_id} nao encontrado no banco"
            assert nomes_bd[item_id] == nome_esperado, (
                f"Item {item_id}: esperado '{nome_esperado}', "
                f"obteve '{nomes_bd[item_id]}'"
            )
        print(f"  Integridade OK: {len(sucessos)} nomes conferidos")

        # 5. Relatorio de falhas
        if falhas:
            erros_contagem = {}
            for _, erro in falhas:
                erros_contagem[erro] = erros_contagem.get(erro, 0) + 1
            print(f"\n  ── Falhas ({len(falhas)}) ──")
            for erro, qtd in sorted(erros_contagem.items(), key=lambda x: -x[1]):
                print(f"    {qtd:3d}x {erro}")

        print(f"\n  >>> {len(sucessos)}/{TOTAL} operacoes concorrentes OK")

    finally:
        stop_server(proc)


def test_leitura_durante_escrita():
    """GETs concorrentes durante POSTs — verifica consistencia das leituras."""
    proc = start_server()
    POSTS = 30
    READS = 20

    try:
        # Mix de POSTs + GETs concorrentes
        print(f"\n  Executando {POSTS} POSTs + {READS} GETs simultaneos ... ",
              end="", flush=True)
        start = time.perf_counter()

        def read_all():
            status, body = req("GET", "/itens")
            return status == 200, body

        sucessos = []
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
                        ok, item_id, erro = result
                        if ok:
                            sucessos.append(item_id)
                except Exception as e:
                    print(f"\n  ERRO em {label}: {e}")

        elapsed = time.perf_counter() - start
        print(f"concluido em {elapsed:.2f}s")

        # Verifica contagem final
        status, body = req("GET", "/itens/contagem")
        assert status == 200
        assert body["total"] == len(sucessos), (
            f"Contagem {body['total']} != sucessos {len(sucessos)}"
        )
        print(f"  OK: {body['total']} registros apos {POSTS} POSTs + {READS} GETs")

    finally:
        stop_server(proc)


def test_wal_mode():
    """SQLite WAL mode — comparacao de taxa de sucesso."""
    proc = start_server()
    TOTAL = 30

    try:
        # Ativa WAL mode via conexao direta
        import sqlite3
        conn = sqlite3.connect(DB_PATH)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.close()

        print(f"\n  WAL mode: {TOTAL} POSTs simultaneos ... ", end="", flush=True)
        start = time.perf_counter()

        sucessos = 0
        falhas = 0
        with ThreadPoolExecutor(max_workers=TOTAL) as pool:
            futures = {
                pool.submit(post_item, f"WAL-Item-{i:04d}"): i
                for i in range(TOTAL)
            }
            for future in as_completed(futures):
                ok, _, _ = future.result()
                if ok:
                    sucessos += 1
                else:
                    falhas += 1

        elapsed = time.perf_counter() - start
        taxa = sucessos / TOTAL * 100
        print(f"concluido em {elapsed:.2f}s")
        print(f"  Sucesso: {sucessos}/{TOTAL} ({taxa:.0f}%)")
        print(f"  Falhas:  {falhas}")
        print(f"\n  >>> WAL mode: {taxa:.0f}% de sucesso em escrita concorrente")
        print(f"  (Comparacao: modo journal default geralmente tem taxa menor)")

    finally:
        stop_server(proc)


if __name__ == "__main__":
    test_escrita_concorrente()
    print()
    test_leitura_durante_escrita()
    print()
    test_wal_mode()
