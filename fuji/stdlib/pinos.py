"""
fuji/stdlib/pinos.py — Pinos (GPIO) do Raspberry Pi (objetivo: robótica)

Liga LED, lê botão, controla brilho e velocidade (PWM), servo em graus e
motor por driver. No Raspberry Pi usa o gpiozero (já vem no Raspberry Pi
OS). Em qualquer outro computador dá pra treinar com a placa SIMULADA:

    import fuji.pinos as pinos

    pinos.simulado()                 // apague esta linha no Raspberry de verdade
    let led = pinos.saida(17)        // GPIO17 (número BCM)
    let botao = pinos.entrada(27)    // botão entre o GPIO27 e o GND
    led.ligar()
    pinos.apertar(27)                // só no simulado: aperta o botão de mentira
    print(botao.apertado)            // true
    print(pinos.estado())

Regras:
  - O pino é o número GPIO (BCM), de 2 a 27, não a posição no conector.
    O GPIO17, por exemplo, fica na posição física 11.
  - PWM e motor vão de 0 a 1 (0.5 = metade). Servo vai de 0 grau a 180 grau.
  - Tempo e ângulo levam unidade: pinos.pausar(500 ms), servo.mover(90 grau).
  - No simulado o relógio também é de mentira: pinos.pausar() não trava o
    programa, só adianta o relógio (assim os testes rodam na hora).

O que NÃO é:
  - Não é tempo real: o Linux pode atrasar um comando em milissegundos.
    Nada de freio, airbag ou máquina que machuca se atrasar.
  - O pino do Raspberry é de 3,3 V e aguenta pouca corrente: motor sempre
    por driver (L298N, TB6612...), nunca direto no pino.
"""

import math as _math
import sys as _sys
import time as _time
import warnings as _warnings

from ..idiomas import t as _t
from ..idiomas.nomes import apelidar as _apelidar
from fuji.interpreter import mostrar_dentro as _mostrar
from fuji.stdlib.unidades import Medida, medida as _medida, _TEMPO, _ANGULO

_FREQUENCIA = tuple(-e for e in _TEMPO)          # 1/s

PINO_MIN, PINO_MAX = 2, 27
_MAX_HISTORICO = 10_000


def _erro(*linhas):
    corpo = "\n".join(f"║  {l}" for l in linhas)
    return RuntimeError(
        _t("\n"
           "╔══ ERRO FUJI — Pinos ══════════════════════\n"
           "{0}\n"
           "╚═══════════════════════════════════════════", corpo)
    )


def _fmt(x):
    return f"{round(x, 6):g}"


# ── Conferência dos valores ─────────────────────────────────────────────────

def _conferir_pino(pino, exemplo):
    if isinstance(pino, str) and pino.upper().startswith("GPIO") and pino[4:].isdigit():
        raise _erro(_t('Escreva só o número do pino: {0}, sem "GPIO".', int(pino[4:])),
                    _t("Exemplo: {0}", exemplo))
    if isinstance(pino, bool) or not isinstance(pino, int):
        raise _erro(_t("O pino é um número inteiro (o número GPIO), mas veio {0}.", _mostrar(pino)),
                    _t("Exemplo: {0}", exemplo))
    if not PINO_MIN <= pino <= PINO_MAX:
        raise _erro(_t("GPIO{0} não existe no conector do Raspberry Pi: use de 2 a 27.", pino),
                    _t("A Fuji usa o número GPIO (BCM), não a posição no conector."),
                    _t("Ex.: o GPIO17 fica na posição física 11."))
    return pino


def _fracao(valor, nome, exemplo):
    if isinstance(valor, Medida):
        raise _erro(_t("'{0}' é um número de 0 a 1, sem unidade, mas veio {1}.", nome, valor),
                    _t("Exemplo: {0}", exemplo))
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise _erro(_t("'{0}' é um número de 0 a 1, mas veio {1}.", nome, _mostrar(valor)),
                    _t("Exemplo: {0}", exemplo))
    if not 0 <= valor <= 1:          # nan também cai aqui
        raise _erro(_t("'{0}' vai de 0 a 1, mas veio {1}.", nome, _mostrar(valor)),
                    _t("0 é nada, 0.5 é metade e 1 é tudo. Para 75%, escreva 0.75."))
    return float(valor)


