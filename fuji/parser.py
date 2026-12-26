"""
fuji/parser.py — Parser da linguagem Fuji
Fase 2: converte lista de tokens em AST.
"""

from typing import Any
from .idiomas import t as _t
from .token import Token, TokenType, KEYWORDS
from . import ast as A
from . import dicas


class ParseError(Exception):
    def __init__(self, msg: str, line: int, col: int):
        super().__init__(
            _t("\n"
               "╔══ ERRO FUJI — Parser ═════════════════════\n"
               "║  {0}\n"
               "║  Linha {1}, Coluna {2}\n"
               "╚═══════════════════════════════════════════", msg, line, col)
        )


_NOME_DO_TOKEN = {
    "LPAREN": "(", "RPAREN": ")", "LBRACKET": "[", "RBRACKET": "]",
    "LBRACE": "{", "RBRACE": "}", "COMMA": ",", "COLON": ":", "SEMICOLON": ";",
    "DOT": ".", "DOTDOT": "..", "ASSIGN": "=", "ARROW": "->", "PIPE": "|",
    "IDENT": _t("um nome"), "STRING": _t("um texto"), "INT": _t("um número"), "FLOAT": _t("um número"),
    "NEWLINE": _t("fim de linha"), "EOF": _t("o fim do arquivo"), "UNIT": _t("uma unidade"),
}


def _formato_do_python(codigo: str):
    """'x:.2f' (formato do Python dentro da chave) → ('x', 2); senão None."""
    import re
    m = re.fullmatch(r"\s*([A-Za-z_][\w.]*)\s*:\s*([<>^=]?[+\- ]?#?0?\d*[,_]?(?:\.(\d+))?[bcdeEfFgGnosxX%]?)\s*",
                     codigo)
    # Só número depois do ':' ({a: 1}) é mais provável dicionário que formato.
    if not m or not m.group(2) or m.group(2).isdigit():
        return None
    return m.group(1), (int(m.group(3)) if m.group(3) else None)


