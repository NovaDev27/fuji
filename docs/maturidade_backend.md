# Dá para usar a Fuji num servidor?

**Para um serviço pequeno, dá.** Para um sistema grande, com muita gente ao mesmo
tempo, não. Conferido em 24/12/2026. Os exemplos desta página rodam nos testes
(`tests/test_avisos_e_bibliotecas.py`).

| Uso | Resposta |
|---|---|
| Estudo e protótipo | Sim |
| Serviço pequeno: sensor, painel, ferramenta interna | Sim, com os cuidados desta página |
| Site com muitos acessos ao mesmo tempo | Não |
| Sistema em que uma parada machuca alguém ou custa caro | Não |

Comece por algo que possa parar sem causar problema.

## Os dois caminhos

**1. `fuji.nuvem`**, que já vem com a Fuji e não precisa instalar nada: rotas, JSON,
chave de acesso, tarefa que se repete e teste sem rede. As rotas rodam **uma de cada
vez**. Está explicado na [referência](referencia.md#um-serviço-na-nuvem).

```fuji
import fuji.nuvem as nuvem

let app = nuvem.servidor("loja")

fn ola(pedido) { return {"oi": pedido.parametros["nome"]} }
app.rota("GET", "/ola/:nome", ola)

print(app.simular("GET", "/ola/ana").corpo)     // → {"oi": "ana"}
```

**2. Flask**, pela ligação com o Python: GET, POST, blueprints, `MethodView` e página
de erro ([o que foi conferido](compatibilidade.md)). O exemplo completo é o
[`api_backend.fj`](../tests/examples/api_backend.fj).

## Banco de dados

O `fuji.db` usa SQLite e devolve `Ok` ou `Err`, sem derrubar o programa:

```fuji
import fuji.db as db

let c = db.sqlite_connect(":memory:")?
db.sqlite_execute(c, "CREATE TABLE nota (aluno TEXT, valor REAL)")?
db.sqlite_execute(c, "INSERT INTO nota VALUES (?, ?)", ("Ana", 9.5))?
db.sqlite_commit(c)?
print(db.sqlite_fetchall(db.sqlite_execute(c, "SELECT * FROM nota")?)?)   // → [("Ana", 9.5)]
print(db.sqlite_execute(c, "SELECT * FROM nada"))                         // → Err("sqlite_execute: no such table: nada")
```

- Passe os valores com `?`, como no exemplo. Nunca monte o SQL juntando texto: é assim
  que alguém invade o banco.
- Com Flask, cada pedido abre a própria conexão com `sqlite_connect(arquivo, false)`,
  ou usa o conjunto pronto de conexões (`sqlite_pool_init` e companhia).
- O SQLite grava **uma coisa por vez**. O teste `test_concorrencia_api.py` manda 50
  gravações ao mesmo tempo e confere que as 50 entraram, sem repetir.
- PostgreSQL: as funções `pg_*` existem, mas falta conferir com um servidor de verdade.
- ORM (SQLAlchemy, Django, peewee) não funciona.

## O que falta

- **Fazer várias coisas ao mesmo tempo com `async`.** O `await` funciona, mas espera uma
  tarefa de cada vez: não acelera nada.
- **Velocidade.** A Fuji roda em cima do Python e é mais lenta que ele. Não medimos
  quantos pedidos por segundo ela aguenta.
- **Teste de carga longo.** Ninguém deixou um serviço em Fuji ligado por semanas para
  ver se a memória cresce.
- **Acompanhamento.** Há registro de eventos com `fuji.log`; métricas e rastreamento
  (Prometheus, OpenTelemetry), não.

## Antes de pôr no ar

1. HTTPS na frente: o serviço de nuvem costuma fazer isso. A Fuji sozinha não faz.
2. Chave de acesso lida da variável de ambiente (`app.exigir_chave`), nunca escrita no
   código.
3. Os dados que importam no `fuji.db`: o que está em variável some quando reinicia.
4. Com Flask, um servidor feito para isso (como o Waitress). O `app.run()` é só para
   desenvolver.
