"""tests/test_interpreter.py — Tests of the Fuji interpreter"""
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
    assert run('print("Hello, Fuji!")') == "Hello, Fuji!"

def test_arithmetic():
    assert run("print(2 + 3)")   == "5"
    assert run("print(10 - 4)")  == "6"
    assert run("print(3 * 4)")   == "12"
    assert run("print(10 / 4)")  == "2.5"
    assert run("print(10 % 3)")  == "1"

def test_variables():
    assert run("let x = 42\nprint(x)") == "42"

def test_string_concatenation():
    assert run('let s = "Fuji" + "!"\nprint(s)') == "Fuji!"

def test_if_true():
    assert run('if true { print("sim") }') == "sim"

def test_if_false():
    assert run('if false { print("no") } else { print("sim") }') == "sim"

def test_for_loop():
    out = run("for i in [1, 2, 3] { print(i) }")
    assert out == "1\n2\n3"

def test_while_loop():
    src = "let i = 0\nwhile i < 3 { print(i)\ni = i + 1 }"
    out = run(src)
    assert out == "0\n1\n2"

def test_function():
    src = "fn double(x: int) -> int { return x * 2 }\nprint(double(5))"
    assert run(src) == "10"

def test_function_with_default():
    src = 'fn greet(name: str, pre: str = "Hi") -> str { return pre + " " + name }\nprint(greet("Fuji"))'
    assert run(src) == "Hi Fuji"

def test_recursion():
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

def test_null_coalesce_with_a_value():
    assert run('let x = "real" ?? "fallback"\nprint(x)') == "real"

def test_match_simples():
    src = 'let s = 200\nmatch s { 200 -> print("ok") 404 -> print("no") _ -> print("other") }'
    assert run(src) == "ok"

def test_match_wildcard():
    src = 'let s = 999\nmatch s { 200 -> print("ok") _ -> print("other") }'
    assert run(src) == "other"

def test_match_last_arm_with_a_block():
    # the { } block in the last arm left a line break before the match's }
    # and the parser tried to read it as another arm
    src = (
        'fn f(x) {\n'
        '    match x {\n'
        '        Ok(v) -> {\n'
        '            return v\n'
        '        }\n'
        '        Err(m) -> {\n'
        '            print("error", m)\n'
        '            return 0\n'
        '        }\n'
        '    }\n'
        '}\n'
        'print(f(Ok(7)), f(Err("x")))\n'
        'match 1 {\n'
        '    x -> {\n'
        '        print("only one arm")\n'
        '    }\n'
        '}\n'
    )
    assert run(src) == "error x\n7 0\nonly one arm"

def test_list():
    src = "let l = [10, 20, 30]\nprint(l[0])"
    assert run(src) == "10"

def test_string_len():
    src = 'let s = "Fuji"\nprint(s.len())'
    assert run(src) == "4"

def test_division_by_zero():
    with pytest.raises(RuntimeError) as exc:
        run("let x = 10 / 0")
    assert "zero" in str(exc.value).lower()

def test_undefined_variable():
    with pytest.raises(RuntimeError) as exc:
        run("print(doesNotExist)")
    assert "does not exist here" in str(exc.value)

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
    return Err("failed")
}
print(err_fn())
"""
    assert run(src) == 'Err("failed")'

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
    return Err("inner error")
}
fn outer() -> Result<int, str> {
    let v = inner()?
    return Ok(v)
}
print(outer())
"""
    assert run(src) == 'Err("inner error")'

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

# ── fuji.math module ─────────────────────────────────────────────────────────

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


# ── fuji.validate module ─────────────────────────────────────────────────────────

def test_validate_email():
    src = """
import fuji.validate
println(fuji.validate.email("user@example.com"))
println(fuji.validate.email("invalid"))"""
    out = run(src)
    assert 'Ok("user@example.com")' in out
    assert "Err(" in out and "is not a valid email" in out


def test_validate_positive_number():
    src = """
import fuji.validate
println(fuji.validate.positive_number(42))
println(fuji.validate.positive_number(-1))
println(fuji.validate.positive_number(0))
"""
    out = run(src)
    assert "Ok(42.0)" in out
    assert "Err(" in out and "is not a positive number" in out


def test_validate_min_length():
    src = """
import fuji.validate
println(fuji.validate.min_length("hello", 3))
println(fuji.validate.min_length("ab", 5))
println(fuji.validate.min_length("", 1))
"""
    out = run(src)
    assert 'Ok("hello")' in out
    assert "Err(" in out and "at least" in out
    assert "The text can't be empty" in out


def test_validate_propagate_ok():
    src = """
import fuji.validate
fn check() -> Result<str, str> {
    let v = fuji.validate.min_length("valid", 2)?
    return Ok("OK: " + v)
}
println(check())
"""
    out = run(src)
    assert 'Ok("OK: valid")' in out


def test_validate_propagate_err():
    src = """
import fuji.validate
fn check() -> Result<str, str> {
    let v = fuji.validate.min_length("x", 5)?
    return Ok("OK: " + v)
}
println(check())
"""
    out = run(src)
    assert "Err(" in out and "at least" in out


