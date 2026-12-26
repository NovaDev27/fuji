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
| `exemplos/pinos-raspberry.fj` | Raspberry Pi: pisca LED, acende outro aos poucos (PWM), move um servo e espera o botão. No PC roda na placa simulada. |
| `exemplos/arduino-serial.fj` | Arduino pelo USB: luz automática (lê o sensor, acende o LED se estiver escuro). No PC conversa com um Arduino de mentira. |
| `arduino/fuji_serial/fuji_serial.ino` | O programa que vai DENTRO do Arduino (C++), o outro lado da conversa. |
| `exemplos/hardware_tests.fj` | 9 testes nativos dos pinos e da serial, sem placa nenhuma. |

Os exemplos vêm junto com a Fuji. Pegue uma vez só e entre na pasta:

```bash
fuji exemplos
cd fuji-exemplos
```

Você não precisa clonar nada do GitHub. (Quem já clonou o código da Fuji pode
rodar da pasta dele: os caminhos são os mesmos.) Depois:

```bash
fuji trilhas/robotica/exemplos/ir-ao-alvo.fj
# Ok("Chegou no alvo aos 16.0 s, andou 4.02 m")
# animação: .../ir-ao-alvo.html      <- abra no navegador

fuji --test trilhas/robotica/exemplos
# 2 suites, 21 casos, 0 falhas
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
- Os módulos de hardware (`fuji.pinos` e `fuji.serial`) foram testados na
  placa simulada, com a placa de mentira do gpiozero e no loopback do
  pyserial. **Ainda não foram testados numa placa de verdade** (veja abaixo).

## Do simulador pro hardware de verdade

Dois módulos levam o seu programa pra fora da tela:

- `fuji.pinos`: os pinos (GPIO) do **Raspberry Pi**. A Fuji roda no próprio Pi.
- `fuji.serial`: um **Arduino** (ou ESP32, ou qualquer placa) ligado no USB.
  A Fuji roda no PC ou no Pi e manda linhas de texto; quem obedece é o
  sketch `.ino` gravado no Arduino.

Os dois têm modo **simulado**, que roda em qualquer computador. É assim que
os exemplos começam (`let SIMULADO = true`) e é assim que os testes rodam
sem placa.

> **De frente:** testado na placa simulada, com a placa de mentira do
> gpiozero (a mesma biblioteca que mexe nos pinos de verdade) e no loopback
> do pyserial. **Ainda não foi testado num Raspberry Pi nem num Arduino de
> verdade.** Se você testar, conte o que aconteceu nas
> [issues](https://github.com/NovaDev27/fuji/issues).

### Segurança antes de ligar fio

- **Pino do Raspberry é de 3,3 V.** Nunca ligue 5 V num pino (queima o Pi).
  Sensor que devolve 5 V (o eco do ultrassom HC-SR04, por exemplo) precisa
  de divisor de tensão.
- **O pino dá pouca corrente.** LED sempre com resistor (330 ohm). Motor,
  relé e solenoide **nunca direto no pino**: use driver (L298N, TB6612) ou
  módulo de relé, com fonte própria e o GND ligado junto com o do Pi.
- **Servo:** o pequeno (SG90) pode usar o 5 V do Pi; maior que isso, fonte
  de 5 V separada.
- **Desligue a placa para mexer nos fios.**
- **Não é tempo real.** O Linux pode atrasar um comando em milissegundos e o
  PWM é por software: o servo pode tremer um pouco. Serve para protótipo e
  para aprender, não para nada que machuque se atrasar.

### Raspberry Pi: `fuji.pinos`

1. Use o Raspberry Pi OS de **64 bits** (Bookworm ou mais novo).
2. Instale a Fuji no Pi com o instalador sem Python (README, seção
   [Instalação](../../README.pt-BR.md#macos-e-linux-inclusive-raspberry-pi)): o
   pacote `linux-arm64` já leva o gpiozero e o lgpio, que mexem nos pinos e
   fazem PWM (no Pi 5 também). O build confere isso com a placa de mentira
   do gpiozero; num Pi de verdade ainda não foi testado.
   Prefere pelo Python, ou está no Raspberry Pi OS de 32 bits? Clone o
   repositório e, dentro dele, rode `pip install -e ".[raspberry]"`.
   Nos dois jeitos, seu usuário precisa estar no grupo `gpio` (no Raspberry
   Pi OS ele já vem nesse grupo).
3. Com o Pi desligado, monte o circuito do começo de `exemplos/pinos-raspberry.fj`.
4. No arquivo, troque `let SIMULADO = true` por `false` e rode:
   `fuji trilhas/robotica/exemplos/pinos-raspberry.fj`

```fuji
import fuji.pinos as pinos

