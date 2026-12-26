"""
fuji/dicas.py — O que dizer a quem chega de outra linguagem

Quem já viu Python, C, JavaScript ou Portugol escreve `def`, `elif`, `var`,
`escreva`. Nenhuma dessas palavras existe na Fuji, e o erro de gramática puro
("esperava ':'") não ajuda. Aqui fica a tradução, num lugar só.
"""

from .idiomas import t as _t
from .idiomas import nomes as _nomes

_LET = ("let", "let x = 3")
_FN = ("fn", _t("fn soma(a, b) { return a + b }"))
_ELSE_IF = ("else if", "if x > 8 { ... } else if x > 5 { ... } else { ... }")
_MATCH = ("match", _t('match x { 1 -> print("um")  _ -> print("outro") }  (um caso por linha)'))
_TYPE = ("type", _t("type Robo { nome: str }"))
_IMPORT = ("import", _t("import fuji.math  e depois  fuji.math.sqrt(16)"))

# Palavra que começa um comando em outra linguagem -> (o da Fuji, exemplo)
_COMANDOS = {
    "var": _LET, "const": _LET, "int": _LET, "float": _LET, "double": _LET,
    "bool": _LET, "boolean": _LET, "string": _LET, "String": _LET, "str": _LET,
    "char": _LET, "auto": _LET, "inteiro": _LET, "real": _LET, "seja": _LET,
    "def": _FN, "function": _FN, "func": _FN, "fun": _FN, "void": _FN,
    "funcao": _FN, "função": _FN, "procedimento": _FN,
    "elif": _ELSE_IF, "elsif": _ELSE_IF, "elseif": _ELSE_IF,
    "senao": ("else", "if x > 5 { ... } else { ... }"),
    "senão": ("else", "if x > 5 { ... } else { ... }"),
    "se": ("if", "if x > 5 { ... }"),
    "enquanto": ("while", "while x < 10 { ... }"),
    "para": ("for", "for i in range(3) { ... }"),
    "foreach": ("for", _t("for item in lista { ... }")),
    "repita": ("for", "for i in range(3) { ... }"),
    "do": ("while", "while x < 10 { ... }"),
    "until": ("while", "while x < 10 { ... }"),
    "switch": _MATCH, "case": _MATCH, "escolha": _MATCH,
    "class": _TYPE, "struct": _TYPE, "classe": _TYPE,
    "from": _IMPORT, "include": _IMPORT, "using": _IMPORT, "require": _IMPORT,
    "retorna": ("return", _t("return a + b")), "retorne": ("return", _t("return a + b")),
    "except": ("catch", _t("try { ... } catch e { ... }")),
    "finally": ("catch", _t("try { ... } catch e { ... }")),
    "lambda": ("|x|", _t("let dobro = |x| x * 2")),
    "print": ("print( )", _t('print("oi")')), "println": ("println( )", _t('println("oi")')),
    "escreva": ("print( )", _t('print("oi")')), "imprima": ("print( )", _t('print("oi")')),
    "echo": ("print( )", _t('print("oi")')),
    "del": (".pop( )", _t('dicionario.pop("chave")  ou  lista.pop()')),
    "assert": (_t("test com esperar"), _t('test "soma" { esperar(1 + 1).ser(2) }')),
}

# Função ou valor que existe em outra linguagem -> dica (linhas)
_NOMES = {
    "True": (_t("Dica: na Fuji é minúsculo: true"),),
    "False": (_t("Dica: na Fuji é minúsculo: false"),),
    "None": (_t("Dica: na Fuji, 'sem valor' é null"),),
    "nil": (_t("Dica: na Fuji, 'sem valor' é null"),),
    "undefined": (_t("Dica: na Fuji, 'sem valor' é null"),),
    "verdadeiro": (_t("Dica: na Fuji é true"),),
    "falso": (_t("Dica: na Fuji é false"),),
    "nulo": (_t("Dica: na Fuji, 'sem valor' é null"),),
    "sorted": (_t("Dica: pra ordenar, use o método da lista: lista.sort()"),),
    "open": (_t('Dica: arquivo fica em fuji.io: import fuji.io  e  fuji.io.read_text("dados.txt")'),),
    "ord": (_t("Dica: pra achar a posição de uma letra, use alfabeto.find(letra)"),),
    "append": (_t("Dica: é um método da lista: lista.append(x)"),),
    "media": (_t("Dica: import fuji.unidades  e  fuji.unidades.media([1, 2, 3])"),),
    "mean": (_t("Dica: import fuji.unidades  e  fuji.unidades.media([1, 2, 3])"),),
}
for _n in ("printf", "escreva", "imprima", "echo", "puts", "mostre"):
    _NOMES[_n] = (_t('Dica: pra mostrar na tela, use print("oi")'),)
for _n in ("leia", "scanf", "readline", "prompt"):
    _NOMES[_n] = (_t('Dica: pra ler do teclado, use input: let nome = input("Nome: ")'),)
for _n in ("string", "String", "texto"):
    _NOMES[_n] = (_t("Dica: pra virar texto, use str(x)"),)

# Nome de outra linguagem -> nome em fuji.math / fuji.unidades
_NO_MATH = {n: n for n in ("abs", "min", "max", "sum", "pow", "sqrt", "floor", "ceil",
                           "round", "exp", "log", "log10")}
