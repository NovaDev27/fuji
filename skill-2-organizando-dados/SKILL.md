# Skill: Fuji — organizando dados: os gastos do mês

## Quando usar
- Você já fez a Skill #1 (instalou a Fuji e rodou os primeiros testes) e quer dar o próximo passo.
- Você quer aprender a guardar vários dados juntos e fazer contas com eles: `type`, lista, `for` e `if`. Ainda sem backend, sem banco e sem ML.

## O que você vai fazer (em ~20 minutos)
1. Criar um `type Gasto` com três campos.
2. Montar uma lista de gastos e mostrar cada um na tela.
3. Somar o total e o total por categoria.
4. Achar o maior gasto, tratando a lista vazia com `Result`.
5. Rodar 10 testes nativos.

## Pré-requisito
A [Skill #1](../skill-1-primeiro-programa/SKILL.md) feita: a Fuji instalada e o ambiente virtual ativado, com o comando `fuji` funcionando.

## Como usar
Na pasta `fuji`, com o ambiente virtual ativado:
```bash
cd skill-2-organizando-dados
fuji exemplos/gastos-do-mes.fj
fuji --test exemplos
```

Saída esperada do último comando:
```
1 suites, 10 casos, 0 falhas
```

Depois, leia `docs/passo-a-passo.md`. Ele explica o código pedaço por pedaço e termina com um desafio.

## Exemplo
```fuji
type Gasto {
    descricao: str
    centavos: int
    categoria: str
}

fn total_da_categoria(gastos: [Gasto], categoria: str) -> int {
    let soma = 0
    for g in gastos {
        if g.categoria == categoria {
            soma = soma + g.centavos
        }
    }
    return soma
}
```

Teste nativo:
```fuji
test "categoria que nao existe da zero" {
    esperar(total_da_categoria(exemplo(), "lazer")).ser(0)
}
```

## Por que centavos
O valor é guardado em centavos (`int`), e não em reais com vírgula (`float`). Conta com `float` erra (`0.1 + 0.2` dá `0.30000000000000004`), e em dinheiro isso vira centavo sumindo.

## O que ainda não faz
- O arquivo de testes repete as funções, porque a Fuji 0.1 ainda não importa outro arquivo `.fj`.
- O valor aparece sem ponto de milhar: `R$ 1493,45`, e não `R$ 1.493,45`.
- A Fuji 0.1 não avisa alguns erros:
  - `=` no lugar de `==` dentro do `if`;
  - `Gasto(...)` com valores na quantidade, no tipo ou na ordem errados.

  O fim de `docs/passo-a-passo.md` mostra cada um.
- A categoria é texto exato: `"casa"` é diferente de `"Casa"`, e o acento conta.
- A Fuji é 0.1.0, para aprender e prototipar. Não é para produção.

## Arquivos
- `exemplos/gastos-do-mes.fj` — o programa dos gastos do mês
- `exemplos/gastos-do-mes_tests.fj` — 10 testes nativos
- `docs/passo-a-passo.md` — explicação do código, desafio e erros comuns
