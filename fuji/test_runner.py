"""
fuji/test_runner.py — Runner de testes Fuji
Escaneia diretório com arquivos .fj, executa blocos "test" e imprime resumo.
"""

import sys, io
from pathlib import Path

from .idiomas import t as _t
from fuji.lexer import Lexer, LexerError
from fuji.parser import Parser, ParseError
from fuji.interpreter import Interpreter, FujiOutput
from fuji.ast import TestBlock
from fuji.fonte import ler_fonte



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
    """Roda os blocos `test` dos arquivos .fj da pasta (sem pasta: a atual).
    Devolve False se algum teste falhou ou se a pasta não tem teste nenhum."""
    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8", errors="replace")

    directory = Path(directory) if directory is not None else Path.cwd()

    if not directory.is_dir():
        print(_t("\n"
                 "╔══ ERRO FUJI ══════════════════════════════"))
        print(_t("║  Diretório não encontrado: '{0}'", directory))
        print(f"╚═══════════════════════════════════════════")
        return False

    files = sorted(f for f in directory.iterdir() if f.suffix == ".fj")

    total_suites = 0
    total_casos = 0
    total_falhas = 0

    for path in files:
        try:
            source = ler_fonte(path)
        except FileNotFoundError:
            print(_t("  ARQUIVO NAO ENCONTRADO: {0}", path))
            continue

        try:
            tokens = Lexer(source).tokenize()
            program = Parser(tokens).parse()
        except (LexerError, ParseError) as e:
            print(_t("  ERRO DE PARSE em {0}:", path.name))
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
        interp = Interpreter(output=FujiOutput(file=out), pasta=path.parent)
        try:
            interp.run(program)
        except Exception as e:
            print(_t("  ERRO: {0}", e), file=sys.stderr)
            total_falhas += 1   # erro que derruba a suíte também conta

        sys.stdout.write(out.getvalue())

        falhas = sum(1 for r in interp.test_results if not r)
        total_falhas += falhas

    if total_suites == 0 and total_falhas == 0:
        print(_t("\n"
                 "╔══ ERRO FUJI ══════════════════════════════"))
        print(_t("║  Nenhum teste encontrado em '{0}'.", directory))
        print(_t('║  Dica: escreva blocos test "nome" { ... } num arquivo .fj'))
        print(_t("║  e rode fuji --test <pasta-dos-testes>."))
        print(f"╚═══════════════════════════════════════════")
        return False

    print(_t("\n{0} suites, {1} casos, {2} falhas", total_suites, total_casos, total_falhas))
    return total_falhas == 0
