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
recebem ângulo; arco(angulo, raio) dá o comprimento do arco.

Ausência conhecida: temperatura. Celsius e Fahrenheit têm deslocamento
(0 °C não é "zero de calor"), e o modelo daqui só multiplica. Fica para
uma versão futura.

Internamente tudo é guardado no Sistema Internacional (m, kg, s, rad).
"""

import math as _math

# Dimensão = (comprimento, massa, tempo) em expoentes. Ex.: m/s2 = (1, 0, -2, 0)
_UNIDADES = {
    # comprimento
    "mm": (0.001, (1, 0, 0, 0)),
    "cm": (0.01, (1, 0, 0, 0)),
    "m": (1.0, (1, 0, 0, 0)),
    "km": (1000.0, (1, 0, 0, 0)),
    # massa
    "g": (0.001, (0, 1, 0, 0)),
    "kg": (1.0, (0, 1, 0, 0)),
    "t": (1000.0, (0, 1, 0, 0)),
    # tempo
    "ms": (0.001, (0, 0, 1, 0)),
    "s": (1.0, (0, 0, 1, 0)),
    "min": (60.0, (0, 0, 1, 0)),
    "h": (3600.0, (0, 0, 1, 0)),
    # frequência
    "Hz": (1.0, (0, 0, -1, 0)),
    # área e volume
    "m2": (1.0, (2, 0, 0, 0)),
    "cm2": (0.0001, (2, 0, 0, 0)),
    "m3": (1.0, (3, 0, 0, 0)),
    "L": (0.001, (3, 0, 0, 0)),
    # velocidade e aceleração
    "m/s": (1.0, (1, 0, -1, 0)),
    "km/h": (1 / 3.6, (1, 0, -1, 0)),
    "m/s2": (1.0, (1, 0, -2, 0)),
    # força, energia, potência
    "N": (1.0, (1, 1, -2, 0)),
    "J": (1.0, (2, 1, -2, 0)),
    "kJ": (1000.0, (2, 1, -2, 0)),
    "Wh": (3600.0, (2, 1, -2, 0)),
    "kWh": (3_600_000.0, (2, 1, -2, 0)),
    "W": (1.0, (2, 1, -3, 0)),
    "kW": (1000.0, (2, 1, -3, 0)),
    "cv": (735.49875, (2, 1, -3, 0)),
    # ângulo e rotação
    "rad": (1.0, (0, 0, 0, 1)),
    "grau": (_math.pi / 180, (0, 0, 0, 1)),
    "rad/s": (1.0, (0, 0, -1, 1)),
    "grau/s": (_math.pi / 180, (0, 0, -1, 1)),
    "rpm": (2 * _math.pi / 60, (0, 0, -1, 1)),
}

# Unidade SI usada quando uma conta cria uma dimensão nova
_SI_DA_DIMENSAO = {
    (1, 0, 0, 0): "m",
    (0, 1, 0, 0): "kg",
    (0, 0, 1, 0): "s",
    (0, 0, -1, 0): "Hz",
    (2, 0, 0, 0): "m2",
    (3, 0, 0, 0): "m3",
    (1, 0, -1, 0): "m/s",
    (1, 0, -2, 0): "m/s2",
    (1, 1, -2, 0): "N",
    (2, 1, -2, 0): "J",
    (2, 1, -3, 0): "W",
    (0, 0, 0, 1): "rad",
    (0, 0, -1, 1): "rad/s",
}

_NOME_DA_DIMENSAO = {
    (1, 0, 0, 0): "comprimento",
    (0, 1, 0, 0): "massa",
    (0, 0, 1, 0): "tempo",
    (0, 0, -1, 0): "frequência",
    (2, 0, 0, 0): "área",
    (3, 0, 0, 0): "volume",
    (1, 0, -1, 0): "velocidade",
    (1, 0, -2, 0): "aceleração",
    (1, 1, -2, 0): "força",
    (2, 1, -2, 0): "energia",
    (2, 1, -3, 0): "potência",
    (0, 0, 0, 1): "ângulo",
    (0, 0, -1, 1): "velocidade angular",
}

_SEM_DIMENSAO = (0, 0, 0, 0)
_TEMPO = (0, 0, 1, 0)
_ANGULO = (0, 0, 0, 1)
_COMPRIMENTO = (1, 0, 0, 0)


def _erro(*linhas):
    corpo = "\n".join(f"║  {l}" for l in linhas)
    return RuntimeError(
        "\n╔══ ERRO FUJI — Unidades ═══════════════════\n"
        f"{corpo}\n"
        "╚═══════════════════════════════════════════"
    )


def _composta(dim):
    """Escreve uma dimensão sem nome conhecido, ex.: m2·kg/s3."""
    simbolos = ("m", "kg", "s", "rad")
    cima, baixo = [], []
    for simb, exp in zip(simbolos, dim):
        if exp == 0:
            continue
        txt = simb if abs(exp) == 1 else f"{simb}{abs(exp)}"
        (cima if exp > 0 else baixo).append(txt)
    num = "·".join(cima) if cima else "1"
    return num + ("/" + "·".join(baixo) if baixo else "")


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

    __slots__ = ("_si", "_dim", "_unidade", "_escala")

    def __init__(self, si, dim, unidade, escala):
        self._si = float(si)
        self._dim = tuple(dim)
        self._unidade = unidade
        self._escala = escala

    # ── leitura ─────────────────────────────────────────────────────────
    @property
    def valor(self):
        return self._si / self._escala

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
                f"Não dá pra converter {_descrever(self._dim, self._unidade)} "
                f"em {_descrever(dim, unidade)}.",
                "Dica: só dá pra converter entre unidades do mesmo tipo "
                "(ex.: km/h em m/s, min em s).",
            )
        return Medida(self._si, dim, unidade, escala)

    def valor_em(self, unidade):
        return self.em(unidade).valor

    # ── contas ──────────────────────────────────────────────────────────
    def _mesmo_tipo(self, outra, verbo):
        if not isinstance(outra, Medida) and not _eh_numero(outra):
            raise _erro(
                f"Não dá pra {verbo} {_descrever(self._dim, self._unidade)} "
                f"com '{_formatar(outra)}', que não é medida.",
                "Dica: só dá pra fazer isso entre medidas do mesmo tipo.",
            )
        if not isinstance(outra, Medida):
            raise _erro(
                f"Não dá pra {verbo} {_descrever(self._dim, self._unidade)} "
                f"com um número sem unidade ({_formatar(outra)}).",
                f"Dica: escreva a unidade colada no número ({_formatar(outra)} {self._unidade}). "
                f"Se o número vem de uma variável, crie ela já com unidade, ex.: let x = {_formatar(outra)} {self._unidade}.",
            )
        if outra._dim != self._dim:
            raise _erro(
                f"Não dá pra {verbo} {_descrever(self._dim, self._unidade)} "
                f"com {_descrever(outra._dim, outra._unidade)}.",
                "Dica: só dá pra fazer isso com medidas do mesmo tipo. "
                "Confira se a conta faz sentido.",
            )

    def __add__(self, outra):
        self._mesmo_tipo(outra, "somar")
        return Medida(self._si + outra._si, self._dim, self._unidade, self._escala)

    def __radd__(self, outra):
        # Só chega aqui com número + medida (medida + medida usa __add__)
        self._mesmo_tipo(outra, "somar")

    def __sub__(self, outra):
        self._mesmo_tipo(outra, "subtrair")
        return Medida(self._si - outra._si, self._dim, self._unidade, self._escala)

    def __rsub__(self, outra):
        self._mesmo_tipo(outra, "subtrair")

    def __neg__(self):
        return Medida(-self._si, self._dim, self._unidade, self._escala)

    def _combinar(self, outra, sinal):
        if _eh_numero(outra):
            fator = outra if sinal == 1 else 1 / outra
            return Medida(self._si * fator, self._dim, self._unidade, self._escala)
        if not isinstance(outra, Medida):
            return NotImplemented
        dim = tuple(a + sinal * b for a, b in zip(self._dim, outra._dim))
        si = self._si * outra._si if sinal == 1 else self._si / outra._si
        if dim == _SEM_DIMENSAO:
            return si
        unidade = _SI_DA_DIMENSAO.get(dim, _composta(dim))
        return Medida(si, dim, unidade, 1.0)

    def __mul__(self, outra):
        return self._combinar(outra, 1)

    def __rmul__(self, outra):
        return self._combinar(outra, 1)

    def __truediv__(self, outra):
        if _eh_numero(outra) and outra == 0:
            raise _erro("Divisão por zero não é permitida.")
        if isinstance(outra, Medida) and outra._si == 0:
            raise _erro(f"Divisão por zero: a medida do divisor vale 0 {outra._unidade}.")
        return self._combinar(outra, -1)

    def __rtruediv__(self, outra):
        if not _eh_numero(outra):
            return NotImplemented
        if self._si == 0:
            raise _erro(f"Divisão por zero: a medida do divisor vale 0 {self._unidade}.")
        dim = tuple(-d for d in self._dim)
        unidade = _SI_DA_DIMENSAO.get(dim, _composta(dim))
        return Medida(outra / self._si, dim, unidade, 1.0)

    # ── comparação ──────────────────────────────────────────────────────
    def __lt__(self, outra):
        self._mesmo_tipo(outra, "comparar")
        return self._si < outra._si

    def __le__(self, outra):
        self._mesmo_tipo(outra, "comparar")
        return self._si <= outra._si

    def __gt__(self, outra):
        self._mesmo_tipo(outra, "comparar")
        return self._si > outra._si

    def __ge__(self, outra):
        self._mesmo_tipo(outra, "comparar")
        return self._si >= outra._si

    def __eq__(self, outra):
        self._mesmo_tipo(outra, "comparar")
        return _math.isclose(self._si, outra._si, rel_tol=1e-9, abs_tol=1e-12)

    def __ne__(self, outra):
        return not self.__eq__(outra)

    # ── operações que não existem para medida ───────────────────────────
    def _nao_existe(self, oque, dica):
        raise _erro(f"{oque} não existe para medidas ({self}).", f"Dica: {dica}")

    def __mod__(self, outra):
        self._nao_existe("O resto da divisão (%)",
                         "use m.valor_em(\"unidade\") % n se precisar do resto de um número.")

    def __rmod__(self, outra):
        self._nao_existe("O resto da divisão (%)",
                         "use m.valor_em(\"unidade\") % n se precisar do resto de um número.")

    def __pow__(self, outra):
        self._nao_existe("A potência", "multiplique a medida por ela mesma (v * v).")

    __rpow__ = __pow__

    def __float__(self):
        self._nao_existe("Transformar em número com float()",
                         "use m.valor (na unidade dela) ou m.valor_em(\"unidade\").")

    def __int__(self):
        self._nao_existe("Transformar em número com int()",
                         "use int(m.valor_em(\"unidade\")).")

    def __index__(self):
        self._nao_existe("Usar medida como índice ou contagem",
                         "use int(m.valor_em(\"unidade\")).")

    def __abs__(self):
        return Medida(abs(self._si), self._dim, self._unidade, self._escala)

    def __round__(self, casas=None):
        v = round(self.valor, casas) if casas is not None else round(self.valor)
        return Medida(v * self._escala, self._dim, self._unidade, self._escala)

    def __hash__(self):
        return hash((round(self._si, 9), self._dim))

    def __str__(self):
        return f"{_formatar(self.valor)} {self._unidade}"

    __repr__ = __str__


def _pegar_unidade(unidade):
    if not isinstance(unidade, str) or unidade not in _UNIDADES:
        raise _erro(
            f"Unidade '{unidade}' não existe na Fuji.",
            "Unidades disponíveis: " + ", ".join(_UNIDADES),
        )
    return _UNIDADES[unidade]


_NOMES_POR_EXTENSO = {
    "mm": "milímetro", "cm": "centímetro", "m": "metro", "km": "quilômetro",
    "g": "grama", "kg": "quilograma", "t": "tonelada",
    "ms": "milissegundo", "s": "segundo", "min": "minuto", "h": "hora",
    "Hz": "hertz", "L": "litro", "N": "newton", "J": "joule", "W": "watt",
    "rad": "radiano", "grau": "grau", "rpm": "rotação por minuto",
}


def nome_da_unidade(unidade):
    """'t' -> "tonelada (t)"; para as compostas, só o símbolo."""
    nome = _NOMES_POR_EXTENSO.get(unidade)
    return f"{nome} ({unidade})" if nome and nome != unidade else f"'{unidade}'"


def medida(valor, unidade):
    if not _eh_numero(valor):
        raise _erro(
            f"O valor da medida precisa ser um número, mas veio '{valor}'.",
            "Exemplo: fuji.unidades.medida(80, \"km/h\")",
        )
    escala, dim = _pegar_unidade(unidade)
    return Medida(valor * escala, dim, unidade, escala)


def _angulo_em_rad(angulo, funcao):
    if not isinstance(angulo, Medida) or angulo._dim != _ANGULO:
        raise _erro(
            f"{funcao}() recebe um ângulo, mas veio {_formatar(angulo)}.",
            f"Exemplo: fuji.unidades.{funcao}(fuji.unidades.medida(30, \"grau\"))",
        )
    return angulo._si


def sen(angulo):
    return _math.sin(_angulo_em_rad(angulo, "sen"))


def cos(angulo):
    return _math.cos(_angulo_em_rad(angulo, "cos"))


def tan(angulo):
    return _math.tan(_angulo_em_rad(angulo, "tan"))


def arco(angulo, raio):
    """Comprimento do arco: ângulo (em rad) vezes o raio."""
    rad = _angulo_em_rad(angulo, "arco")
    if not isinstance(raio, Medida) or raio._dim != _COMPRIMENTO:
        raise _erro(
            f"O raio do arco precisa ser um comprimento, mas veio {_formatar(raio)}.",
            "Exemplo: fuji.unidades.arco(fuji.unidades.medida(90, \"grau\"), "
            "fuji.unidades.medida(2, \"m\"))",
        )
    return Medida(rad * raio._si, _COMPRIMENTO, raio._unidade, raio._escala)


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
    "arco": arco,
    "lista": lista,
}
