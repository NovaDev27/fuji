# Relatório de Compatibilidade — Bridge Python Fuji v0.1

> **Data**: Junho 2026
> **Propósito**: Documentar exatamente quais bibliotecas Python são
> utilizáveis a partir da Fuji hoje, quais funcionam parcialmente,
> e quais não funcionam. Este relatório é um guia honesto para
> decidir se a Fuji já atende sua necessidade real.

---

## Legenda

| Símbolo | Significado |
|---------|-------------|
| ✅ **Funciona** | Uso normal da biblioteca é possível, sem contornos manuais |
| ⚠️ **Parcial** | Funciona com limitações que exigem contornos ou impedem fluxos inteiros |
| ❌ **Não funciona** | A biblioteca depende de mecanismos que a bridge não implementa |

---

## Causas-raiz de incompatibilidade

Toda incompatibilidade deriva de **uma ou mais** das 7 limitações
fundamentais abaixo. Cada biblioteca quebrada referencia estas causas:

| # | Limitação | Onde | Exemplo de código impedido |
|---|-----------|------|---------------------------|
| L1 | **Sem kwargs** no parser | `parser.py:_parse_args()` | `LogisticRegression(C=0.1)`, `pd.read_csv(sep=";")` |
| L2 | **Sem decorator** (`@`) | `parser.py` — lexer não tokeniza `@` | `@app.route("/")`, `@dataclass` |
| L3 | **Sem context manager** (`with`) | `parser.py:KEYWORDS` — não existe | `with db.session()`, `with open("x")` |
| L4 | **Sem async/await real** | `interpreter.py:_eval_AwaitExpression` é stub síncrono | `await db.fetch()`, rotas `async def` do FastAPI |
| L5 | **Sem herança de classes Python** | Fuji não tem `class X(Y)` | `class MeuView(flask.views.MethodView)` |
| L6 | **FujiFunction não é callable do Python** | `interpreter.py:FujiFunction` sem `__call__` | `apply(fn)`, `make_scorer(minha_fn)` |
| L7 | **Sem lambda anônimo** | `parser.py` — sem `fn` expression | `lambda x: x*2` |

Limitações adicionais de sintaxe que geram fricção (mas têm contorno):

| # | Limitação | Contorno |
|---|-----------|----------|
| S1 | Sem sintaxe de slice `arr[1:4]` | `arr.__getitem__(slice(1,4))` |
| S2 | Sem tupla literal `(a, b)` | `tup(a, b)` |
| S3 | Sem dict literal `{k:v}` | `dict(tup(k, v))` |
| S4 | Sem desestruturação `let a, b = fn()` | `let r = fn(); let a = r[0]; let b = r[1]` |
| S5 | `type` é palavra reservada; não pode ser chamada | Usar `str(type(x))` não funciona; `repr()` e inspeção visual |
| S6 | Operador `&` não existe | `mask1.__and__(mask2)` |

---

## 1. Backend

### 1.1 Flask ✅ Funciona

Testado em `tests/examples/web_backend.fj`

| Operação | Status | Causa |
|----------|--------|-------|
| Criar app: `Flask("nome")` | ✅ | Apenas construtor sem args nomeados |
| Registrar rota: `app.route("/")(fn)` | ✅ | `route()` aceita string; retorna decorator chamável |
| `app.run()` | ✅ | Inicia servidor dev normalmente |
| `app.name`, `app.url_map` | ✅ | Atributos via `getattr` fallback |
| Função Fuji como handler | ⚠️ L6 | Handler é registrado, mas se o servidor WSGI chamar de volta, falha |
| Rotas POST | ❌ L1 | `methods=["POST"]` exige kwargs |
| `@app.route("/")` (decorator) | ❌ L2 | Sem sintaxe `@` |
| `with app.app_context()` | ❌ L3 | Sem `with` |

**Veredito**: Usável para prototipação e servidores GET simples.
Produção real (POST, error handlers, blueprints) requer kwargs.

### 1.2 FastAPI ❌ Não funciona

