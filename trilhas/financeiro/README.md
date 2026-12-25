# Trilha Financeiro: dinheiro que não perde centavo

> **A linguagem em uma página:** [Fuji em uma página](../../docs/referencia.md)
> tem toda a sintaxe (variável, função, `type`, `Result`, teste, unidade) com
> exemplo que roda. Deixe aberta do lado.

Em quase toda linguagem, `0.1 + 0.2` dá `0.30000000000000004`. Num sistema de
pagamento, essa sobra vira diferença no fechamento. A `fuji.financeiro` guarda
dinheiro em centavos inteiros e para quando uma conta não faz sentido, do mesmo
jeito que a Fuji já para quando você soma metro com segundo.

```fuji
import fuji.financeiro as fin

let conta = fin.reais("100,00")
print(conta.dividir(3))                     // [R$ 33,34, R$ 33,33, R$ 33,33]
print(fin.taxa(1.99, "mes").em("ano"))      // 26,675055% ao ano

print(conta + fin.dinheiro(10, "USD"))      // para com erro: BRL com USD
```

## O que tem aqui

| Arquivo | O que é |
|---|---|
| `exemplos/conta-digital.fj` | Um serviço com depósito, transferência e estorno. O pedido que chega duas vezes não paga duas vezes, e ninguém gasta o que não tem. |
| `exemplos/emprestimo.fj` | Tabela Price com vencimento em dia útil, custo efetivo total com tarifa e parcela em atraso. |
| `exemplos/cobranca.fj` | Confere CPF e CNPJ, gera e lê Pix copia e cola e lê boleto. |
| `exemplos/financeiro_tests.fj` | 9 testes nativos. |

```bash
fuji exemplos
cd fuji-exemplos
fuji trilhas/financeiro/exemplos/conta-digital.fj
fuji --test trilhas/financeiro/exemplos
```

## O que existe

**Dinheiro**

| Função | O que faz |
|---|---|
| `reais(v)`, `dinheiro(v, "USD")`, `centavos(1050)` | Cria. Aceita `"1.234,56"`, `"1234.56"`, inteiro e número com até 2 casas. Moedas: BRL, USD, EUR, GBP e JPY |
| `ler_dinheiro(texto)` | O mesmo, para o que veio de fora: `Ok` ou `Err`. Recusa `"1.234"`, que tem dois sentidos |
| `+` `-` `<` `==`, `* inteiro` | Só entre dinheiro da mesma moeda |
| `v.dividir(3)`, `v.repartir([70, 20, 10])` | Partes que somam o total |
| `v.vezes(1.05)`, `v.porcento(10)`, `v.converter("BRL", 5.43)` | Arredondam no centavo. O último valor escolhe como: `"par"` (padrão), `"cima"` ou `"truncar"` |
| `v.centavos`, `v.decimal`, `v.moeda` | Para guardar no banco de dados ou mandar numa API |
| `somar(lista)` | Total de uma lista |

**Juros**

| Função | O que faz |
|---|---|
| `taxa(2, "mes")` | Taxa com período: `"mes"`, `"ano"` ou `"dia util"` (252 por ano). `.em("ano")` dá a equivalente |
| `juros_simples(v, taxa, n)`, `juros_compostos(v, taxa, n)` | O valor no fim |
| `cdi(v, taxa_ano, 100, dias)` | Rendimento bruto por X% do CDI, com a taxa parada |
| `price(v, taxa_mes, n)`, `sac(v, taxa_mes, n)` | Lista de parcelas. A última acerta os centavos |
| `cet(recebido, data, pagamentos)` | Custo efetivo total ao ano |
| `atraso(v, 2, 1, dias)` | 2% de multa e 1% ao mês, contados por dia |

**Documento, Pix e boleto** (devolvem `Ok` ou `Err`)

| Função | O que faz |
|---|---|
| `cpf(texto)`, `cnpj(texto)` | Confere e formata. O CNPJ com letras já funciona |
| `esconder(texto)` | `***.982.247-**`, para tela e log |
| `chave_pix(texto)` | Diz o tipo e devolve a chave no formato do Pix |
| `pix_copia_e_cola(chave, nome, cidade, valor, id)` | O código do Pix estático |
| `ler_pix(texto)` | Abre o código, estático ou dinâmico, e confere se foi alterado |
| `boleto(texto)` | Valor, vencimento e banco, pela linha digitável ou pelo código de barras |

**Dia útil bancário** (datas em `"AAAA-MM-DD"`)

`feriados(ano)`, `dia_util(data)`, `proximo_dia_util(data)`,
`somar_dias_uteis(data, n)` e `dias_uteis(de, ate)`. São os feriados nacionais
da lista da ANBIMA, conferidos com os anos de 2025 a 2027.

**Livro-razão**

| Função | O que faz |
|---|---|
| `razao()`, `abrir_razao("livro.jsonl")` | Livro na memória ou gravado em arquivo |
| `livro.conta(nome, tipo)` | `ativo`, `passivo`, `patrimonio`, `receita` ou `despesa`. Saldo de cliente é passivo. Um `true` no fim deixa a conta ficar negativa |
| `livro.lancar(id, descricao, debitos, creditos)` | Débito e crédito têm que bater |
| `livro.transferir(id, de, para, valor)` | Entre duas contas do mesmo lado |
| `livro.estornar(id, novo_id, motivo)` | Desfaz sem apagar |
| `livro.saldo(nome)`, `livro.extrato(nome)`, `livro.balancete()`, `livro.tem_conta(nome)` | Consultas |
| `livro.conferir()`, `livro.selo` | Refaz o livro inteiro. O selo é o hash da última linha |

Repetir um `id` com os mesmos dados devolve `Ok` sem lançar de novo. No arquivo,
cada linha vai para o disco antes de valer e leva o hash da anterior.

## O que ela não faz

- **Não fala com banco.** Não envia Pix, não registra boleto e não consulta saldo.
  Para isso é preciso o contrato e a API de uma instituição autorizada.
- **Não diz se é verdadeiro.** Um CPF pode estar certo na conta e não existir. Um
  Pix ou boleto falso também passa na conferência dos dígitos: quem recebe de
  verdade é o que o banco mostra antes de confirmar.
- **CNPJ com letras tem um furo que é da regra oficial:** trocar `A` por `6`, por
  exemplo, dá os mesmos dígitos verificadores. Confira o nome da empresa também.
- **Não calcula imposto** (IOF, IR) nem confere se um contrato está dentro da lei.
- **Não conhece feriado de estado nem de cidade.**
- **O livro é para um programa por vez** e refaz tudo ao abrir. Serve para
  protótipo, ferramenta interna e aprendizado; volume de banco pede banco de dados.
- **O hash mostra edição no meio do arquivo, não quem refez o arquivo todo.** Guarde o
  `livro.selo` em outro lugar e confira com `livro.conferir(selo)`.
- **Ninguém de fora auditou.** Antes de usar com dinheiro de verdade, peça revisão.
