# Can you use Fuji on a server?

**For a small service, yes.** For a large system, with many people at the same time, no.
Checked on December 24, 2026. The examples on this page run in the tests
(`tests/test_warnings_and_libraries.py`).

| Use | Answer |
|---|---|
| Learning and prototypes | Yes |
| Small service: sensor, dashboard, internal tool | Yes, with the care described on this page |
| Website with many visits at the same time | No |
| System where an outage hurts someone or costs a lot | No |

Start with something that can stop without causing a problem.

## The two paths

**1. `fuji.cloud`**, which comes with Fuji and needs nothing installed: routes, JSON, access
key, repeating tasks and testing without a network. The routes run **one at a time**. It is
explained in the [reference](reference.md#a-service-in-the-cloud).

```fuji
import fuji.cloud as cloud

let app = cloud.server("shop")

fn hello(request) { return {"hello": request.params["name"]} }
app.route("GET", "/hello/:name", hello)

print(app.simulate("GET", "/hello/ana").body)     // → {"hello": "ana"}
```

**2. Flask**, through the Python bridge: GET, POST, blueprints, `MethodView` and error pages
([what was checked](python-libraries.md)). The full example is
[`api_backend.fj`](../tests/examples/api_backend.fj).

## Database

`fuji.db` uses SQLite and returns `Ok` or `Err`, without crashing the program:

```fuji
import fuji.db as db

let c = db.sqlite_connect(":memory:")?
db.sqlite_execute(c, "CREATE TABLE grade (student TEXT, value REAL)")?
db.sqlite_execute(c, "INSERT INTO grade VALUES (?, ?)", ("Ana", 9.5))?
db.sqlite_commit(c)?
print(db.sqlite_fetchall(db.sqlite_execute(c, "SELECT * FROM grade")?)?)   // → [("Ana", 9.5)]
print(db.sqlite_execute(c, "SELECT * FROM missing"))                       // → Err("sqlite_execute: no such table: missing")
```

- Pass values with `?`, as in the example. Never build SQL by joining text: that is how
  someone breaks into the database.
- With Flask, each request opens its own connection with `sqlite_connect(file, false)`, or
  uses the ready-made connection pool (`sqlite_pool_init` and friends).
- SQLite writes **one thing at a time**. The test `test_api_concurrency.py` sends 50 writes
  at the same time and checks that all 50 got in, with none repeated.
- PostgreSQL: the `pg_*` functions exist, but they still need to be checked against a real
  server.
- ORMs (SQLAlchemy, Django, peewee) don't work.

## What is missing

- **Doing several things at the same time with `async`.** `await` works, but waits for one task
  at a time: it doesn't speed anything up.
- **Speed.** Fuji runs on top of Python and is slower than it. We haven't measured how many
  requests per second it handles.
- **A long load test.** Nobody has left a Fuji service running for weeks to see if memory grows.
- **Monitoring.** There is event logging with `fuji.log`; metrics and tracing (Prometheus,
  OpenTelemetry), no.

## Before going live

1. HTTPS in front: the cloud service usually does this. Fuji alone doesn't.
2. The access key read from an environment variable (`app.require_key`), never written in the
   code.
3. The data that matters in `fuji.db`: whatever is in a variable disappears on a restart.
4. With Flask, a server made for this (like Waitress). `app.run()` is only for development.