def _legivel(tok) -> str:
    if tok.type == TokenType.EOF:
        return _t("o fim do arquivo")
    if tok.type == TokenType.NEWLINE:
        return _t("o fim da linha")
    if tok.type == TokenType.INTERP:      # o valor é a lista de partes: mostra o texto como foi escrito
        texto = "".join(p.replace("{", "{{").replace("}", "}}") if isinstance(p, str)
                        else "{" + p["codigo"] + "}" for p in tok.value)
        return f"'{texto}'"
    return f"'{tok.value}'"


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos    = 0
        self._negativo = False   # um "-" colado num número literal (ver _parse_unary)

    # ── Utilitários ──────────────────────────────────────────────────────────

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
            expected = value if value else _NOME_DO_TOKEN.get(ttype.name, ttype.name.lower())
            from .stdlib.unidades import _UNIDADES
            simbolo = bool(value) or len(expected) <= 2
            exp_txt = f"'{expected}'" if simbolo else expected
            dica = (_t("║  Dica: verifique se não faltou um '{0}' antes desta linha.", expected)
                    if simbolo else
                    _t("║  Dica: aqui a Fuji esperava {0}.", expected))
            if (expected in ("]", ")") and tok.type in (TokenType.INT, TokenType.FLOAT, TokenType.STRING,
                                                        TokenType.IDENT, TokenType.BOOL, TokenType.NULL)):
                dica = _t("║  Dica: faltou uma vírgula entre os itens? Ex.: [1, 2] ou f(a, b).")
            if tok.type in (TokenType.IDENT, TokenType.UNIT) and tok.value in _UNIDADES:
                dica += (_t("\n"
                            "║  Se '{0}' era unidade: ela só cola num número escrito no código, "
                            "como 2 {1}. Pra uma variável x, use x * 1 {2}.",
                            tok.value, tok.value, tok.value))
            especial = self._dica_do_esperado(expected, tok)
            if especial:
                raise ParseError(especial, tok.line, tok.col)
            raise ParseError(
                _t("Esperava {0}, mas encontrei {1}.\n", exp_txt, _legivel(tok)) + dica,
                tok.line, tok.col
            )
        return self._advance()

    def _dica_do_esperado(self, esperado: str, tok: Token) -> str | None:
        """Mensagem inteira pros tropeços de quem vem de outra linguagem."""
        antes = self.tokens[self.pos - 1] if self.pos else tok
        linha_da_divisao = getattr(self.tokens[-1], "div_suspeita", 0)
        if esperado in (")", "]") and linha_da_divisao and linha_da_divisao <= tok.line:
            return (_t("O '//' da linha {0} começa um comentário e apagou o resto dela, com o '{1}' "
                       "junto.\n"
                       "║  Dica: divisão inteira na Fuji é div: 7 div 2 dá 3.", linha_da_divisao, esperado))
        if tok.type == TokenType.PIPE and self._peek().type == TokenType.PIPE:
            return (_t("A Fuji não usa '||' pra \"ou\": use or.\n║  Dica: if x < 3 or x > 10 { ... }"))
        if (antes.type == TokenType.IDENT and antes.value in ("f", "r")
                and tok.type in (TokenType.STRING, TokenType.INTERP)):
            return (_t("A Fuji não usa o '{0}' antes das aspas.\n"
                       '║  Dica: o texto comum já aceita valor entre chaves: "valor: {x}"', antes.value))
        if tok.type == TokenType.IDENT and tok.value == "em":
            return (_t('Pra converter, a Fuji usa .em() com a unidade entre aspas.\n║  Dica: v.em("km/h")'))
        if esperado == "{" and tok.type == TokenType.COLON:
            return (_t("A Fuji não usa ':' pra abrir um bloco: use chaves { }.\n"
                       "║  Dica: if x > 3 { print(x) }"))
        if esperado == "{" and tok.type == TokenType.DOTDOT:
            return (_t("A Fuji não usa '..' no for: use range.\n"
                       "║  Dica: for i in range(1, 4) { ... } passa por 1, 2 e 3 (o último fica de "
                       "fora)"))
        if esperado == "]" and tok.type == TokenType.KEYWORD and tok.value == "for":
            return (_t("A Fuji não monta lista com for dentro de [ ].\n"
                       "║  Dica: use map: [1, 2, 3].map(|x| x * 2)"))
        if esperado == "->" and tok.type == TokenType.ASSIGN:
            return (_t("No match, a seta é '->'.\n"
                       '║  Dica: match x { 1 -> print("um")  _ -> print("outro") }  (um caso por '
                       "linha)"))
        if esperado == _t("um nome") and antes.type == TokenType.KEYWORD:
            if tok.type in (TokenType.INT, TokenType.FLOAT):
                return (_t("Nome não pode começar com número ('{0}...').\n"
                           "║  Dica: ponha o número no fim: x2", tok.value))
            if tok.type in (TokenType.KEYWORD, TokenType.BOOL, TokenType.NULL):
                return (_t("'{0}' é uma palavra da própria Fuji e não pode ser nome.\n"
                           "║  Dica: escolha outro, ex.: {1}_1", tok.value, tok.value))
        if esperado == "=" and antes.type == TokenType.IDENT:
            if tok.type == TokenType.MINUS:
                return (_t("Nome não pode ter '-'.\n"
                           "║  Dica: use _ no lugar: let {0}_{1} = ...", antes.value, self._peek().value))
            if tok.type in (TokenType.NEWLINE, TokenType.EOF):
                return (_t("Faltou o valor de '{0}'.\n"
                           "║  Dica: toda variável nasce com um valor: let {1} = 0",
                           antes.value, antes.value))
        return None

    def _conferir_fim_do_comando(self, stmt) -> None:
        """Sobrou coisa na mesma linha que não faz nada sozinha?

        `print "oi"` virava dois comandos, `print` e `"oi"`, e o programa não
        mostrava nada nem reclamava. Só acusa o que nunca serve pra nada: um
        nome solto seguido de outra coisa, ou um valor solto depois do comando.
        """
        antes, tok = self.tokens[self.pos - 1], self._cur()
        if antes.type == TokenType.NEWLINE or tok.type in (
                TokenType.NEWLINE, TokenType.EOF, TokenType.RBRACE, TokenType.SEMICOLON):
            return
        solto = stmt.expr if isinstance(stmt, A.ExprStatement) else None
        if isinstance(solto, A.Identifier):
            if tok.type == TokenType.COLON:      # `else:` e parecidos caem no erro de sempre
                return
            dica = dicas.do_comando(solto.name)
            if dica is None:
                certo = solto.name.lower()
                if certo != solto.name and certo in KEYWORDS:
                    dica = (_t("'{0}' com maiúscula não existe: na Fuji é '{1}'.", solto.name, certo),
                            _t("Dica: todas as palavras da Fuji são minúsculas."))
                else:
                    dica = (_t("Não entendi '{0}' seguido de {1}.", solto.name, _legivel(tok)),
                            _t("Dica: se é uma conta, falta o operador (+, -, *, /). Se é uma "
                               "função, use parênteses: {0}(...)", solto.name))
            raise ParseError("\n║  ".join(dica), solto.line, solto.col)
        if tok.type == TokenType.PIPE and self._peek().type == TokenType.PIPE:
            raise ParseError(self._dica_do_esperado("", tok), tok.line, tok.col)
        if tok.type in (TokenType.STRING, TokenType.INTERP, TokenType.INT, TokenType.FLOAT,
                        TokenType.BOOL, TokenType.NULL, TokenType.UNIT):
            raise ParseError(
                _t("Sobrou {0} no fim da linha, e sozinho ele não faz nada.\n"
                   "║  Dica: falta um operador (+, -, *, /) ou uma vírgula antes dele?", _legivel(tok)),
                tok.line, tok.col)

    def _kw(self, kw: str) -> bool:
        return self._check(TokenType.KEYWORD, kw)

    def _expect_kw(self, kw: str) -> Token:
        return self._expect(TokenType.KEYWORD, kw)

    # ── Programa ──────────────────────────────────────────────────────────────

    def parse(self) -> A.Program:
        stmts = []
        while not self._check(TokenType.EOF):
            stmt = self._parse_statement()
            if stmt is not None:
                stmts.append(stmt)
        return A.Program(body=stmts)

    # ── Statements ───────────────────────────────────────────────────────────

    def _parse_statement(self) -> A.Statement:
        stmt = self._parse_um_comando()
        if stmt is not None:
            self._conferir_fim_do_comando(stmt)
        return stmt

    def _parse_um_comando(self) -> A.Statement:
        self._skip_newlines()
        if self._check(TokenType.EOF):
            return None
        tok = self._cur()

        # Decorators: @expr antes de fn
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
                self._advance()  # consome async
                fn_decl = self._parse_fn()
                fn_decl.is_async = True
                return fn_decl

        # pub fn / pub type / pub let
        if tok.type == TokenType.KEYWORD and tok.value == "pub":
            next_tok = self._peek()
            if next_tok.type == TokenType.KEYWORD and next_tok.value in ("fn", "type", "let"):
                self._advance()  # consome pub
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

        return A.ExprStatement(expr=self._parse_expr(), line=tok.line, col=tok.col)

    def _parse_decorators(self) -> list:
        decors = []
        while self._check(TokenType.AT):
            self._advance()  # consome @
            # a expressão após @ pode ser app.route("/hello")
            expr = self._parse_expr()
            decors.append(expr)
        return decors

    def _parse_decorator_fallback(self, decorators: list) -> A.ExprStatement:
        # Se @ não for seguido de fn, reconstitui como expressão
        # Exemplo: @decorator isolado (não suportado por enquanto)
        raise ParseError(
            _t("Decorator '@' deve ser seguido de uma declaração 'fn'."),
            decorators[0].line, decorators[0].col
        )

    def _parse_let(self) -> A.LetStatement:
        tok = self._expect_kw("let")
        mutable = True
        if self._kw("imut") or self._kw("immut"):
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
        self._advance()  # consome extends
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
                    _t("Dentro de 'type ... extends' são permitidos apenas 'let' e 'fn'.\n"
                       "║  Encontrado: '{0}'.", tok2.value),
                    tok2.line, tok2.col
                )
        self._expect(TokenType.RBRACE)
        return A.TypeExtendsStatement(
            name=name, base_path=path, body=body,
            line=tok.line, col=tok.col
        )

    def _parse_let_in_extends(self) -> A.LetStatement:
        # let x = expr (sem type_ann) — usado no corpo de type extends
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
            self._match(TokenType.COMMA)   # vírgula entre campos é opcional
            self._skip_newlines()
        self._expect(TokenType.RBRACE)
        return A.TypeDeclaration(name=name, fields=fields, line=tok.line, col=tok.col)

    def _parse_if(self) -> A.IfStatement:
        tok  = self._expect_kw("if")
        cond = self._parse_expr()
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
        nomes = [self._expect(TokenType.IDENT).value]
        while self._match(TokenType.COMMA):          # for chave, valor in d
            nome_tok = self._expect(TokenType.IDENT)
            if nome_tok.value in nomes and nome_tok.value != "_":
                raise ParseError(
                    _t("O nome '{0}' aparece duas vezes no mesmo for.\n"
                       "║  Dica: cada parte precisa de um nome diferente: for chave, valor in d.\n"
                       "║        Se não vai usar uma das partes, chame de _ (for _, valor in d).",
                       nome_tok.value),
                    nome_tok.line, nome_tok.col)
            nomes.append(nome_tok.value)
        self._expect_kw("in")
        it   = self._parse_expr()
        body = self._parse_block()
        return A.ForStatement(variable=nomes[0], iterable=it, body=body,
                               variables=nomes if len(nomes) > 1 else None,
                               line=tok.line, col=tok.col)

    def _check_condition(self, cond, palavra: str) -> None:
        """Um '=' sozinho na condição quase sempre é '==' escrito errado."""
        if isinstance(cond, A.AssignExpression):
            raise ParseError(
                _t("Na condição do '{0}' tem um '=' só, que guarda um valor.\n"
                   "║  Para comparar, use dois: '=='. Exemplo: {1} x == 2 { ... }", palavra, palavra),
                cond.line, cond.col
            )

    def _parse_while(self) -> A.WhileStatement:
        tok  = self._expect_kw("while")
        cond = self._parse_expr()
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
        while self.tokens[i].type == TokenType.NEWLINE:   # `return` sozinho antes do }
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
            # o último braço pode terminar num bloco { }: sobra a quebra de
            # linha antes do } do match, e ela não é outro braço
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
                body = self._parse_expr()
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

        # Ok(v) / Err(e): desembrulha o resultado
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
            return self._parse_import_arquivo(tok)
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

    def _parse_import_arquivo(self, tok) -> A.ImportStatement:
        """import "pecas/motor.fj" as motor"""
        arquivo = self._advance().value
        if not self._kw("as"):
            raise ParseError(_t("Falta dar um nome para o arquivo importado.\n"
                                '║  Exemplo: import "{0}" as pecas', arquivo), tok.line, tok.col)
        self._advance()
        alias = self._expect(TokenType.IDENT).value
        return A.ImportStatement(path=arquivo, alias=alias, line=tok.line, col=tok.col)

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
        if self._kw("para"):                    # impl Forma para Bola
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
        # Lista: [int]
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
        name     = self._expect(TokenType.IDENT).value
        nullable = bool(self._match(TokenType.QUESTION))
        return A.TypeAnnotation(name=name, nullable=nullable,
                                 line=tok.line, col=tok.col)

    def _parse_type_annotation_opt(self) -> A.TypeAnnotation | None:
        if self._check(TokenType.COLON):
            self._advance()
            return self._parse_type_annotation()
        return None

    # ── Expressions (Pratt parser) ────────────────────────────────────────────

    def _parse_expr(self, min_prec: int = 0) -> A.Expression:
        self._skip_newlines()
        left = self._parse_unary()

        while True:
            tok = self._cur()

            # Atribuição: x = expr
            if tok.type == TokenType.ASSIGN and min_prec == 0:
                self._advance()
                right = self._parse_expr(0)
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

    def _binary_prec(self, tok: Token) -> int:
        if tok.type in (TokenType.OR,):                 return 1
        if tok.type in (TokenType.AND,):                return 2
        if tok.type in (TokenType.EQ, TokenType.NEQ):   return 3
        if tok.type in (TokenType.LT, TokenType.GT,
                        TokenType.LTE, TokenType.GTE):  return 4
        if tok.type in (TokenType.PLUS, TokenType.MINUS):return 5
        if tok.type in (TokenType.STAR, TokenType.SLASH,
                        TokenType.PERCENT):              return 6
        # keyword ops
        if tok.type == TokenType.KEYWORD and tok.value == "div":
            return 6
        if tok.type == TokenType.KEYWORD and tok.value in ("and", "or", "in"):
            return 2 if tok.value != "in" else 4
        return -1

    def _parse_unary(self) -> A.Expression:
        self._skip_newlines()
        tok = self._cur()
        if tok.type == TokenType.MINUS and self._peek().type in (TokenType.INT, TokenType.FLOAT):
            # -40 C é um número só: o "-" vem antes de .em(), não depois
            # (com °C isso muda o resultado: (-40 C).em("F") ≠ -(40 C).em("F")).
            self._advance()
            self._negativo = True
            return self._parse_postfix()
        if tok.type == TokenType.MINUS:
            self._erro_se_mais_mais(tok)
            self._advance()
            return A.UnaryOp(op="-", operand=self._parse_unary(),
                              line=tok.line, col=tok.col)
        if self._kw("not"):
            self._advance()
            return A.UnaryOp(op="not", operand=self._parse_unary(),
                              line=tok.line, col=tok.col)
        if self._kw("await"):
            self._advance()
            return A.AwaitExpression(expr=self._parse_unary(),
                                      line=tok.line, col=tok.col)
        return self._parse_postfix()

    def _erro_se_mais_mais(self, tok: Token) -> None:
        """x++ e x-- de C: o segundo sinal colado no primeiro, e nada depois."""
        antes, depois = self.tokens[self.pos - 1] if self.pos else tok, self._peek()
        if (antes.type == tok.type and antes.line == tok.line and antes.col + 1 == tok.col
                and depois.type in (TokenType.NEWLINE, TokenType.EOF, TokenType.RBRACE,
                                    TokenType.RPAREN, TokenType.SEMICOLON)):
            s = tok.value
            raise ParseError(
                _t("A Fuji não tem '{0}{1}'.\n║  Dica: escreva a conta inteira: x = x {2} 1", s, s, s),
                antes.line, antes.col)

    def _parse_postfix(self) -> A.Expression:
        expr = self._parse_primary()

        while True:
            self._skip_newlines()
            tok = self._cur()

            # Chamada de função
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
                        kw_tok = self._advance()  # nome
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

            # Acesso a membro: . ou ?.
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

            # Propagação de Result: expr?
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
            valor = int(tok.value, 0) if tok.type == TokenType.INT else float(tok.value)
            if self._negativo:
                valor = -valor
                self._negativo = False
            seguinte = self._cur()
            if seguinte.type == TokenType.UNIT:
                self._advance()
                from .stdlib.unidades import _UNIDADES
                barra, nome = self._cur(), self._peek()
                if (barra.type == TokenType.SLASH and nome.type in (TokenType.IDENT, TokenType.UNIT)
                        and f"{seguinte.value}/{nome.value}" in _UNIDADES):
                    composta = f"{seguinte.value}/{nome.value}"
                    raise ParseError(
                        _t("Unidade composta vai sem espaço: {0} {1}\n"
                           "║  Com espaço, '{2} / {3}' vira divisão pela variável '{4}'.\n"
                           "║  Se era mesmo essa divisão, use parênteses: ({5} {6}) / {7}",
                           tok.value, composta, seguinte.value, nome.value, nome.value, tok.value, seguinte.value, nome.value),
                        barra.line, barra.col,
                    )
                return A.UnitLiteral(value=valor, unit=seguinte.value,
                                     line=tok.line, col=tok.col)
            if seguinte.type == TokenType.IDENT and seguinte.line == tok.line:
                from .stdlib.unidades import _UNIDADES, unidades_do_idioma
                raise ParseError(
                    _t("'{0}' depois do número {1} não é uma unidade que a Fuji conhece.\n"
                       "║  Unidades: {2}\n"
                       "║  Se era uma conta, falta o operador: {3} * {4}",
                       seguinte.value, tok.value, ', '.join(unidades_do_idioma()), tok.value, seguinte.value),
                    seguinte.line, seguinte.col,
                )
            if tok.type == TokenType.INT:
                return A.IntLiteral(value=valor, line=tok.line, col=tok.col)
            return A.FloatLiteral(value=valor, line=tok.line, col=tok.col)

        if tok.type == TokenType.STRING:
            self._advance()
            return A.StringLiteral(value=tok.value, line=tok.line, col=tok.col)

        if tok.type == TokenType.INTERP:
            self._advance()
            return self._parse_interpolacao(tok)

        if tok.type == TokenType.BOOL:
            self._advance()
            return A.BoolLiteral(value=tok.value == "true", line=tok.line, col=tok.col)

        if tok.type == TokenType.NULL:
            self._advance()
            return A.NullLiteral(line=tok.line, col=tok.col)

        if tok.type == TokenType.IDENT:
            self._advance()
            return A.Identifier(name=tok.value, line=tok.line, col=tok.col)

        # Wildcard em match: _
        if tok.type == TokenType.KEYWORD and tok.value == "_":
            self._advance()
            return A.Identifier(name="_", line=tok.line, col=tok.col)

        # Palavras-chave que tambem funcionam como identificadores
        if tok.type == TokenType.KEYWORD and tok.value in ("Ok", "Err", "esperar", "type"):
            self._advance()
            return A.Identifier(name=tok.value, line=tok.line, col=tok.col)

        # Guard pattern: "x ?? return valor" — return como expressão
        if tok.type == TokenType.KEYWORD and tok.value == "return":
            self._advance()
            value = None
            if not self._check(TokenType.RBRACE) and not self._check(TokenType.EOF):
                value = self._parse_expr()
            return A.ReturnStatement(value=value, line=tok.line, col=tok.col)

        # Lista: [1, 2, 3]
        if tok.type == TokenType.LBRACKET:
            self._advance()
            self._skip_newlines()
            elems = []
            while not self._check(TokenType.RBRACKET):
                elems.append(self._parse_expr())
                self._skip_newlines()
                if not self._match(TokenType.COMMA):
                    break
                self._skip_newlines()   # permite vírgula final antes de "]" na linha de baixo
            self._expect(TokenType.RBRACKET)
            return A.ListLiteral(elements=elems, line=tok.line, col=tok.col)

        # Tupla: (expr,) ou (expr, expr, ...)  |  Agrupamento: (expr)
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

        # Dicionário literal: { "a": 1, "b": 2 }
        if tok.type == TokenType.LBRACE:
            return self._parse_dict_literal()

        # Lambda: |params| expr
        if tok.type == TokenType.PIPE:
            return self._parse_lambda()

        # Nada acima casou: o token não pode começar uma expressão
        if tok.type == TokenType.STAR:
            raise ParseError(
                _t("A Fuji não tem '**'. Pra potência use fuji.math.pow(base, expoente).\n"
                   "║  Exemplo: import fuji.math  e depois  fuji.math.pow(2, 3)  // 8"),
                tok.line, tok.col)
        antes, depois = self.tokens[self.pos - 1] if self.pos else tok, self._peek()
        colado = antes.line == tok.line and antes.col + len(str(antes.value)) == tok.col
        if tok.type == TokenType.ASSIGN and colado and antes.type in (
                TokenType.PLUS, TokenType.MINUS, TokenType.STAR, TokenType.SLASH, TokenType.PERCENT):
            raise ParseError(
                _t("A Fuji não tem '{0}='.\n"
                   "║  Dica: escreva a conta inteira: x = x {1} 2", antes.value, antes.value),
                antes.line, antes.col)
        if tok.type == TokenType.PLUS:
            self._erro_se_mais_mais(tok)
        if tok.type == TokenType.GT and colado and antes.type == TokenType.ASSIGN:
            raise ParseError(
                _t("A Fuji não usa '=>'.\n║  Dica: função curta é |x| x * 2. No match, a seta é '->'."),
                antes.line, antes.col)
        if tok.type == TokenType.KEYWORD and tok.value == "fn":
            raise ParseError(
                _t("Função sem nome, dentro de uma conta, se escreve com | |.\n"
                   "║  Dica: let dobro = |x| x * 2"),
                tok.line, tok.col)
        if tok.type == TokenType.KEYWORD and tok.value in ("if", "match"):
            raise ParseError(
                _t("Na Fuji, '{0}' é um comando: não devolve valor pra guardar ou mostrar.\n"
                   "║  Dica: crie a variável antes e mude dentro do {1}:\n"
                   "║        let r = 0   e, na linha de baixo,   if x > 3 { r = 1 }", tok.value, tok.value),
                tok.line, tok.col)
        if tok.type == TokenType.KEYWORD:
            dica = dicas.do_comando(tok.value)
            if dica:
                raise ParseError("\n║  ".join(dica), tok.line, tok.col)
        if tok.type == TokenType.SEMICOLON:
            # Quem vem de C, Java ou MATLAB tenta (achado da Aeri no teste da 1.0.2)
            raise ParseError(
                _t("A Fuji não usa ';': cada comando vai na sua própria linha.\n"
                   "║  Dica: apague o ';'. Se tinha outro comando depois dele, passe esse\n"
                   "║  comando para a linha de baixo."),
                tok.line, tok.col)
        if (tok.type == TokenType.COMMA and antes.type == TokenType.INT
                and depois.type == TokenType.INT and depois.line == tok.line
                and antes.col + len(antes.value) == tok.col and tok.col + 1 == depois.col):
            raise ParseError(
                _t("Número com vírgula: na Fuji o decimal é com ponto.\n"
                   "║  Dica: escreva {0}.{1} em vez de {2},{3}",
                   antes.value, depois.value, antes.value, depois.value),
                tok.line, tok.col)
        raise ParseError(
            _t("Não esperava {0} aqui: isso não começa um valor.\n"
               "║  Dica: confira se não sobrou ou faltou algo antes, na mesma linha.", _legivel(tok)),
            tok.line, tok.col)

    def _parse_interpolacao(self, tok: Token) -> A.InterpolatedString:
        """"Olá, {nome}": cada {conta} já veio em tokens do lexer."""
        partes = []
        for parte in tok.value:
            if isinstance(parte, str):
                partes.append(parte)
                continue
            codigo = parte["codigo"]
            sub = Parser(parte["tokens"])
            try:
                expr = sub._parse_expr()
                sub._skip_newlines()
                if not sub._check(TokenType.EOF):
                    raise ParseError("sobrou", parte["line"], parte["col"])
            except ParseError:
                formato = _formato_do_python(codigo)
                if formato:
                    nome, casas = formato
                    if casas is not None:
                        dica = (_t("pra {0} casa{1} {2}, arredonde com fuji.math.round: "
                                   '"{fuji.math.round({3}, {4})}"',
                                   casas, 's' if casas != 1 else '', _t("decimais") if casas != 1 else _t("decimal"), nome, casas))
                    else:
                        dica = (_t('escreva só o valor: "{{0}}". Pra casas decimais, arredonde com '
                                   'fuji.math.round: "{fuji.math.round({1}, 2)}"', nome, nome))
                    raise ParseError(
                        _t("'{{0}}': a Fuji não tem formato depois de ':' dentro do texto.\n"
                           "║  Dica: {1}\n"
                           "║        (o fuji.math.round precisa de import fuji.math no começo do "
                           "arquivo).", codigo.strip(), dica),
                        parte["line"], parte["col"]) from None
                raise ParseError(
                    _t("'{{0}}' dentro do texto não é um valor.\n"
                       "║  Dica: dentro do texto, {nome} mostra o valor de nome (uma variável ou "
                       "conta).\n"
                       '║        Pra escrever a chave mesmo, use {{ e }}: "{{{1}}}"',
                       codigo.strip(), codigo),
                    parte["line"], parte["col"]) from None
            partes.append(expr)
        return A.InterpolatedString(parts=partes, line=tok.line, col=tok.col)

    def _parse_dict_literal(self) -> A.DictLiteral:
        tok = self._advance()  # consome {
        pairs = []
        while not self._check(TokenType.RBRACE):
            key = self._parse_expr()
            if not self._check(TokenType.COLON):
                raise ParseError(
                    _t("Dentro de dicionário literal, esperava ':' após a chave.\n"
                       "║  Dica: use a sintaxe { chave: valor } para dicionários."),
                    key.line, key.col
                )
            self._advance()  # consome :
            val = self._parse_expr()
            pairs.append((key, val))
            if not self._match(TokenType.COMMA):
                break
        self._expect(TokenType.RBRACE)
        return A.DictLiteral(pairs=pairs, line=tok.line, col=tok.col)

    def _parse_lambda(self) -> A.LambdaExpression:
        tok = self._advance()  # consome |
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
            body = self._parse_expr()
        return A.LambdaExpression(params=params, body=body,
                                   line=tok.line, col=tok.col)