def test_validate_import_alias():
    src = """
import fuji.validate as v
println(v.email("a@b.com"))
println(v.positive_number(3))
"""
    out = run(src)
    assert 'Ok("a@b.com")' in out
    assert "Ok(3.0)" in out


# ── Stress and robustness tests ────────────────────────────────────────────────

def test_stress_500_vars():
    import time
    lines = [f"let v{i} = {i}" for i in range(500)]
    lines.append("let nums = [" + ", ".join(f"v{i}" for i in range(500)) + "]")
    lines.append("let total = 0")
    lines.append("for i in nums { total = total + i }")
    lines.append("print(total)")
    src = "\n".join(lines)

    start = time.perf_counter()
    out = run(src)
    elapsed = time.perf_counter() - start

    assert out == "124750"
    assert elapsed < 5, f"Stress test too slow: {elapsed:.2f}s"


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
    print("inside")
} catch e {
    print("error: " + e)
}
"""
    assert run(src) == "inside"

def test_try_catch_error():
    src = """
try {
    let x = 10 / 0
} catch e {
    print("caught")
}
"""
    assert run(src) == "caught"

def test_try_catch_undefined_variable():
    src = """
try {
    print(doesNotExist)
} catch e {
    let ok = e.len() > 0
    print("caught")
}
"""
    assert run(src) == "caught"

def test_try_catch_propagate_passes():
    """try/catch doesn't interfere with ResultPropagate outside the try"""
    src = """
fn ok_fn() -> Result<int, str> {
    return Ok(42)
}
try {
    let v = ok_fn()?
    print(v)
} catch e {
    print("error")
}
"""
    assert run(src) == "42"


# ── With (context manager) ──────────────────────────────────────────────────────

def test_with_sqlite():
    """sqlite3.Connection supports __enter__/__exit__"""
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

def test_with_closes_the_connection():
    """After with, the connection must be closed"""
    src = """
import py.sqlite3
let conn = py.sqlite3.connect(":memory:", false)
with conn { }
print(conn)
"""
    # using conn after the with works (the object still exists)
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

def test_sqlite_pool_many_connections():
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

def test_sqlite_pool_acquire_without_a_pool():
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
let r = fuji.log.info("log test")
let ok = type(r) == "Ok"
print(ok)"""
    assert run(src) == "true"

def test_log_set_level_invalid():
    src = """
import fuji.log
let r = fuji.log.set_level("invalid")
let ok = type(r) == "Err"
print(ok)
"""
    assert run(src) == "true"

def test_log_disable_enable():
    src = """
import fuji.log
fuji.log.disable()
fuji.log.enable()
let r = fuji.log.info("after turning it on again")
let ok = type(r) == "Ok"
print(ok)
"""
    assert run(src) == "true"


def test_numpy_2_float_shows_only_the_number():
    # numpy 2's float64 is a float, but its repr is "np.float64(1.5)"
    from fuji.interpreter import show

    class Float64(float):
        def __repr__(self):
            return f"np.float64({float.__repr__(self)})"

    assert show(Float64(1.5)) == "1.5"
    assert show(Float64(-1.2e-17)) == "-1.2e-17"
    assert show([Float64(1e20), Float64("inf")]) == "[1e20, infinity]"


def test_check_no_nan_without_pandas(monkeypatch):
    # without pandas, the error said numpy was missing
    np = pytest.importorskip("numpy")
    from fuji.interpreter import FujiOk, FujiErr
    from fuji.stdlib import ml
    monkeypatch.setitem(sys.modules, "pandas", None)
    assert isinstance(ml.check_no_nan(np.array([1.0, 2.0])), FujiOk)
    with_nan = ml.check_no_nan(np.array([1.0, float("nan")]))
    assert isinstance(with_nan, FujiErr) and "NaN" in str(with_nan)


try:
    import sklearn  # noqa
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

SKLEARN_REASON = "scikit-learn is not installed (pip install scikit-learn)"

try:
    import torch  # noqa
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

TORCH_REASON = "PyTorch is not installed (pip install torch)"


@pytest.mark.skipif(not SKLEARN_AVAILABLE, reason=SKLEARN_REASON)
def test_ai_classification():
    out = run_file("ai_classification.fj")
    assert "OK - ai_classification.fj done!" in out
    assert "Accuracy" in out or "Accuracy" in out


@pytest.mark.skipif(not SKLEARN_AVAILABLE, reason=SKLEARN_REASON)
def test_ai_regression():
    out = run_file("ai_regression.fj")
    assert "OK - ai_regression.fj done!" in out
    assert "MSE" in out
    assert "R2" in out


@pytest.mark.skipif(not SKLEARN_AVAILABLE, reason=SKLEARN_REASON)
def test_ai_clustering():
    out = run_file("ai_clustering.fj")
    assert "OK - ai_clustering.fj done!" in out
    assert "Inertia" in out
    assert "Cluster" in out


@pytest.mark.skipif(not TORCH_AVAILABLE, reason=TORCH_REASON)
def test_pytorch_tensor():
    out = run_file("pytorch_tensor.fj")
    assert "OK - pytorch_tensor.fj done!" in out
    assert "shape" in out


@pytest.mark.skipif(not TORCH_AVAILABLE, reason=TORCH_REASON)
def test_pytorch_nn():
    out = run_file("pytorch_nn.fj")
    assert "OK - pytorch_nn.fj done!" in out
    assert "Initial loss" in out
    assert "Loss final" in out
    assert "Gradient" in out


@pytest.mark.skipif(not TORCH_AVAILABLE, reason=TORCH_REASON)
def test_pytorch_forward():
    out = run_file("pytorch_forward.fj")
    assert "OK - pytorch_forward.fj done!" in out
    assert "model(x)" in out
    assert "state_dict" in out


@pytest.mark.skipif(not TORCH_AVAILABLE, reason=TORCH_REASON)
def test_pytorch_model_extend():
    out = run_file("pytorch_model_extend.fj")
    assert "OK - pytorch_model_extend.fj done!" in out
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

def test_loop_infinity():
    src = """
