# Os objetivos da Fuji

A Fuji é uma linguagem pra **robótica, engenharia e tecnologia**. Desde
12/12/2026 ela não mira mais o iniciante nem criptomoeda: o foco é quem
constrói coisas. A unidade física faz parte da
sintaxe (`2 m/s`, `500 ms`, `90 grau`), dá pra programar um robô simulado e
ver ele andar, e a criptografia que todo sistema conectado precisa vem pronta.

| Trilha | Para quem | O que a Fuji já faz | Onde começar |
|---|---|---|---|
| **Robótica** | Quem quer programar robô sem ter o robô ainda: estudante de engenharia, maker, professor de robótica | Robô de duas rodas simulado com sensor de distância, bússola, batida e alvo, e animação no navegador (`fuji.robo`); pinos do Raspberry Pi (`fuji.pinos`) e Arduino pelo USB (`fuji.serial`), com modo simulado pra treinar no PC | [`trilhas/robotica`](../trilhas/robotica/README.md) |
| **Engenharia** (carros, drones, máquinas, energia) | Estudante de engenharia, técnico, quem mexe com Arduino/Raspberry | Unidade escrita direto no número e conferida pela linguagem (com ângulo e rotação), controlador PID com anti-windup (`fuji.controle`), simulação física passo a passo | [`trilhas/engenharia`](../trilhas/engenharia/README.md) |
| **Criptografia** (sistemas conectados) | Quem faz robô, sensor ou placa que conversa por rádio ou rede | Hash (SHA-256) de texto e de arquivo, assinatura de comando (HMAC), assinatura com par de chaves (Ed25519) e atualização de firmware assinada, cifrar e decifrar (AES-256-GCM), senha guardada do jeito certo (PBKDF2), chave e token aleatórios, raiz de Merkle (`fuji.criptografia`) | [`trilhas/criptografia`](../trilhas/criptografia/README.md) |
| **Financeiro** (pagamentos, cobrança, crédito) | Quem faz sistema que mexe com dinheiro | Dinheiro em centavos exatos, taxa com período, Price e SAC, CPF e CNPJ com letras, Pix copia e cola, boleto, dia útil bancário e livro-razão (`fuji.financeiro`) | [`trilhas/financeiro`](../trilhas/financeiro/README.md) |

## Por que essas quatro

- **Robótica:** quase ninguém aprende robótica porque o robô custa caro e
  quebra. Na Fuji dá pra escrever o controle, ver o robô bater, corrigir e
  ver ele chegar, tudo no computador. E a unidade na sintaxe pega o erro
  mais comum antes do robô andar.
- **Engenharia:** o erro mais caro desse mundo é o de unidade. Uma sonda da
  NASA (Mars Climate Orbiter, 1999) se perdeu porque um programa mandava
  libra-força e o outro lia newton. Na Fuji, somar metro com segundo para o
  programa na hora, com a explicação em português.
- **Criptografia:** robô e sensor conectado são alvo fácil: qualquer um
  escuta o rádio e qualquer um transmite. A Fuji traz as peças certas
  (assinatura, par de chaves, cifra, hash, senha, segredo aleatório), feitas
  com biblioteca auditada e com erro que explica o que fazer, e exemplos de
  robô que recusa comando falso, comando repetido e firmware que não veio do
  fabricante.
- **Financeiro:** é o mesmo problema da unidade. Real com dólar, taxa ao mês com
  taxa ao ano e centavo que some no arredondamento são erros que passam calados.
  Na Fuji eles param o programa e a mensagem explica.

## O que a Fuji NÃO faz (e a gente fala isso de frente)

**Robótica e engenharia**
- O robô de `fuji.robo` é **simulado**, com física ideal: sem escorregar,
  sem inércia de motor e sem ruído de sensor. Um controle que só funciona na
  simulação limpa ainda não está pronto pro robô de verdade.
