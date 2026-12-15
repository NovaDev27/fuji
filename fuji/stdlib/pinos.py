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

from fuji.interpreter import mostrar_dentro as _mostrar
from fuji.stdlib.unidades import Medida, medida as _medida, _TEMPO, _ANGULO

_FREQUENCIA = tuple(-e for e in _TEMPO)          # 1/s

PINO_MIN, PINO_MAX = 2, 27
_MAX_HISTORICO = 10_000


def _erro(*linhas):
    corpo = "\n".join(f"║  {l}" for l in linhas)
    return RuntimeError(
        "\n╔══ ERRO FUJI — Pinos ══════════════════════\n"
        f"{corpo}\n"
        "╚═══════════════════════════════════════════"
    )


def _fmt(x):
    return f"{round(x, 6):g}"


# ── Conferência dos valores ─────────────────────────────────────────────────

def _conferir_pino(pino, exemplo):
    if isinstance(pino, str) and pino.upper().startswith("GPIO") and pino[4:].isdigit():
        raise _erro(f'Escreva só o número do pino: {int(pino[4:])}, sem "GPIO".',
                    f"Exemplo: {exemplo}")
    if isinstance(pino, bool) or not isinstance(pino, int):
        raise _erro(f"O pino é um número inteiro (o número GPIO), mas veio {_mostrar(pino)}.",
                    f"Exemplo: {exemplo}")
    if not PINO_MIN <= pino <= PINO_MAX:
        raise _erro(f"GPIO{pino} não existe no conector do Raspberry Pi: use de 2 a 27.",
                    "A Fuji usa o número GPIO (BCM), não a posição no conector.",
                    "Ex.: o GPIO17 fica na posição física 11.")
    return pino


def _fracao(valor, nome, exemplo):
    if isinstance(valor, Medida):
        raise _erro(f"'{nome}' é um número de 0 a 1, sem unidade, mas veio {valor}.",
                    f"Exemplo: {exemplo}")
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise _erro(f"'{nome}' é um número de 0 a 1, mas veio {_mostrar(valor)}.",
                    f"Exemplo: {exemplo}")
    if not 0 <= valor <= 1:          # nan também cai aqui
        raise _erro(f"'{nome}' vai de 0 a 1, mas veio {_mostrar(valor)}.",
                    "0 é nada, 0.5 é metade e 1 é tudo. Para 75%, escreva 0.75.")
    return float(valor)


def _si(valor, dim, nome, exemplo, tipo):
    if isinstance(valor, Medida) and valor._dim == dim:
        return float(valor._si)
    if isinstance(valor, Medida):
        raise _erro(f"'{nome}' precisa ser {tipo}, mas veio {valor} ({valor.tipo}).",
                    f"Exemplo: {exemplo}")
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        raise _erro(f"'{nome}' veio como número sem unidade ({_mostrar(valor)}).",
                    f"Escreva a unidade junto. Exemplo: {exemplo}")
    raise _erro(f"'{nome}' precisa ser {tipo}, mas veio {_mostrar(valor)}.",
                f"Exemplo: {exemplo}")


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
    return _erro("Isso precisa rodar num Raspberry Pi: este computador não tem os pinos (GPIO).",
                 "Para treinar no PC, chame pinos.simulado() antes de criar o primeiro pino.",
                 "A Fuji finge a placa e você vê tudo com print(pinos.estado()).")


def _sem_python():
    """True no fuji do instalador (PyInstaller): ele não enxerga o Python do sistema."""
    return bool(getattr(_sys, "frozen", False))


def _gpiozero():
    try:
        import gpiozero
    except ImportError:
        if _eh_raspberry() and _sem_python():
            raise _erro("Este fuji (instalado sem Python) não trouxe o gpiozero dos pinos.",
                        "Só o pacote linux-arm64 leva: use o Raspberry Pi OS de 64 bits",
                        "e reinstale com o instalador, ou instale a Fuji pelo Python.")
        if _eh_raspberry():
            raise _erro("Falta o gpiozero, a biblioteca que a Fuji usa pra mexer nos pinos.",
                        "No Raspberry Pi OS: sudo apt install python3-gpiozero",
                        "(se a Fuji está num ambiente virtual: pip install gpiozero)")
        raise _sem_raspberry()
    return gpiozero


