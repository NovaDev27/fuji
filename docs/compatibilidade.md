# Bibliotecas Python na Fuji

O que funciona, o que não funciona e o que ninguém conferiu ainda. Conferido em
24/12/2026, rodando cada item. Os exemplos desta página rodam nos testes
(`tests/test_avisos_e_bibliotecas.py`).

`import py.nome` abre qualquer biblioteca instalada no Python que roda a Fuji. Na
Fuji instalada **sem Python** só existe a biblioteca padrão dele (`json`, `re`,
`sqlite3`...): para pandas ou Flask, instale a Fuji com Python
([README](../README.pt-BR.md)).

## O que a ligação com o Python aceita

| Recurso | Como fica na Fuji |
|---|---|
| Argumento com nome | `pd.read_csv(arquivo, sep = ";")` |
| Função da Fuji como callback | `coluna.apply(\|x\| x * 10)` |
| Decorador | `@app.route("/soma", methods = ["POST"])` antes de `fn` |
| `with` | `with app.app_context() { ... }` |
| Herdar de classe Python | `type Tarefa extends py.threading.Thread { ... }` |
| Fatia, tupla e dicionário | `a[1:4]`, `(1, 2)`, `{"a": 1}` |
| Comparar uma coluna inteira | `df[df.cidade == "SP"]` |
| Pegar o erro da biblioteca | `try { ... } catch e { ... }` |

```fuji
import py.json
import py.threading

try { py.json.loads("isto não é JSON") } catch e { print("deu erro") }   // → deu erro

type Tarefa extends py.threading.Thread {
    fn run(self) { print("rodando") }
}
let t = Tarefa()
t.start()                                       // → rodando
t.join()
```

## O que não funciona

| Falta | O que fazer |
|---|---|
| `a, b = f()` de uma vez | `let r = f()` e depois `r[0]`, `r[1]` |
| Os operadores `&` e `\|` (filtro composto do pandas) | `(df.a > 1).__and__(df.b > 2)` |
| Vírgula no índice: `m[0, 1]`, `df.iloc[0, 1]` | ponha a tupla: `m[(0, 1)]`, `df.iloc[(0, 1)]` |
| Várias tarefas `async` ao mesmo tempo (`asyncio.gather`) | `await` espera uma de cada vez; use `py.threading` |
| Decorador em `async fn` | use `fn` comum |
| Passar valores ao criar um tipo com `extends` | crie sem valores e preencha depois |
| Campo de classe num tipo com `extends` | não tem jeito hoje: o `let` vale para cada objeto, não para a classe. Por isso **modelos de ORM não funcionam** (peewee, SQLAlchemy, Django, Pydantic) |

## Bibliotecas conferidas

| Biblioteca | Versão | Situação |
|---|---|---|
| **pandas** | 3.1.1 | Funciona: ler CSV, filtrar, ordenar, agrupar, `apply` |
| **numpy** | 2.5.5 | Funciona: contas, máscara, fatia |
| **Flask** | 3.1.3 | Funciona: GET, POST com JSON, página de erro, blueprint, `MethodView`, `app_context` |
| **Jinja2** | 3.1.6 | Funciona. Dentro de um texto da Fuji, `{{{{ nome }}}}` vira o `{{ nome }}` do Jinja |
| **sqlite3** | a do Python | Funciona, e o `fuji.db` já devolve `Ok` ou `Err` |
| **pydantic** | 2.14.4 | Em parte: `TypeAdapter(py.builtins.int)` valida; modelo com `BaseModel`, não |
| **httpx** | 0.28.1 | Só conferido que o cliente é criado; nenhum pedido foi feito |
| **peewee** | 4.5.3 | Modelos não funcionam |

```fuji
import py.numpy as np
import py.pandas as pd

let df = pd.DataFrame({"cidade": ["SP", "RJ", "SP"], "vendas": [10, 20, 30]})
print(df[df.cidade == "SP"].vendas.sum())       // → 40
print(df.vendas.apply(|x| x * 2).max())         // → 60
print(np.arange(5)[1:4].tolist())               // → [1, 2, 3]
```

```fuji
import py.flask

let app = py.flask.Flask("loja")

@app.route("/soma", methods = ["POST"])
fn soma() {
    let corpo = py.flask.request.get_json()
    return py.flask.jsonify({"total": corpo["a"] + corpo["b"]})
}

let cliente = app.test_client()
print(cliente.post("/soma", json = {"a": 2, "b": 3}).get_json())   // → {"total": 5}
```

## Não conferidas agora

- **scikit-learn e PyTorch:** há exemplos em `tests/examples`, mas os testes deles só
  rodam onde a biblioteca está instalada, e isso não acontece na checagem automática.
- **psycopg2 (PostgreSQL):** o `fuji.db` tem as funções `pg_*`; falta conferir com um
  servidor de verdade.
- **FastAPI, SQLAlchemy, Django, matplotlib** e o resto: ninguém rodou nesta versão.
  A tabela "O que não funciona" ajuda a prever onde vai travar.

Usou uma que não está aqui? [Conte como foi](https://github.com/NovaDev27/fuji/issues).
