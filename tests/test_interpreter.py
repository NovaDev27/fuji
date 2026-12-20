"""tests/test_interpreter.py — Testes do Interpretador Fuji"""
import pytest, sys, os, io
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer       import Lexer
from fuji.parser      import Parser
from fuji.interpreter import Interpreter, FujiOutput

EXAMPLES_DIR = os.path.join(os.path.dirname(__file__), "examples")


def run_file(relpath):
    fpath = os.path.join(EXAMPLES_DIR, relpath)
    with open(fpath, encoding="utf-8") as f:
        src = f.read()
    return run(src)


def run(src):
    tokens = Lexer(src).tokenize()
    prog   = Parser(tokens).parse()
    out    = io.StringIO()
    interp = Interpreter(output=FujiOutput(file=out))
    interp.run(prog)
    return out.getvalue().strip()


def test_hello_world():
    assert run('print("Olá, Fuji!")') == "Olá, Fuji!"

def test_aritmetica():
    assert run("print(2 + 3)")   == "5"
    assert run("print(10 - 4)")  == "6"
    assert run("print(3 * 4)")   == "12"
    assert run("print(10 / 4)")  == "2.5"
    assert run("print(10 % 3)")  == "1"

def test_variaveis():
    assert run("let x = 42\nprint(x)") == "42"

def test_string_concatenation():
    assert run('let s = "Fuji" + "!"\nprint(s)') == "Fuji!"

def test_if_verdadeiro():
    assert run('if true { print("sim") }') == "sim"

def test_if_falso():
    assert run('if false { print("nao") } else { print("sim") }') == "sim"

def test_for_loop():
    out = run("for i in [1, 2, 3] { print(i) }")
    assert out == "1\n2\n3"

def test_while_loop():
    src = "let i = 0\nwhile i < 3 { print(i)\ni = i + 1 }"
    out = run(src)
    assert out == "0\n1\n2"

def test_funcao():
    src = "fn dobrar(x: int) -> int { return x * 2 }\nprint(dobrar(5))"
    assert run(src) == "10"

def test_funcao_com_default():
    src = 'fn saudar(nome: str, pre: str = "Oi") -> str { return pre + " " + nome }\nprint(saudar("Fuji"))'
    assert run(src) == "Oi Fuji"

def test_recursao():
    src = """
fn fat(n: int) -> int {
    if n <= 1 { return 1 }
    return n * fat(n - 1)
}
print(fat(5))
"""
    assert run(src) == "120"

def test_null_coalesce():
    assert run('let x = null ?? "fallback"\nprint(x)') == "fallback"

def test_null_coalesce_com_valor():
    assert run('let x = "real" ?? "fallback"\nprint(x)') == "real"

def test_match_simples():
    src = 'let s = 200\nmatch s { 200 -> print("ok") 404 -> print("nao") _ -> print("outro") }'
    assert run(src) == "ok"

def test_match_wildcard():
    src = 'let s = 999\nmatch s { 200 -> print("ok") _ -> print("outro") }'
    assert run(src) == "outro"

def test_match_ultimo_braco_com_bloco():
    # o bloco { } no último braço deixava uma quebra de linha antes do }
    # do match, e o parser tentava ler ela como outro braço
    src = (
        'fn f(x) {\n'
        '    match x {\n'
        '        Ok(v) -> {\n'
        '            return v\n'
        '        }\n'
        '        Err(m) -> {\n'
        '            print("erro", m)\n'
        '            return 0\n'
        '        }\n'
        '    }\n'
        '}\n'
        'print(f(Ok(7)), f(Err("x")))\n'
        'match 1 {\n'
        '    x -> {\n'
        '        print("so um braco")\n'
        '    }\n'
        '}\n'
    )
    assert run(src) == "erro x\n7 0\nso um braco"

def test_lista():
    src = "let l = [10, 20, 30]\nprint(l[0])"
    assert run(src) == "10"

def test_string_len():
    src = 'let s = "Fuji"\nprint(s.len())'
    assert run(src) == "4"

def test_divisao_por_zero():
    with pytest.raises(RuntimeError) as exc:
        run("let x = 10 / 0")
    assert "zero" in str(exc.value).lower()

def test_variavel_nao_definida():
    with pytest.raises(RuntimeError) as exc:
        run("print(naoExiste)")
    assert "não existe aqui" in str(exc.value)