def _traduzir(e, pinos_):
    nome = type(e).__name__
    qual = "/".join(f"GPIO{p}" for p in pinos_)
    if nome == "BadPinFactory":
        if _eh_raspberry() and _sem_python():
            # o lgpio já vem no pacote: o que costuma faltar é a permissão
            return _erro("A Fuji não conseguiu acessar os pinos deste Raspberry Pi.",
                         "Confira se o seu usuário está no grupo gpio:",
                         "sudo usermod -a -G gpio $USER  (depois saia e entre de novo)")
        if _eh_raspberry():
            return _erro("A Fuji não conseguiu acessar os pinos deste Raspberry Pi.",
                         "Instale a biblioteca dos pinos: sudo apt install python3-lgpio",
                         "e confira se o seu usuário está no grupo gpio.")
        return _sem_raspberry()
    if nome == "GPIOPinInUse":
        return _erro(f"{qual} já está em uso por outro programa.",
                     "Feche o outro programa (ou o outro terminal) que mexe nesse pino.")
    if nome in ("PinInvalidPin", "PinUnknownPi", "PinNoPins"):
        return _erro(f"Este Raspberry Pi não aceitou o {qual}.",
                     "Confira o número GPIO (BCM) no desenho do conector: pinout.xyz")
    if nome in ("PinPWMUnsupported", "PinPWMError"):
        outros = [p for p in (12, 13, 18, 19) if p not in pinos_]
        lista = ", ".join(str(p) for p in outros[:-1]) + f" ou {outros[-1]}"
        if len(outros) < 4:
            # o próprio pino já é de PWM por hardware: sugerir ele de novo não ajuda
            return _erro(f"O {qual} não faz PWM neste Raspberry Pi agora.",
                         "Ele tem PWM por hardware: confira se o áudio ou outro programa",
                         f"não está usando o PWM, ou tente o GPIO{lista}.")
        return _erro(f"O {qual} não faz PWM neste Raspberry Pi.",
                     f"Tente o GPIO{lista}, que têm PWM por hardware.")
    if isinstance(e, PermissionError):
        return _erro("Sem permissão para mexer nos pinos.",
                     "Coloque seu usuário no grupo gpio: sudo usermod -a -G gpio $USER",
                     "e saia e entre de novo na sessão.")
    return _erro(f"O Raspberry Pi recusou o comando no {qual}.",
                 f"Detalhe técnico: {e}")


def _real(pinos_, acao):
    """Roda uma chamada do gpiozero e troca qualquer erro por um em português."""
    try:
        with _warnings.catch_warnings():
            _warnings.simplefilter("ignore")   # avisos de "fallback" do gpiozero
            return acao()
    except RuntimeError as e:
        if "ERRO FUJI" in str(e):
            raise
        raise _traduzir(e, pinos_)
    except Exception as e:
        raise _traduzir(e, pinos_)


# ── Dispositivos ────────────────────────────────────────────────────────────

class _Dispositivo:
    _tipo = "pino"

    def __init__(self, pinos_, exemplo):
        placa = _placa_para_criar()
        vistos = []
        for p in pinos_:
            _conferir_pino(p, exemplo)
            if p in vistos:
                raise _erro(f"O GPIO{p} apareceu duas vezes: cada fio vai num pino diferente.",
                            f"Exemplo: {exemplo}")
            vistos.append(p)
            if p in placa.usados:
                ja = placa.usados[p]
                raise _erro(f"O GPIO{p} já está em uso ({ja}).",
                            "Use a mesma variável, ou feche o outro antes com .fechar().")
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
            raise _erro(f"O {self._qual} é de uma placa antiga: depois de criar esse pino "
                        "você chamou pinos.simulado() ou pinos.fechar().",
                        "Crie o pino de novo depois disso.")
        if self._fechado:
            raise _erro(f"O {self._qual} já foi fechado.",
                        "Crie o pino de novo se precisar dele.")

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
            self._placa.registrar(f"{self._qual} fechado")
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
    _tipo = "saída"

    def __init__(self, pino):
        super().__init__([pino], "let led = pinos.saida(17)")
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
        return "ligado" if self._valor else "desligado"


class Entrada(_Dispositivo):
    """Entrada digital: botão, chave fim de curso, sensor de presença."""
    _tipo = "entrada"

    def __init__(self, pino, resistor="cima"):
        if resistor not in ("cima", "baixo"):
            raise _erro(f'resistor é "cima" ou "baixo", mas veio {_mostrar(resistor)}.',
                        '"cima" (padrão): botão entre o pino e o GND.',
                        '"baixo": botão entre o pino e o 3,3 V.')
        super().__init__([pino], "let botao = pinos.entrada(27)")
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
            return "fechado"
        return f"{'apertado' if self.apertado else 'solto'} (nível {self.nivel})"


