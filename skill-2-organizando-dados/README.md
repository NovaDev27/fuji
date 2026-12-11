# Fuji: organizando dados, os gastos do mês

Skill #2 da Fuji, para iniciante brasileiro aprendendo a programar. Continua de onde a [Skill #1](../skill-1-primeiro-programa/) parou.

Em ~20 minutos você:
- cria um `type` com vários campos;
- monta uma lista de gastos;
- soma o total e o total por categoria com `for` e `if`;
- acha o maior gasto;
- roda 10 testes nativos, tudo em português.

## Começo rápido

Precisa da Fuji instalada e do ambiente virtual ativado, como na Skill #1. Depois, na pasta `fuji`:

```bash
cd skill-2-organizando-dados
fuji exemplos/gastos-do-mes.fj
fuji --test exemplos
```

Esperado no final: `1 suites, 10 casos, 0 falhas`

## O que tem aqui

- `SKILL.md` — quando usar, como usar, exemplo e limites
- `exemplos/gastos-do-mes.fj` — o programa dos gastos do mês
- `exemplos/gastos-do-mes_tests.fj` — 10 testes nativos
- `docs/passo-a-passo.md` — explicação do código, desafio e erros comuns

## Status

O código e os testes passam no Windows. O CI do repositório também roda esses testes no Linux, no Windows e no macOS.

Não é para produção. A Fuji é 0.1.0, para aprender e prototipar.
