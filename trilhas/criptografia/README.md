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

let cifrado = cripto.cifrar("senha do wi-fi", chave)       // AES-256-GCM
print(cripto.decifrar(cifrado, chave))                     // Ok("senha do wi-fi")

let par = cripto.gerar_par()                               // Ed25519
let s = cripto.assinar_com_privada("firmware v2", par.privada)
print(cripto.conferir_com_publica("firmware v2", s, par.publica))   // true
```

## O que tem aqui

| Arquivo | O que é |
|---|---|
| `exemplos/comando-assinado.fj` | Uma central comanda o robô simulado pelo rádio. O robô só obedece comando assinado e com contador novo: recusa o comando adulterado por um intruso e o comando antigo retransmitido (ataque de replay). |
| `exemplos/firmware-assinado.fj` | Atualização de firmware assinada com par de chaves (Ed25519). O robô só tem a chave pública: confere o anúncio do fabricante, o hash do firmware e a versão, e recusa firmware trocado, anúncio assinado por outro par e versão antiga (downgrade). Tem 5 testes nativos no fim. |
| `exemplos/livro-de-contribuicoes.fj` | Um clube de robótica registra quem contribuiu com o quê. Cada membro assina a própria entrada (Ed25519), cada entrada aponta pro hash da anterior e a coordenação assina o fechamento do período (quantidade + raiz Merkle). Recusa trabalho trocado, assinatura no nome de outro, entrada apagada, contribuição contada duas vezes e livro cortado no fim. A chave da Ana fica guardada com senha, e o Bruno prova a contribuição dele só com a raiz (prova Merkle). Tem 7 testes nativos no fim. |
| `exemplos/livro-formato-1.fj` | O mesmo livro no [formato 1](formato-do-livro.md): cada entrada é uma linha de JSON canônico, gravada em `livro-do-clube.jsonl`. Agora a coordenação **cadastra** a chave de cada membro, e contribuição de chave sem cadastro não vale (no exemplo anterior, gerar um par e assinar bastava). Tem revogação de chave perdida, troca da chave da coordenação e o fechamento dentro do livro, com a raiz publicada fora. Recusa 8 fraudes. Tem 9 testes nativos no fim. |
| `formato-do-livro.md` | A especificação do formato 1: campos, forma canônica, assinatura, regras de conferência e Merkle. |
| `verificador/verificar_livro.py` | Verificador de referência em Python (só biblioteca padrão + `cryptography`): confere um livro sem a Fuji. A Fuji e ele são testados juntos e têm que concordar em todo livro. |
| `exemplos/criptografia_tests.fj` | 20 testes nativos: SHA-256 oficial, assinatura, chave, senha, Merkle, cifrar e par de chaves. |

Os exemplos vêm junto com a Fuji. Pegue uma vez só e entre na pasta:

```bash
fuji exemplos
cd fuji-exemplos
```

Você não precisa clonar nada do GitHub. (Quem já clonou o código da Fuji pode
rodar da pasta dele: os caminhos são os mesmos.) Depois:

```bash
fuji trilhas/criptografia/exemplos/comando-assinado.fj
# aceito:   frente  -> robô em x = 0.8 m
# aceito:   frente  -> robô em x = 1.1 m
# recusado: assinatura não confere: alguém mexeu na mensagem ou não tem a chave
# recusado: contador 1 já foi usado: é uma mensagem repetida
# aceito:   parar  -> robô em x = 1.1 m

fuji trilhas/criptografia/exemplos/firmware-assinado.fj
# instalado: versão 2
# recusado:  o firmware não bate com o hash assinado: alguém mexeu nele
# recusado:  assinatura não confere: não foi o fabricante que assinou
# recusado:  versão 1 não é mais nova que a 2: downgrade
# instalado: versão 3

fuji trilhas/criptografia/exemplos/livro-de-contribuicoes.fj
# livro original: OK, 3 entradas
# trabalho trocado: RECUSADO, entrada 2: assinatura não confere com a chave do autor
# no nome da Ana: RECUSADO, entrada 2: assinatura não confere com a chave do autor
# entrada do meio apagada: RECUSADO, entrada 2: número fora de ordem (veio 3)
# mesma contribuição de novo: RECUSADO, entrada 4: essa contribuição desse autor já foi contada
# última cortada, sem fechamento: OK, 2 entradas
# última cortada, com fechamento: RECUSADO, o livro não bate com o fechamento (3 entradas): cortaram ou mudaram algo
# cofre com senha errada abre? false
# prova do Bruno: 2 hashes, confere? true
# mesma prova com a entrada trocada confere? false
#   teste 'anúncio do fabricante passa' ... OK
#   (e mais 4 testes)

