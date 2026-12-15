"""
fuji/stdlib/serial.py — Conversa com Arduino (e outras placas) pela porta serial

O Arduino fica ligado no USB. A Fuji manda uma linha de texto ("LED 1") e
lê a resposta ("OK"). Quem obedece é o programa que roda DENTRO do Arduino
(o sketch .ino, em C++); a Fuji não roda no microcontrolador.

    import fuji.serial as serial

    print(serial.portas())                   // ["COM3"] no Windows
    let ard = serial.abrir("COM3", 9600)     // Linux/Raspberry: "/dev/ttyACM0"
    print(ard.ler_linha(3 s))                // Ok("PRONTO")
    ard.enviar("LED 1")
    match ard.ler_linha(1 s) {
        Ok(resposta) -> print("o Arduino disse", resposta)
        Err(motivo) -> print("nada:", motivo)
    }
    ard.fechar()

ler_linha devolve Ok(texto) ou Err(motivo) — nunca trava pra sempre: se
nada chegar no tempo limite, vem Err("Nada chegou em 1 s ...").

Para treinar sem placa:
  - serial.simulado() é um Arduino de mentira que roda o mesmo protocolo do
    sketch trilhas/robotica/arduino/fuji_serial/fuji_serial.ino;
  - serial.abrir("loop://") é uma porta em que tudo que você manda volta.

Usa o pyserial (só é carregado quando você abre uma porta de verdade).
"""

import time as _time

from fuji.interpreter import FujiOk, FujiErr, mostrar_dentro as _mostrar
from fuji.stdlib.unidades import Medida

_TEMPO = (0, 0, 1, 0)
BAUD_PADRAO = 9600
_BAUDS = (300, 600, 1200, 2400, 4800, 9600, 14400, 19200, 28800, 31250, 38400,
          57600, 74880, 115200, 230400, 250000, 460800, 500000, 921600, 1000000, 2000000)


def _erro(*linhas):
    corpo = "\n".join(f"║  {l}" for l in linhas)
    return RuntimeError(
        "\n╔══ ERRO FUJI — Serial ═════════════════════\n"
        f"{corpo}\n"
        "╚═══════════════════════════════════════════"
    )


def _tempo(valor, nome, exemplo, maximo):
    if isinstance(valor, Medida) and valor._dim == _TEMPO:
        s = float(valor._si)
        if s < 0:
            raise _erro(f"'{nome}' não pode ser negativo ({valor}).")
        if s > maximo:
            raise _erro(f"'{nome}' de {valor} é longo demais: o máximo é {maximo:g} s.")
        return s
    if isinstance(valor, Medida):
        raise _erro(f"'{nome}' precisa ser um tempo, mas veio {valor} ({valor.tipo}).",
                    f"Exemplo: {exemplo}")
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        raise _erro(f"'{nome}' veio como número sem unidade ({_mostrar(valor)}).",
                    f"Escreva a unidade junto. Exemplo: {exemplo}")
    raise _erro(f"'{nome}' precisa ser um tempo, mas veio {_mostrar(valor)}.",
                f"Exemplo: {exemplo}")


def _pyserial():
    try:
        import serial as ps
        import serial.tools.list_ports  # noqa: F401
    except ImportError:
        raise _erro("Falta o pyserial, a biblioteca que a Fuji usa pra conversar pela porta USB.",
                    "Se você instalou a Fuji pelo pip: pip install pyserial",
                    "Para treinar sem placa: serial.simulado()")
    return ps


def _listar(ps):
    return sorted(ps.tools.list_ports.comports(), key=lambda p: p.device)


def portas():
    """Nomes das portas seriais que existem agora (ex.: ["COM3"])."""
    ps = _pyserial()
    try:
        return [p.device for p in _listar(ps)]
    except Exception as e:
        raise _erro("Não consegui listar as portas seriais deste computador.",
                    f"Detalhe técnico: {e}")


def _portas_agora(ps):
    try:
        achadas = _listar(ps)
    except Exception:
        return "Não consegui listar as portas deste computador."
    if not achadas:
        return ("Nenhuma porta serial apareceu: o Arduino está no USB? "
                "O cabo é de dados? (tem cabo que só carrega)")
    nomes = ", ".join(p.device + (f" ({p.description})"
                                  if p.description and p.description not in ("n/a", p.device)
                                  else "")
                      for p in achadas)
    return f"Portas que existem agora: {nomes}"