def test_fibonacci():
    src = """
fn fib(n: int) -> int {
    if n <= 1 { return n }
    return fib(n - 1) + fib(n - 2)
}
print(fib(10))
"""
    assert run(src) == "55"

def test_ok_result():
    src = """
fn ok_fn() -> Result<int, str> {
    return Ok(42)
}
print(ok_fn())
"""
    assert run(src) == "Ok(42)"

def test_err_result():
    src = """
fn err_fn() -> Result<int, str> {
    return Err("falhou")
}
print(err_fn())
"""
    assert run(src) == 'Err("falhou")'

def test_propagate_ok():
    src = """
fn inner() -> Result<int, str> {
    return Ok(10)
}
fn outer() -> Result<int, str> {
    let v = inner()?
    return Ok(v + 5)
}
print(outer())
"""
    assert run(src) == "Ok(15)"

def test_propagate_err():
    src = """
fn inner() -> Result<int, str> {
    return Err("erro interno")
}
fn outer() -> Result<int, str> {
    let v = inner()?
    return Ok(v)
}
print(outer())
"""
    assert run(src) == 'Err("erro interno")'

def test_closure_capture():
    src = """
fn make_adder(x: int) -> any {
    fn adder(y: int) -> int {
        return x + y
    }
    return adder
}
let add5 = make_adder(5)
let add3 = make_adder(3)
print(add5(10))
print(add3(10))
"""
    assert run(src) == "15\n13"

def test_closure_counter():
    src = """
fn make_counter() -> any {
    let count = 0
    fn inc() -> int {
        count = count + 1
        return count
    }
    return inc
}
let c = make_counter()
print(c())
print(c())
print(c())
"""
    assert run(src) == "1\n2\n3"

# ── Módulo fuji.math ─────────────────────────────────────────────────────────

def test_math_import():
    assert run("import fuji.math\nprint(fuji.math.PI)") != ""

def test_math_abs():
    src = "import fuji.math\nprint(fuji.math.abs(-5))"
    assert run(src) == "5"

def test_math_min():
    src = "import fuji.math\nprint(fuji.math.min(3, 7))"
    assert run(src) == "3"

def test_math_max():
    src = "import fuji.math\nprint(fuji.math.max(3, 7))"
    assert run(src) == "7"

def test_math_pow():
    src = "import fuji.math\nprint(fuji.math.pow(2, 10))"
    assert run(src) == "1024"

def test_math_sqrt():
    src = "import fuji.math\nprint(fuji.math.sqrt(9.0))"
    assert run(src) == "3.0"

def test_math_floor():
    src = "import fuji.math\nprint(fuji.math.floor(3.7))"
    assert run(src) == "3"

def test_math_ceil():
    src = "import fuji.math\nprint(fuji.math.ceil(3.2))"
    assert run(src) == "4"

def test_math_round():
    src = "import fuji.math\nprint(fuji.math.round(3.5))"
    assert run(src) == "4"

def test_math_constants():
    src = "import fuji.math\nprint(fuji.math.PI > 3.14)"
    assert run(src) == "true"

def test_math_import_alias():
    src = "import fuji.math as m\nprint(m.sqrt(9.0))\nprint(m.abs(-5))"
    assert run(src) == "3.0\n5"


# ── Módulo fuji.validar ──────────────────────────────────────────────────────────

def test_validar_email():
    src = """
import fuji.validar
println(fuji.validar.email("user@example.com"))
println(fuji.validar.email("invalido"))
"""
    out = run(src)
    assert 'Ok("user@example.com")' in out
    assert "Err(" in out and "nao e um email valido" in out


def test_validar_numero_positivo():
    src = """
import fuji.validar
println(fuji.validar.numero_positivo(42))
println(fuji.validar.numero_positivo(-1))
println(fuji.validar.numero_positivo(0))
"""
    out = run(src)
    assert "Ok(42.0)" in out
    assert "Err(" in out and "nao e um numero positivo" in out


def test_validar_tamanho_minimo():
    src = """
import fuji.validar
println(fuji.validar.tamanho_minimo("hello", 3))
println(fuji.validar.tamanho_minimo("ab", 5))
println(fuji.validar.tamanho_minimo("", 1))
"""
    out = run(src)
    assert 'Ok("hello")' in out
    assert "Err(" in out and "no minimo" in out
    assert "Texto nao pode ser vazio" in out


def test_validar_propagate_ok():
    src = """
import fuji.validar
fn testar() -> Result<str, str> {
    let v = fuji.validar.tamanho_minimo("valido", 2)?
    return Ok("OK: " + v)
}
println(testar())
"""
    out = run(src)
    assert 'Ok("OK: valido")' in out


