"""tests/test_sem_python.py — A Fuji não mostra Python pra quem usa

O motor da Fuji roda em Python, mas quem programa em Fuji não deveria ver
nome de classe Python, aspas de Python nem erro de Python (TypeError,
KeyError, ValueError, NoneType...). Cada teste aqui é um lugar onde isso
já vazou.
"""
import io
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer       import Lexer
from fuji.parser      import Parser, ParseError
from fuji.interpreter import Interpreter, FujiOutput

PYTHON = re.compile(
    r"NoneType|FujiOk|FujiErr|FujiInstance|FujiFunction|Error:|"
    r"<function|<built-in|<lambda>|object at 0x|dict_keys|dict_items|dict_values|"
    r"builtin_function|RPAREN|RBRACKET|RBRACE|LPAREN|IDENT|\bEOF\b|"
    r"<fn _|maximum recursion|Errno|Expecting|_Expectation|\bNone\b|slice\(|"
    r", /\)|Traceback|File \""
)


def run(src):
    out = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(src).tokenize()).parse())
    return out.getvalue().strip()


def erro(src):
    with pytest.raises((RuntimeError, ParseError)) as exc:
        run(src)
    return str(exc.value)


def sem_python(texto):
    achou = PYTHON.search(texto)
    assert achou is None, f"vazou Python ({achou.group(0)!r}): {texto}"
    return texto


# ── type() ───────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("expr, nome", [
    ("1", "int"), ("1.5", "float"), ('"a"', "str"), ("true", "bool"),
    ("null", "null"), ("[1]", "List"), ('{"a": 1}', "Dict"), ("(1, 2)", "Tuple"),
    ("Ok(1)", "Ok"), ('Err("x")', "Err"), ("print", "fn"), ("5 m", "Medida"),
])
def test_type_usa_nomes_da_fuji(expr, nome):
    assert run(f"print(type({expr}))") == nome


def test_type_de_funcao_e_de_type():
    assert run("fn f() { return 1 }\nprint(type(f))") == "fn"
    assert run('type P { nome: str }\nprint(type(P("a")))') == "P"


def test_type_de_metodo_e_funcao_de_modulo():
    assert run("let l = [1]\nprint(type(l.append))") == "fn"
    assert run("import fuji.math\nprint(type(fuji.math.sqrt))") == "fn"


# ── print ────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("src, esperado", [
    ('print(Ok("oi"))', 'Ok("oi")'),
    ('print(Err("deu ruim"))', 'Err("deu ruim")'),
    ('print(Err(Ok("x")))', 'Err(Ok("x"))'),
    ('print(Ok("ele disse \\"oi\\""))', 'Ok("ele disse \\"oi\\"")'),
    ("print(print)", "<fn print>"),
    ("let l = [1]\nprint(l.append)", "<fn append>"),
    ("fn f() { return 1 }\nprint(f)", "<fn f>"),
    ("import fuji.math\nprint(fuji.math.sqrt)", "<fn sqrt>"),
    ('let d = {"a": 1}\nprint(d.keys())', '["a"]'),
    ('let d = {"a": 1}\nprint(d.items())', '[("a", 1)]'),
    ("print(0.00001)", "1e-5"),
    ("print(len)", "<fn len>"),
    ("print(type)", "<fn type>"),
    ('print("abc".upper)', "<fn upper>"),
    ("print(|x| x + 1)", "<fn anônima>"),
    ("print(slice(1, 2))", "fatia(1:2)"),
    ('print(["1", 1])', '["1", 1]'),
    ('print({"k": "v"})', '{"k": "v"}'),
    ('print(("a", 1))', '("a", 1)'),
    ('print(Ok("a\\nb"))', 'Ok("a\\nb")'),
    ("print(1 == true)", "false"),
    ('let d = {"a": 1}\nprint(type(d.keys()))', "List"),
    ('let d = {"a": 1}\nprint(d.keys()[0])', "a"),
    ('import fuji.json\nprint(fuji.json.parse("null"))', "Ok(null)"),
    ("print(1e20)", "1e20"),
    ('type P { nome: str }\nprint(P("Zé"))', 'P { nome: "Zé" }'),
])
def test_print_sem_cara_de_python(src, esperado):
    assert sem_python(run(src)) == esperado


