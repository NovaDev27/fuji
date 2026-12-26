# Primeiros passos: da conta no papel ao programa

Esta página é para quem já sabe física e cálculo da faculdade, mas nunca
programou. Não é um curso de programação. Ela mostra que a conta que você já
faz no papel vira programa, e que um robô é essa mesma conta repetida a cada
passo de tempo.

São seis ideias e meia hora de leitura. Todo bloco de código daqui roda de
verdade: o teste `tests/test_referencia.py` executa cada um e confere o que está
escrito depois de `// →`, que é o que aparece na tela.

## 0. Instalar e rodar

**Instalar.** Não precisa de Python: é um comando só, copiado da
[Instalação no README](../README.pt-BR.md#instalação). Confira com `fuji --version`;
se o terminal disser que não conhece `fuji`, **feche o terminal e abra outro**.

**Uma pasta para os seus programas.** No terminal, crie uma pasta e entre
nela (o terminal sempre começa na sua pasta de usuário):

```
mkdir fuji-aulas
cd fuji-aulas
```

**O primeiro programa.** Ainda no terminal, abra um arquivo `ola.fj` no editor:

- **Windows:** `notepad ola.fj` e responda **Sim** quando ele perguntar se quer
  criar o arquivo. Aberto assim, o Bloco de Notas salva com o nome certo; pelo
  menu "Salvar como", ele costuma salvar `ola.fj.txt`, e a Fuji não acha.
- **Mac e Linux:** `nano ola.fj`. Para salvar, Ctrl+O e Enter; para sair,
  Ctrl+X. (No Mac, evite o TextEdit: ele troca as aspas `"` por aspas curvas, e
  a Fuji não entende.)

Escreva esta linha e salve:

```fuji
print("Olá, Fuji")       // → Olá, Fuji
```

Volte ao terminal e rode:

```
fuji ola.fj
```

Da próxima vez que abrir o terminal, entre na pasta de novo com
`cd fuji-aulas` antes de rodar. Se a Fuji disser "Arquivo não encontrado", ela
mostra em que pasta procurou e o que achou lá.

O que vem depois de `//` é comentário: a Fuji ignora. Nesta página ele mostra
o que o programa imprime.

## 1. Uma conta é uma sequência de linhas

No papel você escreve "seja m = 1200 kg". Na Fuji é `let`, e a unidade vai junto
do número:

```fuji
let massa = 1200 kg
let velocidade = 72 km/h
let energia = massa * velocidade * velocidade / 2

print(energia)             // → 240000 J
print(energia.em("kJ"))    // → 240 kJ
```

O programa roda de cima para baixo, uma linha por vez, como você leria a conta.
Cada comando fica na sua própria linha, sem `;` no fim. Quem vem de C, Java ou
MATLAB vai pôr o `;` por costume: a Fuji para e avisa onde ele está.
Repare que você não converteu km/h para m/s: a Fuji converte sozinha e chegou
em joules. Nome de variável é livre (pode ter acento, como `aceleração`), só não pode ter
espaço nem começar com número. Prefira `velocidade` a `v`, porque daqui a uma semana você vai ler de novo.

Cuidado com um detalhe: nome de unidade logo depois de um número é unidade.
`2 t` é "duas toneladas", não "2 vezes t". Conta com variável sempre leva `*`:
`2 * t`. Se você tiver uma variável `t` e escrever `2 t`, a Fuji para e pergunta
qual dos dois você quis:

```fuji-erro
let t = 3 s
print(2 t)
// erro: '2 t' é ambíguo
```

Por isso nomes como `tempo`, `massa` e `altura` são melhores que `t`, `m` e `h`.

## 2. A unidade confere a conta por você

Se a conta não fecha na análise dimensional, o programa para e explica onde:

```fuji-erro
let massa = 1200 kg
print(massa + 5)
// erro: Não dá pra somar massa (kg) com um número sem unidade (5)
```

Isso é bom. O erro aparece antes de o programa começar, com o motivo e a
linha, em vez de virar um número errado que ninguém percebe. Leia a mensagem
inteira: a última linha quase sempre diz o que fazer.

## 3. Decidir: `if`

Dá para parar o carro antes do obstáculo? A distância de frenagem é v²/(2a):

```fuji
let velocidade = 72 km/h
let desaceleracao = 6 m/s2
let frenagem = velocidade * velocidade / (2 * desaceleracao)
let obstaculo = 40 m

print(frenagem)                     // → 33.3333 m
if frenagem < obstaculo {
    print("para a tempo")           // → para a tempo
} else {
    print("bate")
}
```

O bloco entre `{ }` só roda se a condição for verdadeira; senão, roda o do
`else`. Comparar `33.3333 m` com `40 m` funciona porque os dois são
comprimento. Comparar comprimento com tempo daria erro, como no item 2.

## 4. Fórmula com nome: função

Quando a mesma conta aparece várias vezes, dê um nome a ela:

```fuji
fn frenagem(velocidade, desaceleracao) {
    return velocidade * velocidade / (2 * desaceleracao)
}

for v in [36 km/h, 72 km/h, 108 km/h] {
    print(v, frenagem(v, 6 m/s2))
}
// → 36 km/h 8.33333 m
// → 72 km/h 33.3333 m
// → 108 km/h 75 m
```

`fn` define a fórmula, que recebe valores e devolve o resultado com `return`.
O `for` repete o bloco uma vez para cada item da lista `[ ... ]`. Dobrar a
velocidade quadruplica a frenagem: o programa mostra o que a fórmula já dizia.

## 5. Repetir no tempo: `while`, e é assim que um robô pensa

Muita coisa não tem fórmula fechada: atrito que muda, motor que satura, robô
desviando de obstáculo. Nesses casos você simula. Em vez de calcular o final de
uma vez, você avança um passo pequeno de tempo `dt` e atualiza o estado,
quantas vezes for preciso. Exemplo: uma bola caindo de 20 m.

```fuji
fn tempo_de_queda(altura, dt) {
    let g = 9.8 m/s2
    let v = 0 m/s
    let t = 0 s
    while altura > 0 m {
        v = v + g * dt          // a velocidade muda um pouco
        altura = altura - v * dt  // a posição muda um pouco
        t = t + dt
    }
    return t
}

print(tempo_de_queda(20 m, 100 ms))   // → 2 s
print(tempo_de_queda(20 m, 10 ms))    // → 2.02 s
```

O `while` repete o bloco enquanto a condição for verdadeira. A fórmula
√(2h/g) dá 2,02 s. Com passo de 100 ms a simulação erra um pouco; com 10 ms ela
acerta. Esse é o método de Euler do cálculo numérico, e é exatamente o que o
robô simulado da Fuji faz: a cada `dt` ele lê os sensores, decide a velocidade
das rodas e anda um pouco.

## 6. Conferir com um caso que você conhece: `test`

Engenheiro confere a conta com um caso de resposta conhecida. Na Fuji isso é
um `test`:

```fuji
fn frenagem(velocidade, desaceleracao) {
    return velocidade * velocidade / (2 * desaceleracao)
}

test "20 m/s com 5 m/s2 para em 40 m" {
    esperar(frenagem(20 m/s, 5 m/s2)).ser(40 m)
}
```

Rode com `fuji --test pasta`. Se alguém mexer na fórmula e quebrar a conta,
aparece `FALHOU` com o que era esperado e o que veio. Escreva o teste quando
você tem certeza da resposta, não depois que o programa ficou grande.

## E agora

Os exemplos das trilhas vêm junto com a Fuji: rode `fuji exemplos` e ela
cria a pasta `fuji-exemplos` com tudo. Entre nela (`cd fuji-exemplos`) e siga
a trilha que quiser.

- [Trilha Robótica](../trilhas/robotica/README.md): o robô de duas rodas
  simulado. É a mesma ideia do item 5 com sensores e motores, e você vê o
  percurso no navegador. É simulação: a física é ideal (sem escorregar,
  sem ruído de sensor). Serve para aprender a lógica de controle; um robô de
  verdade erra mais. A trilha também mostra como acender um LED num
  Raspberry Pi e conversar com um Arduino (com modo simulado, ainda não
  testado numa placa de verdade).
- [Trilha Engenharia](../trilhas/engenharia/README.md): unidades, PID e
  controle.
- [Trilha Criptografia](../trilhas/criptografia/README.md): proteger o comando
  que o robô recebe, assinar o firmware com par de chaves (a chave pública fica
  no robô) e esconder um texto com cifra. Ali as funções que
  podem falhar devolvem `Ok` ou `Err`: veja antes a seção
  [Result da referência](referencia.md#erros-sem-susto-result).
- [Fuji em uma página](referencia.md): tudo o que a linguagem tem, para deixar
  aberto do lado enquanto programa.

Travou num erro que não entendeu? A mensagem diz a linha e quase sempre dá a
dica. Se mesmo assim não fizer sentido, abra uma issue em
https://github.com/NovaDev27/fuji/issues com o código e a mensagem. Erro
confuso é bug da Fuji, não seu.
