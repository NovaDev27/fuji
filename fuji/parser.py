"""
fuji/parser.py: the parser of the Fuji language
Phase 2: turns the list of tokens into an AST.
"""

from typing import Any
from . import legacy as _legacy
from .token import Token, TokenType, KEYWORDS
from . import ast as A
from . import tips


class ParseError(Exception):
    def __init__(self, msg: str, line: int, col: int):
        super().__init__(
            ("\n"
             "╔══ FUJI ERROR — Parser ════════════════════\n"
             "║  {0}\n"
             "║  Line {1}, Column {2}\n"
             "╚═══════════════════════════════════════════").format(msg, line, col)
        )


_TOKEN_NAME = {
    "LPAREN": "(", "RPAREN": ")", "LBRACKET": "[", "RBRACKET": "]",
    "LBRACE": "{", "RBRACE": "}", "COMMA": ",", "COLON": ":", "SEMICOLON": ";",
    "DOT": ".", "DOTDOT": "..", "ASSIGN": "=", "ARROW": "->", "PIPE": "|",
    "IDENT": "a name", "STRING": "a text", "INT": "a number", "FLOAT": "a number",
    "NEWLINE": "end of line", "EOF": "the end of the file", "UNIT": "a unit",
}


def _python_format(code: str):
    """'x:.2f' (Python's format inside braces) → ('x', 2); otherwise None."""
    import re
    m = re.fullmatch(r"\s*([A-Za-z_][\w.]*)\s*:\s*([<>^=]?[+\- ]?#?0?\d*[,_]?(?:\.(\d+))?[bcdeEfFgGnosxX%]?)\s*",
                     code)
    # Only a number after the ':' ({a: 1}) is more likely a dictionary than a format.
    if not m or not m.group(2) or m.group(2).isdigit():
        return None
    return m.group(1), (int(m.group(3)) if m.group(3) else None)


