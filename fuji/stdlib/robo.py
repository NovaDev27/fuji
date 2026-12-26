"""
fuji/stdlib/robo.py — Robô simulado (objetivo: robótica)

Um robô de duas rodas (tração diferencial, igual a robô aspirador e carrinho
de Arduino) andando numa arena 2D com paredes e caixas. Você programa o
controle em Fuji, a física roda aqui, e no fim sai uma animação em HTML.

Uso no Fuji:
    import fuji.robo as robo

    let arena = robo.arena(3 m, 2 m)          // paredes em volta
    arena.caixa(1.2 m, 0.6 m, 0.4 m, 0.8 m)   // x, y, largura, altura
    arena.alvo(2.6 m, 1.6 m)

    let r = robo.robo(arena, 0.3 m, 0.3 m, 0 grau)
    while r.tempo < 30 s and not r.chegou and not r.bateu {
        if r.distancia() < 40 cm {
            r.rodas(-0.1 m/s, 0.1 m/s)        // gira no lugar
        } else {
            r.rodas(0.3 m/s, 0.3 m/s)         // em frente
        }
        r.passo(100 ms)
    }
    print(robo.conferir(r))                   // Ok("Chegou ...") ou Err("Bateu ...")
    r.animar("robo.html")                     // abra no navegador

Regras:
  - Tudo que é físico entra com unidade: velocidade das rodas em m/s,
    tempo em s/ms, posição em m/cm, ângulo em grau/rad. Número solto dá
    erro com dica, porque é assim que robô de verdade se perde.
  - Coordenadas: x pra direita, y pra cima, origem no canto de baixo à
    esquerda. Direção 0 grau = olhando pra direita, 90 grau = pra cima.
  - Cada roda vai de -0.5 m/s a 0.5 m/s. Pedir mais satura no limite (motor
    de verdade também tem máximo) e r.saturou fica true.
  - Encostou em parede ou caixa: o robô para ali e r.bateu fica true.
  - O sensor de distância é um ultrassom: mede de 0 a 2 m a partir da
    frente do robô, sem ruído (simulação limpa, de propósito). É um raio
    só; o ultrassom de verdade é um cone de uns 15 a 30 graus e enxerga
    coisa que este não vê.
  - Sensores (o que um robô de verdade teria): distancia() e bussola().
    Verdade da simulação (gabarito, pra conferir e depurar): x, y,
    odometro, angulo_ate_alvo() e distancia_ate_alvo(). Robô de verdade
    não sabe onde está nem onde está o alvo sem GPS, câmera ou mapa.

O que NÃO é:
  - Não é tempo real nem roda em microcontrolador. É um simulador para
    aprender controle e testar a lógica antes de ir pro hardware.
  - Não simula escorregamento, inércia do motor nem ruído de sensor.
"""

import html as _html
import json as _json
import math as _math
import os as _os

from ..idiomas import EM_INGLES, t as _t
from ..idiomas.nomes import apelidar as _apelidar
from fuji.interpreter import FujiOk, FujiErr
from fuji.stdlib.unidades import Medida, medida as _medida

from fuji.stdlib.unidades import _COMPRIMENTO, _TEMPO, _VELOCIDADE, _ANGULO

RAIO = 0.10            # m — o robô é um círculo de 20 cm
ENTRE_RODAS = 0.18     # m
VEL_MAX = 0.5          # m/s por roda
ALCANCE = 2.0          # m — alcance do sensor de distância
RAIO_ALVO = 0.15       # m
_SUBPASSO = 0.01       # s — a física anda em passos de 10 ms
_GRAVAR_A_CADA = 0.05  # s — um quadro da animação a cada 50 ms
_MAX_QUADROS = 40_000  # ~33 minutos simulados


def _erro(*linhas):
    corpo = "\n".join(f"║  {l}" for l in linhas)
    return RuntimeError(
        _t("\n"
           "╔══ ERRO FUJI — Robô ═══════════════════════\n"
           "{0}\n"
           "╚═══════════════════════════════════════════", corpo)
    )