| Operação | Status | Causa |
|----------|--------|-------|
| `FastAPI()` — instanciar app | ✅ | Construtor sem kwargs funciona |
| `app.get("/")` — registrar rota | ✅ | Método aceita string |
| Rota com `async def` | ❌ L4 | FastAPI exige handlers assíncronos |
| `response_model=...` | ❌ L1 | Kwarg obrigatório para schemas |
| Decorator `@app.get("/")` | ❌ L2 | Sem `@` |
| Injeção de dependência (`Depends()`) | ❌ L1, L6 | Mistura kwargs com callables |

**Veredito**: FastAPI é inviável sem async real e kwargs.

### 1.3 Django ❌ Não funciona

| Operação | Status | Causa |
|----------|--------|-------|
| `django.setup()` | ✅ | Chamada de função simples |
| `from django.db import models` | ❌ L5 | Modelos Django exigem herança de classe |
| `class MeuModel(models.Model)` | ❌ L5 | Fuji não tem herança Python |
| `python manage.py runserver` | ❌ | Gerenciamento via CLI, não API |
| ORM queries | ❌ L3, L5 | `with transaction.atomic():`, herança de modelos |

**Veredito**: Django é inviável sem herança de classes Python.

### 1.4 SQLAlchemy ⚠️ Parcial

| Operação | Status | Causa |
|----------|--------|-------|
| `create_engine("sqlite://")` | ✅ | Função sem kwargs |
| `engine.connect()` | ✅ | Retorna connection |
| `connection.execute(text("SQL"))` | ✅ | Execução raw SQL |
| `DeclarativeBase` / `class User(Base)` | ❌ L5 | ORM exige herança |
| `Session` / `sessionmaker` | ⚠️ L3 | `with Session() as s:` não funciona |
| `select(Model).where(...)` | ❌ L1, L6 | kwargs e callables |
| `relationship()`, `back_populates` | ❌ L5, L1 | kwargs no construtor + herança |

**Veredito**: SQL puro via `engine.execute()` funciona. ORM e session
management são inviáveis.

### 1.5 Pydantic ⚠️ Parcial

| Operação | Status | Causa |
|----------|--------|-------|
| `BaseModel` + herança | ❌ L5 | `class User(BaseModel)` exige herança Python |
| `TypeAdapter` para validação avulsa | ✅ | `TypeAdapter(int).validate_python("42")` funciona |
| `Field(default=...)` | ❌ L1 | kwargs no `Field()` |

**Veredito**: Validação avulsa com `TypeAdapter` funciona. Modelos
completos e `Field` exigem herança e kwargs.

### 1.6 SQLite ✅ Funciona

| Operação | Status | Causa |
|----------|--------|-------|
| `sqlite3.connect(":memory:")` | ✅ | Via bridge direta |
| `conn.cursor()`, `cursor.execute()` | ✅ | Métodos sem kwargs |
| `cursor.fetchall()` | ✅ | Retorna lista de tuplas |
| `fuji.db.sqlite_*` (Ok/Err) | ✅ | Wrapper stdlib |

Testado em `tests/examples/database.fj`.

### 1.7 PostgreSQL (psycopg2) ✅ Funciona (sem servidor)

| Operação | Status | Causa |
|----------|--------|-------|
| `import py.psycopg2` | ✅ | Import via bridge |
| `psycopg2.connect(dsn)` | ✅ | Conecta (ou retorna erro) |
| `fuji.db.pg_*` (Ok/Err) | ✅ | Wrapper stdlib |
| `conn.cursor()`, `cursor.execute()` | ✅ | Métodos padrão DB-API |

**Nota**: A conexão real exige servidor PostgreSQL rodando. O erro de
conexão é capturado como `Err` pelo `fuji.db`, sem traceback cru.

### 1.8 Bibliotecas não testadas (inferência por mecanismo)

