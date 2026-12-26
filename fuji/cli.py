#!/usr/bin/env python3
"""
fuji/cli.py — CLI da linguagem Fuji
Uso: fuji <arquivo.fj>
     fuji --tokens <arquivo.fj>
     fuji --ast   <arquivo.fj>
     fuji --repl
     fuji --test  [<diretório>]     (sem diretório: a pasta atual)
     fuji exemplos [<pasta>]        (copia as trilhas; sem pasta: fuji-exemplos)
     fuji examples [<pasta>]        (copia os programas em inglês)
     fuji --lang pt <arquivo.fj>    (mensagens em português; o padrão é inglês)
     fuji --version

Sai com código 1 quando dá erro (ERRO FUJI ou teste que falhou), pra script e
CI saberem que não deu certo.
"""

import sys
from pathlib import Path

# Saída sempre em UTF-8, também com a saída redirecionada (pipe, arquivo).
for _fluxo in (sys.stdout, sys.stderr):
    if hasattr(_fluxo, "reconfigure"):
        _fluxo.reconfigure(encoding="utf-8", errors="replace")

from .idiomas import IDIOMAS, t as _t
from fuji.ast          import FnDeclaration, Identifier
from fuji.lexer        import Lexer, LexerError
from fuji.parser       import Parser, ParseError
from fuji.interpreter  import Interpreter
from fuji.test_runner  import run_tests
from fuji.fonte        import ler_fonte
from fuji              import __version__

BANNER = _t("\n"
            "  FUJI v{0}\n"
            "  ---\n"
            "  A linguagem que entende fisica.\n"
            "  Digite 'sair' para encerrar.\n"
            "  ---\n", __version__)


def _dica_arquivo_sumido(path_obj: Path) -> list[str]:
    """O que dizer a quem roda `fuji ola.fj` e o arquivo não está ali.

    Os dois tropeços mais comuns de quem começa: o Bloco de Notas salvou como
    ola.fj.txt, ou o terminal está em outra pasta.
    """
    com_txt = path_obj.with_name(path_obj.name + ".txt")
    if com_txt.is_file():
        renomear = "ren" if sys.platform == "win32" else "mv"
        return [
            _t("Achei '{0}': o editor colocou .txt no fim do nome.", com_txt.name),
            _t("Dica: renomeie com  {0} {1} {2}", renomear, com_txt.name, path_obj.name),
        ]
    pasta = path_obj.resolve().parent
    try:
        outros = sorted(p.name for p in pasta.glob("*.fj"))[:5]
    except OSError:
        outros = []
    if outros:
        return [_t("Arquivos .fj nesta pasta: {0}", ', '.join(outros))]
    return [_t("Dica: o terminal precisa estar na pasta do arquivo."),
            _t("      Entre nela com  cd nome-da-pasta  e rode de novo.")]


def run_file(path: str, show_tokens: bool = False, show_ast: bool = False, check_types: bool = False):
    path_obj = Path(path)

    if not path_obj.exists():
        print(_t("╔══ ERRO FUJI ════════════════════════════════════════════════════════════"))
        print(_t("║  Arquivo não encontrado: '{0}'", path))
        print(_t("║  Procurei em: {0}", path_obj.resolve().parent))
        for linha in _dica_arquivo_sumido(path_obj):
            print(f"║  {linha}")
        print(f"╚════════════════════════════════════════════════════════════════════════")
        return False

    if path_obj.is_dir():
        print(_t("╔══ ERRO FUJI ════════════════════════════════════════════════════════════"))
        print(_t("║  '{0}' é um diretório, não um arquivo.", path))
        print(f"╚════════════════════════════════════════════════════════════════════════")
        return False

    if path_obj.suffix != ".fj":
        print(_t("╔══ AVISO FUJI ════════════════════════════════════════════════════════════"))
        print(_t("║  Arquivos Fuji devem ter extensão .fj"))
        print(f"╚════════════════════════════════════════════════════════════════════════")

    try:
        source = ler_fonte(path_obj)
    except Exception as e:
        print(_t("╔══ ERRO FUJI ════════════════════════════════════════════════════════════"))
        print(_t("║  Erro ao ler arquivo '{0}':", path))
        print(f"║  {type(e).__name__}: {e}")
        print(f"╚════════════════════════════════════════════════════════════════════════")
        return False

    return run_source(source, show_tokens, show_ast, check_types=check_types, filename=path)


