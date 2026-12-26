"""
fuji/lexer.py: the tokenizer of the Fuji language
Phase 1: turns source code into tokens.
"""

from .token import Token, TokenType, KEYWORDS
from .stdlib.units import _UNITS

# Units that can follow a number (2 m/s, 500 ms, 90 deg). Longest first, so that "m/s2" wins
# over "m/s" and "m".
_LITERAL_UNITS = sorted(_UNITS, key=len, reverse=True)


class LexerError(Exception):
    def __init__(self, msg: str, line: int, col: int):
        super().__init__(
            ("\n"
             "╔══ FUJI ERROR — Lexer ═════════════════════\n"
             "║  {0}\n"
             "║  Line {1}, Column {2}\n"
             "╚═══════════════════════════════════════════").format(msg, line, col)
        )
        self.line = line
        self.col  = col


class Lexer:
    def __init__(self, source: str):
        self.source  = source
        self.pos     = 0
        self.line    = 1
        self.col     = 1
        self._tokens: list[Token] = []
        self._suspicious_div = 0     # line of a `(7 // 2)`: the // ate the parenthesis

    # ── Moving around ─────────────────────────────────────────────────────────

    def _cur(self) -> str:
        if self.pos >= len(self.source):
            return "\0"
        return self.source[self.pos]

    def _peek(self, offset: int = 1) -> str:
        idx = self.pos + offset
        if idx >= len(self.source):
            return "\0"
        return self.source[idx]

    def _advance(self) -> str:
        ch = self._cur()
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.col   = 1
        else:
            self.col += 1
        return ch

    def _match(self, expected: str) -> bool:
        if self._cur() == expected:
            self._advance()
            return True
        return False

    def _tok(self, ttype: TokenType, value: str, line: int, col: int) -> Token:
        return Token(ttype, value, line, col)

    # ── Main entry ────────────────────────────────────────────────────────────

    def tokenize(self) -> list[Token]:
        while self.pos < len(self.source):
            tok = self._scan()
            if tok is not None:
                self._tokens.append(tok)
                if tok.type in (TokenType.INT, TokenType.FLOAT):
                    unit = self._read_unit()
                    if unit is not None:
                        self._tokens.append(unit)
        end = Token(TokenType.EOF, "", self.line, self.col)
        end.suspicious_div = self._suspicious_div
        self._tokens.append(end)
        return self._tokens

    def _scan(self) -> Token | None:
        line, col = self.line, self.col
        ch = self._cur()

        # White space (except newline)
        if ch in " \t\r":
            self._advance()
            return None

        # Newline
        if ch == "\n":
            self._advance()
            return self._tok(TokenType.NEWLINE, "\\n", line, col)

        # Comments: // and /* */
        if ch == "/" and self._peek() == "/":
            start = self.pos
            while self._cur() not in ("\n", "\0"):
                self._advance()
            text = self.source[start:self.pos]
            if (not self._suspicious_div and self._tokens and self._tokens[-1].line == line
                    and text.count(")") + text.count("]") > text.count("(") + text.count("[")):
                self._suspicious_div = line
            return None

        if ch == "/" and self._peek() == "*":
            self._advance(); self._advance()
            while not (self._cur() == "*" and self._peek() == "/"):
                if self._cur() == "\0":
                    raise LexerError("Block comment not closed (missing */)", line, col)
                self._advance()
            self._advance(); self._advance()  # consome */
            return None

        # Strings
        if ch == '"':
            return self._read_string(line, col)

        # Numbers
        if ch.isdigit():
            return self._read_number(line, col)

        # Identifiers and keywords
        if ch.isalpha() or ch == "_":
            return self._read_ident(line, col)

        # Operators and punctuation
        return self._read_symbol(line, col)

    # ── Strings ───────────────────────────────────────────────────────────────

    def _read_string(self, line: int, col: int) -> Token:
        """Reads a text. `{sum}` inside it becomes a value (interpolation).

        Without braces it gives a plain STRING. With braces it gives an INTERP whose
        value is the list of parts: text (str) or expression ({"code", "tokens", ...}).
        `{{` and `}}` (or `\\{` and `\\}`) write the brace itself.
        """
        self._advance()  # opening "
        parts: list = []
        buf = []
        while True:
            ch = self._cur()
            if ch == "\0" or ch == "\n":
                raise LexerError(
                    'Text not closed: the final " is missing.',
                    line, col
                )
            if ch == "\\":
                self._advance()
                esc = self._advance()
                buf.append({"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\",
                            "{": "{", "}": "}"}.get(esc, f"\\{esc}"))
                continue
            if ch == '"':
                self._advance()
                break
            if ch == "{":
                if self._peek() == "{":
                    self._advance(); self._advance()
                    buf.append("{")
                    continue
                if buf:
                    parts.append("".join(buf))
                    buf = []
                parts.append(self._read_interpolation())
                continue
            if ch == "}" and self._peek() == "}":
                self._advance(); self._advance()
                buf.append("}")
                continue
            buf.append(self._advance())
        if not any(isinstance(p, dict) for p in parts):
            return self._tok(TokenType.STRING, "".join(parts) + "".join(buf), line, col)
        if buf:
            parts.append("".join(buf))
        return Token(TokenType.INTERP, parts, line, col)

    def _read_interpolation(self) -> dict:
        """Reads `{expression}` inside a text and turns the expression into tokens."""
        line, col = self.line, self.col
        self._advance()  # {
        start_line, start_col = self.line, self.col
        key_tip = (("║  Tip: inside a text, {name} shows the value of name. To write the brace "
                       "itself, use {{ and }}."))
        src = []
        level = 0
        while True:
            ch = self._cur()
            if ch in ("\0", "\n"):
                raise LexerError(
                    "The closing brace '}' of a value inside the text is missing.\n" + key_tip,
                    line, col)
            if ch == '"':                       # text inside the expression: "{d["a"]}"
                src.append(self._advance())
                while self._cur() not in ('"', "\0", "\n"):
                    if self._cur() == "\\":
                        src.append(self._advance())
                    src.append(self._advance())
                if self._cur() == '"':
                    src.append(self._advance())
                continue
            if ch == "\\" and self._peek() == '"':  # "{d[\"a\"]}": the \" opens a text inside the expression
                self._advance(); self._advance()
                src.append('"')
                while not (self._cur() == "\\" and self._peek() == '"'):
                    if self._cur() in ("\0", "\n", '"'):
                        raise LexerError(
                            "The text \\\" inside the braces {...} was not closed.\n" + key_tip,
                            line, col)
                    src.append(self._advance())
                self._advance(); self._advance()
                src.append('"')
                continue
            if ch == "/" and self._peek() in ("/", "*"):
                raise LexerError(
                    ("'{0} {1}{2}...' inside the text: in Fuji, {3}{4} starts a comment and would "
                     "erase the rest of the math.\n"
                     '║  Tip: whole division in Fuji is div: "{{x div 2}}". To write the brace '
                     "itself, use {{{{ and }}}}.").format(''.join(src).strip(), ch, self._peek(), ch, self._peek()),
                    line, col)
            if ch == "{":
                level += 1
            elif ch == "}":
                if level == 0:
                    self._advance()
                    break
                level -= 1
            src.append(self._advance())
        code = "".join(src)
        if not code.strip():
            raise LexerError(
                ("Empty braces {} inside the text.\n"
                 '║  Tip: the value goes inside the braces: "Hello, {name}". To write {} itself, '
                 "use {{}}."),
                line, col)
        sub = Lexer(code)
        sub.line, sub.col = start_line, start_col
        try:
            tokens = sub.tokenize()
        except LexerError:
            raise LexerError(
                "'{{{0}}}' inside the text is not a value Fuji understands.\n".format(code) + key_tip,
                line, col) from None
        return {"code": code, "tokens": tokens, "line": line, "col": col}

    # ── Numbers ───────────────────────────────────────────────────────────────

    def _read_number(self, line: int, col: int) -> Token:
        buf = []
        is_float = False

        # Hex: 0x...
        if self._cur() == "0" and self._peek() in ("x", "X"):
            buf.append(self._advance())  # 0
            buf.append(self._advance())  # x
            while self._cur() in "0123456789abcdefABCDEF_":
                if self._cur() != "_":
                    buf.append(self._advance())
                else:
                    self._advance()
            return self._tok(TokenType.INT, "".join(buf), line, col)

        while self._cur().isdigit() or self._cur() == "_":
            if self._cur() != "_":
                buf.append(self._advance())
            else:
                self._advance()

        if self._cur() == "." and self._peek().isdigit():
            is_float = True
            buf.append(self._advance())  # .
            while self._cur().isdigit() or self._cur() == "_":
                if self._cur() != "_":
                    buf.append(self._advance())
                else:
                    self._advance()

        if self._cur() in ("e", "E"):
            is_float = True
            buf.append(self._advance())
            if self._cur() in ("+", "-"):
                buf.append(self._advance())
            while self._cur().isdigit():
                buf.append(self._advance())

        ttype = TokenType.FLOAT if is_float else TokenType.INT
        return self._tok(ttype, "".join(buf), line, col)

    # ── Unit after a number ───────────────────────────────────────────────────

    def _read_unit(self) -> Token | None:
        """After a number, checks whether a unit follows on the same line.

        `2 m/s`, `500ms`, `90 deg`. Only spaces and tabs may come between; the unit
        can't be followed by a letter, digit or _ (so `5 minutes` does not become
        `5 min` + `utes`). If it is not a unit, nothing is consumed.
        """
        i = self.pos
        while i < len(self.source) and self.source[i] in " \t":
            i += 1
        for name in _LITERAL_UNITS:
            end = i + len(name)
            if self.source.startswith(name, i):
                after = self.source[end] if end < len(self.source) else ""
                if after.isalnum() or after == "_":
                    continue
                line, col = self.line, self.col + (i - self.pos)
                while self.pos < end:
                    self._advance()
                return self._tok(TokenType.UNIT, name, line, col)
        return None

    # ── Identifiers / keywords ────────────────────────────────────────────────

    def _read_ident(self, line: int, col: int) -> Token:
        buf = []
        while self._cur().isalnum() or self._cur() == "_":
            buf.append(self._advance())
        value = "".join(buf)

        if value == "true" or value == "false":
            return self._tok(TokenType.BOOL, value, line, col)
        if value == "null":
            return self._tok(TokenType.NULL, value, line, col)
        if value in KEYWORDS:
            return self._tok(TokenType.KEYWORD, value, line, col)
        return self._tok(TokenType.IDENT, value, line, col)

    # ── Symbols and operators ─────────────────────────────────────────────────

    def _read_symbol(self, line: int, col: int) -> Token:
        ch = self._advance()

        # Two-character operators with '?'
        if ch == "?":
            if self._match("?"):
                return self._tok(TokenType.COALESCE, "??", line, col)
            if self._match("."):
                return self._tok(TokenType.SAFE_DOT, "?.", line, col)
            return self._tok(TokenType.QUESTION, "?", line, col)

        # '->'
        if ch == "-":
            if self._match(">"):
                return self._tok(TokenType.ARROW, "->", line, col)
            return self._tok(TokenType.MINUS, "-", line, col)

        # '::' is read as two COLONs (a scope token would break slices)
        if ch == ":":
            if self._match(":"):
                self._tokens.append(self._tok(TokenType.COLON, ":", line, col))
                return self._tok(TokenType.COLON, ":", line, col)
            return self._tok(TokenType.COLON, ":", line, col)

        # '..'
        if ch == ".":
            if self._match("."):
                return self._tok(TokenType.DOTDOT, "..", line, col)
            return self._tok(TokenType.DOT, ".", line, col)

        # Comparison and assignment
        if ch == "=":
            if self._match("="):
                return self._tok(TokenType.EQ, "==", line, col)
            return self._tok(TokenType.ASSIGN, "=", line, col)

        if ch == "!":
            if self._match("="):
                return self._tok(TokenType.NEQ, "!=", line, col)
            raise LexerError(
                ("The character '!' alone is not valid in Fuji. Did you mean '!=' (not equal)?\n"
                 "║  Tip: to negate, use not: if not ready { ... }"),
                line, col
            )

        if ch == "<":
            if self._match("="):
                return self._tok(TokenType.LTE, "<=", line, col)
            return self._tok(TokenType.LT, "<", line, col)

        if ch == ">":
            if self._match("="):
                return self._tok(TokenType.GTE, ">=", line, col)
            return self._tok(TokenType.GT, ">", line, col)

        # Operadores simples
        simple = {
            "+": TokenType.PLUS,
            "*": TokenType.STAR,
            "/": TokenType.SLASH,
            "%": TokenType.PERCENT,
        }
        if ch in simple:
            return self._tok(simple[ch], ch, line, col)

        # '|' — pipe (lambda params)
        if ch == "|":
            return self._tok(TokenType.PIPE, "|", line, col)

        # '@' — decorator
        if ch == "@":
            return self._tok(TokenType.AT, "@", line, col)

        # Punctuation
        punct = {
            "{": TokenType.LBRACE,  "}": TokenType.RBRACE,
            "(": TokenType.LPAREN,  ")": TokenType.RPAREN,
            "[": TokenType.LBRACKET,"]": TokenType.RBRACKET,
            ",": TokenType.COMMA,   ";": TokenType.SEMICOLON,
        }
        if ch in punct:
            return self._tok(punct[ch], ch, line, col)

        if ch in "\u201c\u201d\u201e\u2018\u2019":
            raise LexerError(
                ("The curly quote {0} does not work in Fuji: use the straight quote \".\n"
                 "║  Tip: it shows up when the text goes through Word, a chat app or a phone\n"
                 '║        keyboard. Delete it and type " again in the editor.').format(ch),
                line, col
            )
        if ch == "^":
            raise LexerError(
                ("Fuji does not use '^'.\n"
                 "║  Tip: in units, the exponent goes together: m/s2, m2, m3.\n"
                 "║        For powers of numbers: import fuji.math  and  fuji.math.pow(2, 3)"),
                line, col
            )
        if ch in "\u00b7\u22c5\u00d7":
            raise LexerError(
                ("Fuji does not use '{0}' to multiply: use *.\n"
                 "║  Tip: 2 N·m (torque) is written  2 N * 1 m").format(ch),
                line, col
            )
        tip = {
            "'": ("Fuji uses double quotes for text, not single quotes.\n"
                  '║  Tip: print("hi")'),
            "#": ("In Fuji, a comment starts with // and not with #.\n"
                  "║  Tip: // this is a comment"),
            "&": ("Fuji does not use '&&': use and.\n"
                  "║  Tip: if x > 3 and x < 10 { ... }"),
            "°": ("The ° only works for temperature, after a number: 25 °C (or 25 C).\n"
                  "║  Tip: for an angle, use deg: 90 deg"),
            "$": ("Fuji does not use '$'.\n"
                  "║  Tip: the name goes alone (price), and inside a text it goes in braces: "
                  '"{price}"'),
            "√": ("Fuji does not use '√'.\n"
                  "║  Tip: import fuji.math  and  fuji.math.sqrt(16)"),
            "÷": ("Fuji does not use '÷' to divide: use /.\n"
                  "║  Tip: 10 / 2"),
            "≤": "In Fuji, less than or equal is <=", "≥": "In Fuji, greater than or equal is >=",
            "≠": "In Fuji, not equal is !=",
            "²": ("In a unit, the exponent goes together as a normal number: m/s2, m2.\n"
                  "║  Tip: to raise a value, import fuji.math  and  fuji.math.pow(x, 2)"),
            "³": ("In a unit, the exponent goes together as a normal number: m3.\n"
                  "║  Tip: to raise a value, import fuji.math  and  fuji.math.pow(x, 3)"),
        }.get(ch)
        if tip:
            raise LexerError(tip, line, col)
        raise LexerError(
            ("Fuji does not know the character '{0}'.\n"
             "║  Tip: check if it is a special character pasted by accident.").format(ch),
            line, col
        )
