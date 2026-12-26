"""
fuji/lexer.py — Tokenizador da linguagem Fuji
Fase 1 do compilador: converte código-fonte em tokens.
"""

from .idiomas import t as _t
from .token import Token, TokenType, KEYWORDS
from .stdlib.unidades import _UNIDADES

# Unidades que podem vir coladas num número (2 m/s, 500 ms, 90 grau).
# Mais longas primeiro, para "m/s2" ganhar de "m/s" e de "m".
_UNIDADES_LITERAIS = sorted(_UNIDADES, key=len, reverse=True)


class LexerError(Exception):
    def __init__(self, msg: str, line: int, col: int):
        super().__init__(
            _t("\n"
               "╔══ ERRO FUJI — Lexer ══════════════════════\n"
               "║  {0}\n"
               "║  Linha {1}, Coluna {2}\n"
               "╚═══════════════════════════════════════════", msg, line, col)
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
        self._div_suspeita = 0     # linha de um `(7 // 2)`: o // comeu o parêntese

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
                if tok.type in (TokenType.INT, TokenType.FLOAT):
                    unidade = self._read_unit()
                    if unidade is not None:
                        self._tokens.append(unidade)
        fim = Token(TokenType.EOF, "", self.line, self.col)
        fim.div_suspeita = self._div_suspeita
        self._tokens.append(fim)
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
            inicio = self.pos
            while self._cur() not in ("\n", "\0"):
                self._advance()
            texto = self.source[inicio:self.pos]
            if (not self._div_suspeita and self._tokens and self._tokens[-1].line == line
                    and texto.count(")") + texto.count("]") > texto.count("(") + texto.count("[")):
                self._div_suspeita = line
            return None

        if ch == "/" and self._peek() == "*":
            self._advance(); self._advance()
            while not (self._cur() == "*" and self._peek() == "/"):
                if self._cur() == "\0":
                    raise LexerError(_t("Comentário de bloco não fechado (faltou */)"), line, col)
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
        """Lê um texto. `{conta}` dentro dele vira valor (interpolação).

        Sem chaves, sai um STRING comum. Com chaves, sai um INTERP cujo valor
        é a lista de partes: texto (str) ou expressão ({"codigo", "tokens", ...}).
        `{{` e `}}` (ou `\\{` e `\\}`) escrevem a chave mesmo.
        """
        self._advance()  # abre "
        partes: list = []
        buf = []
        while True:
            ch = self._cur()
            if ch == "\0" or ch == "\n":
                raise LexerError(
                    _t('String não fechada — faltou o " no final.'),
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
                    partes.append("".join(buf))
                    buf = []
                partes.append(self._read_interpolacao())
                continue
            if ch == "}" and self._peek() == "}":
                self._advance(); self._advance()
                buf.append("}")
                continue
            buf.append(self._advance())
        if not any(isinstance(p, dict) for p in partes):
            return self._tok(TokenType.STRING, "".join(partes) + "".join(buf), line, col)
        if buf:
            partes.append("".join(buf))
        return Token(TokenType.INTERP, partes, line, col)

    def _read_interpolacao(self) -> dict:
        """Lê `{conta}` dentro de um texto e já transforma a conta em tokens."""
        line, col = self.line, self.col
        self._advance()  # {
        inicio_linha, inicio_col = self.line, self.col
        dica_chave = (_t("║  Dica: dentro do texto, {nome} mostra o valor de nome. Pra escrever a "
                         "chave mesmo, use {{ e }}."))
        src = []
        nivel = 0
        while True:
            ch = self._cur()
            if ch in ("\0", "\n"):
                raise LexerError(
                    _t("Faltou fechar a chave '}' do valor dentro do texto.\n") + dica_chave,
                    line, col)
            if ch == '"':                       # texto dentro da conta: "{d["a"]}"
                src.append(self._advance())
                while self._cur() not in ('"', "\0", "\n"):
                    if self._cur() == "\\":
                        src.append(self._advance())
                    src.append(self._advance())
                if self._cur() == '"':
                    src.append(self._advance())
                continue
            if ch == "\\" and self._peek() == '"':  # "{d[\"a\"]}": o \" abre um texto dentro da conta
                self._advance(); self._advance()
                src.append('"')
                while not (self._cur() == "\\" and self._peek() == '"'):
                    if self._cur() in ("\0", "\n", '"'):
                        raise LexerError(
                            _t('Faltou fechar o texto \\" dentro da chave {...}.\n') + dica_chave,
                            line, col)
                    src.append(self._advance())
                self._advance(); self._advance()
                src.append('"')
                continue
            if ch == "/" and self._peek() in ("/", "*"):
                raise LexerError(
                    _t("'{0} {1}{2}...' dentro do texto: na Fuji, {3}{4} começa um comentário e "
                       "apagaria o resto da conta.\n"
                       '║  Dica: a divisão inteira na Fuji é div: "{x div 2}". Pra escrever a chave '
                       "mesmo, use {{ e }}.", ''.join(src).strip(), ch, self._peek(), ch, self._peek()),
                    line, col)
            if ch == "{":
                nivel += 1
            elif ch == "}":
                if nivel == 0:
                    self._advance()
                    break
                nivel -= 1
            src.append(self._advance())
        codigo = "".join(src)
        if not codigo.strip():
            raise LexerError(
                _t("Chaves vazias {} dentro do texto.\n"
                   '║  Dica: dentro das chaves vai o valor: "Olá, {nome}". Pra escrever {} mesmo, '
                   "use {{}}."),
                line, col)
        sub = Lexer(codigo)
        sub.line, sub.col = inicio_linha, inicio_col
        try:
            tokens = sub.tokenize()
        except LexerError:
            raise LexerError(
                _t("'{{0}}' dentro do texto não é um valor que a Fuji entenda.\n", codigo) + dica_chave,
                line, col) from None
        return {"codigo": codigo, "tokens": tokens, "line": line, "col": col}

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

    # ── Unidade depois de número ──────────────────────────────────────────────

    def _read_unit(self) -> Token | None:
        """Depois de um número, olha se vem uma unidade na mesma linha.

        `2 m/s`, `500ms`, `90 grau`. Só espaço e tab podem separar; a unidade
        não pode continuar em letra, dígito ou _ (assim `5 minutos` não vira
        `5 min` + `utos`). Se não for unidade, não consome nada.
        """
        i = self.pos
        while i < len(self.source) and self.source[i] in " \t":
            i += 1
        for nome in _UNIDADES_LITERAIS:
            fim = i + len(nome)
            if self.source.startswith(nome, i):
                depois = self.source[fim] if fim < len(self.source) else ""
                if depois.isalnum() or depois == "_":
                    continue
                line, col = self.line, self.col + (i - self.pos)
                while self.pos < fim:
                    self._advance()
                return self._tok(TokenType.UNIT, nome, line, col)
        return None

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
                _t("Caractere '!' sozinho não é válido em Fuji. Você quis dizer '!=' (diferente)?\n"
                   "║  Dica: pra negar, use not: if not ligado { ... }"),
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

        if ch in "\u201c\u201d\u201e\u2018\u2019":
            raise LexerError(
                _t('A aspa curva {0} não funciona na Fuji: use a aspa reta ".\n'
                   "║  Dica: ela aparece quando o texto passa pelo Word, WhatsApp ou corretor\n"
                   '║        do celular. Apague e digite " de novo no editor.', ch),
                line, col
            )
        if ch == "^":
            raise LexerError(
                _t("A Fuji não usa '^'.\n"
                   "║  Dica: nas unidades, o expoente vem colado: m/s2, m2, m3.\n"
                   "║        Pra potência de número: import fuji.math  e  fuji.math.pow(2, 3)"),
                line, col
            )
        if ch in "\u00b7\u22c5\u00d7":
            raise LexerError(
                _t("A Fuji não usa '{0}' pra multiplicar: use *.\n"
                   "║  Dica: 2 N·m (torque) se escreve  2 N * 1 m", ch),
                line, col
            )
        dica = {
            "'": _t('A Fuji usa aspas duplas no texto, não aspas simples.\n║  Dica: print("oi")'),
            "#": _t("Na Fuji, comentário começa com // e não com #.\n║  Dica: // isto é um comentário"),
            "&": _t("A Fuji não usa '&&': use and.\n║  Dica: if x > 3 and x < 10 { ... }"),
            "°": _t("O ° só vale na temperatura, depois de um número: 25 °C (ou 25 C).\n"
                    "║  Dica: pra ângulo, use grau: 90 grau"),
            "$": _t("A Fuji não usa '$'.\n"
                    "║  Dica: o nome vai sozinho (preco), e dentro do texto vai entre chaves: "
                    '"{preco}"'),
            "√": _t("A Fuji não usa '√'.\n║  Dica: import fuji.math  e  fuji.math.sqrt(16)"),
            "÷": _t("A Fuji não usa '÷' pra dividir: use /.\n║  Dica: 10 / 2"),
            "≤": _t("Na Fuji, menor ou igual é <="), "≥": _t("Na Fuji, maior ou igual é >="),
            "≠": _t("Na Fuji, diferente é !="),
            "²": _t("Na unidade, o expoente vem colado como número normal: m/s2, m2.\n"
                    "║  Dica: pra elevar um valor, import fuji.math  e  fuji.math.pow(x, 2)"),
            "³": _t("Na unidade, o expoente vem colado como número normal: m3.\n"
                    "║  Dica: pra elevar um valor, import fuji.math  e  fuji.math.pow(x, 3)"),
        }.get(ch)
        if dica:
            raise LexerError(dica, line, col)
        raise LexerError(
            _t("Caractere '{0}' não reconhecido pela linguagem Fuji.\n"
               "║  Dica: verifique se não é um caractere especial colado por engano.", ch),
            line, col
        )
