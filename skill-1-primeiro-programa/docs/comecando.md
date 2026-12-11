# Começando com Fuji

## Requisito
Python 3.12 ou mais novo, instalado no PATH.

## Passo 0 — baixar o código
```bash
git clone https://github.com/NovaDev27/fuji.git
cd fuji
```
Repo público, no ar desde 10/12/2026.

## Instalação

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
Se o PowerShell bloquear o Activate, rode: `Set-ExecutionPolicy -Scope Process RemoteSigned`, e tente o Activate de novo. Vale só nesta janela, fechou o PowerShell volta ao normal.

## Entrar na pasta da skill
Os exemplos ficam em `skill-1-primeiro-programa/`. Os comandos abaixo rodam de lá:
```bash
cd skill-1-primeiro-programa
```

## Primeiro programa
```bash
fuji exemplos/ola-mundo.fj
```
Saída esperada:
```
Olá, Fuji!
```

## Validação de cadastro
```bash
fuji exemplos/validar-cadastro.fj
```
Saída esperada:
```
Ok('Cadastro ok: Ana <ana@exemplo.com>')
Err('Texto deve ter no minimo 3 caractere(s), tem 2')
Err("'email-invalido' nao e um email valido")
```

## Testes
```bash
fuji --test exemplos
```
Saída esperada:
```
1 suites, 5 casos, 0 falhas
```

## Se der erro
Leia a moldura de erro da Fuji: ela mostra a linha, a coluna e uma dica. Erro de parse, por exemplo, aparece antes de qualquer teste rodar — e agora conta como falha, não como "0 falhas".
