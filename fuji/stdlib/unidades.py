"""
fuji/stdlib/unidades.py — Medidas com unidade (objetivo: engenharia)

Uma Medida guarda um número junto com a unidade dele. A Fuji confere a
unidade em cada conta: somar metros com segundos vira erro na hora, em vez
de virar um número errado que ninguém percebe.

Uso no Fuji:
    import fuji.unidades
    let v = fuji.unidades.medida(80, "km/h")
    let t = fuji.unidades.medida(30, "min")
    let d = v * t                 // 40 km (vem em metros: 40000 m)
    print(d.em("km"))             // 40 km
    print(d.valor_em("km"))       // 40.0

Regras:
    +  e  -    só entre medidas do mesmo tipo (comprimento com comprimento...).
               O resultado fica na unidade da medida da esquerda.
    *  e  /    combinam as unidades (m / s = m/s, kg * m/s2 = N).
               Se as unidades se cancelam, o resultado é um número comum.
    número * medida e medida / número mudam só o valor.
    < > <= >=  e  ==  !=   só entre medidas do mesmo tipo (comparar metro com
               segundo é erro, não "falso").
    %          não existe para medidas (erro em português).

Ângulo: "rad", "grau", "rad/s", "grau/s", "rpm". Funções sen, cos, tan
recebem ângulo; arcsen, arccos, arctan e direcao(x, y) devolvem ângulo em
graus; arco(angulo, raio) dá o comprimento do arco.

Temperatura: "K", "°C" (ou "C") e "°F" (ou "F"). Celsius e Fahrenheit têm
deslocamento (0 °C não é "zero de calor"), então:
    t + 5 K        sobe 5 graus (5 K é a mesma diferença que 5 °C)
    t2 - t1        dá a diferença, em K
    t1 + t2        é erro: somar duas temperaturas não tem sentido físico
    2 * t, t / 2   é erro com °C e °F: converta antes, t.em("K")
    media([t1, t2]) faz a média certa.

Internamente tudo é guardado no Sistema Internacional (m, kg, s, rad).
"""

import math as _math
from ..idiomas import EM_INGLES, t as _t
from ..idiomas.nomes import apelidar as _apelidar

