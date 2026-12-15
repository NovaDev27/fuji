"""tests/test_hardware.py — Pinos do Raspberry Pi e serial do Arduino

Tudo roda sem placa: a placa simulada (fuji.pinos), o Arduino de mentira e
o loopback do pyserial (fuji.serial). O caminho do Raspberry de verdade é
testado com a MockFactory do gpiozero, quando o gpiozero está instalado.
O que importa aqui: erro sempre em português, nunca traceback nem ERRO INTERNO.
"""
import io
import os
import subprocess
import sys
import types

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from fuji.lexer       import Lexer
from fuji.parser      import Parser
from fuji.interpreter import Interpreter, FujiOutput, FujiOk, FujiErr
import fuji.stdlib.pinos as pinos_mod
import fuji.stdlib.serial as serial_mod

CAB = "import fuji.pinos as pinos\nimport fuji.serial as serial\n"
PYTHON = ("Traceback", "ERRO INTERNO", "NoneType", "Error:", "File \"")


@pytest.fixture(autouse=True)
def placa_limpa():
    pinos_mod._placa = None
    yield
    try:
        pinos_mod.fechar()
    finally:
        pinos_mod._placa = None


def run(src):
    out = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(CAB + src).tokenize()).parse())
    return out.getvalue().strip()


def erro(src) -> str:
    with pytest.raises(RuntimeError) as exc:
        run(src)
    msg = str(exc.value)
    assert "ERRO FUJI" in msg, msg
    for p in PYTHON:
        assert p not in msg, msg
    return msg


# ── Pinos: placa simulada ───────────────────────────────────────────────────

def test_led_liga_e_desliga():
    assert run("pinos.simulado()\nlet led = pinos.saida(17)\nprint(led.ligado)\n"
               "led.ligar()\nprint(led.ligado, led)\nled.desligar()\nprint(led.ligado)") == \
        "false\ntrue Saida(GPIO17, ligado)\nfalse"


def test_botao_de_mentira():
    saida = run("pinos.simulado()\nlet b = pinos.entrada(27)\nprint(b.apertado)\n"
                "pinos.apertar(27)\nprint(b.apertado, b.nivel)\npinos.soltar(27)\nprint(b.apertado)")
    assert saida == "false\ntrue 0\nfalse"


def test_botao_com_resistor_para_baixo():
    saida = run('pinos.simulado()\nlet b = pinos.entrada(22, resistor = "baixo")\n'
                "print(b.nivel)\npinos.apertar(22)\nprint(b.apertado, b.nivel)")
    assert saida == "0\ntrue 1"


def test_pwm_servo_motor_e_estado():
    saida = run("pinos.simulado()\nlet luz = pinos.pwm(18, frequencia = 1000 Hz)\n"
                "luz.definir(0.75)\nlet braco = pinos.servo(12)\nbraco.mover(90 grau)\n"
                "let m = pinos.motor(23, 24)\nm.re(0.5)\nprint(luz.valor, braco.angulo, m.velocidade)\n"
                "print(pinos.estado())")
    linhas = saida.splitlines()
    assert linhas[0] == "0.75 90 grau -0.5"
    assert "GPIO18" in saida and "75% (1000 Hz)" in saida
    assert "90 grau" in linhas[2] and "ré 50%" in saida


def test_pausar_no_simulado_nao_trava(monkeypatch):
    import time
    monkeypatch.setattr(time, "sleep", lambda s: pytest.fail("dormiu de verdade"))
    assert run("pinos.simulado()\npinos.pausar(1 h)\nprint(pinos.tempo())") == "3600 s"


def test_simulado_de_novo_comeca_placa_nova():
    msg = erro("pinos.simulado()\nlet led = pinos.saida(17)\npinos.simulado()\nled.ligar()")
    assert "placa antiga" in msg
    # e o pino 17 ficou livre na placa nova
    assert run("pinos.simulado()\nlet a = pinos.saida(17)\npinos.simulado()\n"
               "let b = pinos.saida(17)\nb.ligar()\nprint(b.ligado)") == "true"


def test_fechar_solta_o_pino():
    assert run("pinos.simulado()\nlet a = pinos.saida(17)\na.fechar()\n"
               "let b = pinos.saida(17)\nprint(pinos.modo())") == "simulado"
    assert "já foi fechado" in erro("pinos.simulado()\nlet a = pinos.saida(17)\na.fechar()\na.ligar()")