# ── erros que eram do Python ─────────────────────────────────────────────────

@pytest.mark.parametrize("src, trecho", [
    ('print(int("abc"))', 'Não dá pra transformar "abc" em int'),
    ('print(int("3.5"))', "float(texto)"),
    ('print(float("x"))', 'Não dá pra transformar "x" em float'),
    ('print(float("3,5"))', "ponto como separador decimal"),
    ('print({"a": 1}["b"])', 'A chave "b" não existe'),
    ('print([1, 2]["x"])', "precisa ser int"),
    ('print(5[0])', "Não dá pra usar [ ] em int"),
    ('print("a" - 1)', "Não dá pra subtrair str com int"),
    ('print("a" * "b")', "Não dá pra multiplicar str com str"),
    ('print([1] + 2)', "lista.append(x)"),
    ('print("a" < 1)', "Não dá pra comparar str com int"),
    ('print(-"a")', "Não dá pra usar '-' na frente de str"),
    ("print(10 % 0)", "Resto da divisão (%) por zero"),
    ("print(len(5))", "len() conta itens"),
    ('print(range("a"))', "range() recebe números inteiros"),
    ("let x = 5\nx.foo = 1", "Não dá pra criar o campo 'foo' em int"),
    ('print("abc".nada())', "'nada' não existe em str"),
    ('type P { nome: str }\nprint(P("a").idade)', "'idade' não existe em P"),
    ("print(2 ** 3)", "A Fuji não tem '**'"),
    ("let = 5", "Esperava um nome"),
    ("print((1)", "Esperava ')', mas encontrei o fim do arquivo"),
    ("let x = [1, 2", "Esperava ']', mas encontrei o fim do arquivo"),
    ("print(1 +)", "Não esperava ')' aqui"),
    ("fn f(n) { return f(n + 1) }\nf(0)", "f chamou a si mesma vezes demais"),
    ('print(slice("a"))', "limites da fatia precisam ser int"),
    ('print("abc"[1.5:2])', "limites da fatia precisam ser int"),
    ("print([1, 2, 3][::0])", "passo da fatia não pode ser 0"),
    ('print("abc".upper(1))', "upper() não aceita esses argumentos"),
    ("import fuji.math\nprint(fuji.math.sqrt())", "Jeito certo: sqrt(x)"),
    ("import fuji.math\nprint(fuji.math.sqrt(-1))", "não existe nos números reais"),
    ("fn f(a, b) { return a }\nprint(f(1))", "f espera 2 valores (a, b), mas recebeu 1"),
    ("fn f(a, b) { return a }\nprint(f(1, 2, 3))", "mas recebeu 3"),
    ("fn f(a, b = 2) { return a }\nprint(f())", "de 1 a 2 valores"),
    ("print(range())", "de 1 a 3 números"),
    ("print(range(1, 5, 0))", "passo do range() não pode ser 0"),
    ("print(int(1e400))", "Não dá pra transformar infinito em int"),
    ("print(true + 1)", "true e false não são números"),
    ("print(true < 2)", "Não dá pra comparar bool com int"),
    ("print([10, 20][true])", "precisa ser int, mas veio bool"),
    ("esperar(1).ser_maior(5)", "o que existe é .ser(valor)"),
    ('print({"a": 1}[[1]])', "não serve de chave de dicionário"),
    ("print([1 2])", "faltou uma vírgula"),
    ('print(int("3,5"))', "ponto como separador decimal"),
])
def test_erro_em_portugues_sem_python(src, trecho):
    msg = sem_python(erro(src))
    assert trecho in msg, msg
    assert "ERRO INTERNO" not in msg


def test_range_aceita_float_inteiro():
    assert run("print(range(4 / 2))") == "[0, 1]"


