"""
fuji/conferir_unidades.py — Confere as unidades antes de rodar

Acha as contas com unidade que com certeza vão dar erro (2 m + 3 s, 20 °C * 2,
comparar velocidade com tempo) antes de a primeira linha do programa rodar.
Assim quem está aprendendo não espera o programa andar até a linha 80 para
descobrir um erro que já estava escrito no código.

É conservador de propósito: só acusa quando tem certeza. O que ele não
consegue saber sem rodar (valor vindo de função, de input, de lista...) fica
para a conferência de sempre, durante a execução. Por isso:
  - Segue as variáveis de `let` com os escopos (bloco, função, for), e desiste
    de qualquer nome que seja reatribuído com `=` em algum lugar.
  - Dentro de função, só confia numa variável de fora se ela é criada uma
    única vez no programa (a função pode rodar depois de outro `let`).
  - O que está dentro de `try { ... }` não é conferido (ali o erro pode ser
    de propósito). Nem o corpo de uma função que o try chama, direta ou
    indiretamente: o erro dela também é pego pelo catch.
  - Fora do try, confere o código inteiro, como um compilador: função que
    ninguém chama e `if false { ... }` também. "Certeza" aqui é "essa conta
    dá erro se rodar", e conta errada é bug mesmo que ainda não rode.
"""

from dataclasses import fields, is_dataclass

from .idiomas import t as _t
from . import ast as A
from .stdlib import unidades as U

_NUM = _t("número")          # número sem unidade, com certeza


class _Med:
    """Medida com dimensão conhecida antes de rodar."""
    __slots__ = ("dim", "desloc", "unidade")

    def __init__(self, dim, desloc, unidade):
        self.dim = tuple(dim)
        self.desloc = desloc
        self.unidade = unidade

    def descrever(self):
        return U._descrever(self.dim, self.unidade)


def _valor_literal(no):
    """O número escrito no código (5, -2.5), para a mensagem; senão None."""
    if isinstance(no, (A.IntLiteral, A.FloatLiteral)):
        return U._formatar(no.value)
    if isinstance(no, A.UnaryOp) and no.op == "-" and isinstance(no.operand, (A.IntLiteral, A.FloatLiteral)):
        return U._formatar(-no.operand.value)
    return None


class ErroDeUnidade(Exception):
    def __init__(self, linha, *linhas):
        super().__init__(linhas[0])
        self.linha = linha
        self.linhas = linhas


def _filhos(no):
    if isinstance(no, list):
        for x in no:
            yield from _filhos(x)
    elif isinstance(no, tuple):
        for x in no:
            yield from _filhos(x)
    elif is_dataclass(no):
        yield no


def _todos(no):
    """O nó e tudo o que está dentro dele."""
    for x in _filhos(no):
        yield x
        for _, valor in _campos(x):
            yield from _todos(valor)


def _campos(no):
    for f in fields(no):
        yield f.name, getattr(no, f.name)