def _si(valor, dim, nome, exemplo):
    """Converte uma Medida do tipo certo em float SI, ou explica o erro."""
    if isinstance(valor, Medida):
        if valor._dim == dim:
            return float(valor._si)
        raise _erro(
            _t("'{0}' precisa ser {1}, mas veio {2} ({3}).", nome, _TIPO[dim], valor, valor.tipo),
            _t("Exemplo: {0}", exemplo),
        )
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        raise _erro(
            _t("'{0}' veio como número sem unidade ({1}).", nome, valor),
            _t("No robô tudo que é físico leva unidade. Exemplo: {0}", exemplo),
        )
    raise _erro(_t("'{0}' precisa ser {1}, mas veio '{2}'.", nome, _TIPO[dim], valor),
                _t("Exemplo: {0}", exemplo))


_TIPO = {
    _COMPRIMENTO: _t("um comprimento"),
    _TEMPO: _t("um tempo"),
    _VELOCIDADE: _t("uma velocidade"),
    _ANGULO: _t("um ângulo"),
}


def _m(x):
    return _medida(round(x, 4), "m")


def _normalizar(a):
    """Ângulo em rad para o intervalo (-pi, pi]."""
    a = (a + _math.pi) % (2 * _math.pi) - _math.pi
    return _math.pi if a == -_math.pi else a


def _dist_ponto_segmento(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    comp2 = dx * dx + dy * dy
    t = 0.0 if comp2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / comp2))
    cx, cy = ax + t * dx, ay + t * dy
    return _math.hypot(px - cx, py - cy)


def _raio_bate(ox, oy, ux, uy, ax, ay, bx, by):
    """Distância ao longo do raio (ox,oy)+t(ux,uy) até o segmento AB, ou None."""
    ex, ey = bx - ax, by - ay
    den = ux * ey - uy * ex
    if abs(den) < 1e-12:
        return None
    wx, wy = ax - ox, ay - oy
    t = (wx * ey - wy * ex) / den
    s = (wx * uy - wy * ux) / den
    if t >= 0 and 0 <= s <= 1:
        return t
    return None


# ── Arena ────────────────────────────────────────────────────────────────────