def _erro_ao_abrir(nome, e, ps):
    texto = str(e)
    if any(x in texto for x in ("FileNotFoundError", "No such file", "could not find")) \
            or getattr(e, "errno", None) == 2:
        return _erro(f'Não achei a porta "{nome}".',
                     _portas_agora(ps),
                     "No Windows a porta é COMn; no Linux e no Raspberry, /dev/ttyACM0 ou /dev/ttyUSB0.")
    if any(x in texto for x in ("PermissionError", "Permission denied", "Access is denied",
                                "Acesso negado", "busy", "Errno 13", "Errno 16")) \
            or getattr(e, "errno", None) in (13, 16):
        return _erro(f'A porta "{nome}" está ocupada ou sem permissão.',
                     "Feche o Monitor Serial da IDE do Arduino (ou outro programa usando a porta).",
                     "No Linux/Raspberry: sudo usermod -a -G dialout $USER e saia e entre de novo.")
    return _erro(f'Não consegui abrir a porta "{nome}".',
                 _portas_agora(ps),
                 f"Detalhe técnico: {texto}")


def abrir(porta, baud=BAUD_PADRAO, espera=None):
    """Abre a porta (ex.: "COM3", "/dev/ttyACM0" ou "loop://") e devolve uma Porta.

    espera: quanto esperar depois de abrir. O Arduino reinicia quando a porta
    abre e leva uns 2 s pra ficar pronto, então o padrão é 2 s ("loop://": 0).
    """
    if not isinstance(porta, str) or not porta.strip():
        raise _erro(f"A porta é um texto com o nome dela, mas veio {_mostrar(porta)}.",
                    'Exemplo: serial.abrir("COM3", 9600)  // Linux: "/dev/ttyACM0"',
                    "Para ver as que existem: print(serial.portas())")
    porta = porta.strip()
    if isinstance(baud, bool) or not isinstance(baud, int) or baud not in _BAUDS:
        raise _erro(f"Velocidade (baud) {_mostrar(baud)} não é uma das comuns.",
                    "Use a mesma do Serial.begin(...) do Arduino: 9600 ou 115200 são as mais usadas.")
    loop = porta.startswith("loop://")
    if espera is None:
        esp = 0.0 if loop else 2.0
    else:
        esp = _tempo(espera, "espera", 'serial.abrir("COM3", 9600, espera = 2 s)', 10)
    ps = _pyserial()
    try:
        con = ps.serial_for_url(porta, baudrate=baud, timeout=1, write_timeout=2)
    except Exception as e:
        raise _erro_ao_abrir(porta, e, ps)
    if esp:
        _time.sleep(esp)
    return Porta(con, porta, baud)


def simulado(sensor=512):
    """Uma Porta ligada num Arduino de mentira (mesmo protocolo do fuji_serial.ino)."""
    placa = ArduinoSimulado(sensor)
    return Porta(placa, "simulado", BAUD_PADRAO, placa)


# ── A porta aberta ──────────────────────────────────────────────────────────