pinos.simulado()                    // no Raspberry de verdade, apague esta linha
let led = pinos.saida(17)           // GPIO17
let botao = pinos.entrada(27)       // botão entre o GPIO27 e o GND
let motor = pinos.motor(23, 24)     // fios IN1 e IN2 do driver

pinos.apertar(27)                   // só no simulado: o dedo de mentira
if botao.apertado {
    led.ligar()
    motor.frente(0.6)               // 60% pra frente
}
print(pinos.estado())
```

O pino é sempre o **número GPIO** (BCM), de 2 a 27, e não a posição no
conector: o GPIO17 fica na posição física 11. O desenho do conector está em
[pinout.xyz](https://pinout.xyz).

| O quê | Como |
|---|---|
| Saída (LED, relé por módulo) | `let led = pinos.saida(17)`, `led.ligar()`, `led.desligar()`, `led.alternar()`, `led.ligado` |
| Entrada (botão, fim de curso) | `let b = pinos.entrada(27)`, `b.apertado`, `b.nivel` (1 ou 0). Padrão: botão no GND, sem resistor. Botão no 3,3 V: `pinos.entrada(27, resistor = "baixo")` |
| PWM (brilho, velocidade) | `let luz = pinos.pwm(18)`, `luz.definir(0.5)` (de 0 a 1; 75% é 0.75), `luz.valor`. Motor: `pinos.pwm(18, frequencia = 1000 Hz)` |
| Servo | `let braco = pinos.servo(12)`, `braco.mover(90 grau)` (de 0 a 180 grau), `braco.angulo`, `braco.soltar()`. Se zumbir nas pontas: `pinos.servo(12, pulso_min = 1 ms, pulso_max = 2 ms)` |
| Motor por driver | `let m = pinos.motor(23, 24)`, `m.frente(0.6)`, `m.re(0.6)`, `m.parar()`, `m.velocidade` (de -1 a 1). Com pino de enable: `pinos.motor(23, 24, ativar = 25)` |
| Esperar | `pinos.pausar(500 ms)`. No simulado o relógio é de mentira: não trava, só adianta `pinos.tempo()` |
| Ver tudo | `print(pinos.estado())`, `pinos.historico()` (lista do que aconteceu, com o tempo) |
| Só no simulado | `pinos.simulado()` no começo; `pinos.apertar(27)` e `pinos.soltar(27)` |
| Terminar | `led.fechar()` ou `pinos.fechar()` (desliga e solta tudo). `with pinos.saida(17) as led { ... }` fecha sozinho |

Sem `pinos.simulado()` num computador que não é Raspberry, a Fuji para com
uma explicação (e diz como treinar no PC) em vez de fingir que ligou algo.

### Arduino pelo USB: `fuji.serial`

1. Abra `arduino/fuji_serial/fuji_serial.ino` na IDE do Arduino e grave na placa.
2. **Feche o Monitor Serial** da IDE (só um programa usa a porta por vez).
3. Descubra a porta: `print(serial.portas())`. No Windows é `COM3`, `COM4`...;
   no Linux e no Raspberry, `/dev/ttyACM0` ou `/dev/ttyUSB0`.
4. Em `exemplos/arduino-serial.fj`, troque `SIMULADO` para `false`, ponha a
   porta em `PORTA` e rode.

```fuji
import fuji.serial as serial

let ard = serial.simulado()          // de verdade: serial.abrir("COM3", 9600)
print(ard.ler_linha(3 s))            // Ok("PRONTO"): o Arduino ligou
match ard.perguntar("LER", 1 s) {
    Ok(resposta) -> print(resposta)  // SENSOR 512
    Err(motivo) -> print("nada:", motivo)
}
ard.fechar()
```

| O quê | Como |
|---|---|
| Abrir | `serial.abrir("COM3", 9600)`. A velocidade é a mesma do `Serial.begin(...)` do sketch. Espera 2 s depois de abrir, porque o Arduino reinicia quando a porta abre (`espera = 0 s` muda isso) |
| Mandar | `ard.enviar("LED 1")`: só texto; a Fuji põe o fim de linha |
| Receber | `ard.ler_linha(1 s)` devolve `Ok(texto)` ou `Err(motivo)` se nada chegar no tempo. Nunca trava pra sempre |
| Mandar e esperar resposta | `ard.perguntar("LER", 1 s)` |
| Jogar fora o que chegou | `ard.limpar()` |
| Fechar | `ard.fechar()`, ou `with serial.abrir("COM3", 9600) as ard { ... }` |
| Treinar sem placa | `serial.simulado()` finge o `fuji_serial.ino`; `ard.arduino.sensor = 700` muda a leitura de mentira e `ard.arduino.led` mostra o LED. `serial.abrir("loop://")` devolve tudo que você manda |

Se a porta não existe, está ocupada ou sem permissão (Linux:
`sudo usermod -a -G dialout $USER`), a Fuji explica o que fazer e lista as
portas que existem agora.
