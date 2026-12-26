"""tests/test_robotica.py — Unidade escrita no código e o robô simulado

Casos de ERRO (que o `fuji --test` ainda não testa), o lexer da unidade
colada no número e as duas missões rodando de ponta a ponta.
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fuji.lexer       import Lexer
from fuji.parser      import Parser, ParseError
from fuji.interpreter import Interpreter, FujiOutput
from fuji.token       import TokenType

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAB = "import fuji.robo as robo\n"


def run(src):
    tokens = Lexer(CAB + src).tokenize()
    prog   = Parser(tokens).parse()
    out    = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(prog)
    return out.getvalue().strip()


def erro(src) -> str:
    with pytest.raises(RuntimeError) as exc:
        run(src)
    msg = str(exc.value)
    assert "ERRO INTERNO" not in msg, msg
    return msg


def tipos(src):
    return [(t.type, t.value) for t in Lexer(src).tokenize()
            if t.type not in (TokenType.NEWLINE, TokenType.EOF)]


# ── Unidade colada no número ────────────────────────────────────────────────

@pytest.mark.parametrize("src, unidade", [
    ("2 m/s", "m/s"),
    ("9.8 m/s2", "m/s2"),      # a mais longa ganha
    ("500ms", "ms"),           # sem espaço também vale
    ("90 grau", "grau"),
    ("5 min", "min"),
    ("3 kWh", "kWh"),
    ("60 rpm", "rpm"),
])
def test_lexer_reconhece_unidade(src, unidade):
    assert tipos(src)[1] == (TokenType.UNIT, unidade)


def test_lexer_nao_engole_identificador_que_comeca_com_unidade():
    # "minutos" começa com "min" e com "m", mas não é unidade
    assert tipos("5 minutos")[1] == (TokenType.IDENT, "minutos")


def test_lexer_unidade_nao_pula_linha():
    assert tipos("let x = 5\nm = 2")[3][0] == TokenType.INT
    assert (TokenType.UNIT, "m") not in tipos("let x = 5\nm = 2")


def test_variavel_m_continua_funcionando():
    assert run("let m = 3\nprint(2 * m)") == "6"


def test_divisao_depois_da_unidade():
    assert run("print(10 m / 2)") == "5 m"


def test_metodo_direto_no_literal():
    assert run('print(1 km.em("m"))') == "1000 m"


def test_negativo_com_unidade():
    assert run("print(-5 m + 2 m)") == "-3 m"


def test_unidade_desconhecida_explica():
    with pytest.raises(ParseError) as exc:
        Parser(Lexer("let t = 5 minutos").tokenize()).parse()
    msg = str(exc.value)
    assert "'minutos'" in msg and "não é uma unidade" in msg
    assert "min" in msg and "5 * minutos" in msg


def test_unidade_literal_confere_conta():
    msg = erro("let x = 2 m/s + 3 s")
    assert "velocidade" in msg and "tempo" in msg


# ── Arena e robô: erros ──────────────────────────────────────────────────────

def test_numero_sem_unidade_no_robo():
    msg = erro("let a = robo.arena(3 m, 2 m)\nlet r = robo.robo(a, 1 m, 1 m, 0 grau)\nr.rodas(0.3, 0.3)")
    assert "sem unidade" in msg and "m/s" in msg


def test_tipo_errado_no_robo():
    msg = erro("let a = robo.arena(3 m, 2 m)\nlet r = robo.robo(a, 1 m, 1 m, 0 grau)\nr.passo(1 m)")
    assert "tempo" in msg and "comprimento" in msg


def test_dt_grande_demais():
    msg = erro("let a = robo.arena(3 m, 2 m)\nlet r = robo.robo(a, 1 m, 1 m, 0 grau)\nr.passo(5 s)")
    assert "grande demais" in msg


def test_dt_zero():
    msg = erro("let a = robo.arena(3 m, 2 m)\nlet r = robo.robo(a, 1 m, 1 m, 0 grau)\nr.passo(0 s)")
    assert "maior que zero" in msg


def test_robo_nasce_dentro_da_caixa():
    msg = erro("let a = robo.arena(3 m, 2 m)\na.caixa(1 m, 1 m, 50 cm, 50 cm)\nrobo.robo(a, 1.2 m, 1.2 m, 0 grau)")
    assert "encostado" in msg


def test_robo_nasce_colado_na_parede():
    msg = erro("let a = robo.arena(3 m, 2 m)\nrobo.robo(a, 5 cm, 1 m, 0 grau)")
    assert "encostado" in msg


def test_arena_menor_que_o_robo():
    assert "menor que o robô" in erro("robo.arena(10 cm, 2 m)")


def test_sem_alvo():
    msg = erro("let a = robo.arena(3 m, 2 m)\nlet r = robo.robo(a, 1 m, 1 m, 0 grau)\nr.angulo_ate_alvo()")
    assert "não tem alvo" in msg


def test_primeiro_argumento_tem_que_ser_arena():
    assert "arena" in erro("robo.robo(3 m, 1 m, 1 m, 0 grau)")


def test_animar_exige_html():
    msg = erro('let a = robo.arena(3 m, 2 m)\nlet r = robo.robo(a, 1 m, 1 m, 0 grau)\nr.animar("x.txt")')
    assert ".html" in msg


# ── Física e sensores ────────────────────────────────────────────────────────

def test_sensor_ve_a_caixa():
    saida = run("let a = robo.arena(3 m, 2 m)\na.caixa(2 m, 0.5 m, 20 cm, 1 m)\n"
                "let r = robo.robo(a, 1 m, 1 m, 0 grau)\nprint(r.distancia())")
    assert saida == "0.9 m"


def test_sensor_tem_alcance_de_2_m():
    saida = run("let a = robo.arena(10 m, 2 m)\nlet r = robo.robo(a, 1 m, 1 m, 0 grau)\nprint(r.distancia())")
    assert saida == "2 m"


def test_parede_solta_bloqueia():
    saida = run("let a = robo.arena(3 m, 2 m)\na.parede(1.5 m, 0 m, 1.5 m, 2 m)\n"
                "let r = robo.robo(a, 0.5 m, 1 m, 0 grau)\nr.rodas(0.5 m/s, 0.5 m/s)\n"
                "r.passo(1 s)\nr.passo(1 s)\nprint(r.bateu)\nprint(r.x < 1.5 m)")
    assert saida.splitlines() == ["true", "true"]


def test_depois_de_bater_nao_anda_mais():
    saida = run("let a = robo.arena(3 m, 2 m)\na.alvo(0.5 m, 0.5 m)\nlet r = robo.robo(a, 2.5 m, 1 m, 0 grau)\n"
                "r.rodas(0.5 m/s, 0.5 m/s)\nr.passo(1 s)\nlet x1 = r.x\n"
                "r.rodas(0.5 m/s, 0.5 m/s)\nr.passo(1 s)\nprint(r.x == x1)\nprint(robo.conferir(r))")
    linhas = saida.splitlines()
    assert linhas[0] == "true"
    assert linhas[1].startswith('Err("Bateu em')


def test_curva_com_rodas_diferentes():
    # roda direita mais rápida -> vira pra esquerda (y sobe)
    saida = run("let a = robo.arena(4 m, 4 m)\nlet r = robo.robo(a, 1 m, 1 m, 0 grau)\n"
                "r.rodas(0.2 m/s, 0.3 m/s)\nr.passo(1 s)\nprint(r.y > 1 m)\nprint(r.bussola() > 0 grau)")
    assert saida.splitlines() == ["true", "true"]


def test_bussola_volta_entre_0_e_360():
    saida = run("let a = robo.arena(3 m, 2 m)\nlet r = robo.robo(a, 1 m, 1 m, -90 grau)\nprint(r.bussola())")
    assert saida == "270 grau"


def test_angulo_ate_alvo_atras_e_a_direita():
    saida = run("let a = robo.arena(3 m, 2 m)\na.alvo(1 m, 0.3 m)\n"
                "let r = robo.robo(a, 1 m, 1 m, 0 grau)\nprint(r.angulo_ate_alvo())")
    assert saida == "-90 grau"


def test_animar_grava_html(tmp_path):
    arq = tmp_path / "anim.html"
    run(f'let a = robo.arena(3 m, 2 m)\na.alvo(2 m, 1 m)\nlet r = robo.robo(a, 1 m, 1 m, 0 grau)\n'
        f'r.rodas(0.3 m/s, 0.3 m/s)\nr.passo(1 s)\nr.animar("{arq.as_posix()}")')
    html = arq.read_text(encoding="utf-8")
    assert html.startswith("<!DOCTYPE html>")
    assert '"quadros":[[0.0,1.0,1.0' in html
    assert "__DADOS__" not in html and "__TITULO__" not in html
    assert "<script src" not in html  # funciona offline, sem nada de fora


def test_modulo_robo_nao_usa_rede():
    src = open(os.path.join(RAIZ, "fuji", "stdlib", "robo.py"), encoding="utf-8").read()
    for proibido in ("import socket", "import urllib", "import requests", "http://", "https://"):
        assert proibido not in src


# ── As duas missões, de ponta a ponta ────────────────────────────────────────

def _rodar_missao(rel, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)   # a animação vai pra pasta temporária
    src = open(os.path.join(RAIZ, rel), encoding="utf-8").read()
    out = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(src).tokenize()).parse())
    return out.getvalue().strip().splitlines()


@pytest.mark.parametrize("missao, html", [
    ("trilhas/robotica/exemplos/ir-ao-alvo.fj", "ir-ao-alvo.html"),
    ("trilhas/robotica/exemplos/seguir-parede.fj", "seguir-parede.html"),
])
def test_missao_chega_sem_bater(missao, html, tmp_path, monkeypatch):
    linhas = _rodar_missao(missao, tmp_path, monkeypatch)
    assert linhas[0].startswith('Ok("Chegou no alvo aos'), linhas
    assert (tmp_path / html).exists()


# ── Correções da revisão da Aeri ─────────────────────────────────────────────

def test_alvo_fora_da_arena():
    assert "fora da arena" in erro("let a = robo.arena(2 m, 2 m)\na.alvo(5 m, 5 m)")


def test_alvo_dentro_de_caixa():
    msg = erro("let a = robo.arena(3 m, 2 m)\na.caixa(1 m, 1 m, 50 cm, 50 cm)\na.alvo(1.2 m, 1.2 m)")
    assert "dentro de uma caixa" in msg


def test_caixa_em_cima_do_alvo():
    msg = erro("let a = robo.arena(3 m, 2 m)\na.alvo(1.2 m, 1.2 m)\na.caixa(1 m, 1 m, 50 cm, 50 cm)")
    assert "cobre o alvo" in msg


def test_conferir_sem_alvo():
    msg = erro("let a = robo.arena(3 m, 2 m)\nlet r = robo.robo(a, 1 m, 1 m, 0 grau)\nrobo.conferir(r)")
    assert "não tem alvo" in msg


def test_nascer_no_alvo_ja_conta():
    saida = run("let a = robo.arena(3 m, 2 m)\na.alvo(1 m, 1 m)\n"
                "let r = robo.robo(a, 1.05 m, 1 m, 0 grau)\nprint(r.chegou)\nprint(robo.conferir(r))")
    assert saida.splitlines() == ["true", 'Ok("Chegou no alvo aos 0.0 s, andou 0.00 m")']


def test_unidade_com_nome_de_variavel_e_erro():
    msg = erro("let t = 3 s\nprint(2 t)")
    assert "ambíguo" in msg and "tonelada" in msg and "2 * t" in msg


def test_parametro_com_nome_de_unidade_e_erro():
    msg = erro("fn f(m) { return 2 m }\nprint(f(3))")
    assert "ambíguo" in msg and "metro" in msg


def test_variavel_criada_depois_nao_atrapalha():
    assert run("let m = 2 m\nprint(m)") == "2 m"


def test_conta_explicita_com_variavel_de_nome_de_unidade():
    assert run("let t = 3\nprint(2 * t)") == "6"


def test_unidade_composta_com_espaco_e_erro():
    with pytest.raises(ParseError) as exc:
        Parser(Lexer("print(2 m / s)").tokenize()).parse()
    msg = str(exc.value)
    assert "sem espaço" in msg and "(2 m) / s" in msg


def test_divisao_entre_parenteses_continua_valendo():
    assert run("let s = 4\nprint((10 m) / s)") == "2.5 m"


def test_unidade_solta_depois_de_parenteses_tem_dica():
    with pytest.raises(ParseError) as exc:
        Parser(Lexer("print((2) m)").tokenize()).parse()
    assert "só cola num número escrito no código" in str(exc.value)


def test_animacao_cortada_avisa(tmp_path, monkeypatch):
    import fuji.stdlib.robo as mod
    monkeypatch.setattr(mod, "_MAX_QUADROS", 5)
    arq = tmp_path / "a.html"
    run(f'let a = robo.arena(3 m, 2 m)\nlet r = robo.robo(a, 1 m, 1 m, 0 grau)\n'
        f'r.passo(1 s)\nr.animar("{arq.as_posix()}")')
    assert "mostra só os primeiros" in arq.read_text(encoding="utf-8")


def test_readme_da_trilha_separa_sensor_de_gabarito():
    txt = open(os.path.join(RAIZ, "trilhas", "robotica", "README.md"), encoding="utf-8").read()
    assert "Sensores: o que um robô de verdade também teria" in txt
    assert "Verdade da simulação" in txt
    assert "cone" in txt


def test_readme_principal_diz_o_limite_na_frente():
    txt = open(os.path.join(RAIZ, "README.pt-BR.md"), encoding="utf-8").read()
    topo = txt[:txt.index("## Para que serve")]
    assert "simulado" in topo and "não roda em microcontrolador" in topo


# No site, a animação roda num quadro (iframe) que às vezes ainda não tem
# tamanho: a largura da janela chega como 0. O desenho precisa esperar a largura
# de verdade, em vez de parar com raio negativo e ficar em branco.
_NAVEGADOR_DE_MENTIRA = """
const erros = [], quadros = [], ouvintes = {}, els = {};
let desenhos = 0;
const caneta = new Proxy({}, { get: (o, k) => k in o ? o[k] : (...a) => {
    if (k === "arc") { if (a[2] < 0) throw new Error("raio negativo " + a[2]); desenhos++; }
}, set: (o, k, v) => { o[k] = v; return true; } });
const el = () => ({ style: {}, getContext: () => caneta, value: 0, width: 300, height: 150 });
globalThis.document = { getElementById: (i) => els[i] ??= el(), documentElement: {} };
globalThis.getComputedStyle = () => ({ getPropertyValue: () => "#fff" });
globalThis.window = globalThis;
globalThis.innerWidth = 0; globalThis.innerHeight = 0; globalThis.devicePixelRatio = 1;
globalThis.requestAnimationFrame = (f) => quadros.push(f);
globalThis.addEventListener = (n, f) => { ouvintes[n] = f; };
const passar = (ts) => { for (const f of quadros.splice(0)) f(ts); };
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="precisa do node")
def test_animacao_espera_a_janela_ter_largura(tmp_path):
    arq = tmp_path / "volta.html"
    run('let a = robo.arena(3 m, 2 m)\na.alvo(2 m, 1 m)\nlet r = robo.robo(a, 1 m, 1 m, 0 grau)\n'
       f'r.rodas(0.3 m/s, 0.3 m/s)\nr.passo(1 s)\nr.animar("{arq.as_posix()}")')
    script = re.search(r"<script>(.*)</script>", arq.read_text(encoding="utf-8"), re.S).group(1)
    prova = tmp_path / "prova.js"
    prova.write_text(_NAVEGADOR_DE_MENTIRA + script + """
passar(0); passar(16);
const antes = desenhos;
innerWidth = 940; passar(32);
const largura = els.c.width, depois = desenhos;
innerWidth = 340; ouvintes.resize?.();
console.log(JSON.stringify({ antes, depois, largura, estreita: els.c.width }));
""", encoding="utf-8")
    r = subprocess.run(["node", str(prova)], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    v = json.loads(r.stdout)
    assert v["antes"] == 0 and v["depois"] > 0
    assert v["largura"] == pytest.approx(840) and v["estreita"] == pytest.approx(300)
