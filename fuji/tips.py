"""
fuji/tips.py: what to tell people who come from another language

Whoever has seen Python, C or JavaScript writes `def`, `elif`, `var`. None of these
words exist in Fuji, and the bare grammar error ("expected ':'") doesn't help. This is
where the translation lives, all in one place.
"""

from . import legacy as _legacy

_LET = ("let", "let x = 3")
_FN = ("fn", "fn add(a, b) { return a + b }")
_ELSE_IF = ("else if", "if x > 8 { ... } else if x > 5 { ... } else { ... }")
_MATCH = ("match", 'match x { 1 -> print("one")  _ -> print("other") }  (one case per line)')
_TYPE = ("type", "type Robot { name: str }")
_IMPORT = ("import", "import fuji.math  and then  fuji.math.sqrt(16)")

# Word that starts a command in another language -> (the one in Fuji, example)
_COMMANDS = {
    "var": _LET, "const": _LET, "int": _LET, "float": _LET, "double": _LET,
    "bool": _LET, "boolean": _LET, "string": _LET, "String": _LET, "str": _LET,
    "char": _LET, "auto": _LET,
    "def": _FN, "function": _FN, "func": _FN, "fun": _FN, "void": _FN,
    "elif": _ELSE_IF, "elsif": _ELSE_IF, "elseif": _ELSE_IF,
    "foreach": ("for", "for item in list { ... }"),
    "do": ("while", "while x < 10 { ... }"),
    "until": ("while", "while x < 10 { ... }"),
    "switch": _MATCH, "case": _MATCH,
    "class": _TYPE, "struct": _TYPE,
    "from": _IMPORT, "include": _IMPORT, "using": _IMPORT, "require": _IMPORT,
    "except": ("catch", "try { ... } catch e { ... }"),
    "finally": ("catch", "try { ... } catch e { ... }"),
    "lambda": ("|x|", "let double = |x| x * 2"),
    "print": ("print( )", 'print("hi")'), "println": ("println( )", 'println("hi")'),
    "echo": ("print( )", 'print("hi")'),
    "del": (".pop( )", 'dictionary.pop("key")  or  list.pop()'),
    "assert": ("test with expect", 'test "sum" { expect(1 + 1).to_be(2) }'),
}

# Function or value that exists in another language -> tip (lines)
_NAMES = {
    "True": ("Tip: in Fuji it is lowercase: true",),
    "False": ("Tip: in Fuji it is lowercase: false",),
    "None": ("Tip: in Fuji, 'no value' is null",),
    "nil": ("Tip: in Fuji, 'no value' is null",),
    "undefined": ("Tip: in Fuji, 'no value' is null",),
    "sorted": ("Tip: to sort, use the list method: list.sort()",),
    "open": ('Tip: files live in fuji.io: import fuji.io  and  fuji.io.read_text("data.txt")',),
    "ord": ("Tip: to find the position of a letter, use alphabet.find(letter)",),
    "append": ("Tip: it is a list method: list.append(x)",),
    "mean": ("Tip: import fuji.units  and  fuji.units.mean([1, 2, 3])",),
}
for _n in ("printf", "echo", "puts"):
    _NAMES[_n] = ('Tip: to show something on the screen, use print("hi")',)
for _n in ("scanf", "readline", "prompt"):
    _NAMES[_n] = ('Tip: to read from the keyboard, use input: let name = input("Name: ")',)
for _n in ("string", "String"):
    _NAMES[_n] = ("Tip: to turn it into text, use str(x)",)

# Name in another language -> name in fuji.math / fuji.units
_IN_MATH = {n: n for n in ("abs", "min", "max", "sum", "pow", "sqrt", "floor", "ceil",
                           "round", "exp", "log", "log10")}
_IN_MATH |= {"pi": "PI", "PI": "PI", "add": "sum", "power": "pow", "maximum": "max",
             "minimum": "min", "ln": "log"}
