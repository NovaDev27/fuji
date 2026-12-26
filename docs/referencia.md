# Fuji em uma página

A linguagem inteira, direto ao ponto, para quem já programou em alguma coisa
ou está chegando agora pela engenharia. Não é curso: é a página que você deixa
aberta do lado enquanto programa o robô.

Nunca programou? Comece por [Primeiros passos](primeiros-passos.md), que leva
da conta no papel ao robô.

Todo bloco de código desta página roda de verdade: o teste
`tests/test_referencia.py` executa cada um e confere o que está escrito depois
de `// →`.

## Rodar

```
fuji programa.fj                 # roda
fuji --test pasta                # roda os blocos test dos arquivos .fj da pasta
fuji --check-types programa.fj   # confere as anotações de tipo antes de rodar
```

O comando `fuji` aparece depois de instalar, e não precisa de Python: é um
comando só, em [Instalação no README](../README.pt-BR.md#instalação). Quem tem o
código da Fuji e Python 3.12+ também pode rodar, de dentro da pasta da Fuji,
`python main.py programa.fj`.

## Valores e variáveis

```fuji
let velocidade = 2.5           // float
let voltas = 3                 // int
let nome = "R2"                // str
let ligado = true              // bool
let sensor = null              // sem valor

let imut GRAVIDADE = 9.8       // imut: não pode mudar depois
voltas = voltas + 1

let leitura = sensor ?? 0      // ?? usa o da direita quando o da esquerda é null
print(voltas, leitura)         // → 4 0
print(type(velocidade))        // → float
```

Anotar o tipo é opcional: `let x: float = 1.5`, `fn f(a: int) -> str`. Ao
rodar normal a anotação é documentação; com `--check-types` a Fuji confere
antes de executar.

## Unidades: escreva a unidade colada no número

```fuji
let v = 72 km/h
print(v.em("m/s"))             // → 20 m/s
print(v.valor_em("m/s"))       // → 20.0
print((v * 30 min).em("km"))   // → 36 km
print(1200 kg * 2 m/s2)        // → 2400 N
print(1 m + 50 cm)             // → 1.5 m
print(10 m / 2 m)              // → 5.0
print(100 km/h > 20 m/s)       // → true
print(v.tipo)                  // → velocidade
```

Somar coisas que não combinam para o programa, e antes de ele começar: a
Fuji confere as unidades do código inteiro antes de rodar a primeira linha.
Aqui nem o primeiro `print` aparece:

```fuji-erro
print("começou")
let distancia = 1 m
print(distancia + 2 s)
// erro: Não dá pra somar comprimento (m) com tempo (s)
// (e avisa: nenhuma linha do programa rodou)
```

A conferência antes de rodar só acusa o que tem certeza (número escrito no
código, variável de `let` que não muda). O resto continua sendo conferido
durante a execução, conta por conta. O que fica dentro de um `try` (e as
funções chamadas de lá) também só é conferido na hora, porque o `catch` pode
estar ali justamente pra pegar esse erro.

A conferência lê o código inteiro, inclusive uma função que ninguém chama e
um `if` que nunca é verdadeiro: conta com unidade errada é erro mesmo que
ainda não rode, como num compilador. Pra deixar uma conta errada de
propósito (num exemplo de erro, por exemplo), coloque dentro de `try`.

Unidades que a Fuji conhece:

| Grandeza | Unidades |
|---|---|
| comprimento, área, volume | `mm` `cm` `m` `km`, `mm2` `cm2` `m2`, `mL` `L` `m3` |
| massa | `mg` `g` `kg` `t` |
| tempo, frequência | `ms` `s` `min` `h`, `Hz` |
| velocidade, aceleração | `m/s` `km/h`, `m/s2` |
| força, energia, potência | `N` `kN`, `J` `kJ` `Wh` `kWh`, `W` `kW` `MW` `cv` |
| pressão | `Pa` `kPa` `MPa` `bar` |
| elétrica (corrente, tensão, resistência, carga) | `A` `mA`, `V` `mV` `kV`, `ohm` `kohm`, `Ah` `mAh` |
| ângulo, rotação | `rad` `grau` (ou `deg`), `rad/s` `grau/s` (ou `deg/s`) `rpm` |
| temperatura | `K`, `°C` `C`, `°F` `F` |

A unidade vai colada ou com um espaço (`2 m/s`), mas sem espaço dentro dela:
`2 m / s` é erro. Seno, cosseno e arco com ângulo ficam em `fuji.unidades`
(veja Módulos).

### Raiz, potência e elétrica

```fuji
import fuji.math
import fuji.unidades

let queda = fuji.math.sqrt(2 * (9.8 m/s2) * 20 m)      // velocidade depois de cair 20 m
print(queda)                                           // → 19.799 m/s
print(fuji.math.pow(3 m, 2))                           // → 9 m2
print(10 N * 0.5 m * 100 rpm)                          // → 52.3599 W
print((12 V / 220 ohm).em("mA"))                       // → 54.5455 mA
print(fuji.math.sum([1 m, 2 m, 30 cm]))                // → 3.3 m
print(fuji.unidades.direcao(3 m, 3 m))                 // → 45 grau
```

- A raiz só existe quando a unidade está ao quadrado (`m2`, `m2/s2`). Raiz de
  `3 m` é erro, e costuma mostrar que faltou um termo na conta.
- O radiano some quando a rotação vira outra grandeza: torque × rotação é
  potência (W) e rotação × raio é velocidade (m/s).
- `direcao(x, y)` é o ângulo de um ponto visto da origem, o que o robô usa para
  saber para onde virar.

### Temperatura

`C` e `F` são o mesmo que `°C` e `°F`, para quem não acha o `°` no teclado.
Celsius e Fahrenheit têm deslocamento (0 °C não é "zero de calor"), então:

```fuji
let agua = 25 °C
print(agua.em("K"), agua.em("°F"))     // → 298.15 K 77 °F
print(80 C - 20 C)                     // → 60 K
print(agua + 5 K, agua - 5 K)          // → 30 °C 20 °C
print(-10 C, 0 C == 32 F)              // → -10 C true
```

- Temperatura menos temperatura dá a diferença, em `K` (1 K de diferença é o
  mesmo que 1 °C). Para subir 5 graus, some `5 K`.
- Somar duas temperaturas (`20 C + 30 C`) é erro: não tem sentido físico. Para
  a média, use `fuji.unidades.media([t1, t2])`.
- Multiplicar ou dividir `°C`/`°F` é erro. Converta antes: `t.em("K") * 2`. Em
  kelvin vale qualquer conta, ex.: calor `Q = m · c · ΔT`:

```fuji
let c = 4186 J / (1 kg * 1 K)          // calor específico da água
print(2 kg * c * (80 C - 20 C))        // → 502320 J
```

## Contas, comparações e lógica

```fuji
print(7 / 2, 7 div 2, 7 % 2)        // → 3.5 3 1
print(2 * 3 - 1, -7 div 2)          // → 5 -4
print(3 == 3, 3 != 4, 2 <= 1)       // → true true false
print(true and not false, false or true)   // → true true
print(2 in [1, 2, 3], "Fu" in "Fuji")      // → true true
```

- `div` é a divisão inteira: quantas vezes cabe, arredondando para baixo
  (`-7 div 2` é `-4`, e `a == (a div b) * b + a % b`). Com medidas, só entre
  duas do mesmo tipo: `10 m div 3 m` é `3`. `//` é comentário, não divisão.
- `true` e `false` não são números: `true + 1` é erro e `1 == true` é `false`.

## Texto

```fuji
let s = "Robô Fuji"
print(s.upper(), s.len(), s[0:4])       // → ROBÔ FUJI 9 Robô
print(s.contains("Fuji"), s.starts_with("R"))   // → true true
print("a,b,c".split(","))               // → ["a", "b", "c"]
print("  oi  ".trim() + "!")            // → oi!
print("leitura: " + str(42))            // → leitura: 42
print(int("42") + 1, float("2.5"))      // → 43 2.5
print("a-b".replace("-", "+"))          // → a+b
print("-".join(["x", "y", "z"]))        // → x-y-z
```

Também tem `lower()` e `ends_with(x)`. Escapes: `\n`, `\t`, `\"`, `\\`.

### Valor dentro do texto

Entre chaves, dentro do texto, vai qualquer valor: variável, conta ou
chamada. A Fuji troca pelo valor na hora de rodar.

```fuji
let nome = "Fuji"
let v = 80 km/h
print("Olá, {nome}!")                  // → Olá, Fuji!
print("v = {v.em("m/s")}, o dobro é {v * 2}")   // → v = 22.2222 m/s, o dobro é 160 km/h
print("R$ {12.5 * 2}")                 // → R$ 25.0
print("chave mesmo: {{x}}")            // → chave mesmo: {x}
```

Para escrever a chave de verdade, use `{{` e `}}` (ou `\{` e `\}`). Texto
com JSON dentro, então, fica `"{{\"a\": 1}}"`. Dentro da chave vale `\"` pra
texto (`"{d[\"nome\"]}"`), mas não vale comentário: `//` ali dá erro (a
divisão inteira é `div`). Casas decimais não têm formato próprio na chave:
use `"{fuji.math.round(x, 2)}"`.

## Listas, dicionários e tuplas

```fuji
let l = [10, 20, 30]
l.push(40)
print(l[0], l[-1], len(l))      // → 10 40 4
print(l[1:3], l[::2])           // → [20, 30] [10, 30]
print(l.pop(), l.first(), l.last(), l.contains(20))   // → 40 10 30 true

let d = {"kp": 0.5, "ki": 0.1}
d["kd"] = 0.02
print(d["kp"], len(d))          // → 0.5 3
print(d.keys())                 // → ["kp", "ki", "kd"]
print("kp" in d, "z" in d)      // → true false
for chave, valor in d {
    print(chave, valor)         // → kp 0.5
    break
}

print(d.get("kp"), d.get("z"), d.get("z", 0))   // → 0.5 null 0

let notas = [3, 1, 2]
notas.sort()                    // ordena a própria lista
print(notas)                    // → [1, 2, 3]
notas.reverse()
print(notas)                    // → [3, 2, 1]

let dobro = notas.map(|x| x * 2)        // aplica em cada item
let grandes = notas.filter(|x| x > 1)   // fica só com quem passa
print(dobro, grandes)                   // → [6, 4, 2] [3, 2]

let ponto = (1.5, 2.0)
print(ponto[0])                 // → 1.5
```

Lista e texto começam do 0; `-1` é o último. Fatia é `[inicio:fim:passo]`,
sem o `fim`. `|x| x * 2` é uma função curta (o `x` é o item da vez); dá pra
passar uma `fn` sua no lugar. `for a, b in ...` também abre pares, como os de
`d.items()` ou uma lista de tuplas.

Cuidado com três que devolvem `null` em vez de reclamar:

- `sort()` e `reverse()` mexem na lista e devolvem `null`, então
  `print(l.sort())` mostra `null`. Ordene numa linha e use a lista na outra.
- `pop()` em lista vazia devolve `null`, sem erro. Se a lista pode estar vazia,
  confira `len(l) > 0` antes.
- `d.get("chave")` devolve `null` quando a chave não existe. `d["chave"]`, ao
  contrário, para o programa com erro.

## Decidir e repetir

```fuji
let distancia = 0.3
if distancia < 0.2 {
    print("parar")
} else if distancia < 0.5 {
    print("devagar")            // → devagar
} else {
    print("livre")
}

let i = 0
while i < 3 {
    i = i + 1
}

for k in range(5) {             // 0, 1, 2, 3, 4
    if k == 1 { continue }
    if k == 3 { break }
    print(k)                    // → 0
                                // → 2
}
```

`range(fim)`, `range(inicio, fim)` e `range(inicio, fim, passo)`, sem o `fim`.

`match` escolhe pelo formato do valor:

```fuji
fn classificar(n) {
    match n {
        0 -> return "zero"
        1 | 2 -> return "pouco"
        x if x < 0 -> return "negativo"
        _ -> return "muito"
    }
}
print(classificar(2), classificar(-5), classificar(9))   // → pouco negativo muito
```

## Funções

```fuji
fn area(largura: float, altura: float) -> float {
    return largura * altura
}

fn saudar(nome = "mundo") {     // valor padrão
    return "olá, " + nome
}

print(area(2.0, 3.0))                       // → 6.0
print(area(altura = 3.0, largura = 2.0))    // → 6.0
print(saudar(), saudar("robô"))             // → olá, mundo olá, robô

let dobro = |x| x * 2           // função anônima
print(dobro(21))                // → 42
```

Chamou com valores a mais, a menos ou com um nome que não existe, a Fuji
explica o certo.

## Tipos próprios

```fuji
type Leitura {
    sensor: str
    valor: float
}

let a = Leitura(sensor = "frente", valor = 0.8)
let b = Leitura("lado", 1.2)
a.valor = 0.75
print(a)              // → Leitura { sensor: "frente", valor: 0.75 }
print(type(b))        // → Leitura
```

## Erros sem susto: `Result`

Função que pode falhar devolve `Ok(valor)` ou `Err(motivo)`.

```fuji
fn dividir(a, b) {
    if b == 0 { return Err("divisão por zero") }
    return Ok(a / b)
}

match dividir(10, 0) {
    Ok(v) -> print("deu", v)
    Err(e) -> print("falhou:", e)     // → falhou: divisão por zero
}

let r = dividir(10, 4)
print(r, r.valor, type(r))            // → Ok(2.5) 2.5 Ok

// o padrão também abre o que está dentro do Ok
match Ok([3, 4]) {
    Ok([a, b]) -> print(a + b)         // → 7
    Err(e) -> print(e)
}

// ? devolve o Err na hora e segue com o valor quando é Ok
fn metade_da_divisao(a, b) {
    let v = dividir(a, b)?
    return Ok(v / 2)
}
print(metade_da_divisao(8, 2), metade_da_divisao(1, 0))   // → Ok(2.0) Err("divisão por zero")
```

`.valor` pega o que está dentro de `Ok` ou de `Err`. O nome antigo `.value`
continua funcionando.

Quando o erro vem de código de outra pessoa ou de uma biblioteca e para o
programa, cerque com `try`/`catch`:

```fuji
try {
    let n = int("doze")
} catch e {
    print("não era número")           // → não era número
}

try { print(1 / 0) } catch e { print("erro: {e}") }   // → erro: Divisão por zero não é permitida.
```

`e` é a frase do erro, um texto comum. A caixa inteira, com a dica e a linha,
fica em `e.completo`.

Se der para escolher, prefira `Result`: quem chama vê que pode falhar.

## Testes

Teste mora no próprio arquivo ou em `*_tests.fj`, e roda com `fuji --test pasta` (sem pasta, a pasta atual).

```fuji
fn velocidade_media(d, t) {
    return d / t
}

test "100 m em 20 s dá 5 m/s" {
    esperar(velocidade_media(100 m, 20 s)).ser(5 m/s)
}
```

Quando falha, aparece `FALHOU` com `Esperava:` e `Veio:`.

## Módulos

```fuji
import fuji.math
import fuji.controle as controle

print(fuji.math.sqrt(16), fuji.math.round(3.14159, 2))   // → 4.0 3.14
let limitado = controle.limitar(150, 0, 100)
print(limitado)                                          // → 100
```

| Módulo | Para quê |
|---|---|
| `fuji.robo` | Robô de duas rodas simulado, arena, sensores, animação. [Trilha Robótica](../trilhas/robotica/README.md) |
| `fuji.pinos` | Pinos do Raspberry Pi: LED, botão, PWM, servo em graus e motor por driver; `pinos.simulado()` treina no PC. [Trilha Robótica](../trilhas/robotica/README.md#do-simulador-pro-hardware-de-verdade) |
| `fuji.serial` | Conversa com Arduino pelo USB (linha de texto, `Ok`/`Err` com tempo limite); `serial.simulado()` é um Arduino de mentira |
| `fuji.controle` | PID com anti-windup, `limitar`, `interpolar`. [Trilha Engenharia](../trilhas/engenharia/README.md) |
| `fuji.unidades` | `medida(valor, "un")`, `sen`, `cos`, `tan`, `arco` com ângulo, `arcsen`, `arccos`, `arctan` e `direcao(x, y)` que devolvem ângulo, `media` (de temperaturas também) e `lista()` das unidades. [Trilha Engenharia](../trilhas/engenharia/README.md) |
| `fuji.criptografia` | Hash, Merkle (raiz e prova), assinatura (HMAC e par de chaves Ed25519), cifrar (AES-256-GCM, com chave ou com senha), senha, chave e token. [Trilha Criptografia](../trilhas/criptografia/README.md) |
| `fuji.financeiro` | Dinheiro em centavos exatos, taxa com período, Price e SAC, CPF e CNPJ, Pix copia e cola, boleto, dia útil bancário e livro-razão. [Trilha Financeiro](../trilhas/financeiro/README.md) |
| `fuji.math` | `abs` `min` `max` `sum` `pow` `sqrt` `exp` `log` `log10` `floor` `ceil` `round`, `PI` e `E`. Menos `exp`, `log` e `log10`, aceitam medida com unidade |
| `fuji.io`, `fuji.json` | Ler e gravar arquivo, texto, CSV e JSON (devolvem `Ok`/`Err`); `json.canonico` dá o JSON de forma única, pra tirar hash ou assinar |
| `fuji.nuvem` | Serviço na rede (HTTP + JSON) e a conversa com ele: rotas, chave, tarefa que se repete. [Exemplo](#um-serviço-na-nuvem) |
| `fuji.datetime`, `fuji.log`, `fuji.http`, `fuji.db` | Data e hora, log, pedidos HTTP (`get`, `post`) e banco SQLite |

Esconder um texto e assinar com par de chaves:

```fuji
import fuji.criptografia as cripto

let chave = cripto.gerar_chave()                         // 64 caracteres hex
let cifrado = cripto.cifrar("senha do wi-fi", chave)     // "aesgcm$...", muda a cada vez
print(cripto.decifrar(cifrado, chave))                   // → Ok("senha do wi-fi")
print(type(cripto.decifrar(cifrado, cripto.gerar_chave())))   // → Err

let par = cripto.gerar_par()                             // par.privada assina, par.publica confere
let sig = cripto.assinar_com_privada("firmware v2", par.privada)
print(cripto.conferir_com_publica("firmware v2", sig, par.publica))   // → true
print(cripto.conferir_com_publica("firmware v3", sig, par.publica))   // → false
```

Dinheiro não se mistura com número solto, e centavo não some:

```fuji
import fuji.financeiro as fin

let conta = fin.reais("100,00")
print(conta.dividir(3))                                  // → [R$ 33,34, R$ 33,33, R$ 33,33]
print(fin.reais(0.1) + fin.reais(0.2))                   // → R$ 0,30
print(fin.somar_dias_uteis("2027-02-05", 1))             // → 2027-02-10
print(fin.ler_dinheiro("10 reais"))                      // → Err("\"10 reais\" não é um valor em dinheiro (ex.: \"1.234,56\" ou \"1234.56\")")
```

### Mais de um arquivo

Um programa pode usar outro arquivo `.fj`. O caminho conta a partir da pasta de
quem importa, e o `as` é obrigatório:

```text
import "motor.fj" as motor
import "pecas/roda.fj" as roda

print(motor.velocidade(roda.RAIO))
```

O arquivo roda uma vez só, sem os blocos `test` dele, e não enxerga as
variáveis de quem importa. Erro lá dentro mostra a linha e o nome do arquivo.

## Um serviço na nuvem

`fuji.nuvem` faz um programa Fuji atender pedidos pela rede. O que a função da
rota devolve vira a resposta:

```fuji
import fuji.nuvem as nuvem

let app = nuvem.servidor("estufa")
let leituras = {}

fn guardar(pedido) {
    let corpo = pedido.json()?                  // corpo torto vira erro 400 sozinho
    leituras[pedido.parametros["sensor"]] = corpo["graus"]
    return Ok({"guardadas": len(leituras)})
}
app.rota("POST", "/sensores/:sensor", guardar)

let r = app.simular("POST", "/sensores/norte", {"graus": 24.5})   // testa sem rede
print(r.status, r.corpo)                        // → 200 {"guardadas": 1}
print(app.simular("GET", "/nada").status)       // → 404
```

Depois de montar as rotas, `app.abrir()` atende até o Ctrl+C. Quem fala com ele
usa `nuvem.buscar(url)` e `nuvem.enviar(url, valor)`, que dão `Ok` ou `Err`.

| O quê | Como |
|---|---|
| A função devolve | dicionário, lista, número → JSON; texto → texto; `null` → 204; `Err(motivo)` → 400; `nuvem.resposta(404, valor)` → o que você escolher; `nuvem.html(texto)` → página |
| O pedido traz | `metodo`, `caminho`, `parametros`, `consulta`, `cabecalhos`, `corpo` e `json()` |
| Porta | A variável `PORT`, que os serviços de nuvem definem; sem ela, 8080 e **só este computador** alcança |
| Chave | `app.exigir_chave("MINHA_CHAVE")` lê a chave da variável de ambiente e recusa quem não mandar; `nuvem.enviar(url, valor, chave)` manda |
| Tarefa que se repete | `app.a_cada(5 s, funcao)`, enquanto o serviço está aberto |
| Está vivo? | `GET /saude` responde `{"ok": true}` sem pedir chave |

Limites: as rotas rodam uma de cada vez (conta certa, mas não é para milhares de
pedidos por segundo); o HTTPS é feito pelo serviço de nuvem, na frente; e a
memória some quando o serviço reinicia, então guarde o que importa com `fuji.db`.

## Um robô em 21 linhas

O robô sai de um canto, aponta pro alvo com um PID e anda até chegar.

```fuji
import fuji.robo as robo
import fuji.controle

let arena = robo.arena(3 m, 2 m)
arena.alvo(2.5 m, 1.5 m)

let r = robo.robo(arena, 0.4 m, 0.4 m, 0 grau)
let pid = fuji.controle.pid(0.3, 0.0, 0.0)
pid.limites(-0.2, 0.2)
let dt = 100 ms

while r.tempo < 30 s and not r.chegou and not r.bateu {
    let giro = pid.passo(r.angulo_ate_alvo(), 0 grau, dt) * 1 m/s
    r.rodas(0.25 m/s - giro, 0.25 m/s + giro)
    r.passo(dt)
}

match robo.conferir(r) {
    Ok(msg) -> print("chegou")        // → chegou
    Err(msg) -> print(msg)
}
```

Com `r.animar("robo.html")` no fim, o percurso abre no navegador. O
`angulo_ate_alvo` é gabarito da simulação, que robô de verdade não tem: a
[Trilha Robótica](../trilhas/robotica/README.md) explica a diferença e mostra
o robô desviando de obstáculo só com os sensores.

## Raspberry Pi e Arduino

No PC, a placa é simulada; no Raspberry, apague a linha do `simulado()`.

```fuji
import fuji.pinos as pinos
import fuji.serial as serial

pinos.simulado()
let led = pinos.saida(17)              // GPIO17
led.ligar()
pinos.pausar(500 ms)
print(led.ligado, pinos.tempo())       // → true 0.5 s

let ard = serial.simulado()            // de verdade: serial.abrir("COM3", 9600)
print(ard.ler_linha(1 s))              // → Ok("PRONTO")
print(ard.perguntar("LED 1"))          // → Ok("OK")
```

`ler_linha` nunca trava pra sempre: se nada chegar no tempo, devolve `Err`.
Ligação, sketch do Arduino e avisos de segurança estão na
[Trilha Robótica](../trilhas/robotica/README.md#do-simulador-pro-hardware-de-verdade).

## Funções embutidas

| Função | O que faz |
|---|---|
| `print(a, b, ...)` | Mostra os valores separados por espaço |
| `input("pergunta")` | Lê o que a pessoa digitar (texto) |
| `len(x)` | Tamanho de texto, lista, dicionário ou tupla |
| `range(...)` | Lista de inteiros, sem o fim |
| `int(x)`, `float(x)`, `str(x)`, `bool(x)` | Converte |
| `type(x)` | Nome do tipo: `int`, `float`, `str`, `bool`, `null`, `List`, `Dict`, `Tuple`, `Ok`, `Err`, `fn`, `Medida` ou o seu `type` |
| `Ok(v)`, `Err(e)` | Resultado de algo que pode falhar; o conteúdo sai com `.valor` |
| `esperar(v).ser(x)` | Dentro de `test`: confere que `v` é `x` |

## O que (ainda) não tem

- Escolher as casas decimais dentro do texto (`{x:.2}`): arredonde antes, com
  `fuji.math.round(x, 2)`.
- Classes: dados ficam num `type` e o comportamento em funções que recebem esse
  `type`.
- Rodar dentro de microcontrolador (Arduino, ESP32) ou em tempo real. Os
  limites completos estão em [objetivos](objetivos.md).
