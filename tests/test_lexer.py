"""tests/test_lexer.py — Full tests of the Fuji lexer"""
import pytest, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer import Lexer, LexerError
from fuji.token import TokenType


def lex(src):
    return [t for t in Lexer(src).tokenize() if t.type != TokenType.EOF]


# ── Keywords ──────────────────────────────────────────────────────────────────
def test_keywords_basic():
    toks = lex("fn let if else for while return")
    typs = [t.type for t in toks]
    assert all(t == TokenType.KEYWORD for t in typs)

def test_keywords_fuji():
    toks = lex("match async await type import pub test")
    assert all(t.type == TokenType.KEYWORD for t in toks)

# ── Identifiers ───────────────────────────────────────────────────────────
def test_identificador_simples():
    toks = lex("name x _variable myFunction")
    assert all(t.type == TokenType.IDENT for t in toks if t.type != TokenType.NEWLINE)

def test_identifier_with_numbers():
    toks = lex("var1 x2 _abc3")
    assert all(t.type == TokenType.IDENT for t in toks if t.type != TokenType.NEWLINE)

# ── Whole number literals ─────────────────────────────────────────────────────────
def test_ints():
    assert lex("0")[0].value   == "0"
    assert lex("42")[0].value  == "42"
    assert lex("999")[0].value == "999"

def test_int_hex():
    toks = lex("0xFF 0x1A")
    assert all(t.type == TokenType.INT for t in toks if t.type != TokenType.NEWLINE)

def test_int_separator():
    toks = lex("1_000_000")
    assert toks[0].type  == TokenType.INT
    assert toks[0].value == "1000000"

# ── Literais float ────────────────────────────────────────────────────────────
def test_floats():
    assert lex("3.14")[0].type == TokenType.FLOAT
    assert lex("0.5")[0].type  == TokenType.FLOAT

def test_float_scientific_notation():
    toks = lex("1e10 2.5e-3")
    assert all(t.type == TokenType.FLOAT for t in toks if t.type != TokenType.NEWLINE)

# ── Strings ───────────────────────────────────────────────────────────────────
def test_string_simples():
    t = lex('"Hello, Fuji"')[0]
    assert t.type  == TokenType.STRING
    assert t.value == "Hello, Fuji"

def test_string_escape():
    t = lex('"line\\nnew"')[0]
    assert "\n" in t.value

def test_string_empty():
    t = lex('""')[0]
    assert t.type  == TokenType.STRING
    assert t.value == ""

# ── Bool e null ───────────────────────────────────────────────────────────────
def test_bool():
    assert lex("true")[0].type  == TokenType.BOOL
    assert lex("false")[0].type == TokenType.BOOL

def test_null():
    assert lex("null")[0].type == TokenType.NULL

# ── Operadores Fuji ───────────────────────────────────────────────────────────
def test_arrow():
    t = lex("->")[0]
    assert t.type  == TokenType.ARROW
    assert t.value == "->"

def test_coalesce():
    t = lex("??")[0]
    assert t.type  == TokenType.COALESCE
    assert t.value == "??"

def test_safe_dot():
    t = lex("?.")[0]
    assert t.type  == TokenType.SAFE_DOT
    assert t.value == "?."

def test_question_mark():
    t = lex("?")[0]
    assert t.type == TokenType.QUESTION

def test_scope():
    toks = lex("::")
    assert len(toks) == 2
    assert toks[0].type == TokenType.COLON
    assert toks[0].value == ":"
    assert toks[1].type == TokenType.COLON
    assert toks[1].value == ":"

def test_dotdot():
    t = lex("..")[0]
    assert t.type  == TokenType.DOTDOT

# ── Common operators ─────────────────────────────────────────────────────────
def test_arithmetic_operators():
    toks = lex("+ - * / %")
    typs = [t.type for t in toks if t.type != TokenType.NEWLINE]
    assert TokenType.PLUS    in typs
    assert TokenType.MINUS   in typs
    assert TokenType.STAR    in typs
    assert TokenType.SLASH   in typs
    assert TokenType.PERCENT in typs

def test_comparison_operators():
    toks = lex("== != < > <= >=")
    typs = [t.type for t in toks if t.type != TokenType.NEWLINE]
    assert TokenType.EQ  in typs
    assert TokenType.NEQ in typs
    assert TokenType.LT  in typs
    assert TokenType.GT  in typs
    assert TokenType.LTE in typs
    assert TokenType.GTE in typs

# ── Punctuation ───────────────────────────────────────────────────────────────
def test_punctuation():
    toks = lex("{ } ( ) [ ] , ;")
    typs = [t.type for t in toks if t.type != TokenType.NEWLINE]
    for expected in [TokenType.LBRACE, TokenType.RBRACE,
                     TokenType.LPAREN, TokenType.RPAREN,
                     TokenType.LBRACKET, TokenType.RBRACKET,
                     TokenType.COMMA, TokenType.SEMICOLON]:
        assert expected in typs

# ── Comments ──────────────────────────────────────────────────────────────────
def test_line_comment():
    toks = lex("// this is a comment\nlet x = 1")
    typs = [t.type for t in toks if t.type not in (TokenType.NEWLINE, TokenType.EOF)]
    assert TokenType.KEYWORD in typs   # let
    assert TokenType.IDENT   in typs   # x

def test_block_comment():
    toks = lex("/* block */ let x = 42")
    typs = [t.type for t in toks if t.type not in (TokenType.NEWLINE, TokenType.EOF)]
    assert TokenType.INT in typs

# ── Position (line and column) ────────────────────────────────────────────────
def test_line_position():
    toks = lex("fn\nlet\nif")
    lines = [t.line for t in toks if t.type == TokenType.KEYWORD]
    assert lines == [1, 2, 3]

def test_position_column():
    toks = lex("fn name(")
    assert toks[0].col == 1   # fn
    assert toks[1].col == 4   # name
    assert toks[2].col == 8   # (

# ── Errors that teach ─────────────────────────────────────────────────────────
def test_unclosed_string():
    with pytest.raises(LexerError) as exc:
        lex('"text without an end')
    assert "Text not closed" in str(exc.value)

def test_unclosed_block_comment():
    with pytest.raises(LexerError) as exc:
        lex("/* comment without an end")
    assert "not closed" in str(exc.value).lower()

def test_invalid_character():
    with pytest.raises(LexerError) as exc:
        lex("let x = ~")
    assert "does not know the character" in str(exc.value)

def test_lone_exclamation_mark():
    with pytest.raises(LexerError) as exc:
        lex("!")
    assert "!=" in str(exc.value)

# ── Whole code ────────────────────────────────────────────────────────────────
def test_whole_function():
    src = '''fn add(a: int, b: int) -> int {
    return a + b
}'''
    toks = lex(src)
    vals = [t.value for t in toks if t.type not in (TokenType.NEWLINE,)]
    assert "fn" in vals
    assert "add" in vals
    assert "->" in vals
    assert "return" in vals

def test_null_safety():
    src = 'let name = user?.name ?? "Anonymous"'
    toks = lex(src)
    typs = [t.type for t in toks]
    assert TokenType.SAFE_DOT  in typs
    assert TokenType.COALESCE  in typs
