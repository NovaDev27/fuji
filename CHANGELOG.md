# Mudanças da Fuji

Do mais novo para o mais velho. **⚠ Quebra código antigo** marca o que faz um
programa que rodava na versão anterior parar ou mostrar outra coisa.

As versões de ensaio (`-rc`) estão na
[página de versões](https://github.com/NovaDev27/fuji/releases). A 0.1.0, a
0.2.0 e a 0.2.1 não têm tag: o commit de cada uma vai entre parênteses.

## 2.0.0 (26/12/2026)

**Novidades**

- **⚠ Quebra código antigo:** a Fuji agora fala **inglês** por padrão, nas mensagens, no
  formato dos números (`R$ 1,234.56`) e nas chaves dos dicionários que as bibliotecas
  devolvem (`r["installment"]`). Quem usa em português roda com `fuji --lang pt` ou com a
  variável `FUJI_LANG=pt`, e nada muda.
- Módulos, funções e parâmetros têm nome em inglês (`fuji.finance`, `fuji.robot`,
  `money.split`). Os nomes em português continuam valendo, nos dois idiomas.
- `expect(x).to_be(y)`, `let immut`, `impl A for B` e as unidades `deg` e `deg/s`.
- `fuji examples` copia nove programas em inglês, do primeiro `print` a um serviço web.
- README em inglês; o português está em `README.pt-BR.md`.

**Conserta**

- O rodapé do site dizia "licença MIT". A licença é, e sempre foi, a Apache 2.0.

## 1.4.0 (25/12/2026)

**Novidades**

- `fuji.financeiro`: dinheiro em centavos exatos, taxa com período, juros, Price, SAC
  e custo efetivo total, CPF e CNPJ (com letras também), Pix copia e cola, boleto, dia
  útil bancário e livro-razão de partidas dobradas. Não fala com banco.
- Trilha Financeiro, com três exemplos e testes.

## 1.3.2 (24/12/2026)

**Conserta**

- `fn main() { ... }` sem `main()` no fim do arquivo terminava calado. Agora aparece um
  aviso que diz a linha e o que escrever.
- **⚠ Quebra código antigo:** `==` e `!=` com coluna do pandas ou array do numpy paravam
  com erro. Agora respondem item por item, e `df[df.cidade == "SP"]` funciona. Quem
  comparava array de um item só recebia `true` ou `false`, e agora recebe um array.
- `await` dentro de `async fn` parava com erro em inglês. Agora funciona, uma tarefa de
  cada vez; `asyncio.gather` diz que não dá e o que fazer.
- `await` de uma `async fn` não funcionava na página Experimente. Agora funciona.
- Erro que veio de uma biblioteca Python (JSON torto no `py.json`, por exemplo) dizia
  "erro dentro da própria Fuji". Agora diz qual biblioteca parou e por quê.

**Documentação**

- As páginas de compatibilidade com bibliotecas e de uso em servidor eram de junho e
  negavam coisas que a Fuji já faz. Foram refeitas, e os exemplos delas viraram teste.

## 1.3.1 (24/12/2026)

**Conserta**

- **⚠ Quebra código antigo:** `r.valor["b"] = 2`, `r.valor.push(2)` e `r.valor.sort()`
  não mudavam o `Ok` nem o `Err`, e não davam erro: `.valor` (e o antigo `.value`)
  devolvia uma cópia. Agora é a mesma lista ou o mesmo dicionário, como em `lista[0]`.
- **⚠ Quebra código antigo:** o mesmo acontecia com `d.get("a")`, `d.a`, `d.values()`,
  `d.pop("a")`, `d.setdefault("a", [])`, com a fatia `lista[1:]`, com o que `append`,
  `insert`, `extend` e `update` guardavam e com o item que `map` e `filter` entregam.
  Quem contava com a cópia passa a mudar o original. Para separar de propósito, use
  `.copy()`, que continua copiando todos os níveis.
- `null` guardado com `append`, `insert`, `update` ou `setdefault`, ou devolvido no
  `map`, não era igual a `null`. Agora é. E `filter` com função que devolve `null`
  ficava com o item; agora tira.
- Pôr ou tirar chave de um dicionário dentro do `for` que passa por ele parava com
  erro em inglês. Agora funciona: o `for` passa pelas chaves que havia no começo.
- `print` de uma lista ou dicionário que contém ele mesmo estourava. Agora mostra `[...]`.
- `d.pop` de chave que não existe, `popitem` em dicionário vazio, `index` e `remove`
  do que não está lá, `split("")` e `sort` com tipos misturados diziam "erro dentro da
  própria Fuji" ou nada útil. Agora a mensagem diz o que houve e o que fazer.

## 1.3.0 (24/12/2026)

**Novidades**

- `fuji.nuvem`: um programa Fuji atende pedidos pela rede, sem instalar nada.
  Tem rotas, JSON, chave de acesso, tarefa que se repete, limite de tamanho, log sem
  dado sensível e `simular` para testar sem rede.
- `import "motor.fj" as motor`: um programa em mais de um arquivo.

**Conserta**

- A animação do robô às vezes abria em branco na página Experimente. Agora ela
  espera a janela ter largura e se ajusta quando a janela muda de tamanho.
- A referência dizia que `fuji.http` era servidor web. Ele só faz pedidos.
- `"a" in dicionario` e `x in tupla` respondiam `false` mesmo quando tinha. Agora
  procuram de verdade; no dicionário, procuram a chave.
- **⚠ Quebra código antigo:** `in` onde não dá para procurar (`1 in 5`, `x in null`)
  respondia `false` calado. Agora é erro, e a mensagem diz o que fazer.

## 1.2.0 (20/12/2026)

**Novidades**

- Instalador de dois cliques para Windows, sem Python, sem terminal e sem
  administrador: Menu Iniciar, comando `fuji`, botão direito **Rodar na Fuji**
  nos arquivos `.fj` e desinstalação em Configurações > Aplicativos. Ele testa a
  versão nova antes de trocar a antiga.
- Unidades de pressão (`Pa` `kPa` `MPa` `bar`) e elétricas (`V` `mV` `kV`, `A`
  `mA`, `ohm` `kohm`, `Ah` `mAh`), mais `kN`, `MW`, `mg`, `mL` e `mm2`.
  `12 V / 220 ohm` dá corrente e `5 V * 2 A` dá `10 W`.
- `fuji.math.sqrt` e `fuji.math.pow` aceitam medida: a raiz de `392 m2/s2` é
  `19.799 m/s`, e `pow(3 m, 2)` é `9 m2`.
- `fuji.math`: `sum` (números ou medidas), `exp`, `log` e `log10`.
- `fuji.unidades`: `arcsen`, `arccos`, `arctan` e `direcao(x, y)`, que devolvem
  ângulo em graus.
- Torque × rotação dá potência: `10 N * 0.5 m * 100 rpm` agora é `52.3599 W`
  (dava `m2·kg·rad/s3`, que não virava W). Rotação × raio dá `m/s`.

**⚠ Quebra código antigo**

- No `catch e`, `e` é só a frase do erro. Antes vinha a caixa inteira, com
  moldura. A caixa continua em `e.completo`.
- Uma linha como `print "oi"` (sem parênteses) não mostrava nada e não
  avisava. Agora é erro, como todo nome solto seguido de outra coisa e todo
  valor que sobra no fim da linha.
- Pressão sem nome aparecia como `50 kg/m·s2`; agora é `50 Pa`.

**Consertos**

- Quem vem de outra linguagem recebe a tradução: `def`, `elif`, `var`, `class`,
  `switch`, `from ... import`, `+=`, `++`, `&&`, `||`, `#`, aspas simples,
  `True`, `None`, `=>`, `f"..."`, `if x:`, `sin`, `sum`, `sqrt` e outras, além de
  `se`, `enquanto`, `escreva` e `leia`.
- `print(7 // 2)` dizia que faltava um `)`. Agora diz que `//` é comentário e
  que a divisão inteira é `div`.
- Módulo ou função que não existe sugere o nome parecido ou lista os que há.
- `s[0] = "x"` num texto não fazia nada e não avisava. Agora é erro.
- `break`, `continue` e `return` fora de lugar mostravam uma caixa vazia.
- `for` num resultado `Err` mostrava o nome interno `FujiErr`.
- Desinstalar pelo `install.ps1` com `FUJI_DESTINO` apagava a pasta escolhida
  inteira, com o que mais houvesse nela. Agora só apaga a Fuji.
- `fuji.math.max([])` e `min([])` davam ERRO INTERNO.
- "casas decimalis" na dica de `{x:.2f}`.

- `50 N/m` (constante de mola) dizia só que `m` não existe. Agora a mensagem
  mostra como escrever: `50 N / (1 m)`.
- `2 N·m` e `2 × 3` davam "caractere não reconhecido". Agora a mensagem diz
  para usar `*`.

**Documentação**

- Roadmap do README em dia: placa simulada, motor mais rápido e site prontos.

## 1.1.1 (20/12/2026)

**Novidades**

- `json.canonico(valor)`: JSON na forma canônica (chaves em ordem, sem
  espaço, acento como é), o mesmo texto em qualquer máquina, pra tirar hash ou
  assinar. Número com vírgula dá `Err`.
- `cripto.normalizar(texto)`: o texto em Unicode NFC, pra o mesmo nome dar
  sempre o mesmo hash.
- Trilha Criptografia:
  - `formato-do-livro.md`: especificação do formato 1 do livro de
    contribuições (JSON canônico por linha, cadastro, revogação, rotação da
    coordenação, fechamento e raiz publicada).
  - `verificador/verificar_livro.py`: verificador de referência em Python,
    que confere um livro sem a Fuji.
  - Exemplo `livro-formato-1.fj`: o livro no formato 1, com 8 fraudes
    recusadas e 9 testes nativos. Contribuição de chave sem cadastro não vale.

**Consertos**

- `match` com um bloco `{ }` no último braço dava "Não esperava '}' aqui" e o
  programa não abria. Agora roda.
- `print` de um número decimal do numpy 2 mostrava `np.float64(1.5)` ou dava
  erro interno. Agora mostra só o número.
- `fuji.ml.check_no_nan` pedia o pandas mesmo sem usar tabela dele, e o erro
  dizia que faltava o numpy. Agora o pandas é opcional.

## 1.1.0 (18/12/2026)

**Novidades**

- Criptografia:
  - `prova_merkle(lista, indice)` e `conferir_prova_merkle(item, prova, raiz)`:
    provar que um item está numa raiz Merkle sem mostrar a lista inteira.
  - `cifrar_com_senha(texto, senha)` e `decifrar_com_senha(cifrado, senha)`:
    scrypt + AES-256-GCM, pra guardar a chave privada de um par num arquivo.
- Exemplo novo na Trilha Criptografia, `livro-de-contribuicoes.fj`: registro
  de contribuições assinado por cada autor, em corrente de hashes, com
  fechamento do período e prova Merkle. 7 testes nativos.

## 1.0.5 (18/12/2026)

**Novidades**

- Site da Fuji, em `site/` (publicado pelo workflow `site.yml` junto com
  cada versão):
  - página inicial com o resultado real de cada exemplo, calculado ao montar
    o site;
  - **Experimente**: a Fuji de verdade rodando no navegador (Pyodide), com
    os exemplos das trilhas, a animação do robô e o botão Parar;
  - a documentação e as trilhas, com "Abrir no Experimente" em cada bloco
    de código.
  - Limites no navegador: `input()` não funciona, a recursão aguenta umas 450
    chamadas (instalada passa de 5 mil) e as placas de verdade só na Fuji
    instalada.

**Consertos**

- `and` e `or` param no meio, como em Python, C e JavaScript:
  `if x != null and x.valor > 1` não chega mais no `x.valor` quando `x` é
  null (antes parava com "acessar '.valor' em null"). **⚠ Quebra código
  antigo** só se o lado direito tinha um efeito (um `print`, uma chamada) que
  precisava rodar sempre.

**Desempenho**

- Motor, fase 2 (medido contra a 1.0.4, melhor de 20 execuções): unidades
  1,5× mais rápidas, listas 1,3×, laços com números 1,2×, chamada de
  função e o robô seguindo parede 1,1×. Os exemplos das trilhas dão
  exatamente a mesma saída.
  - Bloco que não declara nada (sem `let`, `fn`, `import`) roda sem criar
    escopo novo a cada volta.
  - Contas de int e float por um caminho direto.
  - O `return` do fim da função não usa mais exceção.
  - `20 s` dentro de um laço é calculado uma vez só, e as contas de unidade
    guardam o resultado das dimensões.
- `tests/test_motor_rapido.py` (23 testes) trava o que essas mudanças
  poderiam quebrar: nome vazando do bloco, lambda no `for` guardando o valor
  da volta, linha do erro e contas de unidade.

## 1.0.4 (17/12/2026)

**Testes**

- Windows com o Defender ligado (17/12/2026, Fuji 1.0.3): o comando de uma
  linha instalou em 11 s, o `fuji.exe` abriu em 0,3 s e o Defender não avisou
  nem bloqueou nada. Primeiros passos, `fuji exemplos` e missão 1 rodaram.
- Workflow novo **Placa simulada**: o Raspberry Pi roda num Linux ARM com o
  chip de GPIO simulado pelo kernel (gpio-sim), pelo mesmo caminho do Pi
  (gpiozero, lgpio e `/dev/gpiochip0`), e o teste confere no chip que o LED
  piscou, o PWM e o servo mexeram e o botão foi lido. O Arduino Uno roda o
  `fuji_serial.ino` compilado num ATmega328P emulado (simavr), e a Fuji
  conversa com ele pela serial. As duas placas rodam com a Fuji do código e
  com a do instalador. A parte elétrica continua sem teste.

**Consertos**

- Lista dentro de lista agora é a mesma lista. Antes `grade[0][1] = 5` não
  mudava nada e não dava erro; `g[0].push(2)`, `grande.push(sub)` e
  `g[0] = linha` guardavam uma cópia. Agora mudam a lista de verdade, como
  em Python e JavaScript. **⚠ Quebra código antigo** só se o programa
  dependia da cópia.
- `lista[5] = 3` numa lista menor dava "erro interno, não é culpa do seu
  código". Agora diz que o índice está fora do tamanho e sugere `push`.
  Posição bool ou texto na escrita também ganhou mensagem.
- `pinos-raspberry.fj`: quando o botão era apertado, o LED acendia e o
  `pinos.fechar()` apagava na hora, rápido demais para ver no Pi de verdade.
  Agora fica aceso 2 s. Achado pela placa simulada.

**Desempenho**

- `len`, `push`, `map`, `filter` e as outras embutidas não passam mais pelo
  conversor de bibliotecas Python, que copiava a lista inteira a cada
  chamada. Um bubble sort de 300 itens caiu de 9,4 s para 1,3 s.
- A Fuji abre ~0,1 s mais rápido: o `asyncio` só carrega quando o programa
  usa `async`.
- `tests/benchmark.py` ganhou dois casos: bubble sort com `len()` e
  massa-mola com unidades.

**Documentação**

- Roadmap depois da 1.0: Defender ✅, placa simulada, motor mais rápido, site
  e, quando a Fuji estiver pronta, estudantes.

## 1.0.3 (16/12/2026)

**Consertos** (do teste do aluno na 1.0.2, feito pela Aeri)

- `;` no fim ou no meio da linha, costume de quem vem de C, Java ou MATLAB,
  agora diz que a Fuji não usa `;` e que cada comando vai na sua linha. Antes
  dizia só "Não esperava ';' aqui".
- As três trilhas dizem logo que não precisa clonar nada do GitHub.
- Os Primeiros passos avisam do `;` na parte 1.
- CI: o vigia que repete job sem máquina do macOS não repete mais um run
  velho quando já existe um mais novo no mesmo branch. Se o `gh` falhar, ele
  mostra erro em vez de dizer "nada para repetir".

## 1.0.2 (16/12/2026)

**Novidades**

- `fuji exemplos`: copia os exemplos das três trilhas para a pasta
  `fuji-exemplos` (ou outra, `fuji exemplos aula1`), com os mesmos caminhos do
  repositório. Quem instalou pelo comando de uma linha recebia só o executável
  e não tinha como rodar a missão do robô (achado no teste do roteiro da
  1.0.1). Nunca apaga nem sobrescreve o que o aluno mudou. Os pacotes sem
  Python passam a levar as trilhas junto.

**Documentação**

- As três trilhas e os Primeiros passos mandam rodar `fuji exemplos`, e não
  mais "na pasta fuji com o ambiente virtual ativado".
- Roadmap depois da 1.0: placa de verdade e estudantes, depois o site, depois
  o motor mais rápido. Editor próprio saiu do plano.

## 1.0.1 (16/12/2026)

**Consertos**

- `div` com número grande arredondava para cima: `10000000000.7 div 1.0`
  dava `10000000001`. Agora só ignora o ruído do float (`0.3 div 0.1` continua
  dando `3`).
- `for a, a in ...` rodava calado, com o segundo `a` por cima do primeiro;
  agora é erro (`_` pode repetir).
- Formato do Python dentro da chave (`"{x:.2f}"`) agora diz que a Fuji não
  tem isso e mostra o `fuji.math.round(x, 2)`.

**Documentação**

- A referência diz que a conferência de unidades olha o código inteiro, como
  um compilador (inclusive função que ninguém chama), e que o `try` é o jeito
  de deixar uma conta errada de propósito.
- `docs/spec.md` com a gramática da 1.0 (`div`, `for a, b`, unidade e
  interpolação); deixa de se chamar "v0.2".

## 1.0.0 (15/12/2026)

A 1.0.0 é a 0.3.0-rc4 com os consertos abaixo. Não houve 0.3.0 final: quem
vem da 0.2.1 encontra as quebras e novidades da 0.3.0 nas seções de ensaio
logo abaixo. Nada de novo na linguagem desde a 0.3.0-rc4.

Ainda não testado: os pinos e a serial numa placa de verdade (Raspberry Pi e
Arduino), e alguém de fora instalando do zero.

**Novidades**

- Pacote sem Python do Raspberry Pi (`linux-arm64`): leva o gpiozero e o
  lgpio, e o `fuji.pinos` funciona sem instalar Python (conferido no build
  com a placa de mentira do gpiozero; numa placa de verdade, ainda não).
- Arquivo `LICENSE` com o texto da Apache 2.0 (a licença já declarada).

**Consertos**

- Conferência de unidades: não recusa mais um programa certo quando a conta
  errada está numa função que só roda dentro de um `try`.
- `"{x // 2}"` mostrava `x` sem avisar (o `//` virava comentário dentro da
  chave); agora para com erro e indica `div`.
- `\"` dentro da chave (`"{d[\"a\"]}"`) funciona; antes dava "faltou fechar
  a chave" com a chave fechada.
- Nome que não existe dentro do texto (`"/produtos/{id}"`) não manda mais
  "pôr entre aspas"; sugere `{{id}}`.
- Erro de sintaxe perto de um texto com `{valor}` mostra o texto escrito, e
  não a estrutura interna da Fuji.
- `div` que estoura (`1e308 div 1e-10`) dava ERRO INTERNO; agora explica.
- `fuji.pinos`: o PWM recusado num pino não sugere mais o próprio pino; os
  erros do Raspberry no pacote sem Python não mandam mais usar `apt`.

## 0.3.0-rc4 (15/12/2026)

**⚠ Quebra código antigo**

- **`{` dentro de texto abre um valor.** `"v = {v}"` mostra o valor de `v`.
  Texto com chave de verdade (JSON escrito à mão, por exemplo) troca `{` e `}`
  por `{{` e `}}` (ou `\{` e `\}`); sem isso a Fuji para com erro explicando.
- **`div` virou palavra reservada** (divisão inteira). Variável ou função
  chamada `div` precisa de outro nome.
- **`K`, `C` e `F` logo depois de um número são unidade** (temperatura).
  `2 C` é 2 graus Celsius; conta com variável leva `*` (`2 * C`).
- **`-40 C .em("F")`**: o `-` agora faz parte do número (antes valia depois do
  `.em`).
- **Erro de unidade aparece antes de rodar** quando é certo: um
  `print` que vinha antes da conta errada não aparece mais.

**Novidades**

- Linguagem: valor dentro do texto (`"Olá, {nome}"`, com qualquer conta),
  `lista.map(|x| ...)` e `lista.filter(|x| ...)`, `for chave, valor in d`,
  `a div b` (entre medidas: `10 m div 3 m` é `3`).
- Temperatura: `K`, `°C`/`C`, `°F`/`F`, com o deslocamento tratado. Diferença
  sai em `K`; somar duas temperaturas ou multiplicar `°C` é erro com dica;
  `fuji.unidades.media`. Exemplo `trilhas/engenharia/exemplos/aquecedor.fj`.
- Unidades conferidas no código inteiro antes da primeira linha rodar.
- Criptografia: `cifrar`/`decifrar` (AES-256-GCM) e `gerar_par`,
  `assinar_com_privada`, `conferir_com_publica` (Ed25519). Exemplo
  `firmware-assinado.fj`, com proteção contra downgrade.
- Robótica: `fuji.pinos` (Raspberry Pi: LED, botão, PWM, servo, motor) e
  `fuji.serial` (Arduino pelo USB), com modo simulado para treinar no PC.
  Ainda não testados numa placa de verdade.
- O pacote sem Python passa a levar a `cryptography` e o `pyserial`. Os pinos
  do Raspberry Pi continuam pela instalação com Python (gpiozero).
- Instalador: ignora tag que ainda não tem pacote publicado.
- Conserto: o REPL travava esperando mais linhas quando a mensagem de erro
  tinha `}`.

## 0.3.0-rc3 (14/12/2026)

- Mensagens de erro para quem nunca programou: vírgula decimal pede ponto,
  nome parecido sugere o certo, palavra solta sugere aspas, aspas curvas e `^`
  explicam o jeito da Fuji, e todo erro de execução mostra a linha.
- Instaladores: plano B pelo `releases.atom` quando a API do GitHub recusa, e
  desvio do `curl` do snap no Ubuntu.

## 0.3.0-rc2 (14/12/2026)

- Windows: instala colando direto `irm ... | iex` no PowerShell (a linha
  antiga dava erro num Windows 11 real).
- `.fj` salvo com BOM, em UTF-16 ou em ANSI abre normal (Bloco de Notas,
  `echo >` do PowerShell).
- Arquivo não encontrado: a Fuji mostra a pasta onde procurou e avisa do
  `ola.fj.txt`.
- Primeiros passos: como criar o `ola.fj` sem tropeçar.

## 0.3.0-rc1 (13/12/2026)

Primeira Fuji sem Python: `fuji.exe` (e equivalentes no Mac e no Linux),
gerado e testado no CI em 5 sistemas, com `SHA256SUMS.txt`.

**⚠ Quebra código antigo**

- `fuji arquivo.fj` que dá ERRO FUJI termina com código 1 (antes, 0).
- `fuji --test` sem pasta testa a pasta atual, e pasta sem teste nenhum é
  erro. Quem rodava na raiz do repositório agora diz a pasta:
  `fuji --test tests/examples`.

**Novidades**

- `fuji --version`.
- `install-dev.sh` e `install-dev.ps1` instalam o comando `fuji` de verdade
  (antes só o pytest) e `pip install -e .` voltou a funcionar.
- `import py.x` que não está instalado explica tudo em português.

## 0.2.1 (13/12/2026, commit 03d8a84)

- [Fuji em uma página](docs/referencia.md) e
  [Primeiros passos](docs/primeiros-passos.md), com cada exemplo testado.
- Argumento pelo nome em função Fuji (`f(n = 1)`) funciona; antes era
  ignorado.
- `match` com `Ok(v)` / `Err(e)` cria `v` e `e`, inclusive `Ok([a, b])`.
- `.valor` em `Ok`/`Err` (o `.value` continua funcionando).
- `conferir_senha` com texto adulterado e `hash_arquivo` sem permissão dão erro
  em português, em vez de `ERRO INTERNO`.

**⚠ Quebra código antigo:** o mesmo nome duas vezes (`f(a = 1, a = 2)`) é erro,
em função e em `type`; antes valia o último, sem aviso.

## 0.2.0 (12/12/2026, commit 001bad4)

Foco em robótica, engenharia e criptografia.

- Unidade na sintaxe: `2 m/s`, `500 ms`, `90 grau`, `1200 kg`.
- `fuji.robo` (robô de duas rodas simulado, com animação no navegador),
  `fuji.controle` (PID), `fuji.unidades` e `fuji.criptografia` (hash, HMAC,
  senha com PBKDF2, chave, token, Merkle).
- Sai o público iniciante (Skill #1 e #2) e a trilha de criptomoeda
  (`fuji.cripto`). Ficam no histórico do git.

**⚠ Quebra código antigo** (a Fuji tirou a cara de Python):

| O quê | 0.1 | 0.2 |
|---|---|---|
| `type()` de resultado | `"FujiOk"`, `"FujiErr"` | `"Ok"`, `"Err"` |
| `type()` de outros valores | `"NoneType"`, `"list"`, `"dict"`, `"tuple"`, `"FujiFunction"`, `"FujiInstance"` | `"null"`, `"List"`, `"Dict"`, `"Tuple"`, `"fn"`, o nome do `type` |
| Texto dentro de `Ok`, `Err`, campos, listas e dicionários | `Ok('oi')`, `[a, b]` | `Ok("oi")`, `["a", "b"]` |
| Número com expoente | `1e-05`, `1e+20` | `1e-5`, `1e20` |
| `d.keys()`, `d.values()`, `d.items()` | objeto do Python | lista |
| `len()` de número | `null` | erro explicando |
| `range()` com número quebrado (`range(2.5)`) | arredondava pra baixo | erro (`range(4 / 2)` continua valendo) |
| `true` e `false` em conta (`true + 1`) | viravam 1 e 0 | erro; `1 == true` é `false` |
| Função chamada com valores a mais ou a menos | ignorava ou dava "variável não definida" | erro dizendo quantos ela espera |
| Recursão funda | parava em ~150 níveis, em inglês | vai a alguns milhares de níveis e explica em português |
| `fuji.io` e `fuji.json` | `Err` com texto do Python (`[Errno 2]...`) | `Err` em português (`arquivo não encontrado: ...`) |
| Teste nativo que falha | `FAIL` | `FALHOU`, com `Esperava:` e `Veio:` |

Quem tinha `type(x) == "FujiOk"` troca por `type(x) == "Ok"`.

## 0.1.0 (10/12/2026, commit d22d301)

Primeiro commit do repositório: lexer, parser, interpretador, checagem de
tipos, CLI com REPL e `--test`, biblioteca padrão, ponte com o Python
(`py.numpy` e afins), exemplos e testes.