def test_return_sozinho_antes_da_chave():
    assert run("fn f() {\n    print(1)\n    return\n}\nf()") == "1"


def test_erro_interno_diz_que_nao_e_culpa_do_usuario():
    from fuji.interpreter import Interpreter as I
    msg = str(I()._internal_error(ValueError("x")))
    assert "Não é culpa do seu código" in msg and "Detalhe técnico" in msg


def test_funcao_com_valor_padrao_aceita_menos_argumentos():
    assert run("fn f(a, b = 2) { return a + b }\nprint(f(1))") == "3"


def test_recursao_funda_funciona():
    src = "fn conta(n) {\n    if n == 0 { return 0 }\n    return 1 + conta(n - 1)\n}\nprint(conta(2000))"
    assert run(src) == "2000"


def test_io_e_json_em_portugues(tmp_path):
    falta = (tmp_path / "nao_existe.txt").as_posix()
    assert sem_python(run(f'import fuji.io\nprint(fuji.io.read_text("{falta}"))')) == \
        f'Err("read_text: arquivo não encontrado: {falta}")'
    saida = sem_python(run('import fuji.json\nprint(fuji.json.parse("{{a: 1}}"))'))
    assert "a chave precisa estar entre aspas duplas" in saida and "linha 1" in saida


def test_runner_diz_falhou(tmp_path):
    (tmp_path / "x_tests.fj").write_text('test "t" {\n    esperar(1).ser(2)\n}\n', encoding="utf-8")
    from fuji.test_runner import run_tests
    import contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        run_tests(str(tmp_path))
    saida = buf.getvalue()
    assert "FALHOU" in saida and "FAIL\n" not in saida
    assert "Esperava: 2" in saida and "Veio:     1" in saida


# ── argumento pelo nome e match que desembrulha Ok/Err ───────────────────────

def test_argumento_pelo_nome_em_funcao_fuji():
    src = ('fn ola(n = "mundo") { return "ola " + n }\n'
           'fn sub(a, b) { return a - b }\n'
           'print(ola(n = "fuji"), sub(b = 1, a = 10), sub(10, b = 3))')
    assert run(src) == "ola fuji 9 7"


@pytest.mark.parametrize("chamada, trecho", [
    ("sub(1, a = 2)", "recebeu 'a' duas vezes"),
    ("sub(1, c = 2)", "não tem parâmetro chamado 'c'"),
    ("sub(b = 2)", "precisa do valor de 'a'"),
    ("sub(a = 1, a = 2, b = 3)", "sub recebeu 'a' duas vezes pelo nome"),
    ("P(a = 1, a = 2)", "O campo 'a' de 'P' recebeu valor duas vezes"),
    ("len(x = 1, x = 2)", "len recebeu 'x' duas vezes pelo nome"),
])
def test_argumento_pelo_nome_explica_o_erro(chamada, trecho):
    saida = erro(f"fn sub(a, b = 0) {{ return a - b }}\ntype P {{ a: int }}\nprint({chamada})")
    assert trecho in saida
    sem_python(saida)


def test_result_tem_valor_em_portugues():
    assert run('print(Ok(3).valor, Err("x").valor, Ok(3).value)') == "3 x 3"


def test_match_desembrulha_ok_e_err():
    src = ('fn f(x) { if x > 0 { return Ok(x * 2) }\n return Err("negativo") }\n'
           'match f(3) {\n    Ok(v) -> print("ok", v)\n    Err(e) -> print("erro", e)\n}\n'
           'match f(-1) {\n    Ok(v) -> print("ok", v)\n    Err(e) -> print("erro", e)\n}\n'
           'match Ok([1, 2]) {\n    Ok([a, b]) -> print(a + b)\n    _ -> print("x")\n}\n'
           'match Ok(5) {\n    Ok(v) if v > 9 -> print("grande")\n    Ok(1) -> print("um")\n    _ -> print("outro")\n}')
    assert run(src).splitlines() == ["ok 6", "erro negativo", "3", "outro"]