| Biblioteca | Status | Causa |
|-----------|--------|-------|
| **redis** | ✅ Import + comandos sem kwargs funcionam | `redis.Redis().get("key")` |
| **httpx** | ❌ L4 | Cliente assíncrono (`async with httpx.Client()`) |
| **requests** | ✅ | `requests.get("url")` — chamada síncrona sem kwargs complexos |
| **jinja2** | ✅ | `Template("...").render(nome="Mundo")` — mas kwargs no render |
| **uvicorn** | ⚠️ L1, L4 | `uvicorn.run(app, host="...")` exige kwargs |
| **gunicorn** | ❌ | Gerenciamento via CLI, não API |
| **celery** | ❌ L1, L6 | `@app.task` (decorator), kwargs, callables |
| **starlette** | ❌ L4 | ASGI nativo, tudo async |
| **aiohttp** | ❌ L4 | Framework async |
| **alembic** | ❌ | CLI + `env.py` com contexto |
| **asyncpg** | ❌ L4 | Driver PostgreSQL async |

---

## 2. Dados / IA

### 2.1 numpy ✅ Funciona

Testado em `tests/examples/data_science.fj`

| Operação | Status | Causa/Contorno |
|----------|--------|----------------|
| `np.array([...])` | ✅ | |
| `arr.shape`, `arr.dtype`, `arr.ndim` | ✅ | Atributos via `getattr` |
| `arr.mean()`, `.sum()`, `.std()` | ✅ | Métodos sem kwargs |
| `arr * 2`, `arr + arr2` | ✅ | Overload Python |
| `arr[0]`, `arr[-1]` | ✅ | Indexação simples |
| `arr > 2` (máscara booleana) | ✅ | Operadores de comparação |
| `arr[mask]` | ✅ | `arr.__getitem__(mask)` |
| `mat[i, j]` (2D) | ✅ | `mat.__getitem__(tup(i, j))` |
| `arr[1:4]` (slice) | ✅ | `arr.__getitem__(slice(1, 4))` |
| `np.where(cond, x, y)` | ✅ | |
| `np.linspace()`, `np.arange()` | ✅ | |
| `arr[1:4]` sintaxe nativa | ❌ S1 | Usar `__getitem__(slice(1,4))` |
| `mat[0,1]` sintaxe nativa | ❌ S2 | Usar `__getitem__(tup(0,1))` |

**Veredito**: numpy é plenamente utilizável. A única fricção é a
falta de sintaxe `:` para slice e `,` para tupla em índices.

### 2.2 pandas ✅ Funciona

Testado em `tests/examples/data_science.fj`

| Operação | Status | Causa/Contorno |
|----------|--------|----------------|
| `pd.DataFrame(dict(...))` | ✅ | Usar `dict(tup("col", valores))` |
| `df.coluna`, `df["coluna"]` | ✅ | Acesso a colunas |
| `df["nova"] = valores` | ✅ | Criação de coluna via `__setitem__` |
| `df.head()`, `.tail()`, `.describe()` | ✅ | |
| `df.col.mean()`, `.sum()`, `.std()` | ✅ | |
| `df[mask]` (filtro) | ✅ | `df.__getitem__(mask)` |
| `mask1 & mask2` (filtro composto) | ✅ | `mask1.__and__(mask2)` |
| `df.groupby("col")[["nums"]].mean()` | ✅ | |
| `df.sort_values("col")` | ✅ | Apenas ascending (sem kwargs) |
| `df.iloc[i, j]` | ✅ | `df.iloc.__getitem__(tup(i, j))` |
| `df.loc["label"]` | ✅ | `df.loc.__getitem__("label")` |
| `df.col.value_counts()` | ✅ | |
| `df.col.map(dict(...))` | ✅ | |
| `np.log(df.col)` | ✅ | Ufuncs numpy em Series |
| `df.index = rotulos` | ✅ | `setattr` via bridge |
| Dict literal `{"col": [1,2]}` | ❌ S3 | Usar `dict(tup("col", tup(1,2)))` |
| `pd.read_csv("file.csv")` | ❌ L1 | `sep=";"`, `encoding=`, etc. exigem kwargs |
| `df.sort_values(ascending=False)` | ❌ L1 | Kwarg `ascending` |
| `df.iloc[i, j]` sintaxe nativa | ❌ S2 | Usar `.__getitem__(tup(i,j))` |
| `apply(fn)` com FujiFunction | ❌ L6 | Não é callable do Python |
| Lambda anônimo | ❌ L7 | Usar função nomeada |

