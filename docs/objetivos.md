# Os objetivos da Fuji

A Fuji começou com um público só: o **iniciante brasileiro**, que aprende a
programar em português, com testes desde o primeiro dia. Esse continua sendo
o público nº 1.

A partir de 12/12/2026 ela tem mais **dois objetivos**, duas áreas em que a
linguagem quer ser boa de verdade:

| Objetivo | Para quem | O que a Fuji já faz | Onde começar |
|---|---|---|---|
| **Engenharia** (carros, robôs, drones, máquinas) | Estudante de engenharia, técnico, maker, quem mexe com Arduino/Raspberry | Medidas com unidade que a linguagem confere (`fuji.unidades`, com ângulo e rotação), controlador PID com anti-windup (`fuji.controle`), simulação física passo a passo | [`trilhas/engenharia`](../trilhas/engenharia/README.md) |
| **Cripto** (blockchain, bitcoin, estratégia no papel) | Quem quer entender cripto por dentro antes de colocar dinheiro | Hash SHA-256, prova de trabalho, raiz de Merkle, conta em satoshi sem erro de float (`fuji.cripto`) | [`trilhas/cripto`](../trilhas/cripto/README.md) |

## Por que essas duas

- **Engenharia:** o erro mais caro desse mundo é o de unidade. Uma sonda da
  NASA (Mars Climate Orbiter, 1999) se perdeu porque um programa mandava
  libra-força e o outro lia newton. Na Fuji, somar metro com segundo para o
  programa na hora, com a explicação em português. Isso é um diferencial
  concreto, que dá pra mostrar em 10 segundos.
- **Cripto:** quase todo mundo que entra em cripto nunca viu um hash ou um
  bloco por dentro. A Fuji deixa montar uma blockchain de brinquedo em
  60 linhas, fraudar um bloco e ver a corrente denunciar. E faz a conta de
  dinheiro em satoshi (inteiro), que é como se faz direito.

## O que a Fuji NÃO faz (e a gente fala isso de frente)

**Engenharia**
- A Fuji roda no computador (Windows, Mac, Linux, Raspberry Pi), em cima do
  Python. Ela **não roda dentro de um microcontrolador** (Arduino, ESP32) nem
  da central de um carro.
- Ela **não é tempo real**: não serve para controlar freio, airbag ou qualquer
  coisa em que um atraso machuque alguém.
- Serve para: aprender controle, **simular** antes de montar, testar a lógica
  do robô e processar dados de sensor. Comandar um protótipo de verdade (pinos
  de um Raspberry Pi, Arduino pela serial) está no caminho, mas **ainda não tem
  exemplo rodando**: até ter, não conte com isso.
- Ainda não tem **temperatura**. Celsius e Fahrenheit têm deslocamento (0 °C
  não é "zero de calor") e o modelo de unidades de hoje só multiplica. É uma
  ausência conhecida.

**Cripto**
- `fuji.cripto` **não acessa a internet, não guarda chave privada e não manda
  ordem para corretora**. É regra de projeto, conferida por teste
  (`tests/test_engenharia_cripto.py`).
- A raiz de Merkle e a mineração são **didáticas**: mesma ideia do Bitcoin,
  mas não byte a byte iguais a ele.
- A raiz de Merkle tem o mesmo ponto fraco da do Bitcoin: como o último item
  ímpar é repetido, `["a","b","c"]` e `["a","b","c","c"]` dão a mesma raiz.
  A raiz sozinha não prova quantos itens havia; guarde a quantidade junto.
- Nada de derivativo, alavancagem ou promessa de ganho, nem agora nem nos
  próximos passos.
- Nada aqui é recomendação de investimento.

## Caminho (próximos passos de cada objetivo)

| Objetivo | Já tem | Próximo | Depois |
|---|---|---|---|
| Engenharia | Unidades (com ângulo), PID, exemplo do piloto automático | Simulador 2D de robô (posição, ângulo, sensor de distância) | Ponte com Raspberry Pi (GPIO) e leitura de Arduino pela serial; temperatura; unidades checadas antes de rodar (no `--check`) |
| Cripto | Hash, prova de trabalho, Merkle, satoshi | Ler transações de um arquivo (exportado de um explorador público), só leitura: saldo, entradas e saídas | Backtest de estratégia no papel com preço histórico de arquivo, comparando com o CDI |

Cada passo novo entra com testes e no CI, como o resto da linguagem.

### Regras que a trilha cripto não quebra

- `fuji.cripto` continua **sem rede, sem chave privada e sem ordem**. Um passo
  que precise de chave (assinatura, carteira) só entra se essa regra for
  revista antes, por escrito, com o teste atualizado junto.
- O **backtest no papel** já nasce com disciplina, porque é fácil um backtest
  mentir:
  1. a regra da estratégia é escrita e registrada **antes** de rodar;
  2. ela é testada num pedaço dos dados que ficou **de fora** enquanto a regra
     era montada;
  3. **custos** (taxa, spread) entram na conta;
  4. um **contador de tentativas** registra quantas regras já foram testadas
     nos mesmos dados (quanto mais tentativas, mais desconfiança do resultado);
  5. o resultado é comparado com o CDI e com simplesmente comprar e segurar.
