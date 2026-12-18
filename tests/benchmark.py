"""
tests/benchmark.py — Benchmarks de performance do interpretador Fuji

Uso:
    python tests/benchmark.py

Adicionar novo benchmark:
    1. Escreva o programa Fuji como string.
    2. Crie uma função `bench_<nome>(interp)` que executa o programa.
    3. Adicione à lista BENCHMARKS no final do arquivo.
"""

import sys, os, time, io

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer       import Lexer
from fuji.parser      import Parser
from fuji.interpreter import Interpreter, FujiOutput


def _parse(src: str) -> object:
    return Parser(Lexer(src).tokenize()).parse()


def _run_and_capture(interp: Interpreter, prog: object) -> str:
    out = io.StringIO()
    interp._output = FujiOutput(file=out)
    interp.run(prog)
    return out.getvalue().strip()


def _run_quiet(interp: Interpreter, prog: object):
    interp.run(prog)


# ── Benchmarks individuais ─────────────────────────────────────────────────


def bench_fib(interp: Interpreter) -> tuple[str, int]:
    """Fibonacci recursivo n=25 — 242.785 chamadas de função."""
    src = """
fn fib(n: int) -> int {
    if n <= 1 { return n }
    return fib(n - 1) + fib(n - 2)
}
print(fib(25))
"""
    prog = _parse(src)
    t0 = time.perf_counter()
    result = _run_and_capture(interp, prog)
    t1 = time.perf_counter()
    return result, int((t1 - t0) * 1_000_000)


def bench_for_sum(interp: Interpreter) -> tuple[str, int]:
    """Loop somando 0..99.999 — 100.000 iterações."""
    src = """
let total = 0
for i in range(100000) {
    total = total + i
}
print(total)
"""
    prog = _parse(src)
    t0 = time.perf_counter()
    result = _run_and_capture(interp, prog)
    t1 = time.perf_counter()
    return result, int((t1 - t0) * 1_000_000)


def bench_list_build(interp: Interpreter) -> tuple[str, int]:
    """Construir lista com 10.000 elementos e somá-la."""
    src = """
let l = []
for i in range(10000) {
    l.push(i * 2)
}
let total = 0
for v in l {
    total = total + v
}
print(total)
"""
    prog = _parse(src)
    t0 = time.perf_counter()
    result = _run_and_capture(interp, prog)
    t1 = time.perf_counter()
    return result, int((t1 - t0) * 1_000_000)


def bench_while_sum(interp: Interpreter) -> tuple[str, int]:
    """While somando 0..99.999 — 100.000 iterações."""
    src = """
let i = 0
let total = 0
while i < 100000 {
    total = total + i
    i = i + 1
}
print(total)
"""
    prog = _parse(src)
    t0 = time.perf_counter()
    result = _run_and_capture(interp, prog)
    t1 = time.perf_counter()
    return result, int((t1 - t0) * 1_000_000)


def bench_call_empty(interp: Interpreter) -> tuple[str, int]:
    """Chamada de função sem corpo — 100.000 chamadas."""
    src = """
fn nada() {}
let i = 0
while i < 100000 {
    nada()
    i = i + 1
}
print("ok")
"""
    prog = _parse(src)
    t0 = time.perf_counter()
    result = _run_and_capture(interp, prog)
    t1 = time.perf_counter()
    return result, int((t1 - t0) * 1_000_000)


def bench_bolha_len(interp: Interpreter) -> tuple[str, int]:
    """Bubble sort de 200 itens com len(l) no while — 20.000 chamadas de len."""
    src = """
let l = []
for q in range(200) { l.push((q * 7919) % 1000) }
let a = 0
while a < len(l) {
    let b = 0
    while b < len(l) - 1 - a {
        if l[b] > l[b + 1] {
            let tmp = l[b]
            l[b] = l[b + 1]
            l[b + 1] = tmp
        }
        b = b + 1
    }
    a = a + 1
}
print("{l[0]} {l[199]}")
"""
    prog = _parse(src)
    t0 = time.perf_counter()
    result = _run_and_capture(interp, prog)
    t1 = time.perf_counter()
    return result, int((t1 - t0) * 1_000_000)


def bench_mola_unidades(interp: Interpreter) -> tuple[str, int]:
    """Massa-mola com unidades (Euler) — 5.000 passos de 1 ms."""
    src = """
import fuji.unidades
let massa = 2 kg
let k = 50 N / (1 m)
let x = 0.1 m
let v = 0 m/s
let dt = 1 ms
let t = 0 s
while t < 5 s {
    let a = -k * x / massa
    v = v + a * dt
    x = x + v * dt
    t = t + dt
}
print(x)
"""
    prog = _parse(src)
    t0 = time.perf_counter()
    result = _run_and_capture(interp, prog)
    t1 = time.perf_counter()
    return result, int((t1 - t0) * 1_000_000)


# ── Lista de benchmarks ────────────────────────────────────────────────────

BENCHMARKS = [
    ("fib(25) recursivo",          bench_fib,         "75025"),
    ("for soma 0..99999",          bench_for_sum,     "4999950000"),
    ("while soma 0..99999",        bench_while_sum,   "4999950000"),
    ("lista 10000 push + soma",    bench_list_build,  "99990000"),
    ("100k chamadas fn vazia",     bench_call_empty,  "ok"),
    ("bolha 200 com len()",        bench_bolha_len,   "0 987"),
    ("mola com unidades 5000",     bench_mola_unidades, "0.0991537 m"),
]


# ── Runner principal ────────────────────────────────────────────────────────


def _median(arr: list[int]) -> int:
    n = len(arr)
    if n == 0:
        return 0
    s = sorted(arr)
    return s[n // 2]


def main():
    WARMUP = 3
    RUNS   = 10

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    print("╔══════════════════════════════════════════════════════╗")
    print("║        Benchmarks do Interpretador Fuji             ║")
    print("╚══════════════════════════════════════════════════════╝")
    print(f"\n  Warming up ({WARMUP}x cada) ...", end=" ", flush=True)
    for name, fn, expected in BENCHMARKS:
        for _ in range(WARMUP):
            fn(Interpreter())
    print(" OK\n")

    all_data: dict[str, list[int]] = {}
    for name, fn, expected in BENCHMARKS:
        times: list[int] = []
        last_result = None
        for _ in range(RUNS):
            result, us = fn(Interpreter())
            times.append(us)
            last_result = result

        med_us = _median(times)
        status = "✓" if last_result == expected else "✗"
        print(f"  {status} {name}")
        print(f"       resultado: {last_result}  (esperado: {expected})")
        print(f"       mediana  : {med_us/1000:.2f} ms  (min {min(times)/1000:.2f}  max {max(times)/1000:.2f})  [{RUNS} execuções]")
        print()

        all_data[name] = times

    # sumário compacto
    print("─" * 50)
    print(f"{'Benchmark':30s}  {'Mediana':>8s}  {'Mínimo':>8s}  {'Máximo':>8s}")
    print("─" * 50)
    for name, fn, expected in BENCHMARKS:
        times = all_data[name]
        med = _median(times) / 1000
        lo  = min(times) / 1000
        hi  = max(times) / 1000
        print(f"  {name:28s}  {med:8.2f}  {lo:8.2f}  {hi:8.2f}")


if __name__ == "__main__":
    main()
