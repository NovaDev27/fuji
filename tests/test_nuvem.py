"""Testes do fuji.nuvem: rotas, respostas, chave, limites e a conversa pela rede (só neste computador)."""
import http.client
import io
import json
import os
import signal
import socket
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from fuji.interpreter import FujiErr, FujiOk, FujiOutput, Interpreter
from fuji.lexer import Lexer
from fuji.parser import Parser
from fuji.stdlib import nuvem

RAIZ = os.path.join(os.path.dirname(__file__), "..")
CHAVE = "chave-de-teste-0123456789"


def rodar(codigo):
    out = io.StringIO()
    interp = Interpreter(output=FujiOutput(file=out))
    interp.run(Parser(Lexer("import fuji.nuvem as nuvem\n" + codigo).tokenize()).parse())
    return out.getvalue().strip()


def erro(codigo):
    with pytest.raises(RuntimeError) as e:
        rodar(codigo)
    return str(e.value)


@pytest.fixture
def aberto(monkeypatch):
    """Abre um serviço feito em Python e fecha no fim. Devolve (app, endereço)."""
    monkeypatch.delenv("PORT", raising=False)
    apps = []

    def abrir(*rotas):
        app = nuvem.servidor("teste")
        for r in rotas:
            app.rota(*r)
        apps.append(app)
        return app, app.abrir_ao_lado()
    yield abrir
    for a in apps:
        a.fechar()


def cru(app, metodo, caminho, corpo=None, cabecalhos=None):
    con = http.client.HTTPConnection("127.0.0.1", app.porta, timeout=10)
    try:
        con.request(metodo, caminho, corpo, cabecalhos or {})
        r = con.getresponse()
        return r.status, r.read().decode("utf-8"), dict(r.getheaders())
    finally:
        con.close()


# ── sem rede: simular ───────────────────────────────────────────────────────

def test_o_que_a_rota_devolve_vira_resposta():
    saida = rodar('''
let app = nuvem.servidor("t")
app.rota("GET", "/dict", |p| ({"a": 1, "nome": "José"}))
app.rota("GET", "/lista", |p| [1, null, true])
app.rota("GET", "/texto", |p| "oi")
app.rota("GET", "/nulo", |p| null)
app.rota("GET", "/ok", |p| Ok({"x": 2}))
app.rota("GET", "/err", |p| Err("faltou o nome"))
app.rota("GET", "/meu", |p| nuvem.resposta(201, {"id": 7}))
app.rota("GET", "/pagina", |p| nuvem.html("<h1>oi</h1>"))
for c in ["/dict", "/lista", "/texto", "/nulo", "/ok", "/err", "/meu", "/pagina"] {
    let r = app.simular("GET", c)
    print(r.status, r.tipo, r.corpo)
}
''')
    assert saida.splitlines() == [
        '200 json {"a": 1, "nome": "José"}', "200 json [1, null, true]", "200 texto oi", "204 texto ",
        '200 json {"x": 2}', '400 json {"erro": "faltou o nome"}', '201 json {"id": 7}', "200 html <h1>oi</h1>",
    ]


def test_parametro_consulta_corpo_e_json():
    saida = rodar('''
let app = nuvem.servidor("t")
fn f(p) {
    let corpo = p.json()?
    return {"id": p.parametros.get("id"), "dia": p.consulta.get("dia"), "v": corpo.get("v"), "m": p.metodo, "c": p.caminho}
}
app.rota("POST", "/robos/:id", f)
print(app.simular("POST", "/robos/r%C3%B4%207?dia=hoje", {"v": 3}).corpo)
print(app.simular("POST", "/robos/1", "{{quebrado").corpo)
print(app.simular("POST", "/robos/1").corpo)
''')
    assert saida.splitlines() == [
        '{"id": "rô 7", "dia": "hoje", "v": 3, "m": "POST", "c": "/robos/rô 7"}',
        '{"erro": "o corpo não é um JSON válido"}',
        '{"erro": "o pedido veio sem corpo"}',
    ]


