"""tests/test_parser.py — Testes do Parser Fuji"""
import pytest, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer  import Lexer
from fuji.parser import Parser, ParseError
from fuji.token  import TokenType
from fuji import ast as A


def parse(src):
    tokens = Lexer(src).tokenize()
    return Parser(tokens).parse()


def test_hello_world():
    prog = parse('print("Olá, Fuji!")')
    assert len(prog.body) == 1
    stmt = prog.body[0]
    assert isinstance(stmt, A.ExprStatement)
    assert isinstance(stmt.expr, A.CallExpression)

def test_let_simples():
    prog = parse("let x = 42")
    stmt = prog.body[0]
    assert isinstance(stmt, A.LetStatement)
    assert stmt.name == "x"
    assert isinstance(stmt.value, A.IntLiteral)
    assert stmt.value.value == 42

def test_let_com_tipo():
    prog = parse("let nome: str = \"Fuji\"")
    stmt = prog.body[0]
    assert stmt.type_ann is not None
    assert stmt.type_ann.name == "str"

def test_let_nullable():
    prog = parse("let x: int? = null")
    stmt = prog.body[0]
    assert stmt.type_ann.nullable is True

def test_fn_simples():
    prog = parse("fn somar(a: int, b: int) -> int { return a + b }")
    fn   = prog.body[0]
    assert isinstance(fn, A.FnDeclaration)
    assert fn.name == "somar"
    assert len(fn.params) == 2
    assert fn.return_type.name == "int"
    assert fn.type_params == []

def test_fn_generic_unico():
    prog = parse("fn primeiro<T>(lista: [T]) -> T? { return null }")
    fn   = prog.body[0]
    assert isinstance(fn, A.FnDeclaration)
    assert fn.name == "primeiro"
    assert fn.type_params == ["T"]
    assert len(fn.params) == 1
    assert fn.params[0].type_ann.name == "List"
    assert fn.params[0].type_ann.params[0].name == "T"
    assert fn.return_type.name == "T"
    assert fn.return_type.nullable is True

def test_fn_generic_multiplo():
    prog = parse("fn par<K, V>(chave: K, valor: V) -> any { return null }")
    fn   = prog.body[0]
    assert isinstance(fn, A.FnDeclaration)
    assert fn.name == "par"
    assert fn.type_params == ["K", "V"]
    assert len(fn.params) == 2
    assert fn.params[0].type_ann.name == "K"
    assert fn.params[1].type_ann.name == "V"

def test_fn_generic_sem_retorno():
    prog = parse("fn log<T>(x: T) { print(x) }")
    fn   = prog.body[0]
    assert isinstance(fn, A.FnDeclaration)
    assert fn.name == "log"
    assert fn.type_params == ["T"]
    assert fn.return_type is None

def test_if_else():
    prog = parse("if x > 0 { print(\"pos\") } else { print(\"neg\") }")
    stmt = prog.body[0]
    assert isinstance(stmt, A.IfStatement)
    assert stmt.else_branch is not None

def test_for():
    prog = parse("for item in lista { print(item) }")
    stmt = prog.body[0]
    assert isinstance(stmt, A.ForStatement)
    assert stmt.variable == "item"

def test_while():
    prog = parse("while x > 0 { x = x - 1 }")
    stmt = prog.body[0]
    assert isinstance(stmt, A.WhileStatement)

def test_match():
    prog = parse("match x { 1 -> print(\"um\") _ -> print(\"outro\") }")
    stmt = prog.body[0]
    assert isinstance(stmt, A.MatchStatement)
    assert len(stmt.arms) == 2

def test_type_declaration():
    prog = parse("type Usuario { nome: str  email: str }")
    stmt = prog.body[0]
    assert isinstance(stmt, A.TypeDeclaration)
    assert stmt.name == "Usuario"
    assert len(stmt.fields) == 2

def test_null_coalesce():
    prog  = parse('let n = x ?? "default"')
    stmt  = prog.body[0]
    assert isinstance(stmt.value, A.NullCoalesce)

def test_member_access_safe():
    prog = parse("let n = obj?.nome")
    stmt = prog.body[0]
    assert isinstance(stmt.value, A.MemberAccess)
    assert stmt.value.safe is True

def test_binary_ops():
    prog = parse("let r = 2 + 3 * 4")
    stmt = prog.body[0]
    assert isinstance(stmt.value, A.BinaryOp)

def test_import():
    prog = parse("import fuji.math")
    stmt = prog.body[0]
    assert isinstance(stmt, A.ImportStatement)
    assert stmt.path == ["fuji", "math"]

def test_import_alias():
    prog = parse("import fuji.math as m")
    stmt = prog.body[0]
    assert stmt.alias == "m"

def test_test_block():
    prog = parse('test "meu teste" { esperar(1 + 1).ser(2) }')
    stmt = prog.body[0]
    assert isinstance(stmt, A.TestBlock)
    assert stmt.name == "meu teste"

def test_interface_simples():
    prog = parse("""
interface Serializavel {
    serializar() -> str
    tipo() -> str
}
""")
    iface = prog.body[0]
    assert isinstance(iface, A.InterfaceDeclaration)
    assert iface.name == "Serializavel"
    assert len(iface.methods) == 2
    assert iface.methods[0].name == "serializar"
    assert iface.methods[0].return_type.name == "str"
    assert iface.methods[1].name == "tipo"
    assert iface.methods[1].return_type.name == "str"

def test_interface_sem_metodos():
    prog = parse("interface Vazio {}")
    iface = prog.body[0]
    assert isinstance(iface, A.InterfaceDeclaration)
    assert iface.name == "Vazio"
    assert len(iface.methods) == 0

def test_interface_sem_retorno():
    prog = parse("""
interface Logger {
    log(msg: str)
}
""")
    iface = prog.body[0]
    assert iface.methods[0].name == "log"
    assert len(iface.methods[0].params) == 1
    assert iface.methods[0].params[0].name == "msg"
    assert iface.methods[0].params[0].type_ann.name == "str"
    assert iface.methods[0].return_type is None

def test_impl_simples():
    prog = parse("""
impl Serializavel para Usuario {
    fn serializar() -> str { return "usuario" }
    fn tipo() -> str { return "Usuario" }
}
""")
    impl = prog.body[0]
    assert isinstance(impl, A.ImplDeclaration)
    assert impl.interface_name == "Serializavel"
    assert impl.type_name == "Usuario"
    assert len(impl.methods) == 2
    assert impl.methods[0].name == "serializar"
    assert impl.methods[0].return_type.name == "str"
    assert impl.methods[1].name == "tipo"

def test_impl_com_parametros():
    prog = parse("""
impl Comparavel para Produto {
    fn menor_que(outro: Produto) -> bool {
        return true
    }
}
""")
    impl = prog.body[0]
    assert isinstance(impl, A.ImplDeclaration)
    assert impl.interface_name == "Comparavel"
    assert impl.type_name == "Produto"
    assert len(impl.methods) == 1
    assert impl.methods[0].name == "menor_que"
    assert len(impl.methods[0].params) == 1
    assert impl.methods[0].params[0].type_ann.name == "Produto"
    assert impl.methods[0].return_type.name == "bool"
