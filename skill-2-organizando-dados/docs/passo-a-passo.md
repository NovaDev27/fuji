# Skill #2 passo a passo: organizando os gastos do mês

Este guia explica o arquivo `exemplos/gastos-do-mes.fj`, pedaço por pedaço.

Antes de começar, você precisa ter feito a [Skill #1](../../skill-1-primeiro-programa/), com a Fuji instalada e o comando `fuji` funcionando.

## Entrar na pasta da skill

Abra o terminal na pasta `fuji`, ative o ambiente virtual como na Skill #1 e entre na pasta desta skill:

```bash
cd skill-2-organizando-dados
fuji exemplos/gastos-do-mes.fj
```

A saída completa:

```
Gastos do mês:
- Aluguel: R$ 900,00 (casa)
- Mercado: R$ 320,50 (comida)
- Luz: R$ 127,90 (casa)
- Padaria: R$ 18,75 (comida)
- Ônibus: R$ 26,40 (transporte)
- Internet: R$ 99,90 (casa)

Total: R$ 1493,45
Casa: R$ 1127,80
Comida: R$ 339,25
Transporte: R$ 26,40

Ok('Maior gasto: Aluguel (R$ 900,00)')
Err('Nenhum gasto na lista')

Tentando cadastrar gastos novos:
Ok(Gasto { descricao: 'Farmácia', centavos: 4500, categoria: 'saúde' })
Err('Texto deve ter no minimo 2 caractere(s), tem 1')
Err('O valor precisa ser maior que zero')
```

- As linhas com `Ok(...)` deram certo.
- As linhas com `Err(...)` foram recusadas, e o texto entre parênteses diz o motivo.

É o mesmo `Ok`/`Err` da Skill #1. A parte 6 explica de onde eles vêm.

## 1. `type`: juntar dados que andam juntos

Um gasto tem três informações: o que foi, quanto custou e em qual categoria entra. Em vez de três variáveis soltas, a gente cria um **tipo**:

```fuji
type Gasto {
    descricao: str
    centavos: int
    categoria: str
}
```

Cada linha é um **campo**, com nome e tipo:
- `str` é texto;
- `int` é número inteiro.

Para criar um gasto, passe os valores na mesma ordem dos campos:

```fuji
let luz = Gasto("Luz", 12790, "casa")
print(luz.descricao)   // Luz
print(luz.centavos)    // 12790
```

O ponto (`luz.descricao`) lê um campo.

## 2. Por que centavos, e não reais com vírgula?

Computador erra conta com número quebrado (`float`). Em quase toda linguagem, inclusive na Fuji:

```fuji
print(0.1 + 0.2)   // 0.30000000000000004
```

Com dinheiro, esse erro vira centavo sumindo. A solução usada por bancos e lojas é guardar tudo em **centavos**, como número inteiro:
- R$ 127,90 vira `12790`;
- inteiro não tem erro de arredondamento.

Para mostrar na tela, a função `reais` converte de volta:

```fuji
fn reais(centavos: int) -> str {
    let inteiro = int(centavos / 100)   // 12790 / 100 = 127.9, int() corta para 127
    let resto = centavos % 100          // % é o resto da divisão: 90
    if resto < 10 {
        return "R$ " + str(inteiro) + ",0" + str(resto)   // 105 vira "R$ 1,05"
    }
    return "R$ " + str(inteiro) + "," + str(resto)
}
```

O `if resto < 10` existe por causa de valores como `105`. Sem ele, o resto 5 sairia como "R$ 1,5" em vez de "R$ 1,05".

## 3. Lista: vários gastos de uma vez

Uma lista fica entre colchetes `[ ]`, com os itens separados por vírgula:

```fuji
let gastos = [
    Gasto("Aluguel", 90000, "casa"),
    Gasto("Mercado", 32050, "comida"),
    Gasto("Luz", 12790, "casa"),
]
```

- O tipo de uma lista de gastos se escreve `[Gasto]`.
- `gastos.len()` diz quantos itens a lista tem.
- `gastos[0]` pega o primeiro. A contagem começa no zero.

## 4. `for`: passar por cada item

```fuji
fn total(gastos: [Gasto]) -> int {
    let soma = 0
    for g in gastos {
        soma = soma + g.centavos
    }
    return soma
}
```

Leia como "para cada `g` dentro de `gastos`, faça...". A cada volta:
- `g` é um gasto diferente;
- a soma cresce com o valor dele.

## 5. `if` dentro do `for`: filtrar

Para somar só uma categoria, coloque um `if` dentro do `for`:

```fuji
for g in gastos {
    if g.categoria == categoria {
        soma = soma + g.centavos
    }
}
```

- `==` compara se os dois lados são iguais.
- Atenção: um `=` só **guarda** um valor; dois `==` **comparam**.

**A categoria tem que ser escrita exatamente igual.** Para o computador:
- `"casa"` e `"Casa"` são textos diferentes, por causa da letra maiúscula;
- `"saude"` e `"saúde"` também são diferentes, por causa do acento.

Se você cadastrar um gasto como `"Casa"` e somar `"casa"`, ele fica de fora da soma, e nenhum erro aparece. Escolha um jeito de escrever cada categoria e use sempre o mesmo.

## 6. Lista vazia e `Result`, igual à Skill #1

Qual é o maior gasto de uma lista vazia? Não existe. Em vez de travar o programa, a função devolve um `Err`:

```fuji
fn maior_gasto(gastos: [Gasto]) -> Result<Gasto, str> {
    if gastos.len() == 0 {
        return Err("Nenhum gasto na lista")
    }
    let maior = gastos[0]
    for g in gastos {
        if g.centavos > maior.centavos {
            maior = g
        }
    }
    return Ok(maior)
}
```

A ideia: começa achando que o primeiro é o maior. Depois passa por todos e troca sempre que achar um mais caro.

Para mostrar o resultado, a função `mostrar_maior` usa o `?` da Skill #1:

```fuji
fn mostrar_maior(gastos: [Gasto]) -> Result<str, str> {
    let g = maior_gasto(gastos)?
    return Ok("Maior gasto: " + g.descricao + " (" + reais(g.centavos) + ")")
}
```

O `?` depois de `maior_gasto(gastos)` quer dizer:
- se veio `Ok`, tira o gasto de dentro e guarda em `g`;
- se veio `Err`, para a função aqui e devolve o mesmo `Err`.

Por isso a lista cheia imprime `Ok('Maior gasto: Aluguel (R$ 900,00)')` e a lista vazia imprime `Err('Nenhum gasto na lista')`.

A mesma ideia vale para criar um gasto novo:
- `novo_gasto` recusa descrição muito curta, usando o `fuji.validar.tamanho_minimo` da Skill #1;
- e recusa valor zero ou negativo.

## 7. Rodar os testes

```bash
fuji --test exemplos
```

Esperado:

```
1 suites, 10 casos, 0 falhas
```

Os testes ficam em `exemplos/gastos-do-mes_tests.fj`. Cada um confere uma coisa pequena:

```fuji
test "total de lista vazia e zero" {
    esperar(total([])).ser(0)
}
```

Teste bom também cobre o caso chato, como a lista vazia, a categoria que não existe ou o valor zero. É nesses casos que o programa costuma quebrar.

> A Fuji 0.1 ainda não importa outro arquivo `.fj`. Por isso o arquivo de testes repete as funções. Se você mudar uma função em `gastos-do-mes.fj`, mude também no arquivo de testes.

## Desafio

Crie a função `quantos_da_categoria(gastos, categoria)`, que devolve **quantos** gastos existem numa categoria, e não quanto eles somam. Depois escreva um teste para ela.

Dica: é quase igual a `total_da_categoria`. Só muda o que você soma.

<details>
<summary>Ver uma resposta</summary>

```fuji
fn quantos_da_categoria(gastos: [Gasto], categoria: str) -> int {
    let quantidade = 0
    for g in gastos {
        if g.categoria == categoria {
            quantidade = quantidade + 1
        }
    }
    return quantidade
}

test "conta os gastos de casa" {
    let gastos = [
        Gasto("Aluguel", 90000, "casa"),
        Gasto("Mercado", 32050, "comida"),
        Gasto("Luz", 12790, "casa"),
    ]
    esperar(quantos_da_categoria(gastos, "casa")).ser(2)
}
```

</details>

## Se der erro

Quando acha um erro, a Fuji mostra uma moldura com a linha, a coluna e uma dica. Mas tem erro que a Fuji 0.1 **não** avisa.

**Esqueceu uma vírgula entre os itens da lista.**
- A Fuji avisa: `Esperava 'RBRACKET', mas encontrei 'Gasto'`.
- A linha da moldura é a de **baixo** do erro. A vírgula que falta está no fim da linha de cima.

**Usou `=` no lugar de `==` dentro do `if`.** A Fuji 0.1 não avisa direito:
- com uma variável (`if x = 2`), ela **troca o valor** de `x` e entra no `if` sem reclamar;
- com um campo (`if g.categoria = "casa"`), aparece `ERRO INTERNO FUJI`.

Para comparar, use sempre dois sinais de igual.

**Errou os valores ao criar um gasto.** A Fuji 0.1 **não confere** os valores que você passa para o `Gasto(...)`: nem a quantidade, nem o tipo, nem a ordem. Tudo isto é aceito **sem erro nenhum**:
- `Gasto("Luz", 127,90, "casa")`: o valor foi escrito com vírgula. A Fuji entende 4 valores, então `centavos` vira 127 e `categoria` vira 90.
- `Gasto(12790, "Luz", "casa")`: a ordem está trocada. A descrição vira 12790 e o valor vira "Luz".
- `Gasto("Luz", 12790)`: falta a categoria, e ela vira `null`.

Confira sempre a ordem dos campos: descrição, centavos e categoria. O valor vai em centavos e sem vírgula: `12790`.

**Esqueceu os zeros dos centavos.** R$ 900,00 é `90000`, e não `900`.
- Quem escreve `Gasto("Aluguel", 900, "casa")` cria um aluguel de **R$ 9,00**, e nenhum erro aparece.
- Uma conta rápida ajuda: o valor em reais vezes 100.

Os testes existem justamente para pegar esses erros silenciosos.

**Tentou mudar um campo, como `g.centavos = 100`.** Na Fuji 0.1 isso dá `ERRO INTERNO FUJI`. Por enquanto, crie um gasto novo com o valor certo.