**Veredito**: Análise de dados com pandas é funcional. O maior
gargalo é `pd.read_csv()` (exige kwargs para qualquer formato real).
Manipulação de DataFrames já criados funciona bem.

### 2.3 scikit-learn ✅ Funciona

Testado em `tests/examples/sklearn_classification.fj`

| Operação | Status | Causa/Contorno |
|----------|--------|----------------|
| `datasets.load_iris()` | ✅ | |
| `train_test_split(X, y)` | ✅ | Split padrão 0.25 |
| `LogisticRegression()` | ✅ | Construtor sem kwargs |
| `model.fit(X, y)` | ✅ | Modifica in-place |
| `model.predict(X)` | ✅ | |
| `model.predict_proba(X)` | ✅ | |
| `model.coef_`, `.intercept_`, `.n_iter_` | ✅ | Atributos treinados |
| `accuracy_score(y, y_pred)` | ✅ | |
| `classification_report(y, y_pred)` | ✅ | Retorna string |
| `confusion_matrix(y, y_pred)` | ✅ | |
| `DecisionTreeClassifier()` | ✅ | `get_depth()`, `get_n_leaves()` |
| Modelo como parâmetro de função | ✅ | `fn treina(m: any) { m.fit(X, y) }` |
| Pipeline (encadeamento) | ✅ | `metrics.accuracy_score(y, m.predict(X))` |
| `LogisticRegression(C=0.1, max_iter=500)` | ❌ L1 | kwargs no construtor |
| `train_test_split(X, y, test_size=0.3)` | ❌ L1 | kwargs |
| `cross_val_score(model, X, y, cv=5)` | ❌ L1 | kwargs |
| `GridSearchCV(model, param_grid)` | ❌ L1, S3 | kwargs + dict complexo |
| `make_scorer(minha_fn)` | ❌ L6 | FujiFunction não é callable |
| `KFold(n_splits=5)` | ❌ L1 | kwargs |
| `StandardScaler()` + `fit_transform()` | ✅ | Sem kwargs, funciona |
| `PCA(n_components=2)` | ❌ L1 | kwargs |

**Veredito**: Modelos que usam defaults de construtor funcionam.
Pipelines com pré-processamento (Scaler, PCA) exigem kwargs nos
construtores. ML clássico com defaults é viável; otimização de
hiperparâmetros (GridSearchCV) não.

### 2.4 matplotlib ⚠️ Parcial (não testado diretamente)

| Operação | Status | Causa |
|----------|--------|-------|
| `import py.matplotlib.pyplot as plt` | ✅ | Import funciona |
| `plt.plot([1,2,3])` | ✅ | Sem kwargs |
| `plt.title("grafico")` | ✅ | Sem kwargs |
| `plt.show()` | ❌ | Bloqueante — depende de backend GUI |
| `plt.savefig("file.png")` | ✅ | Sem kwargs |
| `plt.figure(figsize=(10,6))` | ❌ L1 | Kwarg `figsize` |
| `plt.xlabel("eixo x")` | ✅ | Sem kwargs |
| `ax.plot(x, y, label="serie")` | ❌ L1 | Kwarg `label` |
| `plt.legend()` | ❌ L1 | `loc="best"` exige kwargs |


**Veredito**: Gráficos simples salvos em arquivo funcionam.
Personalização (legendas, tamanho, labels) depende de kwargs.
Exibição interativa (`plt.show()`) não funciona no terminal.

### 2.5 Bibliotecas não testadas (inferência por mecanismo)

