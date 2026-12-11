# Skill: Fuji — seu primeiro programa com testes em português

## Quando usar
- Você nunca programou, ou está começando, e quer ver um programa rodar em poucos minutos, em português.
- Você quer aprender o básico de Fuji: função, validação e teste nativo, sem backend, sem banco e sem ML.

## O que você vai fazer (em ~15 minutos)
1. Instalar a Fuji (Python 3.12+).
2. Rodar o olá-mundo.
3. Rodar uma validação de cadastro com `fuji.validar`.
4. Rodar os testes nativos e ver 5 casos passando.

## Como usar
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
Se o PowerShell bloquear o Activate, rode só nesta janela, como administrador não é preciso:
```powershell
Set-ExecutionPolicy -Scope Process RemoteSigned
```
Fechou o PowerShell, volta ao normal. Depois tente o Activate de novo.

Depois, em qualquer sistema, entre na pasta desta skill:
```bash
cd skill-1-primeiro-programa
fuji exemplos/ola-mundo.fj
fuji exemplos/validar-cadastro.fj
fuji --test exemplos
```

Saída esperada do último comando:
```
1 suites, 5 casos, 0 falhas
```

## Exemplo
```fuji
import fuji.validar

fn cadastrar(nome: str, email: str) -> Result<str, str> {
    let nome_ok = fuji.validar.tamanho_minimo(nome, 3)?
    let email_ok = fuji.validar.email(email)?
    return Ok("Cadastro ok: " + nome_ok + " <" + email_ok + ">")
}
```

Teste nativo:
```fuji
test "cadastro valido retorna Ok" {
    esperar(type(cadastrar("Ana", "ana@exemplo.com"))).ser("FujiOk")
}
```

## O que ainda não faz
- Não usa `type` com vários campos, backend, banco de dados ou ML. Isso fica para as próximas skills.
- Fuji é 0.1.0, para aprender e prototipar. Não é para produção.
- Se der erro, leia a moldura de erro: ela mostra linha, coluna e uma dica.

## Arquivos
- `exemplos/ola-mundo.fj` — primeiro programa
- `exemplos/validar-cadastro.fj` — validação de cadastro
- `exemplos/validar-cadastro_tests.fj` — 5 testes nativos
- `docs/comecando.md` — passo a passo de instalação