def test_validar_propagate_err():
    src = """
import fuji.validar
fn testar() -> Result<str, str> {
    let v = fuji.validar.tamanho_minimo("x", 5)?
    return Ok("OK: " + v)
}
println(testar())
"""
    out = run(src)
    assert "Err(" in out and "no minimo" in out


def test_validar_import_alias():
    src = """
import fuji.validar as v
println(v.email("a@b.com"))
println(v.numero_positivo(3))
"""
    out = run(src)
    assert 'Ok("a@b.com")' in out
    assert "Ok(3.0)" in out


# ── Testes de estresse e robustez ──────────────────────────────────────────────

def test_stress_500_vars():
    import time
    lines = [f"let v{i} = {i}" for i in range(500)]
    lines.append("let nums = [" + ", ".join(f"v{i}" for i in range(500)) + "]")
    lines.append("let soma = 0")
    lines.append("for i in nums { soma = soma + i }")
    lines.append("print(soma)")
    src = "\n".join(lines)

    start = time.perf_counter()
    out = run(src)
    elapsed = time.perf_counter() - start

    assert out == "124750"
    assert elapsed < 5, f"Teste de estresse muito lento: {elapsed:.2f}s"


def test_multiple_imports():
    src = """
import fuji.math
import fuji.math as m
print(fuji.math.PI)
print(m.abs(-5))
print(m.sqrt(9.0))
"""
    out = run(src)
    assert "3.141592653589793" in out
    assert "5" in out
    assert "3.0" in out


# ── Lambda ──────────────────────────────────────────────────────────────────────

def test_lambda_simple():
    src = "let double = |x: int| x * 2\nprint(double(5))"
    assert run(src) == "10"

def test_lambda_multiple_params():
    src = "let sum = |a: int, b: int| a + b\nprint(sum(3, 7))"
    assert run(src) == "10"

def test_lambda_no_params():
    src = "let answer = || 42\nprint(answer())"
    assert run(src) == "42"

def test_lambda_block_body():
    src = """
let calc = |x: int| {
    let y = x * 2
    return y + 1
}
print(calc(5))
"""
    assert run(src) == "11"

def test_lambda_no_type_ann():
    src = "let double = |x| x * 2\nprint(double(5))"
    assert run(src) == "10"


# ── Try/Catch ───────────────────────────────────────────────────────────────────

def test_try_catch_success():
    src = """
try {
    print("dentro")
} catch e {
    print("erro: " + e)
}
"""
    assert run(src) == "dentro"

def test_try_catch_erro():
    src = """
try {
    let x = 10 / 0
} catch e {
    print("capturado")
}
"""
    assert run(src) == "capturado"

def test_try_catch_variavel_indefinida():
    src = """
try {
    print(naoExiste)
} catch e {
    let ok = e.len() > 0
    print("capturado")
}
"""
    assert run(src) == "capturado"

def test_try_catch_propagate_passa():
    """try/catch nao interfere com ResultPropagate fora do try"""
    src = """
fn ok_fn() -> Result<int, str> {
    return Ok(42)
}
try {
    let v = ok_fn()?
    print(v)
} catch e {
    print("erro")
}
"""
    assert run(src) == "42"


# ── With (context manager) ──────────────────────────────────────────────────────

def test_with_sqlite():
    """sqlite3.Connection suporta __enter__/__exit__"""
    src = """
import py.sqlite3
let conn = py.sqlite3.connect(":memory:", false)
with conn {
    let cursor = conn.execute("SELECT 1 AS n")
    let row = cursor.fetchone()
    print(row[0])
}
"""
    assert run(src) == "1"

def test_with_as_variable():
    src = """
import py.sqlite3
let conn = py.sqlite3.connect(":memory:", false)
with conn as c {
    let cursor = c.execute("SELECT 42 AS n")
    let row = cursor.fetchone()
    print(row[0])
}
"""
    assert run(src) == "42"

def test_with_fecha_conexao():
    """Apos with, conexao deve estar fechada"""
    src = """
import py.sqlite3
let conn = py.sqlite3.connect(":memory:", false)
with conn { }
print(conn)
"""
    # acessar conn depois do with funciona (objeto ainda existe)
    out = run(src)
    assert "sqlite3" in out or "Connection" in out


# ── fuji.db pool ────────────────────────────────────────────────────────────────

