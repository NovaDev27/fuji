"""tests/test_types_and_assignment.py — Common mistakes Fuji has to catch
1. `type` constructor: checks the count, names and kinds of the values.
2. `=` in the condition of `if`/`while` becomes a parse error with a `==` tip.
3. Field assignment (`g.field = x`) works and checks the kind.
"""
import io
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer       import Lexer
from fuji.parser      import Parser, ParseError
from fuji.interpreter import Interpreter, FujiOutput


SPENT = """
type Spent {
    description: str
    cents: int
    category: str
}
"""


def run(src):
    tokens = Lexer(src).tokenize()
    prog   = Parser(tokens).parse()
    out    = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(prog)
    return out.getvalue().strip()


def runtime_error(src) -> str:
    with pytest.raises(RuntimeError) as exc:
        run(src)
    return str(exc.value)


def parse_error(src) -> str:
    with pytest.raises(ParseError) as exc:
        run(src)
    return str(exc.value)


# ── 1. Constructor ────────────────────────────────────────────────────────────

def test_valid_constructor():
    assert run(SPENT + 'print(Spent("Light", 12790, "house"))') == \
        'Spent { description: "Light", cents: 12790, category: "house" }'


def test_constructor_with_a_missing_value():
    msg = runtime_error(SPENT + 'Spent("Light", 12790)')
    assert "Spent" in msg
    assert "3 values" in msg
    assert "got 2" in msg
    assert "category" in msg


def test_constructor_with_an_extra_value():
    # the classic mistake: 127,90 with a comma becomes two values
    msg = runtime_error(SPENT + 'Spent("Light", 127,90, "house")')
    assert "3 values" in msg
    assert "got 4" in msg


def test_constructor_with_the_wrong_kind():
    # swapped order: description gets a number
    msg = runtime_error(SPENT + 'Spent(12790, "Light", "house")')
    assert "description" in msg
    assert "str" in msg
    assert "int" in msg


def test_constructor_text_in_an_int_field():
    msg = runtime_error(SPENT + 'Spent("Light", "12790", "house")')
    assert "cents" in msg


def test_constructor_bool_does_not_count_as_int():
    msg = runtime_error(SPENT + 'Spent("Light", true, "house")')
    assert "cents" in msg


def test_constructor_int_counts_as_float():
    src = 'type P {\n    value: float\n}\nprint(P(10).value)'
    assert run(src) == "10"


def test_constructor_float_does_not_count_as_int():
    msg = runtime_error(SPENT + 'Spent("Light", 127.9, "house")')
    assert "cents" in msg


def test_nullable_field_accepts_null_and_can_be_missing():
    src = ('type U {\n    name: str\n    city: str?\n}\n'
           'print(U("Ana", null))\nprint(U("Bea"))')
    assert run(src) == 'U { name: "Ana", city: null }\nU { name: "Bea", city: null }'


def test_non_nullable_field_refuses_null():
    msg = runtime_error(SPENT + 'Spent("Light", null, "house")')
    assert "cents" in msg


def test_field_of_another_type():
    src = (SPENT + 'type Month {\n    name: str\n    larger: Spent\n}\n'
           'print(Month("ten", Spent("Light", 1, "house")).larger.description)')
    assert run(src) == "Light"
    msg = runtime_error(SPENT + 'type Month {\n    name: str\n    larger: Spent\n}\nMonth("ten", "Light")')
    assert "larger" in msg


def test_list_field():
    src = 'type L {\n    items: [int]\n}\nprint(L([1, 2]).items.len())'
    assert run(src) == "2"
    msg = runtime_error('type L {\n    items: [int]\n}\nL(5)')
    assert "items" in msg


def test_list_field_checks_the_items():
    msg = runtime_error('type L {\n    items: [int]\n}\nL([1, "two"])')
    assert "items" in msg


def test_constructor_with_names_in_any_order():
    src = SPENT + 'print(Spent(category="house", description="Light", cents=12790))'
    assert run(src) == 'Spent { description: "Light", cents: 12790, category: "house" }'


def test_constructor_mixes_position_and_name():
    src = SPENT + 'print(Spent("Light", 12790, category="house"))'
    assert run(src) == 'Spent { description: "Light", cents: 12790, category: "house" }'


