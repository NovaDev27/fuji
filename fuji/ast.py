"""
fuji/ast.py: the nodes of the AST
"""
from dataclasses import dataclass, field
from typing import Any

Expression = Any
Statement  = Any

@dataclass
class Program:
    body: list = field(default_factory=list)
    line: int  = field(default=0, repr=False)
    col:  int  = field(default=0, repr=False)

@dataclass
class LetStatement:
    name:     str
    value:    Any
    type_ann: Any    = None
    mutable:  bool   = True
    line:     int    = field(default=0, repr=False)
    col:      int    = field(default=0, repr=False)

@dataclass
class FnDeclaration:
    name:        str
    params:      list
    body:        Any
    return_type: Any      = None
    type_params: list     = field(default_factory=list)
    decorators:  list     = field(default_factory=list)
    is_async:    bool     = False
    is_pub:      bool     = False
    line:        int      = field(default=0, repr=False)
    col:         int      = field(default=0, repr=False)

@dataclass
class TypeDeclaration:
    name:   str
    fields: list
    is_pub: bool = False
    line:   int  = field(default=0, repr=False)
    col:    int  = field(default=0, repr=False)

@dataclass
class ReturnStatement:
    value: Any  = None
    line:  int  = field(default=0, repr=False)
    col:   int  = field(default=0, repr=False)

@dataclass
class IfStatement:
    condition:   Any
    then_branch: Any
    else_branch: Any  = None
    line:        int  = field(default=0, repr=False)
    col:         int  = field(default=0, repr=False)

@dataclass
class ForStatement:
    variable: str
    iterable: Any
    body:     Any
    label:    str | None = None
    variables: list | None = None   # for key, value in ...  (2 names or more)
    line:     int = field(default=0, repr=False)
    col:      int = field(default=0, repr=False)

@dataclass
class WhileStatement:
    condition: Any
    body:      Any
    label:     str | None = None
    line:      int = field(default=0, repr=False)
    col:       int = field(default=0, repr=False)

@dataclass
class LoopStatement:
    body:  Any
    label: str | None = None
    line:  int = field(default=0, repr=False)
    col:   int = field(default=0, repr=False)

@dataclass
class BreakStatement:
    label: str | None = None
    line:  int = field(default=0, repr=False)
    col:   int = field(default=0, repr=False)

@dataclass
class ContinueStatement:
    label: str | None = None
    line:  int = field(default=0, repr=False)
    col:   int = field(default=0, repr=False)

@dataclass
class MatchStatement:
    subject: Any
    arms:    list
    line:    int = field(default=0, repr=False)
    col:     int = field(default=0, repr=False)

@dataclass
class TestBlock:
    name: str
    body: Any
    line: int = field(default=0, repr=False)
    col:  int = field(default=0, repr=False)

@dataclass
class ImportStatement:
    path:  Any              # ["fuji", "math"], or the text "file.fj"
    alias: Any  = None
    line:  int  = field(default=0, repr=False)
    col:   int  = field(default=0, repr=False)

@dataclass
class InterfaceDeclaration:
    name:    str
    methods: list
    line:    int = field(default=0, repr=False)
    col:     int = field(default=0, repr=False)

@dataclass
class InterfaceMethod:
    name:        str
    params:      list
    return_type: Any = None
    line:        int = field(default=0, repr=False)
    col:         int = field(default=0, repr=False)

@dataclass
class ImplDeclaration:
    interface_name: str
    type_name:      str
    methods:        list
    line:           int = field(default=0, repr=False)
    col:            int = field(default=0, repr=False)

@dataclass
class ExprStatement:
    expr: Any
    line: int = field(default=0, repr=False)
    col:  int = field(default=0, repr=False)

@dataclass
class Block:
    stmts: list = field(default_factory=list)
    line:  int  = field(default=0, repr=False)
    col:   int  = field(default=0, repr=False)

# ── Expressions ───────────────────────────────────────────────────────────────

@dataclass
class IntLiteral:
    value: int
    line:  int = field(default=0, repr=False)
    col:   int = field(default=0, repr=False)

@dataclass
class FloatLiteral:
    value: float
    line:  int = field(default=0, repr=False)
    col:   int = field(default=0, repr=False)

@dataclass
class UnitLiteral:
    """A number with a unit written in the code: `2 m/s`, `500 ms`, `90 deg`."""
    value: float
    unit:  str
    line:  int = field(default=0, repr=False)
    col:   int = field(default=0, repr=False)

@dataclass
class StringLiteral:
    value: str
    line:  int = field(default=0, repr=False)
    col:   int = field(default=0, repr=False)

@dataclass
class InterpolatedString:
    """Text with values inside: "Hello, {name}". parts = str or expression."""
    parts: list
    line:  int = field(default=0, repr=False)
    col:   int = field(default=0, repr=False)

@dataclass
class BoolLiteral:
    value: bool
    line:  int = field(default=0, repr=False)
    col:   int = field(default=0, repr=False)

