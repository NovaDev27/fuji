"""
fuji/dicas.py — O que dizer a quem chega de outra linguagem

Quem já viu Python, C, JavaScript ou Portugol escreve `def`, `elif`, `var`,
`escreva`. Nenhuma dessas palavras existe na Fuji, e o erro de gramática puro
("esperava ':'") não ajuda. Aqui fica a tradução, num lugar só.
"""

_LET = ("let", "let x = 3")
_FN = ("fn", "fn soma(a, b) { return a + b }")
_ELSE_IF = ("else if", "if x > 8 { ... } else if x > 5 { ... } else { ... }")
_MATCH = ("match", 'match x { 1 -> print("um")  _ -> print("outro") }  (um caso por linha)')
_TYPE = ("type", "type Robo { nome: str }")
_IMPORT = ("import", "import fuji.math  e depois  fuji.math.sqrt(16)")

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
    "foreach": ("for", "for item in lista { ... }"),
    "repita": ("for", "for i in range(3) { ... }"),
    "do": ("while", "while x < 10 { ... }"),
    "until": ("while", "while x < 10 { ... }"),
    "switch": _MATCH, "case": _MATCH, "escolha": _MATCH,
    "class": _TYPE, "struct": _TYPE, "classe": _TYPE,
    "from": _IMPORT, "include": _IMPORT, "using": _IMPORT, "require": _IMPORT,
    "retorna": ("return", "return a + b"), "retorne": ("return", "return a + b"),
    "except": ("catch", "try { ... } catch e { ... }"),
    "finally": ("catch", "try { ... } catch e { ... }"),
    "lambda": ("|x|", "let dobro = |x| x * 2"),
    "print": ("print( )", 'print("oi")'), "println": ("println( )", 'println("oi")'),
    "escreva": ("print( )", 'print("oi")'), "imprima": ("print( )", 'print("oi")'),
    "echo": ("print( )", 'print("oi")'),
    "del": (".pop( )", 'dicionario.pop("chave")  ou  lista.pop()'),
    "assert": ("test com esperar", 'test "soma" { esperar(1 + 1).ser(2) }'),
}

# Função ou valor que existe em outra linguagem -> dica (linhas)
_NOMES = {
    "True": ("Dica: na Fuji é minúsculo: true",),
    "False": ("Dica: na Fuji é minúsculo: false",),
    "None": ("Dica: na Fuji, 'sem valor' é null",),
    "nil": ("Dica: na Fuji, 'sem valor' é null",),
    "undefined": ("Dica: na Fuji, 'sem valor' é null",),
    "verdadeiro": ("Dica: na Fuji é true",),
    "falso": ("Dica: na Fuji é false",),
    "nulo": ("Dica: na Fuji, 'sem valor' é null",),
    "sorted": ("Dica: pra ordenar, use o método da lista: lista.sort()",),
    "open": ("Dica: arquivo fica em fuji.io: import fuji.io  e  fuji.io.read_text(\"dados.txt\")",),
    "ord": ("Dica: pra achar a posição de uma letra, use alfabeto.find(letra)",),
    "append": ("Dica: é um método da lista: lista.append(x)",),
    "media": ("Dica: import fuji.unidades  e  fuji.unidades.media([1, 2, 3])",),
    "mean": ("Dica: import fuji.unidades  e  fuji.unidades.media([1, 2, 3])",),
}
for _n in ("printf", "escreva", "imprima", "echo", "puts", "mostre"):
    _NOMES[_n] = ('Dica: pra mostrar na tela, use print("oi")',)
for _n in ("leia", "scanf", "readline", "prompt"):
    _NOMES[_n] = ('Dica: pra ler do teclado, use input: let nome = input("Nome: ")',)