- O ultrassom simulado é um raio só (o de verdade é um cone), e parte da API
  é **gabarito da simulação** (posição exata, ângulo até o alvo), que robô de
  verdade não tem. O README da trilha separa as duas coisas.
- A Fuji roda no computador (Windows, Mac, Linux, Raspberry Pi), em cima do
  Python. Ela **não roda dentro de um microcontrolador** (Arduino, ESP32) nem
  da central de um carro.
- Ela **não é tempo real**: não serve para controlar freio, airbag ou qualquer
  coisa em que um atraso machuque alguém.
- Serve para: aprender controle, **simular** antes de montar, testar a lógica
  do robô e processar dados de sensor, e comandar um protótipo: pinos de um
  Raspberry Pi (`fuji.pinos`: LED, botão, PWM, servo, motor por driver) e
  Arduino pela serial (`fuji.serial`).
- O hardware de verdade foi testado **só sem placa**: na placa simulada da
  Fuji, com a placa de mentira do gpiozero (a biblioteca que mexe nos pinos
  de verdade) e no loopback do pyserial. **Ainda não foi testado num
  Raspberry Pi nem num Arduino de verdade.** Até alguém testar, trate como
  protótipo: comece por um LED, não por um motor.
- **Temperatura** tem deslocamento (0 °C não é "zero de calor"), e a Fuji
  trata isso: diferença sai em K, somar duas temperaturas ou multiplicar °C é
  erro com explicação. Unidade elétrica (volt, ampère) e pressão ainda não
  existem.

**Financeiro**
- São as contas, os formatos e o registro. A Fuji **não fala com banco**, não
  envia Pix, não registra boleto e não calcula imposto.
- Ninguém de fora auditou. A lista completa está na
  [trilha](../trilhas/financeiro/README.md#o-que-ela-não-faz).

**Criptografia**
- Cifrar (AES-256-GCM) e o par de chaves (Ed25519) vêm da biblioteca
  auditada `cryptography`, nunca de cifra feita em casa. Cifrar é só pra
  texto e não impede que um cifrado gravado seja reenviado (isso é com um
  contador, como no exemplo do comando assinado).
- A Fuji não tem cofre de chaves: guardar a chave (e a `privada` do par) com
  segurança é com quem monta o sistema.
- Não combina chave pela rede: as duas pontas precisam receber a chave do
  `cifrar` antes. Combinar chave por canal escutado (o que o HTTPS faz) não
  tem aqui.
- MD5 e SHA-1 não são oferecidos de propósito (estão quebrados), e todo
  segredo vem do gerador seguro do sistema operacional. Os dois pontos são
  conferidos por teste (`tests/test_criptografia.py`).

## Caminho (próximos passos de cada trilha)

| Trilha | Já tem | Próximo | Depois |
|---|---|---|---|
| Robótica | Robô 2D simulado, sensores, missões "ir ao alvo" e "seguir parede", animação; pinos do Raspberry Pi e Arduino pela serial, com modo simulado (testados sem placa) | Primeiro teste numa placa de verdade (Raspberry Pi e Arduino); ruído de sensor e escorregamento (opcional), encoder por roda, mais missões (labirinto, estacionar) | O mesmo controle rodando no robô simulado e no de verdade; sensores comuns prontos (ultrassom, encoder) |
| Engenharia | Unidade na sintaxe (com ângulo, temperatura, pressão, tensão e corrente elétrica), conferida antes de rodar, PID, exemplo do piloto automático | Ler dado de sensor de verdade (CSV de data logger) já com unidade | Constante de mola e torque com nome próprio |
| Criptografia | Hash, HMAC, PBKDF2, chave e token, Merkle, comando assinado com proteção contra replay, cifrar com AES-256-GCM, par de chaves (Ed25519) e atualização de firmware assinada | Guardar o último contador e a versão instalada em arquivo (sobreviver ao reinício) | Cofre de chaves; combinar chave pela rede (X25519) |

Cada passo novo entra com testes e no CI, como o resto da linguagem.