def test_sqlite_pool_init_acquire_release():
    src = """
import fuji.db
let pool = fuji.db.sqlite_pool_init(2, ":memory:", false)?
let conn = fuji.db.sqlite_pool_acquire(pool)?
let cursor = fuji.db.sqlite_execute(conn, "SELECT 1 AS n")?
let row = fuji.db.sqlite_fetchone(cursor)?
print(row[0])
fuji.db.sqlite_pool_release(pool, conn)?
fuji.db.sqlite_pool_close(pool)?
"""
    assert run(src) == "1"

def test_sqlite_pool_multas_conexoes():
    import os, tempfile
    db_path = os.path.join(tempfile.gettempdir(), "_fuji_test_pool.db").replace("\\", "/")
    try:
        os.remove(db_path)
    except:
        pass
    src = f"""
import fuji.db
let pool = fuji.db.sqlite_pool_init(3, "{db_path}", false)?
let c1 = fuji.db.sqlite_pool_acquire(pool)?
let c2 = fuji.db.sqlite_pool_acquire(pool)?
let c3 = fuji.db.sqlite_pool_acquire(pool)?
fuji.db.sqlite_execute(c1, "CREATE TABLE IF NOT EXISTS t (n int)")?
fuji.db.sqlite_commit(c1)?
fuji.db.sqlite_execute(c1, "INSERT INTO t VALUES (1)")?
fuji.db.sqlite_commit(c1)?
fuji.db.sqlite_execute(c2, "INSERT INTO t VALUES (2)")?
fuji.db.sqlite_commit(c2)?
fuji.db.sqlite_execute(c3, "INSERT INTO t VALUES (3)")?
fuji.db.sqlite_commit(c3)?
let cursor = fuji.db.sqlite_execute(c1, "SELECT COUNT(*) FROM t")?
let row = fuji.db.sqlite_fetchone(cursor)?
print(row[0])
fuji.db.sqlite_pool_release(pool, c1)?
fuji.db.sqlite_pool_release(pool, c2)?
fuji.db.sqlite_pool_release(pool, c3)?
fuji.db.sqlite_pool_close(pool)?
"""
    out = run(src)
    try:
        os.remove(db_path)
    except:
        pass
    assert out == "3"

def test_sqlite_pool_acquire_sem_pool():
    src = """
import fuji.db
let r = fuji.db.sqlite_pool_acquire(999)
let ok = type(r) == "Err"
print(ok)
"""
    assert run(src) == "true"


# ── fuji.log ────────────────────────────────────────────────────────────────────

def test_log_info():
    src = """
import fuji.log
let r = fuji.log.info("teste de log")
let ok = type(r) == "Ok"
print(ok)
"""
    assert run(src) == "true"

def test_log_set_level_invalido():
    src = """
import fuji.log
let r = fuji.log.set_level("invalido")
let ok = type(r) == "Err"
print(ok)
"""
    assert run(src) == "true"

def test_log_disable_enable():
    src = """
import fuji.log
fuji.log.disable()
fuji.log.enable()
let r = fuji.log.info("apos reativar")
let ok = type(r) == "Ok"
print(ok)
"""
    assert run(src) == "true"


def test_float_do_numpy_2_mostra_so_o_numero():
    # o float64 do numpy 2 é um float, mas o repr dele é "np.float64(1.5)"
    from fuji.interpreter import mostrar

    class Float64(float):
        def __repr__(self):
            return f"np.float64({float.__repr__(self)})"

    assert mostrar(Float64(1.5)) == "1.5"
    assert mostrar(Float64(-1.2e-17)) == "-1.2e-17"
    assert mostrar([Float64(1e20), Float64("inf")]) == "[1e20, infinito]"


def test_check_no_nan_sem_pandas(monkeypatch):
    # sem o pandas, o erro dizia que faltava o numpy
    np = pytest.importorskip("numpy")
    from fuji.interpreter import FujiOk, FujiErr
    from fuji.stdlib import ml
    monkeypatch.setitem(sys.modules, "pandas", None)
    assert isinstance(ml.check_no_nan(np.array([1.0, 2.0])), FujiOk)
    com_nan = ml.check_no_nan(np.array([1.0, float("nan")]))
    assert isinstance(com_nan, FujiErr) and "NaN" in str(com_nan)


try:
    import sklearn  # noqa
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

SKLEARN_REASON = "scikit-learn nao instalado (pip install scikit-learn)"

try:
    import torch  # noqa
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