# Dimensão = expoentes de (comprimento, massa, tempo, ângulo, temperatura, corrente).
# Ex.: m/s2 = (1, 0, -2, 0, 0, 0)
_UNIDADES = {
    # comprimento
    "mm": (0.001, (1, 0, 0, 0, 0, 0)),
    "cm": (0.01, (1, 0, 0, 0, 0, 0)),
    "m": (1.0, (1, 0, 0, 0, 0, 0)),
    "km": (1000.0, (1, 0, 0, 0, 0, 0)),
    # massa
    "mg": (0.000001, (0, 1, 0, 0, 0, 0)),
    "g": (0.001, (0, 1, 0, 0, 0, 0)),
    "kg": (1.0, (0, 1, 0, 0, 0, 0)),
    "t": (1000.0, (0, 1, 0, 0, 0, 0)),
    # tempo
    "ms": (0.001, (0, 0, 1, 0, 0, 0)),
    "s": (1.0, (0, 0, 1, 0, 0, 0)),
    "min": (60.0, (0, 0, 1, 0, 0, 0)),
    "h": (3600.0, (0, 0, 1, 0, 0, 0)),
    # frequência
    "Hz": (1.0, (0, 0, -1, 0, 0, 0)),
    # área e volume
    "mm2": (0.000001, (2, 0, 0, 0, 0, 0)),
    "m2": (1.0, (2, 0, 0, 0, 0, 0)),
    "cm2": (0.0001, (2, 0, 0, 0, 0, 0)),
    "m3": (1.0, (3, 0, 0, 0, 0, 0)),
    "mL": (0.000001, (3, 0, 0, 0, 0, 0)),
    "L": (0.001, (3, 0, 0, 0, 0, 0)),
    # velocidade e aceleração
    "m/s": (1.0, (1, 0, -1, 0, 0, 0)),
    "km/h": (1 / 3.6, (1, 0, -1, 0, 0, 0)),
    "m/s2": (1.0, (1, 0, -2, 0, 0, 0)),
    # força, energia, potência
    "N": (1.0, (1, 1, -2, 0, 0, 0)),
    "kN": (1000.0, (1, 1, -2, 0, 0, 0)),
    "J": (1.0, (2, 1, -2, 0, 0, 0)),
    "kJ": (1000.0, (2, 1, -2, 0, 0, 0)),
    "Wh": (3600.0, (2, 1, -2, 0, 0, 0)),
    "kWh": (3_600_000.0, (2, 1, -2, 0, 0, 0)),
    "W": (1.0, (2, 1, -3, 0, 0, 0)),
    "kW": (1000.0, (2, 1, -3, 0, 0, 0)),
    "MW": (1_000_000.0, (2, 1, -3, 0, 0, 0)),
    "cv": (735.49875, (2, 1, -3, 0, 0, 0)),
    # pressão
    "Pa": (1.0, (-1, 1, -2, 0, 0, 0)),
    "kPa": (1000.0, (-1, 1, -2, 0, 0, 0)),
    "MPa": (1_000_000.0, (-1, 1, -2, 0, 0, 0)),
    "bar": (100_000.0, (-1, 1, -2, 0, 0, 0)),
    # elétrica
    "A": (1.0, (0, 0, 0, 0, 0, 1)),
    "mA": (0.001, (0, 0, 0, 0, 0, 1)),
    "V": (1.0, (2, 1, -3, 0, 0, -1)),
    "mV": (0.001, (2, 1, -3, 0, 0, -1)),
    "kV": (1000.0, (2, 1, -3, 0, 0, -1)),
    "ohm": (1.0, (2, 1, -3, 0, 0, -2)),
    "kohm": (1000.0, (2, 1, -3, 0, 0, -2)),
    "Ah": (3600.0, (0, 0, 1, 0, 0, 1)),
    "mAh": (3.6, (0, 0, 1, 0, 0, 1)),
    # ângulo e rotação
    "rad": (1.0, (0, 0, 0, 1, 0, 0)),
    "grau": (_math.pi / 180, (0, 0, 0, 1, 0, 0)),
    "deg": (_math.pi / 180, (0, 0, 0, 1, 0, 0)),          # grau, em inglês
    "rad/s": (1.0, (0, 0, -1, 1, 0, 0)),
    "grau/s": (_math.pi / 180, (0, 0, -1, 1, 0, 0)),
    "deg/s": (_math.pi / 180, (0, 0, -1, 1, 0, 0)),
    "rpm": (2 * _math.pi / 60, (0, 0, -1, 1, 0, 0)),
    # temperatura: K é a escala absoluta (0 K = zero de calor) e vale em
    # qualquer conta. °C e °F têm deslocamento (ver _DESLOCAMENTO); C e F são
    # o mesmo sem o °, pra quem não acha o ° no teclado.
    "K": (1.0, (0, 0, 0, 0, 1, 0)),
    "°C": (1.0, (0, 0, 0, 0, 1, 0)),
    "C": (1.0, (0, 0, 0, 0, 1, 0)),
    "°F": (5 / 9, (0, 0, 0, 0, 1, 0)),
    "F": (5 / 9, (0, 0, 0, 0, 1, 0)),
}

# Quanto somar (em K) depois de multiplicar pela escala: 0 °C = 273,15 K e
# 0 °F = 459,67 × 5/9 K. Só a temperatura tem isso.
_DESLOCAMENTO = {
    "°C": 273.15,
    "C": 273.15,
    "°F": 459.67 * 5 / 9,
    "F": 459.67 * 5 / 9,
}

# Unidade SI usada quando uma conta cria uma dimensão nova
_SI_DA_DIMENSAO = {
    (1, 0, 0, 0, 0, 0): "m",
    (0, 1, 0, 0, 0, 0): "kg",
    (0, 0, 1, 0, 0, 0): "s",
    (0, 0, -1, 0, 0, 0): "Hz",
    (2, 0, 0, 0, 0, 0): "m2",
    (3, 0, 0, 0, 0, 0): "m3",
    (1, 0, -1, 0, 0, 0): "m/s",
    (1, 0, -2, 0, 0, 0): "m/s2",
    (1, 1, -2, 0, 0, 0): "N",
    (2, 1, -2, 0, 0, 0): "J",
    (2, 1, -3, 0, 0, 0): "W",
    (-1, 1, -2, 0, 0, 0): "Pa",
    (0, 0, 0, 0, 0, 1): "A",
    (2, 1, -3, 0, 0, -1): "V",
    (2, 1, -3, 0, 0, -2): "ohm",
    (0, 0, 0, 1, 0, 0): "rad",
    (0, 0, -1, 1, 0, 0): "rad/s",
    (0, 0, 0, 0, 1, 0): "K",
}

