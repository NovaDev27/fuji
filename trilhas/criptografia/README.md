# Trilha Criptografia: segurança pra quem constrói coisas conectadas

> **A linguagem em uma página:** [Fuji em uma página](../../docs/referencia.md)
> tem toda a sintaxe (variável, função, `type`, `Result`, teste, unidade) com
> exemplo que roda. Deixe aberta do lado.
> Nunca programou? Comece por [Primeiros passos](../../docs/primeiros-passos.md).

Robô, sensor, drone e placa que conversam por rádio ou pela rede têm o mesmo
problema: **qualquer um pode escutar e qualquer um pode transmitir**. Esta
trilha ensina as peças que resolvem isso, usando só algoritmo padrão e
biblioteca auditada.

```fuji
import fuji.criptografia as cripto

let chave = cripto.gerar_chave()                  // 256 bits aleatórios
let sig = cripto.assinar("frente", chave)         // HMAC-SHA256
print(cripto.conferir_assinatura("frente", sig, chave))   // true
print(cripto.conferir_assinatura("girar", sig, chave))    // false: mexeram
```

## O que tem aqui

| Arquivo | O que é |
|---|---|
| `exemplos/comando-assinado.fj` | Uma central comanda o robô simulado pelo rádio. O robô só obedece comando assinado e com contador novo: recusa o comando adulterado por um intruso e o comando antigo retransmitido (ataque de replay). |
| `exemplos/criptografia_tests.fj` | 12 testes nativos: SHA-256 oficial, assinatura, chave, senha, Merkle. |

```bash
fuji trilhas/criptografia/exemplos/comando-assinado.fj
# aceito:   frente  -> robô em x = 0.8 m
# aceito:   frente  -> robô em x = 1.1 m
# recusado: assinatura não confere: alguém mexeu na mensagem ou não tem a chave
# recusado: contador 1 já foi usado: é uma mensagem repetida
# aceito:   parar  -> robô em x = 1.1 m

fuji --test trilhas/criptografia/exemplos
# 1 suites, 12 casos, 0 falhas
```

## A API (`import fuji.criptografia as cripto`)

**Integridade: "ninguém mexeu nisso?"**
- `cripto.hash(texto)`: SHA-256 em hexadecimal (64 caracteres).
- `cripto.hash_arquivo(caminho)`: SHA-256 de um arquivo, lido em pedaços. Serve pra conferir firmware antes de gravar.
- `cripto.raiz_merkle(lista)`: um hash só que representa uma lista inteira (por exemplo, os hashes de todos os arquivos de uma pasta). Mudou um item, a ordem ou a quantidade, a raiz muda.
- `cripto.iguais(a, b)`: compara dois textos em tempo constante. Use pra comparar hash e token.

**Autenticidade: "veio de quem tem a chave?"**
- `cripto.assinar(mensagem, chave)`: HMAC-SHA256.
- `cripto.conferir_assinatura(mensagem, assinatura, chave)`: `true` ou `false`, em tempo constante.
- Chave com menos de 16 caracteres dá erro. O certo é `cripto.gerar_chave()`.

**Segredos e senhas**
- `cripto.gerar_chave()`: 256 bits do gerador seguro do sistema operacional.
- `cripto.token(16)`: segredo aleatório (de 8 a 64 bytes).
- `cripto.guardar_senha(senha)`: PBKDF2-SHA256 com sal e 600 mil iterações (recomendação da OWASP). Guarde isso, nunca a senha.
- `cripto.conferir_senha(senha_digitada, guardada)`: `true` ou `false`.

## O que esta trilha NÃO faz (de frente)

- **Ainda não cifra** (não esconde o conteúdo). Hash e assinatura provam que
  ninguém mexeu na mensagem e quem mandou, mas **quem escuta lê tudo**. Cifrar
  vai entrar usando uma biblioteca auditada (AES-GCM), não código próprio.
- **Assinatura com chave compartilhada (HMAC):** quem confere também
  consegue assinar. Pra muitos robôs ouvindo uma central, o certo é
  assinatura com par de chaves (Ed25519), que também está no caminho.
- **Guardar a chave é com você.** A Fuji gera e usa a chave, mas não tem
  cofre: chave escrita no código, como no exemplo, serve só pra aprender.
- **O contador contra repetição vive na memória.** No exemplo, se o robô
  reinicia, `ultimo_contador` volta a 0 e uma mensagem antiga gravada passa
  de novo. Robô de verdade guarda o último contador em memória que sobrevive
  ao desligamento (EEPROM, flash, arquivo) e grava antes de obedecer.
- MD5 e SHA-1 não existem aqui de propósito: estão quebrados.