_IN_UNITS = {"sin": "sin", "sine": "sin", "cos": "cos", "cosine": "cos", "tan": "tan",
             "tangent": "tan", "asin": "arcsin", "arcsin": "arcsin", "acos": "arccos",
             "arccos": "arccos", "atan": "arctan", "arctan": "arctan", "atan2": "direction"}


def _example(name: str) -> str:
    if name == "PI":
        return "fuji.math.PI"
    if name in ("sin", "cos", "tan"):
        return f"fuji.units.{name}(30 deg)"
    if name in ("arcsin", "arccos", "arctan"):
        return f"fuji.units.{name}(0.5)"
    if name == "direction":
        return "fuji.units.direction(x, y)"
    args = {"pow": "2, 3", "min": "[1, 2]", "max": "[1, 2]", "sum": "[1, 2]", "round": "x, 2"}
    return f"fuji.math.{name}({args.get(name, 'x')})"


def from_command(word: str):
    """`elif` -> lines of the message saying what to use in Fuji; otherwise None."""
    found_one = _COMMANDS.get(word) or _COMMANDS.get(word.lower())
    if found_one is None:
        return None
    right, example = found_one
    if right.startswith("print"):
        return ("'{0}' needs parentheses around what it will show.".format(word)
                if word in ("print", "println") else "Fuji does not have '{0}': use print( ).".format(word),
                "Tip: {0}".format(example))
    return ("Fuji does not have '{0}': use {1}.".format(word, right), "Example: {0}".format(example))


def for_name(name: str):
    """`sum`, `True`, `sin`... -> lines of the tip; otherwise None."""
    if name in _NAMES:
        return _NAMES[name]
    if name in _IN_MATH:
        return ("Tip: it lives in fuji.math: put import fuji.math at the top and use {0}".format(_example(_IN_MATH[name])),)
    if name in _IN_UNITS:
        return ("Tip: it lives in fuji.units: put import fuji.units at the top and use {0}".format(_example(_IN_UNITS[name])),)
    return None


def for_member(name: str, module: str, members):
    """`fuji.math.sin` -> where the function is, or a similar name, or the list."""
    import difflib
    module = _legacy.module(module)
    if module == "math" and name in _IN_UNITS:
        return ("Tip: it lives in fuji.units, which takes an angle with a unit: {0}".format(_example(_IN_UNITS[name])),)
    if module == "math" and _IN_MATH.get(name) in members:
        return ("Tip: here the name is {0}: {1}".format(_IN_MATH[name], _example(_IN_MATH[name])),)
    if module == "units" and _IN_UNITS.get(name) in members:
        return ("Tip: here the name is {0}: {1}".format(_IN_UNITS[name], _example(_IN_UNITS[name])),)
    if module == "units" and name in _IN_MATH:
        return ("Tip: it lives in fuji.math: {0}".format(_example(_IN_MATH[name])),)
    if name.lower() in ("sha256", "sha", "md5") and "hash" in members:
        return ('Tip: here the name is hash (it is SHA-256): hash("text")',)
    if name.lower() == "led" and "output" in members:
        return ("Tip: an LED is an output: output(17)",)
    names = _legacy.current_names(m for m in members if not m.startswith("_"))
    similar = difflib.get_close_matches(name, names, n=1, cutoff=0.7)
    if similar:
        return ("Tip: did you mean '{0}'?".format(similar[0]),)
    if names and len(names) <= 40:
        return ("Tip: what it has: " + ", ".join(names),)
    return ("Tip: check the spelling of the name.",)


def for_module(name: str):
    """`fuji.crypt` -> the similar module, or the list of the ones there are."""
    import difflib
    import pkgutil
    from . import stdlib
    names = sorted(m.name for m in pkgutil.iter_modules(stdlib.__path__))
    similar = ([n for n in names if len(name) >= 3 and n.startswith(name)]
                or difflib.get_close_matches(name, names, n=1, cutoff=0.6))
    if similar:
        return "Tip: did you mean fuji.{0}?".format(similar[0])
    if names:
        return "Tip: the Fuji modules are: " + ", ".join(names)
    return "Tip: check the module name."