@dataclass
class NullLiteral:
    line: int = field(default=0, repr=False)
    col:  int = field(default=0, repr=False)

@dataclass
class Identifier:
    name: str
    line: int = field(default=0, repr=False)
    col:  int = field(default=0, repr=False)

@dataclass
class BinaryOp:
    left:  Any
    op:    str
    right: Any
    line:  int = field(default=0, repr=False)
    col:   int = field(default=0, repr=False)

@dataclass
class UnaryOp:
    op:      str
    operand: Any
    line:    int = field(default=0, repr=False)
    col:     int = field(default=0, repr=False)

@dataclass
class CallArg:
    name:  str | None  # None = argumento posicional
    value: Any
    line:  int         = field(default=0, repr=False)
    col:   int         = field(default=0, repr=False)

@dataclass
class CallExpression:
    callee: Any
    args:   list
    kwargs: list       = field(default_factory=list)  # list[CallArg]
    line:   int        = field(default=0, repr=False)
    col:    int        = field(default=0, repr=False)

@dataclass
class IndexExpression:
    obj:   Any
    index: Any
    line:  int = field(default=0, repr=False)
    col:   int = field(default=0, repr=False)

@dataclass
class MemberAccess:
    obj:    Any
    member: str
    safe:   bool = False
    line:   int  = field(default=0, repr=False)
    col:    int  = field(default=0, repr=False)

@dataclass
class NullCoalesce:
    left:  Any
    right: Any
    line:  int = field(default=0, repr=False)
    col:   int = field(default=0, repr=False)

@dataclass
class AssignExpression:
    target: Any
    value:  Any
    line:   int = field(default=0, repr=False)
    col:    int = field(default=0, repr=False)

@dataclass
class ListLiteral:
    elements: list
    line:     int = field(default=0, repr=False)
    col:      int = field(default=0, repr=False)

@dataclass
class DictLiteral:
    pairs: list
    line:  int = field(default=0, repr=False)
    col:   int = field(default=0, repr=False)

@dataclass
class TupleLiteral:
    elements: list
    line:     int = field(default=0, repr=False)
    col:      int = field(default=0, repr=False)

@dataclass
class SliceExpression:
    obj:   Any
    start: Any = None
    stop:  Any = None
    step:  Any = None
    line:  int = field(default=0, repr=False)
    col:   int = field(default=0, repr=False)

@dataclass
class AwaitExpression:
    expr: Any
    line: int = field(default=0, repr=False)
    col:  int = field(default=0, repr=False)

@dataclass
class ResultPropagate:
    expr: Any
    line: int = field(default=0, repr=False)
    col:  int = field(default=0, repr=False)

@dataclass
class Param:
    name:     str
    type_ann: Any
    default:  Any = None
    line:     int = field(default=0, repr=False)
    col:      int = field(default=0, repr=False)

@dataclass
class FieldDef:
    name:     str
    type_ann: Any
    line:     int = field(default=0, repr=False)
    col:      int = field(default=0, repr=False)

@dataclass
class WithStatement:
    expr:     Any
    body:     Any
    variable: str | None = None   # optional: as name
    line:     int = field(default=0, repr=False)
    col:      int = field(default=0, repr=False)

@dataclass
class TryCatchStatement:
    try_body:  Any
    catch_var: str
    catch_body: Any
    line:      int = field(default=0, repr=False)
    col:       int = field(default=0, repr=False)

@dataclass
class LambdaExpression:
    params: list
    body:   Any       # Expression or Block
    line:   int = field(default=0, repr=False)
    col:    int = field(default=0, repr=False)

@dataclass
class MatchArm:
    pattern: Any
    body:    Any
    guard:   Any  = None
    line:    int  = field(default=0, repr=False)
    col:     int  = field(default=0, repr=False)

@dataclass
class ResultPattern:
    """Ok(pattern) or Err(pattern) in a match arm: matches and unwraps."""
    kind:  str            # "Ok" or "Err"
    inner: Any
    line: int = field(default=0, repr=False)
    col:  int = field(default=0, repr=False)

@dataclass
class CapturePattern:
    name: str
    line: int = field(default=0, repr=False)
    col:  int = field(default=0, repr=False)

@dataclass
class ListPattern:
    elements: list
    rest:     str | None = None
    line:     int = field(default=0, repr=False)
    col:      int = field(default=0, repr=False)

@dataclass
class TuplePattern:
    elements: list
    line:     int = field(default=0, repr=False)
    col:      int = field(default=0, repr=False)

@dataclass
class TypeExtendsStatement:
    name:      str
    base_path: list   # e.g. ["py", "torch", "nn", "Module"]
    body:      list   # list of LetStatement | FnDeclaration
    is_pub:    bool   = False
    line:      int    = field(default=0, repr=False)
    col:       int    = field(default=0, repr=False)

@dataclass
class TypeAnnotation:
    name:     str
    nullable: bool = False
    params:   list = field(default_factory=list)
    line:     int  = field(default=0, repr=False)
    col:      int  = field(default=0, repr=False)