class PWM(_Dispositivo):
    """Saída PWM: brilho de LED, velocidade de motor (pelo driver)."""
    _tipo = "pwm"

    def __init__(self, pino, frequencia=None):
        ex = "let motor = pinos.pwm(18, frequencia = 1000 Hz)"
        f = 100.0 if frequencia is None else _si(frequencia, _FREQUENCIA, "frequencia",
                                                 ex, "uma frequência")
        if not 1 <= f <= 10_000:
            raise _erro(f"A frequência do PWM vai de 1 Hz a 10000 Hz, mas veio {frequencia}.",
                        "LED: 100 Hz (o padrão) já não pisca. Motor: uns 1000 Hz.")
        super().__init__([pino], ex)
        self._f = f
        self._valor = 0.0
        self._criar(lambda gz: gz.PWMOutputDevice(pino, initial_value=0, frequency=f))

    @property
    def valor(self):
        return self._valor

    def definir(self, valor):
        """De 0 a 1: 0 desligado, 0.5 metade, 1 tudo."""
        v = _fracao(valor, "valor", "motor.definir(0.5)  // metade")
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
        ex = "let s = pinos.servo(12, pulso_min = 1 ms, pulso_max = 2 ms)"
        pmin = 0.0005 if pulso_min is None else _si(pulso_min, _TEMPO, "pulso_min", ex, "um tempo")
        pmax = 0.0025 if pulso_max is None else _si(pulso_max, _TEMPO, "pulso_max", ex, "um tempo")
        if not 0.0003 <= pmin < pmax <= 0.003:
            raise _erro("O pulso do servo fica entre 0.3 ms e 3 ms, e o mínimo vem antes do máximo.",
                        "O comum é de 0.5 ms a 2.5 ms (o padrão) ou de 1 ms a 2 ms.")
        super().__init__([pino], "let s = pinos.servo(12)")
        self._pmin, self._pmax = pmin, pmax
        self._graus = None
        self._criar(lambda gz: gz.AngularServo(
            pino, initial_angle=None, min_angle=0, max_angle=180,
            min_pulse_width=pmin, max_pulse_width=pmax))

    @property
    def angulo(self):
        """Onde o servo foi mandado ficar (null se ainda não foi mandado)."""
        return None if self._graus is None else _medida(self._graus, "grau")

    def mover(self, angulo):
        rad = _si(angulo, _ANGULO, "ângulo", "s.mover(90 grau)", "um ângulo")
        graus = round(_math.degrees(rad), 6)
        if not 0 <= graus <= 180:
            raise _erro(f"O servo vai de 0 grau a 180 grau, mas veio {angulo}.",
                        "Exemplo: s.mover(90 grau)  // meio")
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
        return "solto" if self._graus is None else f"{_fmt(self._graus)} grau"


class Motor(_Dispositivo):
    """Motor DC por driver (L298N, TB6612, L9110...): dois fios de direção."""
    _tipo = "motor"

    def __init__(self, frente, re, ativar=None):
        pinos_ = [frente, re] + ([] if ativar is None else [ativar])
        super().__init__(pinos_, "let m = pinos.motor(23, 24)  // fios IN1 e IN2 do driver")
        self._vel = 0.0
        self._criar(lambda gz: gz.Motor(forward=frente, backward=re, enable=ativar, pwm=True))

    @property
    def velocidade(self):
        """De -1 (ré total) a 1 (frente total); 0 é parado."""
        return self._vel

    def frente(self, velocidade=1):
        v = _fracao(velocidade, "velocidade", "m.frente(0.6)")
        self._conferir()
        self._fazer(lambda: self._dev.forward(v))
        self._vel = v
        self._placa.registrar(f"{self._qual} {self._estado()}")

    def re(self, velocidade=1):
        v = _fracao(velocidade, "velocidade", "m.re(0.6)")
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
            return f"frente {_fmt(self._vel * 100)}%"
        if self._vel < 0:
            return f"ré {_fmt(-self._vel * 100)}%"
        return "parado"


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
        raise _erro("pinos.simulado() precisa vir antes de criar o primeiro pino.",
                    "Ponha ele no começo do programa.")
    if _placa is not None:
        _placa.fechar_tudo()
    _placa = _Placa(simulada=True)


def modo():
    """"simulado", "raspberry" ou "nenhum" (nenhum pino criado ainda)."""
    if _placa is None:
        return "nenhum"
    return "simulado" if _placa.simulada else "raspberry"


def _entrada_simulada(pino, verbo):
    if _placa is None or not _placa.simulada:
        raise _erro(f"pinos.{verbo}() só existe na placa simulada.",
                    "No Raspberry de verdade, aperte o botão com o dedo.",
                    "Para treinar no PC, chame pinos.simulado() no começo.")
    _conferir_pino(pino, f"pinos.{verbo}(27)")
    d = _placa.usados.get(pino)
    if not isinstance(d, Entrada):
        tem = f"o GPIO{pino} é {d._tipo}" if d else f"o GPIO{pino} não foi criado"
        raise _erro(f"pinos.{verbo}({pino}) precisa de uma entrada nesse pino, mas {tem}.",
                    f"Crie antes: let botao = pinos.entrada({pino})")
    return d


def apertar(pino):
    """Simulado: aperta o botão de mentira ligado nesse pino."""
    _entrada_simulada(pino, "apertar")._simular(True)


def soltar(pino):
    """Simulado: solta o botão de mentira ligado nesse pino."""
    _entrada_simulada(pino, "soltar")._simular(False)


def pausar(tempo):
    """Espera um tempo (ex.: 500 ms). No simulado só adianta o relógio."""
    s = _si(tempo, _TEMPO, "tempo", "pinos.pausar(500 ms)", "um tempo")
    if s < 0:
        raise _erro(f"Não dá pra pausar um tempo negativo ({tempo}).")
    if s > 3600:
        raise _erro(f"Pausa de {tempo} é longa demais: o máximo é 1 h por vez.")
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
        return "Nenhum pino em uso ainda."
    nome = "Placa simulada (Raspberry Pi)" if _placa.simulada else "Raspberry Pi"
    disp = _placa.dispositivos()
    if not disp:
        return f"{nome}: nenhum pino em uso."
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
