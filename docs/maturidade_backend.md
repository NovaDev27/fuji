# Maturidade da Fuji para Uso em Backend

**Versão:** 0.1.0
**Data:** junho/2026
**Propósito:** Este documento avalia honestamente se a linguagem Fuji está pronta
para ser usada em projetos de backend reais, seja em produção ou em etapas
iniciais de desenvolvimento.

---

## Resumo Executivo

A Fuji **não está pronta para produção**. É uma linguagem experimental v0.1.0
com uma bridge funcional para Python que permite rodar Flask e acessar SQLite,
mas com limitações profundas que inviabilizam uso profissional hoje.

Recomendação: use Fuji para **estudo, prototipação rápida e experimentos
pessoais**. Para times ou projetos reais, espere por:
- Async/await real
- Mínimo de tratamento de erros em runtime (try/catch existe, mas sem
  stack trace significativo)

> **Atualização jun/2026:** Desde a v0.1.0, 3 dos 5 itens "Imediato" do
> relatório original foram implementados: `with`, pool SQLite e lambda.
> Os itens restantes (try/catch, logging) também foram concluídos.

---

## O Que Funciona (Pode Usar Hoje)

### Flask (GET e POST)

| Funcionalidade | Status | Exemplo |
|---|---|---|
| `@app.route("/", methods = tup("GET"))` | ✅ Testado | `tests/examples/api_backend.fj` |
| `@app.route("/", methods = tup("POST"))` | ✅ Testado | `tests/examples/api_backend.fj` |
| `request.get_json()` | ✅ Testado | Leitura de corpo JSON |
| `jsonify(dict(...))` | ✅ Testado | Resposta JSON |
| Retorno `tup(resp, status)` | ✅ Testado | `return tup(jsonify(...), 201)` |
| Parâmetros de URL (`/<id>`) | ✅ Testado | `@app.route("/tasks/<id>")` |

### SQLite via `fuji.db`

| Funcionalidade | Status |
|---|---|
| `sqlite_connect`, `sqlite_close` | ✅ Testado |
| `sqlite_execute` (com parâmetros) | ✅ Testado — queries parametrizadas evitam SQL injection |
| `sqlite_fetchone`, `sqlite_fetchall` | ✅ Testado |
| `sqlite_commit`, `sqlite_rollback` | ✅ Testado |
| `check_same_thread=false` | ✅ Testado — necessário para Flask com threads |
| WAL mode (`PRAGMA journal_mode=WAL`) | ✅ Testado — `PRAGMA` via `sqlite_execute` |
| `sqlite_pool_init(max, db, check_thread)` | ✅ Testado — pool de conexões pré-aquecidas |
| `sqlite_pool_acquire(pool)` | ✅ Testado — obtém conexão do pool (timeout configurável) |
| `sqlite_pool_release(pool, conn)` | ✅ Testado — devolve conexão ao pool |
| `sqlite_pool_close(pool)` | ✅ Testado — fecha todas as conexões do pool |
| `PRAGMA busy_timeout` | ✅ Automático no pool (5s) — evita `database is locked` |

### Validação de Entrada (`fuji.validar`)

| Função | Status | Uso |
|---|---|---|
| `email(texto)` | ✅ Testado | Retorna `Ok`/`Err` com mensagem clara |
| `numero_positivo(valor)` | ✅ Testado | Rejeita zero e negativos |
| `tamanho_minimo(texto, n)` | ✅ Testado | Rejeita strings curtas |

### Bridge Python

| Funcionalidade | Status |
|---|---|
| `import py.xxx` (qualquer módulo Python) | ✅ Funciona |
| Acesso a atributos e métodos | ✅ `py.flask.request.get_json()` |
| Decorators `@app.route(...)` | ✅ Implementado |
| Argumentos nomeados `fn(key=value)` | ✅ Implementado |
| Funções Fuji chamáveis do Python | ✅ `FujiFunction.__call__` |
| Lambda `\|x\| expr` | ✅ Testado — `\|x: int\| x * 2`, `\|a, b\| a + b` |
| `with` (gerenciador de contexto) | ✅ Testado — `with conn { ... }`, `with expr as var { ... }` |
| `try`/`catch` | ✅ Testado — captura erros de runtime e bridge |
| `fuji.log` | ✅ Testado — `info`, `warn`, `error`, `debug`, `set_level` |

### Concorrência Básica

Testado com 50 requisições simultâneas:
- **50/50 sucesso** em escrita concorrente (cada request com conexão própria)
- IDs sequenciais sem duplicatas
- Dados íntegros (nomes conferidos um a um)
- WAL mode: 100% de sucesso em 30 escritas simultâneas