_NO_MATH |= {"pi": "PI", "PI": "PI", "soma": "sum", "somar": "sum",
             "potencia": "pow", "arredondar": "round", "maximo": "max", "minimo": "min", "ln": "log"}
_NO_UNIDADES = {"sin": "sen", "sen": "sen", "seno": "sen", "cos": "cos", "cosseno": "cos",
                "tan": "tan", "tangente": "tan", "asin": "arcsen", "arcsin": "arcsen",
                "arcsen": "arcsen", "acos": "arccos", "arccos": "arccos", "atan": "arctan",
                "arctan": "arctan", "atan2": "direcao"}


def _exemplo(nome: str) -> str:
    if nome == "PI":
        return "fuji.math.PI"
    if nome in ("sen", "cos", "tan"):
        return _t("fuji.unidades.{0}(30 grau)", _t(nome))
    if nome in ("arcsen", "arccos", "arctan"):
        return _t("fuji.unidades.{0}(0.5)", _t(nome))
    if nome == "direcao":
        return _t("fuji.unidades.direcao(x, y)")
    args = {"pow": "2, 3", "min": "[1, 2]", "max": "[1, 2]", "sum": "[1, 2]", "round": "x, 2"}
    return f"fuji.math.{nome}({args.get(nome, 'x')})"


def do_comando(palavra: str):
    """`elif` -> linhas da mensagem dizendo o que usar na Fuji; senão None."""
    achado = _COMANDOS.get(palavra) or _COMANDOS.get(palavra.lower())
    if achado is None:
        return None
    certo, exemplo = achado
    if certo.startswith("print"):
        return (_t("'{0}' precisa de parênteses em volta do que vai mostrar.", palavra)
                if palavra in ("print", "println") else _t("A Fuji não tem '{0}': use print( ).", palavra),
                _t("Dica: {0}", exemplo))
    return (_t("A Fuji não tem '{0}': use {1}.", palavra, certo), _t("Exemplo: {0}", exemplo))


def do_nome(nome: str):
    """`sum`, `True`, `sin`... -> linhas da dica; senão None."""
    if nome in _NOMES:
        return _NOMES[nome]
    if nome in _NO_MATH:
        return (_t("Dica: ela fica em fuji.math: ponha import fuji.math no começo e use {0}",
                   _exemplo(_NO_MATH[nome])),)
    if nome in _NO_UNIDADES:
        return (_t("Dica: ela fica em fuji.unidades: ponha import fuji.unidades no começo e use {0}",
                   _exemplo(_NO_UNIDADES[nome])),)
    return None


def do_membro(nome: str, modulo: str, membros):
    """`fuji.math.sin` -> onde a função está, ou o nome parecido, ou a lista."""
    import difflib
    modulo = _nomes.modulo(modulo)
    if modulo == "math" and nome in _NO_UNIDADES:
        return (_t("Dica: fica em fuji.unidades, que recebe ângulo com unidade: {0}",
                   _exemplo(_NO_UNIDADES[nome])),)
    if modulo == "math" and _NO_MATH.get(nome) in membros:
        return (_t("Dica: aqui o nome é {0}: {1}", _NO_MATH[nome], _exemplo(_NO_MATH[nome])),)
    if modulo == "unidades" and _NO_UNIDADES.get(nome) in membros:
        return (_t("Dica: aqui o nome é {0}: {1}", _t(_NO_UNIDADES[nome]), _exemplo(_NO_UNIDADES[nome])),)
    if modulo == "unidades" and nome in _NO_MATH:
        return (_t("Dica: fica em fuji.math: {0}", _exemplo(_NO_MATH[nome])),)
    if nome.lower() in ("sha256", "sha", "md5") and "hash" in membros:
        return (_t('Dica: aqui o nome é hash (é SHA-256): hash("texto")'),)
    if nome.lower() == "led" and "saida" in membros:
        return (_t("Dica: um LED é uma saída: saida(17)"),)
    nomes = _nomes.do_idioma(modulo, [m for m in membros if not m.startswith("_")])
    parecido = difflib.get_close_matches(nome, nomes, n=1, cutoff=0.7)
    if parecido:
        return (_t("Dica: você quis dizer '{0}'?", parecido[0]),)
    if nomes and len(nomes) <= 40:
        return (_t("Dica: o que existe nele: ") + ", ".join(nomes),)
    return (_t("Dica: confira a ortografia do nome."),)


def do_modulo(nome: str):
    """`fuji.cripto` -> o módulo parecido, ou a lista dos que existem."""
    import difflib
    import pkgutil
    from . import stdlib
    nomes = sorted(_nomes.modulo_no_idioma(m.name) for m in pkgutil.iter_modules(stdlib.__path__))
    parecido = ([n for n in nomes if len(nome) >= 3 and n.startswith(nome)]
                or difflib.get_close_matches(nome, nomes, n=1, cutoff=0.6))
    if parecido:
        return _t("Dica: você quis dizer fuji.{0}?", parecido[0])
    if nomes:
        return _t("Dica: os módulos da Fuji são: ") + ", ".join(nomes)
    return _t("Dica: confira o nome do módulo.")
