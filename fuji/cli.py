#!/usr/bin/env python3
"""
fuji/cli.py: the command line of the Fuji language

    fuji <file.fj>
    fuji --tokens <file.fj>
    fuji --ast    <file.fj>
    fuji --check-types <file.fj>
    fuji --repl
    fuji --test   [<folder>]      (no folder: the current one)
    fuji examples [<folder>]      (copies the example programs; no folder: fuji-examples)
    fuji --version

Exits with code 1 when something goes wrong (a Fuji error or a failed test), so that
scripts and CI know about it.
"""

import sys
from pathlib import Path

# Always write in UTF-8, also when the output is redirected (pipe, file).
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

from fuji.ast          import FnDeclaration, Identifier
from fuji.lexer        import Lexer, LexerError
from fuji.parser       import Parser, ParseError
from fuji.interpreter  import Interpreter
from fuji.test_runner  import run_tests
from fuji.source       import read_source
from fuji              import __version__

BANNER = ("\n"
          "  FUJI v{0}\n"
          "  ---\n"
          "  A friendly language for your first programs.\n"
          "  Type 'exit' to leave.\n"
          "  ---\n").format(__version__)


def _missing_file_tip(path_obj: Path) -> list[str]:
    """What to tell people who run `fuji hello.fj` when the file is not there.

    The two most common stumbles for beginners: Notepad saved it as
    hello.fj.txt, or the terminal is in another folder.
    """
    with_txt = path_obj.with_name(path_obj.name + ".txt")
    if with_txt.is_file():
        rename = "ren" if sys.platform == "win32" else "mv"
        return [
            "Found '{0}': the editor added .txt to the end of the name.".format(with_txt.name),
            "Tip: rename it with  {0} {1} {2}".format(rename, with_txt.name, path_obj.name),
        ]
    folder = path_obj.resolve().parent
    try:
        others = sorted(p.name for p in folder.glob("*.fj"))[:5]
    except OSError:
        others = []
    if others:
        return [".fj files in this folder: {0}".format(', '.join(others))]
    return ["Tip: the terminal must be in the folder where the file is.",
            "      Go there with  cd folder-name  and run it again."]


def run_file(path: str, show_tokens: bool = False, show_ast: bool = False, check_types: bool = False):
    path_obj = Path(path)

    if not path_obj.exists():
        print("╔══ FUJI ERROR ═══════════════════════════════════════════════════════════")
        print("║  File not found: '{0}'".format(path))
        print("║  Looked in: {0}".format(path_obj.resolve().parent))
        for line in _missing_file_tip(path_obj):
            print(f"║  {line}")
        print(f"╚════════════════════════════════════════════════════════════════════════")
        return False

    if path_obj.is_dir():
        print("╔══ FUJI ERROR ═══════════════════════════════════════════════════════════")
        print("║  '{0}' is a folder, not a file.".format(path))
        print(f"╚════════════════════════════════════════════════════════════════════════")
        return False

    if path_obj.suffix != ".fj":
        print("╔══ FUJI WARNING ══════════════════════════════════════════════════════════")
        print("║  Fuji files must end in .fj")
        print(f"╚════════════════════════════════════════════════════════════════════════")

    try:
        source = read_source(path_obj)
    except Exception as e:
        print("╔══ FUJI ERROR ═══════════════════════════════════════════════════════════")
        print("║  Error reading the file '{0}':".format(path))
        print(f"║  {type(e).__name__}: {e}")
        print(f"╚════════════════════════════════════════════════════════════════════════")
        return False

    return run_source(source, show_tokens, show_ast, check_types=check_types, filename=path)


def _uses_name(node, name: str) -> bool:
    """Does the name show up anywhere in this piece of the program?"""
    if isinstance(node, (list, tuple)):
        return any(_uses_name(x, name) for x in node)
    if isinstance(node, Identifier) and node.name == name:
        return True
    return hasattr(node, "__dataclass_fields__") and _uses_name(list(vars(node).values()), name)


