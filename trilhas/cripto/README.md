# Trilha Cripto: blockchain por dentro

> **Antes desta trilha:** faça a [Skill #1](../../skill-1-primeiro-programa/SKILL.md)
> e a [Skill #2](../../skill-2-organizando-dados/SKILL.md). O exemplo usa
> `type`, `Result`, `?` e atribuição de campo, que elas ensinam.

Antes de colocar dinheiro em cripto, dá pra entender como ela funciona
montando uma. Aqui você faz uma blockchain de brinquedo em Fuji, com prova de
trabalho, e vê o que acontece quando alguém frauda um bloco.

```fuji
import fuji.cripto

let m = fuji.cripto.minerar("Ana paga 15000 sats a Bia", 3)
print(m.hash)      // 000... (começa com 3 zeros)
print(m.tentativas)   // quantas tentativas até achar (nonce + 1)
```

**Regra de projeto:** `fuji.cripto` não acessa a internet, não guarda chave
privada e não manda ordem para corretora. Tudo roda no seu computador. Um
teste no CI confere isso.

## O que tem aqui

| Arquivo | O que é |
|---|---|
| `exemplos/mini-blockchain.fj` | 3 blocos minerados e encadeados; depois um bloco é alterado e a validação aponta qual foi. |
| `exemplos/cripto_tests.fj` | 11 testes nativos de hash, mineração, Merkle e satoshi. |

Para rodar, na pasta `fuji` com o ambiente virtual ativado:

```bash
cd trilhas/cripto
fuji exemplos/mini-blockchain.fj
fuji --test exemplos
```

Saída esperada do último comando: `1 suites, 11 casos, 0 falhas`.

## `fuji.cripto`

- `fuji.cripto.sha256(texto)` devolve o hash (64 letras hexadecimais).
- `fuji.cripto.minerar(dados, zeros)` procura o primeiro `nonce` em que
  `sha256("dados|nonce")` começa com `zeros` zeros. Devolve um objeto com
  `.nonce`, `.hash` e `.tentativas`. Aceita de 0 a 5 zeros (cada zero a mais
  multiplica o trabalho por 16).
- `fuji.cripto.conferir(dados, nonce, hash, zeros)` diz se a mineração é válida.
- `fuji.cripto.merkle(lista)` calcula a raiz de Merkle de uma lista de textos.
  **Cuidado:** como no Bitcoin, o último item ímpar é repetido, então
  `["a","b","c"]` e `["a","b","c","c"]` dão a mesma raiz. A raiz sozinha não
  prova quantos itens havia: guarde a quantidade junto.
- `fuji.cripto.btc_para_sats("0,00065")` devolve `Ok(65000)`. Recebe texto de
  propósito: número com vírgula em float dá erro de arredondamento. Valor
  negativo ou acima de 21 milhões de BTC volta como `Err` (não existe tanto BTC).
- `fuji.cripto.sats_para_btc(65000)` devolve `"0.00065000"`. Negativo ou acima
  do limite dá erro.

## Limites honestos

A mineração e a raiz de Merkle seguem a ideia do Bitcoin, mas não são byte a
byte iguais a ele (o Bitcoin usa SHA-256 duplo sobre binário). É para
aprender, não para minerar de verdade. Nada aqui é recomendação de
investimento. Mais em [`docs/objetivos.md`](../../docs/objetivos.md).
