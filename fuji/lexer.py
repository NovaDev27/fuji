"""
fuji/lexer.py — Tokenizador da linguagem Fuji
Fase 1 do compilador: converte código-fonte em tokens.
"""

from .token import Token, TokenType, KEYWORDS


class LexerError(Exception):
    def __init__(self, msg: str, line: int, col: int):
        super().__init__(
            f"\n╔══ ERRO FUJI — Lexer ══════════════════════\n"
            f"║  {msg}\n"
            f"║  Linha {line}, Coluna {col}\n"
            f"╚═══════════════════════════════════════════"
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

    # ── Utilitários de navegação ──────────────────────────────────────────────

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

    # ── Entrada principal ─────────────────────────────────────────────────────

    def tokenize(self) -> list[Token]:
        while self.pos < len(self.source):
            tok = self._scan()
            if tok is not None:
                self._tokens.append(tok)
        self._tokens.append(Token(TokenType.EOF, "", self.line, self.col))
        return self._tokens

    def _scan(self) -> Token | None:
        line, col = self.line, self.col
        ch = self._cur()

        # Espaços em branco (exceto newline)
        if ch in " \t\r":
            self._advance()
            return None

        # Newline
        if ch == "\n":
            self._advance()
            return self._tok(TokenType.NEWLINE, "\\n", line, col)

        # Comentários // e /* */
        if ch == "/" and self._peek() == "/":
            while self._cur() not in ("\n", "\0"):
                self._advance()
            return None

        if ch == "/" and self._peek() == "*":
            self._advance(); self._advance()
            while not (self._cur() == "*" and self._peek() == "/"):
                if self._cur() == "\0":
                    raise LexerError("Comentário de bloco não fechado (faltou */)", line, col)
                self._advance()
            self._advance(); self._advance()  # consome */
            return None

        # Strings
        if ch == '"':
            return self._read_string(line, col)

        # Números
        if ch.isdigit():
            return self._read_number(line, col)

        # Identificadores e palavras-chave
        if ch.isalpha() or ch == "_":
            return self._read_ident(line, col)

        # Operadores e pontuação
        return self._read_symbol(line, col)

    # ── Strings ───────────────────────────────────────────────────────────────

    def _read_string(self, line: int, col: int) -> Token:
        self._advance()  # abre "
        buf = []
        while True:
            ch = self._cur()
            if ch == "\0" or ch == "\n":
                raise LexerError(
                    'String não fechada — faltou o " no final.',
                    line, col
                )
            if ch == "\\":
                self._advance()
                esc = self._advance()
                buf.append({"n": "\n", "t": "\t", "r": "\r",
                            '"': '"', "\\": "\\"}.get(esc, f"\\{esc}"))
                continue
            if ch == '"':
                self._advance()
                break
            buf.append(self._advance())
        return self._tok(TokenType.STRING, "".join(buf), line, col)

    # ── Números ───────────────────────────────────────────────────────────────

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

    # ── Identificadores / palavras-chave ──────────────────────────────────────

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

    # ── Símbolos e operadores ─────────────────────────────────────────────────

    def _read_symbol(self, line: int, col: int) -> Token:
        ch = self._advance()

        # Operadores de dois caracteres com '?'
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

        # '::' — lex como dois COLON (sCOPE nunca usado no parser e quebra slices)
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

        # Comparação e atribuição
        if ch == "=":
            if self._match("="):
                return self._tok(TokenType.EQ, "==", line, col)
            return self._tok(TokenType.ASSIGN, "=", line, col)

        if ch == "!":
            if self._match("="):
                return self._tok(TokenType.NEQ, "!=", line, col)
            raise LexerError(
                f"Caractere '!' sozinho não é válido em Fuji. "
                f"Você quis dizer '!=' (diferente)?",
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

        # Pontuação
        punct = {
            "{": TokenType.LBRACE,  "}": TokenType.RBRACE,
            "(": TokenType.LPAREN,  ")": TokenType.RPAREN,
            "[": TokenType.LBRACKET,"]": TokenType.RBRACKET,
            ",": TokenType.COMMA,   ";": TokenType.SEMICOLON,
        }
        if ch in punct:
            return self._tok(punct[ch], ch, line, col)

        raise LexerError(
            f"Caractere '{ch}' não reconhecido pela linguagem Fuji.\n"
            f"║  Dica: verifique se não é um caractere especial colado por engano.",
            line, col
        )