def test_404_405_saude_e_rota_fixa_ganha_do_parametro():
    app = nuvem.servidor("t")
    app.rota("GET", "/x/:id", lambda p: "parametro").rota("GET", "/x/novo", lambda p: "fixa")
    assert app.simular("GET", "/nada").status == 404
    assert app.simular("DELETE", "/x/1").status == 405
    assert app.simular("GET", "/x/novo").corpo == "fixa"
    assert app.simular("GET", "/x/outro").corpo == "parametro"
    assert app.simular("GET", "/saude").corpo == '{"ok": true}'
    # %2F dentro do parâmetro não vira outra barra
    assert app.simular("GET", "/x/a%2Fb").corpo == "parametro"


def test_erro_na_rota_vira_500_sem_vazar_o_motivo(capsys):
    app = nuvem.servidor("t")

    def quebra(p):
        raise RuntimeError("senha do banco: abc123")
    app.rota("GET", "/", quebra)
    r = app.simular("GET", "/")
    assert (r.status, r.corpo) == (500, '{"erro": "erro interno"}')
    assert "abc123" in capsys.readouterr().err
    app.rota("GET", "/depois", lambda p: "vivo")          # a trava foi solta
    assert app.simular("GET", "/depois").corpo == "vivo"


def test_medida_na_resposta_explica_no_log(capsys):
    assert rodar('''
let app = nuvem.servidor("t")
app.rota("GET", "/", |p| ({"v": 3 m/s}))
print(app.simular("GET", "/").status)
''') == "500"
    assert 'em("m/s")' in capsys.readouterr().err


def test_chave(monkeypatch):
    monkeypatch.setenv("CHAVE_T", CHAVE)
    app = nuvem.servidor("t").exigir_chave("CHAVE_T").rota("GET", "/", lambda p: "segredo")
    assert app.simular("GET", "/").status == 401
    assert app.simular("GET", "/", None, "errada").status == 401
    assert app.simular("GET", "/", None, "é-acento").status == 401
    assert app.simular("GET", "/", None, CHAVE).corpo == "segredo"
    assert app.simular("GET", "/nao-existe").status == 401      # não conta quais rotas existem
    assert app.simular("GET", "/saude").status == 200


def test_sem_chave_definida_o_servico_nao_abre(monkeypatch):
    monkeypatch.delenv("CHAVE_T", raising=False)
    assert "CHAVE_T não está definida" in erro('nuvem.servidor("t").exigir_chave("CHAVE_T")')
    monkeypatch.setenv("CHAVE_T", "curta")
    texto = erro('nuvem.servidor("t").exigir_chave("CHAVE_T")')
    assert "curta demais" in texto


@pytest.mark.parametrize("codigo, trecho", [
    ('nuvem.servidor("")', "precisa de um nome"),
    ('nuvem.servidor("t").rota("PEGAR", "/", |p| 1)', "Método desconhecido"),
    ('nuvem.servidor("t").rota("GET", "x", |p| 1)', "começa com /"),
    ('nuvem.servidor("t").rota("GET", "/", 3)', "precisa de uma função"),
    ('nuvem.servidor("t").rota("GET", "/", || 1)', "receber só o pedido"),
    ('nuvem.servidor("t").rota("GET", "/", |a, b| 1)', "receber só o pedido"),
    ('nuvem.servidor("t").rota("GET", "/:a/:a", |p| 1)', "um diferente do outro"),
    ('nuvem.servidor("t").rota("GET", "/:a", |p| 1).rota("GET", "/:b", |p| 1)', "já existe"),
    ('nuvem.servidor("t").a_cada(5, || 1)', "um tempo maior que zero"),
    ('nuvem.servidor("t").a_cada(5 s, |x| 1)', "não recebe nada"),
    ('nuvem.resposta(99, "x")', "de 200 a 599"),
    ('nuvem.servidor("t").abrir_ao_lado(99999)', "de 0 a 65535"),
    ('nuvem.enviar("http://127.0.0.1:1", 3 m)', "como JSON"),
])
def test_erros_explicam(codigo, trecho):
    texto = erro(codigo)
    assert trecho in texto
    assert "Traceback" not in texto and "NoneType" not in texto


# ── pela rede ───────────────────────────────────────────────────────────────

def test_ida_e_volta_pela_rede(aberto):
    app, url = aberto(("POST", "/soma", lambda p: {"r": sum(p.json().value["n"])}), ("GET", "/oi", lambda p: "olá"))
    assert nuvem.enviar(url + "/soma", {"n": [1, 2, 3]}) == FujiOk({"r": 6})
    assert nuvem.buscar(url + "/oi") == FujiOk("olá")
    assert nuvem.buscar(url + "/nada") == FujiErr("nuvem.buscar: o serviço respondeu 404: caminho não encontrado")


