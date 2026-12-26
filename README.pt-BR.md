# 富士 Fuji Language

[Read in English](README.md)

> A linguagem que entende física. Robótica, engenharia e tecnologia, em português.

> A partir da próxima versão, a Fuji fala **inglês por padrão**. Esta página e as
> trilhas usam o português: rode com `fuji --lang pt programa.fj`, ou deixe a variável
> `FUJI_LANG` valendo `pt`.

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
| **Robótica** | Robô de duas rodas simulado, com sensor de distância, bússola, batida e alvo, animação no navegador (`fuji.robo`); pinos do Raspberry Pi (`fuji.pinos`) e Arduino pelo USB (`fuji.serial`), com modo simulado | [`trilhas/robotica`](trilhas/robotica/README.md) |
| **Engenharia** (carros, drones, máquinas, energia) | Unidade escrita direto no número (inclusive temperatura) e conferida antes de rodar, controlador PID (`fuji.controle`) | [`trilhas/engenharia`](trilhas/engenharia/README.md) |
| **Criptografia** (sistemas conectados) | Hash de texto e de arquivo, comando assinado (HMAC), assinatura com par de chaves (Ed25519), cifrar (AES-256-GCM), senha guardada do jeito certo, chave aleatória (`fuji.criptografia`) | [`trilhas/criptografia`](trilhas/criptografia/README.md) |
| **Financeiro** (pagamentos, cobrança, crédito) | Dinheiro em centavos exatos, juros e parcelas, CPF e CNPJ, Pix copia e cola, boleto, dia útil e livro-razão (`fuji.financeiro`). Não fala com banco | [`trilhas/financeiro`](trilhas/financeiro/README.md) |

O que cada trilha faz, o que não faz e os próximos passos: [`docs/objetivos.md`](docs/objetivos.md).

---

## Instalação

**Não precisa de Python.** Um comando baixa a Fuji pronta, confere o SHA-256 do
arquivo e deixa o comando `fuji` funcionando no terminal. Não pede
administrador.