def test_with_fecha_o_pino():
    assert run("pinos.simulado()\nwith pinos.saida(17) as led {\n  led.ligar()\n}\n"
               "print(pinos.estado())") == "Placa simulada (Raspberry Pi): nenhum pino em uso."


# ── Pinos: validações ───────────────────────────────────────────────────────

@pytest.mark.parametrize("src, trecho", [
    ("pinos.saida(40)", "GPIO40 não existe"),
    ("pinos.saida(1)", "use de 2 a 27"),
    ('pinos.saida("GPIO17")', "Escreva só o número do pino: 17"),
    ("pinos.saida(17.5)", "número inteiro"),
    ("pinos.saida(true)", "número inteiro"),
    ("pinos.saida(17)\npinos.entrada(17)", "GPIO17 já está em uso"),
    ("pinos.motor(23, 23)", "apareceu duas vezes"),
    ("pinos.pwm(18).definir(1.5)", "vai de 0 a 1"),
    ("pinos.pwm(18).definir(50)", "Para 75%, escreva 0.75"),
    ("pinos.pwm(18).definir(0.5 m)", "sem unidade"),
    ("pinos.pwm(18, frequencia = 1000)", "sem unidade"),
    ("pinos.pwm(18, frequencia = 50 m)", "precisa ser uma frequência"),
    ("pinos.pwm(18, frequencia = 20000 Hz)", "de 1 Hz a 10000 Hz"),
    ("pinos.servo(12).mover(200 grau)", "de 0 grau a 180 grau"),
    ("pinos.servo(12).mover(90)", "sem unidade"),
    ("pinos.servo(12).mover(90 m)", "precisa ser um ângulo"),
    ("pinos.servo(12, pulso_min = 3 ms, pulso_max = 1 ms)", "mínimo vem antes"),
    ("pinos.motor(23, 24).frente(-1)", "vai de 0 a 1"),
    ("pinos.pausar(500)", "sem unidade"),
    ("pinos.pausar(-1 s)", "negativo"),
    ('pinos.entrada(27, resistor = "meio")', '"cima" ou "baixo"'),
    ("pinos.saida(17)\npinos.apertar(17)", "o GPIO17 é saída"),
    ("pinos.apertar(27)", "o GPIO27 não foi criado"),
])
def test_validacoes_com_mensagem(src, trecho):
    assert trecho in erro("pinos.simulado()\n" + src)


def test_simulado_depois_de_pino_de_verdade(monkeypatch):
    pinos_mod.simulado()
    pinos_mod.saida(17)
    pinos_mod._placa.simulada = False      # finge que o 17 foi criado no Raspberry
    assert "precisa vir antes" in erro("pinos.simulado()")


def test_apertar_sem_simulado():
    pinos_mod._placa = pinos_mod._Placa(simulada=False)
    assert "só existe na placa simulada" in erro("pinos.apertar(27)")


# ── Pinos: sem Raspberry, sem gpiozero ──────────────────────────────────────

def test_sem_gpiozero_e_sem_raspberry(monkeypatch):
    monkeypatch.setitem(sys.modules, "gpiozero", None)
    monkeypatch.setattr(pinos_mod, "_eh_raspberry", lambda: False)
    msg = erro("let led = pinos.saida(17)")
    assert "precisa rodar num Raspberry Pi" in msg and "pinos.simulado()" in msg


def test_sem_gpiozero_no_raspberry(monkeypatch):
    monkeypatch.setitem(sys.modules, "gpiozero", None)
    monkeypatch.setattr(pinos_mod, "_eh_raspberry", lambda: True)
    assert "sudo apt install python3-gpiozero" in erro("let led = pinos.saida(17)")


def _gpiozero_falso(excecao):
    def explode(*a, **k):
        raise excecao
    return types.SimpleNamespace(DigitalOutputDevice=explode, DigitalInputDevice=explode,
                                 PWMOutputDevice=explode, AngularServo=explode, Motor=explode)