def _si(valor, dim, nome, exemplo, tipo):
    if isinstance(valor, Medida) and valor._dim == dim:
        return float(valor._si)
    if isinstance(valor, Medida):
        raise _erro(_t("'{0}' precisa ser {1}, mas veio {2} ({3}).", nome, tipo, valor, valor.tipo),
                    _t("Exemplo: {0}", exemplo))
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        raise _erro(_t("'{0}' veio como número sem unidade ({1}).", nome, _mostrar(valor)),
                    _t("Escreva a unidade junto. Exemplo: {0}", exemplo))
    raise _erro(_t("'{0}' precisa ser {1}, mas veio {2}.", nome, tipo, _mostrar(valor)),
                _t("Exemplo: {0}", exemplo))


# ── A placa (simulada ou o Raspberry de verdade) ────────────────────────────

class _Placa:
    def __init__(self, simulada):
        self.simulada = simulada
        self.usados = {}             # número do pino -> dispositivo
        self.tempo = 0.0             # relógio de mentira (só no simulado)
        self.inicio = _time.monotonic()
        self.historico = []

    def agora(self):
        return self.tempo if self.simulada else _time.monotonic() - self.inicio

    def registrar(self, texto):
        if len(self.historico) < _MAX_HISTORICO:
            self.historico.append(f"{_fmt(self.agora())} s: {texto}")

    def dispositivos(self):
        vistos = []
        for d in self.usados.values():
            if d not in vistos:
                vistos.append(d)
        return sorted(vistos, key=lambda d: d._pinos[0])

    def fechar_tudo(self):
        for d in self.dispositivos():
            d._liberar()


_placa = None


def _placa_para_criar():
    """A placa atual; sem pinos.simulado(), é o Raspberry de verdade."""
    global _placa
    if _placa is None:
        _gpiozero()                  # sem gpiozero/sem Raspberry: explica e para aqui
        _placa = _Placa(simulada=False)
    return _placa


def _eh_raspberry():
    try:
        with open("/proc/device-tree/model", "rb") as f:
            return b"Raspberry Pi" in f.read()
    except OSError:
        return False


def _sem_raspberry():
    return _erro(_t("Isso precisa rodar num Raspberry Pi: este computador não tem os pinos (GPIO)."),
                 _t("Para treinar no PC, chame pinos.simulado() antes de criar o primeiro pino."),
                 _t("A Fuji finge a placa e você vê tudo com print(pinos.estado())."))


def _sem_python():
    """True no fuji do instalador (PyInstaller): ele não enxerga o Python do sistema."""
    return bool(getattr(_sys, "frozen", False))


def _gpiozero():
    try:
        import gpiozero
    except ImportError:
        if _eh_raspberry() and _sem_python():
            raise _erro(_t("Este fuji (instalado sem Python) não trouxe o gpiozero dos pinos."),
                        _t("Só o pacote linux-arm64 leva: use o Raspberry Pi OS de 64 bits"),
                        _t("e reinstale com o instalador, ou instale a Fuji pelo Python."))
        if _eh_raspberry():
            raise _erro(_t("Falta o gpiozero, a biblioteca que a Fuji usa pra mexer nos pinos."),
                        _t("No Raspberry Pi OS: sudo apt install python3-gpiozero"),
                        _t("(se a Fuji está num ambiente virtual: pip install gpiozero)"))
        raise _sem_raspberry()
    return gpiozero