for _n in ("string", "String", "texto"):
    _NOMES[_n] = ("Dica: pra virar texto, use str(x)",)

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
        return f"fuji.unidades.{nome}(30 grau)"
    if nome in ("arcsen", "arccos", "arctan"):
        return f"fuji.unidades.{nome}(0.5)"
    if nome == "direcao":
        return "fuji.unidades.direcao(x, y)"
    args = {"pow": "2, 3", "min": "[1, 2]", "max": "[1, 2]", "sum": "[1, 2]", "round": "x, 2"}
    return f"fuji.math.{nome}({args.get(nome, 'x')})"


def do_comando(palavra: str):
    """`elif` -> linhas da mensagem dizendo o que usar na Fuji; senão None."""
    achado = _COMANDOS.get(palavra) or _COMANDOS.get(palavra.lower())
    if achado is None:
        return None
    certo, exemplo = achado
    if certo.startswith("print"):
        return (f"'{palavra}' precisa de parênteses em volta do que vai mostrar."
                if palavra in ("print", "println") else f"A Fuji não tem '{palavra}': use print( ).",
                f"Dica: {exemplo}")
    return (f"A Fuji não tem '{palavra}': use {certo}.", f"Exemplo: {exemplo}")


def do_nome(nome: str):
    """`sum`, `True`, `sin`... -> linhas da dica; senão None."""
    if nome in _NOMES:
        return _NOMES[nome]
    if nome in _NO_MATH:
        return (f"Dica: ela fica em fuji.math: ponha import fuji.math no começo e use "
                f"{_exemplo(_NO_MATH[nome])}",)
    if nome in _NO_UNIDADES:
        return (f"Dica: ela fica em fuji.unidades: ponha import fuji.unidades no começo e use "
                f"{_exemplo(_NO_UNIDADES[nome])}",)
    return None


def do_membro(nome: str, modulo: str, membros):
    """`fuji.math.sin` -> onde a função está, ou o nome parecido, ou a lista."""
    import difflib
    if modulo == "math" and nome in _NO_UNIDADES:
        return (f"Dica: fica em fuji.unidades, que recebe ângulo com unidade: "
                f"{_exemplo(_NO_UNIDADES[nome])}",)
    if modulo == "math" and _NO_MATH.get(nome) in membros:
        return (f"Dica: aqui o nome é {_NO_MATH[nome]}: {_exemplo(_NO_MATH[nome])}",)
    if modulo == "unidades" and _NO_UNIDADES.get(nome) in membros:
        return (f"Dica: aqui o nome é {_NO_UNIDADES[nome]}: {_exemplo(_NO_UNIDADES[nome])}",)
    if modulo == "unidades" and nome in _NO_MATH:
        return (f"Dica: fica em fuji.math: {_exemplo(_NO_MATH[nome])}",)
    if nome.lower() in ("sha256", "sha", "md5") and "hash" in membros:
        return ("Dica: aqui o nome é hash (é SHA-256): hash(\"texto\")",)
    if nome.lower() == "led" and "saida" in membros:
        return ("Dica: um LED é uma saída: saida(17)",)
    nomes = sorted(m for m in membros if not m.startswith("_"))
    parecido = difflib.get_close_matches(nome, nomes, n=1, cutoff=0.7)
    if parecido:
        return (f"Dica: você quis dizer '{parecido[0]}'?",)
    if nomes and len(nomes) <= 40:
        return ("Dica: o que existe nele: " + ", ".join(nomes),)
    return ("Dica: confira a ortografia do nome.",)


def do_modulo(nome: str):
    """`fuji.cripto` -> o módulo parecido, ou a lista dos que existem."""
    import difflib
    import pkgutil
    from . import stdlib
    nomes = sorted(m.name for m in pkgutil.iter_modules(stdlib.__path__))
    parecido = ([n for n in nomes if len(nome) >= 3 and n.startswith(nome)]
                or difflib.get_close_matches(nome, nomes, n=1, cutoff=0.6))
    if parecido:
        return f"Dica: você quis dizer fuji.{parecido[0]}?"
    if nomes:
        return "Dica: os módulos da Fuji são: " + ", ".join(nomes)
    return "Dica: confira o nome do módulo."
