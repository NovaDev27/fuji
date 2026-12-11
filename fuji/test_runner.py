"""
fuji/test_runner.py — Runner de testes Fuji
Escaneia diretório com arquivos .fj, executa blocos "test" e imprime resumo.
"""

import sys, io
from pathlib import Path

from fuji.lexer import Lexer, LexerError
from fuji.parser import Parser, ParseError
from fuji.interpreter import Interpreter, FujiOutput
from fuji.ast import TestBlock

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "tests" / "examples"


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
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if directory is None:
        directory = EXAMPLES_DIR
    else:
        directory = Path(directory)

    if not directory.is_dir():
        print(f"\n╔══ ERRO FUJI ══════════════════════════════")
        print(f"║  Diretório não encontrado: '{directory}'")
        print(f"╚═══════════════════════════════════════════")
        return False

    files = sorted(f for f in directory.iterdir() if f.suffix == ".fj")

    total_suites = 0
    total_casos = 0
    total_falhas = 0

    for path in files:
        try:
            source = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            print(f"  ARQUIVO NAO ENCONTRADO: {path}")
            continue

        try:
            tokens = Lexer(source).tokenize()
            program = Parser(tokens).parse()
        except (LexerError, ParseError) as e:
            print(f"  ERRO DE PARSE em {path.name}:")
            print(e)
            total_falhas += 1   # arquivo que nem parseia conta como falha
            continue

        casos = _count_tests(program)
        if casos == 0:
            continue

        total_suites += 1
        total_casos += casos

        print(f"\n--- {path.name} {'-' * (35 - len(path.name))}")

        out = io.StringIO()
        interp = Interpreter(output=FujiOutput(file=out))
        try:
            interp.run(program)
        except Exception as e:
            print(f"  ERRO: {e}", file=sys.stderr)
            total_falhas += 1   # erro que derruba a suíte também conta

        sys.stdout.write(out.getvalue())

        falhas = sum(1 for r in interp.test_results if not r)
        total_falhas += falhas

    print(f"\n{total_suites} suites, {total_casos} casos, {total_falhas} falhas")
    return total_falhas == 0
