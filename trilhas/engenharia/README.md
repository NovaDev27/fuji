# Trilha Engenharia: carros, robôs e máquinas

> **Antes desta trilha:** faça a [Skill #1](../../skill-1-primeiro-programa/SKILL.md)
> e a [Skill #2](../../skill-2-organizando-dados/SKILL.md). Os exemplos usam
> funções, `for`, `if` e testes, que elas ensinam.

Programar coisa física tem uma armadilha que derruba até a NASA: **unidade
errada**. Na Fuji, toda medida carrega a unidade junto, e a linguagem confere
cada conta.

```fuji
import fuji.unidades

let v = fuji.unidades.medida(80, "km/h")
let t = fuji.unidades.medida(30, "min")
print((v * t).em("km"))       // 40 km

let errado = v + t
```

A última linha para o programa:

```
╔══ ERRO FUJI — Unidades ═══════════════════
║  Não dá pra somar velocidade (km/h) com tempo (min).
║  Dica: só dá pra fazer isso com medidas do mesmo tipo. Confira se a conta faz sentido.
╚═══════════════════════════════════════════
```

## O que tem aqui

| Arquivo | O que é |
|---|---|
| `exemplos/piloto-automatico.fj` | Um carro de 1200 kg sai parado e um controlador PID leva ele a 80 km/h, com resistência do ar. Toda a física com unidade. |
| `exemplos/engenharia_tests.fj` | 14 testes nativos das unidades, do ângulo e do PID. |

Para rodar, na pasta `fuji` com o ambiente virtual ativado:

```bash
cd trilhas/engenharia
fuji exemplos/piloto-automatico.fj
fuji --test exemplos
```

Saída esperada do último comando: `1 suites, 14 casos, 0 falhas`.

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
  `m/s km/h m/s2`, `N`, `J kJ Wh kWh`, `W kW cv`, `rad grau rad/s grau/s rpm`.
  Lista completa: `fuji.unidades.lista()`.
- Ângulo: `fuji.unidades.sen(a)`, `cos(a)` e `tan(a)` recebem um ângulo
  (`medida(30, "grau")`), e `fuji.unidades.arco(angulo, raio)` dá o comprimento
  do arco. Ângulo é um tipo próprio: não dá pra somar com número solto.
- `fuji.math.round(m, 1)` e `fuji.math.abs(m)` funcionam e mantêm a unidade.
- Ainda **não tem temperatura** (Celsius tem deslocamento e o modelo de hoje só
  multiplica). Está no caminho.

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
protótipo ainda não tem exemplo pronto. Mais em [`docs/objetivos.md`](../../docs/objetivos.md).