def _warn_forgotten_main(program) -> None:
    """`fn main()` that nobody calls: the program ends in silence, and people who come
    from another language think Fuji is broken. Goes to stderr: it is not program output."""
    main_fn = next((d for d in program.body if isinstance(d, FnDeclaration) and d.name == "main"), None)
    if main_fn is None or main_fn.decorators:
        return
    if _uses_name([s for s in program.body if s is not main_fn], "main"):
        return
    call = f"main({', '.join(p.name for p in main_fn.params)})"
    if main_fn.is_async:
        call = "await " + call
    print(("\n"
           "╔══ FUJI WARNING ═════════════════════════════\n"
           "║  The function main was created, but nobody called it: none of it ran.\n"
           "║  Tip: in Fuji it does not run by itself. Write on the last line:  {0}\n"
           "║  Line {1}\n"
           "╚═══════════════════════════════════════════").format(call, main_fn.line), file=sys.stderr)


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
        interp = Interpreter(check_types=check_types, folder=None if filename == "<repl>" else Path(filename).parent)
        interp.run(program)
        sys.stdout.flush()
        _warn_forgotten_main(program)
    except RuntimeError as e:
        print(e)
        return False
    except Exception as e:
        print("\n╔══ FUJI INTERNAL ERROR ══════════════════════════════════════════════════")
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
            print("\n富士  See you soon!")
            break

        if line.strip() in ("exit", "quit"):
            print("富士  See you soon!")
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
            if "the end of the file" in str(e):    # block or parenthesis still open
                continue
            print(e); buf = []
        except RuntimeError as e:
            print(e); buf = []
        except Exception as e:
            print("\n╔══ FUJI INTERNAL ERROR ═════════════════════")
            print(f"\u2551  {type(e).__name__}: {e}")
            print("║  Tip: please report this at https://github.com/NovaDev27/fuji/issues")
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


_OPTIONS = ("--version", "--help", "--repl", "--test", "--tokens", "--ast", "--check-types")


def _usage(file=None):
    print("Usage: fuji <file.fj>", file=file)
    print("       fuji --repl", file=file)
    print("       fuji --tokens <file.fj>", file=file)
    print("       fuji --ast    <file.fj>", file=file)
    print("       fuji --check-types <file.fj>", file=file)
    print("       fuji --test   [<folder>]      (no folder: the current one)", file=file)
    print("       fuji examples [<folder>]      (copies the example programs)", file=file)
    print("       fuji --version", file=file)


def main():
    args = sys.argv[1:]

    if "--help" in args or "-h" in args:
        _usage()
        return
    for a in args:
        if a.startswith("-") and a not in _OPTIONS:
            print("Unknown option: {0}".format(a), file=sys.stderr)
            _usage(sys.stderr)
            sys.exit(1)

    if "--version" in args:
        print(f"Fuji {__version__}")
        return

    if not args or "--repl" in args:
        repl()
        return

    if args[0] == "examples":
        from fuji.examples import copy_examples
        extra = [a for a in args[1:] if not a.startswith("--")]
        sys.exit(0 if copy_examples(extra[0] if extra else None) else 1)

    if "--test" in args:
        rest = [a for a in args if a != "--test"]
        directory = rest[0] if rest and not rest[0].startswith("--") else "."
        success = run_tests(directory)
        sys.exit(0 if success else 1)

    show_tokens = "--tokens" in args
    show_ast    = "--ast"    in args
    check_types = "--check-types" in args
    files       = [a for a in args if not a.startswith("--")]

    if not files:
        _usage()
        sys.exit(1)

    all_good = True
    for path in files:
        try:
            if run_file(path, show_tokens, show_ast, check_types) is False:
                all_good = False
        except Exception as e:
            all_good = False
            print("\n╔══ FUJI INTERNAL ERROR ══════════════════════════════════════════════════")
            print(f"║  {type(e).__name__}: {e}")
            print("║  Tip: please report this at https://github.com/NovaDev27/fuji/issues")
            print(f"╚════════════════════════════════════════════════════════════════════════")
    if not all_good:
        sys.exit(1)


if __name__ == "__main__":
    main()
