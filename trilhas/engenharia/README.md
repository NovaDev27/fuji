# Trilha Engenharia: carros, drones e máquinas

> **A linguagem em uma página:** [Fuji em uma página](../../docs/referencia.md)
> tem toda a sintaxe (variável, função, `type`, `Result`, teste, unidade) com
> exemplo que roda. Deixe aberta do lado.
> Nunca programou? Comece por [Primeiros passos](../../docs/primeiros-passos.md).

Programar coisa física tem uma armadilha que derruba até a NASA: **unidade
errada**. Na Fuji, toda medida carrega a unidade junto, e a linguagem confere
cada conta.

```fuji
let v = 80 km/h
let t = 30 min
print((v * t).em("km"))       // 40 km

let errado = v + t
```

A unidade vai colada no número, sem import: `2 m/s`, `500 ms`, `90 grau`,
`1200 kg`. As que existem estão na tabela abaixo. Se você escrever uma que
não existe (`5 minutos`), a Fuji para e lista as que conhece.
`fuji.unidades.medida(80, "km/h")` continua funcionando, e é o jeito de
criar uma medida quando a unidade vem de uma variável.

> **Atenção: depois de um número, nome de unidade é sempre unidade.**
> `2 t` é duas toneladas, mesmo que você tenha uma variável `t`. Pra não passar
> calado, a Fuji **para com erro** quando a unidade tem o mesmo nome de uma
> variável sua, e pede `2 * t`. Os nomes que mais pegam são os que estudante
> de física usa: `t`, `m`, `g`, `h`, `s`, `L`, `N`, `J`, `W`. Prefira `tempo`,
> `massa`, `altura`.
>
> **Unidade composta vai sem espaço:** `2 m/s` é velocidade; `2 m / s` seria
> dividir por uma variável `s`, e a Fuji para e pergunta. Se era mesmo a
> divisão, use parênteses: `(2 m) / s`.

Por causa da última linha, esse programa nem começa: a Fuji confere as
unidades do arquivo inteiro antes de rodar, e nem o `print` do `40 km`
aparece. Apague a linha do `errado` e ele roda.

```
╔══ ERRO FUJI — Unidades ═══════════════════
║  Não dá pra somar velocidade (km/h) com tempo (min).
║  Dica: só dá pra fazer isso com medidas do mesmo tipo. Confira se a conta faz sentido.
║  (A Fuji achou isso antes de rodar: nenhuma linha do programa rodou.)
║  Linha 5
╚═══════════════════════════════════════════
```

## O que tem aqui

| Arquivo | O que é |
|---|---|
| `exemplos/piloto-automatico.fj` | Um carro de 1200 kg sai parado e um controlador PID leva ele a 80 km/h, com resistência do ar. Toda a física com unidade. |
| `exemplos/aquecedor.fj` | Quanto tempo a chaleira e o chuveiro levam pra esquentar a água (Q = m · c · ΔT), com temperatura em °C, °F e K, e `div`. Tem 5 testes nativos no fim. |
| `exemplos/engenharia_tests.fj` | 14 testes nativos das unidades, do ângulo e do PID. |

Os exemplos vêm junto com a Fuji. Pegue uma vez só e entre na pasta:

```bash
fuji exemplos
cd fuji-exemplos
```

Você não precisa clonar nada do GitHub. (Quem já clonou o código da Fuji pode
rodar da pasta dele: os caminhos são os mesmos.) Depois:

```bash
fuji trilhas/engenharia/exemplos/piloto-automatico.fj
fuji trilhas/engenharia/exemplos/aquecedor.fj
fuji --test trilhas/engenharia/exemplos
```

Saída esperada do último comando: `2 suites, 19 casos, 0 falhas`.

## `fuji.unidades`

- `fuji.unidades.medida(valor, "unidade")` cria uma medida.
- `m.em("km")` converte; `m.valor_em("km")` devolve só o número.
- `m.valor`, `m.unidade` e `m.tipo` ("comprimento", "velocidade", ...).
- `+`, `-`, `<`, `>`, `==` e `!=` só entre medidas do mesmo tipo. Comparar
  metro com segundo é erro, não "falso". O resultado de `+` e `-` fica na
  unidade da esquerda. `%` e potência não existem para medida (dá erro
  explicando o que fazer).
- `*` e `/` combinam as unidades: `kg * m/s2` vira `N`, `kW * h` vira energia.
  O resultado vem no Sistema Internacional (use `.em(...)` para trocar).
  Se as unidades se cancelam (`m / m`), vira número comum.
- Unidades: `mm cm m km`, `g kg t`, `ms s min h`, `Hz`, `m2 cm2 m3 L`,
  `m/s km/h m/s2`, `N kN`, `J kJ Wh kWh`, `W kW MW cv`, `Pa kPa MPa bar`, `V mV kV`, `A mA`, `ohm kohm`, `Ah mAh`, `rad grau rad/s grau/s rpm`,
  `K °C C °F F`.
  Lista completa: `fuji.unidades.lista()`.
- Ângulo: `fuji.unidades.sen(a)`, `cos(a)` e `tan(a)` recebem um ângulo
  (`medida(30, "grau")`), e `fuji.unidades.arco(angulo, raio)` dá o comprimento
  do arco. Ângulo é um tipo próprio: não dá pra somar com número solto.
- `fuji.math.round(m, 1)` e `fuji.math.abs(m)` funcionam e mantêm a unidade.
- **Temperatura:** `25 °C` (ou `25 C`), `77 °F`, `298.15 K`. Converte com
  `.em("K")`. Temperatura menos temperatura dá a diferença em `K`; para subir 5
  graus some `5 K`. Somar duas temperaturas ou multiplicar `°C` é erro (0 °C não
  é zero de calor): converta para `K` antes. Média: `fuji.unidades.media([t1, t2])`.
- **Conferido antes de rodar:** uma conta com unidade que com certeza não fecha
  (`2 m + 3 s`, `20 C * 2`) para o programa antes da primeira linha rodar,
  com a linha do erro. Dentro de um `try` (e nas funções chamadas de lá) a
  conta é conferida só na hora, pro `catch` poder pegar o erro.
- `a div b` é a divisão inteira; entre medidas do mesmo tipo diz quantas vezes
  cabe: `10 m div 3 m` é `3`.

## `fuji.controle`

- `fuji.controle.pid(kp, ki, kd)` cria um controlador PID.
  - `pid.passo(alvo, medido, dt)` devolve a saída (um número). Alvo e medido
    podem ser números ou medidas do mesmo tipo; `dt` pode ser número (segundos)
    ou medida de tempo. Com medidas, o PID calcula o erro no SI (m/s, não km/h):
    escolha o ganho pensando nisso.
  - `pid.limites(min, max)` trava a saída. Tem anti-windup: a parte integral
    não fica acumulando enquanto a saída está travada.
  - `pid.zerar()` começa de novo.
- `fuji.controle.limitar(x, min, max)` segura um valor na faixa. Aceita três
  números ou três medidas do mesmo tipo.
- `fuji.controle.interpolar(x, x0, y0, x1, y1)` faz a regra de três da reta
  (ex.: converter a leitura de um sensor em distância).

## Limites honestos

A Fuji roda no computador (e num Raspberry Pi, que é um computador), não
dentro de um Arduino ou da central de um carro, e não é tempo real. Use para
aprender, simular e testar a lógica antes de montar. Comandar os pinos de um
protótipo já tem exemplo (`fuji.pinos` e `fuji.serial`, na
[trilha de robótica](../robotica/README.md)), testado só sem placa. Mais em [`docs/objetivos.md`](../../docs/objetivos.md).