def _traduzir(e, pinos_):
    nome = type(e).__name__
    qual = "/".join(f"GPIO{p}" for p in pinos_)
    if nome == "BadPinFactory":
        if _eh_raspberry() and _sem_python():
            # o lgpio já vem no pacote: o que costuma faltar é a permissão
            return _erro(_t("A Fuji não conseguiu acessar os pinos deste Raspberry Pi."),
                         _t("Confira se o seu usuário está no grupo gpio:"),
                         _t("sudo usermod -a -G gpio $USER  (depois saia e entre de novo)"))
        if _eh_raspberry():
            return _erro(_t("A Fuji não conseguiu acessar os pinos deste Raspberry Pi."),
                         _t("Instale a biblioteca dos pinos: sudo apt install python3-lgpio"),
                         _t("e confira se o seu usuário está no grupo gpio."))
        return _sem_raspberry()
    if nome == "GPIOPinInUse":
        return _erro(_t("{0} já está em uso por outro programa.", qual),
                     _t("Feche o outro programa (ou o outro terminal) que mexe nesse pino."))
    if nome in ("PinInvalidPin", "PinUnknownPi", "PinNoPins"):
        return _erro(_t("Este Raspberry Pi não aceitou o {0}.", qual),
                     _t("Confira o número GPIO (BCM) no desenho do conector: pinout.xyz"))
    if nome in ("PinPWMUnsupported", "PinPWMError"):
        outros = [p for p in (12, 13, 18, 19) if p not in pinos_]
        lista = ", ".join(str(p) for p in outros[:-1]) + _t(" ou {0}", outros[-1])
        if len(outros) < 4:
            # o próprio pino já é de PWM por hardware: sugerir ele de novo não ajuda
            return _erro(_t("O {0} não faz PWM neste Raspberry Pi agora.", qual),
                         _t("Ele tem PWM por hardware: confira se o áudio ou outro programa"),
                         _t("não está usando o PWM, ou tente o GPIO{0}.", lista))
        return _erro(_t("O {0} não faz PWM neste Raspberry Pi.", qual),
                     _t("Tente o GPIO{0}, que têm PWM por hardware.", lista))
    if isinstance(e, PermissionError):
        return _erro(_t("Sem permissão para mexer nos pinos."),
                     _t("Coloque seu usuário no grupo gpio: sudo usermod -a -G gpio $USER"),
                     _t("e saia e entre de novo na sessão."))
    return _erro(_t("O Raspberry Pi recusou o comando no {0}.", qual),
                 _t("Detalhe técnico: {0}", e))


def _real(pinos_, acao):
    """Roda uma chamada do gpiozero e troca qualquer erro por um em português."""
    try:
        with _warnings.catch_warnings():
            _warnings.simplefilter("ignore")   # avisos de "fallback" do gpiozero
            return acao()
    except RuntimeError as e:
        if _t("ERRO FUJI") in str(e):
            raise
        raise _traduzir(e, pinos_)
    except Exception as e:
        raise _traduzir(e, pinos_)


# ── Dispositivos ────────────────────────────────────────────────────────────

class _Dispositivo:
    _tipo = _t("pino")

    def __init__(self, pinos_, exemplo):
        placa = _placa_para_criar()
        vistos = []
        for p in pinos_:
            _conferir_pino(p, exemplo)
            if p in vistos:
                raise _erro(_t("O GPIO{0} apareceu duas vezes: cada fio vai num pino diferente.", p),
                            _t("Exemplo: {0}", exemplo))
            vistos.append(p)
            if p in placa.usados:
                ja = placa.usados[p]
                raise _erro(_t("O GPIO{0} já está em uso ({1}).", p, ja),
                            _t("Use a mesma variável, ou feche o outro antes com .fechar()."))
        self._placa = placa
        self._pinos = list(pinos_)
        self._dev = None
        self._fechado = False
        for p in pinos_:
            placa.usados[p] = self

    @property
    def _qual(self):
        return "/".join(f"GPIO{p}" for p in self._pinos)

    def _criar(self, fabrica):
        if self._placa.simulada:
            return
        try:
            gz = _gpiozero()
            self._dev = _real(self._pinos, lambda: fabrica(gz))
        except RuntimeError:
            self._liberar()
            raise

    def _conferir(self):
        if self._placa is not _placa:
            raise _erro(_t("O {0} é de uma placa antiga: depois de criar esse pino você chamou "
                           "pinos.simulado() ou pinos.fechar().", self._qual),
                        _t("Crie o pino de novo depois disso."))
        if self._fechado:
            raise _erro(_t("O {0} já foi fechado.", self._qual),
                        _t("Crie o pino de novo se precisar dele."))

    def _fazer(self, acao):
        if self._dev is not None:
            _real(self._pinos, acao)

    def _liberar(self):
        if self._fechado:
            return
        self._fechado = True
        for p in self._pinos:
            if self._placa.usados.get(p) is self:
                del self._placa.usados[p]
        if self._dev is not None:
            try:
                self._dev.close()
            except Exception:
                pass

    def fechar(self):
        """Solta o pino (desliga e libera pra outro uso)."""
        if not self._fechado:
            self._placa.registrar(_t("{0} fechado", self._qual))
        self._liberar()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.fechar()
        return False

    def _estado(self):
        return ""

    def __str__(self):
        return f"{type(self).__name__}({self._qual}, {self._estado()})"

    __repr__ = __str__