class Arena:
    def __init__(self, largura, altura):
        self.largura_m = _si(largura, _COMPRIMENTO, _t("largura"), _t("robo.arena(3 m, 2 m)"))
        self.altura_m = _si(altura, _COMPRIMENTO, _t("altura"), _t("robo.arena(3 m, 2 m)"))
        if self.largura_m <= 2 * RAIO or self.altura_m <= 2 * RAIO:
            raise _erro(_t("A arena é menor que o robô (ele tem 20 cm de diâmetro)."))
        if self.largura_m > 50 or self.altura_m > 50:
            raise _erro(_t("Arena de até 50 m x 50 m."))
        w, h = self.largura_m, self.altura_m
        self._segmentos = [(0, 0, w, 0), (w, 0, w, h), (w, h, 0, h), (0, h, 0, 0)]
        self._caixas = []
        self._paredes = []
        self._alvo = None

    @property
    def largura(self):
        return _m(self.largura_m)

    @property
    def altura(self):
        return _m(self.altura_m)

    def parede(self, x1, y1, x2, y2):
        ex = _t("arena.parede(1 m, 0 m, 1 m, 1.5 m)")
        p = tuple(_si(v, _COMPRIMENTO, n, ex) for v, n in
                  ((x1, "x1"), (y1, "y1"), (x2, "x2"), (y2, "y2")))
        self._paredes.append(p)
        self._segmentos.append(p)

    def caixa(self, x, y, largura, altura):
        ex = _t("arena.caixa(1 m, 0.5 m, 40 cm, 40 cm)  // canto de baixo à esquerda, largura, altura")
        x = _si(x, _COMPRIMENTO, "x", ex)
        y = _si(y, _COMPRIMENTO, "y", ex)
        w = _si(largura, _COMPRIMENTO, _t("largura"), ex)
        h = _si(altura, _COMPRIMENTO, _t("altura"), ex)
        if w <= 0 or h <= 0:
            raise _erro(_t("Largura e altura da caixa precisam ser maiores que zero."))
        if self._alvo and x <= self._alvo[0] <= x + w and y <= self._alvo[1] <= y + h:
            raise _erro(_t("Essa caixa cobre o alvo em ({0} m, {1} m): o robô nunca ia chegar.",
                           format(self._alvo[0], "g"), format(self._alvo[1], "g")), _t("Mude a caixa ou o alvo de lugar."))
        self._caixas.append((x, y, w, h))
        self._segmentos += [(x, y, x + w, y), (x + w, y, x + w, y + h),
                            (x + w, y + h, x, y + h), (x, y + h, x, y)]

    def alvo(self, x, y):
        ex = _t("arena.alvo(2.5 m, 1.5 m)")
        ax, ay = _si(x, _COMPRIMENTO, "x", ex), _si(y, _COMPRIMENTO, "y", ex)
        if not (0 < ax < self.largura_m and 0 < ay < self.altura_m):
            raise _erro(_t("O alvo em ({0} m, {1} m) está fora da arena ({2} m x {3} m).",
                           format(ax, "g"), format(ay, "g"), format(self.largura_m, "g"), format(self.altura_m, "g")),
                        _t("x vai de 0 até a largura e y de 0 até a altura."))
        for cx, cy, w, h in self._caixas:
            if cx <= ax <= cx + w and cy <= ay <= cy + h:
                raise _erro(_t("O alvo em ({0} m, {1} m) está dentro de uma caixa: o robô nunca ia "
                               "chegar.", format(ax, "g"), format(ay, "g")), _t("Mude o alvo ou a caixa de lugar."))
        self._alvo = (ax, ay)

    def _livre(self, x, y):
        if not (RAIO <= x <= self.largura_m - RAIO and RAIO <= y <= self.altura_m - RAIO):
            return False
        for cx, cy, w, h in self._caixas:
            if cx <= x <= cx + w and cy <= y <= cy + h:
                return False
        return all(_dist_ponto_segmento(x, y, *s) >= RAIO for s in self._segmentos)

    def __str__(self):
        return _t("Arena({0} m x {1} m, {2} caixas)",
                  format(self.largura_m, "g"), format(self.altura_m, "g"), len(self._caixas))

    __repr__ = __str__


# ── Robô ─────────────────────────────────────────────────────────────────────