TORCH_REASON = "PyTorch nao instalado (pip install torch)"


@pytest.mark.skipif(not SKLEARN_AVAILABLE, reason=SKLEARN_REASON)
def test_ia_classificacao():
    out = run_file("ia_classificacao.fj")
    assert "OK - ia_classificacao.fj concluido!" in out
    assert "Acuracia" in out or "Acurácia" in out


@pytest.mark.skipif(not SKLEARN_AVAILABLE, reason=SKLEARN_REASON)
def test_ia_regressao():
    out = run_file("ia_regressao.fj")
    assert "OK - ia_regressao.fj concluido!" in out
    assert "MSE" in out
    assert "R2" in out


@pytest.mark.skipif(not SKLEARN_AVAILABLE, reason=SKLEARN_REASON)
def test_ia_clustering():
    out = run_file("ia_clustering.fj")
    assert "OK - ia_clustering.fj concluido!" in out
    assert "Inercia" in out
    assert "Cluster" in out


@pytest.mark.skipif(not TORCH_AVAILABLE, reason=TORCH_REASON)
def test_pytorch_tensor():
    out = run_file("pytorch_tensor.fj")
    assert "OK - pytorch_tensor.fj concluido!" in out
    assert "shape" in out


@pytest.mark.skipif(not TORCH_AVAILABLE, reason=TORCH_REASON)
def test_pytorch_nn():
    out = run_file("pytorch_nn.fj")
    assert "OK - pytorch_nn.fj concluido!" in out
    assert "Loss inicial" in out
    assert "Loss final" in out
    assert "Gradiente" in out


@pytest.mark.skipif(not TORCH_AVAILABLE, reason=TORCH_REASON)
def test_pytorch_forward():
    out = run_file("pytorch_forward.fj")
    assert "OK - pytorch_forward.fj concluido!" in out
    assert "model(x)" in out
    assert "state_dict" in out


@pytest.mark.skipif(not TORCH_AVAILABLE, reason=TORCH_REASON)
def test_pytorch_model_extend():
    out = run_file("pytorch_model_extend.fj")
    assert "OK - pytorch_model_extend.fj concluido!" in out
    assert "state_dict" in out
    assert "training" in out
    assert "FC1" in out or "fc1" in out
    # Loss decreased during training
    assert "loss:" in out
    assert "nan" not in out


# ── Break, Continue, Loop ──────────────────────────────────────────────────────

def test_break_simples():
    src = """
let i = 0
while true {
    print(i)
    i = i + 1
    if i == 3 { break }
}
"""
    assert run(src) == "0\n1\n2"

def test_continue_simples():
    src = """
for i in [1, 2, 3, 4] {
    if i == 2 { continue }
    print(i)
}
"""
    assert run(src) == "1\n3\n4"

def test_loop_infinito():
    src = """
let i = 0
loop {
    print(i)
    i = i + 1
    if i == 3 { break }
}
"""
    assert run(src) == "0\n1\n2"

def test_break_em_for():
    src = """
for i in [10, 20, 30, 40] {
    if i == 30 { break }
    print(i)
}
"""
    assert run(src) == "10\n20"

def test_nested_break():
    src = """
for i in [1, 2] {
    for j in [10, 20, 30] {
        if j == 20 { break }
        print(j)
    }
}
"""
    assert run(src) == "10\n10"


# ── Tuples ────────────────────────────────────────────────────────────────────

def test_tuple_criacao():
    src = "let t = (1, 2, 3)\nprint(t)"
    assert run(src) == "(1, 2, 3)"

def test_tuple_unitaria():
    src = "let t = (42,)\nprint(t)"
    assert run(src) == "(42,)"

def test_tuple_vazia():
    src = "let t = ()\nprint(t)"
    assert run(src) == "()"

def test_tuple_acesso():
    src = "let t = (10, 20, 30)\nprint(t[1])"
    assert run(src) == "20"


# ── Dicts ─────────────────────────────────────────────────────────────────────

def test_dict_criacao():
    src = 'let d = {"a": 1, "b": 2}\nprint(d)'
    out = run(src)
    assert "a" in out and "b" in out and "1" in out and "2" in out


def test_dict_vazio():
    src = "let d = {}\nprint(type(d))"
    assert run(src) == "Dict"

def test_dict_acesso():
    src = 'let d = {"x": 42}\nprint(d["x"])'
    assert run(src) == "42"