class Saida(_Dispositivo):
    """Saída digital: LED, relé (por módulo), buzzer ativo, entrada de driver."""
    _tipo = _t("saída")

    def __init__(self, pino):
        super().__init__([pino], _t("let led = pinos.saida(17)"))
        self._valor = 0
        self._criar(lambda gz: gz.DigitalOutputDevice(pino, initial_value=False))

    @property
    def ligado(self):
        return self._valor == 1

    def ligar(self):
        self._definir(1)

    def desligar(self):
        self._definir(0)

    def alternar(self):
        """Se está ligado, desliga; se está desligado, liga."""
        self._definir(1 - self._valor)

    def _definir(self, v):
        self._conferir()
        self._fazer(lambda: self._dev.on() if v else self._dev.off())
        self._valor = v
        self._placa.registrar(f"{self._qual} {self._estado()}")

    def _estado(self):
        return _t("ligado") if self._valor else _t("desligado")


class Entrada(_Dispositivo):
    """Entrada digital: botão, chave fim de curso, sensor de presença."""
    _tipo = _t("entrada")

    def __init__(self, pino, resistor="cima"):
        resistor = {"up": "cima", "down": "baixo"}.get(resistor, resistor) if isinstance(resistor, str) else resistor
        if resistor not in ("cima", "baixo"):
            raise _erro(_t('resistor é "cima" ou "baixo", mas veio {0}.', _mostrar(resistor)),
                        _t('"cima" (padrão): botão entre o pino e o GND.'),
                        _t('"baixo": botão entre o pino e o 3,3 V.'))
        super().__init__([pino], _t("let botao = pinos.entrada(27)"))
        self._cima = resistor == "cima"
        self._nivel_sim = 1 if self._cima else 0
        self._criar(lambda gz: gz.DigitalInputDevice(pino, pull_up=self._cima))

    @property
    def nivel(self):
        """O que o pino lê: 1 (3,3 V) ou 0 (GND)."""
        self._conferir()
        if self._dev is not None:
            return int(_real(self._pinos, lambda: self._dev.pin.state))
        return self._nivel_sim

    @property
    def apertado(self):
        """true quando o botão está apertado (já leva em conta o resistor)."""
        n = self.nivel
        return n == 0 if self._cima else n == 1

    def _simular(self, apertado):
        self._conferir()
        self._nivel_sim = (0 if apertado else 1) if self._cima else (1 if apertado else 0)
        self._placa.registrar(f"{self._qual} {self._estado()}")

    def _estado(self):
        if self._fechado:
            return _t("fechado")
        return _t("{0} (nível {1})", _t("apertado") if self.apertado else _t("solto"), self.nivel)


class PWM(_Dispositivo):
    """Saída PWM: brilho de LED, velocidade de motor (pelo driver)."""
    _tipo = "pwm"

    def __init__(self, pino, frequencia=None):
        ex = _t("let motor = pinos.pwm(18, frequencia = 1000 Hz)")
        f = 100.0 if frequencia is None else _si(frequencia, _FREQUENCIA, _t("frequencia"),
                                                 ex, _t("uma frequência"))
        if not 1 <= f <= 10_000:
            raise _erro(_t("A frequência do PWM vai de 1 Hz a 10000 Hz, mas veio {0}.", frequencia),
                        _t("LED: 100 Hz (o padrão) já não pisca. Motor: uns 1000 Hz."))
        super().__init__([pino], ex)
        self._f = f
        self._valor = 0.0
        self._criar(lambda gz: gz.PWMOutputDevice(pino, initial_value=0, frequency=f))

    @property
    def valor(self):
        return self._valor

    def definir(self, valor):
        """De 0 a 1: 0 desligado, 0.5 metade, 1 tudo."""
        v = _fracao(valor, _t("valor"), _t("motor.definir(0.5)  // metade"))
        self._conferir()
        self._fazer(lambda: setattr(self._dev, "value", v))
        self._valor = v
        self._placa.registrar(f"{self._qual} {self._estado()}")

    def ligar(self):
        self.definir(1)

    def desligar(self):
        self.definir(0)

    def _estado(self):
        return f"{_fmt(self._valor * 100)}% ({_fmt(self._f)} Hz)"