def test_constructor_with_a_name_that_does_not_exist():
    msg = runtime_error(SPENT + 'Spent(description="Light", value=12790, category="house")')
    assert "value" in msg
    assert "cents" in msg   # the tip lists the fields that exist


def test_constructor_with_a_repeated_field():
    msg = runtime_error(SPENT + 'Spent("Light", 12790, "house", description="Water")')
    assert "description" in msg


def test_type_without_a_known_annotation_does_not_break():
    # types Fuji doesn't check (e.g. Tuple, Python types) still accept anything
    src = 'type T {\n    x: any\n    y: Tuple\n}\nprint(T(1, "a").y)'
    assert run(src) == "a"


# ── 2. `=` in the condition ──────────────────────────────────────────────────

def test_if_with_one_equals_is_an_error():
    msg = parse_error('let x = 1\nif x = 2 {\n    print("went in")\n}')
    assert "==" in msg
    assert "Line 2" in msg


def test_if_with_a_field_and_one_equals_is_an_error():
    msg = parse_error(SPENT + 'let g = Spent("Light", 1, "house")\nif g.category = "house" {\n    print("x")\n}')
    assert "==" in msg


def test_else_if_with_one_equals_is_an_error():
    msg = parse_error('let x = 1\nif x == 3 {\n    print("a")\n} else if x = 2 {\n    print("b")\n}')
    assert "==" in msg


def test_while_with_one_equals_is_an_error():
    msg = parse_error('let x = 1\nwhile x = 2 {\n    break\n}')
    assert "==" in msg


def test_if_with_two_equals_still_works():
    assert run('let x = 2\nif x == 2 {\n    print("sim")\n}') == "sim"


def test_assignment_inside_the_if_still_works():
    assert run('let x = 1\nif x == 1 {\n    x = 5\n}\nprint(x)') == "5"


# ── 3. Field assignment ──────────────────────────────────────────────────────

def test_assign_field():
    src = SPENT + 'let g = Spent("Light", 12790, "house")\ng.cents = 100\nprint(g.cents)'
    assert run(src) == "100"


def test_assigning_a_field_inside_a_function_changes_the_original():
    src = (SPENT + 'fn reset(g: Spent) {\n    g.cents = 1\n}\n'
           'let g = Spent("Light", 12790, "house")\nreset(g)\nprint(g.cents)')
    assert run(src) == "1"


def test_assigning_a_field_that_does_not_exist():
    msg = runtime_error(SPENT + 'let g = Spent("Light", 12790, "house")\ng.value = 100')
    assert "value" in msg
    assert "cents" in msg


def test_assigning_a_field_with_the_wrong_kind():
    msg = runtime_error(SPENT + 'let g = Spent("Light", 12790, "house")\ng.cents = "hundred"')
    assert "cents" in msg


# ── 4. The `in` operator ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("count, response", [
    ('"a" in {"a": 1}', "true"),            # in a dictionary, looks for the key
    ('"b" in {"a": 1}', "false"),
    ('1 in {"a": 1}', "false"),             # not the value
    ('"a" in {}', "false"),
    ('not ("a" in {"a": 1})', "false"),
    ('1 in tup(1, 2)', "true"),
    ('3 in tup(1, 2)', "false"),
    ('2 in [1, 2]', "true"),
    ('2 in range(3)', "true"),
    ('"b" in "abc"', "true"),
])
def test_in_looks_inside_dictionary_tuple_list_and_text(count, response):
    assert run(f"print({count})") == response


def test_in_on_a_dictionary_built_little_by_little():
    assert run('let v = {}\nlet k = "x"\nv[k] = 0\nif k in v { print("has") }') == "has"


@pytest.mark.parametrize("count, kind", [("1 in 5", "int"), ("1 in true", "bool"), ("1 in null", "null")])
def test_in_where_it_can_not_search_warns_instead_of_answering_false(count, kind):
    msg = runtime_error(f"print({count})")
    assert f"search with 'in' inside {kind}" in msg and "INTERNAL" not in msg


def test_in_number_inside_text_teaches_to_convert():
    msg = runtime_error('print(1 in "abc1")')
    assert "str(" in msg and "INTERNAL" not in msg


def test_in_a_list_can_not_be_a_dictionary_key():
    msg = runtime_error('print([1] in {"a": 1})')
    assert "key" in msg and "INTERNAL" not in msg
