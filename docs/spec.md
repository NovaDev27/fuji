# Especificação da Fuji (gramática e notas técnicas)

> **Para aprender e consultar a linguagem, use a
> [referência](referencia.md)**, que vale para a 1.0 e tem cada exemplo testado
> no CI. Este arquivo guarda a gramática (atualizada para a 1.0) e as notas
> técnicas escritas na v0.2 (nomes de tipo, servidor, Python e ML). O que
> mudou de uma versão para outra está no [CHANGELOG](../CHANGELOG.md).

## Nomes de tipo (o que `type()` devolve)

| Valor | `type()` |
|---|---|
| `1`, `1.5`, `"a"`, `true`, `null` | `int`, `float`, `str`, `bool`, `null` |
| `[1]`, `{"a": 1}`, `(1, 2)` | `List`, `Dict`, `Tuple` |
| `Ok(1)`, `Err("x")` | `Ok`, `Err` |
| função, lambda, função de módulo, método | `fn` |
| instância de `type Ponto { ... }` | `Ponto` |
| `slice(1, 3)` | `Fatia` |
| `5 m` | `Medida` (objetos de módulo usam o nome da classe: `Robo`, `Arena`) |

A regra: **minúsculo** é o nome que você escreve numa anotação de tipo
(`int`, `float`, `str`, `bool`, `null`, `fn`); **maiúsculo** é tipo composto
ou criado por alguém (`List`, `Dict`, `Tuple`, `Result`, `Ok`, `Err` e os seus
`type`). Nenhum nome do Python (`NoneType`, `FujiOk`, `dict_keys`...) aparece
pra quem programa em Fuji: isso é conferido por `tests/test_sem_python.py`.

## O que entrou na v0.2

| Feature | Descrição |
|---------|-----------|
| **Tuple literals** | `(1, 2, 3)`, `(1,)`, `()` |
| **Dict literals** | `{"a": 1, "b": 2}`, `{}` |
| **Slice syntax** | `arr[1:4]`, `arr[::2]`, `arr[::-1]`, `arr[:3]` |
| **Async/await real** | `async fn fetch() { ... }` + `await fetch()` com asyncio |
| **Pattern matching** | Destructuring `[a, b]`, guards `n if n > 0`, or-patterns `1 \| 2` |
| **Type checker** | Opcional: `Interpreter(check_types=True)` valida tipos |
| **`imut` enforcement** | `let imut x = 1; x = 2` → erro em runtime |
| **`pub` keyword** | `pub fn`, `pub type`, `pub let` (parser) |
| **Stdlib expansion** | `fuji.json`, `fuji.http`, `fuji.datetime` |

## Gramática EBNF (simplificada, 1.0)

```ebnf
program      ::= statement*

statement    ::= decorator* (let_stmt | fn_decl | type_decl | if_stmt
               | for_stmt | while_stmt | return_stmt
               | match_stmt | import_stmt | test_block
               | with_stmt | try_stmt
               | expr_stmt)

let_stmt     ::= "let" ["imut"] IDENT [":" type] "=" expr
fn_decl      ::= ["async"] "fn" IDENT "(" params? ")" ["->" type] block
decorator    ::= "@" expr
pub_decl     ::= "pub" (fn_decl | type_decl | let_stmt)
type_decl    ::= "type" IDENT "{" field* "}"
if_stmt      ::= "if" expr block ["else" (if_stmt | block)]
for_stmt     ::= "for" IDENT ("," IDENT)* "in" expr block   // for chave, valor in d
while_stmt   ::= "while" expr block
return_stmt  ::= "return" expr?
match_stmt   ::= "match" expr "{" arm* "}"
arm          ::= pattern ("|" pattern)* ["if" expr] -> (expr | block)
pattern      ::= expr | list_pattern | tuple_pattern
list_pattern ::= "[" [pattern ("," pattern)* [","]] [".." IDENT] "]"
tuple_pattern ::= "(" [pattern ("," pattern)+ [","]] ")"
import_stmt  ::= "import" path ["as" IDENT]
with_stmt    ::= "with" expr ["as" IDENT] block
try_stmt     ::= "try" block "catch" IDENT block
test_block   ::= "test" STRING block
expr_stmt    ::= expr

block        ::= "{" statement* "}"
params       ::= param ("," param)*
param        ::= IDENT ":" type ["=" expr]
field        ::= IDENT ":" type
arm          ::= expr "->" (expr | block)
path         ::= IDENT ("." IDENT)*

type         ::= base_type "?"?
base_type    ::= "int" | "float" | "str" | "bool" | "any"
               | "[" type "]"
               | "{" type ":" type "}"
               | "Result" "<" type "," type ">"
               | IDENT

expr         ::= null_coal
null_coal    ::= logic ("??" logic)*
logic        ::= compare (("and"|"or") compare)*
compare      ::= add (("=="|"!="|"<"|">"|"<="|">=") add)*
add          ::= mul (("+"|"-") mul)*
mul          ::= unary (("*"|"/"|"%"|"div") unary)*
unary        ::= ("-" | "not" | "await") unary | postfix
postfix      ::= primary (call | index | member | "?")*
call         ::= "(" (arg ("," arg)*)? ")"
arg          ::= expr | IDENT "=" expr
index        ::= "[" (slice | expr) "]"
slice        ::= [expr] ":" [expr] [":" [expr]]
member       ::= ("." | "?.") IDENT
primary      ::= INT | FLOAT | STRING | BOOL | NULL | unit_literal
               | IDENT | "[" args? "]" | "(" expr ")"
               | tuple_literal | dict_literal
               | lambda_expr
tuple_literal ::= "(" [expr ("," expr)+ [","]] ")"
               | "(" expr "," ")"
               | "(" ")"
dict_literal ::= "{" [dict_entry ("," dict_entry)* [","]] "}"
dict_entry   ::= expr ":" expr
lambda_expr  ::= "|" params? "|" (expr | block)
unit_literal ::= ["-"] (INT | FLOAT) UNIT          // 5 m, -40 C, 80 km/h

// STRING: "{expr}" dentro do texto vira o valor da conta (interpolação);
// {{ e }} (ou \{ e \}) escrevem a chave mesmo. Dentro da chave não vale
// comentário (//) nem formato do Python ({x:.2f}).
```