def test_gpiozero_sem_placa(monkeypatch):
    BadPinFactory = type("BadPinFactory", (ImportError,), {})
    monkeypatch.setitem(sys.modules, "gpiozero",
                        _gpiozero_falso(BadPinFactory("Unable to load any default pin factory!")))
    monkeypatch.setattr(pinos_mod, "_eh_raspberry", lambda: False)
    msg = erro("let led = pinos.saida(17)")
    assert "precisa rodar num Raspberry Pi" in msg
    # o pino não ficou preso: dá pra ir pro simulado e usar o 17
    assert run("pinos.simulado()\nlet led = pinos.saida(17)\nprint(led.ligado)") == "false"


def test_fuji_sem_python_no_raspberry_nao_manda_usar_apt(monkeypatch):
    # O fuji do instalador não enxerga o Python do sistema: apt install não resolve.
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(pinos_mod, "_eh_raspberry", lambda: True)
    monkeypatch.setitem(sys.modules, "gpiozero", None)
    msg = erro("let led = pinos.saida(17)")
    assert "linux-arm64" in msg and "apt install" not in msg

    BadPinFactory = type("BadPinFactory", (ImportError,), {})
    monkeypatch.setitem(sys.modules, "gpiozero",
                        _gpiozero_falso(BadPinFactory("Unable to load any default pin factory!")))
    msg = erro("let led = pinos.saida(17)")
    assert "grupo gpio" in msg and "apt install" not in msg


def test_pino_em_uso_por_outro_programa(monkeypatch):
    GPIOPinInUse = type("GPIOPinInUse", (Exception,), {})
    monkeypatch.setitem(sys.modules, "gpiozero", _gpiozero_falso(GPIOPinInUse("pin 17 in use")))
    assert "em uso por outro programa" in erro("let led = pinos.saida(17)")


def test_pwm_recusado_nao_sugere_o_proprio_pino(monkeypatch):
    PinPWMUnsupported = type("PinPWMUnsupported", (Exception,), {})
    monkeypatch.setitem(sys.modules, "gpiozero", _gpiozero_falso(PinPWMUnsupported("no pwm")))
    msg = erro("let m = pinos.pwm(18)")
    assert "GPIO18" in msg
    assert "GPIO12, 13 ou 19" in msg and "18 ou" not in msg and ", 18" not in msg
    # num pino sem PWM por hardware, os quatro continuam sendo a sugestão
    msg = erro("let m = pinos.pwm(17)")
    assert "GPIO12, 13, 18 ou 19" in msg


def test_sem_permissao(monkeypatch):
    monkeypatch.setitem(sys.modules, "gpiozero", _gpiozero_falso(PermissionError(13, "negado")))
    assert "grupo gpio" in erro("let led = pinos.saida(17)")


def test_cli_sem_raspberry_nao_mostra_traceback(tmp_path):
    prog = tmp_path / "led.fj"
    prog.write_text("import fuji.pinos as pinos\nlet led = pinos.saida(17)\nled.ligar()\n",
                    encoding="utf-8")
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, os.path.join(RAIZ, "main.py"), str(prog)],
                       capture_output=True, text=True, encoding="utf-8", env=env, timeout=60)
    saida = r.stdout + r.stderr
    assert r.returncode == 1
    assert "ERRO FUJI — Pinos" in saida and "Raspberry Pi" in saida
    assert "Traceback" not in saida and "ERRO INTERNO" not in saida


# ── Pinos: caminho do Raspberry de verdade, com a MockFactory do gpiozero ──

@pytest.fixture
def mock_gpio():
    gz = pytest.importorskip("gpiozero")
    from gpiozero.pins.mock import MockFactory, MockPWMPin
    antes = gz.Device.pin_factory
    gz.Device.pin_factory = MockFactory(pin_class=MockPWMPin)
    yield gz.Device.pin_factory
    pinos_mod.fechar()
    gz.Device.pin_factory.reset()
    gz.Device.pin_factory = antes