_NOME_DA_DIMENSAO = {
    (1, 0, 0, 0, 0, 0): _t("comprimento"),
    (0, 1, 0, 0, 0, 0): _t("massa"),
    (0, 0, 1, 0, 0, 0): _t("tempo"),
    (0, 0, -1, 0, 0, 0): _t("frequência"),
    (2, 0, 0, 0, 0, 0): _t("área"),
    (3, 0, 0, 0, 0, 0): _t("volume"),
    (1, 0, -1, 0, 0, 0): _t("velocidade"),
    (1, 0, -2, 0, 0, 0): _t("aceleração"),
    (1, 1, -2, 0, 0, 0): _t("força"),
    (2, 1, -2, 0, 0, 0): _t("energia"),
    (2, 1, -3, 0, 0, 0): _t("potência"),
    (-1, 1, -2, 0, 0, 0): _t("pressão"),
    (0, 0, 0, 0, 0, 1): _t("corrente elétrica"),
    (2, 1, -3, 0, 0, -1): _t("tensão elétrica"),
    (2, 1, -3, 0, 0, -2): _t("resistência elétrica"),
    (0, 0, 1, 0, 0, 1): _t("carga elétrica"),
    (0, 0, 0, 1, 0, 0): _t("ângulo"),
    (0, 0, -1, 1, 0, 0): _t("velocidade angular"),
    (0, 0, 0, 0, 1, 0): _t("temperatura"),
}

_SEM_DIMENSAO = (0, 0, 0, 0, 0, 0)
_TEMPO = (0, 0, 1, 0, 0, 0)
_ANGULO = (0, 0, 0, 1, 0, 0)
_COMPRIMENTO = (1, 0, 0, 0, 0, 0)
_VELOCIDADE = (1, 0, -1, 0, 0, 0)
_TEMPERATURA = (0, 0, 0, 0, 1, 0)

# O radiano é metro sobre metro: some quando a rotação vira outra grandeza.
# Torque × rotação é potência (N·m × rad/s = W), rotação × raio é velocidade.
_RAD_SOME_EM = {
    (1, 0, 0, 0, 0, 0), (1, 0, -1, 0, 0, 0), (1, 0, -2, 0, 0, 0),
    (1, 1, -2, 0, 0, 0), (2, 1, -2, 0, 0, 0), (2, 1, -3, 0, 0, 0),
}


def _sem_rad(dim):
    """A dimensão sem o radiano, se sem ele ela é uma grandeza conhecida."""
    if dim[3] and dim not in _SI_DA_DIMENSAO:
        limpa = dim[:3] + (0,) + dim[4:]
        if limpa in _RAD_SOME_EM:
            return limpa
    return dim


def _piso_sem_ruido(q):
    """floor que não cai no ruído do float: 0.3 / 0.1 = 2.9999999999999996 → 3.

    Só arredonda para o inteiro mais perto quando a distância cabe no erro de
    poucas contas de float (alguns ulps). Uma tolerância relativa fixa (1e-9)
    engolia diferença de verdade em número grande: 10000000000.7 div 1.0 dava
    10000000001.
    """
    perto = round(q)
    if abs(q - perto) <= 8 * _math.ulp(perto):
        return int(perto)
    return _math.floor(q)


def _erro(*linhas):
    corpo = "\n".join(f"║  {l}" for l in linhas)
    return RuntimeError(
        _t("\n"
           "╔══ ERRO FUJI — Unidades ═══════════════════\n"
           "{0}\n"
           "╚═══════════════════════════════════════════", corpo)
    )


def _composta(dim):
    """Escreve uma dimensão sem nome conhecido, ex.: m2·kg/s3."""
    simbolos = ("m", "kg", "s", "rad", "K", "A")
    cima, baixo = [], []
    for simb, exp in zip(simbolos, dim):
        if exp == 0:
            continue
        txt = simb if abs(exp) == 1 else f"{simb}{abs(exp)}"
        (cima if exp > 0 else baixo).append(txt)
    num = "·".join(cima) if cima else "1"
    return num + ("/" + "·".join(baixo) if baixo else "")