fuji trilhas/criptografia/exemplos/livro-formato-1.fj
# livro do clube (lido do arquivo): OK, 13 entradas
# intruso se cadastra sozinho: RECUSADO, entrada 4: assinatura não confere com a chave da coordenação
# contribuição sem cadastro: RECUSADO, entrada 6: autor sem cadastro ativo (chave não cadastrada ou revogada)
# chave revogada do Bruno: RECUSADO, entrada 8: autor sem cadastro ativo (chave não cadastrada ou revogada)
# Bruno repete o conserto: RECUSADO, entrada 10: essa contribuição desse membro já foi contada
# coordenação antiga depois da rotação: RECUSADO, entrada 11: assinatura não confere com a chave da coordenação
# trabalho da Carla trocado: RECUSADO, entrada 12: assinatura não confere com a chave do autor
# entrada com espaço a mais: RECUSADO, entrada 4: não está na forma canônica
# três últimas cortadas, sem a raiz publicada: OK, 10 entradas
# três últimas cortadas, com a raiz publicada: RECUSADO, nenhum fechamento com a raiz publicada: cortaram o livro ou ele é outro
# prova da Carla: 3 hashes, confere com a raiz 2? true
# a mesma prova confere com a raiz 1? false
# confira sem a Fuji: python trilhas/criptografia/verificador/verificar_livro.py livro-do-clube.jsonl

python trilhas/criptografia/verificador/verificar_livro.py livro-do-clube.jsonl
# OK, 13 entradas, 3 membros ativos; último fechamento na entrada 13

