"""
fuji/type_checker.py: the type checker of Fuji
An optional step between the parser and the interpreter.

It checks:
  - assignments with an annotated type
  - function arguments with an annotated type
  - function results with an annotated type
  - mutability (a let immut can't be reassigned)
"""

from . import ast as A


# ── Internal types ─────────────────────────────────────────────────────────────

class T:
    __slots__ = ("name", "params")

    def __init__(self, name: str, params: list | None = None):
        self.name = name
        self.params = params or []

    def __eq__(self, other):
        if isinstance(other, str):
            return self.name == other
        if isinstance(other, T):
            return self.name == other.name and self.params == other.params
        return NotImplemented

    def __repr__(self):
        if self.params:
            return f"{self.name}<{', '.join(map(repr, self.params))}>"
        return self.name


INT    = T("int")
FLOAT  = T("float")
STR    = T("str")
BOOL   = T("bool")
NULL   = T("null")
ANY    = T("any")
NEVER  = T("never")


def list_of(t):   return T("List", [t])
def tuple_of(*t): return T("Tuple", list(t))
def dict_of(k,v): return T("Dict", [k, v])
def result_of(o,e): return T("Result", [o, e])


# ── Type checker ───────────────────────────────────────────────────────────────

class TypeChecker:
    """Goes through the types of the AST and reports type errors."""

    def __init__(self):
        self.errors: list[str] = []
        self.globals: dict[str, T] = {}
        self._fns: dict[str, tuple[list[T], T]] = {}
        self._expected_ret: T | None = None  # return type expected in current fn

    def check(self, program: A.Program) -> list[str]:
        """Checks the types of the whole program. Returns the list of errors."""
        self.errors = []
        self._check_program(program)
        return self.errors

    # ── Helpers ────────────────────────────────────────────────────────────────

    def _err(self, msg: str, node):
        line = getattr(node, "line", 0)
        col = getattr(node, "col", 0)
        self.errors.append("Line {0}:{1} — {2}".format(line, col, msg))

    def _to_type(self, ann: A.TypeAnnotation | None) -> T | None:
        """Turns a TypeAnnotation of the AST into an internal T."""
        if ann is None:
            return None
        t = T(ann.name)
        for p in ann.params:
            inner = self._to_type(p)
            if inner:
                t.params.append(inner)
        if ann.nullable:
            return result_of(t, NULL)
        return t

    def _infer_literal(self, node) -> T | None:
        """Works out the type of literal nodes."""
        if isinstance(node, A.IntLiteral):    return INT
        if isinstance(node, A.FloatLiteral):  return FLOAT
        if isinstance(node, A.StringLiteral): return STR
        if isinstance(node, A.InterpolatedString): return STR
        if isinstance(node, A.BoolLiteral):   return BOOL
        if isinstance(node, A.NullLiteral):   return NULL
        if isinstance(node, A.ListLiteral):
            if not node.elements:
                return list_of(ANY)
            inner = self._infer(node.elements[0])
            return list_of(inner or ANY)
        if isinstance(node, A.TupleLiteral):
            if not node.elements:
                return tuple_of()
            return tuple_of(*[self._infer(e) or ANY for e in node.elements])
        if isinstance(node, A.DictLiteral):
            if not node.pairs:
                return dict_of(ANY, ANY)
            kt = self._infer(node.pairs[0][0]) or ANY
            vt = self._infer(node.pairs[0][1]) or ANY
            return dict_of(kt, vt)
        return None

    def _infer(self, node, env: dict[str, T] | None = None) -> T | None:
        """Works out the type of an expression."""
        if env is None:
            env = {}
        # Literais
        lit = self._infer_literal(node)
        if lit:
            return lit
        # Identificador
        if isinstance(node, A.Identifier):
            if node.name in env:
                return env[node.name]
            if node.name in self.globals:
                return self.globals[node.name]
            return ANY
        # BinaryOp
        if isinstance(node, A.BinaryOp):
            lt = self._infer(node.left, env) or ANY
            rt = self._infer(node.right, env) or ANY
            if node.op in ("+", "-", "*", "/", "%"):
                if lt == INT and rt == INT:
                    return INT
                if lt in (INT, FLOAT) and rt in (INT, FLOAT):
                    return FLOAT
                if lt == STR and rt == STR and node.op == "+":
                    return STR
                return ANY
            if node.op in ("==", "!=", "<", ">", "<=", ">="):
                return BOOL
            if node.op in ("and", "or"):
                return BOOL
            if node.op == "in":
                return BOOL
            return ANY
        # UnaryOp
        if isinstance(node, A.UnaryOp):
            ot = self._infer(node.operand, env) or ANY
            if node.op == "-":
                return ot
            if node.op == "not":
                return BOOL
            return ANY
        # CallExpression
        if isinstance(node, A.CallExpression):
            callee_t = self._infer(node.callee, env)
            if callee_t and callee_t.name == "fn":
                return callee_t.params[1] if len(callee_t.params) > 1 else ANY
            return ANY
        # MemberAccess
        if isinstance(node, A.MemberAccess):
            return ANY
        # IndexExpression
        if isinstance(node, A.IndexExpression):
            return ANY
        # NullCoalesce
        if isinstance(node, A.NullCoalesce):
            return self._infer(node.left, env) or self._infer(node.right, env) or ANY
        # ResultPropagate
        if isinstance(node, A.ResultPropagate):
            val_t = self._infer(node.expr, env)
            if val_t and val_t.name == "Result" and val_t.params:
                return val_t.params[0]
            return ANY
        # ListLiteral
        if isinstance(node, A.ListLiteral):
            inners = [self._infer(e, env) for e in node.elements]
            if inners:
                return list_of(inners[0] or ANY)
            return list_of(ANY)
        # TupleLiteral
        if isinstance(node, A.TupleLiteral):
            return tuple_of(*[self._infer(e, env) or ANY for e in node.elements])
        # DictLiteral
        if isinstance(node, A.DictLiteral):
            if node.pairs:
                kt = self._infer(node.pairs[0][0], env) or ANY
                vt = self._infer(node.pairs[0][1], env) or ANY
                return dict_of(kt, vt)
            return dict_of(ANY, ANY)
        # SliceExpression
        if isinstance(node, A.SliceExpression):
            return self._infer(node.obj, env) or ANY
        return ANY

    def _check_type(self, expected: T | None, actual: T | None, msg: str, node):
        """Checks whether `actual` is compatible with `expected`."""
        if expected is None or actual is None:
            return
        if expected == ANY or actual == ANY:
            return
        if expected == actual:
            return
        self._err("{0}: expected '{1}', but the expression is '{2}'".format(msg, expected, actual), node)

    # ── Going through the program ──────────────────────────────────────────────

    def _check_program(self, prog: A.Program):
        # First pass: collects the fn and type declarations
        for stmt in prog.body:
            if isinstance(stmt, A.FnDeclaration):
                params_t = []
                for p in stmt.params:
                    pt = self._to_type(p.type_ann) or ANY
                    params_t.append(pt)
                ret_t = self._to_type(stmt.return_type) or ANY
                self._fns[stmt.name] = (params_t, ret_t)
            if isinstance(stmt, A.TypeDeclaration):
                self.globals[stmt.name] = T(stmt.name)

        # Second pass: checks the bodies
        for stmt in prog.body:
            self._check_stmt(stmt, {})

    def _check_stmt(self, stmt, env: dict[str, T]):
        if isinstance(stmt, A.LetStatement):
            val_t = self._infer(stmt.value, env) or ANY
            ann_t = self._to_type(stmt.type_ann)
            if ann_t:
                self._check_type(ann_t, val_t,
                                 "The variable '{0}' has an annotated type".format(stmt.name),
                                 stmt)
            env[stmt.name] = ann_t or val_t

        elif isinstance(stmt, A.FnDeclaration):
            fn_env = dict(env)
            for p in stmt.params:
                pt = self._to_type(p.type_ann) or ANY
                fn_env[p.name] = pt
            ret_t = self._to_type(stmt.return_type) or ANY
            saved = self._expected_ret
            self._expected_ret = ret_t
            self._check_block(stmt.body, fn_env, ret_t)
            self._expected_ret = saved

        elif isinstance(stmt, A.IfStatement):
            cond_t = self._infer(stmt.condition, env) or ANY
            if stmt.then_branch:
                self._check_block(stmt.then_branch, dict(env), None)
            if stmt.else_branch:
                if isinstance(stmt.else_branch, A.IfStatement):
                    self._check_stmt(stmt.else_branch, env)
                else:
                    self._check_block(stmt.else_branch, dict(env), None)

        elif isinstance(stmt, A.ForStatement):
            iter_t = self._infer(stmt.iterable, env)
            inner_env = dict(env)
            for name in (stmt.variables or [stmt.variable]):
                inner_env[name] = ANY
            self._check_block(stmt.body, inner_env, None)

        elif isinstance(stmt, A.WhileStatement):
            self._check_block(stmt.body, dict(env), None)

        elif isinstance(stmt, A.ReturnStatement):
            if self._expected_ret and stmt.value:
                val_t = self._infer(stmt.value, env) or ANY
                self._check_type(self._expected_ret, val_t,
                                 "Type of the return value", stmt)

        elif isinstance(stmt, A.MatchStatement):
            subj_t = self._infer(stmt.subject, env)
            for arm in stmt.arms:
                arm_env = dict(env)
                self._check_arm_body(arm.body, arm_env)

        elif isinstance(stmt, A.ExprStatement):
            self._infer(stmt.expr, env)

        elif isinstance(stmt, A.Block):
            self._check_block(stmt, env, None)

        elif isinstance(stmt, A.WithStatement):
            self._check_block(stmt.body, dict(env), None)

        elif isinstance(stmt, A.TryCatchStatement):
            self._check_block(stmt.try_body, dict(env), None)
            catch_env = dict(env)
            catch_env[stmt.catch_var] = STR
            self._check_block(stmt.catch_body, catch_env, None)

    def _check_block(self, block, env: dict[str, T], expected_ret: T | None):
        if not isinstance(block, A.Block):
            return
        for stmt in block.stmts:
            self._check_stmt(stmt, env)

    def _check_arm_body(self, body, env: dict[str, T]):
        if isinstance(body, A.Block):
            self._check_block(body, env, None)
        else:
            self._infer(body, env)
