"""
fuji/stdlib/controle.py — Controle de sistemas (objetivo: engenharia)

Peças que aparecem em todo robô, carro e drone: o controlador PID, que
corrige o erro entre o que você quer (alvo) e o que o sensor mede, e duas
funções de apoio.

Uso no Fuji:
    import fuji.controle
    let pid = fuji.controle.pid(0.8, 0.1, 0.0)
    pid.limites(-100.0, 100.0)          // saída nunca passa disso
    let saida = pid.passo(alvo, medido, 0.1)   // 0.1 = segundos desde o último passo

    fuji.controle.limitar(150, 0, 100)              // 100 (aceita 3 medidas também)
    fuji.controle.interpolar(5, 0, 0, 10, 100)      // 50.0

Alvo e medido podem ser números ou medidas de fuji.unidades, desde que
sejam do mesmo tipo. O dt também pode ser uma medida de tempo.
A saída é sempre um número: o que ela significa (força, porcentagem do
motor, ângulo do volante) é você quem decide pelo ganho.
"""

from ..idiomas import t as _t
from ..idiomas.nomes import apelidar as _apelidar
from fuji.stdlib.unidades import Medida, _TEMPO, _erro as _erro_unidades


def _erro(*linhas):
    corpo = "\n".join(f"║  {l}" for l in linhas)
    return RuntimeError(
        _t("\n"
           "╔══ ERRO FUJI — Controle ═══════════════════\n"
           "{0}\n"
           "╚═══════════════════════════════════════════", corpo)
    )


def _eh_numero(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _numero(x, nome):
    if _eh_numero(x):
        return float(x)
    raise _erro(_t("'{0}' precisa ser um número, mas veio '{1}'.", nome, x))


def _erro_do_alvo(alvo, medido):
    if isinstance(alvo, Medida) or isinstance(medido, Medida):
        if not (isinstance(alvo, Medida) and isinstance(medido, Medida)):
            raise _erro(
                _t("O alvo e o valor medido precisam ser os dois medidas, ou os dois números."),
                _t("Dica: crie os dois com fuji.unidades.medida(...)."),
            )
        return (alvo - medido)._si  # confere o tipo e devolve em SI
    return _numero(alvo, _t("alvo")) - _numero(medido, _t("medido"))


def _segundos(dt):
    if isinstance(dt, Medida):
        if dt._dim != _TEMPO:
            raise _erro_unidades(
                _t("O dt do PID precisa ser tempo, mas veio {0}.", dt),
                _t('Exemplo: fuji.unidades.medida(100, "ms")'),
            )
        s = dt._si
    else:
        s = _numero(dt, "dt")
    if s <= 0:
        raise _erro(
            _t("O dt precisa ser maior que zero (veio {0}).", s),
            _t("Dica: dt é o tempo que passou desde o último passo."),
        )
    return s


class PID:
    __slots__ = ("kp", "ki", "kd", "_integral", "_erro_anterior", "_min", "_max", "_primeiro")

    def __init__(self, kp, ki, kd):
        self.kp = _numero(kp, "kp")
        self.ki = _numero(ki, "ki")
        self.kd = _numero(kd, "kd")
        self._min = None
        self._max = None
        self.zerar()

    def zerar(self):
        self._integral = 0.0
        self._erro_anterior = 0.0
        self._primeiro = True

    def limites(self, minimo, maximo):
        mn, mx = _numero(minimo, _t("minimo")), _numero(maximo, _t("maximo"))
        if mn >= mx:
            raise _erro(_t("O mínimo ({0}) precisa ser menor que o máximo ({1}).", mn, mx))
        self._min, self._max = mn, mx

    def passo(self, alvo, medido, dt):
        erro = _erro_do_alvo(alvo, medido)
        s = _segundos(dt)
        derivada = 0.0 if self._primeiro else (erro - self._erro_anterior) / s
        integral_nova = self._integral + erro * s
        saida = self.kp * erro + self.ki * integral_nova + self.kd * derivada

        # Anti-windup: se a saída bateu no limite, a integral cresce só até o
        # ponto em que a saída fica exatamente no limite (e nunca além).
        p_mais_d = self.kp * erro + self.kd * derivada
        if self._max is not None and saida > self._max:
            saida = self._max
            if self.ki > 0:
                teto = (self._max - p_mais_d) / self.ki
                integral_nova = max(self._integral, min(integral_nova, teto))
            else:
                integral_nova = self._integral
        elif self._min is not None and saida < self._min:
            saida = self._min
            if self.ki > 0:
                piso = (self._min - p_mais_d) / self.ki
                integral_nova = min(self._integral, max(integral_nova, piso))
            else:
                integral_nova = self._integral
        self._integral = integral_nova

        self._erro_anterior = erro
        self._primeiro = False
        return saida

    def __str__(self):
        return f"PID(kp={self.kp:g}, ki={self.ki:g}, kd={self.kd:g})"

    __repr__ = __str__


def pid(kp, ki, kd):
    return PID(kp, ki, kd)


def limitar(x, minimo, maximo):
    medidas = [isinstance(v, Medida) for v in (x, minimo, maximo)]
    if any(medidas):
        if not all(medidas):
            raise _erro(
                _t("limitar recebe três números, ou três medidas do mesmo tipo."),
                _t('Exemplo: fuji.controle.limitar(v, medida(0, "km/h"), medida(120, "km/h"))'),
            )
        if not (x._dim == minimo._dim == maximo._dim):
            raise _erro(
                _t("limitar recebeu medidas de tipos diferentes: {0}, {1} e {2}.", x, minimo, maximo),
                _t("Dica: o valor e os dois limites precisam ser do mesmo tipo."),
            )
    else:
        for v, nome in ((x, "x"), (minimo, _t("minimo")), (maximo, _t("maximo"))):
            _numero(v, nome)
    if minimo > maximo:
        raise _erro(_t("O mínimo ({0}) precisa ser menor ou igual ao máximo ({1}).", minimo, maximo))
    if x < minimo:
        return minimo
    if x > maximo:
        return maximo
    return x


def interpolar(x, x0, y0, x1, y1):
    """Reta entre (x0, y0) e (x1, y1): devolve o y que corresponde a x."""
    for v, nome in ((x, "x"), (x0, "x0"), (y0, "y0"), (x1, "x1"), (y1, "y1")):
        _numero(v, nome)
    if x1 == x0:
        raise _erro(_t("x0 e x1 não podem ser iguais (a reta ficaria em pé)."))
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


MODULE = {
    "pid": pid,
    "limitar": limitar,
    "interpolar": interpolar,
}

_apelidar(globals())          # os nomes em inglês (fuji/idiomas/nomes.py)
