# Formato do livro de contribuições, versão 1

Este documento diz exatamente como um livro de contribuições é escrito em
arquivo e como se confere. Ele existe pra que **qualquer pessoa confira um
livro sem rodar a Fuji**: o [verificador de referência](verificador/verificar_livro.py)
é um programa em Python que só usa a biblioteca padrão e a `cryptography`, e
o exemplo [`livro-formato-1.fj`](exemplos/livro-formato-1.fj) escreve e
confere o mesmo formato em Fuji. Os dois têm que concordar em todo livro.

O exemplo mais simples, [`livro-de-contribuicoes.fj`](exemplos/livro-de-contribuicoes.fj),
mostra as ideias (corrente de hashes, assinatura, fechamento e prova Merkle),
mas lá a chave de quem assina vem dentro da própria entrada: ele prova que a
entrada foi assinada por **uma** chave, não por **quem** diz ser. O formato 1
fecha isso com o cadastro: uma contribuição só vale se a chave do autor foi
cadastrada antes, no próprio livro, pela coordenação.

## O arquivo

- Texto UTF-8, **uma entrada por linha**, cada linha terminando em `\n`
  (um `\r` logo antes dele é ignorado, pra arquivo salvo no Windows).
- Cada linha é um objeto JSON na **forma canônica** (abaixo). Linha que não
  está na forma canônica é recusada, mesmo que o JSON "signifique" a mesma
  coisa: assim existe um único texto possível pra cada entrada, e o hash dele
  não depende de quem escreveu.
- Extensão sugerida: `.jsonl`.

### Forma canônica

- Um objeto plano: os valores são só **texto** ou **número inteiro**. Nada de
  número com vírgula, `true`/`false`, `null`, lista ou objeto dentro.
- Chaves em ordem crescente de código Unicode (todas as chaves do formato são
  minúsculas sem acento, então é a ordem alfabética comum).
- Sem espaço nenhum: `{"a":1,"b":"x"}`. Separador `,` entre pares e `:` entre
  chave e valor.