class _Conferidor:
    """Anda pelo programa com os escopos (bloco, função), como a execução faria."""

    def __init__(self, programa):
        self.quantos_lets: dict[str, int] = {}
        self.reatribuidas: set[str] = set()
        self._funcoes: dict[str, list] = {}      # nome -> fn/lambda com esse nome
        self._trys: list = []
        self._coletar(programa)
        self._protegidas = self._chamadas_pelo_try()
        self.escopos: list[tuple[dict, bool]] = [({}, False)]   # (nomes, é função?)
        self._ja_vistos: dict[int, object] = {}

    # ── 1ª passada: quantas vezes cada nome é criado ou reatribuído ─────
    def _coletar(self, no):
        if isinstance(no, (list, tuple)):
            for x in no:
                self._coletar(x)
            return
        if not is_dataclass(no):
            return
        if isinstance(no, A.LetStatement):
            self.quantos_lets[no.name] = self.quantos_lets.get(no.name, 0) + 1
            if isinstance(no.value, A.LambdaExpression):
                self._funcoes.setdefault(no.name, []).append(no.value)
        elif isinstance(no, A.AssignExpression) and isinstance(no.target, A.Identifier):
            self.reatribuidas.add(no.target.name)
            if isinstance(no.value, A.LambdaExpression):
                self._funcoes.setdefault(no.target.name, []).append(no.value)
        elif isinstance(no, A.FnDeclaration):
            self._funcoes.setdefault(no.name, []).append(no)
        elif isinstance(no, A.TryCatchStatement):
            self._trys.append(no.try_body)
        for _, valor in _campos(no):
            self._coletar(valor)

    @staticmethod
    def _nomes_usados(no):
        """Nomes que aparecem num trecho (variável, função ou método chamado)."""
        for x in _todos(no):
            if isinstance(x, A.Identifier):
                yield x.name
            elif isinstance(x, A.MemberAccess):
                yield x.member

    def _chamadas_pelo_try(self):
        """ids das funções que podem rodar dentro de um try (direto ou por outra)."""
        pendentes = [n for corpo in self._trys for n in self._nomes_usados(corpo)]
        vistos, protegidas = set(), set()
        while pendentes:
            nome = pendentes.pop()
            if nome in vistos:
                continue
            vistos.add(nome)
            for f in self._funcoes.get(nome, ()):
                protegidas.add(id(f))
                pendentes.extend(self._nomes_usados(f.body))
        return protegidas

    # ── escopos ─────────────────────────────────────────────────────────
    def _abrir(self, funcao=False, nomes=()):
        self.escopos.append(({n: None for n in nomes}, funcao))

    def _fechar(self):
        dentro, _ = self.escopos.pop()
        # Se o bloco não criar escopo de verdade, um let lá dentro pode ter
        # mudado a variável de fora: na dúvida, ela fica desconhecida.
        for nome in dentro:
            for nomes, _ in reversed(self.escopos):
                if nome in nomes:
                    nomes[nome] = None
                    break

    def _procurar(self, nome):
        if nome in self.reatribuidas:
            return None
        passou_funcao = False
        for nomes, funcao in reversed(self.escopos):
            if nome in nomes:
                if passou_funcao and self.quantos_lets.get(nome, 0) != 1:
                    return None     # a função pode rodar depois de outro let com esse nome
                return nomes[nome]
            passou_funcao = passou_funcao or funcao
        return None

    def _definir(self, nome, tipo):
        self.escopos[-1][0][nome] = tipo

    # ── 2ª passada: confere cada conta ──────────────────────────────────
    def conferir(self, no):
        if isinstance(no, (list, tuple)):
            for x in no:
                self.conferir(x)
            return
        if not is_dataclass(no):
            return
        if isinstance(no, A.LetStatement):
            self.conferir(no.value)
            self._definir(no.name, self.tipo(no.value))
            return
        if isinstance(no, A.TryCatchStatement):      # erro ali pode ser de propósito
            self._abrir(nomes=[no.catch_var])
            self.conferir(no.catch_body)
            self._fechar()
            return
        if isinstance(no, A.TypeExtendsStatement):
            return
        if isinstance(no, (A.FnDeclaration, A.LambdaExpression)):
            if isinstance(no, A.FnDeclaration):
                self._definir(no.name, None)
            if id(no) in self._protegidas:      # roda dentro de um try: o erro pode ser de propósito
                return
            self._abrir(funcao=True, nomes=[p.name for p in no.params])
            for p in no.params:
                self.conferir(getattr(p, "default", None))
            self.conferir(no.body)
            self._fechar()
            return
        if isinstance(no, A.ForStatement):
            self.conferir(no.iterable)
            self._abrir(nomes=no.variables or [no.variable])
            self.conferir(no.body)
            self._fechar()
            return
        if isinstance(no, A.WithStatement):
            self.conferir(no.expr)
            self._abrir(nomes=[no.variable] if no.variable else [])
            self.conferir(no.body)
            self._fechar()
            return
        if isinstance(no, A.MatchArm):
            presos = [p.name for p in _filhos(no.pattern) if isinstance(p, A.Identifier)]
            presos += [p.name for p in _todos(no.pattern) if isinstance(p, A.CapturePattern)]
            presos += [p.rest for p in _todos(no.pattern) if isinstance(p, A.ListPattern) and p.rest]
            self._abrir(nomes=presos)
            self.conferir(no.guard)
            self.conferir(no.body)
            self._fechar()
            return
        if isinstance(no, A.Block):
            self._abrir()
            self.conferir(no.stmts)
            self._fechar()
            return
        if isinstance(no, A.ImportStatement):
            if isinstance(no.alias, str):
                self._definir(no.alias, None)
            return
        if isinstance(no, (A.BinaryOp, A.UnaryOp, A.CallExpression, A.UnitLiteral)):
            self.tipo(no)
        for _, valor in _campos(no):
            self.conferir(valor)

    def tipo(self, no):
        chave = id(no)
        if chave in self._ja_vistos:
            return self._ja_vistos[chave]
        t = self._tipo(no)
        self._ja_vistos[chave] = t
        return t

    def _tipo(self, no):
        if isinstance(no, A.UnitLiteral):
            if no.unit not in U._UNIDADES:
                return None
            _, dim = U._UNIDADES[no.unit]
            return _Med(dim, U._DESLOCAMENTO.get(no.unit, 0.0), no.unit)
        if isinstance(no, (A.IntLiteral, A.FloatLiteral)):
            return _NUM
        if isinstance(no, A.Identifier):
            return self._variavel(no.name)
        if isinstance(no, A.UnaryOp):
            t = self.tipo(no.operand)
            return t if no.op == "-" else None
        if isinstance(no, A.BinaryOp):
            return self._binaria(no)
        if isinstance(no, A.CallExpression):
            return self._chamada(no)
        return None

    def _variavel(self, nome):
        return self._procurar(nome)

    def _chamada(self, no):
        callee = no.callee
        if not isinstance(callee, A.MemberAccess) or no.kwargs:
            return None
        # fuji.unidades.medida(80, "km/h")
        if (callee.member in ("medida", "measure") and isinstance(callee.obj, A.MemberAccess)
                and callee.obj.member in ("unidades", "units") and isinstance(callee.obj.obj, A.Identifier)
                and callee.obj.obj.name == "fuji" and len(no.args) == 2
                and isinstance(no.args[1], A.StringLiteral) and no.args[1].value in U._UNIDADES
                and self.tipo(no.args[0]) == _NUM):
            un = no.args[1].value
            return _Med(U._UNIDADES[un][1], U._DESLOCAMENTO.get(un, 0.0), un)
        # x.em("km")
        if (callee.member in ("em", "to") and len(no.args) == 1
                and isinstance(no.args[0], A.StringLiteral) and no.args[0].value in U._UNIDADES):
            origem = self.tipo(callee.obj)
            if not isinstance(origem, _Med):
                return None
            un = no.args[0].value
            dim = U._UNIDADES[un][1]
            if tuple(dim) != origem.dim:
                raise ErroDeUnidade(
                    no.line,
                    _t("Não dá pra converter {0} em {1}.", origem.descrever(), U._descrever(tuple(dim), un)),
                    _t("Dica: só dá pra converter entre unidades do mesmo tipo (ex.: km/h em m/s, "
                       "min em s)."))
            return _Med(dim, U._DESLOCAMENTO.get(un, 0.0), un)
        return None

    def _binaria(self, no):
        e, d = self.tipo(no.left), self.tipo(no.right)
        op = no.op
        med_e, med_d = isinstance(e, _Med), isinstance(d, _Med)
        if not (med_e or med_d):
            return _NUM if (e == _NUM and d == _NUM and op in ("+", "-", "*", "/", "%", "div")) else None
        linha = no.line
        if op in ("+", "-", "<", ">", "<=", ">=", "==", "!="):
            verbo = {"+": _t("somar"), "-": _t("subtrair")}.get(op, _t("comparar"))
            if med_e and med_d and e.dim != d.dim:
                raise ErroDeUnidade(
                    linha,
                    _t("Não dá pra {0} {1} com {2}.", verbo, e.descrever(), d.descrever()),
                    _t("Dica: só dá pra fazer isso com medidas do mesmo tipo. Confira se a conta "
                       "faz sentido."))
            if (med_e and d == _NUM) or (med_d and e == _NUM):
                m = e if med_e else d
                n = _valor_literal(no.right if med_e else no.left)
                if n is None:
                    raise ErroDeUnidade(
                        linha,
                        _t("Não dá pra {0} {1} com um número sem unidade.", verbo, m.descrever()),
                        _t("Dica: escreva a unidade colada no número (ex.: 2 {0}).", m.unidade))
                raise ErroDeUnidade(
                    linha,
                    _t("Não dá pra {0} {1} com um número sem unidade ({2}).", verbo, m.descrever(), n),
                    _t("Dica: escreva a unidade colada no número ({0} {1}). Se o número vem de uma "
                       "variável, crie ela já com unidade, ex.: let x = {2} {3}.",
                       n, m.unidade, n, m.unidade))
            if not (med_e and med_d) or op not in ("+", "-"):
                return None
            if op == "+":
                if e.desloc and d.desloc:
                    raise ErroDeUnidade(
                        linha, _t("Não dá pra somar duas temperaturas."),
                        _t("Dica: 0 °C não é zero de calor. Pra subir a temperatura, some uma "
                           "diferença em K: t + 5 K. Pra média, use fuji.unidades.media([t1, t2])."))
                return d if d.desloc else e
            if e.desloc and d.desloc:
                return _Med(e.dim, 0.0, "K")
            if d.desloc:
                raise ErroDeUnidade(
                    linha, _t("Não dá pra tirar uma temperatura ({0}) de {1}.", d.unidade, e.descrever()),
                    _t("Dica: o que dá é temperatura - diferença (t - 5 K) ou temperatura - "
                       "temperatura (dá a diferença em K)."))
            return e
        if op in ("*", "/"):
            for m in (e, d):
                if isinstance(m, _Med) and m.desloc:
                    raise ErroDeUnidade(
                        linha,
                        _t("Não dá pra {0} temperatura em {1} direto: 0 {2} não é zero de calor.",
                           _t("multiplicar") if op == '*' else _t("dividir"), m.unidade, m.unidade),
                        _t('Dica: converta pra kelvin antes: t.em("K").'))
            if med_e and med_d:
                sinal = 1 if op == "*" else -1
                dim = U._sem_rad(tuple(a + sinal * b for a, b in zip(e.dim, d.dim)))
                if dim == U._SEM_DIMENSAO:
                    return _NUM
                return _Med(dim, 0.0, U._SI_DA_DIMENSAO.get(dim, U._composta(dim)))
            if med_e:
                return e if d == _NUM else None
            if op == "*":
                return d if e == _NUM else None
            if e == _NUM:
                dim = tuple(-x for x in d.dim)
                return _Med(dim, 0.0, U._SI_DA_DIMENSAO.get(dim, U._composta(dim)))
            return None
        if op == "div":
            if med_e and med_d and e.dim == d.dim and not (e.desloc or d.desloc):
                return _NUM
            if (med_e and med_d) or e == _NUM or d == _NUM:
                raise ErroDeUnidade(
                    linha, _t("div com medida só entre duas medidas do mesmo tipo."),
                    _t("Dica: 10 m div 3 m dá 3 (quantas vezes cabe). Pra dividir uma medida por um "
                       "número, use /."))
            return None
        if op == "%":
            raise ErroDeUnidade(
                linha, _t("O resto da divisão (%) não existe para medidas."),
                _t('Dica: use m.valor_em("unidade") % n se precisar do resto de um número.'))
        return None


def conferir(programa) -> "ErroDeUnidade | None":
    """Devolve o primeiro erro de unidade certo do programa, ou None."""
    c = _Conferidor(programa)
    try:
        c.conferir(programa.body)
    except ErroDeUnidade as e:
        return e
    return None