---

## Áreas piloto: Backend e Dados/IA

### Decisão

Backend (API, banco, fila, integração) e Dados/IA (análise, ML, LLM)
são as **duas áreas piloto** da Fuji. Todo o ecossistema inicial da
linguagem — stdlib, bridges, ferramentas — é priorizado para atender
a esses dois domínios.

### Justificativa técnica

Ambas as áreas dependem **exclusivamente** de:

- **Bibliotecas** — chamadas a funções Python via bridge (`import`)
- **Bridges de I/O** — rede, banco de dados, sistema de arquivos,
  chamadas HTTP

Nenhuma das duas áreas requer:

- **Motor gráfico** (ex: renderização 2D/3D, OpenGL, WebGPU)
- **Renderer de UI nativa** (ex: GTK, Qt, WinAPI, Cocoa)
- **Compilação para hardware físico** (ex: LLVM backend, código de
  máquina, GPU shaders)

Essas três peças (gráficos, UI nativa, compilação física) **ainda não
foram construídas** e representam esforços de engenharia
significativamente maiores que o sistema de bridges já existente.
Ao eleger Backend e Dados/IA como pilotos, a Fuji pode entregar valor
real de mercado **sem precisar construir motor gráfico ou compilador
nativo primeiro**.

O mecanismo de bridge (`import` + resolução em `fuji.stdlib` /
`__import__` do Python) já está implementado e testado
(`test_math_import`, `test_multiple_imports`), o que torna a
integração com bibliotecas Python imediata.

### Bibliotecas-alvo para bridge — Backend

A tabela abaixo lista as bibliotecas Python mais usadas no mercado
em 2025–2026 (fontes: JetBrains State of Python 2025, PyPI
downloads, Stack Overflow Survey 2025) que a Fuji deve conseguir
importar via bridge:

| Biblioteca         | Uso no mercado                          | Prioridade |
|--------------------|-----------------------------------------|------------|
| `fastapi`          | 38% dos devs Python (web framework #1)  | crítica    |
| `django`           | 35% (full-stack #2)                     | crítica    |
| `flask`            | 34% (microframework #3)                 | crítica    |
| `sqlalchemy`       | 364M downloads/mês (ORM + SQL padrão)   | crítica    |
| `pydantic`         | Base do FastAPI, validação de dados     | crítica    |
| `psycopg`          | 44M downloads/mês (PostgreSQL #1)       | alta       |
| `asyncpg`          | driver async PostgreSQL (5× mais rápido)| alta       |
| `redis`            | 13,5k stars (cache/fila #1)             | alta       |
| `httpx`            | 15% dos devs (HTTP async, 15k stars)    | alta       |
| `aiohttp`          | 13% dos devs (HTTP server async)        | alta       |
| `celery`           | 28k stars (fila de tarefas distribuída) | média      |
| `alembic`          | 4k stars (migrações de banco)           | média      |
| `starlette`        | 8% dos devs (ASGI, base do FastAPI)     | média      |
| `djangorestframework` | 20% dos devs (REST APIs p/ Django)   | média      |
| `requests`         | 33% dos devs (HTTP síncrono)            | média      |
| `jinja2`           | Templating (padrão Flask/Django)        | baixa      |
| `uvicorn`          | Servidor ASGI (padrão FastAPI)          | baixa      |
| `gunicorn`         | Servidor WSGI                           | baixa      |

### Bibliotecas-alvo para bridge — Dados/IA

| Biblioteca               | Uso no mercado                               | Prioridade |
|--------------------------|----------------------------------------------|------------|
| `numpy`                  | Base do ecossistema científico               | crítica    |
| `pandas`                 | Padrão de facto para manipulação de dados    | crítica    |
| `scikit-learn`           | ML clássico: classificação, regressão        | crítica    |
| `pytorch`                | Deep learning dominante (70% papers)         | crítica    |
| `transformers`           | Hugging Face — LLMs, NLP, modelos pré-trein. | crítica    |
| `matplotlib`             | Visualização de dados (#1)                   | alta       |
| `seaborn`                | Visualização estatística                     | alta       |
| `xgboost`                | Gradient boosting (tabular #1)               | alta       |
| `lightgbm`               | Gradient boosting (tabular #2)               | alta       |
| `catboost`               | Gradient boosting (tabular #3)               | alta       |
| `polars`                 | DataFrame de alto desempenho (Rust)          | alta       |
| `duckdb`                 | Analytics SQL embedded                       | alta       |
| `langchain`              | Aplicações com LLMs                          | alta       |
| `vllm`                   | Inferência de LLMs em produção               | média      |
| `tensorflow`             | Deep learning (legado, mas 39% mercado ML)   | média      |
| `fastai`                 | DL de alto nível sobre PyTorch               | média      |
| `jax`                    | Computação numérica acel. por GPU            | média      |
| `optuna`                 | Otimização de hiperparâmetros                | média      |
| `shap`                   | Explicabilidade de modelos ML                | média      |
| `mlflow`                 | Ciclo de vida de ML (experimentos, deploy)   | média      |
| `spacy`                  | NLP industrial                               | baixa      |
| `nltk`                   | NLP clássico                                 | baixa      |
| `scipy`                  | Computação científica                        | baixa      |

### Critérios de prioridade

- **Crítica**: biblioteca sem a qual a área não é viável na Fuji.
  A bridge deve funcionar antes da liberação do piloto.
- **Alta**: biblioteca amplamente usada que cobre casos de uso
  centrais da área. Deve funcionar até a primeira release estável.
- **Média**: biblioteca relevante em subáreas específicas. Pode
  esperar pela segunda release.
- **Baixa**: biblioteca útil mas não determinante para o piloto.
  Será adicionada conforme demanda.

### Mecanismo

A importação ocorre via:

```fuji
import numpy as np
import pandas as pd
import fastapi
```

O interpretador resolve o nome através do sistema de módulos da
stdlib (`fuji/stdlib/`) e, quando não encontrado localmente, usa
`__import__` do Python para carregar a biblioteca nativa. O
resultado é exposto como um `FujiModule` com acesso a funções,
classes e constantes do módulo importado.

---

## Bridge de compatibilidade com Python

### Sintaxe de importação

A bridge permite importar qualquer biblioteca Python diretamente na
Fuji. Três formas são suportadas:

```fuji
import flask                       // import direto
import py.flask                    // prefixo py. explícito
import py.flask as f               // com alias
```

O interpretador usa `importlib.import_module()` do Python para
carregar o módulo e expõe suas funções, classes e constantes através
de um `FujiModule`. O acesso a membros usa `getattr()` como
fallback, permitindo acesso a qualquer atributo do módulo Python.

### Funcionalidades que funcionam (testado com Flask e FastAPI)

✅ **Importação de módulos Python** — `import flask`, `import fastapi`

✅ **Instanciação de classes** — `let app = flask.Flask("nome")`

✅ **Acesso a atributos e métodos** — `app.name`, `app.route("/")`

✅ **Chamada de métodos encadeados** — `app.route("/")(handler)`

✅ **Execução de servidor** — `app.run()` inicia o servidor de
desenvolvimento Flask normalmente

✅ **Registro de rotas** — rotas Flask são registradas e o `url_map`
reflete corretamente

✅ **Passagem de funções Fuji como callbacks** — funções declaradas
com `fn` são aceitas por frameworks que exigem `__name__` no
callable (FujiFunction expõe `__name__` igual ao nome da função)

✅ **Alias de importação** — `import py.flask as f`

✅ **Acesso a atributos de classes e instâncias Python** — via
fallback genérico com `hasattr`/`getattr`

### Funcionalidades que ainda não funcionam

| Funcionalidade | Por quê | Impacto |
|----------------|---------|---------|
| ❌ **Gerenciadores de contexto** (`with ...`) | Fuji não tem sintaxe `with` | Impede uso de `with app.app_context():`, `with db.session():` |
| ✅ **Herança de classes Python** (`type X extends py.Y.Z`) | `type X extends py_path { let ... fn ... }` | Implementado jun/2026 — gera classe Python com `type(name, (base,), {...})` |
| ❌ **Async/await** (`async def`, `await`) | Fuji tem tokens `async`/`await` mas não implementa execução assíncrona | Impede rotas FastAPI `async def` e `await` |
| ❌ **Propriedades com getter/setter** | Acesso via `getattr()` funciona, mas propriedás que lançam exceção no getter são capturadas como erro interno | Pode causar falso positivo em objetos com propriedades voláteis |
| ❌ **Reload de módulos** | Módulos importados são cacheados no ambiente; não há `importlib.reload` | Esperado — linguagens não costumam ter reload nativo |

### Funcionalidades que foram implementadas

| Funcionalidade | Status | Adicionado em |
|----------------|--------|--------------|
| ✅ **Decorators** (`@app.route("/")`) | Implementado — sintaxe `@expr fn name(...) { ... }` | jun/2026 |
| ✅ **Argumentos nomeados** (`func(key=value)`) | Implementado — parser reconhece `IDENT = expr` em chamadas | jun/2026 |
| ✅ **FujiFunction como callable Python** | `FujiFunction.__call__` implementado — Flask, FastAPI e outros frameworks podem chamar funções Fuji diretamente | jun/2026 |
| ✅ **Submódulos aninhados** (`import py.os.path as path`) | Navegação correta pela árvore de módulos | jun/2026 |
| ✅ **Múltiplos imports py.xxx** | Mescla no mesmo módulo `py` (ex: `import py.flask` + `import py.json` não sobrescreve) | jun/2026 |
| ✅ **Gerenciador de contexto** (`with`) | `with expr [as name] { ... }` — chama `__enter__`/`__exit__` do objeto | jun/2026 |
| ✅ **Tratamento de erros** (`try`/`catch`) | `try { ... } catch e { ... }` — captura exceções em runtime | jun/2026 |
| ✅ **Lambda** (`\|x\| expr`) | `\|params\| expr` — expressão lambda anônima com corpo de expressão ou bloco | jun/2026 |
| ✅ **Pool de conexões SQLite** | `sqlite_pool_init/acquire/release/close` em `fuji.db` com `PRAGMA busy_timeout` | jun/2026 |
| ✅ **Módulo de logging** (`fuji.log`) | `info/warn/error/debug/set_level/disable/enable` — baseado em Python logging | jun/2026 |

### Exemplos funcionais

O arquivo `tests/examples/web_backend.fj` contém um servidor Flask
simples usando a forma funcional (sem decorators):

```fuji
import py.flask

let app = py.flask.Flask("web_backend")

fn home() { return "<h1>Ola, Fuji!</h1>" }
fn about() { return "<h1>Sobre a Fuji</h1>" }

app.route("/")(home)
app.route("/sobre")(about)

println("Servidor em http://127.0.0.1:5000")
app.run()
```

O arquivo `tests/examples/api_backend.fj` demonstra uma API REST
completa usando decorators, kwargs, GET/POST e JSON:

```fuji
import py.flask
import py.json

let tasks = [
    dict(tup("id", 1), tup("title", "Aprender Fuji"), tup("done", false)),
    dict(tup("id", 2), tup("title", "Criar API REST"), tup("done", false)),
]
let next_id = 3
let app = py.flask.Flask("api_backend")

@app.route("/tasks", methods = tup("GET"))
fn list_tasks() {
    return py.flask.jsonify(tasks)
}

@app.route("/tasks", methods = tup("POST"))
fn create_task() {
    let data = py.flask.request.get_json()
    let new_task = dict(
        tup("id", next_id),
        tup("title", data.__getitem__("title")),
        tup("done", true)
    )
    tasks.push(new_task)
    next_id = next_id + 1
    return tup(py.flask.jsonify(new_task), 201)
}

@app.route("/tasks/<id>")
fn get_task(id: str) {
    for task in tasks {
        if py.json.dumps(task.__getitem__("id")) == id {
            return py.flask.jsonify(task)
        }
    }
    return tup(py.flask.jsonify(dict(tup("erro", "Tarefa nao encontrada"))), 404)
}

println("API rodando em http://127.0.0.1:5000")
app.run()
```

---

## Bridge para Bancos de Dados

### Acesso direto via `py.sqlite3`

A bridge Python permite usar `sqlite3` nativo do Python diretamente:

| Funcionalidade | Status |
|---------------|--------|
| ✅ `import py.sqlite3` | Funciona — módulo disponível como `py.sqlite3` |
| ✅ `py.sqlite3.connect(":memory:")` | Retorna objeto `Connection` |
| ✅ `conn.cursor()` | Retorna `Cursor` |
| ✅ `cursor.execute(sql)` | Executa SQL |
| ✅ `cursor.fetchall()` / `fetchone()` | Retorna resultados |
| ❌ Exceções SQL | São convertidas em erro interno Fuji (traceblock na tela, sem stack Python cru) |

### Acesso seguro via `fuji.db` (Result&lt;T,E&gt;)

O módulo stdlib `fuji.db` envolve chamadas SQL em `Ok(T)` / `Err(E)`:

```
import fuji.db

let r_conn = fuji.db.sqlite_connect(":memory:")
let conn   = r_conn.value               # extrai o valor de Ok(conn)

fuji.db.sqlite_execute(conn, "CREATE TABLE users (id int, name str)")
fuji.db.sqlite_execute(conn, "INSERT INTO users VALUES (1, 'Alice')")

let r_sel  = fuji.db.sqlite_execute(conn, "SELECT * FROM users")
let r_rows = fuji.db.sqlite_fetchall(r_sel.value)

for row in r_rows.value {
    println(str(row))
}

# Erro vira Err(), sem traceback:
let r_err = fuji.db.sqlite_execute(conn, "SELECT * FROM tabela_x")
# r_err == Err("sqlite_execute: no such table: tabela_x")
```

**Funções disponíveis:**

| Função | Retorno | Descrição |
|--------|---------|-----------|
| `sqlite_connect(database)` | `Ok(Connection)` / `Err(str)` | Abre conexão |
| `sqlite_close(conn)` | `Ok(null)` / `Err(str)` | Fecha conexão |
| `sqlite_execute(conn, sql, params?)` | `Ok(Cursor)` / `Err(str)` | Executa SQL |
| `sqlite_fetchone(cursor)` | `Ok(tuple?)` / `Err(str)` | Linha única |
| `sqlite_fetchall(cursor)` | `Ok(list)` / `Err(str)` | Todas as linhas |
| `sqlite_commit(conn)` | `Ok(null)` / `Err(str)` | Commit |
| `sqlite_rollback(conn)` | `Ok(null)` / `Err(str)` | Rollback |

**PostgreSQL** (psycopg2) tem funções equivalentes com prefixo `pg_`:
`pg_connect(dsn)`, `pg_execute(conn, sql)`, `pg_fetchall(cursor)`, etc.

> ⚠ **psycopg2** precisa estar instalado (`pip install psycopg2-binary`).
> A importação via bridge (`import py.psycopg2`) funciona, e as funções
> `pg_*` em `fuji.db` retornam `Err` em vez de lançar exceção.

### Concorrência e SQLite

SQLite é um banco **embarcado** com suporte limitado a escrita concorrente.
Abaixo, as limitações observadas em testes com a API Fuji + Flask (`tests/test_concorrencia_api.py`):

#### Arquitetura de conexão

Cada requisição HTTP abre sua **própria conexão SQLite** (padrão `connection-per-request`):

```fuji
let conn = fuji.db.sqlite_connect("meu.db", false)?   # check_same_thread=false
fuji.db.sqlite_execute(conn, "INSERT INTO ...", tup(...))?
fuji.db.sqlite_close(conn)
```

> ⚠ O parâmetro `check_same_thread=false` é **obrigatório** em APIs com Flask
> (`threaded=True` por padrão). Sem ele, o SQLite lança `ProgrammingError` ao
> ser acessado de uma thread diferente da que criou a conexão.

#### Limitações conhecidas

| Característica | Comportamento | Impacto |
|---|---|---|
| **Escrita simultânea** | Apenas **uma escrita por vez** por arquivo (lock de nível de banco) | POSTs concorrentes são serializados; o primeiro adquire lock, os demais aguardam ou falham com `database is locked` |
| **`check_same_thread`** | `True` (padrão) restringe ao thread da criação | APIs Flask precisam de `false` |
| **Journal mode** | `DELETE` (padrão): lock exclusivo durante escrita; `WAL`: leitores não bloqueiam escritores | WAL aumenta taxa de sucesso em cenários de leitura+escrita simultâneos |
| **Timeout de lock** | `sqlite3.connect(timeout=5)` aguarda até 5s antes de desistir | Sem timeout explícito, default é 0 (falha imediata se ocupado) |
| **`fuji.db` wrap de erros** | `sqlite_execute` captura `Exception` e retorna `Err(...)` | `database is locked` vira `Err("sqlite_execute: database is locked")` — a API Fuji pode retornar HTTP 503 |

#### Resultados dos testes de concorrência (`test_concorrencia_api.py`)

| Cenário | Configuração | Resultado |
|---|---|---|
| 50 POSTs simultâneos | Conexão própria por request, journal DELETE | **50/50 sucesso**, 1.06s, IDs sequenciais sem duplicatas |
| 30 POSTs + 20 GETs simultâneos | Conexão própria por request, journal DELETE | **30/30 + 20/20 sucesso**, 0.77s |
| 30 POSTs simultâneos | **WAL mode** | **30/30 sucesso** (100%), 0.68s |

**Conclusão:** Para APIs Fuji simples com Flask + SQLite, a escrita concorrente
é viável com 50+ requisições simultâneas desde que cada request abra sua
própria conexão com `check_same_thread=false`. WAL mode oferece melhor
desempenho em cenários mistos de leitura+escrita, mas não é obrigatório.

> ⚠ Para aplicações com exigências maiores de concorrência (>100 req/s em
> escrita), considere migrar para PostgreSQL via `fuji.db.pg_*` ou usar um
> pool de conexões com `psycopg2.pool`. O arquivo `test_concorrencia_api.py`
> serve como referência para reproduzir os testes de concorrência.

---

## Bridge para Data Science (numpy + pandas)

### numpy

| Funcionalidade | Status | Notas |
|---------------|--------|-------|
| ✅ `import py.numpy as np` | Funciona | Alias `np` disponível |
| ✅ `np.array([...])` | Cria array a partir de lista Fuji |
| ✅ Atributos `.shape`, `.dtype`, `.ndim`, `.size` | Acesso direto |
| ✅ Métodos `.mean()`, `.sum()`, `.min()`, `.max()`, `.std()` | Chamada direta |
| ✅ Aritmética `arr * 2`, `arr + arr2` | Overload Python funciona |
| ✅ Indexação `arr[0]`, `arr[-1]` | Funciona |
| ✅ `arr.__getitem__(mask)` | Máscara booleana |
| ✅ `mat.__getitem__(tup(i,j))` | Indexação 2D via `tup()` helper |
| ✅ `arr.__getitem__(slice(a,b))` | Fatiamento via `slice()` helper |
| ✅ `np.where(cond, x, y)` | Condicional vetorizada |
| ✅ `np.linspace()`, `np.arange()` | Geração de sequências |
| ❌ `arr[1:4]` (slice syntax) | Fuji não tem sintaxe de slice `:` | Usar `__getitem__(slice(1,4))` |
| ❌ `mat[0,1]` (tuple index) | Fuji não tem tupla literal | Usar `__getitem__(tup(0,1))` |

### pandas

| Funcionalidade | Status |
|---------------|--------|
| ✅ `import py.pandas as pd` | Funciona |
| ✅ `pd.DataFrame(dict(...))` | Criação via `dict()` helper com `tup()` pares |
| ✅ `pd.DataFrame.from_dict(dict(...))` | Alternativa `from_dict` |
| ✅ `df.shape`, `df.columns`, `df.dtypes` | Atributos |
| ✅ `df["coluna"]` / `df.coluna` | Acesso a colunas |
| ✅ `df.__setitem__("nova", valores)` | Criação de colunas via `df["nova"] = ...` |
| ✅ `df.head(n)`, `df.tail(n)`, `df.describe()` | Métodos de inspeção |
| ✅ `df.coluna.mean()`, `.sum()`, `.min()`, `.max()`, `.count()`, `.std()` | Agregações |
| ✅ `df.__getitem__(mask)` | Filtragem por máscara booleana |
| ✅ `mask1.__and__(mask2)` | Filtro composto (em vez de `mask1 & mask2`) |
| ✅ `df.groupby("col")[["num"]].mean()` | GroupBy com seleção de colunas |
| ✅ `df.sort_values("col")` | Ordenação (apenas ascending) |
| ✅ `df.iloc.__getitem__(tup(i,j))` | Indexação posicional 2D |
| ✅ `df.iloc.__getitem__(slice(a,b))` | Fatiamento posicional |
| ✅ `df.loc.__getitem__("label")` | Indexação por rótulo |
| ✅ `df.col.value_counts()` | Contagem de valores |
| ✅ `df.col.map(dict(...))` | Mapeamento com dicionário |
| ✅ `np.log(df.col)`, `np.sqrt(df.col)` | Funções numpy em Series |
| ✅ `df.index = tup(...)` | Atribuição de índice (`setattr`) |
| ✅ `df.col * 2`, `df.col1 + df.col2` | Aritmética em Series |
| ❌ **Filtro `&`** (`mask1 & mask2`) | `&` não é operador Fuji | Usar `.__and__()` |
| ❌ **`df.iloc[i, j]`** | Sem tupla literal | Usar `.__getitem__(tup(i,j))` |
| ❌ **lambda/anônimo** | Sem expressão `fn` anônima | Usar função nomeada |
| ❌ **Dict literal `{}`** | Bloco `{...}` não é dict | Usar `dict(tup(k,v), ...)` |
| ✅ **kwargs** (`sort_values(by = "x", ascending = false)`) | Agora suportado via `IDENT = expr` |
| ✅ **`FujiFunction.__call__`** | `df.apply(fn)` — FujiFunction agora é callable do Python |

### Builtins auxiliares adicionados para bridge

Novas funções built-in para facilitar a bridge:

| Função | Descrição |
|--------|-----------|
| `slice(a, b, c?)` | Cria um Python `slice(start, stop, step)`. `null` no primeiro argumento equivale a `None` |
| `tup(a, b, ...)` | Cria uma tupla Python a partir dos argumentos posicionais |
| `dict(tup(k,v), ...)` | Cria um dicionário Python a partir de iterável de pares `(chave, valor)` |

### Proposta: sintaxe Fuji futura para indexação de DataFrame

A maior fricção atual é a falta de:
1. **Sintaxe de slice** (`arr[1:4]`) — obriga `__getitem__(slice(1,4))`
2. **Tupla literal** (`df.iloc[0,1]`) — obriga `__getitem__(tup(0,1))`
3. **Kwargs** (`sort_values(ascending=False)`) — obriga argumentos posicionais

**Proposta de sintaxe `df[row, col]`:**

Adicionar suporte no parser para que `expr1, expr2` dentro de `[...]` seja convertido automaticamente em `IndexExpression(obj, tupla(índices))`:

```
# Atual (verboso):
df.iloc.__getitem__(tup(0, 1))
df.__getitem__(slice(1, 4))

# Proposto:
df.iloc[0, 1]        # => IndexExpression(df.iloc, (0, 1))
df[1:4]              # => IndexExpression(df, slice(1, 4))
df[1:4, 0:2]         # => IndexExpression(df, (slice(1,4), slice(0,2)))
```

Mudanças necessárias no parser/lexer:
- `:` dentro de `[...]` vira token `COLON` (já existe, mas só usado em type annotations)
- `expr : expr` vira objeto `Slice(start, stop, step?)` no AST
- `expr, expr` dentro de `[...]` empacota em tupla

Mudanças no interpretador:
- Se `index` avaliado for uma `Slice`, chama `obj.__getitem__(slice_obj)`
- Se `index` avaliado for tupla, chama `obj.__getitem__(tuple_obj)`

Com isso, toda a indexação pandas/numpy fica natural:

```fuji
df[df.idade > 30]                    # máscara (já funciona)
df.iloc[0:5, 0:2]                     # linhas 0-4, colunas 0-1
df.sort_values("salario", True)       # ascending=True — sem kwargs ainda
df.groupby("dept")[["qtd", "total"]].sum()  # colunas selecionadas
```

---

## Bridge para Machine Learning (scikit-learn)

### O que funciona

| Operação | Status | Exemplo Fuji |
|----------|--------|-------------|
| ✅ Importar módulos | Funciona | `import py.sklearn.linear_model as lm` |
| ✅ Carregar datasets | Funciona | `datasets.load_iris()` retorna Bunch com `.data`, `.target`, `.feature_names` |
| ✅ train_test_split | Funciona | `ms.train_test_split(X, y)` — retorna tupla de 4 elementos. Sem kwargs: sem `test_size`/`random_state` personalizados |
| ✅ Criar modelo | Funciona | `lm.LogisticRegression()` — cria instância Python |
| ✅ `model.fit(X, y)` | Funciona | Modifica o modelo in-place. `fit` retorna `self` (descartado) |
| ✅ `model.predict(X)` | Funciona | Retorna array numpy de predições |
| ✅ `model.predict_proba(X)` | Funciona | Retorna matriz de probabilidades |
| ✅ `model.coef_`, `model.intercept_`, `model.n_iter_` | Funciona | Atributos treinados acessíveis via `getattr` fallback |
| ✅ `metrics.accuracy_score(y, y_pred)` | Funciona | Retorna float |
| ✅ `metrics.classification_report(y, y_pred)` | Funciona | Retorna string formatada |
| ✅ `metrics.confusion_matrix(y, y_pred)` | Funciona | Retorna matriz 2D numpy |
| ✅ `tree.DecisionTreeClassifier()` | Funciona | `model.get_depth()`, `model.get_n_leaves()` |
| ✅ Modelo como parâmetro de função | Funciona | `fn treina(m: any) { m.fit(X, y); return m.predict(X) }` |
| ✅ `np.array_equal(a, b)` | Funciona | Comparação de arrays |
| ✅ Pipeline (encadeamento) | Funciona | `metrics.accuracy_score(y, model.predict(X))` |
| ✅ Persistência do modelo | Funciona | O objeto Python vive enquanto a variável Fuji existir no escopo |
| ❌ Desestruturação de tupla | `let X_tr, X_te, y_tr, y_te = split` | Usar `split.__getitem__(i)` |
| ❌ Lambda anônimo | `lambda x: x*2` | Usar função nomeada `fn dobro(x) { x*2 }` |
| ✅ kwargs no modelo | `LogisticRegression(C=0.1, max_iter=500)` | Agora suportado via `IDENT = expr` |
| ✅ `FujiFunction.__call__` | Custom scorer `make_scorer(minha_fn)` | FujiFunction agora é callable do Python |

### Ciclo de vida de objetos Python na bridge

Objetos Python (modelos treinados, datasets, arrays) criados via bridge seguem estas regras:

1. **Criação**: `lm.LogisticRegression()` retorna um objeto Python que é armazenado no ambiente Fuji como um valor regular.
2. **Referência**: Enquanto a variável Fuji estiver no escopo (bloco, função, global), o Python mantém uma referência ao objeto. O garbage collector do Python **não** coleta o objeto.
3. **Mutação**: Métodos como `model.fit(X, y)` modificam o objeto in-place. Todas as variáveis Fuji que referenciam o mesmo objeto veem as modificações.
4. **Passagem para funções**: Objetos passados como argumentos para funções Fuji são referências ao mesmo objeto Python. Modificações dentro da função são visíveis fora.
5. **Fim de vida**: Quando a variável Fuji sai de escopo (fim da função, sobrescrita por `let`), o contador de referências Python decrementa. Se não houver mais referências Python, o objeto é coletado normalmente.
6. **Compartilhamento**: Se o mesmo objeto é retornado por uma função e atribuído a múltiplas variáveis, todas compartilham a mesma instância — `==` e mutações refletem em todas.
7. **Closure capturando objeto Python**: Quando uma função Fuji captura uma variável que referencia um objeto Python, o objeto permanece vivo no closure mesmo após a função externa retornar. Isso permite, por exemplo, treinar um modelo dentro de uma fábrica de funções e usar o modelo treinado em chamadas posteriores:

```
fn cria_modelo() -> any {
    let knn = nb.KNeighborsClassifier(n_neighbors = 5)
    knn.fit(X_train, y_train)
    fn predizer(amostra: any) -> any {
        return knn.predict(amostra)   # knn capturado pelo closure
    }
    return predizer   # knn vive dentro do closure
}

let predizer = cria_modelo()
let resultado = predizer(X_test)   # usa o modelo treinado de antes
```

Neste padrão, o objeto `knn` não é coletado porque `predizer` (a closure) mantém uma referência a ele no ambiente capturado. Isso é análogo a closures em Python/JavaScript e à forma como `sklearn` models são usados em produção (treinar uma vez, predizer várias vezes).

```
fn treina_e_avalia(m: any, Xtr: any, ytr: any, Xte: any, yte: any) {
    m.fit(Xtr, ytr)              # modifica o modelo in-place
    let pred = m.predict(Xte)    # mesmo objeto, agora treinado
    return metrics.accuracy_score(yte, pred)
}
```

### Suporte a kwargs

Argumentos nomeados são suportados desde jun/2026:

```fuji
lm.LogisticRegression(C = 0.1, max_iter = 500)
ms.train_test_split(X, y, test_size = 0.3, random_state = 42)
```

Exemplos que agora funcionam com kwargs:

| Código Python | Fuji equivalente |
|---------------|-----------------|
| `LogisticRegression(C=0.1, max_iter=500)` | `lm.LogisticRegression(C = 0.1, max_iter = 500)` |
| `train_test_split(X, y, test_size=0.3, random_state=42)` | `ms.train_test_split(X, y, test_size = 0.3, random_state = 42)` |
| `cross_val_score(model, X, y, cv=5)` | `ms.cross_val_score(model, X, y, cv = 5)` |
| `app.run(debug=True)` | `app.run(debug = true)` |

---

## Bridge para PyTorch

### O que funciona (sem herança de classes)

PyTorch pode ser usado via bridge **sem** subclassificar `nn.Module`, desde que o modelo seja definido com `nn.Sequential` e o treinamento use a API funcional:

| Operação | Status | Exemplo Fuji |
|----------|--------|-------------|
| ✅ Importar módulos | Funciona | `import py.torch as torch` / `import py.torch.nn as nn` |
| ✅ Criar tensor | Funciona | `torch.tensor(tup(1.0, 2.0, 3.0))` |
| ✅ Tensor 2D | Funciona | `torch.tensor(tup(tup(1.0, 2.0), tup(3.0, 4.0)))` |
| ✅ Operações aritméticas | Funciona | `t.__mul__(2.0)`, `t.__add__(t2)`, `torch.randn(100, 2)` |
| ✅ Acessar `.shape`, `.dtype`, `.device` | Funciona | `t.shape` retorna `torch.Size([3])` |
| ✅ `.item()` para escalar | Funciona | `loss.item()` retorna float Python |
| ✅ `.unsqueeze(dim)` | Funciona | `y.unsqueeze(1)` |
| ✅ `.matmul()` | Funciona | `X.matmul(w)` |
| ✅ `nn.Sequential` (modelo sem herança) | Funciona | `nn.Sequential(nn.Linear(2, 8), nn.ReLU(), nn.Linear(8, 1))` |
| ✅ `model.forward(x)` | Funciona | Forward explícito |
| ✅ `model(x)` — chamada direta | Funciona | `__call__` via bridge |
| ✅ `nn.Linear(in, out)`, `nn.ReLU()`, `nn.Tanh()` | Funciona | Camadas individuais |
| ✅ `nn.MSELoss()`, `nn.CrossEntropyLoss()` | Funciona | Funções de perda |
| ✅ `F.relu(x)`, `F.sigmoid(x)` | Funciona | API funcional (`import py.torch.nn.functional as F`) |
| ✅ `optim.SGD(params, lr = 0.01)` | Funciona | Otimizadores com kwargs |
| ✅ `optimizer.zero_grad()` | Funciona | Zera gradientes |
| ✅ `loss.backward()` | Funciona | Backward pass (modifica `.grad` in-place) |
| ✅ `optimizer.step()` | Funciona | Atualiza pesos |
| ✅ `model.parameters()` (iteração) | Funciona | `for param in model.parameters() { ... }` |
| ✅ `model.__getitem__(i).weight` | Funciona | Acesso a camadas individuais |
| ✅ `model.state_dict()` | Funciona | Dicionário de estado do modelo |
| ✅ `torch.cuda.is_available()` | Funciona | Query de dispositivo |
| ✅ `torch.manual_seed(n)` | Funciona | Semente aleatória |
| ✅ Loop de treinamento completo | ✅ testado | Forward → loss → backward → step em 10 epochs, loss decrescente |
| ✅ `type X extends py.torch.nn.Module { ... }` | **IMPLEMENTADO** | Herança Python via `type ... extends` (jun/2026) |
| ❌ `class MeuDataset(Dataset)` | Futuro | `Dataset` customizado com `type X extends` |
| ❌ `DataLoader` com collate_fn Fuji | Parcial | `collate_fn` precisaria ser FujiFunction callable — funciona via `__call__`, mas sem herança de Dataset o DataLoader não tem o que iterar |

### Exemplo funcional completo (10 linhas)

```fuji
import py.torch as torch
import py.torch.nn as nn
import py.torch.optim as optim

let model = nn.Sequential(nn.Linear(2, 8), nn.ReLU(), nn.Linear(8, 1))
let loss_fn = nn.MSELoss()
let optimizer = optim.SGD(model.parameters(), lr = 0.01)

for epoch in range(10) {
    let pred = model(X)
    let loss = loss_fn(pred, y)
    optimizer.zero_grad()
    loss.backward()
    optimizer.step()
}
```

### Herança de classes Python: `type ... extends`

Implementado em jun/2026. Permite que tipos Fuji herdem de classes Python via bridge, usando a sintaxe:

```fuji
type MLP extends py.torch.nn.Module {
    let fc1 = nn.Linear(2, 16)
    let fc2 = nn.Linear(16, 8)
    let fc3 = nn.Linear(8, 1)

    fn forward(self, x) -> any {
        let h = self.fc1(x).relu_()
        return self.fc3(self.fc2(h).relu_())
    }
}
```

Equivalente Python gerado:

```python
class MLP(nn.Module):
    def __init__(self):
        super().__init__()
        self.fc1 = nn.Linear(2, 16)
        self.fc2 = nn.Linear(16, 8)
        self.fc3 = nn.Linear(8, 1)

    def forward(self, x):
        h = self.fc1(x).relu_()
        return self.fc3(self.fc2(h).relu_())
```

### EBNF

```
extends_stmt ::= 'type' IDENT 'extends' dotted_path '{' extends_body '}'

dotted_path  ::= IDENT ('.' IDENT)*

extends_body ::= (let_stmt | fn_decl)*
```

### Regras

1. `let` no corpo → gera `self.atributo = valor` dentro de `__init__`, após `super().__init__()`
2. `fn` no corpo → gera método da classe; o primeiro parâmetro deve ser `self` (recebe a instância)
3. `self` dentro de métodos → acessa atributos/métodos via bridge (`py_getattr`), permitindo `self.fc1(x)`, `self.training`
4. `super()` não é necessário — o `__init__` gerado chama `super(self.__class__, self).__init__()` automaticamente

### O que funciona

| Padrão | Status | Exemplo |
|--------|--------|---------|
| `type X extends py.mod.Classe { ... }` | ✅ | Cria classe Python dinâmica |
| `let attr = expr` no corpo | ✅ | Vira `self.attr = expr` no `__init__` |
| `fn metodo(self, ...)` no corpo | ✅ | Vira método da classe |
| `self.atributo` dentro de método | ✅ | Acesso via bridge |
| Atributos herdados (`self.training`) | ✅ | Funciona (ex: `nn.Module.training`) |
| `model.eval()` / `model.train()` | ✅ | Métodos herdados funcionam |
| `model.state_dict()` | ✅ | Parâmetros nomeados (`fc1.weight`) |
| `model.parameters()` | ✅ | Iteração de parâmetros |
| Instanciação `let m = X()` | ✅ | Chama `__init__` gerado |
| `len(params)` em `type ... extends` | ✅ | `type X extends py.torch.nn.Module ...` com 3 `let` layers → PyTorch reconhece como submódulos |

### Ainda não funciona

| Padrão | Motivo |
|--------|--------|
| `super().metodo()` | `super()` sem argumentos não funciona em classes dinâmicas |
| Múltiplas classes base | `type X extends A, B` — não implementado |
| `type extends` dentro de função | Escopo local não suportado |
| `Dataset`/`DataLoader` customizados | Exigem métodos `__len__`/`__getitem__` — funcionaria com `type extends`, não testado ainda |
| `class` com métodos mágicos (`__len__`) | Não expostos na sintaxe — necessário suporte a `fn __len__(self)` no corpo |

---

## Palavras-chave reservadas

`fn` `let` `imut` `if` `else` `for` `while` `match` `return`
`break` `continue` `type` `import` `pub` `modulo` `impl`
`async` `await` `true` `false` `null` `and` `or` `not` `in`
`Result` `Ok` `Err` `test` `esperar` `extends` `interface` `para`
`with` `try` `catch`

## Operadores especiais Fuji

| Operador | Nome | Uso |
|----------|------|-----|
| `->` | Arrow | Tipo de retorno de função |
| `?.` | Safe dot | Acesso seguro em nullable |
| `??` | Coalesce | Fallback para null |
| `?` | Question | Tipo nullable (T?) |
| `?` pós-fix | Propagate | Propaga Err de Result<T,E> |
| `::` | (lex como dois `:`) | Usado em slices `arr[::2]` |
| `..` | Range | Intervalo numérico |