# Caches das contas de Medida: são poucas dimensões diferentes num programa,
# e o mesmo m/s × s aparece milhares de vezes num laço.
_UNIDADE_DA_DIM: dict = {}
_DIM_COMBINADA: dict = {}


def _unidade_si(dim):
    """Nome da unidade SI de uma dimensão (m/s, N, ...) ou o composto m2·kg/s3."""
    u = _UNIDADE_DA_DIM.get(dim)
    if u is None:
        u = _SI_DA_DIMENSAO.get(dim) or _composta(dim)
        _UNIDADE_DA_DIM[dim] = u
    return u


def _combinar_dim(a, b, sinal):
    chave = (a, b, sinal)
    dim = _DIM_COMBINADA.get(chave)
    if dim is None:
        dim = _sem_rad(tuple(x + sinal * y for x, y in zip(a, b)))
        _DIM_COMBINADA[chave] = dim
    return dim


def _descrever(dim, unidade):
    nome = _NOME_DA_DIMENSAO.get(dim)
    return f"{nome} ({unidade})" if nome else f"'{unidade}'"


def _formatar(numero):
    if not _eh_numero(numero):
        return str(numero)
    if isinstance(numero, float) and numero.is_integer() and abs(numero) < 1e15:
        return str(int(numero))
    return f"{numero:.6g}"


