# 富士 Fuji Language

> Uma linguagem. Todas as áreas. Um ecossistema.

**Fuji** é uma linguagem de programação universal — projetada para funcionar em
todas as áreas da tecnologia com uma única sintaxe limpa, identidade japonesa
e um ecossistema completo.

---

## Instalação

**Requisito:** Python 3.12+ instalado no PATH.

O resultado final é idêntico nos três sistemas operacionais: o comando `fuji`
passa a funcionar no terminal.

### Linux / macOS (terminal Unix)

```bash
git clone https://github.com/seu-usuario/fuji.git
cd fuji
python3 -m venv .venv
. .venv/bin/activate
pip install -e .
fuji tests/examples/hello.fj    # → Olá, Fuji!
```

### macOS sem Python 3 (via Homebrew)

```bash
brew install python@3.13
git clone https://github.com/seu-usuario/fuji.git
cd fuji
python3 -m venv .venv
. .venv/bin/activate
pip install -e .
fuji tests/examples/hello.fj    # → Olá, Fuji!
```

> O macOS Monterey (12.3+) não inclui Python 3 de sistema. O Homebrew é a via
> recomendada.

### Windows (PowerShell)

```powershell
git clone https://github.com/seu-usuario/fuji.git
cd fuji
python -m venv .venv
.venv\Scripts\activate
pip install -e .
fuji tests/examples/hello.fj    # → Olá, Fuji!
```

Após a instalação, os comandos a seguir ficam disponíveis:

| Comando | O que faz |
|---------|-----------|
| `fuji <arquivo.fj>` | Executa um programa Fuji |
| `fuji --repl` | Modo interativo (REPL) |
| `fuji --tokens <arquivo.fj>` | Mostra os tokens do arquivo |
| `fuji --ast <arquivo.fj>` | Mostra a AST do arquivo |
| `fuji --test [<dir>]` | Roda todos os testes Fuji |
| `python -m pytest tests/ -v` | Roda os testes do interpretador |
| `python -m fuji` | Alternativa a `fuji` (idêntico) |

> **Alternativa para desenvolvimento:** `python main.py` continua funcionando
> como antes, sem necessidade de instalação — útil para contribuidores que
> preferem não usar `pip install -e .`.

---

## Olá, Fuji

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
│       └── math.py            # Módulo fuji.math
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
├── docs/
│   └── spec.md
├── pyproject.toml              # Configuração do pacote Python
├── install.sh                  # Script de instalação (Linux/macOS)
├── install.ps1                 # Script de instalação (Windows)
├── main.py                     # CLI legado (compatibilidade)
└── README.md
```

---

## Roadmap

| Fase | Nome | Status |
|------|------|--------|
| 0 | Setup e fundação | ✅ Completo |
| 1 | Lexer | ✅ Completo |
| 2 | Parser + AST | ✅ Completo |
| 3 | Interpretador | ✅ Completo |
| 4 | Funções, escopos e erros | 🔄 Em andamento |
| 5 | Sistema de tipos completo | ⏳ Planejado |
| 6 | Stdlib core + testes nativos | ⏳ Planejado |
| 7 | Bridges + fuji pkg | ⏳ Planejado |
| 8 | Fuji IDE v1 | ⏳ Planejado |
| 9 | fuji.dev v1 | ⏳ Planejado |
| 10 | Bytecode VM + JIT | ⏳ Planejado |
| 11 | Backend LLVM + Wasm | ⏳ Planejado |
| 12 | Bootstrap + v1.0 | ⏳ Marco final |

---

## Licença

Apache License 2.0 — veja [LICENSE](LICENSE)

---

> 山は動かない。良いコードもそうだ。  
> *"A montanha não se move. O bom código tampouco."*