def test_cabecalhos_e_head(aberto):
    app, _ = aberto(("GET", "/", lambda p: {"a": 1}))
    status, corpo, cab = cru(app, "GET", "/")
    assert (status, corpo) == (200, '{"a": 1}')
    assert cab["Server"] == "Fuji" and cab["X-Content-Type-Options"] == "nosniff" and cab["Cache-Control"] == "no-store"
    status, corpo, cab = cru(app, "HEAD", "/")
    assert (status, corpo, cab["Content-Length"]) == (200, "", "8")


def test_limites_do_corpo(aberto):
    app, _ = aberto(("POST", "/", lambda p: len(p.corpo)))
    assert cru(app, "POST", "/", "a" * nuvem.MAX_CORPO)[1] == str(nuvem.MAX_CORPO)
    assert cru(app, "POST", "/", None, {"Content-Length": str(nuvem.MAX_CORPO + 1)})[0] == 413
    assert cru(app, "POST", "/", None, {"Content-Length": "-5"})[0] == 400
    assert cru(app, "POST", "/", b"\xff\xfe")[0] == 400
    assert cru(app, "POST", "/", iter([b"abc"]), {"Transfer-Encoding": "chunked"})[0] == 411


def test_conexao_parada_cai(aberto, monkeypatch):
    monkeypatch.setattr(nuvem, "ESPERA_CONEXAO", 0.5)
    app, _ = aberto(("GET", "/", lambda p: "ok"))
    with socket.create_connection(("127.0.0.1", app.porta), timeout=5) as s:
        s.sendall(b"GET / HTT")
        assert s.recv(100) == b""                 # o servidor desistiu
    assert cru(app, "GET", "/")[0] == 200


def test_uma_rota_por_vez(aberto):
    """Ler, esperar e gravar no mesmo dicionário: sem a trava, contagens se perdem."""
    conta = {"n": 0}

    def somar(p):
        n = conta["n"]
        time.sleep(0.002)
        conta["n"] = n + 1
        return conta["n"]
    app, _ = aberto(("POST", "/", somar))
    with ThreadPoolExecutor(20) as ex:
        status = [r[0] for r in ex.map(lambda _: cru(app, "POST", "/", "x"), range(60))]
    assert status == [200] * 60
    assert conta["n"] == 60


