"""What came into the language for 1.0 (2026-12-15).
Text interpolation, map and filter, for key, value, whole division (div),
temperature as a unit and the unit check before running.
"""
import io, os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer       import Lexer, LexerError
from fuji.parser      import Parser, ParseError
from fuji.interpreter import Interpreter, FujiOutput


def run(src: str) -> str:
    out = io.StringIO()
    prog = Parser(Lexer(src).tokenize()).parse()
    Interpreter(output=FujiOutput(file=out)).run(prog)
    return out.getvalue().strip()


def error(src: str) -> str:
    with pytest.raises((LexerError, ParseError, RuntimeError)) as exc:
        run(src)
    return str(exc.value)


# ── interpolation ────────────────────────────────────────────────────────────

def test_interpolation_shows_a_variable_and_a_calculation():
    assert run('let name = "Fuji"\nlet v = 3\nprint("Hello, {name}! {v * 2}")') == "Hello, Fuji! 6"


def test_interpolation_accepts_text_and_index_inside():
    assert run('let d = {"a": 1}\nprint("a = {d["a"]}, {[5, 6][1]}")') == "a = 1, 6"


def test_interpolation_with_measurement_and_method():
    assert run('let v = 80 km/h\nprint("v = {v.to("m/s")}")') == "v = 22.2222 m/s"


def test_double_brace_and_backslash_write_the_brace():
    assert run('print("{{literal}} e \\{x\\}")') == "{literal} e {x}"


def test_text_without_braces_stays_the_same():
    assert run('print("R$ 10, nothing else")') == "R$ 10, nothing else"


def test_reais_with_the_value_right_after():
    assert run('let total = 12.5\nprint("R$ {total}")') == "R$ 12.5"


def test_empty_braces_explain():
    m = error('print("hi {}")')
    assert "Empty braces" in m and "{{}}" in m


def test_unclosed_brace_explains():
    m = error('print("hi {name")')
    assert "The closing brace" in m and "{{" in m


def test_brace_with_something_that_is_not_a_value_suggests_a_double_brace():
    m = error('print("POST {title: str}")')
    assert "is not a value" in m and "{{" in m and "Line 1" in m


def test_error_inside_the_interpolation_has_a_line():
    m = error('let x = 1\nprint("{x / 0}")')
    assert "Division by zero" in m and "Line 2" in m


# ── map and filter ─────────────────────────────────────────────────────────────

def test_map_and_filter():
    assert run("let l = [1, 2, 3, 4]\nprint(l.map(|x| x * 10), l.filter(|x| x % 2 == 0))") == \
        "[10, 20, 30, 40] [2, 4]"


def test_map_with_a_named_function_and_measurements():
    assert run("fn double(x) { return x * 2 }\nprint([1 m, 2 m].map(double))") == "[2 m, 4 m]"


def test_map_without_a_function_explains():
    m = error("print([1].map(3))")
    assert ".map() takes a function" in m and "|x|" in m


# ── for key, value ───────────────────────────────────────────────────────────

def test_for_key_value_on_a_dictionary():
    src = 'let d = {"a": 1, "b": 2}\nfor key, value in d {\n    print(key, value)\n}'
    assert run(src).splitlines() == ["a 1", "b 2"]


def test_for_unpacks_pairs():
    assert run("for a, b in [(1, 2), (3, 4)] { print(a + b) }").split() == ["3", "7"]


def test_for_with_two_names_on_a_simple_list_explains():
    m = error("for a, b in [1, 2] { print(a) }")
    assert "needs pairs" in m and "range(len(list))" in m


def test_for_with_too_many_parts_explains():
    m = error("for a, b in [(1, 2, 3)] { print(a) }")
    assert "2 parts" in m


def test_for_with_one_name_stays_the_same():
    assert run('let d = {"a": 1}\nfor k in d { print(k) }') == "a"


# ── div ──────────────────────────────────────────────────────────────────────

