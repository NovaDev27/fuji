# 富士 Fuji Language

> A linguagem que entende física. Robótica, engenharia e tecnologia, em português.

**Fuji** é uma linguagem de programação feita para quem constrói coisas que se
mexem. A unidade faz parte da linguagem: `2 m/s * 3 s` dá `6 m`, e somar metro
com segundo para o programa com a explicação em português. E dá pra programar
um robô simulado e ver ele andar no navegador.

> **Limite, de frente:** o robô é **simulado**, com física ideal (sem ruído de
> sensor nem escorregamento). A Fuji não roda em microcontrolador e não é tempo
> real. Os pinos do Raspberry Pi e o Arduino pela serial têm exemplo e modo
> simulado, mas ainda não foram testados numa placa de verdade. Detalhes em
> [`docs/objetivos.md`](docs/objetivos.md).

```fuji
import fuji.robo as robo

let arena = robo.arena(3 m, 2 m)
arena.alvo(2.5 m, 1.5 m)
let r = robo.robo(arena, 0.5 m, 0.5 m, 0 grau)

while not r.chegou and not r.bateu and r.tempo < 30 s {
    let giro = r.angulo_ate_alvo().valor * 0.003 * 1 m/s
    r.rodas(0.3 m/s - giro, 0.3 m/s + giro)
    r.passo(100 ms)
}
print(robo.conferir(r))       // Ok("Chegou no alvo aos ...")
r.animar("robo.html")         // abra no navegador
```

---

## Para que serve

| Trilha | O que a Fuji traz | Onde começar |
|---|---|---|
| **Robótica** | Robô de duas rodas simulado, com sensor de distância, bússola, batida e alvo, animação no navegador (`fuji.robo`) | [`trilhas/robotica`](trilhas/robotica/README.md) |
| **Engenharia** (carros, drones, máquinas, energia) | Unidade escrita direto no número e conferida pela linguagem, controlador PID (`fuji.controle`) | [`trilhas/engenharia`](trilhas/engenharia/README.md) |
| **Criptografia** (sistemas conectados) | Hash de texto e de arquivo, comando assinado (HMAC), senha guardada do jeito certo, chave aleatória (`fuji.criptografia`) | [`trilhas/criptografia`](trilhas/criptografia/README.md) |

O que cada trilha faz, o que não faz e os próximos passos: [`docs/objetivos.md`](docs/objetivos.md).

---

## Instalação

**Não precisa de Python.** Um comando baixa a Fuji pronta, confere o SHA-256 do
arquivo e deixa o comando `fuji` funcionando no terminal. Não pede
administrador.

