from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    # ── Literais ──────────────────────────────────────────────────────────────
    INT        = auto()   # 42, 0, 999
    FLOAT      = auto()   # 3.14, 0.5
    STRING     = auto()   # "Olá, Fuji"
    INTERP     = auto()   # "Olá, {nome}" — texto com valor dentro (value = lista de partes)
    BOOL       = auto()   # true, false
    NULL       = auto()   # null
    UNIT       = auto()   # unidade colada num número: 2 m/s, 500 ms, 90 grau

    # ── Identificadores e palavras-chave ─────────────────────────────────────
    IDENT      = auto()   # nome, x, minhaFuncao
    KEYWORD    = auto()   # fn, let, if, for, ...

    # ── Operadores aritméticos e lógicos ─────────────────────────────────────
    PLUS       = auto()   # +
    MINUS      = auto()   # -
    STAR       = auto()   # *
    SLASH      = auto()   # /
    PERCENT    = auto()   # %
    EQ         = auto()   # ==
    NEQ        = auto()   # !=
    LT         = auto()   # <
    GT         = auto()   # >
    LTE        = auto()   # <=
    GTE        = auto()   # >=
    AND        = auto()   # and
    OR         = auto()   # or
    NOT        = auto()   # not
    ASSIGN     = auto()   # =

    # ── Operadores especiais Fuji ─────────────────────────────────────────────
    ARROW      = auto()   # ->   (retorno de função)
    SAFE_DOT   = auto()   # ?.   (acesso seguro nullable)
    COALESCE   = auto()   # ??   (fallback nullable)
    QUESTION   = auto()   # ?    (tipo nullable T?)
    SCOPE      = auto()   # ::   (resolução de escopo)
    PROPAGATE  = auto()   # ?    depois de expressão (propaga Result)

    # ── Pontuação ────────────────────────────────────────────────────────────
    LBRACE     = auto()   # {
    RBRACE     = auto()   # }
    LPAREN     = auto()   # (
    RPAREN     = auto()   # )
    LBRACKET   = auto()   # [
    RBRACKET   = auto()   # ]
    COMMA      = auto()   # ,
    SEMICOLON  = auto()   # ;
    COLON      = auto()   # :
    DOT        = auto()   # .
    DOTDOT     = auto()   # ..   (range)

    # ── Decorators ─────────────────────────────────────────────────────────────
    AT         = auto()   # @

    # ── Lambda ──────────────────────────────────────────────────────────────────
    PIPE       = auto()   # |

    # ── Controle ─────────────────────────────────────────────────────────────
    NEWLINE    = auto()
    EOF        = auto()


# Palavras-chave reservadas de Fuji
KEYWORDS: set[str] = {
    # Estrutura
    "as", "fn", "let", "type", "modulo", "import", "pub", "impl",
    # Controle
    "if", "else", "for", "while", "loop", "match", "return", "break", "continue",
    # Async
    "async", "await",
    # Tipos especiais
    "true", "false", "null",
    # Lógica
    "and", "or", "not", "in",
    # Divisão inteira (// é comentário)
    "div",
    # Erros
    "Result", "Ok", "Err",
    # Testes
    "test", "esperar",
    # Modificadores
    "imut", "immut", "extends",
    # Interfaces
    "interface", "para",
    # Contexto e erros
    "with", "try", "catch",
}


@dataclass
class Token:
    type:   TokenType
    value:  str
    line:   int
    col:    int

    def __repr__(self) -> str:
        return f"Token({self.type.name}, {self.value!r}, L{self.line}:C{self.col})"