---

## O Que Não Funciona (Barreiras para Produção)

### Crítico: Ausência de Async/await Real

```
async fn buscar_dados() {
    let a = await fetch("/api/a")?   ← stub síncrono
    let b = await fetch("/api/b")?   ← executa depois de a
}
```

O `await` existe no parser mas o interpretador o trata como `no-op` síncrono.
Isso significa:
- **FastAPI** é inviável (depende de `async def` para desempenho)
- **httpx / aiohttp** não trazem ganho real (requisições são sequenciais)
- **asyncpg** (PostgreSQL assíncrono) não funciona
- Qualquer I/O concorrente depende de threads Python, não de corrotinas

### Crítico: Sem Herança de Classes Python

```python
class MeuView(flask.views.MethodView):  ← SyntaxError
class MinhaResource(Resource):          ← SyntaxError
```

Impede:
- Class-based views do Flask
- MethodView para organizar métodos HTTP
- Django Rest Framework `ModelViewSet`
- Qualquer padrão que dependa de herança Python

### ✅ Resolvido: Gerenciadores de Contexto (`with`)

`with expr [as var] { ... }` está implementado. Funciona com qualquer
objeto Python que tenha `__enter__`/`__exit__` (conexões SQLite,
`app.app_context()`, arquivos, etc.). Testado em `tests/test_interpreter.py`.

### ✅ Resolvido: Pool de Conexões SQLite

`sqlite_pool_init`, `sqlite_pool_acquire`, `sqlite_pool_release`, e
`sqlite_pool_close` disponíveis em `fuji.db`. Pool pré-aquecido com
`PRAGMA busy_timeout = 5000`. Testado com 3 conexões simultâneas.

### ✅ Resolvido: Lambda / Função Anônima

`|params| expr` ou `|params| { block }` implementado. Usado para
callbacks, sorted, etc. Testado com parâmetros tipados e sem tipo,
corpo de expressão e de bloco.

### ✅ Resolvido: Tratamento de Erros (`try`/`catch`)

`try { ... } catch e { ... }` implementado. Captura erros de runtime
(divisão por zero, variável indefinida) e exceções da bridge Python.

### ✅ Resolvido: Logging

Módulo `fuji.log` com `info`, `warn`, `error`, `debug`, `set_level`,
`disable`, `enable`. Baseado em Python logging.

### Média: Tratamento de Erros Robusto (limitações remanescentes)

- Não há `try`/`catch` — o `?` propaga erros para cima, mas não permite
  recuperação local
- Erros em callbacks Python (ex: exceção em rota Flask) viram erro interno
  Fuji com traceback confuso
- `RuntimeError` do interpretador não diferencia erro de programação de erro
  esperado

### Média: Sem Logging / Monitoramento

- `println` é o único mecanismo de saída
- Não há integração com `logging` do Python
- Não há suporte a OpenTelemetry, prometheus, ou APM
- Erros em background (threads Flask) são silenciosamente engolidos

---

## Limitações de Concorrência em Detalhe

### SQLite (Banco de Arquivo)

| Aspecto | Limitação | Impacto |
|---|---|---|
| Escrita simultânea | 1 escrita por vez por arquivo | POSTs concorrentes são serializados |
| Lock granularidade | Nível de banco (arquivo inteiro) | Inviável para alta contenção |
| `database is locked` | Timeout padrão = 0 (falha imediata) | `fuji.db` retorna `Err(...)`, API retorna 503 |
| WAL mode | Leitores não bloqueiam escritores | Melhora cenários mistos, mas escrita ainda serializada |

### Flask (Servidor Web)

| Aspecto | Limitação | Impacto |
|---|---|---|
| Modelo de concorrência | `threaded=True` (default) — cada request em uma thread Python | GIL serializa execução Python, não escala além de ~50 req/s |
| `check_same_thread` | SQLite exige `false` para acesso multi-thread | Obrigatório, mas fácil de esquecer |
| Deadlock potencial | Duas threads abrindo transações no mesmo banco | Raro com conexões separadas, possível com pool |

### Resultados dos Testes

| Cenário | Configuração | Resultado |
|---|---|---|
| 50 POSTs simultâneos | Conexão própria por request, journal DELETE | **50/50** sucesso (1.06s) |
| 30 POSTs + 20 GETs simultâneos | Conexão própria, journal DELETE | **50/50** sucesso (0.77s) |
| 30 POSTs simultâneos | Conexão própria, **WAL mode** | **30/30** sucesso (0.68s) |