class Robo:
    def __init__(self, arena, x, y, direcao):
        if not isinstance(arena, Arena):
            raise _erro(_t("O primeiro argumento de robo.robo é a arena."),
                        _t("Exemplo: let r = robo.robo(arena, 0.3 m, 0.3 m, 0 grau)"))
        ex = _t("robo.robo(arena, 0.3 m, 0.3 m, 0 grau)")
        self._arena = arena
        self._x = _si(x, _COMPRIMENTO, "x", ex)
        self._y = _si(y, _COMPRIMENTO, "y", ex)
        self._th = _normalizar(_si(direcao, _ANGULO, _t("direção"), ex))
        if not arena._livre(self._x, self._y):
            raise _erro(_t("O robô começa encostado em algo em ({0} m, {1} m).",
                           format(self._x, "g"), format(self._y, "g")),
                        _t("Ele é um círculo de 20 cm: deixe pelo menos 10 cm até parede e caixa."))
        self._ve = 0.0
        self._vd = 0.0
        self._t = 0.0
        self._odometro = 0.0
        self.bateu = False
        self.chegou = False
        self.saturou = False
        self._onde_bateu = None
        self._quando_chegou = None
        self._prox_quadro = 0.0
        self._quadros = []
        self._quadros_cortados = False
        alvo = arena._alvo
        if alvo and _math.hypot(alvo[0] - self._x, alvo[1] - self._y) <= RAIO_ALVO:
            self.chegou = True
            self._quando_chegou = 0.0
        self._gravar()

    # ── leitura ──
    @property
    def x(self):
        return _m(self._x)

    @property
    def y(self):
        return _m(self._y)

    @property
    def tempo(self):
        return _medida(round(self._t, 4), "s")

    @property
    def odometro(self):
        return _m(self._odometro)

    def bussola(self):
        """Direção do robô, de 0 a 360 grau (0 = direita, 90 = cima)."""
        return _medida(round(_math.degrees(self._th) % 360, 3), _t("grau"))

    def distancia(self, angulo=None):
        """Ultrassom: distância livre à frente (ou no ângulo dado, relativo à frente)."""
        rel = 0.0 if angulo is None else _si(
            angulo, _ANGULO, _t("ângulo do sensor"), _t("r.distancia(-90 grau)  // olha pra direita"))
        return _m(self._ler_sensor(self._th + rel))

    def angulo_ate_alvo(self):
        """Quanto o robô precisa girar pra encarar o alvo, de -180 a 180 grau.

        Positivo = alvo à esquerda, negativo = à direita.
        """
        if self._arena._alvo is None:
            raise _erro(_t("A arena não tem alvo."), _t("Crie com arena.alvo(2.5 m, 1.5 m)"))
        ax, ay = self._arena._alvo
        rel = _normalizar(_math.atan2(ay - self._y, ax - self._x) - self._th)
        return _medida(round(_math.degrees(rel), 3), _t("grau"))

    def distancia_ate_alvo(self):
        if self._arena._alvo is None:
            raise _erro(_t("A arena não tem alvo."), _t("Crie com arena.alvo(2.5 m, 1.5 m)"))
        ax, ay = self._arena._alvo
        return _m(_math.hypot(ax - self._x, ay - self._y))

    # ── comando ──
    def rodas(self, esquerda, direita):
        ex = _t("r.rodas(0.3 m/s, 0.3 m/s)")
        ve = _si(esquerda, _VELOCIDADE, _t("roda esquerda"), ex)
        vd = _si(direita, _VELOCIDADE, _t("roda direita"), ex)
        if abs(ve) > VEL_MAX or abs(vd) > VEL_MAX:
            self.saturou = True
        self._ve = max(-VEL_MAX, min(VEL_MAX, ve))
        self._vd = max(-VEL_MAX, min(VEL_MAX, vd))

    def parar(self):
        self._ve = self._vd = 0.0

    def passo(self, dt):
        """Avança a física pelo tempo dt (ex.: 100 ms), em subpassos de 10 ms."""
        segundos = _si(dt, _TEMPO, "dt", _t("r.passo(100 ms)"))
        if segundos <= 0:
            raise _erro(_t("O dt precisa ser maior que zero, mas veio {0}.", dt))
        if segundos > 1.0:
            raise _erro(_t("dt de {0} é grande demais: o robô andaria às cegas.", dt),
                        _t("Use até 1 s por passo; 50 ms a 200 ms é o comum."))
        fim = self._t + segundos
        while self._t < fim - 1e-9:
            h = min(_SUBPASSO, fim - self._t)
            self._integrar(h)
            self._t += h
            if self._t + 1e-9 >= self._prox_quadro:
                self._gravar()
        self._gravar(forcar=True)

    def _integrar(self, h):
        if self.bateu:
            return
        v = (self._ve + self._vd) / 2
        w = (self._vd - self._ve) / ENTRE_RODAS
        nx = self._x + v * _math.cos(self._th + w * h / 2) * h
        ny = self._y + v * _math.sin(self._th + w * h / 2) * h
        nth = _normalizar(self._th + w * h)
        if not self._arena._livre(nx, ny):
            self.bateu = True
            self._onde_bateu = (self._x, self._y, self._t)
            self._ve = self._vd = 0.0
            return
        self._odometro += _math.hypot(nx - self._x, ny - self._y)
        self._x, self._y, self._th = nx, ny, nth
        alvo = self._arena._alvo
        if alvo and not self.chegou and _math.hypot(alvo[0] - nx, alvo[1] - ny) <= RAIO_ALVO:
            self.chegou = True
            self._quando_chegou = self._t + h

    def _ler_sensor(self, direcao):
        ux, uy = _math.cos(direcao), _math.sin(direcao)
        menor = None
        for s in self._arena._segmentos:
            t = _raio_bate(self._x, self._y, ux, uy, *s)
            if t is not None and (menor is None or t < menor):
                menor = t
        if menor is None:
            return ALCANCE
        return max(0.0, min(ALCANCE, menor - RAIO))

    def _gravar(self, forcar=False):
        if len(self._quadros) >= _MAX_QUADROS:
            self._quadros_cortados = True
            return
        if self._quadros and self._quadros[-1][0] == round(self._t, 3):
            if not forcar:
                return
            self._quadros.pop()
        self._quadros.append((round(self._t, 3), round(self._x, 4), round(self._y, 4),
                              round(self._th, 4), round(self._ler_sensor(self._th), 3),
                              round(self._ve, 3), round(self._vd, 3)))
        self._prox_quadro = self._t + _GRAVAR_A_CADA

    # ── saída ──
    def resumo(self):
        andou = _t("andou {0} m", format(self._odometro, ".2f"))
        if self.bateu:
            bx, by, bt = self._onde_bateu
            return _t("Bateu em ({0} m, {1} m) aos {2} s, {3}",
                      format(bx, ".2f"), format(by, ".2f"), format(bt, ".1f"), andou)
        if self.chegou:
            return _t("Chegou no alvo aos {0} s, {1}", format(self._quando_chegou, ".1f"), andou)
        return _t("Não chegou no alvo em {0} s, {1}", format(self._t, ".1f"), andou)

    def animar(self, caminho=_t("robo.html")):
        """Grava uma animação HTML do percurso e devolve o caminho do arquivo."""
        if not isinstance(caminho, str) or not caminho.endswith(".html"):
            raise _erro(_t("O arquivo da animação precisa terminar em .html"),
                        _t('Exemplo: r.animar("robo.html")'))
        a = self._arena
        dados = {
            "w": a.largura_m, "h": a.altura_m,
            "caixas": a._caixas, "paredes": a._paredes, "alvo": a._alvo,
            "raio": RAIO, "raioAlvo": RAIO_ALVO,
            "quadros": self._quadros, "resumo": self.resumo(),
            "status": "bateu" if self.bateu else ("chegou" if self.chegou else "andando"),
            "aviso": (_t("A animação mostra só os primeiros {0} minutos simulados; o resumo acima "
                         "vale pra simulação inteira.", format(_MAX_QUADROS * _GRAVAR_A_CADA / 60, ".0f")))
                     if self._quadros_cortados else "",
        }
        pasta = _os.path.dirname(_os.path.abspath(caminho))
        _os.makedirs(pasta, exist_ok=True)
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(_pagina().replace("__TITULO__", _html.escape(self.resumo()))
                    .replace("__DADOS__", _json.dumps(dados, separators=(",", ":"), ensure_ascii=False)
                             .replace("</", "<\\/")))
        return _os.path.abspath(caminho)

    def __str__(self):
        return (_t("Robo(x={0} m, y={1} m, direção={2} grau)",
                   format(self._x, ".2f"), format(self._y, ".2f"), format(_math.degrees(self._th) % 360, ".0f")))

    __repr__ = __str__