- Texto com os caracteres como são (UTF-8, sem `\u` pra acento). Como
  nenhum campo aceita aspas (`"`), barra invertida (`\`) nem caractere de
  controle (quebra de linha, tab e os outros abaixo de U+0020), a forma
  canônica nunca tem escape: cada texto aparece entre aspas exatamente como é.

Em Python: `json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))`.
Em Fuji: `json.canonico(obj)`.

### Hash de uma entrada

`hash(entrada)` = SHA-256 dos bytes UTF-8 da linha **sem** o `\n`, em
hexadecimal minúsculo (64 caracteres). Em Fuji: `cripto.hash(linha)`.

### Assinatura

Toda entrada tem o campo `assinatura`: Ed25519 (128 caracteres hexadecimais
minúsculos) sobre os bytes UTF-8 da forma canônica da **mesma entrada sem o
campo `assinatura`**. Quem deve assinar depende do tipo (tabela abaixo).

## Campos

Toda entrada tem estes cinco campos:

| Campo | Valor |
|---|---|
| `formato` | o inteiro `1` |
| `n` | posição da entrada no livro: 1, 2, 3... sem pular |
| `tipo` | um dos seis tipos abaixo |
| `anterior` | `hash` da entrada anterior; na entrada 1, 64 zeros |
| `assinatura` | a assinatura descrita acima |

E mais os campos do tipo, **nem um a mais nem um a menos**:

| Tipo | Campos próprios | Quem assina |
|---|---|---|
| `abertura` | `livro` (nome do livro), `coordenacao` (chave pública) | a chave em `coordenacao` |
| `cadastro` | `nome` (nome público do membro), `chave` (chave pública dele) | a coordenação atual |
| `revogacao` | `chave` (a chave que deixa de valer), `motivo` | a coordenação atual |
| `rotacao` | `nova` (a nova chave pública da coordenação) | a coordenação atual (a que está saindo) |
| `contribuicao` | `autor` (chave pública de quem contribuiu), `trabalho` (hash do trabalho) | a chave em `autor` |
| `fechamento` | `entradas` (quantas entradas vêm antes dele), `raiz` (raiz Merkle delas) | a coordenação atual |

Formato de cada valor:

- chave pública, `anterior`, `trabalho` e `raiz`: 64 caracteres hexadecimais
  minúsculos (`0-9a-f`);
- `livro`, `nome` e `motivo`: texto de 1 a 80 caracteres, sem aspas, sem
  barra invertida, sem caractere de controle e sem espaço no começo nem no
  fim;
- `formato`, `n` e `entradas`: inteiro (em JSON, sem ponto nem expoente).

O `trabalho` é o hash do que foi feito (um texto, um arquivo), não o trabalho
em si: o livro fica curto e não expõe o conteúdo.

## Como conferir

O verificador lê as linhas em ordem, guardando:

- a **coordenação atual** (chave pública);
- os **membros ativos** (chave → nome) e todas as chaves que já apareceram;
- os pares (nome, trabalho) já contados.

Pra cada linha, nesta ordem, e para no primeiro problema, dizendo o número da
entrada:

1. É um objeto JSON e está na forma canônica.
2. `formato` é 1.
3. `n` é a posição da linha (a primeira é 1).
4. `tipo` é conhecido e os campos são exatamente os do tipo, cada um no
   formato certo.
5. `anterior` é o hash da linha anterior (64 zeros na primeira).
6. A entrada 1 é `abertura`, e só ela.
7. A assinatura confere com a chave de quem deve assinar.
8. A regra do tipo:
   - `abertura`: a coordenação atual passa a ser `coordenacao`.
   - `cadastro`: a `chave` nunca apareceu antes no livro (nem como membro,
     nem como coordenação), e o `nome` não tem chave ativa. O membro fica
     ativo.
   - `revogacao`: a `chave` é de um membro ativo. Ele deixa de ser ativo. O
     que ele contribuiu antes continua valendo: foi assinado quando a chave
     valia, e a posição na corrente é o relógio.
   - `rotacao`: a `nova` nunca apareceu antes no livro. Ela vira a
     coordenação atual; a antiga não assina mais nada.
   - `contribuicao`: o `autor` é membro ativo, e o par (nome do autor,
     `trabalho`) ainda não foi contado. Usar o nome, e não a chave, faz a
     regra valer também pra quem perdeu a chave e foi cadastrado de novo.
   - `fechamento`: `entradas` é `n - 1`, e `raiz` é a raiz Merkle de todas as
     linhas antes dele.

Se o arquivo terminar sem problema, o livro está OK.

### A raiz publicada

Uma corrente certinha não mostra que alguém cortou as últimas entradas, e
qualquer um pode escrever um livro novo, com abertura própria, do zero. Por
isso a coordenação **publica fora do livro** (no site, no mural do clube) a
`raiz` de cada fechamento. Quem confere passa essa raiz pro verificador, e
ele exige que exista no livro um fechamento com ela. Como a abertura é a
primeira folha da Merkle, a raiz publicada também amarra qual livro é esse.

Entradas depois do último fechamento estão na corrente, mas ainda não estão
seladas: dá pra cortar essas sem ninguém perceber até o próximo fechamento.

## Raiz e prova Merkle

As folhas são as linhas do livro (texto, sem o `\n`):

- folha = SHA-256( `0x00` + bytes UTF-8 da linha ), em hexadecimal;
- nó = SHA-256( `0x01` + bytes ASCII de (hex da esquerda + hex da direita) ),
  em hexadecimal;
- num nível com quantidade ímpar, o último sobe sozinho, sem ser repetido;
- a raiz é o que sobra quando o nível tem um só.

Os prefixos `0x00` e `0x01` separam folha de nó: uma folha não pode se passar
por nó.

A prova de que a linha `i` está na raiz é uma lista de passos, de baixo pra
cima. Cada passo é `"e:<hex>"` (o irmão está à esquerda) ou `"d:<hex>"` (o
irmão está à direita). Quando o nó da vez sobe sozinho, não há passo. Pra
conferir: comece pela folha da linha e, a cada passo, combine com o irmão do
lado indicado; no fim tem que dar a raiz. Uma prova com mais de 64 passos é
recusada. Em Fuji: `cripto.prova_merkle(linhas, i)` e
`cripto.conferir_prova_merkle(linha, prova, raiz)`.

## O que este formato não resolve

- **A chave da coordenação é o ponto de confiança.** Quem tem a privada dela
  cadastra, revoga e fecha. Se ela vazar, a saída é uma `rotacao` assinada
  antes que o vazamento seja usado. Chaves separadas para cadastro e
  fechamento ficam para uma versão futura.
- **Quem é a pessoa por trás de um nome** se prova fora do livro (um perfil
  público com a chave). O livro registra a ligação nome → chave.
- **Guardar a chave privada** é com cada membro. A Fuji tem
  `cripto.cifrar_com_senha` pra guardar a privada num arquivo.
- **Data e hora** não entram: a ordem na corrente, selada pelos fechamentos, é
  o relógio do livro.
