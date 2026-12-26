"""
fuji/test_runner.py: the test runner of Fuji
Goes through a folder of .fj files, runs the "test" blocks and prints a summary.
"""

import sys, io
from pathlib import Path

from fuji.lexer import Lexer, LexerError
from fuji.parser import Parser, ParseError
from fuji.interpreter import Interpreter, FujiOutput
from fuji.ast import TestBlock
from fuji.source import read_source



def _count_tests(node) -> int:
    count = 0
    if isinstance(node, TestBlock):
        count += 1
    if hasattr(node, "__dataclass_fields__"):
        for field in node.__dataclass_fields__:
            val = getattr(node, field)
            if isinstance(val, list):
                for item in val:
                    if hasattr(item, "__dataclass_fields__"):
                        count += _count_tests(item)
            elif hasattr(val, "__dataclass_fields__"):
                count += _count_tests(val)
    return count


def run_tests(directory: str | Path | None = None) -> bool:
    """Runs the `test` blocks of the .fj files in the folder (none given: the current one).
    Returns False if a test failed or if the folder has no tests at all."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    directory = Path(directory) if directory is not None else Path.cwd()

    if not directory.is_dir():
        print("\n╔══ FUJI ERROR ═════════════════════════════")
        print("║  Folder not found: '{0}'".format(directory))
        print(f"╚═══════════════════════════════════════════")
        return False

    files = sorted(f for f in directory.iterdir() if f.suffix == ".fj")

    total_suites = 0
    total_cases = 0
    total_failures = 0

    for path in files:
        try:
            source = read_source(path)
        except FileNotFoundError:
            print("  FILE NOT FOUND: {0}".format(path))
            continue

        try:
            tokens = Lexer(source).tokenize()
            program = Parser(tokens).parse()
        except (LexerError, ParseError) as e:
            print("  PARSE ERROR in {0}:".format(path.name))
            print(e)
            total_failures += 1   # a file that can't even be parsed counts as a failure
            continue

        cases = _count_tests(program)
        if cases == 0:
            continue

        total_suites += 1
        total_cases += cases

        print(f"\n--- {path.name} {'-' * (35 - len(path.name))}")

        out = io.StringIO()
        interp = Interpreter(output=FujiOutput(file=out), folder=path.parent)
        try:
            interp.run(program)
        except Exception as e:
            print("  ERROR: {0}".format(e), file=sys.stderr)
            total_failures += 1   # an error that brings the whole suite down counts too

        sys.stdout.write(out.getvalue())

        failures = sum(1 for r in interp.test_results if not r)
        total_failures += failures

    if total_suites == 0 and total_failures == 0:
        print("\n╔══ FUJI ERROR ═════════════════════════════")
        print("║  No tests found in '{0}'.".format(directory))
        print('║  Tip: write test "name" { ... } blocks in a .fj file')
        print("║  and run fuji --test <tests-folder>.")
        print(f"╚═══════════════════════════════════════════")
        return False

    print("\n" + ", ".join("{0} {1}{2}".format(n, word, "" if n == 1 else "s") for n, word in (
        (total_suites, "suite"), (total_cases, "case"), (total_failures, "failure"))))
    return total_failures == 0