Todos os testes em `tests/test_concorrencia_api.py`.

---

## Banco de Dados

### SQLite (Testado em Concorrência)

| Característica | Status |
|---|---|
| CREATE / INSERT / SELECT / UPDATE / DELETE | ✅ Testado |
| Queries parametrizadas | ✅ `tup(nome, preco)` |
| Transações (commit / rollback) | ✅ Testado |
| Concorrência (50 escritas simultâneas) | ✅ Testado |
| Migrações (DDL via `sqlite_execute`) | ✅ Funciona |
| Pool de conexões | ❌ Não implementado |
| Migration framework (alembic) | ❌ Inviável (herança Python) |

### PostgreSQL (Disponível, Não Testado em Concorrência)

As funções `pg_*` em `fuji.db` espelham as `sqlite_*` e usam `psycopg2`.
Foram testadas funcionalmente (`tests/examples/pg.fj`) mas **não foram
testadas sob concorrência**. Espera-se que psycopg2 tenha melhor desempenho
que SQLite por ser cliente-servidor, mas o gargalo continua sendo a
ausência de pool de conexões.

### ORM

**Nenhum ORM funciona.** SQLAlchemy depende de:
- Gerenciadores de contexto (`with session.begin()`) — ❌
- Herança de classes (`Base`) — ❌
- Propriedades com getter/setter — ❌

---

## Próximos Passos Técnicos

Se um time quisesse usar Fuji em um backend pequeno (ex: 5 endpoints,
< 10 req/s, SQLite), esta é a ordem do que precisaria ser resolvido:

### ✅ Concluído (jun/2026)

| Tarefa | Implementado em |
|---|---|
| `with` (gerenciador de contexto) | parser + interpretador |
| Pool de conexões SQLite | `fuji.db` (4 funções) |
| Lambda `\|x\| expr` | parser + interpretador |
| `try`/`catch` (tratamento de erros) | parser + interpretador |
| `fuji.log` (logging) | `fuji/stdlib/log.py` |

### 1. Imediato (próximos itens críticos)

| Tarefa | Esforço estimado | Depende de |
|---|---|---|
| Async/await real (event loop) | 2-3 semanas | infraestrutura nova |
| Herança de classes Python | 1-2 semanas | parser + bridge |
| Suporte a `kwargs` em bridges Python | 1-2 dias | `py_call` |

### 2. Curto prazo (viabiliza CRUDs simples)

| Tarefa | Esforço estimado | Depende de |
|---|---|---|
| Async/await real (event loop) | 2-3 semanas | infraestrutura nova |
| Suporte a `kwargs` em bridges | 1-2 dias | `py_call` |
| `py.xxx` com tipos complexos | 3-5 dias | bridge |
| CLI para iniciar projetos | 2-3 dias | tooling |

### 3. Médio prazo (viabiliza API real)

| Tarefa | Esforço estimado | Depende de |
|---|---|---|
| OpenTelemetry / tracing | 1 semana | logging + bridge |
| Testes de integração automatizados | 1-2 semanas | tooling |
| Documentação de deployment | 3-5 dias | docs |
| Suporte a asyncpg | 1 semana | async/await real |
| Migration framework | 2 semanas | `with` + DDL |

---

## Veredito

```
Uso para estudo e experimentação:   ✅ Recomendado
Uso em protótipo pessoal:           ⚠️  Viável com cuidado
Uso em time pequeno (< 5 devs):     ❌ Não recomendado
Uso em produção (qualquer escala):  ❌ Inviável
```

### Quando valeria a pena reconsiderar?

1. **Async/await real implementado** — FastAPI se torna viável, I/O concorrente
   funciona, desempenho sai do GIL
2. **Herança de classes Python** — Class-based views do Flask, ORMs, DRF
3. **Testes de estresse com 500+ req/s** — Validação empírica de que o
   interpretador não vaza memória nem corrompe estado sob carga

> Nota: Itens 2, 3 e 4 do relatório anterior (`with`, pool, lambda) foram
> implementados em jun/2026.

Até lá, Fuji é uma **linguagem promissora para aprendizado e prototipação**,
mas não uma ferramenta de produção. A bridge Python é o maior diferencial —
permite que um estudante escreva um servidor Flask funcional em 30 linhas de
Fuji — mas as ausências sintáticas e de runtime impedem uso profissional.

---

*Este documento será atualizado a cada release. A versão atual (0.1.0) é
anterior a qualquer release estável.*