def _readable(tok) -> str:
    if tok.type == TokenType.EOF:
        return "the end of the file"
    if tok.type == TokenType.NEWLINE:
        return "the end of the line"
    if tok.type == TokenType.INTERP:      # the value is the list of parts: shows the text as it was written
        text = "".join(p.replace("{", "{{").replace("}", "}}") if isinstance(p, str)
                        else "{" + p["code"] + "}" for p in tok.value)
        return f"'{text}'"
    return f"'{tok.value}'"


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos    = 0
        self._negative = False   # a "-" stuck to a literal number (see _parse_unary)

    # ── Utilities ────────────────────────────────────────────────────────────

    def _skip_newlines(self):
        while self._check(TokenType.NEWLINE):
            self._advance()

    def _cur(self) -> Token:
        return self.tokens[self.pos]

    def _peek(self, offset: int = 1) -> Token:
        idx = self.pos + offset
        if idx >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[idx]

    def _advance(self) -> Token:
        tok = self._cur()
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return tok

    def _check(self, ttype: TokenType, value: str | None = None) -> bool:
        tok = self._cur()
        if tok.type != ttype:
            return False
        if value is not None and tok.value != value:
            return False
        return True

    def _match(self, ttype: TokenType, value: str | None = None) -> bool:
        if self._check(ttype, value):
            self._advance()
            return True
        return False

    def _expect(self, ttype: TokenType, value: str | None = None) -> Token:
        tok = self._cur()
        if tok.type != ttype or (value is not None and tok.value != value):
            expected = value if value else _TOKEN_NAME.get(ttype.name, ttype.name.lower())
            from .stdlib.units import _UNITS
            symbol = bool(value) or len(expected) <= 2
            exp_txt = f"'{expected}'" if symbol else expected
            tip = ("║  Tip: check if a '{0}' is missing before this line.".format(expected)
                    if symbol else
                    "║  Tip: here Fuji expected {0}.".format(expected))
            if (expected in ("]", ")") and tok.type in (TokenType.INT, TokenType.FLOAT, TokenType.STRING,
                                                        TokenType.IDENT, TokenType.BOOL, TokenType.NULL)):
                tip = "║  Tip: is there a comma missing between the items? E.g. [1, 2] or f(a, b)."
            if tok.type in (TokenType.IDENT, TokenType.UNIT) and tok.value in _UNITS:
                tip += (("\n"
                          "║  If '{0}' was a unit: it only goes with a number written in the "
                          "code, like 2 {1}. For a variable x, use x * 1 {2}.").format(tok.value, tok.value, tok.value))
            special = self._expected_tip(expected, tok)
            if special:
                raise ParseError(special, tok.line, tok.col)
            raise ParseError(
                "Expected {0}, but found {1}.\n".format(exp_txt, _readable(tok)) + tip,
                tok.line, tok.col
            )
        return self._advance()

    def _expected_tip(self, expected: str, tok: Token) -> str | None:
        """The whole message for the stumbles of people who come from another language."""
        before = self.tokens[self.pos - 1] if self.pos else tok
        division_line = getattr(self.tokens[-1], "suspicious_div", 0)
        if expected in (")", "]") and division_line and division_line <= tok.line:
            return (("The '//' on line {0} starts a comment and erased the rest of it, including "
                     "the '{1}'.\n"
                     "║  Tip: whole division in Fuji is div: 7 div 2 gives 3.").format(division_line, expected))
        if tok.type == TokenType.PIPE and self._peek().type == TokenType.PIPE:
            return (("Fuji does not use '||' for \"or\": use or.\n"
                     "║  Tip: if x < 3 or x > 10 { ... }"))
        if (before.type == TokenType.IDENT and before.value in ("f", "r")
                and tok.type in (TokenType.STRING, TokenType.INTERP)):
            return (("Fuji does not use '{0}' before the quotes.\n"
                     '║  Tip: normal text already takes values in braces: "value: {{x}}"').format(before.value))
        if tok.type == TokenType.IDENT and _legacy.WORDS.get(tok.value, tok.value) == "to":
            return (("To convert, Fuji uses .to() with the unit in quotes.\n"
                     '║  Tip: v.to("km/h")'))
        if expected == "{" and tok.type == TokenType.COLON:
            return (("Fuji does not use ':' to open a block: use braces { }.\n"
                     "║  Tip: if x > 3 { print(x) }"))
        if expected == "{" and tok.type == TokenType.DOTDOT:
            return (("Fuji does not use '..' in for: use range.\n"
                     "║  Tip: for i in range(1, 4) { ... } goes through 1, 2 and 3 (the last one "
                     "is left out)"))
        if expected == "]" and tok.type == TokenType.KEYWORD and tok.value == "for":
            return (("Fuji does not build a list with for inside [ ].\n"
                     "║  Tip: use map: [1, 2, 3].map(|x| x * 2)"))
        if expected == "->" and tok.type == TokenType.ASSIGN:
            return (("In match, the arrow is '->'.\n"
                     '║  Tip: match x { 1 -> print("one")  _ -> print("other") }  (one case per '
                     "line)"))
        if expected == "a name" and before.type == TokenType.KEYWORD:
            if tok.type in (TokenType.INT, TokenType.FLOAT):
                return (("A name can't start with a number ('{0}...').\n"
                         "║  Tip: put the number at the end: x2").format(tok.value))
            if tok.type in (TokenType.KEYWORD, TokenType.BOOL, TokenType.NULL):
                return (("'{0}' is a word of Fuji itself and can't be a name.\n"
                         "║  Tip: pick another one, e.g. {1}_1").format(tok.value, tok.value))
        if expected == "=" and before.type == TokenType.IDENT:
            if tok.type == TokenType.MINUS:
                return (("A name can't have '-'.\n"
                         "║  Tip: use _ instead: let {0}_{1} = ...").format(before.value, self._peek().value))
            if tok.type in (TokenType.NEWLINE, TokenType.EOF):
                return (("The value of '{0}' is missing.\n"
                         "║  Tip: every variable is born with a value: let {1} = 0").format(before.value, before.value))
        return None

    def _check_statement_end(self, stmt) -> None:
        """Is there something left on the same line that does nothing by itself?

        `print "hi"` used to become two statements, `print` and `"hi"`, and the program
        showed nothing and did not complain. It only flags what is never useful: a loose
        name followed by something else, or a loose value after the statement.
        """
        before, tok = self.tokens[self.pos - 1], self._cur()
        if before.type == TokenType.NEWLINE or tok.type in (
                TokenType.NEWLINE, TokenType.EOF, TokenType.RBRACE, TokenType.SEMICOLON):
            return
        loose = stmt.expr if isinstance(stmt, A.ExprStatement) else None
        if isinstance(loose, A.Identifier):
            if tok.type == TokenType.COLON:      # `else:` and the like fall into the usual error
                return
            tip = tips.from_command(loose.name)
            if tip is None:
                right = loose.name.lower()
                if right != loose.name and right in KEYWORDS:
                    tip = ("'{0}' in upper case does not exist: in Fuji it is '{1}'.".format(loose.name, right),
                            "Tip: all Fuji words are lowercase.")
                else:
                    tip = ("Did not understand '{0}' followed by {1}.".format(loose.name, _readable(tok)),
                            ("Tip: if it is math, the operator is missing (+, -, *, /). If it is "
                             "a function, use parentheses: {0}(...)").format(loose.name))
            raise ParseError("\n║  ".join(tip), loose.line, loose.col)
        if tok.type == TokenType.PIPE and self._peek().type == TokenType.PIPE:
            raise ParseError(self._expected_tip("", tok), tok.line, tok.col)
        if tok.type in (TokenType.STRING, TokenType.INTERP, TokenType.INT, TokenType.FLOAT,
                        TokenType.BOOL, TokenType.NULL, TokenType.UNIT):
            raise ParseError(
                ("There is an extra {0} at the end of the line, and alone it does nothing.\n"
                 "║  Tip: is an operator (+, -, *, /) or a comma missing before it?").format(_readable(tok)),
                tok.line, tok.col)

    def _kw(self, kw: str) -> bool:
        return self._check(TokenType.KEYWORD, kw)

    def _old_word(self, word: str) -> bool:
        """Is this the word used before 2.0 for `word`?"""
        tok = self._cur()
        return tok.type == TokenType.IDENT and _legacy.WORDS.get(tok.value) == word

    def _expect_kw(self, kw: str) -> Token:
        return self._expect(TokenType.KEYWORD, kw)

    # ── Program ───────────────────────────────────────────────────────────────

    def parse(self) -> A.Program:
        stmts = []
        while not self._check(TokenType.EOF):
            stmt = self._parse_statement()
            if stmt is not None:
                stmts.append(stmt)
        return A.Program(body=stmts)

    # ── Statements ───────────────────────────────────────────────────────────

    def _parse_statement(self) -> A.Statement:
        stmt = self._parse_one_statement()
        if stmt is not None:
            self._check_statement_end(stmt)
        return stmt

    def _parse_one_statement(self) -> A.Statement:
        self._skip_newlines()
        if self._check(TokenType.EOF):
            return None
        tok = self._cur()

        # Decorators: @expr before fn
        if tok.type == TokenType.AT:
            decorators = self._parse_decorators()
            tok2 = self._cur()
            if tok2.type == TokenType.KEYWORD and tok2.value == "fn":
                fn_decl = self._parse_fn()
                fn_decl.decorators = decorators
                return fn_decl
            for d in decorators:
                pass
            return self._parse_decorator_fallback(decorators)

        # async fn
        if tok.type == TokenType.KEYWORD and tok.value == "async":
            if self._peek().type == TokenType.KEYWORD and self._peek().value == "fn":
                self._advance()  # async
                fn_decl = self._parse_fn()
                fn_decl.is_async = True
                return fn_decl

        # pub fn / pub type / pub let
        if tok.type == TokenType.KEYWORD and tok.value == "pub":
            next_tok = self._peek()
            if next_tok.type == TokenType.KEYWORD and next_tok.value in ("fn", "type", "let"):
                self._advance()  # pub
                if next_tok.value == "fn":
                    decl = self._parse_fn()
                    decl.is_pub = True
                    return decl
                if next_tok.value == "type":
                    decl = self._parse_type()
                    if isinstance(decl, A.TypeDeclaration):
                        decl.is_pub = True
                    elif isinstance(decl, A.TypeExtendsStatement):
                        decl.is_pub = True
                    return decl
                return self._parse_let()

        if tok.type == TokenType.KEYWORD:
            if tok.value == "let":    return self._parse_let()
            if tok.value == "fn":     return self._parse_fn()
            if tok.value == "type":   return self._parse_type()
            if tok.value == "if":     return self._parse_if()
            if tok.value == "for":    return self._parse_for()
            if tok.value == "while":  return self._parse_while()
            if tok.value == "loop":   return self._parse_loop()
            if tok.value == "break":  return self._parse_break()
            if tok.value == "continue": return self._parse_continue()
            if tok.value == "return": return self._parse_return()
            if tok.value == "match":  return self._parse_match()
            if tok.value == "import": return self._parse_import()
            if tok.value == "test":   return self._parse_test()
            if tok.value == "interface": return self._parse_interface()
            if tok.value == "impl":      return self._parse_impl()
            if tok.value == "with":      return self._parse_with()
            if tok.value == "try":       return self._parse_try_catch()

        return A.ExprStatement(expr=self._parse_expr(assign=True), line=tok.line, col=tok.col)

    def _parse_decorators(self) -> list:
        decors = []
        while self._check(TokenType.AT):
            self._advance()  # @
            # the expression after @ can be app.route("/hello")
            expr = self._parse_expr()
            decors.append(expr)
        return decors

    def _parse_decorator_fallback(self, decorators: list) -> A.ExprStatement:
        # An @ that is not followed by fn (a decorator alone is not supported)
        raise ParseError(
            "The decorator '@' must be followed by a 'fn' declaration.",
            decorators[0].line, decorators[0].col
        )

    def _parse_let(self) -> A.LetStatement:
        tok = self._expect_kw("let")
        mutable = True
        if self._kw("immut") or (self._old_word("immut") and self._peek().type == TokenType.IDENT):
            self._advance(); mutable = False
        name    = self._expect(TokenType.IDENT).value
        ann     = self._parse_type_annotation_opt()
        self._expect(TokenType.ASSIGN)
        value   = self._parse_expr()
        return A.LetStatement(name=name, type_ann=ann, value=value,
                               mutable=mutable, line=tok.line, col=tok.col)

    def _parse_fn(self) -> A.FnDeclaration:
        tok      = self._expect_kw("fn")
        name     = self._expect(TokenType.IDENT).value
        type_params = self._parse_type_params()
        self._expect(TokenType.LPAREN)
        params   = self._parse_params()
        self._expect(TokenType.RPAREN)
        ret_type = None
        if self._check(TokenType.ARROW):
            self._advance()
            ret_type = self._parse_type_annotation()
        body = self._parse_block()
        return A.FnDeclaration(name=name, params=params, return_type=ret_type,
                                type_params=type_params, body=body,
                                line=tok.line, col=tok.col)

    def _parse_type_params(self) -> list[str]:
        if self._match(TokenType.LT):
            params = []
            while not self._check(TokenType.GT):
                params.append(self._expect(TokenType.IDENT).value)
                if not self._match(TokenType.COMMA):
                    break
            self._expect(TokenType.GT)
            return params
        return []

    def _parse_params(self) -> list[A.Param]:
        params = []
        while not self._check(TokenType.RPAREN):
            pt   = self._cur()
            name = self._expect(TokenType.IDENT).value
            ann  = self._parse_type_annotation_opt()
            default = None
            if self._match(TokenType.ASSIGN):
                default = self._parse_expr()
            params.append(A.Param(name=name, type_ann=ann, default=default,
                                   line=pt.line, col=pt.col))
            if not self._match(TokenType.COMMA):
                break
        return params

    def _parse_type(self) -> A.TypeDeclaration | A.TypeExtendsStatement:
        tok  = self._expect_kw("type")
        name = self._expect(TokenType.IDENT).value
        # type X extends py.path.Y { ... }
        if self._kw("extends"):
            return self._parse_type_extends(name, tok)
        return self._parse_type_decl(name, tok)

    def _parse_type_extends(self, name: str, tok: Token) -> A.TypeExtendsStatement:
        self._advance()  # extends
        # Parse dotted path: py.torch.nn.Module
        path = [self._expect(TokenType.IDENT).value]
        while self._check(TokenType.DOT):
            self._advance()
            path.append(self._expect(TokenType.IDENT).value)
        self._expect(TokenType.LBRACE)
        body = []
        while not self._check(TokenType.RBRACE):
            self._skip_newlines()
            if self._check(TokenType.RBRACE):
                break
            if self._kw("let"):
                body.append(self._parse_let_in_extends())
            elif self._kw("fn"):
                body.append(self._parse_fn())
            else:
                tok2 = self._cur()
                raise ParseError(
                    ("Inside 'type ... extends' only 'let' and 'fn' are allowed.\n"
                     "║  Found: '{0}'.").format(tok2.value),
                    tok2.line, tok2.col
                )
        self._expect(TokenType.RBRACE)
        return A.TypeExtendsStatement(
            name=name, base_path=path, body=body,
            line=tok.line, col=tok.col
        )

    def _parse_let_in_extends(self) -> A.LetStatement:
        # let x = expr (no type_ann): used in the body of type extends
        tok = self._expect_kw("let")
        name = self._expect(TokenType.IDENT).value
        self._expect(TokenType.ASSIGN)
        value = self._parse_expr()
        return A.LetStatement(name=name, value=value, mutable=True,
                              line=tok.line, col=tok.col)

    def _parse_type_decl(self, name: str, tok: Token) -> A.TypeDeclaration:
        self._expect(TokenType.LBRACE)
        self._skip_newlines()
        fields = []
        while not self._check(TokenType.RBRACE):
            ft   = self._cur()
            fn_  = self._expect(TokenType.IDENT).value
            self._expect(TokenType.COLON)
            ann  = self._parse_type_annotation()
            fields.append(A.FieldDef(name=fn_, type_ann=ann, line=ft.line, col=ft.col))
            self._match(TokenType.COMMA)   # the comma between fields is optional
            self._skip_newlines()
        self._expect(TokenType.RBRACE)
        return A.TypeDeclaration(name=name, fields=fields, line=tok.line, col=tok.col)

    def _parse_if(self) -> A.IfStatement:
        tok  = self._expect_kw("if")
        cond = self._parse_expr(assign=True)
        self._check_condition(cond, "if")
        then = self._parse_block()
        self._skip_newlines()
        else_branch = None
        if self._kw("else"):
            self._advance()
            if self._kw("if"):
                else_branch = self._parse_if()
            else:
                else_branch = self._parse_block()
        return A.IfStatement(condition=cond, then_branch=then,
                              else_branch=else_branch, line=tok.line, col=tok.col)

    def _parse_for(self) -> A.ForStatement:
        tok  = self._expect_kw("for")
        names = [self._expect(TokenType.IDENT).value]
        while self._match(TokenType.COMMA):          # for key, value in d
            name_tok = self._expect(TokenType.IDENT)
            if name_tok.value in names and name_tok.value != "_":
                raise ParseError(
                    ("The name '{0}' shows up twice in the same for.\n"
                     "║  Tip: each part needs a different name: for key, value in d.\n"
                     "║        If you will not use one of them, call it _ (for _, value in d).").format(name_tok.value),
                    name_tok.line, name_tok.col)
            names.append(name_tok.value)
        self._expect_kw("in")
        it   = self._parse_expr()
        body = self._parse_block()
        return A.ForStatement(variable=names[0], iterable=it, body=body,
                               variables=names if len(names) > 1 else None,
                               line=tok.line, col=tok.col)

    def _check_condition(self, cond, word: str) -> None:
        """A single '=' in a condition is almost always a mistyped '=='."""
        if isinstance(cond, A.AssignExpression):
            raise ParseError(
                ("The condition of '{0}' has a single '=', which stores a value.\n"
                 "║  To compare, use two: '=='. Example: {1} x == 2 {{ ... }}").format(word, word),
                cond.line, cond.col
            )

    def _parse_while(self) -> A.WhileStatement:
        tok  = self._expect_kw("while")
        cond = self._parse_expr(assign=True)
        self._check_condition(cond, "while")
        body = self._parse_block()
        return A.WhileStatement(condition=cond, body=body, line=tok.line, col=tok.col)

    def _parse_loop(self) -> A.LoopStatement:
        tok = self._expect_kw("loop")
        body = self._parse_block()
        return A.LoopStatement(body=body, line=tok.line, col=tok.col)

    def _parse_break(self) -> A.BreakStatement:
        tok = self._expect_kw("break")
        label = None
        # Optional label (ex: break "label")
        if self._check(TokenType.STRING):
            label = self._advance().value
        return A.BreakStatement(label=label, line=tok.line, col=tok.col)

    def _parse_continue(self) -> A.ContinueStatement:
        tok = self._expect_kw("continue")
        label = None
        # Optional label (ex: continue "label")
        if self._check(TokenType.STRING):
            label = self._advance().value
        return A.ContinueStatement(label=label, line=tok.line, col=tok.col)

    def _parse_return(self) -> A.ReturnStatement:
        tok   = self._expect_kw("return")
        value = None
        i = self.pos
        while self.tokens[i].type == TokenType.NEWLINE:   # `return` alone before the }
            i += 1
        if self.tokens[i].type not in (TokenType.RBRACE, TokenType.EOF):
            value = self._parse_expr()
        return A.ReturnStatement(value=value, line=tok.line, col=tok.col)

    def _parse_match(self) -> A.MatchStatement:
        tok     = self._expect_kw("match")
        subject = self._parse_expr()
        self._expect(TokenType.LBRACE)
        arms    = []
        while not self._check(TokenType.RBRACE):
            self._skip_newlines()
            # the last arm may end in a block { }: the line break before the } of the match is
            # left over, and it is not another arm
            if self._check(TokenType.RBRACE) or self._check(TokenType.EOF):
                break
            pt   = self._cur()

            # Optional leading | (Rust-style or-pattern)
            if self._match(TokenType.PIPE):
                pass

            # Parse patterns (may include | between patterns)
            patterns = [self._parse_match_pattern()]
            while self._match(TokenType.PIPE):
                patterns.append(self._parse_match_pattern())

            pat = patterns if len(patterns) > 1 else patterns[0]

            # Guard: pattern if expr
            guard = None
            if self._kw("if"):
                self._advance()
                guard = self._parse_expr()

            self._expect(TokenType.ARROW)
            if self._check(TokenType.LBRACE):
                body: A.Expression | A.Block = self._parse_block()
            else:
                body = self._parse_expr(assign=True)
            arms.append(A.MatchArm(pattern=pat, guard=guard, body=body,
                                    line=pt.line, col=pt.col))
        self._expect(TokenType.RBRACE)
        return A.MatchStatement(subject=subject, arms=arms, line=tok.line, col=tok.col)

    def _parse_match_pattern(self) -> Any:
        tok = self._cur()

        # Wildcard
        if self._kw("_"):
            self._advance()
            return A.Identifier(name="_", line=tok.line, col=tok.col)

        # List destructuring: [a, b, c]
        if tok.type == TokenType.LBRACKET:
            return self._parse_list_pattern()

        # Tuple / parens: (a, b) or (a) or ()
        if tok.type == TokenType.LPAREN:
            return self._parse_tuple_pattern()

        # Ok(v) / Err(e): unwraps the result
        if (tok.type in (TokenType.IDENT, TokenType.KEYWORD) and tok.value in ("Ok", "Err")
                and self._peek().type == TokenType.LPAREN):
            self._advance()
            self._advance()                      # (
            inner = self._parse_match_pattern()
            self._expect(TokenType.RPAREN)
            return A.ResultPattern(kind=tok.value, inner=inner, line=tok.line, col=tok.col)

        # Standalone identifier → capture variable
        # (not followed by postfix operators like ( . ?. [)
        if tok.type == TokenType.IDENT:
            peek = self._peek()
            if peek.type not in (TokenType.LPAREN, TokenType.DOT,
                                 TokenType.SAFE_DOT, TokenType.LBRACKET):
                self._advance()
                return A.CapturePattern(name=tok.value, line=tok.line, col=tok.col)

        # Fallback: literal, Ok(..), call expr, etc.
        return self._parse_expr()

    def _parse_list_pattern(self) -> A.ListPattern:
        tok = self._advance()  # consume [
        elems = []
        rest = None
        while not self._check(TokenType.RBRACKET):
            if self._check(TokenType.DOTDOT):
                self._advance()
                rest = self._expect(TokenType.IDENT).value
                break
            elems.append(self._parse_match_pattern())
            if not self._match(TokenType.COMMA):
                break
        self._expect(TokenType.RBRACKET)
        return A.ListPattern(elements=elems, rest=rest, line=tok.line, col=tok.col)

    def _parse_tuple_pattern(self) -> Any:
        tok = self._advance()  # consume (
        if self._match(TokenType.RPAREN):
            return A.TuplePattern(elements=[], line=tok.line, col=tok.col)
        first = self._parse_match_pattern()
        if self._match(TokenType.COMMA):
            elems = [first]
            while not self._check(TokenType.RPAREN):
                elems.append(self._parse_match_pattern())
                if not self._match(TokenType.COMMA):
                    break
            self._expect(TokenType.RPAREN)
            return A.TuplePattern(elements=elems, line=tok.line, col=tok.col)
        self._expect(TokenType.RPAREN)
        return first  # parenthesised single pattern

    def _parse_import(self) -> A.ImportStatement:
        tok  = self._expect_kw("import")
        if self._check(TokenType.STRING):
            return self._parse_import_file(tok)
        path = [self._expect(TokenType.IDENT).value]
        while self._check(TokenType.DOT):
            self._advance()
            if self._check(TokenType.STAR):
                path.append("*"); self._advance(); break
            path.append(self._expect(TokenType.IDENT).value)
        alias = None
        if self._kw("as"):
            self._advance()
            alias = self._expect(TokenType.IDENT).value
        return A.ImportStatement(path=path, alias=alias, line=tok.line, col=tok.col)

    def _parse_import_file(self, tok) -> A.ImportStatement:
        """import "parts/motor.fj" as motor"""
        file = self._advance().value
        if not self._kw("as"):
            raise ParseError(("Give a name to the imported file.\n"
                              '║  Example: import "{0}" as parts').format(file), tok.line, tok.col)
        self._advance()
        alias = self._expect(TokenType.IDENT).value
        return A.ImportStatement(path=file, alias=alias, line=tok.line, col=tok.col)

    def _parse_test(self) -> A.TestBlock:
        tok  = self._expect_kw("test")
        name = self._expect(TokenType.STRING).value
        body = self._parse_block()
        return A.TestBlock(name=name, body=body, line=tok.line, col=tok.col)

    # ── Interface ────────────────────────────────────────────────────────────

    def _parse_interface(self) -> A.InterfaceDeclaration:
        tok  = self._expect_kw("interface")
        name = self._expect(TokenType.IDENT).value
        self._expect(TokenType.LBRACE)
        methods = []
        while not self._check(TokenType.RBRACE):
            self._skip_newlines()
            if self._check(TokenType.RBRACE):
                break
            methods.append(self._parse_interface_method())
        self._expect(TokenType.RBRACE)
        return A.InterfaceDeclaration(name=name, methods=methods,
                                       line=tok.line, col=tok.col)

    def _parse_interface_method(self) -> A.InterfaceMethod:
        tok    = self._cur()
        name   = self._expect(TokenType.IDENT).value
        self._expect(TokenType.LPAREN)
        params = self._parse_params()
        self._expect(TokenType.RPAREN)
        ret_type = None
        if self._check(TokenType.ARROW):
            self._advance()
            ret_type = self._parse_type_annotation()
        return A.InterfaceMethod(name=name, params=params, return_type=ret_type,
                                  line=tok.line, col=tok.col)

    # ── Impl ─────────────────────────────────────────────────────────────────

    def _parse_impl(self) -> A.ImplDeclaration:
        tok   = self._expect_kw("impl")
        iface = self._expect(TokenType.IDENT).value
        if self._old_word("for"):
            self._advance()
        else:
            self._expect_kw("for")
        type_name = self._expect(TokenType.IDENT).value
        self._expect(TokenType.LBRACE)
        methods = []
        while not self._check(TokenType.RBRACE):
            self._skip_newlines()
            if self._check(TokenType.RBRACE):
                break
            methods.append(self._parse_fn())
        self._expect(TokenType.RBRACE)
        return A.ImplDeclaration(interface_name=iface, type_name=type_name,
                                  methods=methods, line=tok.line, col=tok.col)

    def _parse_with(self) -> A.WithStatement:
        tok = self._expect_kw("with")
        expr = self._parse_expr()
        self._skip_newlines()
        var = None
        if self._kw("as"):
            self._advance()
            var = self._expect(TokenType.IDENT).value
        body = self._parse_block()
        return A.WithStatement(expr=expr, variable=var, body=body,
                                line=tok.line, col=tok.col)

    def _parse_try_catch(self) -> A.TryCatchStatement:
        tok = self._expect_kw("try")
        try_body = self._parse_block()
        self._skip_newlines()
        self._expect_kw("catch")
        self._skip_newlines()
        var = self._expect(TokenType.IDENT).value
        catch_body = self._parse_block()
        return A.TryCatchStatement(try_body=try_body, catch_var=var,
                                    catch_body=catch_body,
                                    line=tok.line, col=tok.col)

    # ── Block ────────────────────────────────────────────────────────────────

    def _parse_block(self) -> A.Block:
        tok   = self._expect(TokenType.LBRACE)
        stmts = []
        while not self._check(TokenType.RBRACE) and not self._check(TokenType.EOF):
            self._skip_newlines()
            if self._check(TokenType.RBRACE) or self._check(TokenType.EOF):
                break
            stmt = self._parse_statement()
            if stmt is not None:
                stmts.append(stmt)
        self._expect(TokenType.RBRACE)
        return A.Block(stmts=stmts, line=tok.line, col=tok.col)

    # ── Type annotations ─────────────────────────────────────────────────────

    def _parse_type_annotation(self) -> A.TypeAnnotation:
        tok  = self._cur()
        # List: [int]
        if self._match(TokenType.LBRACKET):
            inner    = self._parse_type_annotation()
            self._expect(TokenType.RBRACKET)
            nullable = bool(self._match(TokenType.QUESTION))
            return A.TypeAnnotation(name="List", nullable=nullable,
                                     params=[inner], line=tok.line, col=tok.col)
        # Dict: {K: V}
        if self._match(TokenType.LBRACE):
            key_type  = self._parse_type_annotation()
            self._expect(TokenType.COLON)
            val_type  = self._parse_type_annotation()
            self._expect(TokenType.RBRACE)
            nullable  = bool(self._match(TokenType.QUESTION))
            return A.TypeAnnotation(name="Dict", nullable=nullable,
                                     params=[key_type, val_type], line=tok.line, col=tok.col)
        # Result<T, E>
        if self._kw("Result"):
            self._advance()
            params = []
            if self._match(TokenType.LT):
                params.append(self._parse_type_annotation())
                self._expect(TokenType.COMMA)
                params.append(self._parse_type_annotation())
                self._expect(TokenType.GT)
            nullable = bool(self._match(TokenType.QUESTION))
            return A.TypeAnnotation(name="Result", nullable=nullable,
                                     params=params, line=tok.line, col=tok.col)
        if self._kw("fn"):                       # fn apply(f: fn)
            self._advance()
            name = "fn"
        else:
            name = self._expect(TokenType.IDENT).value
        nullable = bool(self._match(TokenType.QUESTION))
        return A.TypeAnnotation(name=name, nullable=nullable,
                                 line=tok.line, col=tok.col)

    def _parse_type_annotation_opt(self) -> A.TypeAnnotation | None:
        if self._check(TokenType.COLON):
            self._advance()
            return self._parse_type_annotation()
        return None

    # ── Expressions (Pratt parser) ────────────────────────────────────────────

    def _parse_expr(self, min_prec: int = 0, assign: bool = False) -> A.Expression:
        """`assign`: this is a place where `x = value` makes sense (a statement, not a value)."""
        self._skip_newlines()
        left = self._parse_unary(min_prec)

        while True:
            tok = self._cur()

            # Assignment: x = expr
            if tok.type == TokenType.ASSIGN and min_prec == 0:
                self._check_target(left, tok, assign)
                self._advance()
                right = self._parse_expr(0, assign)
                left  = A.AssignExpression(target=left, value=right,
                                            line=tok.line, col=tok.col)
                continue

            # Null coalescing
            if tok.type == TokenType.COALESCE:
                if min_prec > 1: break
                self._advance()
                right = self._parse_expr(2)
                left  = A.NullCoalesce(left=left, right=right,
                                        line=tok.line, col=tok.col)
                continue

            # Binary ops
            prec = self._binary_prec(tok)
            if prec < min_prec or prec == -1:
                break
            op = self._advance().value
            right = self._parse_expr(prec + 1)
            left  = A.BinaryOp(left=left, op=op, right=right,
                                line=tok.line, col=tok.col)

        return left

    def _check_target(self, left, tok: Token, assign: bool) -> None:
        """What comes before a single '=' has to be a place that keeps a value."""
        keeps = isinstance(left, (A.Identifier, A.MemberAccess, A.IndexExpression))
        after = self._peek()
        arrow = after.type == TokenType.GT and (after.line, after.col) == (tok.line, tok.col + 1)
        if (keeps and assign) or arrow:          # => has a message of its own
            return
        raise ParseError(
            "A single '=' stores a value, and here there is nothing to store it in.\n"
            "║  Tip: to compare, use two: '=='." if not keeps else
            "A single '=' stores a value, and it does not work in the middle of a calculation.\n"
            "║  Tip: to compare, use two: '=='. To store, use a line of its own: x = 3",
            tok.line, tok.col)

    # From the loosest to the tightest: ??, or, and, not, == !=, < > <= >= in, + -, * / % div
    _NOT_PREC = 4
    _PREC = {"or": 2, "and": 3, "==": 5, "!=": 5, "<": 6, ">": 6, "<=": 6, ">=": 6, "in": 6,
             "+": 7, "-": 7, "*": 8, "/": 8, "%": 8, "div": 8}
    _OPERATORS = (TokenType.OR, TokenType.AND, TokenType.EQ, TokenType.NEQ, TokenType.LT, TokenType.GT,
                  TokenType.LTE, TokenType.GTE, TokenType.PLUS, TokenType.MINUS, TokenType.STAR,
                  TokenType.SLASH, TokenType.PERCENT, TokenType.KEYWORD)

    def _binary_prec(self, tok: Token) -> int:
        return self._PREC.get(tok.value, -1) if tok.type in self._OPERATORS else -1

    def _parse_unary(self, min_prec: int = 9) -> A.Expression:
        self._skip_newlines()
        tok = self._cur()
        if tok.type == TokenType.MINUS and self._peek().type in (TokenType.INT, TokenType.FLOAT):
            # -40 C is a single number: the "-" comes before .to(), not after (with °C it
            # changes the result: (-40 C).to("F") ≠ -(40 C).to("F")).
            self._advance()
            self._negative = True
            return self._parse_postfix()
        if tok.type == TokenType.MINUS:
            self._error_if_plus_plus(tok)
            self._advance()
            return A.UnaryOp(op="-", operand=self._parse_unary(),
                              line=tok.line, col=tok.col)
        if self._kw("not"):
            self._advance()
            # not x == 3 is not (x == 3)
            return A.UnaryOp(op="not", operand=self._parse_expr(max(self._NOT_PREC, min_prec)),
                              line=tok.line, col=tok.col)
        if self._kw("await"):
            self._advance()
            return A.AwaitExpression(expr=self._parse_unary(),
                                      line=tok.line, col=tok.col)
        return self._parse_postfix()

    def _error_if_plus_plus(self, tok: Token) -> None:
        """C's x++ and x--: the second sign stuck to the first, and nothing after it."""
        before, after = self.tokens[self.pos - 1] if self.pos else tok, self._peek()
        if (before.type == tok.type and before.line == tok.line and before.col + 1 == tok.col
                and after.type in (TokenType.NEWLINE, TokenType.EOF, TokenType.RBRACE,
                                    TokenType.RPAREN, TokenType.SEMICOLON)):
            s = tok.value
            raise ParseError(
                ("Fuji does not have '{0}{1}'.\n"
                 "║  Tip: write the whole thing: x = x {2} 1").format(s, s, s),
                before.line, before.col)

    def _parse_postfix(self) -> A.Expression:
        expr = self._parse_primary()

        while True:
            self._skip_newlines()
            tok = self._cur()

            # Function call
            if tok.type == TokenType.LPAREN:
                self._advance()
                args = []
                kwargs = []
                while not self._check(TokenType.RPAREN):
                    self._skip_newlines()
                    if self._check(TokenType.RPAREN):
                        break
                    # Keyword argument: name = expr
                    if self._check(TokenType.IDENT) and self._peek().type == TokenType.ASSIGN:
                        kw_tok = self._advance()  # name
                        self._advance()           # =
                        kw_val = self._parse_expr()
                        kwargs.append(A.CallArg(name=kw_tok.value, value=kw_val,
                                                line=kw_tok.line, col=kw_tok.col))
                    else:
                        args.append(self._parse_expr())
                    if not self._match(TokenType.COMMA):
                        break
                self._expect(TokenType.RPAREN)
                expr = A.CallExpression(callee=expr, args=args, kwargs=kwargs,
                                         line=tok.line, col=tok.col)
                continue

            # Member access: . or ?.
            if tok.type == TokenType.DOT:
                self._advance()
                member = self._expect(TokenType.IDENT).value
                expr   = A.MemberAccess(obj=expr, member=member, safe=False,
                                         line=tok.line, col=tok.col)
                continue

            if tok.type == TokenType.SAFE_DOT:
                self._advance()
                member = self._expect(TokenType.IDENT).value
                expr   = A.MemberAccess(obj=expr, member=member, safe=True,
                                         line=tok.line, col=tok.col)
                continue

            # Index/Slice: expr[i]  expr[i:j]  expr[i:j:k]  expr[:]  expr[::k]
            if tok.type == TokenType.LBRACKET:
                self._advance()
                if self._match(TokenType.COLON):
                    start = None
                    stop = self._parse_expr() if not (self._check(TokenType.COLON) or self._check(TokenType.RBRACKET)) else None
                    step = None
                    if self._match(TokenType.COLON):
                        step = self._parse_expr() if not self._check(TokenType.RBRACKET) else None
                    self._expect(TokenType.RBRACKET)
                    expr = A.SliceExpression(obj=expr, start=start, stop=stop, step=step,
                                              line=tok.line, col=tok.col)
                else:
                    first = self._parse_expr()
                    if self._match(TokenType.COLON):
                        start = first
                        stop = self._parse_expr() if not (self._check(TokenType.COLON) or self._check(TokenType.RBRACKET)) else None
                        step = None
                        if self._match(TokenType.COLON):
                            step = self._parse_expr() if not self._check(TokenType.RBRACKET) else None
                        self._expect(TokenType.RBRACKET)
                        expr = A.SliceExpression(obj=expr, start=start, stop=stop, step=step,
                                                  line=tok.line, col=tok.col)
                    else:
                        self._expect(TokenType.RBRACKET)
                        expr = A.IndexExpression(obj=expr, index=first,
                                                  line=tok.line, col=tok.col)
                continue

            # Passing a Result on: expr?
            if tok.type == TokenType.QUESTION:
                self._advance()
                expr = A.ResultPropagate(expr=expr, line=tok.line, col=tok.col)
                continue

            break

        return expr

    def _parse_primary(self) -> A.Expression:
        self._skip_newlines()
        tok = self._cur()

        if tok.type in (TokenType.INT, TokenType.FLOAT):
            self._advance()
            content = int(tok.value, 0) if tok.type == TokenType.INT else float(tok.value)
            if self._negative:
                content = -content
                self._negative = False
            following = self._cur()
            if following.type == TokenType.UNIT:
                self._advance()
                from .stdlib.units import _UNITS
                bar, name = self._cur(), self._peek()
                if (bar.type == TokenType.SLASH and name.type in (TokenType.IDENT, TokenType.UNIT)
                        and f"{following.value}/{name.value}" in _UNITS):
                    compound = f"{following.value}/{name.value}"
                    raise ParseError(
                        ("A compound unit goes without spaces: {0} {1}\n"
                         "║  With spaces, '{2} / {3}' becomes a division by the variable '{4}'.\n"
                         "║  If you really meant that division, use parentheses: ({5} {6}) / {7}").format(tok.value, compound, following.value, name.value, name.value, tok.value, following.value, name.value),
                        bar.line, bar.col,
                    )
                return A.UnitLiteral(value=content, unit=following.value,
                                     line=tok.line, col=tok.col)
            if following.type == TokenType.IDENT and following.line == tok.line:
                from .stdlib.units import _UNITS, unit_names
                raise ParseError(
                    ("'{0}' after the number {1} is not a unit Fuji knows.\n"
                     "║  Units: {2}\n"
                     "║  If it was math, the operator is missing: {3} * {4}").format(following.value, tok.value, ', '.join(unit_names()), tok.value, following.value),
                    following.line, following.col,
                )
            if tok.type == TokenType.INT:
                return A.IntLiteral(value=content, line=tok.line, col=tok.col)
            return A.FloatLiteral(value=content, line=tok.line, col=tok.col)

        if tok.type == TokenType.STRING:
            self._advance()
            return A.StringLiteral(value=tok.value, line=tok.line, col=tok.col)

        if tok.type == TokenType.INTERP:
            self._advance()
            return self._parse_interpolation(tok)

        if tok.type == TokenType.BOOL:
            self._advance()
            return A.BoolLiteral(value=tok.value == "true", line=tok.line, col=tok.col)

        if tok.type == TokenType.NULL:
            self._advance()
            return A.NullLiteral(line=tok.line, col=tok.col)

        if tok.type == TokenType.IDENT:
            self._advance()
            return A.Identifier(name=tok.value, line=tok.line, col=tok.col)

        # Wildcard in match: _
        if tok.type == TokenType.KEYWORD and tok.value == "_":
            self._advance()
            return A.Identifier(name="_", line=tok.line, col=tok.col)

        # Keywords that also work as identifiers
        if tok.type == TokenType.KEYWORD and tok.value in ("Ok", "Err", "type"):
            self._advance()
            return A.Identifier(name=tok.value, line=tok.line, col=tok.col)

        # Guard pattern: "x ?? return value" uses return as an expression
        if tok.type == TokenType.KEYWORD and tok.value == "return":
            self._advance()
            value = None
            if not self._check(TokenType.RBRACE) and not self._check(TokenType.EOF):
                value = self._parse_expr()
            return A.ReturnStatement(value=value, line=tok.line, col=tok.col)

        # List: [1, 2, 3]
        if tok.type == TokenType.LBRACKET:
            self._advance()
            self._skip_newlines()
            elems = []
            while not self._check(TokenType.RBRACKET):
                elems.append(self._parse_expr())
                self._skip_newlines()
                if not self._match(TokenType.COMMA):
                    break
                self._skip_newlines()   # allows a final comma before a "]" on the next line
            self._expect(TokenType.RBRACKET)
            return A.ListLiteral(elements=elems, line=tok.line, col=tok.col)

        # Tuple: (expr,) or (expr, expr, ...)  |  Grouping: (expr)
        if tok.type == TokenType.LPAREN:
            self._advance()
            if self._match(TokenType.RPAREN):
                return A.TupleLiteral(elements=[], line=tok.line, col=tok.col)
            first = self._parse_expr()
            if self._match(TokenType.COMMA):
                elems = [first]
                while not self._check(TokenType.RPAREN):
                    elems.append(self._parse_expr())
                    if not self._match(TokenType.COMMA):
                        break
                self._expect(TokenType.RPAREN)
                return A.TupleLiteral(elements=elems, line=tok.line, col=tok.col)
            self._expect(TokenType.RPAREN)
            return first

        # Dictionary literal: { "a": 1, "b": 2 }
        if tok.type == TokenType.LBRACE:
            return self._parse_dict_literal()

        # Lambda: |params| expr
        if tok.type == TokenType.PIPE:
            return self._parse_lambda()

        # Nothing above matched: the token can't start an expression
        if tok.type == TokenType.STAR:
            raise ParseError(
                ("Fuji does not have '**'. For powers use fuji.math.pow(base, exponent).\n"
                 "║  Example: import fuji.math  and then  fuji.math.pow(2, 3)  // 8"),
                tok.line, tok.col)
        before, after = self.tokens[self.pos - 1] if self.pos else tok, self._peek()
        glued = before.line == tok.line and before.col + len(str(before.value)) == tok.col
        if tok.type == TokenType.ASSIGN and glued and before.type in (
                TokenType.PLUS, TokenType.MINUS, TokenType.STAR, TokenType.SLASH, TokenType.PERCENT):
            raise ParseError(
                ("Fuji does not have '{0}='.\n"
                 "║  Tip: write the whole thing. For example, x {1}= 1 is x = x {1} 1").format(before.value, before.value),
                before.line, before.col)
        if tok.type == TokenType.PLUS:
            self._error_if_plus_plus(tok)
        if tok.type == TokenType.GT and glued and before.type == TokenType.ASSIGN:
            raise ParseError(
                ("Fuji does not use '=>'.\n"
                 "║  Tip: a short function is |x| x * 2. In match, the arrow is '->'."),
                before.line, before.col)
        if tok.type == TokenType.KEYWORD and tok.value == "fn":
            raise ParseError(
                ("A function without a name, inside an expression, is written with | |.\n"
                 "║  Tip: let double = |x| x * 2"),
                tok.line, tok.col)
        if tok.type == TokenType.KEYWORD and tok.value in ("if", "match"):
            raise ParseError(
                ("In Fuji, '{0}' is a command: it gives no value to store or show.\n"
                 "║  Tip: create the variable first and change it inside the {1}:\n"
                 "║        let r = 0   and, on the next line,   if x > 3 {{ r = 1 }}").format(tok.value, tok.value),
                tok.line, tok.col)
        if tok.type == TokenType.KEYWORD:
            tip = tips.from_command(tok.value)
            if tip:
                raise ParseError("\n║  ".join(tip), tok.line, tok.col)
        if tok.type == TokenType.SEMICOLON:
            # People who come from C, Java or MATLAB try this
            raise ParseError(
                ("Fuji does not use ';': each command goes on its own line.\n"
                 "║  Tip: delete the ';'. If there was another command after it, move that\n"
                 "║  command to the next line."),
                tok.line, tok.col)
        if (tok.type == TokenType.COMMA and before.type == TokenType.INT
                and after.type == TokenType.INT and after.line == tok.line
                and before.col + len(before.value) == tok.col and tok.col + 1 == after.col):
            raise ParseError(
                ("Number with a comma: in Fuji decimals use a dot.\n"
                 "║  Tip: write {0}.{1} instead of {2},{3}").format(before.value, after.value, before.value, after.value),
                tok.line, tok.col)
        raise ParseError(
            ("Did not expect {0} here: this does not start a value.\n"
             "║  Tip: check if something is missing or left over before it, on the same line.").format(_readable(tok)),
            tok.line, tok.col)

    def _parse_interpolation(self, tok: Token) -> A.InterpolatedString:
        """"Hello, {name}": each {expression} already came from the lexer as tokens."""
        parts = []
        for part in tok.value:
            if isinstance(part, str):
                parts.append(part)
                continue
            code = part["code"]
            sub = Parser(part["tokens"])
            try:
                expr = sub._parse_expr()
                sub._skip_newlines()
                if not sub._check(TokenType.EOF):
                    raise ParseError("left over", part["line"], part["col"])
            except ParseError:
                format_ = _python_format(code)
                if format_:
                    name, places = format_
                    if places is not None:
                        tip = (("for {0} decimal place{1}, round with fuji.math.round: "
                                 '"{{fuji.math.round({2}, {3})}}"').format(places, 's' if places != 1 else '', name, places))
                    else:
                        tip = (('write only the value: "{{{0}}}". For decimal places, round '
                                 'with fuji.math.round: "{{fuji.math.round({1}, 2)}}"').format(name, name))
                    raise ParseError(
                        ("'{{{0}}}': Fuji has no format after ':' inside a text.\n"
                         "║  Tip: {1}\n"
                         "║        (fuji.math.round needs import fuji.math at the top of the "
                         "file).").format(code.strip(), tip),
                        part["line"], part["col"]) from None
                raise ParseError(
                    ("'{{{0}}}' inside the text is not a value.\n"
                     "║  Tip: inside a text, {{name}} shows the value of name (a variable or some "
                     "math).\n"
                     '║        To write the brace itself, use {{{{ and }}}}: "{{{{{1}}}}}"').format(code.strip(), code),
                    part["line"], part["col"]) from None
            parts.append(expr)
        return A.InterpolatedString(parts=parts, line=tok.line, col=tok.col)

    def _parse_dict_literal(self) -> A.DictLiteral:
        tok = self._advance()  # {
        pairs = []
        while not self._check(TokenType.RBRACE):
            key = self._parse_expr()
            if not self._check(TokenType.COLON):
                raise ParseError(
                    ("Inside a dictionary, a ':' was expected after the key.\n"
                     "║  Tip: write { key: value } for dictionaries."),
                    key.line, key.col
                )
            self._advance()  # :
            val = self._parse_expr()
            pairs.append((key, val))
            if not self._match(TokenType.COMMA):
                break
        self._expect(TokenType.RBRACE)
        return A.DictLiteral(pairs=pairs, line=tok.line, col=tok.col)

    def _parse_lambda(self) -> A.LambdaExpression:
        tok = self._advance()  # |
        params = []
        while not self._check(TokenType.PIPE):
            pt = self._cur()
            name = self._expect(TokenType.IDENT).value
            type_ann = None
            if self._match(TokenType.COLON):
                type_ann = self._parse_type_annotation()
            params.append(A.Param(name=name, type_ann=type_ann,
                                   line=pt.line, col=pt.col))
            if not self._match(TokenType.COMMA):
                break
        self._expect(TokenType.PIPE)
        if self._check(TokenType.LBRACE):
            body = self._parse_block()
        else:
            body = self._parse_expr(assign=True)
        return A.LambdaExpression(params=params, body=body,
                                   line=tok.line, col=tok.col)