> O instalador pega a versão mais nova (hoje a
> [1.4.0](https://github.com/NovaDev27/fuji/releases/tag/v1.4.0)). O que mudou
> em cada versão está no [CHANGELOG](CHANGELOG.md).

### Windows

**Com dois cliques** (a partir da 1.2.0): baixe o
`fuji-...-windows-x64-instalador.exe` na
[página de versões](https://github.com/NovaDev27/fuji/releases), abra e clique em
**Instalar**. Ele põe a Fuji no Menu Iniciar e o comando `fuji` no terminal, e
desinstala por **Configurações > Aplicativos**. Um arquivo `.fj` abre no Bloco
de Notas com dois cliques e roda pelo botão direito, em **Rodar na Fuji** (no
Windows 11, dentro de **Mostrar mais opções**).

O instalador ainda não tem assinatura digital. Se aparecer "O Windows protegeu
o computador", clique em **Mais informações** e em **Executar assim mesmo**. Se
o **Controle de Aplicativo Inteligente** bloquear, não há esse botão: use o
comando abaixo. Se ele bloquear também o `fuji.exe`, espere e tente mais tarde,
porque às vezes o Windows libera sozinho. Não desligue a proteção por causa da
Fuji.

**Pelo terminal:** abra o **PowerShell** (menu Iniciar, digite "PowerShell") e cole:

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
de "veio da internet", e esse aviso normalmente não aparece. Testado com o
Windows Defender ligado (17/12/2026, Fuji 1.0.3): instalou em 11 s, abriu em
0,3 s e o Defender não avisou nem bloqueou nada.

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
  use a instalação com Python, logo abaixo. Para mexer nos **pinos**
  (`fuji.pinos`), o pacote do Raspberry Pi (`linux-arm64`) já leva o gpiozero
  e o lgpio: não precisa instalar Python (veja a
  [Trilha Robótica](trilhas/robotica/README.md#raspberry-pi-fujipinos)).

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

A Fuji sem Python traz a biblioteca padrão do Python, a `cryptography` (para
cifrar e assinar com par de chaves) e o `pyserial` (para o Arduino); o pacote
do Raspberry Pi traz também o gpiozero e o lgpio (pinos). Use esta instalação
se você vai **mexer no código da Fuji** ou precisa de `py.numpy`,
`py.pandas`, `fuji.ml` ou Postgres.
Precisa de Python 3.12+ e do git.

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
| `fuji --lang pt <arquivo.fj>` | Roda com as mensagens em português |
| `fuji exemplos` / `fuji examples` | Copia as trilhas / os exemplos em inglês |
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

// Null safety nativa: ?? usa o da direita quando o da esquerda é null
let apelidos = {"ana": "Aninha"}
let exibir = apelidos.get("bruno") ?? "Anônimo"
print(exibir)

// Pattern matching
let status = 404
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
let u = Usuario(nome = "Ana", email = "ana@exemplo.com")
print(u.nome, u.idade)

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
│       ├── ci.yml             # CI: Linux / Windows / macOS
│       ├── release.yml        # Gera e publica a Fuji sem Python (5 sistemas)
│       ├── placa-simulada.yml # Raspberry Pi (gpio-sim) e Arduino (simavr) sem placa
│       └── repetir-sem-maquina.yml  # Repete o job que o GitHub cancelou sem rodar
├── fuji/
│   ├── __init__.py            # Pacote principal
│   ├── __main__.py            # Suporte a `python -m fuji`
│   ├── cli.py                 # CLI (entry point do comando `fuji`)
│   ├── token.py               # TokenType + Token
│   ├── lexer.py               # Fase 1: Lexer
│   ├── ast.py                 # Fase 2: nós da AST
│   ├── parser.py              # Fase 2: Parser
│   ├── interpreter.py         # Fase 3: Interpretador
│   ├── conferir_unidades.py   # Confere as unidades antes de rodar
│   ├── test_runner.py         # Runner de testes Fuji
│   └── stdlib/
│       ├── __init__.py
│       ├── math.py            # Módulo fuji.math
│       ├── unidades.py        # fuji.unidades (engenharia)
│       ├── controle.py        # fuji.controle: PID (engenharia)
│       ├── criptografia.py    # fuji.criptografia (hash, HMAC, senha)
│       ├── financeiro.py      # fuji.financeiro: dinheiro, Pix, boleto, livro-razão
│       ├── robo.py            # fuji.robo: robô simulado (robótica)
│       ├── pinos.py           # fuji.pinos: pinos do Raspberry Pi
│       ├── serial.py          # fuji.serial: Arduino pelo USB
│       └── ...                # validar, json, db, http, ml, ...
├── tests/
│   ├── test_lexer.py
│   ├── test_parser.py
│   ├── test_interpreter.py
│   ├── benchmark.py
│   ├── placa_simulada/        # Scripts do Raspberry Pi e do Arduino simulados
│   └── examples/
│       ├── hello.fj
│       ├── fibonacci.fj
│       ├── null_safety.fj
│       ├── backend_pedidos.fj
│       ├── data_stats.fj
│       ├── game_score.fj
│       └── ... (29 arquivos .fj ao todo)
├── trilhas/
│   ├── robotica/              # Robô simulado: missões, testes e animação
│   ├── engenharia/            # Unidades e PID: exemplos e testes
│   ├── criptografia/          # Comando assinado: exemplos e testes
│   └── financeiro/            # Conta, empréstimo e cobrança: exemplos e testes
├── docs/
│   ├── referencia.md          # Fuji em uma página (cada exemplo é testado)
│   ├── primeiros-passos.md    # Da conta no papel ao programa, para quem não programa
│   ├── spec.md                # Gramática e notas técnicas
│   └── objetivos.md           # As trilhas da Fuji e o que ela não faz
├── CHANGELOG.md                # O que mudou em cada versão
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

## Mudanças

O que mudou em cada versão, com o que quebra código antigo destacado, está no
[CHANGELOG](CHANGELOG.md). Quem vem da 0.2: `{` dentro de texto agora abre um
valor (para a chave mesmo, use `{{` e `}}`), `div` virou palavra reservada, e
`K`, `C` e `F` logo depois de um número são unidade.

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
| **1.0** | ✅ Publicada em 15/12/2026 |

Depois da 1.0, nesta ordem:

1. ✅ **Windows com o Defender ligado** (17/12/2026): sem aviso nem bloqueio.
2. ✅ **Placa simulada no GitHub** (workflow *Placa simulada*): o Raspberry Pi com
   o chip de GPIO simulado pelo Linux (gpio-sim) e o Arduino Uno rodando o
   sketch compilado num ATmega328P emulado (simavr). Prova o caminho do
   software até o chip; a parte elétrica só uma placa de verdade prova.
3. ✅ **Motor mais rápido** (1.0.4 e 1.0.5): listas não são mais copiadas a cada
   chamada, e contas com unidade ficaram 1,5× mais rápidas. Outro salto, só se
   um programa de verdade precisar.
4. ✅ **[Site da Fuji](https://novadev27.github.io/fuji/)** (18/12/2026):
   instalar, aprender e experimentar no navegador sem passar pelo GitHub.
5. **Estudantes instalando do zero**, com o roteiro de teste, quando a Fuji
   estiver pronta para eles.

Editor próprio não está no plano: a Fuji roda em qualquer editor de texto.

---

## Licença

[Apache License 2.0](LICENSE).

---

> 山は動かない。良いコードもそうだ。  
> *"A montanha não se move. O bom código tampouco."*
