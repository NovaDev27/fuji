"""
fuji/unit_check.py: checks the units before running

Finds the unit math that will certainly fail (2 m + 3 s, 20 °C * 2, comparing
a speed with a time) before the first line of the program runs. That way a
student does not have to wait for the program to reach line 80 to find a
mistake that was already written in the code.

It is cautious on purpose: it only complains when it is certain. What it can't
know without running (a value from a function, from input, from a list...) is left
for the usual check at run time. That is why:
  - It follows the variables of `let` through the scopes (block, function, for),
    and gives up on any name that is reassigned with `=` anywhere.
  - Inside a function it only trusts an outer variable that is created exactly
    once in the program (the function may run after another `let`).
  - What is inside `try { ... }` is not checked (the error may be there on
    purpose). Neither is the body of a function the try calls, directly or
    indirectly: its error is caught as well.
  - Outside try it checks all the code, like a compiler: also a function nobody
    calls and `if false { ... }`. "Certain" here means "this math fails if it
    runs", and wrong math is a bug even if it does not run yet.
"""

from dataclasses import fields, is_dataclass

from . import ast as A
from . import legacy as _legacy
from .stdlib import units as U

_OLD_MEASURE = [old for old, name in _legacy.FUNCTIONS["units"].items() if name == "measure"]

_NUM = "number"          # a number with no unit, for certain


class _Meas:
    """A measure whose dimension is known before running."""
    __slots__ = ("dim", "offset", "unit")

    def __init__(self, dim, offset, unit_of):
        self.dim = tuple(dim)
        self.offset = offset
        self.unit = unit_of

    def describe(self):
        return U._describe(self.dim, self.unit)


def _literal_value(node):
    """The number written in the code (5, -2.5), for the message; otherwise None."""
    if isinstance(node, (A.IntLiteral, A.FloatLiteral)):
        return U._format(node.value)
    if isinstance(node, A.UnaryOp) and node.op == "-" and isinstance(node.operand, (A.IntLiteral, A.FloatLiteral)):
        return U._format(-node.operand.value)
    return None


class UnitError(Exception):
    def __init__(self, line, *lines):
        super().__init__(lines[0])
        self.line = line
        self.lines = lines


def _children(node):
    if isinstance(node, list):
        for x in node:
            yield from _children(x)
    elif isinstance(node, tuple):
        for x in node:
            yield from _children(x)
    elif is_dataclass(node):
        yield node


def _all(node):
    """The node and everything inside it."""
    for x in _children(node):
        yield x
        for _, value in _fields(x):
            yield from _all(value)


def _fields(node):
    for f in fields(node):
        yield f.name, getattr(node, f.name)