def arena(largura, altura):
    return Arena(largura, altura)


def robo(arena_, x, y, direcao):
    return Robo(arena_, x, y, direcao)


def conferir(r):
    """Ok(resumo) se chegou no alvo sem bater; Err(resumo) se não."""
    if not isinstance(r, Robo):
        raise _erro(_t("robo.conferir recebe um robô."), _t("Exemplo: robo.conferir(r)"))
    if r._arena._alvo is None:
        raise _erro(_t("A arena não tem alvo, então não tem o que conferir."),
                    _t("Crie com arena.alvo(2.5 m, 1.5 m) antes de criar o robô."))
    if r.chegou and not r.bateu:
        return FujiOk(r.resumo())
    return FujiErr(r.resumo())


_PAGINA = r"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Fuji · robô — __TITULO__</title>
<style>
  :root{--fundo:#0f1419;--painel:#171d24;--linha:#2a333d;--texto:#e6e9ec;--fraco:#8a96a3;
        --robo:#4fb3ff;--alvo:#3ecf8e;--caixa:#3a4552;--rastro:#4fb3ff55;--erro:#ff6b6b;--raio:#ffd166}
  *{box-sizing:border-box}
  body{margin:0;background:var(--fundo);color:var(--texto);font:15px/1.4 system-ui,sans-serif;
       display:flex;flex-direction:column;align-items:center;gap:12px;padding:20px}
  h1{font-size:17px;font-weight:600;margin:0}
  #status{font-size:14px;color:var(--fraco)}
  #aviso{font-size:13px;color:var(--raio)} #aviso:empty{display:none}
  #status.chegou{color:var(--alvo)} #status.bateu{color:var(--erro)}
  canvas{background:var(--painel);border:1px solid var(--linha);border-radius:8px;max-width:100%}
  .barra{display:flex;gap:10px;align-items:center;flex-wrap:wrap;justify-content:center}
  button{background:var(--painel);color:var(--texto);border:1px solid var(--linha);border-radius:6px;
         padding:6px 14px;font:inherit;cursor:pointer} button:hover{border-color:var(--robo)}
  input[type=range]{width:min(520px,70vw)}
  .info{font:13px ui-monospace,monospace;color:var(--fraco);min-width:330px;text-align:center}
</style></head><body>
<h1>Fuji · robô</h1>
<div id="status"></div>
<div id="aviso"></div>
<canvas id="c"></canvas>
<div class="barra">
  <button id="play">⏸ pausar</button><button id="vel">1x</button><button id="volta">↺ do começo</button>
</div>
<input id="linha" type="range" min="0" value="0">
<div class="info" id="info"></div>
<script>
const D=__DADOS__;
const c=document.getElementById('c'),g=c.getContext('2d');
let esc=0;
// Num quadro (iframe) recém-aberto a janela pode ainda ter largura 0: espera.
function medir(){
  const larg=Math.min(900,window.innerWidth-40);
  if(larg<=0) return false;
  esc=Math.min(larg/D.w,560/D.h);
  const dpr=window.devicePixelRatio||1;
  c.width=D.w*esc*dpr; c.height=D.h*esc*dpr; c.style.width=D.w*esc+'px'; c.style.height=D.h*esc+'px';
  g.setTransform(dpr,0,0,dpr,0,0);
  return true;
}
const X=x=>x*esc, Y=y=>(D.h-y)*esc;
const st=document.getElementById('status'); st.textContent=D.resumo; st.className=D.status;
document.getElementById('aviso').textContent=D.aviso;
const linha=document.getElementById('linha'); linha.max=D.quadros.length-1;
let i=0,tocando=true,vel=1,acum=0,ultimo=null;
const css=n=>getComputedStyle(document.documentElement).getPropertyValue(n);
function desenhar(){
  if(!esc&&!medir()) return;
  g.clearRect(0,0,D.w*esc,D.h*esc);
  g.strokeStyle=css('--linha'); g.lineWidth=1;
  for(let x=0;x<=D.w+1e-9;x+=0.5){g.beginPath();g.moveTo(X(x),0);g.lineTo(X(x),D.h*esc);g.stroke()}
  for(let y=0;y<=D.h+1e-9;y+=0.5){g.beginPath();g.moveTo(0,Y(y));g.lineTo(D.w*esc,Y(y));g.stroke()}
  g.fillStyle=css('--caixa'); for(const [x,y,w,h] of D.caixas) g.fillRect(X(x),Y(y+h),w*esc,h*esc);
  g.strokeStyle=css('--caixa'); g.lineWidth=6; g.lineCap='round';
  for(const [a,b,c2,d] of D.paredes){g.beginPath();g.moveTo(X(a),Y(b));g.lineTo(X(c2),Y(d));g.stroke()}
  if(D.alvo){g.fillStyle=css('--alvo')+'33';g.strokeStyle=css('--alvo');g.lineWidth=2;
    g.beginPath();g.arc(X(D.alvo[0]),Y(D.alvo[1]),D.raioAlvo*esc,0,7);g.fill();g.stroke()}
  g.strokeStyle=css('--rastro'); g.lineWidth=2; g.beginPath();
  for(let k=0;k<=i;k++){const q=D.quadros[k]; k?g.lineTo(X(q[1]),Y(q[2])):g.moveTo(X(q[1]),Y(q[2]))} g.stroke();
  const [t,x,y,th,s,ve,vd]=D.quadros[i];
  const fx=x+Math.cos(th)*D.raio, fy=y+Math.sin(th)*D.raio;
  g.strokeStyle=css('--raio'); g.setLineDash([4,4]); g.lineWidth=1.5; g.beginPath();
  g.moveTo(X(fx),Y(fy)); g.lineTo(X(fx+Math.cos(th)*s),Y(fy+Math.sin(th)*s)); g.stroke(); g.setLineDash([]);
  const bateu=D.status==='bateu'&&i===D.quadros.length-1;
  g.fillStyle=bateu?css('--erro'):css('--robo');
  g.beginPath(); g.arc(X(x),Y(y),D.raio*esc,0,7); g.fill();
  g.strokeStyle=css('--fundo'); g.lineWidth=3; g.beginPath(); g.moveTo(X(x),Y(y)); g.lineTo(X(fx),Y(fy)); g.stroke();
  linha.value=i;
  document.getElementById('info').textContent=
    `t ${t.toFixed(2)} s · x ${x.toFixed(2)} m · y ${y.toFixed(2)} m · ${((th*180/Math.PI)%360+360)%360|0}° · sensor ${s.toFixed(2)} m · rodas ${ve} / ${vd} m/s`;
}
function quadro(ts){
  if(!esc){desenhar(); requestAnimationFrame(quadro); return}
  if(ultimo===null) ultimo=ts; const dt=(ts-ultimo)/1000; ultimo=ts;
  if(tocando&&i<D.quadros.length-1){acum+=dt*vel;
    while(i<D.quadros.length-1&&D.quadros[i+1][0]-D.quadros[i][0]<=acum){acum-=D.quadros[i+1][0]-D.quadros[i][0];i++}
    desenhar();}
  requestAnimationFrame(quadro);
}
document.getElementById('play').onclick=e=>{tocando=!tocando;e.target.textContent=tocando?'⏸ pausar':'▶ tocar'};
document.getElementById('vel').onclick=e=>{vel=vel>=8?1:vel*2;e.target.textContent=vel+'x'};
document.getElementById('volta').onclick=()=>{i=0;acum=0;desenhar()};
linha.oninput=()=>{i=+linha.value;acum=0;desenhar()};
window.addEventListener('resize',()=>{if(medir()) desenhar()});
desenhar(); requestAnimationFrame(quadro);
</script></body></html>
"""

# (em português, em inglês): os textos que aparecem na página da animação
_TEXTOS_DA_PAGINA = (
    ('lang="pt-BR"', 'lang="en"'), ("Fuji · robô", "Fuji · robot"), ("⏸ pausar", "⏸ pause"),
    ("▶ tocar", "▶ play"), ("↺ do começo", "↺ restart"), ("· rodas ", "· wheels "),
)


def _pagina():
    pagina = _PAGINA
    if EM_INGLES:
        for portugues, ingles in _TEXTOS_DA_PAGINA:
            pagina = pagina.replace(portugues, ingles)
    return pagina


MODULE = {
    "arena": arena,
    "robo": robo,
    "conferir": conferir,
    "VEL_MAX": _medida(VEL_MAX, "m/s"),
    "ALCANCE": _medida(ALCANCE, "m"),
}

_apelidar(globals())          # os nomes em inglês (fuji/idiomas/nomes.py)