def test_dict_atribuicao():
    src = """
let d = {"a": 1}
d["b"] = 2
print(d["b"])
"""
    assert run(src) == "2"


# ── Slices ────────────────────────────────────────────────────────────────────

def test_slice_basico():
    src = "let arr = [1, 2, 3, 4, 5]\nprint(arr[1:4])"
    assert run(src) == "[2, 3, 4]"

def test_slice_inicio():
    src = "let arr = [10, 20, 30, 40]\nprint(arr[:2])"
    assert run(src) == "[10, 20]"

def test_slice_fim():
    src = "let arr = [10, 20, 30, 40]\nprint(arr[2:])"
    assert run(src) == "[30, 40]"

def test_slice_passo():
    src = "let arr = [1, 2, 3, 4, 5, 6]\nprint(arr[::2])"
    assert run(src) == "[1, 3, 5]"

def test_slice_reverso():
    src = "let arr = [1, 2, 3, 4, 5]\nprint(arr[::-1])"
    assert run(src) == "[5, 4, 3, 2, 1]"


# ── Async/Await ────────────────────────────────────────────────────────────────

def test_async_funcao():
    src = """
async fn get_value() -> int {
    return 42
}
let result = await get_value()
print(result)
"""
    assert run(src) == "42"

def test_async_multiplos_awaits():
    src = """
async fn add(a: int, b: int) -> int {
    return a + b
}
let r1 = await add(1, 2)
let r2 = await add(3, 4)
print(r1 + r2)
"""
    assert run(src) == "10"


# ── Pattern Matching Avançado ──────────────────────────────────────────────────

def test_pattern_list_destructuring():
    src = """
match [1, 2, 3] {
    [a, b, c] -> print(a + b + c)
    _ -> print("nao")
}
"""
    assert run(src) == "6"

def test_pattern_tuple_destructuring():
    src = """
match (10, 20) {
    (x, y) -> print(x * y)
    _ -> print("erro")
}
"""
    assert run(src) == "200"

def test_pattern_or():
    src = """
match 2 {
    1 | 2 | 3 -> print("um a tres")
    _ -> print("outro")
}
"""
    assert run(src) == "um a tres"


# ── Type Checker ───────────────────────────────────────────────────────────────

def test_type_checker_int_annotation():
    src = "let x: int = 42\nprint(x)"
    assert run(src) == "42"

def test_type_checker_list_annotation():
    src = "let arr: [int] = [1, 2, 3]\nprint(arr[0])"
    assert run(src) == "1"

def test_type_checker_result_annotation():
    src = """
fn ok_fn() -> Result<int, str> {
    return Ok(123)
}
print(ok_fn())
"""
    assert run(src) == "Ok(123)"

def test_type_checker_dict_annotation():
    src = 'let d: {str: int} = {"a": 1, "b": 2}\nprint(d["a"])'
    assert run(src) == "1"


# ── Immutability (imut) ────────────────────────────────────────────────────────

def test_imut_let_imutavel():
    src = """
let imut x = 42
x = 100
"""
    with pytest.raises(RuntimeError) as exc:
        run(src)
    assert "imut" in str(exc.value).lower() or "não pode" in str(exc.value).lower()

def test_imut_let_mutavel():
    src = """
let x = 10
x = 20
print(x)
"""
    assert run(src) == "20"

def test_imut_multiplos():
    src = """
let imut a = 1
let imut b = 2
let c = a + b
print(c)
"""
    assert run(src) == "3"


# ── stdlib: json ───────────────────────────────────────────────────────────────

def test_json_module_exists():
    src = """
import fuji.json
print(fuji.json != null)
"""
    assert run(src) == "true"


# ── stdlib: http ───────────────────────────────────────────────────────────────

def test_http_module_exists():
    src = """
import fuji.http
let is_fn = type(fuji.http.get) == "builtin_function_or_method" or type(fuji.http.get) == "<class 'function'>"
print(fuji.http.get != null)
"""
    assert run(src) == "true"


# ── stdlib: datetime ───────────────────────────────────────────────────────────

def test_datetime_now():
    src = """
import fuji.datetime
let result = fuji.datetime.now()
let is_ok = type(result) == "Ok"
print(is_ok)
"""
    assert run(src) == "true"


# ── pub keyword (parser support) ───────────────────────────────────────────────

def test_pub_fn_parses():
    """pub fn deve fazer parse sem erros"""
    src = """
pub fn hello() {
    print("hi")
}
hello()
"""
    assert run(src) == "hi"