def _eh_numero(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


class Medida:
    """Número com unidade. Guarda o valor em SI e a unidade de exibição."""

    __slots__ = ("_si", "_dim", "_unidade", "_escala", "_desloc")

    def __init__(self, si, dim, unidade, escala, desloc=0.0):
        self._si = float(si)
        self._dim = tuple(dim)
        self._unidade = unidade
        self._escala = escala
        self._desloc = desloc      # só °C e °F: o SI (kelvin) = valor × escala + desloc

    # ── leitura ─────────────────────────────────────────────────────────
    @property
    def valor(self):
        return (self._si - self._desloc) / self._escala

    @property
    def unidade(self):
        return self._unidade

    @property
    def tipo(self):
        return _NOME_DA_DIMENSAO.get(self._dim, _composta(self._dim))

    def em(self, unidade):
        escala, dim = _pegar_unidade(unidade)
        if dim != self._dim:
            raise _erro(
                _t("Não dá pra converter {0} em {1}.",
                   _descrever(self._dim, self._unidade), _descrever(dim, unidade)),
                _t("Dica: só dá pra converter entre unidades do mesmo tipo (ex.: km/h em m/s, min em s)."),
            )
        return Medida(self._si, dim, unidade, escala, _DESLOCAMENTO.get(unidade, 0.0))

    def valor_em(self, unidade):
        return self.em(unidade).valor

    # ── contas ──────────────────────────────────────────────────────────
    def _mesmo_tipo(self, outra, verbo):
        if not isinstance(outra, Medida) and not _eh_numero(outra):
            raise _erro(
                _t("Não dá pra {0} {1} com '{2}', que não é medida.",
                   verbo, _descrever(self._dim, self._unidade), _formatar(outra)),
                _t("Dica: só dá pra fazer isso entre medidas do mesmo tipo."),
            )
        if not isinstance(outra, Medida):
            raise _erro(
                _t("Não dá pra {0} {1} com um número sem unidade ({2}).",
                   verbo, _descrever(self._dim, self._unidade), _formatar(outra)),
                _t("Dica: escreva a unidade colada no número ({0} {1}). Se o número vem de uma "
                   "variável, crie ela já com unidade, ex.: let x = {2} {3}.",
                   _formatar(outra), self._unidade, _formatar(outra), self._unidade),
            )
        if outra._dim != self._dim:
            raise _erro(
                _t("Não dá pra {0} {1} com {2}.",
                   verbo, _descrever(self._dim, self._unidade), _descrever(outra._dim, outra._unidade)),
                _t("Dica: só dá pra fazer isso com medidas do mesmo tipo. Confira se a conta faz sentido."),
            )

    def __add__(self, outra):
        self._mesmo_tipo(outra, _t("somar"))
        if self._desloc and outra._desloc:
            raise _erro(
                _t("Não dá pra somar duas temperaturas ({0} + {1}).", self, outra),
                _t("Dica: 0 °C não é zero de calor, então a soma não tem sentido. Pra subir a "
                   "temperatura, some uma diferença em K: t + 5 K (5 K é a mesma diferença que 5 "
                   "°C). Pra média, use fuji.unidades.media([t1, t2])."),
            )
        base = outra if outra._desloc else self
        return Medida(self._si + outra._si, self._dim, base._unidade, base._escala, base._desloc)

    def __radd__(self, outra):
        # Só chega aqui com número + medida (medida + medida usa __add__)
        self._mesmo_tipo(outra, _t("somar"))

    def __sub__(self, outra):
        self._mesmo_tipo(outra, _t("subtrair"))
        if self._desloc and outra._desloc:
            # Diferença entre duas temperaturas: fica em K (1 K = 1 °C de diferença)
            return Medida(self._si - outra._si, self._dim, "K", 1.0)
        if outra._desloc:
            raise _erro(
                _t("Não dá pra tirar a temperatura {0} de {1}.", outra, self),
                _t("Dica: o que dá é temperatura - diferença (t - 5 K) ou temperatura - temperatura "
                   "(t2 - t1, que dá a diferença em K)."),
            )
        return Medida(self._si - outra._si, self._dim, self._unidade, self._escala, self._desloc)

    def __rsub__(self, outra):
        self._mesmo_tipo(outra, _t("subtrair"))

    def __neg__(self):
        # -10 °C é dez abaixo do zero da escala dela (não -10 × 273 K)
        return Medida(2 * self._desloc - self._si, self._dim, self._unidade,
                      self._escala, self._desloc)

    def _sem_deslocamento(self, outra, verbo):
        for m in (self, outra):
            if isinstance(m, Medida) and m._desloc:
                raise _erro(
                    _t("Não dá pra {0} a temperatura {1} direto: 0 {2} não é zero de calor.",
                       verbo, m, m._unidade),
                    _t('Dica: converta pra kelvin antes: t.em("K"). Pra média, use '
                       "fuji.unidades.media([t1, t2])."),
                )

    def _combinar(self, outra, sinal):
        self._sem_deslocamento(outra, _t("multiplicar") if sinal == 1 else _t("dividir"))
        if _eh_numero(outra):
            fator = outra if sinal == 1 else 1 / outra
            return Medida(self._si * fator, self._dim, self._unidade, self._escala)
        if not isinstance(outra, Medida):
            return NotImplemented
        dim = _combinar_dim(self._dim, outra._dim, sinal)
        si = self._si * outra._si if sinal == 1 else self._si / outra._si
        if dim == _SEM_DIMENSAO:
            return si
        unidade = _unidade_si(dim)
        return Medida(si, dim, unidade, 1.0)

    def __mul__(self, outra):
        return self._combinar(outra, 1)

    def __rmul__(self, outra):
        return self._combinar(outra, 1)

    def __truediv__(self, outra):
        if _eh_numero(outra) and outra == 0:
            raise _erro(_t("Divisão por zero não é permitida."))
        if isinstance(outra, Medida) and outra._si == 0:
            raise _erro(_t("Divisão por zero: a medida do divisor vale 0 {0}.", outra._unidade))
        return self._combinar(outra, -1)

    def __rtruediv__(self, outra):
        if not _eh_numero(outra):
            return NotImplemented
        self._sem_deslocamento(outra, _t("dividir por"))
        if self._si == 0:
            raise _erro(_t("Divisão por zero: a medida do divisor vale 0 {0}.", self._unidade))
        dim = tuple(-d for d in self._dim)
        unidade = _unidade_si(dim)
        return Medida(outra / self._si, dim, unidade, 1.0)

    def __floordiv__(self, outra):
        """a div b: quantas vezes b cabe inteiro em a (10 m div 3 m == 3)."""
        if not isinstance(outra, Medida) or outra._dim != self._dim or self._desloc or outra._desloc:
            raise _erro(
                _t("div com medida só entre duas medidas do mesmo tipo ({0} div {1}).",
                   self, _formatar(outra)),
                _t("Dica: 10 m div 3 m dá 3 (quantas vezes cabe). Pra dividir uma medida por um "
                   "número, use /."),
            )
        if outra._si == 0:
            raise _erro(_t("Divisão por zero: a medida do divisor vale 0 {0}.", outra._unidade))
        q = self._si / outra._si
        if not _math.isfinite(q):
            raise _erro(_t("O resultado de '{0} div {1}' não é um número inteiro: a conta deu "
                           "infinito (ou indefinido).", self, outra),
                        _t("Dica: confira se alguma das medidas não ficou grande demais."))
        return _piso_sem_ruido(q)

    def __rfloordiv__(self, outra):
        raise _erro(
            _t("div com medida só entre duas medidas do mesmo tipo ({0} div {1}).", _formatar(outra), self),
            _t("Dica: 10 m div 3 m dá 3 (quantas vezes cabe)."),
        )

    # ── comparação ──────────────────────────────────────────────────────
    def __lt__(self, outra):
        self._mesmo_tipo(outra, _t("comparar"))
        return self._si < outra._si

    def __le__(self, outra):
        self._mesmo_tipo(outra, _t("comparar"))
        return self._si <= outra._si

    def __gt__(self, outra):
        self._mesmo_tipo(outra, _t("comparar"))
        return self._si > outra._si

    def __ge__(self, outra):
        self._mesmo_tipo(outra, _t("comparar"))
        return self._si >= outra._si

    def __eq__(self, outra):
        self._mesmo_tipo(outra, _t("comparar"))
        return _math.isclose(self._si, outra._si, rel_tol=1e-9, abs_tol=1e-12)

    def __ne__(self, outra):
        return not self.__eq__(outra)

    # ── operações que não existem para medida ───────────────────────────
    def _nao_existe(self, oque, dica):
        raise _erro(_t("{0} não existe para medidas ({1}).", oque, self), _t("Dica: {0}", dica))

    def __mod__(self, outra):
        self._nao_existe(_t("O resto da divisão (%)"),
                         _t('use m.valor_em("unidade") % n se precisar do resto de um número.'))

    def __rmod__(self, outra):
        self._nao_existe(_t("O resto da divisão (%)"),
                         _t('use m.valor_em("unidade") % n se precisar do resto de um número.'))

    def __pow__(self, expoente):
        """medida ** 2, pelo fuji.math.pow: 3 m ao quadrado é 9 m2."""
        if not _eh_numero(expoente) or not float(expoente).is_integer():
            self._nao_existe(_t("Potência com expoente {0}", _formatar(expoente)),
                             _t("o expoente vai inteiro (2, 3, -1). Pra raiz quadrada, use fuji.math.sqrt."))
        self._sem_deslocamento(self, _t("elevar"))
        n = int(expoente)
        if n == 1:
            return self
        if n < 0 and self._si == 0:
            raise _erro(_t("Divisão por zero: {0} elevado a {1}.", self, n))
        dim = _sem_rad(tuple(d * n for d in self._dim))
        try:
            si = self._si ** n
        except OverflowError:
            raise _erro(_t("{0} elevado a {1} ficou grande demais pra Fuji calcular.", self, n)) from None
        if dim == _SEM_DIMENSAO:
            return si
        return Medida(si, dim, _unidade_si(dim), 1.0)

    def __rpow__(self, base):
        raise _erro(_t("O expoente é um número sem unidade, mas veio {0}.", self),
                    _t("Dica: divida pela unidade antes, ex.: pow(2, t / (1 s))."))

    def raiz(self):
        """Raiz quadrada, pelo fuji.math.sqrt: raiz de 400 m2/s2 é 20 m/s."""
        self._sem_deslocamento(self, _t("tirar a raiz de"))
        if self._si < 0:
            raise _erro(_t("Não existe raiz quadrada de medida negativa ({0}).", self),
                        _t("Dica: confira o sinal das contas que vieram antes."))
        if any(d % 2 for d in self._dim):
            raise _erro(_t("A raiz quadrada de {0} não dá uma unidade que exista.", self),
                        _t("Dica: a raiz pede unidade ao quadrado: raiz de m2 é m, de m2/s2 é m/s. "
                           "Confira se não faltou multiplicar por alguma medida."))
        dim = tuple(d // 2 for d in self._dim)
        return Medida(_math.sqrt(self._si), dim, _unidade_si(dim), 1.0)

    def __floor__(self):
        return self._arredondar(_math.floor)

    def __ceil__(self):
        return self._arredondar(_math.ceil)

    def _arredondar(self, f):
        return Medida(f(self.valor) * self._escala + self._desloc, self._dim, self._unidade,
                      self._escala, self._desloc)

    def __float__(self):
        self._nao_existe(_t("Transformar em número com float()"),
                         _t('use m.valor (na unidade dela) ou m.valor_em("unidade").'))

    def __int__(self):
        self._nao_existe(_t("Transformar em número com int()"),
                         _t('use int(m.valor_em("unidade")).'))

    def __index__(self):
        self._nao_existe(_t("Usar medida como índice ou contagem"),
                         _t('use int(m.valor_em("unidade")).'))

    def __abs__(self):
        return -self if self.valor < 0 else self

    def __round__(self, casas=None):
        v = round(self.valor, casas) if casas is not None else round(self.valor)
        return Medida(v * self._escala + self._desloc, self._dim, self._unidade,
                      self._escala, self._desloc)

    def __hash__(self):
        return hash((round(self._si, 9), self._dim))

    def __str__(self):
        return f"{_formatar(self.valor)} {self._unidade}"

    __repr__ = __str__


def _pegar_unidade(unidade):
    if not isinstance(unidade, str) or unidade not in _UNIDADES:
        raise _erro(
            _t("Unidade '{0}' não existe na Fuji.", unidade),
            _t("Unidades disponíveis: ") + ", ".join(unidades_do_idioma()),
        )
    return _UNIDADES[unidade]


_NOMES_POR_EXTENSO = {
    "mm": _t("milímetro"), "cm": _t("centímetro"), "m": _t("metro"), "km": _t("quilômetro"),
    "g": _t("grama"), "kg": _t("quilograma"), "t": _t("tonelada"),
    "ms": _t("milissegundo"), "s": _t("segundo"), "min": _t("minuto"), "h": _t("hora"),
    "Hz": "hertz", "L": _t("litro"), "N": "newton", "J": "joule", "W": "watt",
    "rad": _t("radiano"), "grau": "grau", "deg": "degree", "rpm": _t("rotação por minuto"),
    "K": "kelvin", "°C": _t("grau Celsius"), "C": _t("grau Celsius"),
    "°F": _t("grau Fahrenheit"), "F": _t("grau Fahrenheit"),
    "mg": _t("miligrama"), "mL": _t("mililitro"), "kN": _t("quilonewton"), "MW": "megawatt",
    "Pa": "pascal", "kPa": _t("quilopascal"), "MPa": _t("megapascal"),
    "A": "ampere", "mA": _t("miliampere"), "V": "volt", "mV": _t("milivolt"), "kV": _t("quilovolt"),
    "kohm": _t("quilo-ohm"), "Ah": _t("ampere-hora"), "mAh": _t("miliampere-hora"),
}


def unidades_do_idioma():
    """As unidades sem o par do outro idioma (grau e deg são a mesma)."""
    fora = ("grau", "grau/s") if EM_INGLES else ("deg", "deg/s")
    return [u for u in _UNIDADES if u not in fora]


def nome_da_unidade(unidade):
    """'t' -> "tonelada (t)"; para as compostas, só o símbolo."""
    nome = _NOMES_POR_EXTENSO.get(unidade)
    return f"{nome} ({unidade})" if nome and nome != unidade else f"'{unidade}'"


def medida(valor, unidade):
    if not _eh_numero(valor):
        raise _erro(
            _t("O valor da medida precisa ser um número, mas veio '{0}'.", valor),
            _t('Exemplo: fuji.unidades.medida(80, "km/h")'),
        )
    escala, dim = _pegar_unidade(unidade)
    desloc = _DESLOCAMENTO.get(unidade, 0.0)
    return Medida(valor * escala + desloc, dim, unidade, escala, desloc)


def _angulo_em_rad(angulo, funcao):
    if not isinstance(angulo, Medida) or angulo._dim != _ANGULO:
        raise _erro(
            _t("{0}() recebe um ângulo, mas veio {1}.", funcao, _formatar(angulo)),
            _t('Exemplo: fuji.unidades.{0}(fuji.unidades.medida(30, "grau"))', funcao),
        )
    return angulo._si


def sen(angulo):
    return _math.sin(_angulo_em_rad(angulo, _t("sen")))


def cos(angulo):
    return _math.cos(_angulo_em_rad(angulo, "cos"))


def tan(angulo):
    return _math.tan(_angulo_em_rad(angulo, "tan"))


def _razao(x, funcao):
    if isinstance(x, Medida):
        raise _erro(
            _t("{0}() recebe um número sem unidade, mas veio {1}.", funcao, x),
            _t("Dica: divida duas medidas do mesmo tipo, ex.: altura / hipotenusa."))
    if not _eh_numero(x):
        raise _erro(_t("{0}() recebe um número, mas veio {1}.", funcao, _formatar(x)))
    return x


def _em_grau(rad):
    escala, dim = _UNIDADES["grau"]
    return Medida(rad, dim, _t("grau"), escala)


def _seno_ou_cosseno(x, funcao):
    x = _razao(x, funcao)
    if not -1 - 1e-12 <= x <= 1 + 1e-12:
        raise _erro(
            _t("{0}() só existe entre -1 e 1, mas veio {1}.", funcao, _formatar(x)),
            _t("Dica: num triângulo, é o cateto dividido pela hipotenusa, que é sempre o lado maior."))
    return max(-1.0, min(1.0, x))


def arcsen(x):
    """O ângulo que tem esse seno, em graus."""
    return _em_grau(_math.asin(_seno_ou_cosseno(x, _t("arcsen"))))


def arccos(x):
    """O ângulo que tem esse cosseno, em graus."""
    return _em_grau(_math.acos(_seno_ou_cosseno(x, "arccos")))


def arctan(x):
    """O ângulo que tem essa tangente, em graus."""
    return _em_grau(_math.atan(_razao(x, "arctan")))


def direcao(x, y):
    """Ângulo do ponto (x, y) visto da origem, de -180 a 180 graus.

    É o que o robô usa pra saber pra onde virar. Ao contrário de arctan(y / x),
    acerta o quadrante e aceita x = 0.
    """
    if isinstance(x, Medida) and isinstance(y, Medida) and x._dim == y._dim:
        x._sem_deslocamento(y, _t("usar em direcao()"))
        return _em_grau(_math.atan2(y._si, x._si))
    if _eh_numero(x) and _eh_numero(y):
        return _em_grau(_math.atan2(y, x))
    raise _erro(
        _t("direcao(x, y) recebe dois números ou duas medidas do mesmo tipo, mas veio {0} e {1}.",
           _formatar(x), _formatar(y)),
        _t("Exemplo: fuji.unidades.direcao(3 m, 4 m)"))


def arco(angulo, raio):
    """Comprimento do arco: ângulo (em rad) vezes o raio."""
    rad = _angulo_em_rad(angulo, _t("arco"))
    if not isinstance(raio, Medida) or raio._dim != _COMPRIMENTO:
        raise _erro(
            _t("O raio do arco precisa ser um comprimento, mas veio {0}.", _formatar(raio)),
            _t('Exemplo: fuji.unidades.arco(fuji.unidades.medida(90, "grau"), '
               'fuji.unidades.medida(2, "m"))'),
        )
    return Medida(rad * raio._si, _COMPRIMENTO, raio._unidade, raio._escala)


def media(itens):
    """Média de números ou de medidas do mesmo tipo (temperatura também)."""
    lista = list(itens) if isinstance(itens, (list, tuple)) else None
    if not lista:
        raise _erro(
            _t("media() recebe uma lista com pelo menos um valor."),
            _t("Exemplo: fuji.unidades.media([20 °C, 30 °C])"),
        )
    if all(_eh_numero(x) for x in lista):
        return sum(lista) / len(lista)
    primeiro = lista[0]
    for x in lista:
        if not isinstance(x, Medida) or not isinstance(primeiro, Medida) or x._dim != primeiro._dim:
            raise _erro(
                _t("media() precisa de valores do mesmo tipo: só números, ou só medidas do mesmo tipo."),
                _t("Veio {0} junto com {1}.", _formatar(primeiro), _formatar(x)),
            )
    si = sum(x._si for x in lista) / len(lista)
    return Medida(si, primeiro._dim, primeiro._unidade, primeiro._escala, primeiro._desloc)


def eh_medida(x):
    return isinstance(x, Medida)


def lista():
    return list(_UNIDADES)


MODULE = {
    "medida": medida,
    "eh_medida": eh_medida,
    "sen": sen,
    "cos": cos,
    "tan": tan,
    "arcsen": arcsen,
    "arccos": arccos,
    "arctan": arctan,
    "direcao": direcao,
    "arco": arco,
    "media": media,
    "lista": lista,
}

_apelidar(globals())          # os nomes em inglês (fuji/idiomas/nomes.py)
