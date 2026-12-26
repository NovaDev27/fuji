from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    # ── Literals ──────────────────────────────────────────────────────────────
    INT        = auto()   # 42, 0, 999
    FLOAT      = auto()   # 3.14, 0.5
    STRING     = auto()   # "Hello, Fuji"
    INTERP     = auto()   # "Hello, {name}": text with a value inside (value = list of parts)
    BOOL       = auto()   # true, false
    NULL       = auto()   # null
    UNIT       = auto()   # unit after a number: 2 m/s, 500 ms, 90 deg

    # ── Identifiers and keywords ─────────────────────────────────────────────
    IDENT      = auto()   # name, x, my_function
    KEYWORD    = auto()   # fn, let, if, for, ...

    # ── Arithmetic and logical operators ─────────────────────────────────────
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

    # ── Special operators of Fuji ─────────────────────────────────────────────
    ARROW      = auto()   # ->   (what a function returns)
    SAFE_DOT   = auto()   # ?.   (safe access, null passes through)
    COALESCE   = auto()   # ??   (fallback nullable)
    QUESTION   = auto()   # ?    (nullable type T?)
    SCOPE      = auto()   # ::   (scope resolution)
    PROPAGATE  = auto()   # ?    after an expression (passes a Result on)

    # ── Punctuation ──────────────────────────────────────────────────────────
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

    # ── Control ─────────────────────────────────────────────────────────────
    NEWLINE    = auto()
    EOF        = auto()


# Reserved words of Fuji
KEYWORDS: set[str] = {
    # Structure
    "as", "fn", "let", "type", "import", "pub", "impl",
    # Control
    "if", "else", "for", "while", "loop", "match", "return", "break", "continue",
    # Async
    "async", "await",
    # Special types
    "true", "false", "null",
    # Logic
    "and", "or", "not", "in",
    # Whole division (// is a comment)
    "div",
    # Errors
    "Result", "Ok", "Err",
    # Tests
    "test",
    # Modifiers
    "immut", "extends",
    # Interfaces
    "interface",
    # Context and errors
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
