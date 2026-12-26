"""
fuji/type_checker.py: the type checker of Fuji
An optional step between the parser and the interpreter.

It checks the types that somebody wrote:
  - let name: type = value, and later name = value
  - the arguments and the result of functions declared in the file
  - return inside a function with a result type

What it can't know for sure (values that come from modules, Python or a variable that
changes) counts as `any` and passes: it never refuses a correct program on a guess.
"""

from . import ast as A


# ── Internal types ─────────────────────────────────────────────────────────────

class T:
    __slots__ = ("name", "params", "nullable")

    def __init__(self, name: str, params: list | None = None, nullable: bool = False):
        self.name = name
        self.params = params or []
        self.nullable = nullable

    def __eq__(self, other):
        if isinstance(other, str):
            return self.name == other
        if isinstance(other, T):
            return (self.name == other.name and self.params == other.params
                    and self.nullable == other.nullable)
        return NotImplemented

    __hash__ = None

    def __repr__(self):
        """The type the way a person writes it: int?, [int], {str: int}."""
        if self.name == "List" and self.params:
            text = "[{0!r}]".format(self.params[0])
        elif self.name == "Dict" and len(self.params) == 2:
            text = "{{{0!r}: {1!r}}}".format(*self.params)
        elif self.params:
            text = "{0}<{1}>".format(self.name, ", ".join(map(repr, self.params)))
        else:
            text = self.name
        return text + "?" if self.nullable else text


INT    = T("int")
FLOAT  = T("float")
STR    = T("str")
BOOL   = T("bool")
NULL   = T("null")
ANY    = T("any")


def list_of(t):    return T("List", [t])
def tuple_of(*t):  return T("Tuple", list(t))
def dict_of(k, v): return T("Dict", [k, v])


def _join(types: list) -> T:
    """One type for several values: the same one, float for int with float, or any."""
    if not types:
        return ANY
    first = types[0]
    if all(t == first for t in types):
        return first
    if all(t in (INT, FLOAT) and not t.nullable for t in types):
        return FLOAT
    return ANY


def _fits(expected: T, actual: T) -> bool:
    """Can a value of type `actual` go where `expected` was written?"""
    if expected.name == "any" or actual.name == "any":
        return True
    if actual.name == "null":
        return expected.nullable or expected.name == "null"
    # `actual` may be nullable: an `if x != null` before it may have ruled null out.
    if expected.name == "float" and actual.name == "int":
        return True
    if expected.name != actual.name:
        return False
    if not expected.params or not actual.params:
        return True                       # a bare List takes any list
    return (len(expected.params) == len(actual.params)
            and all(map(_fits, expected.params, actual.params)))


def _walk(node):
    """The node and everything inside it."""
    if isinstance(node, (list, tuple)):
        for x in node:
            yield from _walk(x)
    elif hasattr(node, "__dataclass_fields__"):
        yield node
        yield from _walk(list(vars(node).values()))


# ── Type checker ───────────────────────────────────────────────────────────────