class Porta:
    def __init__(self, con, nome, baud, arduino=None):
        self._con = con
        self.nome = nome
        self.baud = baud
        self.arduino = arduino       # só no simulado: o Arduino de mentira
        self._aberta = True

    @property
    def aberta(self):
        return self._aberta

    def _conferir(self):
        if not self._aberta:
            raise _erro(f'A porta "{self.nome}" já foi fechada.',
                        f'Abra de novo: serial.abrir("{self.nome}", {self.baud})')

    def _io(self, acao, verbo):
        try:
            return acao()
        except RuntimeError:
            raise
        except Exception as e:
            if type(e).__name__ == "SerialTimeoutException":
                raise _erro(f'A placa em "{self.nome}" não está recebendo (o envio travou).',
                            "Ela travou ou o programa dela não lê a serial. Aperte o reset dela.")
            raise _erro(f'A conexão com "{self.nome}" caiu ao {verbo}.',
                        "O cabo saiu ou a placa reiniciou? Feche e abra a porta de novo.",
                        f"Detalhe técnico: {e}")

    def enviar(self, texto):
        """Manda uma linha de texto (a Fuji põe o fim de linha "\\n")."""
        if not isinstance(texto, str):
            raise _erro(f"enviar() manda texto, mas veio {_mostrar(texto)}.",
                        'Exemplo: ard.enviar("LED 1")  ou  ard.enviar("V " + str(120))')
        self._conferir()
        dados = (texto + "\n").encode("utf-8")
        self._io(lambda: (self._con.write(dados), self._con.flush()), "enviar")

    def ler_linha(self, tempo_limite=None):
        """Espera uma linha. Devolve Ok(texto) ou Err(motivo) se o tempo acabar."""
        if tempo_limite is None:
            t, rotulo = 1.0, "1 s"
        else:
            t = _tempo(tempo_limite, "tempo_limite", "ard.ler_linha(2 s)", 60)
            rotulo = str(tempo_limite)
        self._conferir()

        def ler():
            self._con.timeout = t
            return self._con.readline()

        bruto = self._io(ler, "ler")
        if not bruto:
            return FujiErr(f"Nada chegou em {rotulo}.")
        texto = bytes(bruto).decode("utf-8", errors="replace")
        if not texto.endswith("\n"):
            return FujiErr(f"Chegou só um pedaço, sem fim de linha: {_mostrar(texto)}")
        return FujiOk(texto.rstrip("\r\n"))

    def perguntar(self, texto, tempo_limite=None):
        """enviar(texto) e já ler_linha(tempo_limite): Ok(resposta) ou Err(motivo)."""
        self.enviar(texto)
        return self.ler_linha(tempo_limite)

    def limpar(self):
        """Joga fora o que chegou e ainda não foi lido."""
        self._conferir()
        self._io(lambda: self._con.reset_input_buffer(), "limpar")

    def fechar(self):
        if self._aberta:
            self._aberta = False
            try:
                self._con.close()
            except Exception:
                pass

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.fechar()
        return False

    def __str__(self):
        return f'Porta("{self.nome}", {self.baud}, {"aberta" if self._aberta else "fechada"})'

    __repr__ = __str__


# ── Arduino de mentira ──────────────────────────────────────────────────────

class ArduinoSimulado:
    """Finge ser o Arduino rodando o fuji_serial.ino:

      ao ligar  -> "PRONTO"
      "LED 1"   -> acende o LED, responde "OK"
      "LED 0"   -> apaga o LED, responde "OK"
      "LER"     -> responde "SENSOR 512" (leitura do A0, de 0 a 1023)
      outra     -> "ERRO comando desconhecido"
    """

    def __init__(self, sensor=512):
        self.led = 0
        self.sensor = sensor
        self.recebidos = []          # comandos que chegaram, na ordem
        self.timeout = 1
        self._entrada = bytearray()
        self._saida = bytearray(b"PRONTO\r\n")

    @property
    def sensor(self):
        return self._sensor

    @sensor.setter
    def sensor(self, valor):
        if isinstance(valor, bool) or not isinstance(valor, int) or not 0 <= valor <= 1023:
            raise _erro(f"O sensor do Arduino lê de 0 a 1023 (número inteiro), mas veio {_mostrar(valor)}.",
                        "Exemplo: ard.arduino.sensor = 700")
        self._sensor = valor

    def _responder(self, cmd):
        self.recebidos.append(cmd)
        if cmd in ("LED 1", "LED 0"):
            self.led = int(cmd[-1])
            resposta = "OK"
        elif cmd == "LER":
            resposta = f"SENSOR {self._sensor}"
        else:
            resposta = "ERRO comando desconhecido"
        self._saida += resposta.encode() + b"\r\n"

    # a mesma cara de uma porta do pyserial (o que a Porta usa)
    def write(self, dados):
        self._entrada += dados
        while b"\n" in self._entrada:
            linha, _, resto = bytes(self._entrada).partition(b"\n")
            self._entrada = bytearray(resto)
            self._responder(linha.decode("utf-8", errors="replace").strip())
        return len(dados)

    def flush(self):
        pass

    def readline(self):
        fim = self._saida.find(b"\n")
        if fim < 0:                  # sem linha completa: o tempo limite "acabou" na hora
            dados, self._saida = bytes(self._saida), bytearray()
            return dados
        dados = bytes(self._saida[:fim + 1])
        del self._saida[:fim + 1]
        return dados

    def reset_input_buffer(self):
        self._saida.clear()

    def close(self):
        pass

    def __str__(self):
        return f"ArduinoSimulado(led={self.led}, sensor={self._sensor})"

    __repr__ = __str__


MODULE = {
    "portas": portas,
    "abrir": abrir,
    "simulado": simulado,
    "BAUD_PADRAO": BAUD_PADRAO,
}
