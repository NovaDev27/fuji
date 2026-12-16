"""O que entrou na linguagem para a 1.0 (15/12/2026).

Interpolação de texto, map e filter, for chave, valor, divisão inteira (div),
temperatura como unidade e a conferência de unidades antes de rodar.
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


def erro(src: str) -> str:
    with pytest.raises((LexerError, ParseError, RuntimeError)) as exc:
        run(src)
    return str(exc.value)


# ── interpolação ─────────────────────────────────────────────────────────────

def test_interpolacao_mostra_variavel_e_conta():
    assert run('let nome = "Fuji"\nlet v = 3\nprint("Olá, {nome}! {v * 2}")') == "Olá, Fuji! 6"


def test_interpolacao_aceita_texto_e_indice_dentro():
    assert run('let d = {"a": 1}\nprint("a = {d["a"]}, {[5, 6][1]}")') == "a = 1, 6"


def test_interpolacao_com_medida_e_metodo():
    assert run('let v = 80 km/h\nprint("v = {v.em("m/s")}")') == "v = 22.2222 m/s"


def test_chave_dupla_e_barra_escrevem_a_chave():
    assert run('print("{{literal}} e \\{x\\}")') == "{literal} e {x}"


def test_texto_sem_chave_continua_igual():
    assert run('print("R$ 10, sem nada")') == "R$ 10, sem nada"


def test_reais_com_valor_logo_depois():
    assert run('let total = 12.5\nprint("R$ {total}")') == "R$ 12.5"


def test_chaves_vazias_explicam():
    m = erro('print("oi {}")')
    assert "Chaves vazias" in m and "{{}}" in m


def test_chave_sem_fechar_explica():
    m = erro('print("oi {nome")')
    assert "Faltou fechar a chave" in m and "{{" in m


def test_chave_com_coisa_que_nao_e_valor_sugere_chave_dupla():
    m = erro('print("POST {title: str}")')
    assert "não é um valor" in m and "{{" in m and "Linha 1" in m


def test_erro_dentro_da_interpolacao_tem_linha():
    m = erro('let x = 1\nprint("{x / 0}")')
    assert "Divisão por zero" in m and "Linha 2" in m


# ── map e filter ─────────────────────────────────────────────────────────────

def test_map_e_filter():
    assert run("let l = [1, 2, 3, 4]\nprint(l.map(|x| x * 10), l.filter(|x| x % 2 == 0))") == \
        "[10, 20, 30, 40] [2, 4]"


def test_map_com_funcao_nomeada_e_medidas():
    assert run("fn dobro(x) { return x * 2 }\nprint([1 m, 2 m].map(dobro))") == "[2 m, 4 m]"


def test_map_sem_funcao_explica():
    m = erro("print([1].map(3))")
    assert ".map() recebe uma função" in m and "|x|" in m


# ── for chave, valor ─────────────────────────────────────────────────────────

def test_for_chave_valor_em_dicionario():
    src = 'let d = {"a": 1, "b": 2}\nfor chave, valor in d {\n    print(chave, valor)\n}'
    assert run(src).splitlines() == ["a 1", "b 2"]


def test_for_desempacota_pares():
    assert run("for a, b in [(1, 2), (3, 4)] { print(a + b) }").split() == ["3", "7"]


def test_for_com_dois_nomes_em_lista_simples_explica():
    m = erro("for a, b in [1, 2] { print(a) }")
    assert "precisa de pares" in m and "range(len(lista))" in m


def test_for_com_partes_a_mais_explica():
    m = erro("for a, b in [(1, 2, 3)] { print(a) }")
    assert "pede 2 partes" in m


def test_for_de_um_nome_continua_igual():
    assert run('let d = {"a": 1}\nfor k in d { print(k) }') == "a"


# ── div ──────────────────────────────────────────────────────────────────────

def test_div_inteira():
    assert run("print(7 div 2, -7 div 2, 7 % 2, 7.5 div 2)") == "3 -4 1 3"


def test_div_nao_cai_no_ruido_do_float():
    assert run("print(0.3 div 0.1)") == "3"


def test_div_por_zero():
    assert "Divisão por zero" in erro("print(7 div 0)")


def test_div_entre_medidas_do_mesmo_tipo_conta_quantas_cabem():
    assert run("print(10 m div 3 m, 1 m div 10 cm)") == "3 10"


def test_div_medida_por_numero_explica():
    m = erro("let a = 10 m\nlet b = 3\nprint(a / b, a div b)")
    assert "div com medida" in m


def test_barra_barra_continua_sendo_comentario():
    assert run("print(7) // div inteira é com div") == "7"


# ── temperatura ──────────────────────────────────────────────────────────────

def test_temperatura_converte():
    assert run('let t = 25 °C\nprint(t.em("K"), t.em("°F"), 100 C .em("F"), -40 C .em("F"))') == \
        "298.15 K 77 °F 212 F -40 F"


def test_diferenca_de_temperatura_sai_em_kelvin():
    assert run("print(30 C - 25 C, 25 C + 5 K, 25 C - 5 K)") == "5 K 30 C 20 C"


def test_temperatura_negativa_fica_na_escala_dela():
    assert run('print(-10 C, (-10 C).em("K"))') == "-10 C 263.15 K"


def test_comparar_temperaturas_de_escalas_diferentes():
    assert run("print(0 C == 273.15 K, 32 F == 0 C, 20 C < 30 C)") == "true true true"


def test_media_de_temperaturas():
    assert run("import fuji.unidades\nprint(fuji.unidades.media([20 °C, 30 °C]))") == "25 °C"


def test_kelvin_entra_em_conta_de_energia():
    # Q = m · c · ΔT
    src = "let c = 4186 J / (1 kg * 1 K)\nlet dt = 80 C - 20 C\nprint(2 kg * c * dt)"
    assert run(src) == "502320 J"


def test_somar_duas_temperaturas_explica():
    m = erro("let a = 20 C\nlet b = 30 C\nprint(a + b)")
    assert "duas temperaturas" in m and "5 K" in m


def test_multiplicar_celsius_explica():
    m = erro("let t = 20 °C\nprint(t * 2)")
    assert "zero de calor" in m and 't.em("K")' in m


def test_temperatura_com_comprimento_e_erro():
    m = erro("let t = 20 C\nprint(t + 1 m)")
    assert "temperatura" in m and "comprimento" in m


# ── unidades conferidas antes de rodar ───────────────────────────────────────

def test_erro_de_unidade_aparece_antes_de_rodar():
    out = io.StringIO()
    prog = Parser(Lexer('print("começou")\nlet d = 2 m\nlet x = d + 3 s').tokenize()).parse()
    with pytest.raises(RuntimeError) as exc:
        Interpreter(output=FujiOutput(file=out)).run(prog)
    m = str(exc.value)
    assert "antes de rodar" in m and "Linha 3" in m and "comprimento (m)" in m
    assert out.getvalue() == ""     # nada rodou


def test_conferencia_segue_contas_com_variavel():
    m = erro("let v = 80 km/h\nlet t = 30 min\nlet d = v * t\nprint(d < 10 s)")
    assert "antes de rodar" in m and "comprimento" in m and "tempo" in m


def test_conferencia_acha_conversao_impossivel():
    m = erro('let a = 3 m\nprint(a.em("s"))')
    assert "antes de rodar" in m and "converter" in m


def test_conferencia_respeita_parametro_com_mesmo_nome():
    src = "let v = 2 m\nfn f(v) { return v + 1 s }\nprint(f(3 s))"
    assert run(src) == "4 s"


def test_conferencia_respeita_let_dentro_de_bloco():
    src = "let y = 2 s\nif true {\n    let y = 3 m\n    print(y + 1 m)\n}"
    assert run(src) == "4 m"


def test_conferencia_desiste_de_variavel_reatribuida():
    assert run("let w = 5 m\nw = 3 s\nprint(w + 1 s)") == "4 s"


def test_conferencia_nao_olha_dentro_de_try():
    assert run('try { print(1 m + 1 s) } catch e { print("pegou") }') == "pegou"


def test_conferencia_nao_confia_em_global_redefinido_dentro_de_funcao():
    src = "let x = 1 m\nfn f() { return x + 1 s }\nlet x = 2 s\nprint(f())"
    assert run(src) == "3 s"


# ── revisão da 0.3 (bugs achados) ───────────────────────────────────────────

def test_interpolacao_com_nome_que_nao_existe_sugere_chave_dupla():
    # "/produtos/{id}" sem variável id: a dica não pode mandar pôr entre aspas
    m = erro('print("/produtos/{id}")')
    assert "{{id}}" in m and "ponha entre aspas" not in m and "Linha 1" in m


def test_interpolacao_com_barra_barra_explica_em_vez_de_apagar_a_conta():
    # antes: "{x // 2}" mostrava 7 calado (o // virava comentário dentro da chave)
    m = erro('let x = 7\nprint("{x // 2}")')
    assert "comentário" in m and "div" in m


def test_interpolacao_aceita_aspas_escapadas_dentro_da_chave():
    assert run('let d = {"a": 1}\nprint("{d[\\"a\\"]}")') == "1"


def test_texto_json_com_aspas_escapadas_sugere_chave_dupla():
    # antes: "Faltou fechar a chave", mas a chave estava fechada
    m = erro('print("{\\"a\\": 1}")')
    assert "Faltou fechar" not in m and "{{" in m


def test_erro_de_sintaxe_mostra_o_texto_e_nao_a_lista_interna():
    m = erro('let x = 1\nprint([1 "a{x}"])')
    assert "'a{x}'" in m and "codigo" not in m and "Token(" not in m


def test_div_que_estoura_explica_em_vez_de_erro_interno():
    m = erro("print(1e308 div 1e-10)")
    assert "ERRO INTERNO" not in m and "infinito" in m


def test_conferencia_nao_acusa_funcao_chamada_dentro_de_try():
    src = ('fn f() {\n    return 2 m + 3 s\n}\n'
           'fn g() { return f() }\n'
           'try { g() } catch e { print("pegou") }')
    assert run(src) == "pegou"


def test_conferencia_nao_acusa_lambda_chamada_dentro_de_try():
    src = 'let h = || 20 C * 2\ntry { h() } catch e { print("pegou") }'
    assert run(src) == "pegou"


def test_conferencia_ainda_acusa_funcao_fora_do_try():
    m = erro('fn f() {\n    return 2 m + 3 s\n}\nprint("x")')
    assert "antes de rodar" in m and "Linha 2" in m


def test_conferencia_acusa_if_que_nunca_roda_como_um_compilador():
    m = erro('if false {\n    print(2 m + 3 s)\n}\nprint("x")')
    assert "antes de rodar" in m and "Linha 2" in m


# ── revisão da 1.0.1 ─────────────────────────────────────────────────────────

def test_div_com_numero_grande_nao_arredonda_para_cima():
    assert run("print(10000000000.7 div 1.0)") == "10000000000"
    assert run("print(1999999999999.5 div 1.0)") == "1999999999999"
    assert run("print(10000000000.7 m div 1 m)") == "10000000000"


def test_div_ainda_ignora_o_ruido_do_float():
    assert run("print(0.3 div 0.1)\nprint(0.7 div 0.1)\nprint(4.35 div 0.05)\nprint(-0.3 div 0.1)") \
        == "3\n7\n87\n-3"
    assert run("print(0.3 m div 10 cm)") == "3"


def test_for_com_o_mesmo_nome_duas_vezes_da_erro():
    m = erro("for a, a in [[1, 2]] { print(a) }")
    assert "aparece duas vezes" in m and "for _, valor" in m


def test_for_aceita_sublinhado_repetido():
    assert run('for _, _ in [[1, 2]] { print("ok") }') == "ok"


def test_formato_do_python_na_chave_sugere_round():
    m = erro('let x = 3.14159\nprint("{x:.2f}")')
    assert "não tem formato" in m and "fuji.math.round(x, 2)" in m and "import fuji.math" in m
    m = erro('let v = 2.5\nprint("{v:>8}")')
    assert 'escreva só o valor: "{v}"' in m


def test_round_sugerido_funciona():
    assert run('import fuji.math\nlet x = 3.14159\nprint("{fuji.math.round(x, 2)}")') == "3.14"