def _usa_o_nome(no, nome: str) -> bool:
    """O nome aparece em algum lugar deste pedaço do programa?"""
    if isinstance(no, (list, tuple)):
        return any(_usa_o_nome(x, nome) for x in no)
    if isinstance(no, Identifier) and no.name == nome:
        return True
    return hasattr(no, "__dataclass_fields__") and _usa_o_nome(list(vars(no).values()), nome)


def _avisar_main_esquecida(program) -> None:
    """`fn main()` que ninguém chama: o programa termina calado, e quem vem de
    outra linguagem acha que a Fuji quebrou. Vai pro stderr: não é saída do programa."""
    principal = next((d for d in program.body if isinstance(d, FnDeclaration) and d.name == "main"), None)
    if principal is None or principal.decorators:
        return
    if _usa_o_nome([s for s in program.body if s is not principal], "main"):
        return
    chamada = f"main({', '.join(p.name for p in principal.params)})"
    if principal.is_async:
        chamada = "await " + chamada
    print(_t("\n"
             "╔══ AVISO FUJI ═══════════════════════════════\n"
             "║  A função main foi criada, mas ninguém chamou: nada dela rodou.\n"
             "║  Dica: na Fuji ela não roda sozinha. Escreva na última linha:  {0}\n"
             "║  Linha {1}\n"
             "╚═══════════════════════════════════════════", chamada, principal.line), file=sys.stderr)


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
        interp = Interpreter(check_types=check_types, pasta=None if filename == "<repl>" else Path(filename).parent)
        interp.run(program)
        sys.stdout.flush()
        _avisar_main_esquecida(program)
    except RuntimeError as e:
        print(e)
        return False
    except Exception as e:
        print(_t("\n"
                 "╔══ ERRO INTERNO FUJI ════════════════════════════════════════════════════"))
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
            print(_t("\n富士  Até logo!"))
            break

        if line.strip() in ("sair", "exit", "quit"):
            print(_t("富士  Até logo!"))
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
            if _t("o fim do arquivo") in str(e):    # bloco ou parêntese ainda aberto
                continue
            print(e); buf = []
        except RuntimeError as e:
            print(e); buf = []
        except Exception as e:
            print(_t("\n"
                     "╔══ ERRO INTERNO FUJI ═══════════════════════"))
            print(f"\u2551  {type(e).__name__}: {e}")
            print(_t("║  Dica: reporte este caso em https://github.com/NovaDev27/fuji/issues"))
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

    if args and args[0] == "--lang":              # o idioma já foi escolhido em fuji/idiomas
        if len(args) < 2 or args[1].lower()[:2] not in IDIOMAS:
            print(_t("Os idiomas são: en, pt. Exemplo: fuji --lang pt programa.fj"))
            sys.exit(1)
        args = args[2:]

    if "--version" in args:
        print(f"Fuji {__version__}")
        return

    if not args or "--repl" in args:
        repl()
        return

    if args[0] in ("examples", "exemplos"):
        from fuji.exemplos import copiar_exemplos
        resto = [a for a in args[1:] if not a.startswith("--")]
        sys.exit(0 if copiar_exemplos(resto[0] if resto else None, em_ingles=args[0] == "examples") else 1)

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
        print(_t("Uso: fuji <arquivo.fj>"))
        print("     fuji --repl")
        print(_t("     fuji --tokens <arquivo.fj>"))
        print(_t("     fuji --ast    <arquivo.fj>"))
        print(_t("     fuji --check-types <arquivo.fj>"))
        print(_t("     fuji --test   [<diretório>]   (sem diretório: a pasta atual)"))
        print(_t("     fuji exemplos [<pasta>]        (copia os exemplos das trilhas)"))
        print(_t("     fuji --lang pt <arquivo.fj>   (mensagens em português)"))
        print("     fuji --version")
        sys.exit(1)

    tudo_certo = True
    for path in files:
        try:
            if run_file(path, show_tokens, show_ast, check_types) is False:
                tudo_certo = False
        except Exception as e:
            tudo_certo = False
            print(_t("\n"
                     "╔══ ERRO INTERNO FUJI ════════════════════════════════════════════════════"))
            print(f"║  {type(e).__name__}: {e}")
            print(_t("║  Dica: reporte este caso em https://github.com/NovaDev27/fuji/issues"))
            print(f"╚════════════════════════════════════════════════════════════════════════")
    if not tudo_certo:
        sys.exit(1)


if __name__ == "__main__":
    main()
