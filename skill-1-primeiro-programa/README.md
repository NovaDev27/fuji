# Fuji: seu primeiro programa com testes em português

Skill #1 da Fuji, para iniciante brasileiro aprendendo a programar.

Em ~15 minutos você instala a Fuji, roda o olá-mundo, valida um cadastro com `fuji.validar` e roda 5 testes nativos — tudo em português.

## Começo rápido

```bash
# Passo 0 — baixar o código
git clone https://github.com/NovaDev27/fuji.git
cd fuji
```

Linux / Mac:
```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e .
```

Windows (PowerShell):
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
```
Se o PowerShell bloquear o Activate, rode: `Set-ExecutionPolicy -Scope Process RemoteSigned`, e tente de novo. Vale só nesta janela, fechou o PowerShell volta ao normal.

Depois, entre na pasta desta skill:
```bash
cd skill-1-primeiro-programa
fuji exemplos/ola-mundo.fj
fuji exemplos/validar-cadastro.fj
fuji --test exemplos
```

Esperado no final: `1 suites, 5 casos, 0 falhas`

## O que tem aqui

- `SKILL.md` — quando usar, como usar, exemplo e limites
- `exemplos/ola-mundo.fj` — primeiro programa
- `exemplos/validar-cadastro.fj` — validação de nome e email
- `exemplos/validar-cadastro_tests.fj` — 5 testes nativos
- `docs/comecando.md` — instalação passo a passo

## Status

Testado em 10/12/2026 no Linux e no Windows (PowerShell), com instalação limpa: olá-mundo OK, validar-cadastro OK, 5 testes OK.

Não é para produção. A Fuji é 0.1.0, para aprender e prototipar.