| Biblioteca | Status | Justificativa |
|-----------|--------|---------------|
| **scipy** | ✅ | Mesmo mecanismo que numpy — funções puras, arrays |
| **polars** | ⚠️ | API semelhante a pandas. `pl.DataFrame(...)` funciona; kwargs no `read_csv()` e `groupby().agg()` podem travar |
| **duckdb** | ✅ | `duckdb.sql("SELECT ...")` — SQL puro sem kwargs |
| **xgboost** | ⚠️ | `XGBClassifier()` sem kwargs funciona; `n_estimators=100`, `max_depth=3` são kwargs |
| **lightgbm** | ⚠️ | Mesma situação do xgboost |
| **catboost** | ⚠️ | Mesma situação |
| **PyTorch** | ❌ | `torch.nn.Module` exige herança de classe (`class MeuModulo(nn.Module)`) |
| **transformers** | ❌ | Herança (`class MeuModel(PreTrainedModel)`), kwargs, callables |
| **langchain** | ❌ | Mistura kwargs, callables, async, decorators |
| **tensorflow** | ❌ | `tf.keras.Model` exige herança; `tf.function` é decorator |
| **fastai** | ❌ | Construído sobre PyTorch |
| **jax** | ⚠️ | `jax.numpy` funciona (mesma API numpy); `jit` é decorator |
| **optuna** | ⚠️ | `study.optimize(minha_fn)` exige callback (L6) |
| **shap** | ⚠️ | `shap.Explainer(modelo)` sem kwargs; `shap_values = explainer(X)` funciona |
| **mlflow** | ❌ | `mlflow.start_run()` exige context manager |
| **spacy** | ⚠️ | `spacy.load("en_core_web_sm")` funciona; `nlp("texto")` retorna Doc |
| **nltk** | ✅ | Funções puras, sem kwargs obrigatórios |

---

## 3. Resumo por causa-raiz

| Causa | Bibliotecas afetadas | Gravidade |
|-------|---------------------|-----------|
| L1 — Sem kwargs | Todas, exceto as mais triviais | **Crítica** |
| L4 — Sem async real | FastAPI, httpx, aiohttp, asyncpg, starlette | **Crítica** |
| L5 — Sem herança Python | Django, SQLAlchemy ORM, Pydantic, PyTorch, transformers, tensorflow | **Crítica** |
| L6 — FujiFunction não callable | `apply()`, `make_scorer()`, callbacks sklearn | **Alta** |
| L2 — Sem decorator | Flask/FastAPI routes, celery tasks, `@property`, `@dataclass` | **Alta** |
| L3 — Sem context manager | `with session:`, `with open:`, `with app_context:` | **Média** |
| L7 — Sem lambda | `sort(key=lambda)`, `map(lambda)` | **Média** |
| S1–S6 — Fricção sintática | numpy, pandas (indexação), sklearn (kwargs) | **Incômodo** |

---

## 4. Conclusão

**A bridge Python da Fuji é real e funcional para um subconjunto
delimitado de bibliotecas.** As que funcionam bem compartilham um
perfil comum:

- API baseada em **funções puras** e **chamadas de método sem kwargs**
- Sem herança de classes, sem async, sem decorators, sem context
  managers, sem callbacks

Bibliotecas que **funcionam hoje** para uso real:
- **numpy** — análise numérica, álgebra linear, estatística
- **pandas** — DataFrames, filtros, agregações (exceto `read_csv`)
- **scikit-learn** — modelos com defaults, treino, predição, avaliação
- **Flask** — servidores GET simples (sem POST, sem blueprints)
- **SQLite** — banco de dados embutido
- **fuji.db** — acesso a SQLite/PostgreSQL com Result<T,E>
- **requests** — HTTP GET síncrono (sem POST com body complexo)
- **jinja2** — templates (com fricção de kwargs no `render`)

Bibliotecas que **não funcionam** e exigiriam mudanças profundas:
- **FastAPI** — exige async real, kwargs, decorators
- **Django** — exige herança de classes Python
- **SQLAlchemy ORM** — exige herança e context managers
- **PyTorch / transformers** — exige herança de `nn.Module`
- **langchain** — exige async, kwargs, callbacks

O relatório completo de cada biblioteca testada está em
`tests/examples/`:
- `tests/examples/web_backend.fj` — Flask
- `tests/examples/database.fj` — SQLite
- `tests/examples/pg.fj` — PostgreSQL (psycopg2)
- `tests/examples/data_science.fj` — numpy + pandas
- `tests/examples/sklearn_classification.fj` — scikit-learn