def test_whole_div():
    assert run("print(7 div 2, -7 div 2, 7 % 2, 7.5 div 2)") == "3 -4 1 3"


def test_div_does_not_fall_for_float_noise():
    assert run("print(0.3 div 0.1)") == "3"


def test_div_by_zero():
    assert "Division by zero" in error("print(7 div 0)")


def test_div_between_measurements_of_the_same_kind_counts_how_many_fit():
    assert run("print(10 m div 3 m, 1 m div 10 cm)") == "3 10"


def test_div_measurement_by_a_number_explains():
    m = error("let a = 10 m\nlet b = 3\nprint(a / b, a div b)")
    assert "div on measurements" in m


def test_slash_slash_is_still_a_comment():
    assert run("print(7) // whole division is div") == "7"


# ── temperature ──────────────────────────────────────────────────────────────

def test_temperature_converts():
    assert run('let t = 25 °C\nprint(t.to("K"), t.to("°F"), 100 C .to("F"), -40 C .to("F"))') == \
        "298.15 K 77 °F 212 F -40 F"


def test_temperature_difference_comes_out_in_kelvin():
    assert run("print(30 C - 25 C, 25 C + 5 K, 25 C - 5 K)") == "5 K 30 C 20 C"


def test_negative_temperature_stays_in_its_scale():
    assert run('print(-10 C, (-10 C).to("K"))') == "-10 C 263.15 K"


def test_comparing_temperatures_of_different_scales():
    assert run("print(0 C == 273.15 K, 32 F == 0 C, 20 C < 30 C)") == "true true true"


def test_mean_of_temperatures():
    assert run("import fuji.units\nprint(fuji.units.mean([20 °C, 30 °C]))") == "25 °C"


def test_kelvin_goes_into_energy_math():
    # Q = m · c · ΔT
    src = "let c = 4186 J / (1 kg * 1 K)\nlet dt = 80 C - 20 C\nprint(2 kg * c * dt)"
    assert run(src) == "502320 J"


def test_adding_two_temperatures_explains():
    m = error("let a = 20 C\nlet b = 30 C\nprint(a + b)")
    assert "two temperatures" in m and "5 K" in m


def test_multiplying_celsius_explains():
    m = error("let t = 20 °C\nprint(t * 2)")
    assert "zero heat" in m and 't.to("K")' in m


def test_temperature_and_length_is_an_error():
    m = error("let t = 20 C\nprint(t + 1 m)")
    assert "temperature" in m and "length" in m


# ── units checked before running ─────────────────────────────────────────────

def test_unit_error_shows_before_running():
    out = io.StringIO()
    prog = Parser(Lexer('print("started")\nlet d = 2 m\nlet x = d + 3 s').tokenize()).parse()
    with pytest.raises(RuntimeError) as exc:
        Interpreter(output=FujiOutput(file=out)).run(prog)
    m = str(exc.value)
    assert "before running" in m and "Line 3" in m and "length (m)" in m
    assert out.getvalue() == ""     # nothing ran


def test_check_follows_math_with_a_variable():
    m = error("let v = 80 km/h\nlet t = 30 min\nlet d = v * t\nprint(d < 10 s)")
    assert "before running" in m and "length" in m and "time" in m


def test_check_finds_impossible_conversion():
    m = error('let a = 3 m\nprint(a.to("s"))')
    assert "before running" in m and "convert" in m


def test_check_respects_a_parameter_with_the_same_name():
    src = "let v = 2 m\nfn f(v) { return v + 1 s }\nprint(f(3 s))"
    assert run(src) == "4 s"


def test_check_respects_let_inside_a_block():
    src = "let y = 2 s\nif true {\n    let y = 3 m\n    print(y + 1 m)\n}"
    assert run(src) == "4 m"


def test_check_gives_up_on_a_reassigned_variable():
    assert run("let w = 5 m\nw = 3 s\nprint(w + 1 s)") == "4 s"


def test_check_does_not_look_inside_try():
    assert run('try { print(1 m + 1 s) } catch e { print("caught") }') == "caught"


