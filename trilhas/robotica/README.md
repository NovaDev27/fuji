# Trilha Robótica: programe um robô e veja ele andar

> **Antes desta trilha:** de preferência a [Trilha Engenharia](../engenharia/README.md),
> que explica unidades e PID. A sintaxe toda está em
> [Fuji em uma página](../../docs/referencia.md).
> Nunca programou? Comece por [Primeiros passos](../../docs/primeiros-passos.md).

Um robô de duas rodas (o mesmo esquema de robô aspirador e de carrinho de
Arduino) numa arena com paredes e caixas. Você escreve o controle em Fuji, a
física roda por baixo e no fim sai uma animação que abre no navegador.

```fuji
import fuji.robo as robo

let arena = robo.arena(3 m, 2 m)
arena.caixa(1.2 m, 0.6 m, 40 cm, 80 cm)
arena.alvo(2.6 m, 1.6 m)

let r = robo.robo(arena, 0.3 m, 0.3 m, 0 grau)
r.rodas(0.3 m/s, 0.3 m/s)
r.passo(100 ms)
print(r.distancia())          // quanto falta até bater, pelo ultrassom
```

Repare: **tudo que é físico leva unidade**. `r.rodas(0.3, 0.3)` dá erro e
explica por quê, porque em robô de verdade um número sem unidade é bug
esperando pra acontecer.

## O que tem aqui

| Arquivo | O que é |
|---|---|
| `exemplos/ir-ao-alvo.fj` | Missão 1: um PID aponta o robô pro alvo e os sensores dos lados desviam de duas caixas. |
| `exemplos/seguir-parede.fj` | Missão 2: um corredor em U. O robô não sabe onde está o alvo, só segue a parede da esquerda com um PID no sensor da diagonal (só sensor, sem gabarito). |
| `exemplos/robotica_tests.fj` | 12 testes nativos: unidade no número, movimento, sensor, batida, saturação e alvo. |

Para rodar, na pasta `fuji` com o ambiente virtual ativado:

```bash
fuji trilhas/robotica/exemplos/ir-ao-alvo.fj
# Ok("Chegou no alvo aos 16.0 s, andou 4.02 m")
# animação: .../ir-ao-alvo.html      <- abra no navegador

fuji --test trilhas/robotica/exemplos
# 1 suites, 12 casos, 0 falhas
```

A animação é um arquivo HTML que funciona sem internet. Tem play, pausa,
velocidade (1x a 8x) e uma linha do tempo, e mostra o rastro, o feixe do
sensor e a posição, a direção e a velocidade de cada roda a cada instante.

## A API

**Arena**
- `robo.arena(largura, altura)` cria a arena já com as quatro paredes em volta (até 50 m x 50 m).
- `arena.caixa(x, y, largura, altura)` põe um obstáculo; `x, y` é o canto de baixo à esquerda.
- `arena.parede(x1, y1, x2, y2)` põe uma parede fina entre dois pontos.
- `arena.alvo(x, y)` marca o alvo (raio de 15 cm).

O alvo precisa ficar dentro da arena e fora das caixas; se não, a Fuji avisa
na hora, em vez de deixar o robô procurando um alvo impossível.

**Robô** (círculo de 20 cm, rodas a 18 cm uma da outra)
- `robo.robo(arena, x, y, direcao)` cria o robô. Se ele nascer encostado em algo, dá erro.
- `r.rodas(esquerda, direita)` define a velocidade de cada roda, de -0.5 m/s a 0.5 m/s. Acima disso satura no limite e `r.saturou` vira `true`.
- `r.parar()` zera as duas rodas.
- `r.passo(dt)` avança a física (até 1 s por vez; o comum é 50 a 200 ms).

**Sensores: o que um robô de verdade também teria**
- `r.distancia()` é o ultrassom da frente: de 0 a 2 m, medido a partir da frente do robô.
- `r.distancia(-90 grau)` aponta o sensor pra outro lado (positivo = esquerda).
- `r.bussola()` dá a direção do robô de 0 a 360 grau.
- `r.bateu`: o para-choque. Encostou em algo, o robô para e não anda mais.

**Verdade da simulação: o gabarito, pra conferir e depurar**

Um robô de verdade **não sabe** onde está nem onde está o alvo, a menos que
tenha GPS, câmera ou mapa. Estas funções são a simulação contando a resposta.
Usar no começo ajuda a aprender (a missão 1 usa `angulo_ate_alvo`); um
controle que depende delas ainda não está pronto pro robô de verdade.
- `r.x`, `r.y`: a posição exata.
- `r.angulo_ate_alvo()`: quanto girar pra encarar o alvo, de -180 a 180 grau (positivo = esquerda).
- `r.distancia_ate_alvo()`, `r.odometro` (quanto andou) e `r.tempo`.
- `r.chegou` e `robo.conferir(r)`, que devolve `Ok("Chegou no alvo aos ...")` ou `Err("Bateu em ...")`.
- `r.animar("arquivo.html")` grava a animação e devolve o caminho do arquivo. Ela guarda até ~33 minutos simulados; passou disso, a página avisa.

**Coordenadas:** `x` cresce pra direita, `y` pra cima, a origem fica no canto
de baixo à esquerda. Direção `0 grau` é olhando pra direita e `90 grau` é pra
cima.

## Limites (de frente)

- É **simulação**. Não roda em microcontrolador e não é tempo real.
- A física é a ideal: sem escorregar, sem inércia de motor, **sem ruído de
  sensor**. O ultrassom é um raio só; o de verdade é um cone de uns 15 a 30
  graus e enxerga quina e obstáculo de lado que este não vê. Um robô de verdade erra mais, e um controle que só funciona na
  simulação limpa ainda não está pronto.
- Ainda não tem câmera, lidar, encoder separado por roda nem vários robôs.
- Ligar no hardware (Raspberry Pi, Arduino pela serial) está no caminho, mas
  **ainda não tem exemplo rodando**.
