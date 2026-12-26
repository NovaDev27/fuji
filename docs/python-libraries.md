# Python libraries in Fuji

What works, what doesn't and what nobody has checked yet. Checked on December 24, 2026 by
running each item. The examples on this page run in the tests
(`tests/test_warnings_and_libraries.py`).

`import py.name` opens any library installed in the Python that runs Fuji. In Fuji
installed **without Python** there is only Python's standard library (`json`, `re`,
`sqlite3`...): for pandas or Flask, install Fuji with Python ([README](../README.md)).

## What the Python bridge accepts

| Feature | How it looks in Fuji |
|---|---|
| Named argument | `pd.read_csv(file, sep = ";")` |
| Fuji function as a callback | `column.apply(\|x\| x * 10)` |
| Decorator | `@app.route("/sum", methods = ["POST"])` before `fn` |
| `with` | `with app.app_context() { ... }` |
| Inheriting from a Python class | `type Task extends py.threading.Thread { ... }` |
| Slice, tuple and dictionary | `a[1:4]`, `(1, 2)`, `{"a": 1}` |
| Comparing a whole column | `df[df.city == "NY"]` |
| Catching the library's error | `try { ... } catch e { ... }` |

```fuji
import py.json
import py.threading

try { py.json.loads("this is not JSON") } catch e { print("it failed") }   // → it failed

type Task extends py.threading.Thread {
    fn run(self) { print("running") }
}
let t = Task()
t.start()                                       // → running
t.join()
```

## What doesn't work

| Missing | What to do |
|---|---|
| `a, b = f()` in one go | `let r = f()` and then `r[0]`, `r[1]` |
| The `&` and `\|` operators (combined pandas filter) | `(df.a > 1).__and__(df.b > 2)` |
| A comma in the index: `m[0, 1]`, `df.iloc[0, 1]` | use a tuple: `m[(0, 1)]`, `df.iloc[(0, 1)]` |
| Several `async` tasks at the same time (`asyncio.gather`) | `await` waits for one at a time; use `py.threading` |
| A decorator on `async fn` | use a plain `fn` |
| Passing values when creating a type with `extends` | create it with no values and fill it in afterwards |
| A class field in a type with `extends` | there is no way today: `let` belongs to each object, not to the class. That is why **ORM models don't work** (peewee, SQLAlchemy, Django, Pydantic) |

## Checked libraries

| Library | Version | Status |
|---|---|---|
| **pandas** | 3.1.1 | Works: reading CSV, filtering, sorting, grouping, `apply` |
| **numpy** | 2.5.5 | Works: calculations, masks, slices |
| **Flask** | 3.1.3 | Works: GET, POST with JSON, error pages, blueprints, `MethodView`, `app_context` |
| **Jinja2** | 3.1.6 | Works. Inside a Fuji text, `{{{{ name }}}}` becomes Jinja's `{{ name }}` |
| **sqlite3** | the one in Python | Works, and `fuji.db` already returns `Ok` or `Err` |
| **pydantic** | 2.14.4 | Partly: `TypeAdapter(py.builtins.int)` validates; a model with `BaseModel` doesn't |
| **httpx** | 0.28.1 | Only checked that the client is created; no request was made |
| **peewee** | 4.5.3 | Models don't work |

```fuji
import py.numpy as np
import py.pandas as pd

let df = pd.DataFrame({"city": ["NY", "LA", "NY"], "sales": [10, 20, 30]})
print(df[df.city == "NY"].sales.sum())          // → 40
print(df.sales.apply(|x| x * 2).max())          // → 60
print(np.arange(5)[1:4].tolist())               // → [1, 2, 3]
```

```fuji
import py.flask

let app = py.flask.Flask("shop")

@app.route("/sum", methods = ["POST"])
fn add() {
    let body = py.flask.request.get_json()
    return py.flask.jsonify({"total": body["a"] + body["b"]})
}

let client = app.test_client()
print(client.post("/sum", json = {"a": 2, "b": 3}).get_json())   // → {"total": 5}
```

## Not checked right now

- **scikit-learn and PyTorch:** there are examples in `tests/examples`, but their tests only
  run where the library is installed, and that doesn't happen in the automatic checks.
- **psycopg2 (PostgreSQL):** `fuji.db` has the `pg_*` functions; they still need to be checked
  against a real server.
- **FastAPI, SQLAlchemy, Django, matplotlib** and the rest: nobody ran them on this version.
  The "What doesn't work" table helps predict where they will get stuck.

Used one that isn't here? [Tell us how it went](https://github.com/NovaDev27/fuji/issues).
