#!/usr/bin/env python3
"""
fuji/cli.py — CLI da linguagem Fuji
Uso: fuji <arquivo.fj>
     fuji --tokens <arquivo.fj>
     fuji --ast   <arquivo.fj>
     fuji --repl
     fuji --test  [<diretório>]
     fuji --version
"""

import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from fuji.lexer        import Lexer, LexerError
from fuji.parser       import Parser, ParseError
from fuji.interpreter  import Interpreter
from fuji.test_runner  import run_tests
from fuji              import __version__

BANNER = f"""
  FUJI v{__version__}
  ---
  A linguagem que entende fisica.
  Digite 'sair' para encerrar.
  ---
"""


def run_file(path: str, show_tokens: bool = False, show_ast: bool = False, check_types: bool = False):
    path_obj = Path(path)

    if not path_obj.exists():
        print(f"╔══ ERRO FUJI ════════════════════════════════════════════════════════════")
        print(f"║  Arquivo nao encontrado: '{path}'")
        print(f"╚════════════════════════════════════════════════════════════════════════")
        return False

    if path_obj.is_dir():
        print(f"╔══ ERRO FUJI ════════════════════════════════════════════════════════════")
        print(f"║  '{path}' é um diretório, não um arquivo.")
        print(f"╚════════════════════════════════════════════════════════════════════════")
        return False

    if path_obj.suffix != ".fj":
        print(f"╔══ AVISO FUJI ════════════════════════════════════════════════════════════")
        print(f"║  Arquivos Fuji devem ter extensão .fj")
        print(f"╚════════════════════════════════════════════════════════════════════════")

    try:
        source = path_obj.read_text(encoding="utf-8")
    except Exception as e:
        print(f"╔══ ERRO FUJI ════════════════════════════════════════════════════════════")
        print(f"║  Erro ao ler arquivo '{path}':")
        print(f"║  {type(e).__name__}: {e}")
        print(f"╚════════════════════════════════════════════════════════════════════════")
        return False

    run_source(source, show_tokens, show_ast, check_types=check_types, filename=path)


def run_source(source: str, show_tokens: bool = False,
               show_ast: bool = False, check_types: bool = False, filename: str = "<repl>"):
    try:
        lexer  = Lexer(source)
        tokens = lexer.tokenize()
    except LexerError as e:
        print(e)
        return False

    if show_tokens:
        print(f"\n── Tokens ({len(tokens)}) ────────────────────────────────────────────")
        for tok in tokens:
            print(f"  {tok}")
        return True

    try:
        parser  = Parser(tokens)
        program = parser.parse()
    except ParseError as e:
        print(e)
        return False

    if show_ast:
        print(f"\n── AST ───────────────────────────────────────────────────────────────────")
        _print_ast(program, indent=0)
        return True

    try:
        interp = Interpreter(check_types=check_types)
        interp.run(program)
    except RuntimeError as e:
        print(e)
        return False
    except Exception as e:
        print(f"\n╔══ ERRO INTERNO FUJI ════════════════════════════════════════════════════")
        print(f"║  {e}")
        print(f"╚════════════════════════════════════════════════════════════════════════")
        return False

    return True


def repl():
    print(BANNER)
    interp = Interpreter()
    buf    = []

    while True:
        try:
            prompt = "fuji\u203a " if not buf else "    \u203a "
            line   = input(prompt)
        except (EOFError, KeyboardInterrupt):
            print("\n\u5bcc\u58eb  At\u00e9 logo!")
            break

        if line.strip() in ("sair", "exit", "quit"):
            print("\u5bcc\u58eb  At\u00e9 logo!")
            break

        buf.append(line)
        source = "\n".join(buf)

        try:
            lexer  = Lexer(source)
            tokens = lexer.tokenize()
            parser = Parser(tokens)
            prog   = parser.parse()
            interp.run(prog)
            buf = []
        except LexerError as e:
            print(e); buf = []
        except ParseError as e:
            if "EOF" in str(e) or "}" in str(e):
                continue
            print(e); buf = []
        except RuntimeError as e:
            print(e); buf = []
        except Exception as e:
            print(f"\n\u2554\u2550\u2550 ERRO INTERNO FUJI \u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550")
            print(f"\u2551  {type(e).__name__}: {e}")
            print(f"\u2551  Dica: reporte este caso em https://github.com/NovaDev27/fuji/issues")
            print(f"\u255a\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550")
            buf = []


def _print_ast(node, indent: int):
    name = type(node).__name__
    pad  = "  " * indent
    print(f"{pad}{name}")
    if hasattr(node, "__dataclass_fields__"):
        for field in node.__dataclass_fields__:
            if field in ("line", "col"):
                continue
            val = getattr(node, field)
            if isinstance(val, list):
                if val:
                    print(f"{pad}  {field}:")
                    for item in val:
                        if hasattr(item, "__dataclass_fields__"):
                            _print_ast(item, indent + 2)
                        else:
                            print(f"{pad}    {item!r}")
            elif hasattr(val, "__dataclass_fields__"):
                print(f"{pad}  {field}:")
                _print_ast(val, indent + 2)
            else:
                if val is not None:
                    print(f"{pad}  {field}: {val!r}")


def main():
    args = sys.argv[1:]

    if "--version" in args:
        print(f"Fuji {__version__}")
        return

    if not args or "--repl" in args:
        repl()
        return

    if "--test" in args:
        directory = None
        rest = [a for a in args if a != "--test"]
        if rest and not rest[0].startswith("--"):
            directory = rest[0]
        success = run_tests(directory)
        sys.exit(0 if success else 1)

    show_tokens = "--tokens" in args
    show_ast    = "--ast"    in args
    check_types = "--check-types" in args
    files       = [a for a in args if not a.startswith("--")]

    if not files:
        print("Uso: fuji <arquivo.fj>")
        print("     fuji --repl")
        print("     fuji --tokens <arquivo.fj>")
        print("     fuji --ast    <arquivo.fj>")
        print("     fuji --check-types <arquivo.fj>")
        print("     fuji --test   [<diretório>]")
        print("     fuji --version")
        sys.exit(1)

    for path in files:
        try:
            run_file(path, show_tokens, show_ast, check_types)
        except Exception as e:
            print(f"\n╔══ ERRO INTERNO FUJI ════════════════════════════════════════════════════")
            print(f"║  {type(e).__name__}: {e}")
            print(f"║  Dica: reporte este caso em https://github.com/NovaDev27/fuji/issues")
            print(f"╚════════════════════════════════════════════════════════════════════════")


if __name__ == "__main__":
    main()