class _Checker:
    """Walks through the program with its scopes (block, function), as running it would."""

    def __init__(self, program):
        self.let_count: dict[str, int] = {}
        self.reassigned: set[str] = set()
        self._functions: dict[str, list] = {}      # name -> fn/lambda with that name
        self._trys: list = []
        self._collect(program)
        self._protected = self._called_from_try()
        self.scopes: list[tuple[dict, bool]] = [({}, False)]   # (names, is it a function?)
        self._seen: dict[int, object] = {}

    # ── First pass: how many times each name is created or reassigned ───
    def _collect(self, node):
        if isinstance(node, (list, tuple)):
            for x in node:
                self._collect(x)
            return
        if not is_dataclass(node):
            return
        if isinstance(node, A.LetStatement):
            self.let_count[node.name] = self.let_count.get(node.name, 0) + 1
            if isinstance(node.value, A.LambdaExpression):
                self._functions.setdefault(node.name, []).append(node.value)
        elif isinstance(node, A.AssignExpression) and isinstance(node.target, A.Identifier):
            self.reassigned.add(node.target.name)
            if isinstance(node.value, A.LambdaExpression):
                self._functions.setdefault(node.target.name, []).append(node.value)
        elif isinstance(node, A.FnDeclaration):
            self._functions.setdefault(node.name, []).append(node)
        elif isinstance(node, A.TryCatchStatement):
            self._trys.append(node.try_body)
        for _, value in _fields(node):
            self._collect(value)

    @staticmethod
    def _used_names(node):
        """Names that show up in a piece of code (variable, function or method called)."""
        for x in _all(node):
            if isinstance(x, A.Identifier):
                yield x.name
            elif isinstance(x, A.MemberAccess):
                yield x.member

    def _called_from_try(self):
        """ids of the functions that may run inside a try (directly or through another one)."""
        pending = [n for body in self._trys for n in self._used_names(body)]
        seen, protected = set(), set()
        while pending:
            name = pending.pop()
            if name in seen:
                continue
            seen.add(name)
            for f in self._functions.get(name, ()):
                protected.add(id(f))
                pending.extend(self._used_names(f.body))
        return protected

    # ── scopes ──────────────────────────────────────────────────────────
    def _open(self, function=False, names=()):
        self.scopes.append(({n: None for n in names}, function))

    def _close(self):
        inside, _ = self.scopes.pop()
        # If the block does not create a real scope, a let in there may have changed the outer
        # variable: when in doubt, it becomes unknown.
        for name in inside:
            for names, _ in reversed(self.scopes):
                if name in names:
                    names[name] = None
                    break

    def _look_for(self, name):
        if name in self.reassigned:
            return None
        got_function = False
        for names, function in reversed(self.scopes):
            if name in names:
                if got_function and self.let_count.get(name, 0) != 1:
                    return None     # the function may run after another let with this name
                return names[name]
            got_function = got_function or function
        return None

    def _set(self, name, kind):
        self.scopes[-1][0][name] = kind

    # ── Second pass: checks each piece of math ──────────────────────────
    def check(self, node):
        if isinstance(node, (list, tuple)):
            for x in node:
                self.check(x)
            return
        if not is_dataclass(node):
            return
        if isinstance(node, A.LetStatement):
            self.check(node.value)
            self._set(node.name, self.kind(node.value))
            return
        if isinstance(node, A.TryCatchStatement):      # an error there may be on purpose
            self._open(names=[node.catch_var])
            self.check(node.catch_body)
            self._close()
            return
        if isinstance(node, A.TypeExtendsStatement):
            return
        if isinstance(node, (A.FnDeclaration, A.LambdaExpression)):
            if isinstance(node, A.FnDeclaration):
                self._set(node.name, None)
            if id(node) in self._protected:      # runs inside a try: the error may be on purpose
                return
            self._open(function=True, names=[p.name for p in node.params])
            for p in node.params:
                self.check(getattr(p, "default", None))
            self.check(node.body)
            self._close()
            return
        if isinstance(node, A.ForStatement):
            self.check(node.iterable)
            self._open(names=node.variables or [node.variable])
            self.check(node.body)
            self._close()
            return
        if isinstance(node, A.WithStatement):
            self.check(node.expr)
            self._open(names=[node.variable] if node.variable else [])
            self.check(node.body)
            self._close()
            return
        if isinstance(node, A.MatchArm):
            bound = [p.name for p in _children(node.pattern) if isinstance(p, A.Identifier)]
            bound += [p.name for p in _all(node.pattern) if isinstance(p, A.CapturePattern)]
            bound += [p.rest for p in _all(node.pattern) if isinstance(p, A.ListPattern) and p.rest]
            self._open(names=bound)
            self.check(node.guard)
            self.check(node.body)
            self._close()
            return
        if isinstance(node, A.Block):
            self._open()
            self.check(node.stmts)
            self._close()
            return
        if isinstance(node, A.ImportStatement):
            if isinstance(node.alias, str):
                self._set(node.alias, None)
            return
        if isinstance(node, (A.BinaryOp, A.UnaryOp, A.CallExpression, A.UnitLiteral)):
            self.kind(node)
        for _, value in _fields(node):
            self.check(value)

    def kind(self, node):
        key = id(node)
        if key in self._seen:
            return self._seen[key]
        t = self._kind(node)
        self._seen[key] = t
        return t

    def _kind(self, node):
        if isinstance(node, A.UnitLiteral):
            if node.unit not in U._UNITS:
                return None
            _, dim = U._UNITS[node.unit]
            return _Meas(dim, U._OFFSET.get(node.unit, 0.0), node.unit)
        if isinstance(node, (A.IntLiteral, A.FloatLiteral)):
            return _NUM
        if isinstance(node, A.Identifier):
            return self._variable(node.name)
        if isinstance(node, A.UnaryOp):
            t = self.kind(node.operand)
            return t if node.op == "-" else None
        if isinstance(node, A.BinaryOp):
            return self._binary(node)
        if isinstance(node, A.CallExpression):
            return self._call(node)
        return None

    def _variable(self, name):
        return self._look_for(name)

    def _call(self, node):
        callee = node.callee
        if not isinstance(callee, A.MemberAccess) or node.kwargs:
            return None
        # fuji.units.measure(80, "km/h")
        if (callee.member in ("measure", *_OLD_MEASURE) and isinstance(callee.obj, A.MemberAccess)
                and _legacy.module(callee.obj.member) == "units" and isinstance(callee.obj.obj, A.Identifier)
                and callee.obj.obj.name == "fuji" and len(node.args) == 2
                and isinstance(node.args[1], A.StringLiteral) and node.args[1].value in U._UNITS
                and self.kind(node.args[0]) == _NUM):
            un = node.args[1].value
            return _Meas(U._UNITS[un][1], U._OFFSET.get(un, 0.0), un)
        # x.to("km")
        if (_legacy.WORDS.get(callee.member, callee.member) == "to" and len(node.args) == 1
                and isinstance(node.args[0], A.StringLiteral) and node.args[0].value in U._UNITS):
            origin = self.kind(callee.obj)
            if not isinstance(origin, _Meas):
                return None
            un = node.args[0].value
            dim = U._UNITS[un][1]
            if tuple(dim) != origin.dim:
                raise UnitError(
                    node.line,
                    "Can't convert {0} to {1}.".format(origin.describe(), U._describe(tuple(dim), un)),
                    "Tip: you can only convert between units of the same kind (e.g. km/h to m/s, min to s).")
            return _Meas(dim, U._OFFSET.get(un, 0.0), un)
        return None

    def _binary(self, node):
        e, d = self.kind(node.left), self.kind(node.right)
        op = node.op
        med_e, med_d = isinstance(e, _Meas), isinstance(d, _Meas)
        if not (med_e or med_d):
            return _NUM if (e == _NUM and d == _NUM and op in ("+", "-", "*", "/", "%", "div")) else None
        line = node.line
        if op in ("+", "-", "<", ">", "<=", ">=", "==", "!="):
            verb = {"+": "add", "-": "subtract"}.get(op, "compare")
            if med_e and med_d and e.dim != d.dim:
                raise UnitError(
                    line,
                    "Can't {0} {1} and {2}.".format(verb, e.describe(), d.describe()),
                    "Tip: this only works with measurements of the same kind. Check if the math makes sense.")
            if (med_e and d == _NUM) or (med_d and e == _NUM):
                m = e if med_e else d
                n = _literal_value(node.right if med_e else node.left)
                if n is None:
                    raise UnitError(
                        line,
                        "Can't {0} {1} and a number without a unit.".format(verb, m.describe()),
                        "Tip: write the unit right after the number (e.g. 2 {0}).".format(m.unit))
                raise UnitError(
                    line,
                    "Can't {0} {1} and a number without a unit ({2}).".format(verb, m.describe(), n),
                    ("Tip: write the unit right after the number ({0} {1}). If the number comes "
                     "from a variable, create it with the unit, e.g. let x = {2} {3}.").format(n, m.unit, n, m.unit))
            if not (med_e and med_d) or op not in ("+", "-"):
                return None
            if op == "+":
                if e.offset and d.offset:
                    raise UnitError(
                        line, "Can't add two temperatures.",
                        ("Tip: 0 °C is not zero heat. To raise a temperature, add a difference in "
                         "K: t + 5 K. For the average, use fuji.units.mean([t1, t2])."))
                return d if d.offset else e
            if e.offset and d.offset:
                return _Meas(e.dim, 0.0, "K")
            if d.offset:
                raise UnitError(
                    line, "Can't subtract a temperature ({0}) from {1}.".format(d.unit, e.describe()),
                    ("Tip: you can do temperature - difference (t - 5 K) or temperature - "
                     "temperature (gives the difference in K)."))
            return e
        if op in ("*", "/"):
            for m in (e, d):
                if isinstance(m, _Meas) and m.offset:
                    raise UnitError(
                        line,
                        "Can't {0} a temperature in {1} directly: 0 {2} is not zero heat.".format("multiply" if op == '*' else "divide", m.unit, m.unit),
                        'Tip: convert to kelvin first: t.to("K").')
            if med_e and med_d:
                sign_of = 1 if op == "*" else -1
                dim = U._without_rad(tuple(a + sign_of * b for a, b in zip(e.dim, d.dim)))
                if dim == U._NO_DIMENSION:
                    return _NUM
                return _Meas(dim, 0.0, U._SI_OF_DIMENSION.get(dim, U._compound(dim)))
            if med_e:
                return e if d == _NUM else None
            if op == "*":
                return d if e == _NUM else None
            if e == _NUM:
                dim = tuple(-x for x in d.dim)
                return _Meas(dim, 0.0, U._SI_OF_DIMENSION.get(dim, U._compound(dim)))
            return None
        if op == "div":
            if med_e and med_d and e.dim == d.dim and not (e.offset or d.offset):
                return _NUM
            if (med_e and med_d) or e == _NUM or d == _NUM:
                raise UnitError(
                    line, "div on measurements only works between two of the same kind.",
                    ("Tip: 10 m div 3 m gives 3 (how many times it fits). To divide a measurement "
                     "by a number, use /."))
            return None
        if op == "%":
            raise UnitError(
                line, "The remainder (%) does not exist for measurements.",
                'Tip: use m.value_in("unit") % n if you need the remainder of a number.')
        return None


def check(program) -> "UnitError | None":
    """Returns the first certain unit error of the program, or None."""
    c = _Checker(program)
    try:
        c.check(program.body)
    except UnitError as e:
        return e
    return None