def test_muita_gente_chegando_junta_espera_na_fila():
    """A fila padrão do Python é de 5: com o servidor ocupado, o sistema derrubava o sexto cliente."""
    app = nuvem.servidor("fila")
    app.rota("GET", "/", lambda p: "ok")
    http_ = nuvem._fazer_http(app, "127.0.0.1", 0)
    fila = []
    try:
        for _ in range(60):                       # ninguém atendendo ainda
            fila.append(socket.create_connection(http_.server_address, timeout=1))
        for s in fila:
            s.sendall(b"GET / HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n")
        threading.Thread(target=http_.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        assert [s.recv(12) for s in fila] == [b"HTTP/1.1 200"] * 60
        http_.shutdown()
    finally:
        for s in fila:
            s.close()
        http_.server_close()


def test_recursao_sem_fim_na_rota_nao_derruba_o_servico():
    """Roda num processo separado: se a pilha estourar de verdade, só ele cai."""
    codigo = r'''
import io, sys
from fuji.interpreter import Interpreter, FujiOutput
from fuji.lexer import Lexer
from fuji.parser import Parser
Interpreter().run(Parser(Lexer("""
import fuji.nuvem as nuvem
let app = nuvem.servidor("t")
fn sem_fim(n) { return sem_fim(n + 1) }
app.rota("GET", "/", |p| sem_fim(0))
app.rota("GET", "/vivo", |p| "vivo")
let url = app.abrir_ao_lado()
print(nuvem.buscar(url + "/"))
print(nuvem.buscar(url + "/vivo"))
app.fechar()
""").tokenize()).parse())
'''
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONPATH": RAIZ}
    env.pop("PORT", None)
    r = subprocess.run([sys.executable, "-c", codigo], capture_output=True, encoding="utf-8", timeout=60, env=env)
    assert r.returncode == 0, r.stderr[-800:]
    assert "respondeu 500: erro interno" in r.stdout and 'Ok("vivo")' in r.stdout


def test_a_cada_repete_sobrevive_a_erro_e_para_ao_fechar(monkeypatch, capsys):
    monkeypatch.delenv("PORT", raising=False)
    from fuji.stdlib.unidades import medida
    voltas = []

    def trabalhar():
        voltas.append(1)
        if len(voltas) == 1:
            raise RuntimeError("primeira falhou")
    app = nuvem.servidor("t").a_cada(medida(20, "ms"), trabalhar)
    time.sleep(0.1)
    assert voltas == []                          # fechado não trabalha
    app.abrir_ao_lado()
    fim = time.time() + 5
    while len(voltas) < 3 and time.time() < fim:
        time.sleep(0.01)
    app.fechar()
    total = len(voltas)
    assert total >= 3 and "primeira falhou" in capsys.readouterr().err
    time.sleep(0.1)
    assert len(voltas) == total


def test_log_nao_guarda_consulta_corpo_nem_chave(aberto, capsys):
    app, _ = aberto(("POST", "/login", lambda p: "ok"))
    cru(app, "POST", "/login?token=SEGREDO1", '{"senha": "SEGREDO2"}', {"Authorization": "Bearer SEGREDO3"})
    time.sleep(0.1)
    saida = capsys.readouterr().out
    linha = json.loads(saida.strip().splitlines()[-1])
    assert (linha["metodo"], linha["caminho"], linha["status"]) == ("POST", "/login", 200)
    assert "SEGREDO" not in saida


def test_so_a_nuvem_abre_para_fora(monkeypatch):
    vistos = []
    monkeypatch.setattr(nuvem, "_fazer_http", lambda app, e, p: vistos.append((e, p)) or (_ for _ in ()).throw(OSError("x")))
    for porta_env in (None, "9000"):
        monkeypatch.delenv("PORT", raising=False)
        if porta_env:
            monkeypatch.setenv("PORT", porta_env)
        with pytest.raises(RuntimeError):
            nuvem.servidor("t").abrir()
    assert vistos == [("127.0.0.1", 8080), ("0.0.0.0", 9000)]


def test_cliente_protege_a_chave(aberto):
    r = nuvem.enviar("http://exemplo.invalid/x", {}, CHAVE)
    assert isinstance(r, FujiErr) and "Use https://" in r.value and CHAVE not in r.value
    for url in ("file:///etc/passwd", "ftp://x/y", "nada"):
        assert "precisa começar com https://" in nuvem.buscar(url).value

    # desvio não é seguido: a chave não vai parar em outro endereço
    recebidos = []
    destino, url_destino = aberto(("GET", "/", lambda p: recebidos.append(1)))
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class Desvia(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(302)
            self.send_header("Location", url_destino + "/")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *_):
            pass
    s = HTTPServer(("127.0.0.1", 0), Desvia)
    threading.Thread(target=s.handle_request, daemon=True).start()
    r = nuvem.buscar(f"http://127.0.0.1:{s.server_address[1]}/", CHAVE)
    s.server_close()
    assert "302" in r.value and recebidos == []


def test_servico_fora_do_ar_e_err():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        porta = s.getsockname()[1]
    assert "não consegui falar com 127.0.0.1" in nuvem.buscar(f"http://127.0.0.1:{porta}/").value


def test_porta_ocupada_explica(aberto):
    app, _ = aberto(("GET", "/", lambda p: 1))
    with pytest.raises(RuntimeError, match="outro programa está usando"):
        nuvem.servidor("outro").abrir_ao_lado(app.porta)


@pytest.mark.skipif(sys.platform == "win32", reason="o Windows não entrega SIGTERM a outro processo")
def test_sigterm_termina_limpo(tmp_path):
    arq = tmp_path / "s.fj"
    arq.write_text('import fuji.nuvem as nuvem\nnuvem.servidor("s").abrir()\n', encoding="utf-8")
    env = {**os.environ, "PORT": "0", "PYTHONUTF8": "1"}
    p = subprocess.Popen([sys.executable, os.path.join(RAIZ, "main.py"), str(arq)], stdout=subprocess.PIPE, env=env, encoding="utf-8")
    assert "atendendo" in p.stdout.readline()
    p.send_signal(signal.SIGTERM)
    assert p.wait(10) == 0
    assert "parou" in p.stdout.read()
