"""tests/test_lexer.py — Testes completos do Lexer Fuji"""
import pytest, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer import Lexer, LexerError
from fuji.token import TokenType


def lex(src):
    return [t for t in Lexer(src).tokenize() if t.type != TokenType.EOF]


# ── Keywords ──────────────────────────────────────────────────────────────────
def test_keywords_basicos():
    toks = lex("fn let if else for while return")
    typs = [t.type for t in toks]
    assert all(t == TokenType.KEYWORD for t in typs)

def test_keywords_fuji():
    toks = lex("match async await type import pub modulo test esperar")
    assert all(t.type == TokenType.KEYWORD for t in toks)

# ── Identificadores ───────────────────────────────────────────────────────────
def test_identificador_simples():
    toks = lex("nome x _variavel minhaFuncao")
    assert all(t.type == TokenType.IDENT for t in toks if t.type != TokenType.NEWLINE)

def test_identificador_com_numeros():
    toks = lex("var1 x2 _abc3")
    assert all(t.type == TokenType.IDENT for t in toks if t.type != TokenType.NEWLINE)

# ── Literais inteiros ─────────────────────────────────────────────────────────
def test_inteiros():
    assert lex("0")[0].value   == "0"
    assert lex("42")[0].value  == "42"
    assert lex("999")[0].value == "999"

def test_inteiro_hex():
    toks = lex("0xFF 0x1A")
    assert all(t.type == TokenType.INT for t in toks if t.type != TokenType.NEWLINE)

def test_inteiro_separador():
    toks = lex("1_000_000")
    assert toks[0].type  == TokenType.INT
    assert toks[0].value == "1000000"

# ── Literais float ────────────────────────────────────────────────────────────
def test_floats():
    assert lex("3.14")[0].type == TokenType.FLOAT
    assert lex("0.5")[0].type  == TokenType.FLOAT

def test_float_notacao_cientifica():
    toks = lex("1e10 2.5e-3")
    assert all(t.type == TokenType.FLOAT for t in toks if t.type != TokenType.NEWLINE)

# ── Strings ───────────────────────────────────────────────────────────────────
def test_string_simples():
    t = lex('"Olá, Fuji"')[0]
    assert t.type  == TokenType.STRING
    assert t.value == "Olá, Fuji"

def test_string_escape():
    t = lex('"linha\\nnova"')[0]
    assert "\n" in t.value

def test_string_vazia():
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

# ── Operadores comuns ─────────────────────────────────────────────────────────
def test_operadores_aritmeticos():
    toks = lex("+ - * / %")
    typs = [t.type for t in toks if t.type != TokenType.NEWLINE]
    assert TokenType.PLUS    in typs
    assert TokenType.MINUS   in typs
    assert TokenType.STAR    in typs
    assert TokenType.SLASH   in typs
    assert TokenType.PERCENT in typs

def test_operadores_comparacao():
    toks = lex("== != < > <= >=")
    typs = [t.type for t in toks if t.type != TokenType.NEWLINE]
    assert TokenType.EQ  in typs
    assert TokenType.NEQ in typs
    assert TokenType.LT  in typs
    assert TokenType.GT  in typs
    assert TokenType.LTE in typs
    assert TokenType.GTE in typs

# ── Pontuação ─────────────────────────────────────────────────────────────────
def test_pontuacao():
    toks = lex("{ } ( ) [ ] , ;")
    typs = [t.type for t in toks if t.type != TokenType.NEWLINE]
    for expected in [TokenType.LBRACE, TokenType.RBRACE,
                     TokenType.LPAREN, TokenType.RPAREN,
                     TokenType.LBRACKET, TokenType.RBRACKET,
                     TokenType.COMMA, TokenType.SEMICOLON]:
        assert expected in typs

# ── Comentários ───────────────────────────────────────────────────────────────
def test_comentario_linha():
    toks = lex("// isso é um comentário\nlet x = 1")
    typs = [t.type for t in toks if t.type not in (TokenType.NEWLINE, TokenType.EOF)]
    assert TokenType.KEYWORD in typs   # let
    assert TokenType.IDENT   in typs   # x

def test_comentario_bloco():
    toks = lex("/* bloco */ let x = 42")
    typs = [t.type for t in toks if t.type not in (TokenType.NEWLINE, TokenType.EOF)]
    assert TokenType.INT in typs

# ── Posição (linha e coluna) ──────────────────────────────────────────────────
def test_posicao_linha():
    toks = lex("fn\nlet\nif")
    linhas = [t.line for t in toks if t.type == TokenType.KEYWORD]
    assert linhas == [1, 2, 3]

def test_posicao_coluna():
    toks = lex("fn nome(")
    assert toks[0].col == 1   # fn
    assert toks[1].col == 4   # nome
    assert toks[2].col == 8   # (

# ── Erros pedagógicos ─────────────────────────────────────────────────────────
def test_string_nao_fechada():
    with pytest.raises(LexerError) as exc:
        lex('"string sem fechar')
    assert "String não fechada" in str(exc.value)

def test_comentario_bloco_nao_fechado():
    with pytest.raises(LexerError) as exc:
        lex("/* comentário sem fechar")
    assert "não fechado" in str(exc.value).lower()

def test_caractere_invalido():
    with pytest.raises(LexerError) as exc:
        lex("let x = #")
    assert "não reconhecido" in str(exc.value)

def test_exclamacao_sozinha():
    with pytest.raises(LexerError) as exc:
        lex("!")
    assert "!=" in str(exc.value)

# ── Código completo ───────────────────────────────────────────────────────────
def test_funcao_completa():
    src = '''fn somar(a: int, b: int) -> int {
    return a + b
}'''
    toks = lex(src)
    vals = [t.value for t in toks if t.type not in (TokenType.NEWLINE,)]
    assert "fn" in vals
    assert "somar" in vals
    assert "->" in vals
    assert "return" in vals

def test_null_safety():
    src = 'let nome = usuario?.nome ?? "Anônimo"'
    toks = lex(src)
    typs = [t.type for t in toks]
    assert TokenType.SAFE_DOT  in typs
    assert TokenType.COALESCE  in typs