class Servo(_Dispositivo):
    """Servo de hobby (SG90, MG996R...) de 0 grau a 180 grau."""
    _tipo = "servo"

    def __init__(self, pino, pulso_min=None, pulso_max=None):
        ex = _t("let s = pinos.servo(12, pulso_min = 1 ms, pulso_max = 2 ms)")
        pmin = 0.0005 if pulso_min is None else _si(pulso_min, _TEMPO, _t("pulso_min"), ex, _t("um tempo"))
        pmax = 0.0025 if pulso_max is None else _si(pulso_max, _TEMPO, _t("pulso_max"), ex, _t("um tempo"))
        if not 0.0003 <= pmin < pmax <= 0.003:
            raise _erro(_t("O pulso do servo fica entre 0.3 ms e 3 ms, e o mínimo vem antes do máximo."),
                        _t("O comum é de 0.5 ms a 2.5 ms (o padrão) ou de 1 ms a 2 ms."))
        super().__init__([pino], _t("let s = pinos.servo(12)"))
        self._pmin, self._pmax = pmin, pmax
        self._graus = None
        self._criar(lambda gz: gz.AngularServo(
            pino, initial_angle=None, min_angle=0, max_angle=180,
            min_pulse_width=pmin, max_pulse_width=pmax))

    @property
    def angulo(self):
        """Onde o servo foi mandado ficar (null se ainda não foi mandado)."""
        return None if self._graus is None else _medida(self._graus, _t("grau"))

    def mover(self, angulo):
        rad = _si(angulo, _ANGULO, _t("ângulo"), _t("s.mover(90 grau)"), _t("um ângulo"))
        graus = round(_math.degrees(rad), 6)
        if not 0 <= graus <= 180:
            raise _erro(_t("O servo vai de 0 grau a 180 grau, mas veio {0}.", angulo),
                        _t("Exemplo: s.mover(90 grau)  // meio"))
        self._conferir()
        self._fazer(lambda: setattr(self._dev, "angle", graus))
        self._graus = graus
        self._placa.registrar(f"{self._qual} {self._estado()}")

    def soltar(self):
        """Para de mandar pulso: o servo fica mole (e para de zumbir)."""
        self._conferir()
        self._fazer(lambda: self._dev.detach())
        self._graus = None
        self._placa.registrar(f"{self._qual} {self._estado()}")

    def _estado(self):
        return _t("solto") if self._graus is None else _t("{0} grau", _fmt(self._graus))


class Motor(_Dispositivo):
    """Motor DC por driver (L298N, TB6612, L9110...): dois fios de direção."""
    _tipo = "motor"

    def __init__(self, frente, re, ativar=None):
        pinos_ = [frente, re] + ([] if ativar is None else [ativar])
        super().__init__(pinos_, _t("let m = pinos.motor(23, 24)  // fios IN1 e IN2 do driver"))
        self._vel = 0.0
        self._criar(lambda gz: gz.Motor(forward=frente, backward=re, enable=ativar, pwm=True))

    @property
    def velocidade(self):
        """De -1 (ré total) a 1 (frente total); 0 é parado."""
        return self._vel

    def frente(self, velocidade=1):
        v = _fracao(velocidade, _t("velocidade"), _t("m.frente(0.6)"))
        self._conferir()
        self._fazer(lambda: self._dev.forward(v))
        self._vel = v
        self._placa.registrar(f"{self._qual} {self._estado()}")

    def re(self, velocidade=1):
        v = _fracao(velocidade, _t("velocidade"), _t("m.re(0.6)"))
        self._conferir()
        self._fazer(lambda: self._dev.backward(v))
        self._vel = -v
        self._placa.registrar(f"{self._qual} {self._estado()}")

    def parar(self):
        self._conferir()
        self._fazer(lambda: self._dev.stop())
        self._vel = 0.0
        self._placa.registrar(f"{self._qual} {self._estado()}")

    def _estado(self):
        if self._vel > 0:
            return _t("frente {0}%", _fmt(self._vel * 100))
        if self._vel < 0:
            return _t("ré {0}%", _fmt(-self._vel * 100))
        return _t("parado")


# ── Funções do módulo ───────────────────────────────────────────────────────

def saida(pino):
    return Saida(pino)


def entrada(pino, resistor="cima"):
    return Entrada(pino, resistor)


def pwm(pino, frequencia=None):
    return PWM(pino, frequencia)