fuji --test trilhas/criptografia/exemplos
# 4 suites, 41 casos, 0 falhas
```

## A API (`import fuji.criptografia as cripto`)

**Integridade: "ninguém mexeu nisso?"**
- `cripto.hash(texto)`: SHA-256 em hexadecimal (64 caracteres).
- `cripto.hash_arquivo(caminho)`: SHA-256 de um arquivo, lido em pedaços. Serve pra conferir firmware antes de gravar.
- `cripto.normalizar(texto)`: o texto em Unicode NFC. "José" pode chegar com o `é` num caractere só ou com `e` + acento separado; na tela é igual, mas o hash muda. Normalize nome e texto antes de tirar hash ou assinar.
- `cripto.raiz_merkle(lista)`: um hash só que representa uma lista inteira (por exemplo, os hashes de todos os arquivos de uma pasta). Mudou um item, a ordem ou a quantidade, a raiz muda.
- `cripto.prova_merkle(lista, indice)`: a prova de que `lista[indice]` está na raiz, uma lista curta de hashes (um por nível: 10 hashes pra mil itens). Quem só tem a raiz confere sem precisar da lista inteira.
- `cripto.conferir_prova_merkle(item, prova, raiz)`: `true` ou `false`. Prova estragada dá `false`. Ela prova que o item **está** na lista, não em que posição nem quantos itens a lista tem: pra isso, publique a quantidade junto da raiz, como o fechamento do `livro-de-contribuicoes.fj`.
- `cripto.iguais(a, b)`: compara dois textos em tempo constante. Use pra comparar hash e token.

**Autenticidade: "veio de quem tem a chave?"**
- `cripto.assinar(mensagem, chave)`: HMAC-SHA256.
- `cripto.conferir_assinatura(mensagem, assinatura, chave)`: `true` ou `false`, em tempo constante.
- Chave com menos de 16 caracteres dá erro. O certo é `cripto.gerar_chave()`.

**Assinatura com par de chaves (Ed25519): "veio do fabricante?"**
- `cripto.gerar_par()`: um par novo. `par.privada` assina e fica guardada; `par.publica` só confere e pode ser espalhada (gravada em todo robô, publicada no site). As duas têm 64 caracteres hex. `print(par)` mostra só a pública, de propósito.
- `cripto.assinar_com_privada(mensagem, par.privada)`: assinatura com 128 caracteres hex.
- `cripto.conferir_com_publica(mensagem, assinatura, par.publica)`: `true` ou `false`. Assinatura estragada ou de outra mensagem dá `false`, nunca erro. Chave pública com tamanho errado dá erro explicando.
- **Quando usar qual:** HMAC (`assinar`) quando as duas pontas são suas e podem ter a mesma chave. Par de chaves quando muitos aparelhos conferem e só um pode assinar: abrir um robô e tirar a pública dele não deixa ninguém assinar.

**Esconder: "só quem tem a chave lê"**
- `cripto.cifrar(texto, chave)`: AES-256-GCM. A chave é a de `cripto.gerar_chave()` (64 caracteres hex = 32 bytes); outra coisa dá erro. Sai um texto `aesgcm$...` (nonce de 12 bytes sorteado na hora + texto cifrado + selo de 16 bytes, em base64 que pode ir em URL). Cifrar a mesma coisa duas vezes dá resultados diferentes.
- `cripto.decifrar(cifrado, chave)`: `Ok(texto)` se a chave é a certa e ninguém mexeu; `Err(motivo)` se a chave está errada, se alguém mexeu em qualquer letra ou se o texto não veio de `cifrar`. O motivo não conta qual das duas primeiras foi: isso só ajudaria quem está atacando.

**Segredos e senhas**
- `cripto.gerar_chave()`: 256 bits do gerador seguro do sistema operacional.
- `cripto.token(16)`: segredo aleatório (de 8 a 64 bytes).
- `cripto.guardar_senha(senha)`: PBKDF2-SHA256 com sal e 600 mil iterações (recomendação da OWASP). Guarde isso, nunca a senha.
- `cripto.conferir_senha(senha_digitada, guardada)`: `true` ou `false`.
- `cripto.cifrar_com_senha(texto, senha)`: esconde um texto com uma senha que uma pessoa lembra. A senha vira chave pelo scrypt (sal sorteado, 128 MiB de memória por tentativa, o custo que a OWASP recomenda) e o texto é cifrado com AES-256-GCM. Serve pra guardar a `privada` de um par num arquivo. Senha com menos de 8 caracteres dá erro. Leva uns décimos de segundo de propósito: é isso que deixa adivinhar senha caro.
- `cripto.decifrar_com_senha(cifrado, senha)`: `Ok(texto)` ou `Err(motivo)`, sem contar se foi a senha ou o texto mexido.

## O que esta trilha NÃO faz (de frente)

- **Hash e assinatura não escondem nada.** Eles provam que ninguém mexeu e
  quem mandou, mas quem escuta lê tudo. Pra esconder, use `cifrar`.
- **Assinatura com chave compartilhada (HMAC):** quem confere também
  consegue assinar. Pra muitos robôs ouvindo uma central, use o par de
  chaves (`assinar_com_privada` e `conferir_com_publica`).
- **Guardar a chave é com você.** A Fuji gera e usa as chaves e cifra a
  `privada` com senha (`cifrar_com_senha`), mas não tem cofre de chaves nem
  lembra a senha por você: chave ou senha escrita no código, como nos
  exemplos, serve só pra aprender. Quem tiver a chave do `cifrar` lê tudo; quem tiver a `privada`
  assina como se fosse você.
- **Não combina chave pela rede.** As duas pontas precisam receber a mesma
  chave do `cifrar` antes (na fábrica, por cabo). Combinar chave por um canal
  que alguém escuta (o que o HTTPS faz) não tem aqui.
- **Cifrar não impede repetição.** Um cifrado gravado e reenviado decifra de
  novo. Ponha um contador dentro do texto, como no `comando-assinado.fj`.
- **Cifrar é pra texto.** Arquivo binário grande (um firmware inteiro, por
  exemplo) não tem função própria; pra conferir arquivo, use
  `hash_arquivo` e assine o hash, como no `firmware-assinado.fj`.
- **Troque a chave do `cifrar` bem antes de 4 bilhões de mensagens.** O
  nonce é sorteado, e o padrão (NIST SP 800-38D) limita quantas vezes a
  mesma chave pode ser usada assim. Um robô mandando 10 mensagens por
  segundo leva mais de 10 anos pra chegar lá.
- **Cifrar e o par de chaves usam a biblioteca `cryptography`** (auditada,
  a mais usada no Python), que já vem no pacote sem Python e na instalação
  com Python. Se ela faltar, essas funções avisam como instalar; o resto do
  módulo funciona sem ela.
- **O contador contra repetição vive na memória.** No exemplo, se o robô
  reinicia, `ultimo_contador` volta a 0 e uma mensagem antiga gravada passa
  de novo. Robô de verdade guarda o último contador em memória que sobrevive
  ao desligamento (EEPROM, flash, arquivo) e grava antes de obedecer. O
  mesmo vale pra `versao_instalada` do `firmware-assinado.fj`: sem guardar,
  o downgrade passa depois de um reinício.
- MD5 e SHA-1 não existem aqui de propósito: estão quebrados.
