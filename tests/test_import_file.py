"""import "file.fj" as name: a Fuji program in more than one file."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def run_program(folder, main_, *args, cwd=None, **files):
    for name, text in {"main": main_, **files}.items():
        target = folder / (name.replace("__", "/") + ".fj")
        target.parent.mkdir(exist_ok=True)
        target.write_text(text, encoding="utf-8")
    target = [str(folder / "main.fj")] if not args else list(args)
    r = subprocess.run([sys.executable, str(ROOT / "main.py"), *target], capture_output=True,
                       encoding="utf-8", cwd=cwd or ROOT, timeout=60)
    return r.stdout + r.stderr


def test_uses_a_function_a_constant_and_a_type_from_another_file(tmp_path):
    out = run_program(tmp_path, '''
import "motor.fj" as motor
print(motor.LIMIT, motor.double(4 m))
let p = motor.create("m1")
print(p.name, motor.name_of(p))''', motor='''
import fuji.math as m
type Motor { name: str }
let LIMIT = 3
fn double(x) { return m.abs(x) * 2 }
fn create(n) { return Motor(n) }
fn name_of(x: Motor) { return x.name }''')
    assert out.split("\n")[:2] == ["3 8 m", "m1 m1"], out


def test_value_that_changes_inside_the_file_shows_outside(tmp_path):
    out = run_program(tmp_path, '''
import "count.fj" as count
count.add()
count.add()
print(count.total)
''', count='let total = 0\nfn add() { total = total + 1 }\n')
    assert out.strip() == "2"


def test_names_do_not_mix(tmp_path):
    out = run_program(tmp_path, '''
let x = 1
import "other.fj" as other
fn show() { return "from outside" }
print(x, other.x, other.use_it())''', other='let x = 2\nfn show() { return "from inside" }\nfn use_it() { return show() }\n')
    assert out.strip() == "1 2 from inside"


def test_path_counts_from_the_folder_of_the_importer_and_runs_once(tmp_path):
    out = run_program(tmp_path, '''
import "parts/a.fj" as a
import "parts/b.fj" as b
print(a.v, b.v)
''', cwd=tmp_path.parent, parts__a='import "b.fj" as b\nlet v = b.v + 1\n', parts__b='print("b ran")\nlet v = 10\n')
    assert out.split("\n")[:2] == ["b ran", "11 10"], out


def test_tests_of_the_imported_file_do_not_run_along(tmp_path):
    main_ = 'import "lib.fj" as lib\ntest "uses the lib" { expect(lib.f()).to_be(1) }\n'
    out = run_program(tmp_path, main_, lib='fn f() { return 1 }\ntest "from the lib" { expect(f()).to_be(1) }\n')
    assert "uses the lib" in out and "from the lib" not in out
    out = run_program(tmp_path, main_, "--test", str(tmp_path))
    assert "2 suites, 2 cases, 0 failures" in out


@pytest.mark.parametrize("main_, lib, pieces", [
    ('import "lib.fj"', "", ["Give a name", 'import "lib.fj" as parts']),
    ('import "lib.py" as l', "", ["is not a .fj file"]),
    ('import "gone.fj" as l', "", ['The file "gone.fj" was not found', "Looked in", "Line 1"]),
    ('import "lib.fj" as l', "let x = (1 +", ['"lib.fj" has an error', "Line 1"]),
    ('import "lib.fj" as l', "\nlet x = 1 m + 1 s", ["Line 2 of lib.fj"]),
    ('import "lib.fj" as l\n\nl.f(0)', "fn f(x) {\n\n\n\n    return 1 / x\n}", ["Line 5 of lib.fj"]),
    ('import "lib.fj" as l', 'import "main.fj" as p', []),
    ('import "lib.fj" as l', 'import "lib.fj" as me', ["in a circle"]),
    ('import "lib.fj" as l\nl.doub(1)', "fn double(x) { return x }", ["double"]),
    ('import "lib.fj" as l\nl.print(1)', "let a = 1", ["print"]),
])
def test_errors_explain(tmp_path, main_, lib, pieces):
    out = run_program(tmp_path, main_, lib=lib)
    assert "FUJI ERROR" in out
    assert "Traceback" not in out and "INTERNAL ERROR" not in out
    for t in pieces:
        assert t in out, out


def test_symbols_from_outside_do_not_get_in(tmp_path):
    """The imported file doesn't see the variables of the importer."""
    out = run_program(tmp_path, 'let secret = 1\nimport "lib.fj" as l\nl.f()', lib="fn f() { return secret }")
    assert "secret" in out and "FUJI ERROR" in out