class TypeChecker:
    """Goes through the AST and reports type errors."""

    def __init__(self):
        self.errors: list[str] = []
        self._fns: dict[str, tuple[A.FnDeclaration, list[T], T]] = {}
        self._changing: set[str] = set()     # variables that get another value later
        self._expected_ret: T | None = None  # result type of the function being checked

    def check(self, program: A.Program) -> list[str]:
        """Checks the types of the whole program. Returns the list of errors."""
        self.errors = []
        self._fns = {}
        self._changing = {n.target.name for n in _walk(program)
                          if isinstance(n, A.AssignExpression) and isinstance(n.target, A.Identifier)}
        self._collect_functions(program)
        env: dict[str, T] = {}
        for stmt in program.body:
            self._check_stmt(stmt, env)
        return self.errors

    # ── Helpers ────────────────────────────────────────────────────────────────

    def _collect_functions(self, program: A.Program) -> None:
        """The functions whose type is certain: declared once, at the top, with nothing on top."""
        repeated = set(self._changing)
        repeated |= {s.name for s in program.body if isinstance(s, (A.LetStatement, A.TypeDeclaration))}
        for stmt in program.body:
            if not isinstance(stmt, A.FnDeclaration):
                continue
            if stmt.name in self._fns or stmt.decorators:
                repeated.add(stmt.name)
            result = ANY if stmt.is_async else self._to_type(stmt.return_type, stmt.type_params) or ANY
            self._fns[stmt.name] = (stmt, self._param_types(stmt), result)
        for name in repeated:
            self._fns.pop(name, None)

    def _param_types(self, fn: A.FnDeclaration) -> list[T]:
        types = []
        for p in fn.params:
            t = self._to_type(p.type_ann, fn.type_params) or ANY
            if isinstance(p.default, A.NullLiteral) and t.name != "any":
                t = T(t.name, t.params, True)          # fn f(a: int = null)
            types.append(t)
        return types

    def _err(self, msg: str, node) -> None:
        self.errors.append("Line {0}:{1} — {2}".format(
            getattr(node, "line", 0), getattr(node, "col", 0), msg))

    def _to_type(self, ann: A.TypeAnnotation | None, generic=()) -> T | None:
        """Turns a TypeAnnotation of the AST into an internal T."""
        if ann is None:
            return None
        if ann.name in generic:              # the T of fn f<T>(x: T)
            return ANY
        params = [self._to_type(p, generic) or ANY for p in ann.params]
        name = {"list": "List", "dict": "Dict", "tuple": "Tuple"}.get(ann.name, ann.name)
        return T(name, params, ann.nullable)

    def _infer(self, node, env: dict[str, T]) -> T:
        """Works out the type of an expression. `any` when there is no way to know."""
        if isinstance(node, A.IntLiteral):    return INT
        if isinstance(node, A.FloatLiteral):  return FLOAT
        if isinstance(node, (A.StringLiteral, A.InterpolatedString)): return STR
        if isinstance(node, A.BoolLiteral):   return BOOL
        if isinstance(node, A.NullLiteral):   return NULL
        if isinstance(node, A.ListLiteral):
            return list_of(_join([self._infer(e, env) for e in node.elements]))
        if isinstance(node, A.TupleLiteral):
            return tuple_of(*[self._infer(e, env) for e in node.elements])
        if isinstance(node, A.DictLiteral):
            return dict_of(_join([self._infer(k, env) for k, _ in node.pairs]),
                           _join([self._infer(v, env) for _, v in node.pairs]))
        if isinstance(node, A.Identifier):
            return env.get(node.name, ANY)
        if isinstance(node, A.BinaryOp):
            return self._infer_binary(node, env)
        if isinstance(node, A.UnaryOp):
            return BOOL if node.op == "not" else self._infer(node.operand, env)
        if isinstance(node, A.CallExpression):
            fn = self._known_function(node, env)
            return fn[2] if fn else ANY
        if isinstance(node, A.NullCoalesce):
            left, right = self._infer(node.left, env), self._infer(node.right, env)
            if left.name == "null":
                return right
            return _join([T(left.name, left.params), right])
        return ANY

    def _infer_binary(self, node: A.BinaryOp, env: dict[str, T]) -> T:
        if node.op in ("==", "!=", "<", ">", "<=", ">=", "and", "or", "in"):
            left, right = self._infer(node.left, env), self._infer(node.right, env)
            simple = (INT, FLOAT, STR, BOOL, NULL)
            # Comparing a numpy array or a pandas column answers item by item.
            return BOOL if node.op in ("and", "or", "in") or (left in simple and right in simple) else ANY
        left, right = self._infer(node.left, env), self._infer(node.right, env)
        if left in (INT, FLOAT) and right in (INT, FLOAT):
            if node.op == "/":
                return FLOAT                 # 7 / 2 is 3.5
            return INT if left == INT and right == INT else FLOAT
        if left == STR and right == STR and node.op == "+":
            return STR
        return ANY

    def _known_function(self, call: A.CallExpression, env: dict[str, T]):
        if isinstance(call.callee, A.Identifier) and call.callee.name not in env:
            return self._fns.get(call.callee.name)
        return None

    def _check_type(self, expected: T | None, actual: T, msg: str, node) -> None:
        if expected is not None and not _fits(expected, actual):
            self._err("{0}: expected '{1}', but the expression is '{2}'".format(msg, expected, actual), node)

    # ── Expressions ────────────────────────────────────────────────────────────

    def _check_expr(self, node, env: dict[str, T]) -> None:
        """Checks the calls and the assignments inside an expression."""
        if isinstance(node, (list, tuple)):
            for x in node:
                self._check_expr(x, env)
            return
        if not hasattr(node, "__dataclass_fields__"):
            return
        if isinstance(node, A.ReturnStatement):          # x ?? return 0
            self._check_stmt(node, env)
            return
        if isinstance(node, A.LambdaExpression):
            inner = dict(env)
            for p in node.params:
                inner[p.name] = self._to_type(p.type_ann) or ANY
            saved, self._expected_ret = self._expected_ret, None
            if isinstance(node.body, A.Block):
                self._check_block(node.body, inner)
            else:
                self._check_expr(node.body, inner)
            self._expected_ret = saved
            return
        self._check_expr(list(vars(node).values()), env)
        if isinstance(node, A.CallExpression):
            self._check_call(node, env)
        elif isinstance(node, A.AssignExpression) and isinstance(node.target, A.Identifier):
            self._check_type(env.get(node.target.name), self._infer(node.value, env),
                             "The variable '{0}' has an annotated type".format(node.target.name), node)

    def _check_call(self, call: A.CallExpression, env: dict[str, T]) -> None:
        known = self._known_function(call, env)
        if known is None:
            return
        fn, types, _ = known
        by_name = {p.name: t for p, t in zip(fn.params, types)}
        given = list(zip([p.name for p in fn.params], call.args))
        given += [(k.name, k.value) for k in call.kwargs]
        for name, value in given:
            self._check_type(by_name.get(name), self._infer(value, env),
                             "Argument '{0}' of {1}()".format(name, fn.name), call)

    # ── Statements ─────────────────────────────────────────────────────────────

    def _check_stmt(self, stmt, env: dict[str, T]) -> None:
        if isinstance(stmt, A.LetStatement):
            self._check_expr(stmt.value, env)
            value_t = self._infer(stmt.value, env)
            written = self._to_type(stmt.type_ann)
            self._check_type(written, value_t,
                             "The variable '{0}' has an annotated type".format(stmt.name), stmt)
            env[stmt.name] = written or (ANY if stmt.name in self._changing else value_t)

        elif isinstance(stmt, A.FnDeclaration):
            if stmt.name not in self._fns:
                env[stmt.name] = ANY
            self._check_expr([p.default for p in stmt.params], env)
            inner = dict(env)
            for p, t in zip(stmt.params, self._param_types(stmt)):
                self._check_type(self._to_type(p.type_ann, stmt.type_params) and t,
                                 self._infer(p.default, env) if p.default is not None else ANY,
                                 "Default of '{0}' in {1}()".format(p.name, stmt.name), stmt)
                written = p.type_ann is not None
                inner[p.name] = t if written else ANY
            saved = self._expected_ret
            self._expected_ret = self._to_type(stmt.return_type, stmt.type_params)
            self._check_block(stmt.body, inner)
            self._expected_ret = saved

        elif isinstance(stmt, A.ReturnStatement):
            self._check_expr(stmt.value, env)
            if stmt.value is not None:
                self._check_type(self._expected_ret, self._infer(stmt.value, env),
                                 "Type of the return value", stmt)

        elif isinstance(stmt, A.IfStatement):
            self._check_expr(stmt.condition, env)
            self._check_block(stmt.then_branch, dict(env))
            if isinstance(stmt.else_branch, A.IfStatement):
                self._check_stmt(stmt.else_branch, dict(env))
            else:
                self._check_block(stmt.else_branch, dict(env))

        elif isinstance(stmt, A.ForStatement):
            self._check_expr(stmt.iterable, env)
            inner = dict(env)
            for name in (stmt.variables or [stmt.variable]):
                inner[name] = ANY
            self._check_block(stmt.body, inner)

        elif isinstance(stmt, A.WhileStatement):
            self._check_expr(stmt.condition, env)
            self._check_block(stmt.body, dict(env))

        elif isinstance(stmt, (A.LoopStatement, A.TestBlock)):
            self._check_block(stmt.body, dict(env))

        elif isinstance(stmt, A.MatchStatement):
            self._check_expr(stmt.subject, env)
            for arm in stmt.arms:
                inner = dict(env)
                for part in _walk(arm.pattern):
                    if isinstance(part, A.CapturePattern):
                        inner[part.name] = ANY
                    elif isinstance(part, A.ListPattern) and part.rest:
                        inner[part.rest] = ANY
                self._check_expr(arm.guard, inner)
                if isinstance(arm.body, A.Block):
                    self._check_block(arm.body, inner)
                else:
                    self._check_expr(arm.body, inner)

        elif isinstance(stmt, A.ExprStatement):
            self._check_expr(stmt.expr, env)

        elif isinstance(stmt, A.Block):
            self._check_block(stmt, dict(env))

        elif isinstance(stmt, A.WithStatement):
            self._check_expr(stmt.expr, env)
            inner = dict(env)
            if stmt.variable:
                inner[stmt.variable] = ANY
            self._check_block(stmt.body, inner)

        elif isinstance(stmt, A.TryCatchStatement):
            self._check_block(stmt.try_body, dict(env))
            inner = dict(env)
            inner[stmt.catch_var] = STR
            self._check_block(stmt.catch_body, inner)

        elif isinstance(stmt, A.ImportStatement):
            name = stmt.alias or (stmt.path[-1] if isinstance(stmt.path, list) else None)
            if name:
                env[name] = ANY

    def _check_block(self, block, env: dict[str, T]) -> None:
        if isinstance(block, A.Block):
            for stmt in block.stmts:
                self._check_stmt(stmt, env)