def test_gpiozero_de_verdade_com_mock(mock_gpio):
    led = pinos_mod.saida(17)
    assert pinos_mod.modo() == "raspberry"
    led.ligar()
    assert mock_gpio.pin(17).state == 1 and led.ligado
    led.desligar()
    assert mock_gpio.pin(17).state == 0

    botao = pinos_mod.entrada(27)
    assert botao.apertado is False and botao.nivel == 1
    mock_gpio.pin(27).drive_low()
    assert botao.apertado is True and botao.nivel == 0

    luz = pinos_mod.pwm(18)
    luz.definir(0.25)
    assert mock_gpio.pin(18).state == pytest.approx(0.25)

    m = pinos_mod.motor(23, 24)
    m.frente(0.6)
    assert mock_gpio.pin(23).state == pytest.approx(0.6) and mock_gpio.pin(24).state == 0
    m.re(0.3)
    assert mock_gpio.pin(24).state == pytest.approx(0.3) and mock_gpio.pin(23).state == 0

    from fuji.stdlib.unidades import medida
    braco = pinos_mod.servo(12)
    braco.mover(medida(90, "grau"))
    # 90 grau = 1.5 ms num quadro de 20 ms
    assert mock_gpio.pin(12).state == pytest.approx(1.5 / 20, rel=1e-3)
    braco.soltar()
    assert braco.angulo is None

    assert "Raspberry Pi," in pinos_mod.estado()


def test_gpiozero_mock_pino_sem_pwm(mock_gpio):
    from gpiozero.pins.mock import MockFactory
    import gpiozero
    gpiozero.Device.pin_factory = MockFactory()       # pinos sem PWM
    msg = str(pytest.raises(RuntimeError, pinos_mod.pwm, 18).value)
    assert "não faz PWM" in msg and "ERRO FUJI" in msg


# ── Serial: Arduino de mentira ──────────────────────────────────────────────

def test_arduino_simulado_conversa():
    saida = run("let ard = serial.simulado(sensor = 300)\nprint(ard.ler_linha())\n"
                'print(ard.perguntar("LED 1"), ard.arduino.led)\n'
                'print(ard.perguntar("LER", 500 ms))\nprint(ard.ler_linha(200 ms))\n'
                "print(ard.arduino.recebidos)")
    assert saida.splitlines() == ['Ok("PRONTO")', 'Ok("OK") 1', 'Ok("SENSOR 300")',
                                  'Err("Nada chegou em 200 ms.")', '["LED 1", "LER"]']


@pytest.mark.parametrize("src, trecho", [
    ("serial.simulado().ler_linha(2)", "sem unidade"),
    ("serial.simulado().ler_linha(2 m)", "precisa ser um tempo"),
    ("serial.simulado().ler_linha(2 h)", "longo demais"),
    ("serial.simulado().enviar(5)", "enviar() manda texto"),
    ("serial.simulado(sensor = 2000)", "de 0 a 1023"),
    ("let a = serial.simulado()\na.arduino.sensor = 1.5", "de 0 a 1023"),
    ("let a = serial.simulado()\na.fechar()\na.enviar(\"LED 1\")", "já foi fechada"),
    ('serial.abrir("COM3", 1234)', "não é uma das comuns"),
    ("serial.abrir(3)", "texto com o nome dela"),
    ('serial.abrir("loop://", 9600, espera = 1)', "sem unidade"),
])
def test_serial_validacoes(src, trecho):
    assert trecho in erro(src)


class _ConexaoQueCai:
    timeout = 1
    def write(self, dados): raise OSError(5, "dispositivo sumiu")
    def readline(self): raise OSError(5, "dispositivo sumiu")
    def flush(self): pass
    def close(self): pass


def test_conexao_que_cai_explica():
    porta = serial_mod.Porta(_ConexaoQueCai(), "COM3", 9600)
    msg = str(pytest.raises(RuntimeError, porta.enviar, "LED 1").value)
    assert "caiu ao enviar" in msg and "cabo saiu" in msg
    msg = str(pytest.raises(RuntimeError, porta.ler_linha).value)
    assert "caiu ao ler" in msg


def test_envio_travado_explica():
    SerialTimeoutException = type("SerialTimeoutException", (Exception,), {})

    class Travada(_ConexaoQueCai):
        def write(self, dados): raise SerialTimeoutException("Write timeout")

    msg = str(pytest.raises(RuntimeError, serial_mod.Porta(Travada(), "COM3", 9600).enviar, "x").value)
    assert "não está recebendo" in msg


# ── Serial: pyserial de verdade (loopback e porta que não existe) ───────────

def test_loopback_ida_e_volta():
    pytest.importorskip("serial")
    saida = run('with serial.abrir("loop://", 115200) as p {\n'
                '  p.enviar("oi, Arduino")\n  print(p.ler_linha(500 ms))\n'
                '  print(p.perguntar("LED 1"))\n  print(p.ler_linha(100 ms))\n'
                "  print(p)\n}")
    assert saida.splitlines() == ['Ok("oi, Arduino")', 'Ok("LED 1")', 'Err("Nada chegou em 100 ms.")',
                                  'Porta("loop://", 115200, aberta)']