def test_check_does_not_trust_a_global_redefined_inside_a_function():
    src = "let x = 1 m\nfn f() { return x + 1 s }\nlet x = 2 s\nprint(f())"
    assert run(src) == "3 s"


# ── review of 0.3 (bugs found) ──────────────────────────────────────────────

def test_interpolation_with_an_unknown_name_suggests_a_double_brace():
    # "/products/{id}" without a variable id: the tip can't say to use quotes
    m = error('print("/products/{id}")')
    assert "{{id}}" in m and "put it in quotes" not in m and "Line 1" in m


def test_interpolation_with_slash_slash_explains_instead_of_erasing_the_math():
    # before: "{x // 2}" quietly showed 7 (the // became a comment inside the brace)
    m = error('let x = 7\nprint("{x // 2}")')
    assert "comment" in m and "div" in m


def test_interpolation_accepts_escaped_quotes_inside_the_brace():
    assert run('let d = {"a": 1}\nprint("{d[\\"a\\"]}")') == "1"


def test_json_text_with_escaped_quotes_suggests_a_double_brace():
    # before: "The closing brace is missing", but the brace was closed
    m = error('print("{\\"a\\": 1}")')
    assert "closing brace" not in m and "{{" in m


def test_syntax_error_shows_the_text_and_not_the_internal_list():
    m = error('let x = 1\nprint([1 "a{x}"])')
    assert "'a{x}'" in m and "code" not in m and "Token(" not in m


def test_div_that_overflows_explains_instead_of_an_internal_error():
    m = error("print(1e308 div 1e-10)")
    assert "INTERNAL ERROR" not in m and "infinity" in m


def test_check_does_not_accuse_a_function_called_inside_try():
    src = ('fn f() {\n    return 2 m + 3 s\n}\n'
           'fn g() { return f() }\n'
           'try { g() } catch e { print("caught") }')
    assert run(src) == "caught"


def test_check_does_not_accuse_a_lambda_called_inside_try():
    src = 'let h = || 20 C * 2\ntry { h() } catch e { print("caught") }'
    assert run(src) == "caught"


def test_check_still_accuses_a_function_outside_try():
    m = error('fn f() {\n    return 2 m + 3 s\n}\nprint("x")')
    assert "before running" in m and "Line 2" in m


def test_check_accuses_an_if_that_never_runs_like_a_compiler():
    m = error('if false {\n    print(2 m + 3 s)\n}\nprint("x")')
    assert "before running" in m and "Line 2" in m


# ── review of 1.0.1 ──────────────────────────────────────────────────────────

def test_div_with_a_big_number_does_not_round_up():
    assert run("print(10000000000.7 div 1.0)") == "10000000000"
    assert run("print(1999999999999.5 div 1.0)") == "1999999999999"
    assert run("print(10000000000.7 m div 1 m)") == "10000000000"


def test_div_still_ignores_float_noise():
    assert run("print(0.3 div 0.1)\nprint(0.7 div 0.1)\nprint(4.35 div 0.05)\nprint(-0.3 div 0.1)") \
        == "3\n7\n87\n-3"
    assert run("print(0.3 m div 10 cm)") == "3"


def test_for_with_the_same_name_twice_is_an_error():
    m = error("for a, a in [[1, 2]] { print(a) }")
    assert "shows up twice" in m and "for _, value" in m


def test_for_accepts_repeated_underscore():
    assert run('for _, _ in [[1, 2]] { print("ok") }') == "ok"


def test_python_format_in_the_brace_suggests_round():
    m = error('let x = 3.14159\nprint("{x:.2f}")')
    assert "has no format" in m and "fuji.math.round(x, 2)" in m and "import fuji.math" in m
    m = error('let v = 2.5\nprint("{v:>8}")')
    assert 'write only the value: "{v}"' in m


def test_round_suggested_works():
    assert run('import fuji.math\nlet x = 3.14159\nprint("{fuji.math.round(x, 2)}")') == "3.14"