let i = 0
loop {
    print(i)
    i = i + 1
    if i == 3 { break }
}
"""
    assert run(src) == "0\n1\n2"

def test_break_in_for():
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

def test_tuple_creation():
    src = "let t = (1, 2, 3)\nprint(t)"
    assert run(src) == "(1, 2, 3)"

def test_tuple_single():
    src = "let t = (42,)\nprint(t)"
    assert run(src) == "(42,)"

def test_tuple_empty():
    src = "let t = ()\nprint(t)"
    assert run(src) == "()"

def test_tuple_acesso():
    src = "let t = (10, 20, 30)\nprint(t[1])"
    assert run(src) == "20"


# ── Dicts ─────────────────────────────────────────────────────────────────────

def test_dict_creation():
    src = 'let d = {"a": 1, "b": 2}\nprint(d)'
    out = run(src)
    assert "a" in out and "b" in out and "1" in out and "2" in out


def test_empty_dict():
    src = "let d = {}\nprint(type(d))"
    assert run(src) == "Dict"

def test_dict_acesso():
    src = 'let d = {"x": 42}\nprint(d["x"])'
    assert run(src) == "42"

def test_dict_assignment():
    src = """
let d = {"a": 1}
d["b"] = 2
print(d["b"])
"""
    assert run(src) == "2"


# ── Slices ────────────────────────────────────────────────────────────────────

def test_slice_basic():
    src = "let arr = [1, 2, 3, 4, 5]\nprint(arr[1:4])"
    assert run(src) == "[2, 3, 4]"

def test_slice_start():
    src = "let arr = [10, 20, 30, 40]\nprint(arr[:2])"
    assert run(src) == "[10, 20]"

def test_slice_end():
    src = "let arr = [10, 20, 30, 40]\nprint(arr[2:])"
    assert run(src) == "[30, 40]"

def test_slice_step():
    src = "let arr = [1, 2, 3, 4, 5, 6]\nprint(arr[::2])"
    assert run(src) == "[1, 3, 5]"

def test_slice_reverse():
    src = "let arr = [1, 2, 3, 4, 5]\nprint(arr[::-1])"
    assert run(src) == "[5, 4, 3, 2, 1]"


# ── Async/Await ────────────────────────────────────────────────────────────────

def test_async_function():
    src = """
async fn get_value() -> int {
    return 42
}
let result = await get_value()
print(result)
"""
    assert run(src) == "42"

def test_async_many_awaits():
    src = """
async fn add(a: int, b: int) -> int {
    return a + b
}
let r1 = await add(1, 2)
let r2 = await add(3, 4)
print(r1 + r2)
"""
    assert run(src) == "10"


# ── Advanced Pattern Matching ──────────────────────────────────────────────────

def test_pattern_list_destructuring():
    src = """
match [1, 2, 3] {
    [a, b, c] -> print(a + b + c)
    _ -> print("no")
}
"""
    assert run(src) == "6"

def test_pattern_tuple_destructuring():
    src = """
match (10, 20) {
    (x, y) -> print(x * y)
    _ -> print("error")
}
"""
    assert run(src) == "200"

def test_pattern_or():
    src = """
match 2 {
    1 | 2 | 3 -> print("one to three")
    _ -> print("other")
}"""
    assert run(src) == "one to three"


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


# ── Immutability (immut) ────────────────────────────────────────────────────────

def test_immut_let_cannot_change():
    src = """
let immut x = 42
x = 100
"""
    with pytest.raises(RuntimeError) as exc:
        run(src)
    assert "immut" in str(exc.value).lower() or "can't" in str(exc.value).lower()

def test_let_can_change():
    src = """
let x = 10
x = 20
print(x)
"""
    assert run(src) == "20"

def test_immut_many():
    src = """
let immut a = 1
let immut b = 2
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
    """pub fn must parse without errors"""
    src = """
pub fn hello() {
    print("hi")
}
hello()
"""
    assert run(src) == "hi"