def test_loopback_pedaco_sem_fim_de_linha():
    pytest.importorskip("serial")
    p = serial_mod.abrir("loop://")
    p._con.write(b"meio")
    r = p.ler_linha()
    assert isinstance(r, FujiErr) and "pedaço" in r.value
    p.fechar()
    assert not p.aberta


def test_with_fecha_porta_de_verdade():
    pytest.importorskip("serial")
    assert "já foi fechada" in erro('let guardada = null\nwith serial.abrir("loop://") as p {\n'
                                    "  guardada = p\n}\nguardada.enviar(\"oi\")")


def test_porta_que_nao_existe():
    pytest.importorskip("serial")
    nome = "COM250" if sys.platform == "win32" else "/dev/ttyFujiNaoExiste"
    msg = erro(f'serial.abrir("{nome}", 9600)')
    assert f'Não achei a porta "{nome}"' in msg


def test_porta_ocupada(monkeypatch):
    ps = pytest.importorskip("serial")
    def ocupada(*a, **k):
        raise ps.SerialException("could not open port 'COM3': PermissionError(13, 'Acesso negado.', None, 5)")
    monkeypatch.setattr(ps, "serial_for_url", ocupada)
    msg = erro('serial.abrir("COM3", 9600)')
    assert "ocupada" in msg and "Monitor Serial" in msg


def test_portas_devolve_lista_de_texto():
    pytest.importorskip("serial")
    portas = serial_mod.portas()
    assert isinstance(portas, list) and all(isinstance(p, str) for p in portas)


@pytest.mark.parametrize("src", ['serial.abrir("COM3", 9600)', "serial.portas()"])
def test_sem_pyserial(monkeypatch, src):
    for nome in ("serial", "serial.tools", "serial.tools.list_ports"):
        monkeypatch.setitem(sys.modules, nome, None)
    msg = erro(src)
    assert "Falta o pyserial" in msg and "serial.simulado()" in msg


def test_simulado_nao_precisa_de_pyserial(monkeypatch):
    monkeypatch.setitem(sys.modules, "serial", None)
    assert run('print(serial.simulado().ler_linha())') == 'Ok("PRONTO")'


# ── Os exemplos da trilha, de ponta a ponta ─────────────────────────────────

def _exemplo(nome):
    src = open(os.path.join(RAIZ, "trilhas", "robotica", "exemplos", nome), encoding="utf-8").read()
    out = io.StringIO()
    Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(src).tokenize()).parse())
    return out.getvalue().strip().splitlines()


def test_exemplo_pinos_raspberry():
    linhas = _exemplo("pinos-raspberry.fj")
    assert "apertou: LED do GPIO17 ligado" in linhas
    assert any("GPIO18" in l and "100%" in l for l in linhas)


def test_exemplo_arduino_serial():
    assert _exemplo("arduino-serial.fj") == [
        "Arduino: PRONTO", "luz 512 -> LED false", "luz 512 -> LED false", "luz 120 -> LED true"]


def test_exemplos_comecam_no_simulado_e_dizem_como_ligar():
    for nome in ("pinos-raspberry.fj", "arduino-serial.fj"):
        txt = open(os.path.join(RAIZ, "trilhas", "robotica", "exemplos", nome), encoding="utf-8").read()
        assert "let SIMULADO = true" in txt


def test_sketch_arduino_fala_o_mesmo_protocolo():
    ino = open(os.path.join(RAIZ, "trilhas", "robotica", "arduino", "fuji_serial", "fuji_serial.ino"),
               encoding="utf-8").read()
    for trecho in ('"PRONTO"', '"LED 1"', '"LED 0"', '"LER"', '"SENSOR "', "Serial.begin(9600)",
                   '"ERRO comando desconhecido"'):
        assert trecho in ino


def test_modulos_carregam_gpiozero_e_pyserial_so_quando_precisa():
    for arq in ("pinos.py", "serial.py"):
        src = open(os.path.join(RAIZ, "fuji", "stdlib", arq), encoding="utf-8").read()
        topo = [l for l in src.splitlines() if l.startswith(("import ", "from "))]
        assert not any("gpiozero" in l or l.startswith("import serial") for l in topo), arq