> Enquanto a 0.3.0 não sai, o instalador pega a versão de ensaio mais nova
> (hoje a [0.3.0-rc4](https://github.com/NovaDev27/fuji/releases/tag/v0.3.0-rc4)).

### Windows

Abra o **PowerShell** (menu Iniciar, digite "PowerShell") e cole:

```powershell
irm https://raw.githubusercontent.com/NovaDev27/fuji/master/install.ps1 | iex
```

Na mesma janela, confira com `fuji --version`. Se o PowerShell disser que não
conhece `fuji`, feche e abra de novo. A Fuji fica em
`%LOCALAPPDATA%\Programs\Fuji`.

**Prefere não rodar script da internet?** Baixe o `fuji-...-windows-x64.zip` na
[página de versões](https://github.com/NovaDev27/fuji/releases), extraia e use o
`fuji.exe` de dentro da pasta `fuji`. Por esse caminho, o Windows pode mostrar
"O Windows protegeu o computador", porque o executável ainda não tem
assinatura digital: clique em **Mais informações** e depois em **Executar
assim mesmo**. O arquivo baixado pelo comando de uma linha não recebe a marca
de "veio da internet", e esse aviso normalmente não aparece.

### macOS e Linux (inclusive Raspberry Pi)

No terminal:

```bash
curl -fsSL https://raw.githubusercontent.com/NovaDev27/fuji/master/install.sh | sh
```

Abra um terminal novo e confira com `fuji --version`. A Fuji fica em
`~/.local/share/fuji` e o comando em `~/.local/bin/fuji`.

- **Mac:** use o comando acima, e não o download pelo navegador. O macOS
  bloqueia o arquivo baixado pelo navegador, porque a Fuji ainda não é
  notarizada pela Apple; baixado pelo terminal, ele roda.
- **Raspberry Pi:** precisa do Raspberry Pi OS de **64 bits**. No de 32 bits,
  use a instalação com Python, logo abaixo.

### Conferir o download na mão

Cada versão publica um `SHA256SUMS.txt` com a impressão digital (SHA-256) de
cada pacote, e o instalador confere antes de instalar. Isso garante que o
arquivo **chegou inteiro e igual ao publicado** (integridade). Não prova quem
publicou (autenticidade): para isso falta a assinatura digital, que ainda não
existe.

### Atualizar, escolher a versão e desinstalar

| Quero... | Windows (PowerShell) | macOS e Linux |
|---|---|---|
| Atualizar | rodar o mesmo comando de novo | rodar o mesmo comando de novo |
| Uma versão específica | `$env:FUJI_VERSAO = "v0.3.0-rc1"` e depois o comando de instalação | `curl -fsSL .../install.sh \| FUJI_VERSAO=v0.3.0-rc1 sh` |
| Desinstalar | `$env:FUJI_DESINSTALAR = "1"` e depois o comando de instalação | `curl -fsSL .../install.sh \| FUJI_DESINSTALAR=1 sh` |

No Windows, feche o PowerShell depois de usar `$env:FUJI_...`, para a opção
não valer na próxima vez que você rodar o instalador.

### Instalação com Python (para desenvolver)

A Fuji sem Python traz só a biblioteca padrão do Python. Use esta instalação
se você vai **mexer no código da Fuji** ou precisa de `py.numpy`,
`py.pandas`, `fuji.ml` ou Postgres. Precisa de Python 3.12+ e do git.

```bash
git clone https://github.com/NovaDev27/fuji.git
cd fuji
sh install-dev.sh               # Windows: .\install-dev.ps1
```

O script cria o ambiente virtual `.venv` e instala o comando `fuji` e o
pytest. Em cada terminal novo, ative o ambiente (`. .venv/bin/activate`, ou
`.venv\Scripts\activate` no Windows). Para fazer na mão: `python -m venv .venv`,
ative, e `pip install -e .`. No macOS sem Python 3, instale antes com
`brew install python@3.13`.

Após a instalação, os comandos a seguir ficam disponíveis:

| Comando | O que faz |
|---------|-----------|
| `fuji <arquivo.fj>` | Executa um programa Fuji |
| `fuji --repl` | Modo interativo (REPL) |
| `fuji --tokens <arquivo.fj>` | Mostra os tokens do arquivo |
| `fuji --ast <arquivo.fj>` | Mostra a AST do arquivo |
| `fuji --test [<dir>]` | Roda os testes Fuji da pasta (sem pasta, a pasta atual) |
| `fuji --check-types <arquivo.fj>` | Confere os tipos antes de rodar |
| `fuji --version` | Mostra a versão instalada |
| `python -m pytest tests/ -v` | Roda os testes do interpretador (instalação com Python) |
| `python -m fuji` | Alternativa a `fuji` (instalação com Python) |

> **Alternativa para desenvolvimento:** `python main.py` continua funcionando
> como antes, sem necessidade de instalação — útil para contribuidores que
> preferem não usar `pip install -e .`.

---

## Olá, Fuji

A sintaxe inteira, com exemplo que roda, está em
[**Fuji em uma página**](docs/referencia.md). Nunca programou, mas sabe física?
Comece por [**Primeiros passos**](docs/primeiros-passos.md): da conta no papel
ao robô em seis ideias.

```fuji
fn main() {
    print("Olá, Fuji!")
}

main()
```

## Exemplos da linguagem

```fuji
// Função com tipo de retorno
fn somar(a: int, b: int) -> int {
    return a + b
}

// Unidades na conta e valor dentro do texto
let v = 80 km/h
let agua = 25 °C
print("v = {v.em("m/s")}, água a {agua.em("K")}")
print([1, 2, 3].map(|x| x * 2), 7 div 2)

// Null safety nativa
let nome: str? = buscar_nome(id)
let exibir = nome ?? "Anônimo"

// Pattern matching
match status {
    200 -> print("OK")
    404 -> print("Não encontrado")
    _   -> print("Outro")
}

// Tipos customizados
type Usuario {
    nome:  str
    email: str
    idade: int?
}

// Testes nativos
test "somar deve funcionar" {
    esperar(somar(2, 3)).ser(5)
}
```

---

## Estrutura do projeto

```
fuji/
├── .github/
│   └── workflows/
│       └── ci.yml             # CI: Linux / Windows / macOS
├── fuji/
│   ├── __init__.py            # Pacote principal
│   ├── __main__.py            # Suporte a `python -m fuji`
│   ├── cli.py                 # CLI (entry point do comando `fuji`)
│   ├── token.py               # TokenType + Token
│   ├── lexer.py               # Fase 1: Lexer
│   ├── ast.py                 # Fase 2: nós da AST
│   ├── parser.py              # Fase 2: Parser
│   ├── interpreter.py         # Fase 3: Interpretador
│   ├── test_runner.py         # Runner de testes Fuji
│   └── stdlib/
│       ├── __init__.py
│       ├── math.py            # Módulo fuji.math
│       ├── unidades.py        # fuji.unidades (engenharia)
│       ├── controle.py        # fuji.controle: PID (engenharia)
│       ├── criptografia.py    # fuji.criptografia (hash, HMAC, senha)
│       ├── robo.py            # fuji.robo: robô simulado (robótica)
│       └── ...                # validar, json, db, http, ml, ...
├── tests/
│   ├── test_lexer.py
│   ├── test_parser.py
│   ├── test_interpreter.py
│   ├── benchmark.py
│   └── examples/
│       ├── hello.fj
│       ├── fibonacci.fj
│       ├── null_safety.fj
│       ├── backend_pedidos.fj
│       ├── data_stats.fj
│       ├── game_score.fj
│       └── ... (11 arquivos .fj ao todo)
├── trilhas/
│   ├── robotica/              # Robô simulado: missões, testes e animação
│   ├── engenharia/            # Unidades e PID: exemplos e testes
│   └── criptografia/          # Comando assinado: exemplos e testes
├── docs/
│   ├── referencia.md          # Fuji em uma página (cada exemplo é testado)
│   ├── primeiros-passos.md    # Da conta no papel ao programa, para quem não programa
│   ├── spec.md
│   └── objetivos.md           # As trilhas da Fuji e o que ela não faz
├── pyproject.toml              # Configuração do pacote Python
├── install.sh                  # Instala a Fuji sem Python (Linux/macOS)
├── install.ps1                 # Instala a Fuji sem Python (Windows)
├── install-dev.sh              # Instalação com Python, para desenvolver (Linux/macOS)
├── install-dev.ps1             # Instalação com Python, para desenvolver (Windows)
├── empacotar/                  # Gera a Fuji sem Python (PyInstaller) e testa o pacote
├── main.py                     # CLI legado (compatibilidade)
└── README.md
```

---

## Mudanças da 0.2.0 (quebram código da 0.1)

A 0.2.0 tirou a cara de Python da Fuji: quem programa nela não vê mais nome
de classe, aspas nem erro de Python. Algumas saídas mudaram:

| O quê | 0.1 | 0.2 |
|---|---|---|
| `type()` de resultado | `"FujiOk"`, `"FujiErr"` | `"Ok"`, `"Err"` |
| `type()` de outros valores | `"NoneType"`, `"list"`, `"dict"`, `"tuple"`, `"FujiFunction"`, `"FujiInstance"` | `"null"`, `"List"`, `"Dict"`, `"Tuple"`, `"fn"`, o nome do `type` |
| Texto dentro de `Ok`, `Err`, campos, listas e dicionários | `Ok('oi')`, `[a, b]` | `Ok("oi")`, `["a", "b"]` |
| Número com expoente | `1e-05`, `1e+20` | `1e-5`, `1e20` |
| `d.keys()`, `d.values()`, `d.items()` | objeto do Python | lista |
| `len()` de número | `null` | erro explicando |
| `range()` com número quebrado (`range(2.5)`) | arredondava pra baixo | erro (`range(4 / 2)` continua valendo) |
| `true` e `false` em conta (`true + 1`) | viravam 1 e 0 | erro; `1 == true` é `false` |
| Função chamada com valores a mais ou a menos | ignorava ou dava "variável não definida" | erro dizendo quantos ela espera |
| Recursão funda | parava em ~150 níveis, em inglês | vai a alguns milhares de níveis e explica em português |
| `fuji.io` e `fuji.json` | `Err` com texto do Python (`[Errno 2]...`) | `Err` em português (`arquivo não encontrado: ...`) |
| Teste nativo que falha | `FAIL` | `FALHOU`, com `Esperava:` e `Veio:` |
| Trilhas | iniciante, cripto (criptomoeda) | robótica, engenharia, criptografia |

Quem tinha `type(x) == "FujiOk"` troca por `type(x) == "Ok"`.

## Mudanças da 0.2.1

| O quê | 0.2.0 | 0.2.1 |
|---|---|---|
| Argumento pelo nome em função Fuji (`f(n = 1)`) | era ignorado | funciona, e explica nome errado ou repetido |
| Mesmo nome duas vezes (`f(a = 1, a = 2)`) | o último valia, sem aviso | erro em português, em função e em `type` |
| `match` com `Ok(v)` / `Err(e)` | não criava `v` nem `e` | desembrulha o valor, inclusive `Ok([a, b])` |
| Conteúdo de `Ok`/`Err` | só `.value` | `.valor` (o `.value` continua funcionando) |
| `conferir_senha` com texto guardado adulterado | `ERRO INTERNO` ou programa travado | erro em português, com teto de iterações |
| `hash_arquivo` sem permissão de leitura | `ERRO INTERNO` com `PermissionError` | erro em português; pasta é avisada como pasta |
| Quem nunca programou | sem porta de entrada | [Primeiros passos](docs/primeiros-passos.md) e [referência em uma página](docs/referencia.md) |
| `fuji arquivo.fj` que dá ERRO FUJI | terminava com código 0, como se tivesse dado certo | termina com código 1 (script e CI percebem) |
| `fuji --test` sem pasta | testava `tests/examples` do código-fonte | testa a pasta atual; pasta sem teste nenhum é erro |
| `import py.x` que não está instalado | linha do Python em inglês | tudo em português, dizendo qual módulo falta |

Código que passava o mesmo nome duas vezes e contava com o último valor agora
para com erro: deixe um só. Quem rodava `fuji --test` na raiz do repositório
agora precisa dizer a pasta: `fuji --test tests/examples`.

## Mudanças da 0.3.0

| O quê | 0.2.1 | 0.3.0 |
|---|---|---|
| Instalar | só com Python | `fuji.exe` (e equivalentes no Mac e Linux) num comando, sem Python |
| Valor dentro do texto | `"v = " + str(v)` | `"v = {v}"`, com qualquer conta dentro das chaves |
| `{` dentro de texto | saía literal | abre um valor; pra escrever a chave mesmo use `{{` e `}}` |
| Listas | só `for` e `push` | `l.map(\|x\| x * 2)` e `l.filter(\|x\| x > 0)` |
| Dicionário no `for` | `for par in d.items()` e `par[0]` | `for chave, valor in d` |
| Divisão inteira | `fuji.math.floor(a / b)` | `a div b` (e `10 m div 3 m` é `3`) |
| Temperatura | não tinha | `K`, `°C` (ou `C`), `°F` (ou `F`), com o deslocamento tratado |
| Erro de unidade | aparecia quando a linha rodava | aparece antes de a primeira linha rodar, quando é certo |
| `-40 C .em("F")` | o `-` valia depois do `.em` | `-40 C` é um número só |
| Criptografia | hash, HMAC, senha | também cifra (AES-256-GCM) e assina com par de chaves (Ed25519) |
| Robótica | só o robô simulado | também pinos do Raspberry Pi (`fuji.pinos`) e Arduino pela serial (`fuji.serial`), com modo simulado |
| Mensagens de erro | | dizem a linha e dão dica pra vírgula decimal, aspa curva, `^` e nome errado |

Código que tinha `{` dentro de texto (JSON escrito à mão, por exemplo) troca
por `{{` e `}}`: a Fuji para com erro explicando isso, em vez de mostrar errado.
`div` virou palavra reservada, e `K`, `C` e `F` logo depois de um número agora
são unidade.

## Roadmap

O alvo da 1.0: quem estuda engenharia instala, aprende e usa a Fuji nas três
trilhas sem tropeçar.

| Etapa | Status |
|---|---|
| Lexer, parser e interpretador | ✅ Pronto |
| Funções, escopos, erros em português e `Result` | ✅ Pronto |
| Unidades na sintaxe, testes nativos e as bibliotecas das três trilhas | ✅ Pronto |
| Referência e primeiros passos, com cada exemplo testado no CI | ✅ Pronto |
| Instalar sem precisar de Python (`fuji.exe` e equivalentes no Mac e Linux) | ✅ Pronto (testado no CI dos 5 sistemas; falta alguém de fora instalar do zero) |
| Linguagem: valor dentro do texto (interpolação), `map` e `filter`, `for chave, valor`, divisão inteira | ✅ Pronto |
| Temperatura como unidade; unidades conferidas antes de rodar | ✅ Pronto |
| Criptografia: cifrar com AES-GCM e assinar com par de chaves (Ed25519) | ✅ Pronto |
| Robótica: comandar Raspberry Pi (pinos) e Arduino (serial) | ✅ Pronto no simulado (falta testar numa placa de verdade) |
| **1.0** | ⏳ Falta publicar |

Depois da 1.0, sem data: editor próprio, site, motor mais rápido que o de hoje
(que roda em cima do Python). Nenhum deles muda o que a Fuji ensina, por isso
ficam para depois.

---

## Licença

Apache License 2.0 — veja [LICENSE](LICENSE)

---

> 山は動かない。良いコードもそうだ。  
> *"A montanha não se move. O bom código tampouco."*