def servo(pino, pulso_min=None, pulso_max=None):
    return Servo(pino, pulso_min, pulso_max)


def motor(frente, re, ativar=None):
    return Motor(frente, re, ativar)


def simulado():
    """Começa uma placa simulada nova, com todos os pinos livres."""
    global _placa
    if _placa is not None and not _placa.simulada and _placa.usados:
        raise _erro(_t("pinos.simulado() precisa vir antes de criar o primeiro pino."),
                    _t("Ponha ele no começo do programa."))
    if _placa is not None:
        _placa.fechar_tudo()
    _placa = _Placa(simulada=True)


def modo():
    """"simulado", "raspberry" ou "nenhum" (nenhum pino criado ainda)."""
    if _placa is None:
        return _t("nenhum")
    return _t("simulado") if _placa.simulada else "raspberry"


def _entrada_simulada(pino, verbo):
    if _placa is None or not _placa.simulada:
        raise _erro(_t("pinos.{0}() só existe na placa simulada.", verbo),
                    _t("No Raspberry de verdade, aperte o botão com o dedo."),
                    _t("Para treinar no PC, chame pinos.simulado() no começo."))
    _conferir_pino(pino, _t("pinos.{0}(27)", verbo))
    d = _placa.usados.get(pino)
    if not isinstance(d, Entrada):
        tem = _t("o GPIO{0} é {1}", pino, d._tipo) if d else _t("o GPIO{0} não foi criado", pino)
        raise _erro(_t("pinos.{0}({1}) precisa de uma entrada nesse pino, mas {2}.", verbo, pino, tem),
                    _t("Crie antes: let botao = pinos.entrada({0})", pino))
    return d


def apertar(pino):
    """Simulado: aperta o botão de mentira ligado nesse pino."""
    _entrada_simulada(pino, _t("apertar"))._simular(True)


def soltar(pino):
    """Simulado: solta o botão de mentira ligado nesse pino."""
    _entrada_simulada(pino, _t("soltar"))._simular(False)


def pausar(tempo):
    """Espera um tempo (ex.: 500 ms). No simulado só adianta o relógio."""
    s = _si(tempo, _TEMPO, _t("tempo"), _t("pinos.pausar(500 ms)"), _t("um tempo"))
    if s < 0:
        raise _erro(_t("Não dá pra pausar um tempo negativo ({0}).", tempo))
    if s > 3600:
        raise _erro(_t("Pausa de {0} é longa demais: o máximo é 1 h por vez.", tempo))
    if _placa is not None and _placa.simulada:
        _placa.tempo += s
    else:
        _time.sleep(s)


def tempo():
    """Tempo desde o começo da placa (no simulado, o relógio de mentira)."""
    return _medida(round(_placa.agora(), 6) if _placa else 0.0, "s")


def estado():
    """Texto com cada pino em uso e o que ele está fazendo."""
    if _placa is None:
        return _t("Nenhum pino em uso ainda.")
    nome = _t("Placa simulada (Raspberry Pi)") if _placa.simulada else "Raspberry Pi"
    disp = _placa.dispositivos()
    if not disp:
        return _t("{0}: nenhum pino em uso.", nome)
    linhas = [f"{nome}, {_fmt(_placa.agora())} s:"]
    for d in disp:
        linhas.append(f"  {d._qual:<16}{d._tipo:<9}{d._estado()}")
    return "\n".join(linhas)


def historico():
    """Lista do que aconteceu nos pinos, com o tempo de cada coisa."""
    return list(_placa.historico) if _placa else []


def fechar():
    """Solta todos os pinos. Depois disso, crie os pinos de novo.

    No simulado continua simulado (com uma placa nova, relógio no zero).
    """
    global _placa
    if _placa is None:
        return
    _placa.fechar_tudo()
    _placa = _Placa(simulada=True) if _placa.simulada else None


MODULE = {
    "saida": saida,
    "entrada": entrada,
    "pwm": pwm,
    "servo": servo,
    "motor": motor,
    "simulado": simulado,
    "modo": modo,
    "apertar": apertar,
    "soltar": soltar,
    "pausar": pausar,
    "tempo": tempo,
    "estado": estado,
    "historico": historico,
    "fechar": fechar,
}

_apelidar(globals())          # os nomes em inglês (fuji/idiomas/nomes.py)
