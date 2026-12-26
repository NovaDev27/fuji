"""
fuji/idiomas/en.py — As mensagens da Fuji em inglês

Chave: o texto em português, do jeito que está no código. {0}, {1}... são os
valores. Um teste confere que nenhuma mensagem ficou sem par e que os lugares
batem (tests/test_ingles.py).
"""

TEXTOS = {
    # ── python_bridge ──
    "\n"
    "╔══ ERRO FUJI — Bridge Python ════════════════\n"
    "{0}╚═══════════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Python Bridge ═══════════════\n"
        "{0}╚═══════════════════════════════════════════════",
    "Módulo Python '{0}' não encontrado.": "Python module '{0}' was not found.",
    "Módulo Python '{0}' existe, mas não carregou: {1}":
        "Python module '{0}' exists, but it did not load: {1}",
    "A Fuji instalada sem Python traz só a biblioteca padrão do Python.":
        "Fuji installed without Python only includes Python's standard library.",
    "Dica: para usar bibliotecas como numpy ou pandas, instale a Fuji":
        "Tip: to use libraries like numpy or pandas, install Fuji",
    "com Python (README, seção Instalação) e rode de lá.":
        "with Python (see Installation in the README) and run it from there.",
    "Dica: instale com 'pip install {0}'.": "Tip: install it with 'pip install {0}'.",
    "Ele precisa do módulo '{0}', que não está instalado.":
        "It needs the module '{0}', which is not installed.",
    # ── cli ──
    "\n"
    "  FUJI v{0}\n"
    "  ---\n"
    "  A linguagem que entende fisica.\n"
    "  Digite 'sair' para encerrar.\n"
    "  ---\n":
        "\n"
        "  FUJI v{0}\n"
        "  ---\n"
        "  A friendly language for your first programs.\n"
        "  Type 'exit' to leave.\n"
        "  ---\n",
    "Dica: o terminal precisa estar na pasta do arquivo.":
        "Tip: the terminal must be in the folder where the file is.",
    "      Entre nela com  cd nome-da-pasta  e rode de novo.":
        "      Go there with  cd folder-name  and run it again.",
    "\n"
    "╔══ AVISO FUJI ═══════════════════════════════\n"
    "║  A função main foi criada, mas ninguém chamou: nada dela rodou.\n"
    "║  Dica: na Fuji ela não roda sozinha. Escreva na última linha:  {0}\n"
    "║  Linha {1}\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI WARNING ═════════════════════════════\n"
        "║  The function main was created, but nobody called it: none of it ran.\n"
        "║  Tip: in Fuji it does not run by itself. Write on the last line:  {0}\n"
        "║  Line {1}\n"
        "╚═══════════════════════════════════════════",
    "Achei '{0}': o editor colocou .txt no fim do nome.":
        "Found '{0}': the editor added .txt to the end of the name.",
    "Dica: renomeie com  {0} {1} {2}": "Tip: rename it with  {0} {1} {2}",
    "╔══ ERRO FUJI ════════════════════════════════════════════════════════════":
        "╔══ FUJI ERROR ═══════════════════════════════════════════════════════════",
    "║  Arquivo não encontrado: '{0}'": "║  File not found: '{0}'",
    "║  Procurei em: {0}": "║  Looked in: {0}",
    "║  '{0}' é um diretório, não um arquivo.": "║  '{0}' is a folder, not a file.",
    "╔══ AVISO FUJI ════════════════════════════════════════════════════════════":
        "╔══ FUJI WARNING ══════════════════════════════════════════════════════════",
    "║  Arquivos Fuji devem ter extensão .fj": "║  Fuji files must end in .fj",
    "     fuji --test   [<diretório>]   (sem diretório: a pasta atual)":
        "     fuji --test   [<folder>]      (no folder: the current one)",
    "     fuji exemplos [<pasta>]        (copia os exemplos das trilhas)":
        "     fuji examples [<folder>]      (copies the example programs)",
    "\n"
    "╔══ ERRO INTERNO FUJI ════════════════════════════════════════════════════":
        "\n"
        "╔══ FUJI INTERNAL ERROR ══════════════════════════════════════════════════",
    "富士  Até logo!": "富士  See you soon!",
    "\n富士  Até logo!": "\n富士  See you soon!",
    "o fim do arquivo": "the end of the file",
    "\n╔══ ERRO INTERNO FUJI ═══════════════════════": "\n╔══ FUJI INTERNAL ERROR ═════════════════════",
    "║  Dica: reporte este caso em https://github.com/NovaDev27/fuji/issues":
        "║  Tip: please report this at https://github.com/NovaDev27/fuji/issues",
    "║  Erro ao ler arquivo '{0}':": "║  Error reading the file '{0}':",
    "Arquivos .fj nesta pasta: {0}": ".fj files in this folder: {0}",
    "Uso: fuji <arquivo.fj>": "Usage: fuji <file.fj>",
    "     fuji --tokens <arquivo.fj>": "     fuji --tokens <file.fj>",
    "     fuji --ast    <arquivo.fj>": "     fuji --ast    <file.fj>",
    "     fuji --check-types <arquivo.fj>": "     fuji --check-types <file.fj>",
    # ── conferir_unidades ──
    "número": "number",
    "O resto da divisão (%) não existe para medidas.":
        "The remainder (%) does not exist for measurements.",
    'Dica: use m.valor_em("unidade") % n se precisar do resto de um número.':
        'Tip: use m.value_in("unit") % n if you need the remainder of a number.',
    "Não dá pra converter {0} em {1}.": "Can't convert {0} to {1}.",
    "Dica: só dá pra converter entre unidades do mesmo tipo (ex.: km/h em m/s, min em s).":
        "Tip: you can only convert between units of the same kind (e.g. km/h to m/s, min to s).",
    "Não dá pra {0} {1} com {2}.": "Can't {0} {1} and {2}.",
    "Dica: só dá pra fazer isso com medidas do mesmo tipo. Confira se a conta faz sentido.":
        "Tip: this only works with measurements of the same kind. Check if the math makes sense.",
    "Não dá pra {0} {1} com um número sem unidade ({2}).":
        "Can't {0} {1} and a number without a unit ({2}).",
    "Dica: escreva a unidade colada no número ({0} {1}). Se o número vem de uma variável, "
    "crie ela já com unidade, ex.: let x = {2} {3}.":
        "Tip: write the unit right after the number ({0} {1}). If the number comes from a "
        "variable, create it with the unit, e.g. let x = {2} {3}.",
    "Não dá pra tirar uma temperatura ({0}) de {1}.": "Can't subtract a temperature ({0}) from {1}.",
    "Dica: o que dá é temperatura - diferença (t - 5 K) ou temperatura - temperatura (dá a "
    "diferença em K).":
        "Tip: you can do temperature - difference (t - 5 K) or temperature - temperature (gives "
        "the difference in K).",
    "div com medida só entre duas medidas do mesmo tipo.":
        "div on measurements only works between two of the same kind.",
    "Dica: 10 m div 3 m dá 3 (quantas vezes cabe). Pra dividir uma medida por um número, use "
    "/.":
        "Tip: 10 m div 3 m gives 3 (how many times it fits). To divide a measurement by a "
        "number, use /.",
    "Não dá pra {0} {1} com um número sem unidade.": "Can't {0} {1} and a number without a unit.",
    "Dica: escreva a unidade colada no número (ex.: 2 {0}).":
        "Tip: write the unit right after the number (e.g. 2 {0}).",
    "Não dá pra somar duas temperaturas.": "Can't add two temperatures.",
    "Dica: 0 °C não é zero de calor. Pra subir a temperatura, some uma diferença em K: t + 5 "
    "K. Pra média, use fuji.unidades.media([t1, t2]).":
        "Tip: 0 °C is not zero heat. To raise a temperature, add a difference in K: t + 5 K. For "
        "the average, use fuji.units.mean([t1, t2]).",
    "Não dá pra {0} temperatura em {1} direto: 0 {2} não é zero de calor.":
        "Can't {0} a temperature in {1} directly: 0 {2} is not zero heat.",
    'Dica: converta pra kelvin antes: t.em("K").': 'Tip: convert to kelvin first: t.to("K").',
    "somar": "add",
    "subtrair": "subtract",
    "comparar": "compare",
    "multiplicar": "multiply",
    "dividir": "divide",
    # ── dicas ──
    "fn soma(a, b) { return a + b }": "fn add(a, b) { return a + b }",
    'match x { 1 -> print("um")  _ -> print("outro") }  (um caso por linha)':
        'match x { 1 -> print("one")  _ -> print("other") }  (one case per line)',
    "import fuji.math  e depois  fuji.math.sqrt(16)": "import fuji.math  and then  fuji.math.sqrt(16)",
    "Dica: confira o nome do módulo.": "Tip: check the module name.",
    "return a + b": "return a + b",
    "try { ... } catch e { ... }": "try { ... } catch e { ... }",
    'dicionario.pop("chave")  ou  lista.pop()': 'dictionary.pop("key")  or  list.pop()',
    "test com esperar": "test with expect",
    "Dica: na Fuji é minúsculo: true": "Tip: in Fuji it is lowercase: true",
    "Dica: na Fuji é minúsculo: false": "Tip: in Fuji it is lowercase: false",
    "Dica: na Fuji, 'sem valor' é null": "Tip: in Fuji, 'no value' is null",
    "Dica: na Fuji é true": "Tip: in Fuji it is true",
    "Dica: na Fuji é false": "Tip: in Fuji it is false",
    "Dica: pra ordenar, use o método da lista: lista.sort()":
        "Tip: to sort, use the list method: list.sort()",
    'Dica: arquivo fica em fuji.io: import fuji.io  e  fuji.io.read_text("dados.txt")':
        'Tip: files live in fuji.io: import fuji.io  and  fuji.io.read_text("data.txt")',
    "Dica: pra achar a posição de uma letra, use alfabeto.find(letra)":
        "Tip: to find the position of a letter, use alphabet.find(letter)",
    "Dica: é um método da lista: lista.append(x)": "Tip: it is a list method: list.append(x)",
    "Dica: import fuji.unidades  e  fuji.unidades.media([1, 2, 3])":
        "Tip: import fuji.units  and  fuji.units.mean([1, 2, 3])",
    'Dica: pra mostrar na tela, use print("oi")': 'Tip: to show something on the screen, use print("hi")',
    'Dica: pra ler do teclado, use input: let nome = input("Nome: ")':
        'Tip: to read from the keyboard, use input: let name = input("Name: ")',
    "Dica: pra virar texto, use str(x)": "Tip: to turn it into text, use str(x)",
    "A Fuji não tem '{0}': use {1}.": "Fuji does not have '{0}': use {1}.",
    "Dica: confira a ortografia do nome.": "Tip: check the spelling of the name.",
    "Dica: você quis dizer fuji.{0}?": "Tip: did you mean fuji.{0}?",
    "Dica: ela fica em fuji.math: ponha import fuji.math no começo e use {0}":
        "Tip: it lives in fuji.math: put import fuji.math at the top and use {0}",
    "Dica: ela fica em fuji.unidades: ponha import fuji.unidades no começo e use {0}":
        "Tip: it lives in fuji.units: put import fuji.units at the top and use {0}",
    "Dica: fica em fuji.unidades, que recebe ângulo com unidade: {0}":
        "Tip: it lives in fuji.units, which takes an angle with a unit: {0}",
    "Dica: aqui o nome é {0}: {1}": "Tip: here the name is {0}: {1}",
    "Dica: fica em fuji.math: {0}": "Tip: it lives in fuji.math: {0}",
    'Dica: aqui o nome é hash (é SHA-256): hash("texto")':
        'Tip: here the name is hash (it is SHA-256): hash("text")',
    "Dica: um LED é uma saída: saida(17)": "Tip: an LED is an output: output(17)",
    "Dica: você quis dizer '{0}'?": "Tip: did you mean '{0}'?",
    "Dica: os módulos da Fuji são: ": "Tip: the Fuji modules are: ",
    "'{0}' precisa de parênteses em volta do que vai mostrar.":
        "'{0}' needs parentheses around what it will show.",
    "A Fuji não tem '{0}': use print( ).": "Fuji does not have '{0}': use print( ).",
    "Dica: o que existe nele: ": "Tip: what it has: ",
    "type Robo { nome: str }": "type Robot { name: str }",
    "for item in lista { ... }": "for item in list { ... }",
    "let dobro = |x| x * 2": "let double = |x| x * 2",
    'print("oi")': 'print("hi")',
    'println("oi")': 'println("hi")',
    'test "soma" { esperar(1 + 1).ser(2) }': 'test "sum" { expect(1 + 1).to_be(2) }',
    "fuji.unidades.{0}(30 grau)": "fuji.units.{0}(30 deg)",
    "fuji.unidades.{0}(0.5)": "fuji.units.{0}(0.5)",
    "fuji.unidades.direcao(x, y)": "fuji.units.direction(x, y)",
    "Dica: {0}": "Tip: {0}",
    "Exemplo: {0}": "Example: {0}",
    # ── exemplos ──
    "ERRO FUJI": "FUJI ERROR",
    "Exemplos das trilhas em: {0}": "The example programs are in: {0}",
    "Agora entre na pasta e rode a missão 1 da Trilha Robótica:":
        "Now enter the folder and run your first program:",
    "Não achei os exemplos das trilhas nesta instalação da Fuji.":
        "The example programs were not found in this Fuji installation.",
    "Dica: baixe pelo GitHub, em https://github.com/NovaDev27/fuji/tree/master/trilhas":
        "Tip: get them on GitHub: https://github.com/NovaDev27/fuji/tree/master/trilhas",
    "'{0}' já existe e é um arquivo, não uma pasta.":
        "'{0}' already exists and it is a file, not a folder.",
    "Dica: escolha outro nome:  fuji exemplos outra-pasta":
        "Tip: pick another name:  fuji examples other-folder",
    "  {0} arquivo(s) já existia(m) e ficaram como estavam (nada foi apagado).":
        "  {0} file(s) already existed and were left as they were (nothing was deleted).",
    "  {0} arquivo(s) copiado(s).": "  {0} file(s) copied.",
    # ── interpreter ──
    "\n"
    "╔══ ERRO FUJI — {0} ═══════════════════\n"
    "{1}\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — {0} ══════════════════\n"
        "{1}\n"
        "╚═══════════════════════════════════════════",
    "'{0}' não existe aqui: nenhuma variável ou função tem esse nome.":
        "'{0}' does not exist here: no variable or function has that name.",
    "(em '{0} in {1}')": "(in '{0} in {1}')",
    "Dica: passe cada valor uma vez só.": "Tip: pass each value only once.",
    "len() conta itens de texto, lista ou dicionário, mas veio {0} ({1}).":
        "len() counts the items of a text, list or dictionary, but got {0} ({1}).",
    "<fn anônima>": "<anonymous fn>",
    "Dica: você quis dizer '{0}'? A Fuji diferencia maiúscula de minúscula.":
        "Tip: did you mean '{0}'? Fuji cares about upper and lower case.",
    "A Fuji ainda não sabe avaliar essa expressão ({0}).":
        "Fuji does not know how to evaluate this expression yet ({0}).",
    "'for {0} in ...' precisa de pares, mas o item é {1} ({2}).":
        "'for {0} in ...' needs pairs, but the item is {1} ({2}).",
    "Dica: com dicionário, 'for chave, valor in d' já funciona. Pra pegar a posição de uma "
    "lista, use 'for i in range(len(lista))'.":
        "Tip: with a dictionary, 'for key, value in d' already works. To get the position in a "
        "list, use 'for i in range(len(list))'.",
    "usar '{0}' com": "use '{0}' on",
    "Não dá pra {0} {1} com {2} (em '{3} {4} {5}').": "Can't {0} {1} and {2} (in '{3} {4} {5}').",
    "Não dá pra procurar com 'in' dentro de {0} {1}.": "Can't search with 'in' inside {0} {1}.",
    "Dica: 'in' procura em lista, tupla, texto e nas chaves de um dicionário.":
        "Tip: 'in' searches lists, tuples, texts and the keys of a dictionary.",
    "\n"
    "╔══ ERRO FUJI — Runtime ════════════════════\n"
    "║  Operador binário '{0}' não é reconhecido.\n"
    "║  Dica: use um dos operadores: + - * / % == != < > <= >= and or in\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Runtime ═══════════════════\n"
        "║  The binary operator '{0}' is not known.\n"
        "║  Tip: use one of these: + - * / % == != < > <= >= and or in\n"
        "╚═══════════════════════════════════════════",
    "\n"
    "╔══ ERRO FUJI — Runtime ════════════════════\n"
    "║  Operador unário '{0}' não é reconhecido.\n"
    "║  Dica: os operadores unários disponíveis são: -  not\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Runtime ═══════════════════\n"
        "║  The unary operator '{0}' is not known.\n"
        "║  Tip: the unary operators are: -  not\n"
        "╚═══════════════════════════════════════════",
    "\n"
    "╔══ ERRO FUJI — Runtime ════════════════════\n"
    "║  '{0}' não é uma função ou tipo construtível.\n"
    "║  Dica: declare uma função com 'fn nome(...)' antes de chamá-la.\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Runtime ═══════════════════\n"
        "║  '{0}' is not a function or a type you can create.\n"
        "║  Tip: declare a function with 'fn name(...)' before calling it.\n"
        "╚═══════════════════════════════════════════",
    "a função anônima": "the anonymous function",
    "de {0} a {1} valores": "{0} to {1} values",
    "Dica: confira a chamada: {0}({1})": "Tip: check the call: {0}({1})",
    "a função": "the function",
    "\n"
    "╔══ ERRO FUJI — Runtime ════════════════════\n"
    "{0}╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Runtime ═══════════════════\n"
        "{0}╚═══════════════════════════════════════════",
    "Dica: confira a ordem dos valores: {0}.": "Tip: check the order of the values: {0}.",
    "O campo '{0}' de '{1}' espera {2}, mas recebeu {3} ({4}).":
        "The field '{0}' of '{1}' expects {2}, but got {3} ({4}).",
    "\n"
    "╔══ ERRO INTERNO FUJI ════════════════════\n"
    "║  Aconteceu um erro dentro da própria Fuji. Não é culpa do seu código.\n"
    "║  Detalhe técnico, pra quem for consertar: {0}: {1}\n"
    "║  Dica: reporte este caso em https://github.com/NovaDev27/fuji/issues\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI INTERNAL ERROR ══════════════════\n"
        "║  Something broke inside Fuji itself. It is not your code's fault.\n"
        "║  Technical detail, for whoever fixes it: {0}: {1}\n"
        "║  Tip: please report this at https://github.com/NovaDev27/fuji/issues\n"
        "╚═══════════════════════════════════════════",
    "O await da Fuji espera uma tarefa de cada vez: gather e create_task não funcionam.":
        "Fuji's await waits for one task at a time: gather and create_task do not work.",
    "Dica: espere uma por uma (await a() e depois await b()) ou use py.threading.":
        "Tip: wait one by one (await a() and then await b()) or use py.threading.",
    "Esperar uma biblioteca com await ainda não funciona no navegador.":
        "Waiting for a library with await does not work in the browser yet.",
    "Dica: rode na Fuji instalada no seu computador.": "Tip: run it in Fuji installed on your computer.",
    "range() recebe de 1 a 3 números, mas veio {0}.": "range() takes 1 to 3 numbers, but got {0}.",
    "O passo do range() não pode ser 0: ele nunca chegaria no fim.":
        "The step of range() can't be 0: it would never reach the end.",
    "Exemplo: range(0, 10, 2) conta de 2 em 2.": "Example: range(0, 10, 2) counts by twos.",
    "Uma fatia tem até 3 partes (início, fim, passo), mas veio {0}.":
        "A slice has up to 3 parts (start, end, step), but got {0}.",
    "O passo da fatia não pode ser 0.": "The step of a slice can't be 0.",
    "Exemplo: lista[::2] pega um sim, um não.": "Example: list[::2] takes every other item.",
    "não é número": "not a number",
    "Nó não suportado: {0}": "Unsupported node: {0}",
    "(A Fuji achou isso antes de rodar: nenhuma linha do programa rodou.)":
        "(Fuji found this before running: no line of the program ran.)",
    "'return' fora de uma função.": "'return' outside a function.",
    "Dica: return só vale dentro de fn nome() { ... }. Pra mostrar um valor, use print.":
        "Tip: return only works inside fn name() { ... }. To show a value, use print.",
    "Dica: abra o resultado antes: match r { Ok(lista) -> ...  Err(e) -> print(e) }":
        "Tip: open the result first: match r { Ok(list) -> ...  Err(e) -> print(e) }",
    "O for passa por uma lista, mas veio {0} ({1}): não é iterável.":
        "for goes through a list, but got {0} ({1}): it can't be looped over.",
    "'for {0} in ...' pede {1} partes em cada item, mas veio um item com {2}: {3}.":
        "'for {0} in ...' asks for {1} parts in each item, but got an item with {2}: {3}.",
    "Dica: confira quantos nomes você pôs antes do 'in'.":
        "Tip: check how many names you put before 'in'.",
    '"{0}" não é um arquivo .fj.': '"{0}" is not a .fj file.',
    "Módulo da Fuji ou do Python vai sem aspas: import fuji.math":
        "A Fuji or Python module goes without quotes: import fuji.math",
    "Linha {0} de {1}": "Line {0} of {1}",
    "\n"
    "╔══ ERRO FUJI — Runtime ════════════════════\n"
    "║  Objeto '{0}' não suporta 'with' (falta __enter__/__exit__).\n"
    "║  Dica: use 'with' apenas com objetos que são gerenciadores de contexto.\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Runtime ═══════════════════\n"
        "║  Object '{0}' does not support 'with' (missing __enter__/__exit__).\n"
        "║  Tip: use 'with' only with objects that are context managers.\n"
        "╚═══════════════════════════════════════════",
    "\n"
    "╔══ ERRO FUJI — Unidades ═══════════════════\n"
    "║  '{0} {1}' é ambíguo: depois de um número, '{2}' é a unidade {3}, mas você também tem "
    "uma variável chamada '{4}'.\n"
    "║  Se é uma conta, escreva {5} * {6}\n"
    "║  Se é a unidade, dê outro nome pra variável (ex.: tempo, massa, altura).\n"
    "║  Linha {7}\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Units ═════════════════════\n"
        "║  '{0} {1}' is ambiguous: after a number, '{2}' is the unit {3}, but you also have a "
        "variable called '{4}'.\n"
        "║  If it is math, write {5} * {6}\n"
        "║  If it is the unit, give the variable another name (e.g. time, mass, height).\n"
        "║  Line {7}\n"
        "╚═══════════════════════════════════════════",
    "Não dá pra fatiar {0}.": "Can't slice {0}.",
    "Dica: fatia ([inicio:fim]) funciona em lista, texto e tupla.":
        "Tip: slicing ([start:end]) works on lists, texts and tuples.",
    "Dica: se o texto é um número, converta antes: int(texto) ou float(texto).":
        "Tip: if the text is a number, convert it first: int(text) or float(text).",
    "Dentro de um texto só dá pra procurar outro texto, não {0} {1}.":
        "Inside a text you can only search for another text, not {0} {1}.",
    "Dica: converta antes, com str(valor) in texto.": "Tip: convert it first, with str(value) in text.",
    "{0} não pode ser chave de dicionário {1}.": "{0} can't be a dictionary key {1}.",
    "Dica: 'in' num dicionário procura a chave. Pra procurar um valor, use "
    "dicionario.values().":
        "Tip: 'in' on a dictionary searches the keys. To search for a value, use "
        "dictionary.values().",
    "Divisão por zero não é permitida (div por 0).": "Division by zero is not allowed (div by 0).",
    "Dica: verifique se o divisor pode ser zero antes de dividir.":
        "Tip: check if the divisor can be zero before dividing.",
    "O resultado de '{0} div {1}' não é um número inteiro: a conta deu infinito (ou "
    "indefinido).":
        "The result of '{0} div {1}' is not a whole number: the math gave infinity (or "
        "undefined).",
    "Dica: confira se algum dos números não ficou grande demais (ou é infinito).":
        "Tip: check if one of the numbers got too big (or is infinite).",
    "O campo '{0}' de '{1}' recebeu valor duas vezes.": "The field '{0}' of '{1}' got a value twice.",
    "{0}() não funciona com o que recebeu ({1}).": "{0}() does not work with what it got ({1}).",
    "Dica: confira o tipo de cada valor com type(valor).":
        "Tip: check the type of each value with type(value).",
    "{0}({1}) não existe nos números reais.": "{0}({1}) does not exist in the real numbers.",
    "Ex.: raiz de número negativo, log de zero ou de negativo.":
        "E.g. root of a negative number, log of zero or of a negative.",
    "{0}() não achou {1} {2}.": "{0}() did not find {1} {2}.",
    "Dica: confira antes com in: if x in y { ... }": "Tip: check first with in: if x in y { ... }",
    '{0}() não funciona com separador vazio ("").': '{0}() does not work with an empty separator ("").',
    "Dica: pra passar letra por letra, use for letra in texto { ... }":
        "Tip: to go letter by letter, use for letter in text { ... }",
    "{0}() não conhece a codificação {1}.": "{0}() does not know the encoding {1}.",
    'Dica: quase sempre é "utf-8".': 'Tip: it is almost always "utf-8".',
    "O resultado de {0}() ficou grande demais pra caber num número.":
        "The result of {0}() got too big to fit in a number.",
    "{0}() acabou dividindo por zero.": "{0}() ended up dividing by zero.",
    "{0}() da biblioteca {1} parou com erro:": "{0}() from the library {1} stopped with an error:",
    "Dica: confira o que você passou pra ela. Pra tratar o erro, use try { ... } catch e { "
    "... }":
        "Tip: check what you passed to it. To handle the error, use try { ... } catch e { ... }",
    "Dica: confira se não separou um número com vírgula (127,90 vira dois valores).":
        "Tip: check if you wrote a number with a comma (127,90 becomes two values).",
    "Dica: passe os valores na ordem dos campos, ou com nomes: {0}({1}).":
        "Tip: pass the values in the order of the fields, or by name: {0}({1}).",
    "\n"
    "╔══ ERRO FUJI — Runtime ════════════════════\n"
    "║  Tentativa de acessar '.{0}' em null.\n"
    "║  Dica: use '?.' em vez de '.' para acesso seguro em valores nullable.\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Runtime ═══════════════════\n"
        "║  Tried to read '.{0}' from null.\n"
        "║  Tip: use '?.' instead of '.' for safe access when a value may be null.\n"
        "╚═══════════════════════════════════════════",
    ".{0}() recebe uma função, mas veio {1} ({2}).": ".{0}() takes a function, but got {1} ({2}).",
    "Dica: lista.{0}(|x| x * 2)  — o |x| é o item da vez.":
        "Tip: list.{0}(|x| x * 2)  — |x| is the current item.",
    "A posição em {0} precisa ser int, mas veio bool ({1}).":
        "The position in {0} must be int, but got bool ({1}).",
    "Dica: lista[0] é o primeiro item, lista[1] o segundo.":
        "Tip: list[0] is the first item, list[1] the second.",
    "Conversão": "Conversion",
    "Não dá pra transformar {0} em int: não é um número.": "Can't turn {0} into int: it is not a number.",
    "Não dá pra transformar {0} em int.": "Can't turn {0} into int.",
    "Não dá pra transformar {0} em float.": "Can't turn {0} into float.",
    "range() recebe números inteiros, mas veio {0} ({1}).":
        "range() takes whole numbers, but got {0} ({1}).",
    "Os limites da fatia precisam ser int, mas veio {0} ({1}).":
        "The limits of a slice must be int, but got {0} ({1}).",
    "anônima": "anonymous",
    "\n"
    "╔══ ERRO FUJI — Runtime ════════════════════\n"
    "║  Variável '{0}' é imutável (declarada com 'let imut').\n"
    "║  Dica: remova 'imut' da declaração se quiser modificar.\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Runtime ═══════════════════\n"
        "║  The variable '{0}' can't change (it was declared with 'let immut').\n"
        "║  Tip: remove 'immut' from the declaration if you want to change it.\n"
        "╚═══════════════════════════════════════════",
    "\n"
    "╔══ ERRO FUJI — Runtime ════════════════════\n"
    "║  Variável '{0}' não definida para atribuição.\n"
    "║  Dica: declare com 'let {1} = ...' antes de modificar.\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Runtime ═══════════════════\n"
        "║  The variable '{0}' was not created yet.\n"
        "║  Tip: create it with 'let {1} = ...' before changing it.\n"
        "╚═══════════════════════════════════════════",
    "O ? encontrou um Err e não tinha pra quem devolver: Err({0})":
        "The ? found an Err and had nobody to return it to: Err({0})",
    "Dica: fora de função, use match com Ok(v) e Err(e).":
        "Tip: outside a function, use match with Ok(v) and Err(e).",
    "'{0}' fora de um laço.": "'{0}' outside a loop.",
    "Dica: {0} só vale dentro de for, while ou loop.": "Tip: {0} only works inside for, while or loop.",
    "\n"
    "╔══ ERRO FUJI — Runtime ════════════════════\n"
    "║  Decorador '{0}' não é uma função chamável.\n"
    "║  Dica: decoradores precisam ser funções que recebem a função original.\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Runtime ═══════════════════\n"
        "║  The decorator '{0}' is not a function.\n"
        "║  Tip: a decorator must be a function that takes the original function.\n"
        "╚═══════════════════════════════════════════",
    "\n"
    "╔══ ERRO FUJI — Runtime ════════════════════\n"
    "║  Classe base '{0}' não encontrada: {1}\n"
    "║  Dica: verifique se o caminho do extends está correto.\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Runtime ═══════════════════\n"
        "║  The base class '{0}' was not found: {1}\n"
        "║  Tip: check if the path after extends is right.\n"
        "╚═══════════════════════════════════════════",
    "Dica: pra repetir {0} vezes, use for i in range({1}) { ... }":
        "Tip: to repeat {0} times, use for i in range({1}) { ... }",
    "Dica: use uma lista, um texto, um dicionário ou range no for.":
        "Tip: use a list, a text, a dictionary or range in the for.",
    '"{0}" já está sendo importado: um arquivo importa o outro em círculo.':
        '"{0}" is already being imported: one file imports the other in a circle.',
    "Dica: ponha o que os dois usam num terceiro arquivo.":
        "Tip: put what both of them use in a third file.",
    'Não achei o arquivo "{0}".': 'The file "{0}" was not found.',
    "Procurei em: {0}": "Looked in: {0}",
    'O arquivo "{0}" tem um erro:': 'The file "{0}" has an error:',
    "'{0}' não existe aqui: dentro do texto, {{1}} mostra o valor da variável {2}, e ela não "
    "foi criada.":
        "'{0}' does not exist here: inside a text, {{1}} shows the value of the variable {2}, "
        "and it was not created.",
    "Dica: pra escrever {{0}} mesmo (com as chaves), use {{{1}}}.":
        "Tip: to write {{0}} itself (with the braces), use {{{1}}}.",
    "      Se é uma variável, crie antes com  let {0} = ...":
        "      If it is a variable, create it first with  let {0} = ...",
    "tirar o resto (%) de": "take the remainder (%) of",
    "fazer a divisão inteira (div) de": "do whole division (div) with",
    "Dica: true e false não são números na Fuji. Pra contar, use um if: if ok { total = "
    "total + 1 }":
        "Tip: true and false are not numbers in Fuji. To count, use an if: if ok { total = total "
        "+ 1 }",
    "\n"
    "╔══ ERRO FUJI — Runtime ════════════════════\n"
    "║  Divisão por zero não é permitida.\n"
    "║  Dica: verifique se o divisor pode ser zero antes de dividir.\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Runtime ═══════════════════\n"
        "║  Division by zero is not allowed.\n"
        "║  Tip: check if the divisor can be zero before dividing.\n"
        "╚═══════════════════════════════════════════",
    "Resto da divisão (%) por zero não existe.":
        "The remainder (%) of a division by zero does not exist.",
    "Dica: verifique se o divisor pode ser zero antes da conta.":
        "Tip: check if the divisor can be zero before the math.",
    "{0}() não aceita esses argumentos (recebeu {1}).":
        "{0}() does not accept these arguments (got {1}).",
    "uma função anônima": "an anonymous function",
    "Recursão": "Recursion",
    "{0} chamou a si mesma vezes demais (mais de alguns milhares de níveis).":
        "{0} called itself too many times (more than a few thousand levels).",
    "Dica: confira a condição de parada, o if que faz ela parar de se chamar.":
        "Tip: check the stop condition, the if that makes it stop calling itself.",
    "Se a conta é grande de verdade, troque a recursão por um for ou while.":
        "If the job is really that big, replace the recursion with a for or while.",
    "'{0}' não tem o campo '{1}'.": "'{0}' does not have the field '{1}'.",
    "Dica: os campos de '{0}' são: {1}.": "Tip: the fields of '{0}' are: {1}.",
    "Dica: passe cada campo uma vez só, pela posição ou pelo nome.":
        "Tip: pass each field only once, by position or by name.",
    "\n"
    "╔══ ERRO FUJI — Runtime ════════════════════\n"
    "║  Índice {0} fora dos limites (tamanho: {1}).\n"
    "║  Dica: verifique o tamanho com len(lista) antes de acessar.\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Runtime ═══════════════════\n"
        "║  Index {0} is out of range (size: {1}).\n"
        "║  Tip: check the size with len(list) before reading it.\n"
        "╚═══════════════════════════════════════════",
    "A chave {0} não existe nesse dicionário.": "The key {0} does not exist in this dictionary.",
    "Chaves que existem: {0}": "Keys that exist: {0}",
    "Dica: dic.get({0}) devolve null em vez de parar o programa.":
        "Tip: dict.get({0}) returns null instead of stopping the program.",
    "Não dá pra usar [ ] em {0} ({1}).": "Can't use [ ] on {0} ({1}).",
    "Dica: [ ] funciona em lista, texto e dicionário.":
        "Tip: [ ] works on lists, texts and dictionaries.",
    "'não é número' (NaN) não vira int.": "'not a number' (NaN) can't become int.",
    'Dica: a Fuji usa ponto como separador decimal: "3.5", não "3,5".':
        'Tip: Fuji uses a dot for decimals: "3.5", not "3,5".',
    'Dica: só texto que é número vira float, tipo "3.5".':
        'Tip: only text that is a number becomes float, like "3.5".',
    "Dica: se a função é sua, crie antes com  fn {0}(...) { ... }":
        "Tip: if the function is yours, create it first with  fn {0}(...) { ... }",
    "      Se vem de uma biblioteca, confira o import no começo do arquivo.":
        "      If it comes from a library, check the import at the top of the file.",
    "\n"
    "╔══ ERRO FUJI — Runtime ════════════════════\n"
    "║  Módulo '{0}' não encontrado.\n"
    "║  {1}\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Runtime ═══════════════════\n"
        "║  The module '{0}' was not found.\n"
        "║  {1}\n"
        "╚═══════════════════════════════════════════",
    "Dica: pra pôr um item na lista use lista.append(x), ou junte listas: lista + [x].":
        "Tip: to put an item in the list use list.append(x), or join lists: list + [x].",
    "Dica: confira os tipos com type(valor) antes da conta.":
        "Tip: check the types with type(value) before the math.",
    "Não dá pra usar '-' na frente de {0} ({1}).": "Can't use '-' in front of {0} ({1}).",
    "Dica: o '-' na frente só funciona com número ou medida.":
        "Tip: a '-' in front only works with a number or a measurement.",
    "Confira quantos valores essa função recebe.": "Check how many values this function takes.",
    "{0} não tem parâmetro chamado '{1}'.": "{0} has no parameter called '{1}'.",
    "Parâmetros dela: {0}": "Its parameters: {0}",
    "{0} recebeu '{1}' duas vezes (pela posição e pelo nome).":
        "{0} got '{1}' twice (by position and by name).",
    "{0} precisa do valor de '{1}'.": "{0} needs a value for '{1}'.",
    "Dica: passe pela posição ou pelo nome: {0} = ...": "Tip: pass it by position or by name: {0} = ...",
    "\n"
    "╔══ ERRO FUJI — Runtime ════════════════════\n"
    "║  Membro '{0}' não existe no módulo '{1}'.\n":
        "\n"
        "╔══ FUJI ERROR — Runtime ═══════════════════\n"
        "║  '{0}' does not exist in the module '{1}'.\n",
    "Dica: dic.{0}({1}, null) devolve null em vez de parar o programa.":
        "Tip: dict.{0}({1}, null) returns null instead of stopping the program.",
    "{0} não serve de chave de dicionário ({1}).": "{0} can't be a dictionary key ({1}).",
    "Dica: chave de dicionário é texto, número, bool ou tupla.":
        "Tip: a dictionary key is a text, number, bool or tuple.",
    "A posição em {0} precisa ser int, mas veio {1} ({2}).":
        "The position in {0} must be int, but got {1} ({2}).",
    "Dica: pra número com ponto use float(texto) e depois int().":
        "Tip: for a number with decimals use float(text) and then int().",
    'Dica: só texto que é número inteiro vira int, tipo "42".':
        'Tip: only text that is a whole number becomes int, like "42".',
    "Dica: se é a unidade {0}, ela só vem depois de um número:  50 N / (1 {1})":
        "Tip: if it is the unit {0}, it only goes after a number:  50 N / (1 {1})",
    'Dica: se é texto, ponha entre aspas: "{0}".': 'Tip: if it is text, put it in quotes: "{0}".',
    "\n"
    "╔══ ERRO FUJI — Type Checker ═══════════════\n":
        "\n"
        "╔══ FUJI ERROR — Type Checker ══════════════\n",
    "\n"
    "╔══ ERRO FUJI — Runtime ════════════════════\n"
    "║  '{0}' não existe em {1}.\n":
        "\n"
        "╔══ FUJI ERROR — Runtime ═══════════════════\n"
        "║  '{0}' does not exist in {1}.\n",
    "popitem() tira um par, mas o dicionário está vazio.":
        "popitem() takes out one pair, but the dictionary is empty.",
    "Dica: confira antes com len(dicionario) > 0.": "Tip: check first with len(dictionary) > 0.",
    "sort() só ordena itens que dá pra comparar entre si, e essa lista tem: {0}.":
        "sort() only orders items that can be compared with each other, and this list has: {0}.",
    "Dica: deixe só um tipo na lista, ou diga o que comparar: lista.sort(key = |x| x.nome)":
        "Tip: keep only one type in the list, or say what to compare: list.sort(key = |x| x.name)",
    "Dica: o campo '{0}' só guarda {1}.": "Tip: the field '{0}' only holds {1}.",
    "A posição em lista precisa ser int, mas veio {0} ({1}).":
        "The position in a list must be int, but got {0} ({1}).",
    "um texto": "a text",
    "uma tupla": "a tuple",
    "Não dá pra trocar um pedaço de {0}: ele não muda depois de criado.":
        "Can't change a piece of {0}: it does not change after it is created.",
    "║  Dica: o que existe é .ser(valor): esperar(x).ser(10)\n":
        "║  Tip: what exists is .to_be(value): expect(x).to_be(10)\n",
    "Não dá pra criar o campo '{0}' em {1}.": "Can't create the field '{0}' in {1}.",
    "Dica: campo só existe em type que você declarou: type Ponto { x: int }":
        "Tip: fields only exist in a type you declared: type Point { x: int }",
    'Dica: monte outro com replace, ou junte os pedaços: "x" + s[1:]':
        'Tip: build another one with replace, or join the pieces: "x" + s[1:]',
    "Dica: se precisa mudar, use uma lista: [1, 2]": "Tip: if you need to change it, use a list: [1, 2]",
    "║  Dica: pra lista, use fuji.math.{0}(lista), com import fuji.math no começo.\n":
        "║  Tip: for a list, use fuji.math.{0}(list), with import fuji.math at the top.\n",
    "║  Dica: confira a ortografia. print(x) mostra o valor e type(x) mostra o tipo.\n":
        "║  Tip: check the spelling. print(x) shows the value and type(x) shows the type.\n",
    "Índice {0} fora dos limites (tamanho: {1}).": "Index {0} is out of range (size: {1}).",
    "Dica: pra pôr um item novo no fim da lista, use lista.push(valor).":
        "Tip: to put a new item at the end of the list, use list.push(value).",
    "Fatia": "Slice",
    "Expectativa": "Expectation",
    "Linha {0}": "Line {0}",
    "Linha ": "Line ",
    "Dica:": "Tip:",
    "Exemplo:": "Example:",
    " de {0}": " of {0}",
    "Tipos": "Types",
    "  teste '{0}' ... ": "  test '{0}' ... ",
    "{0} recebeu '{1}' duas vezes pelo nome.": "{0} got '{1}' twice by name.",
    "{0} valor{1}": "{0} value{1}",
    "es": "s",
    "{0} espera {1} ({2}), mas recebeu {3}.": "{0} expects {1} ({2}), but got {3}.",
    "Navegador": "Browser",
    "Exemplo: range(10), range(1, 11), range(0, 10, 2)":
        "Example: range(10), range(1, 11), range(0, 10, 2)",
    "Exemplo: range(10), range(1, 11)": "Example: range(10), range(1, 11)",
    "infinito": "infinity",
    "-infinito": "-infinity",
    "fatia(": "slice(",
    "Unidades": "Units",
    "nada": "nothing",
    "nenhum": "none",
    "Conta": "Math",
    "nesse texto": "in this text",
    "nessa lista": "in this list",
    "nessa tupla": "in this tuple",
    "Biblioteca Python": "Python library",
    "'{0}' espera {1} valores ({2}), mas recebeu {3}.": "'{0}' expects {1} values ({2}), but got {3}.",
    "Faltou: {0}.": "Missing: {0}.",
    "Exemplo: lista[1:3], texto[:5]": "Example: list[1:3], text[:5]",
    "Teste": "Test",
    "Esperava: {0}": "Expected: {0}",
    "Veio:     {0}": "Got:      {0}",
    "FALHOU\n    {0}": "FAILED\n    {0}",
    "Jeito certo: {0}({1})": "The right way: {0}({1})",
    "(nenhuma)": "(none)",
    "lista": "list",
    "valor": "value",
    # ── lexer ──
    "║  Dica: dentro do texto, {nome} mostra o valor de nome. Pra escrever a chave mesmo, "
    "use {{ e }}.":
        "║  Tip: inside a text, {name} shows the value of name. To write the brace itself, use "
        "{{ and }}.",
    "\n"
    "╔══ ERRO FUJI — Lexer ══════════════════════\n"
    "║  {0}\n"
    "║  Linha {1}, Coluna {2}\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Lexer ═════════════════════\n"
        "║  {0}\n"
        "║  Line {1}, Column {2}\n"
        "╚═══════════════════════════════════════════",
    "Caractere '{0}' não reconhecido pela linguagem Fuji.\n"
    "║  Dica: verifique se não é um caractere especial colado por engano.":
        "Fuji does not know the character '{0}'.\n"
        "║  Tip: check if it is a special character pasted by accident.",
    "Chaves vazias {} dentro do texto.\n"
    '║  Dica: dentro das chaves vai o valor: "Olá, {nome}". Pra escrever {} mesmo, use {{}}.':
        "Empty braces {} inside the text.\n"
        '║  Tip: the value goes inside the braces: "Hello, {name}". To write {} itself, use {{}}.',
    "Caractere '!' sozinho não é válido em Fuji. Você quis dizer '!=' (diferente)?\n"
    "║  Dica: pra negar, use not: if not ligado { ... }":
        "The character '!' alone is not valid in Fuji. Did you mean '!=' (not equal)?\n"
        "║  Tip: to negate, use not: if not ready { ... }",
    'A aspa curva {0} não funciona na Fuji: use a aspa reta ".\n'
    "║  Dica: ela aparece quando o texto passa pelo Word, WhatsApp ou corretor\n"
    '║        do celular. Apague e digite " de novo no editor.':
        'The curly quote {0} does not work in Fuji: use the straight quote ".\n'
        "║  Tip: it shows up when the text goes through Word, a chat app or a phone\n"
        '║        keyboard. Delete it and type " again in the editor.',
    "A Fuji não usa '^'.\n"
    "║  Dica: nas unidades, o expoente vem colado: m/s2, m2, m3.\n"
    "║        Pra potência de número: import fuji.math  e  fuji.math.pow(2, 3)":
        "Fuji does not use '^'.\n"
        "║  Tip: in units, the exponent goes together: m/s2, m2, m3.\n"
        "║        For powers of numbers: import fuji.math  and  fuji.math.pow(2, 3)",
    "A Fuji não usa '{0}' pra multiplicar: use *.\n"
    "║  Dica: 2 N·m (torque) se escreve  2 N * 1 m":
        "Fuji does not use '{0}' to multiply: use *.\n"
        "║  Tip: 2 N·m (torque) is written  2 N * 1 m",
    'String não fechada — faltou o " no final.': 'Text not closed: the final " is missing.',
    "'{0} {1}{2}...' dentro do texto: na Fuji, {3}{4} começa um comentário e apagaria o "
    "resto da conta.\n"
    '║  Dica: a divisão inteira na Fuji é div: "{x div 2}". Pra escrever a chave mesmo, use '
    "{{ e }}.":
        "'{0} {1}{2}...' inside the text: in Fuji, {3}{4} starts a comment and would erase the "
        "rest of the math.\n"
        '║  Tip: whole division in Fuji is div: "{x div 2}". To write the brace itself, use {{ '
        "and }}.",
    "A Fuji usa aspas duplas no texto, não aspas simples.\n"
    '║  Dica: print("oi")':
        "Fuji uses double quotes for text, not single quotes.\n"
        '║  Tip: print("hi")',
    "Na Fuji, comentário começa com // e não com #.\n"
    "║  Dica: // isto é um comentário":
        "In Fuji, a comment starts with // and not with #.\n"
        "║  Tip: // this is a comment",
    "A Fuji não usa '&&': use and.\n"
    "║  Dica: if x > 3 and x < 10 { ... }":
        "Fuji does not use '&&': use and.\n"
        "║  Tip: if x > 3 and x < 10 { ... }",
    "O ° só vale na temperatura, depois de um número: 25 °C (ou 25 C).\n"
    "║  Dica: pra ângulo, use grau: 90 grau":
        "The ° only works for temperature, after a number: 25 °C (or 25 C).\n"
        "║  Tip: for an angle, use deg: 90 deg",
    "A Fuji não usa '$'.\n"
    '║  Dica: o nome vai sozinho (preco), e dentro do texto vai entre chaves: "{preco}"':
        "Fuji does not use '$'.\n"
        '║  Tip: the name goes alone (price), and inside a text it goes in braces: "{price}"',
    "A Fuji não usa '√'.\n"
    "║  Dica: import fuji.math  e  fuji.math.sqrt(16)":
        "Fuji does not use '√'.\n"
        "║  Tip: import fuji.math  and  fuji.math.sqrt(16)",
    "A Fuji não usa '÷' pra dividir: use /.\n"
    "║  Dica: 10 / 2":
        "Fuji does not use '÷' to divide: use /.\n"
        "║  Tip: 10 / 2",
    "Na Fuji, menor ou igual é <=": "In Fuji, less than or equal is <=",
    "Na Fuji, maior ou igual é >=": "In Fuji, greater than or equal is >=",
    "Na Fuji, diferente é !=": "In Fuji, not equal is !=",
    "Na unidade, o expoente vem colado como número normal: m/s2, m2.\n"
    "║  Dica: pra elevar um valor, import fuji.math  e  fuji.math.pow(x, 2)":
        "In a unit, the exponent goes together as a normal number: m/s2, m2.\n"
        "║  Tip: to raise a value, import fuji.math  and  fuji.math.pow(x, 2)",
    "Na unidade, o expoente vem colado como número normal: m3.\n"
    "║  Dica: pra elevar um valor, import fuji.math  e  fuji.math.pow(x, 3)":
        "In a unit, the exponent goes together as a normal number: m3.\n"
        "║  Tip: to raise a value, import fuji.math  and  fuji.math.pow(x, 3)",
    "Comentário de bloco não fechado (faltou */)": "Block comment not closed (missing */)",
    "Faltou fechar a chave '}' do valor dentro do texto.\n":
        "The closing brace '}' of a value inside the text is missing.\n",
    "'{{0}}' dentro do texto não é um valor que a Fuji entenda.\n":
        "'{{0}}' inside the text is not a value Fuji understands.\n",
    'Faltou fechar o texto \\" dentro da chave {...}.\n':
        'The text \\" inside the braces {...} was not closed.\n',
    # ── parser ──
    "um nome": "a name",
    "um número": "a number",
    "fim de linha": "end of line",
    "uma unidade": "a unit",
    "o fim da linha": "the end of the line",
    "\n"
    "╔══ ERRO FUJI — Parser ═════════════════════\n"
    "║  {0}\n"
    "║  Linha {1}, Coluna {2}\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Parser ════════════════════\n"
        "║  {0}\n"
        "║  Line {1}, Column {2}\n"
        "╚═══════════════════════════════════════════",
    "O '//' da linha {0} começa um comentário e apagou o resto dela, com o '{1}' junto.\n"
    "║  Dica: divisão inteira na Fuji é div: 7 div 2 dá 3.":
        "The '//' on line {0} starts a comment and erased the rest of it, including the '{1}'.\n"
        "║  Tip: whole division in Fuji is div: 7 div 2 gives 3.",
    "A Fuji não usa '||' pra \"ou\": use or.\n"
    "║  Dica: if x < 3 or x > 10 { ... }":
        "Fuji does not use '||' for \"or\": use or.\n"
        "║  Tip: if x < 3 or x > 10 { ... }",
    "A Fuji não usa o '{0}' antes das aspas.\n"
    '║  Dica: o texto comum já aceita valor entre chaves: "valor: {x}"':
        "Fuji does not use '{0}' before the quotes.\n"
        '║  Tip: normal text already takes values in braces: "value: {x}"',
    "Pra converter, a Fuji usa .em() com a unidade entre aspas.\n"
    '║  Dica: v.em("km/h")':
        "To convert, Fuji uses .to() with the unit in quotes.\n"
        '║  Tip: v.to("km/h")',
    "A Fuji não usa ':' pra abrir um bloco: use chaves { }.\n"
    "║  Dica: if x > 3 { print(x) }":
        "Fuji does not use ':' to open a block: use braces { }.\n"
        "║  Tip: if x > 3 { print(x) }",
    "A Fuji não usa '..' no for: use range.\n"
    "║  Dica: for i in range(1, 4) { ... } passa por 1, 2 e 3 (o último fica de fora)":
        "Fuji does not use '..' in for: use range.\n"
        "║  Tip: for i in range(1, 4) { ... } goes through 1, 2 and 3 (the last one is left out)",
    "A Fuji não monta lista com for dentro de [ ].\n"
    "║  Dica: use map: [1, 2, 3].map(|x| x * 2)":
        "Fuji does not build a list with for inside [ ].\n"
        "║  Tip: use map: [1, 2, 3].map(|x| x * 2)",
    "No match, a seta é '->'.\n"
    '║  Dica: match x { 1 -> print("um")  _ -> print("outro") }  (um caso por linha)':
        "In match, the arrow is '->'.\n"
        '║  Tip: match x { 1 -> print("one")  _ -> print("other") }  (one case per line)',
    "Decorator '@' deve ser seguido de uma declaração 'fn'.":
        "The decorator '@' must be followed by a 'fn' declaration.",
    "Não esperava {0} aqui: isso não começa um valor.\n"
    "║  Dica: confira se não sobrou ou faltou algo antes, na mesma linha.":
        "Did not expect {0} here: this does not start a value.\n"
        "║  Tip: check if something is missing or left over before it, on the same line.",
    "║  Dica: verifique se não faltou um '{0}' antes desta linha.":
        "║  Tip: check if a '{0}' is missing before this line.",
    "║  Dica: aqui a Fuji esperava {0}.": "║  Tip: here Fuji expected {0}.",
    "║  Dica: faltou uma vírgula entre os itens? Ex.: [1, 2] ou f(a, b).":
        "║  Tip: is there a comma missing between the items? E.g. [1, 2] or f(a, b).",
    "\n"
    "║  Se '{0}' era unidade: ela só cola num número escrito no código, como 2 {1}. Pra uma "
    "variável x, use x * 1 {2}.":
        "\n"
        "║  If '{0}' was a unit: it only goes with a number written in the code, like 2 {1}. For "
        "a variable x, use x * 1 {2}.",
    "Nome não pode começar com número ('{0}...').\n"
    "║  Dica: ponha o número no fim: x2":
        "A name can't start with a number ('{0}...').\n"
        "║  Tip: put the number at the end: x2",
    "'{0}' é uma palavra da própria Fuji e não pode ser nome.\n"
    "║  Dica: escolha outro, ex.: {1}_1":
        "'{0}' is a word of Fuji itself and can't be a name.\n"
        "║  Tip: pick another one, e.g. {1}_1",
    "Nome não pode ter '-'.\n"
    "║  Dica: use _ no lugar: let {0}_{1} = ...":
        "A name can't have '-'.\n"
        "║  Tip: use _ instead: let {0}_{1} = ...",
    "Faltou o valor de '{0}'.\n"
    "║  Dica: toda variável nasce com um valor: let {1} = 0":
        "The value of '{0}' is missing.\n"
        "║  Tip: every variable is born with a value: let {1} = 0",
    "Sobrou {0} no fim da linha, e sozinho ele não faz nada.\n"
    "║  Dica: falta um operador (+, -, *, /) ou uma vírgula antes dele?":
        "There is an extra {0} at the end of the line, and alone it does nothing.\n"
        "║  Tip: is an operator (+, -, *, /) or a comma missing before it?",
    "Na condição do '{0}' tem um '=' só, que guarda um valor.\n"
    "║  Para comparar, use dois: '=='. Exemplo: {1} x == 2 { ... }":
        "The condition of '{0}' has a single '=', which stores a value.\n"
        "║  To compare, use two: '=='. Example: {1} x == 2 { ... }",
    "Falta dar um nome para o arquivo importado.\n"
    '║  Exemplo: import "{0}" as pecas':
        "Give a name to the imported file.\n"
        '║  Example: import "{0}" as parts',
    "A Fuji não tem '{0}{1}'.\n"
    "║  Dica: escreva a conta inteira: x = x {2} 1":
        "Fuji does not have '{0}{1}'.\n"
        "║  Tip: write the whole thing: x = x {2} 1",
    "A Fuji não tem '**'. Pra potência use fuji.math.pow(base, expoente).\n"
    "║  Exemplo: import fuji.math  e depois  fuji.math.pow(2, 3)  // 8":
        "Fuji does not have '**'. For powers use fuji.math.pow(base, exponent).\n"
        "║  Example: import fuji.math  and then  fuji.math.pow(2, 3)  // 8",
    "A Fuji não tem '{0}='.\n"
    "║  Dica: escreva a conta inteira: x = x {1} 2":
        "Fuji does not have '{0}='.\n"
        "║  Tip: write the whole thing: x = x {1} 2",
    "A Fuji não usa '=>'.\n"
    "║  Dica: função curta é |x| x * 2. No match, a seta é '->'.":
        "Fuji does not use '=>'.\n"
        "║  Tip: a short function is |x| x * 2. In match, the arrow is '->'.",
    "Função sem nome, dentro de uma conta, se escreve com | |.\n"
    "║  Dica: let dobro = |x| x * 2":
        "A function without a name, inside an expression, is written with | |.\n"
        "║  Tip: let double = |x| x * 2",
    "Na Fuji, '{0}' é um comando: não devolve valor pra guardar ou mostrar.\n"
    "║  Dica: crie a variável antes e mude dentro do {1}:\n"
    "║        let r = 0   e, na linha de baixo,   if x > 3 { r = 1 }":
        "In Fuji, '{0}' is a command: it gives no value to store or show.\n"
        "║  Tip: create the variable first and change it inside the {1}:\n"
        "║        let r = 0   and, on the next line,   if x > 3 { r = 1 }",
    "A Fuji não usa ';': cada comando vai na sua própria linha.\n"
    "║  Dica: apague o ';'. Se tinha outro comando depois dele, passe esse\n"
    "║  comando para a linha de baixo.":
        "Fuji does not use ';': each command goes on its own line.\n"
        "║  Tip: delete the ';'. If there was another command after it, move that\n"
        "║  command to the next line.",
    "Número com vírgula: na Fuji o decimal é com ponto.\n"
    "║  Dica: escreva {0}.{1} em vez de {2},{3}":
        "Number with a comma: in Fuji decimals use a dot.\n"
        "║  Tip: write {0}.{1} instead of {2},{3}",
    "O nome '{0}' aparece duas vezes no mesmo for.\n"
    "║  Dica: cada parte precisa de um nome diferente: for chave, valor in d.\n"
    "║        Se não vai usar uma das partes, chame de _ (for _, valor in d).":
        "The name '{0}' shows up twice in the same for.\n"
        "║  Tip: each part needs a different name: for key, value in d.\n"
        "║        If you will not use one of them, call it _ (for _, value in d).",
    "'{0}' depois do número {1} não é uma unidade que a Fuji conhece.\n"
    "║  Unidades: {2}\n"
    "║  Se era uma conta, falta o operador: {3} * {4}":
        "'{0}' after the number {1} is not a unit Fuji knows.\n"
        "║  Units: {2}\n"
        "║  If it was math, the operator is missing: {3} * {4}",
    "Dentro de dicionário literal, esperava ':' após a chave.\n"
    "║  Dica: use a sintaxe { chave: valor } para dicionários.":
        "Inside a dictionary, a ':' was expected after the key.\n"
        "║  Tip: write { key: value } for dictionaries.",
    "'{0}' com maiúscula não existe: na Fuji é '{1}'.":
        "'{0}' in upper case does not exist: in Fuji it is '{1}'.",
    "Dica: todas as palavras da Fuji são minúsculas.": "Tip: all Fuji words are lowercase.",
    "Não entendi '{0}' seguido de {1}.": "Did not understand '{0}' followed by {1}.",
    "Dica: se é uma conta, falta o operador (+, -, *, /). Se é uma função, use parênteses: "
    "{0}(...)":
        "Tip: if it is math, the operator is missing (+, -, *, /). If it is a function, use "
        "parentheses: {0}(...)",
    "Dentro de 'type ... extends' são permitidos apenas 'let' e 'fn'.\n"
    "║  Encontrado: '{0}'.":
        "Inside 'type ... extends' only 'let' and 'fn' are allowed.\n"
        "║  Found: '{0}'.",
    "Unidade composta vai sem espaço: {0} {1}\n"
    "║  Com espaço, '{2} / {3}' vira divisão pela variável '{4}'.\n"
    "║  Se era mesmo essa divisão, use parênteses: ({5} {6}) / {7}":
        "A compound unit goes without spaces: {0} {1}\n"
        "║  With spaces, '{2} / {3}' becomes a division by the variable '{4}'.\n"
        "║  If you really meant that division, use parentheses: ({5} {6}) / {7}",
    "'{{0}}' dentro do texto não é um valor.\n"
    "║  Dica: dentro do texto, {nome} mostra o valor de nome (uma variável ou conta).\n"
    '║        Pra escrever a chave mesmo, use {{ e }}: "{{{1}}}"':
        "'{{0}}' inside the text is not a value.\n"
        "║  Tip: inside a text, {name} shows the value of name (a variable or some math).\n"
        '║        To write the brace itself, use {{ and }}: "{{{1}}}"',
    'pra {0} casa{1} {2}, arredonde com fuji.math.round: "{fuji.math.round({3}, {4})}"':
        'for {0} decimal place{1}, round with fuji.math.round: "{fuji.math.round({3}, {4})}"',
    'escreva só o valor: "{{0}}". Pra casas decimais, arredonde com fuji.math.round: '
    '"{fuji.math.round({1}, 2)}"':
        'write only the value: "{{0}}". For decimal places, round with fuji.math.round: '
        '"{fuji.math.round({1}, 2)}"',
    "'{{0}}': a Fuji não tem formato depois de ':' dentro do texto.\n"
    "║  Dica: {1}\n"
    "║        (o fuji.math.round precisa de import fuji.math no começo do arquivo).":
        "'{{0}}': Fuji has no format after ':' inside a text.\n"
        "║  Tip: {1}\n"
        "║        (fuji.math.round needs import fuji.math at the top of the file).",
    "Esperava {0}, mas encontrei {1}.\n": "Expected {0}, but found {1}.\n",
    "decimais": "decimals",
    "decimal": "decimal",
    # ── controle ──
    "\n"
    "╔══ ERRO FUJI — Controle ═══════════════════\n"
    "{0}\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Control ═══════════════════\n"
        "{0}\n"
        "╚═══════════════════════════════════════════",
    "'{0}' precisa ser um número, mas veio '{1}'.": "'{0}' must be a number, but got '{1}'.",
    "O dt precisa ser maior que zero (veio {0}).": "dt must be greater than zero (got {0}).",
    "Dica: dt é o tempo que passou desde o último passo.": "Tip: dt is the time since the last step.",
    "O mínimo ({0}) precisa ser menor ou igual ao máximo ({1}).":
        "The minimum ({0}) must be less than or equal to the maximum ({1}).",
    "x0 e x1 não podem ser iguais (a reta ficaria em pé).":
        "x0 and x1 can't be equal (the line would be vertical).",
    "O alvo e o valor medido precisam ser os dois medidas, ou os dois números.":
        "The target and the measured value must both be measurements, or both be numbers.",
    "Dica: crie os dois com fuji.unidades.medida(...).": "Tip: create both with fuji.units.measure(...).",
    "O dt do PID precisa ser tempo, mas veio {0}.": "The dt of the PID must be a time, but got {0}.",
    "O mínimo ({0}) precisa ser menor que o máximo ({1}).":
        "The minimum ({0}) must be less than the maximum ({1}).",
    "limitar recebe três números, ou três medidas do mesmo tipo.":
        "clamp takes three numbers, or three measurements of the same kind.",
    "limitar recebeu medidas de tipos diferentes: {0}, {1} e {2}.":
        "clamp got measurements of different kinds: {0}, {1} and {2}.",
    "Dica: o valor e os dois limites precisam ser do mesmo tipo.":
        "Tip: the value and both limits must be of the same kind.",
    "alvo": "target",
    "medido": "measured",
    "minimo": "minimum",
    "maximo": "maximum",
    'Exemplo: fuji.unidades.medida(100, "ms")': 'Example: fuji.units.measure(100, "ms")',
    'Exemplo: fuji.controle.limitar(v, medida(0, "km/h"), medida(120, "km/h"))':
        "Example: fuji.control.clamp(v, 0 km/h, 120 km/h)",
    # ── criptografia ──
    "um valor do tipo {0}": "a value of type {0}",
    'cripto.cifrar_com_senha(par.privada, "uma senha comprida")':
        'crypto.encrypt_with_password(pair.private, "a long password")',
    "\n"
    "╔══ ERRO FUJI — Criptografia ═══════════════\n"
    "{0}\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Crypto ════════════════════\n"
        "{0}\n"
        "╚═══════════════════════════════════════════",
    "'{0}' precisa ser texto, mas veio {1}.": "'{0}' must be a text, but got {1}.",
    "o número {0}": "the number {0}",
    'cripto.hash("abc")  // para número: cripto.hash(str(42))':
        'crypto.hash("abc")  // for a number: crypto.hash(str(42))',
    'cripto.normalizar("José")': 'crypto.normalize("José")',
    'cripto.cifrar("senha do wi-fi", chave)': 'crypto.encrypt("wifi password", key)',
    "Isso não é um texto de cripto.cifrar (falta o começo 'aesgcm$', ou foi cortado no meio).":
        "This is not a text from crypto.encrypt (the start 'aesgcm$' is missing, or it was cut "
        "in the middle).",
    "Isso não é um texto de cripto.cifrar_com_senha (falta o começo 'scrypt$', ou foi "
    "cortado no meio).":
        "This is not a text from crypto.encrypt_with_password (the start 'scrypt$' is missing, "
        "or it was cut in the middle).",
    "chave pública": "public key",
    "A chave tem só {0} caracteres: é fácil de adivinhar.":
        "The key has only {0} characters: it is easy to guess.",
    "Use pelo menos {0}. O melhor é cripto.gerar_chave().":
        "Use at least {0}. The best is crypto.generate_key().",
    "{0} é uma pasta, não um arquivo.": "{0} is a folder, not a file.",
    "O hash é de um arquivo só. Para uma pasta, faça o hash de cada arquivo.":
        "A hash is for one file. For a folder, hash each file.",
    "Arquivo não encontrado: {0}": "File not found: {0}",
    "Confira o caminho. Caminho relativo começa na pasta onde você rodou o fuji.":
        "Check the path. A relative path starts in the folder where you ran fuji.",
    "O tamanho do token vai de 8 a 64 bytes, mas veio {0}.":
        "The token size goes from 8 to 64 bytes, but got {0}.",
    "Senha vazia não dá pra guardar.": "An empty password can't be stored.",
    "Esse texto não foi gerado por cripto.guardar_senha (ou foi alterado).":
        "This text did not come from crypto.hash_password (or it was changed).",
    "Guarde o resultado de guardar_senha e passe ele aqui inteiro.":
        "Store the result of hash_password and pass it here in full.",
    "O texto guardado pede {0} iterações, fora do aceitável (de 1 a {1}).":
        "The stored text asks for {0} iterations, outside what is acceptable (1 to {1}).",
    "Ou ele foi alterado, ou não veio de cripto.guardar_senha.":
        "Either it was changed, or it did not come from crypto.hash_password.",
    "raiz_merkle recebe uma lista com pelo menos um texto.":
        "merkle_root takes a list with at least one text.",
    'Exemplo: cripto.raiz_merkle(["a", "b", "c"])': 'Example: crypto.merkle_root(["a", "b", "c"])',
    "prova_merkle recebe uma lista com pelo menos um texto.":
        "merkle_proof takes a list with at least one text.",
    "O índice precisa ser um número inteiro, mas veio {0}.":
        "The index must be a whole number, but got {0}.",
    "Exemplo: {0}  // o primeiro item é o 0": "Example: {0}  // the first item is 0",
    "O índice {0} está fora da lista, que tem {1} itens.":
        "The index {0} is outside the list, which has {1} items.",
    "Vai de 0 a {0}.": "It goes from 0 to {0}.",
    "A prova precisa ser uma lista, mas veio {0}.": "The proof must be a list, but got {0}.",
    "Use a lista que saiu de cripto.prova_merkle(itens, indice).":
        "Use the list that came from crypto.merkle_proof(items, index).",
    "A {0} precisa ter 64 caracteres hexadecimais (0-9 e a-f),":
        "The {0} must have 64 hexadecimal characters (0-9 and a-f),",
    "O certo é usar a que sai de {0}.": "Use the one that comes from {0}.",
    "A senha tem só {0} caracteres: é fácil de adivinhar.":
        "The password has only {0} characters: it is easy to guess.",
    "Use pelo menos {0}. Uma frase inteira é melhor ainda.":
        "Use at least {0}. A whole sentence is even better.",
    "O texto pede um custo de scrypt fora do aceitável: ou foi alterado, ou não veio de "
    "cripto.cifrar_com_senha.":
        "The text asks for a scrypt cost outside what is acceptable: either it was changed, or "
        "it did not come from crypto.encrypt_with_password.",
    "Ele existia agora há pouco: confira se outro programa não o apagou ou moveu.":
        "It existed a moment ago: check if another program deleted or moved it.",
    "Sem permissão para ler {0}.": "No permission to read {0}.",
    "O arquivo existe, mas o sistema não deixa este programa ler. Confira as permissões ou "
    "se outro programa está com ele aberto.":
        "The file exists, but the system does not let this program read it. Check the "
        "permissions or if another program has it open.",
    "O sistema não deixou ler {0}.": "The system did not allow reading {0}.",
    "Confira se o arquivo não está num disco, pendrive ou pasta de rede que caiu.":
        "Check if the file is on a disk, USB drive or network folder that went away.",
    "Pra cifrar e assinar com par de chaves, a Fuji usa a biblioteca":
        "To encrypt and to sign with a key pair, Fuji uses the audited",
    "auditada 'cryptography', que não está instalada neste Python.":
        "library 'cryptography', which is not installed in this Python.",
    "Instale com:  python -m pip install cryptography":
        "Install it with:  python -m pip install cryptography",
    "(hash, assinar com chave, senha e Merkle funcionam sem ela)":
        "(hash, signing with a key, passwords and Merkle work without it)",
    "mas veio um texto de {0} caracteres": "but got a text with {0} characters",
    "Não deu pra decifrar: a chave está errada ou alguém mexeu no texto cifrado.":
        "Could not decrypt: the key is wrong or someone changed the encrypted text.",
    "Não deu pra decifrar: a senha está errada ou alguém mexeu no texto cifrado.":
        "Could not decrypt: the password is wrong or someone changed the encrypted text.",
    "Essa chave pública tem o tamanho certo, mas não é uma chave Ed25519 válida.":
        "This public key has the right size, but it is not a valid Ed25519 key.",
    "Use o .publica que saiu de cripto.gerar_par().":
        "Use the .public that came from crypto.generate_pair().",
    "Este fuji.exe foi montado sem a biblioteca 'cryptography',":
        "This fuji.exe was built without the 'cryptography' library,",
    "que a Fuji usa pra cifrar e pra assinar com par de chaves.":
        "which Fuji uses to encrypt and to sign with a key pair.",
    "Baixe a versão mais nova em https://github.com/NovaDev27/fuji/releases":
        "Get the newest version at https://github.com/NovaDev27/fuji/releases",
    " com algum caractere que não é hexadecimal.": " with a character that is not hexadecimal.",
    'cripto.raiz_merkle(["a", "b"])': 'crypto.merkle_root(["a", "b"])',
    "mensagem": "message",
    "chave": "key",
    "assinatura": "signature",
    "texto": "text",
    "caminho": "path",
    "senha": "password",
    "guardada": "stored",
    "item": "item",
    "raiz": "root",
    "cifrado": "encrypted",
    "chave privada": "private key",
    "cripto.prova_merkle(lista, 0)": "crypto.merkle_proof(list, 0)",
    "cripto.conferir_prova_merkle(item, prova, raiz)": "crypto.check_merkle_proof(item, proof, root)",
    "cripto.decifrar_com_senha(cifrado, senha)": "crypto.decrypt_with_password(encrypted, password)",
    "cripto.conferir_com_publica(mensagem, assinatura, par.publica)":
        "crypto.check_with_public(message, signature, pair.public)",
    "cripto.assinar(mensagem, cripto.gerar_chave())": "crypto.sign(message, crypto.generate_key())",
    'cripto.hash_arquivo("firmware.bin")': 'crypto.hash_file("firmware.bin")',
    "cripto.iguais(hash_recebido, hash_esperado)": "crypto.equal(received_hash, expected_hash)",
    'cripto.assinar("frente", chave)': 'crypto.sign("forward", key)',
    "cripto.conferir_assinatura(mensagem, assinatura, chave)":
        "crypto.check_signature(message, signature, key)",
    'cripto.guardar_senha("minha senha")': 'crypto.hash_password("my password")',
    "cripto.conferir_senha(senha_digitada, guardada)": "crypto.check_password(typed_password, stored)",
    "cripto.cifrar(texto, cripto.gerar_chave())": "crypto.encrypt(text, crypto.generate_key())",
    "cripto.gerar_chave()": "crypto.generate_key()",
    "cripto.decifrar(cifrado, chave)": "crypto.decrypt(encrypted, key)",
    "ParDeChaves(publica={0}, privada=escondida)": "KeyPair(public={0}, private=hidden)",
    "cripto.assinar_com_privada(mensagem, par.privada)":
        "crypto.sign_with_private(message, pair.private)",
    "cripto.gerar_par() (o .privada)": "crypto.generate_pair() (the .private)",
    "cripto.gerar_par() (o .publica)": "crypto.generate_pair() (the .public)",
    "Exemplo: cripto.token(16)  // 32 caracteres": "Example: crypto.token(16)  // 32 characters",
    # ── db ──
    "sqlite_pool_acquire: pool nao encontrado": "sqlite_pool_acquire: pool not found",
    "sqlite_pool_release: pool nao encontrado": "sqlite_pool_release: pool not found",
    "sqlite_pool_close: pool nao encontrado": "sqlite_pool_close: pool not found",
    # ── financeiro ──
    "ao mês": "per month",
    "ao dia útil": "per business day",
    'fin.cdi(valor, fin.taxa(14.9, "ano"), 100, 21)': 'fin.cdi(value, fin.rate(14.9, "year"), 100, 21)',
    'fin.cet(liquido, "2027-01-10", [{"data": "2027-02-10", "valor": fin.reais("550,00")}])':
        'fin.total_cost(received, "2027-01-10", [{"date": "2027-02-10", "value": '
        'fin.reais("550.00")}])',
    "fin.atraso(valor, 2, 1, 15)   // 2% de multa, 1% ao mês, 15 dias":
        "fin.late_fee(value, 2, 1, 15)   // 2% fine, 1% per month, 15 days",
    "agua e esgoto": "water and sewage",
    "energia e gas": "power and gas",
    "multa de transito": "traffic fine",
    "\n"
    "╔══ ERRO FUJI — Financeiro ═════════════════\n"
    "{0}\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Finance ═══════════════════\n"
        "{0}\n"
        "╚═══════════════════════════════════════════",
    "valor.repartir([70, 20, 10])": "value.allocate([70, 20, 10])",
    "O número de períodos": "The number of periods",
    "fin.juros_simples(valor, taxa, 3)": "fin.simple_interest(value, rate, 3)",
    "fin.juros_compostos(valor, taxa, 12)": "fin.compound_interest(value, rate, 12)",
    "A porcentagem do CDI": "The percentage of the CDI",
    "O número de dias úteis": "The number of business days",
    "O número de parcelas": "The number of installments",
    'fin.price(valor, fin.taxa(2, "mes"), 12)': 'fin.price(value, fin.rate(2, "month"), 12)',
    'fin.sac(valor, fin.taxa(1, "mes"), 12)': 'fin.sac(value, fin.rate(1, "month"), 12)',
    "A multa em %": "The fine in %",
    "O juro ao mês em %": "The monthly interest in %",
    "O número de dias": "The number of days",
    "não é CPF, CNPJ, e-mail, celular com +55 nem chave aleatória":
        "not a CPF, CNPJ, email, mobile number with +55 or random key",
    "{0} não é uma data.": "{0} is not a date.",
    'Escreva ano-mês-dia, ex.: "2027-01-15"': 'Write year-month-day, e.g. "2027-01-15"',
    "Transferência": "Transfer",
    "Razao({0} contas, {1} lançamentos)": "Ledger({0} accounts, {1} entries)",
    "O caminho do livro": "The ledger path",
    "{0} precisa ser um número inteiro a partir de {1}, mas veio {2}.":
        "{0} must be a whole number starting at {1}, but got {2}.",
    "{0} precisa ser um número, mas veio {1}.": "{0} must be a number, but got {1}.",
    "Não conheço o arredondamento {0}.": "Unknown rounding {0}.",
    'Use "par" (meio centavo vai pro par, padrão), "cima" (meio centavo sobe) ou "truncar" '
    "(corta).":
        'Use "even" (half a cent goes to the even one, default), "up" (half a cent goes up) or '
        '"truncate" (cuts).',
    "Dinheiro não muda depois de criado (tentou mudar '{0}').":
        "Money does not change after it is created (tried to change '{0}').",
    "Dica: faça a conta e guarde num nome novo.": "Tip: do the math and store it in a new name.",
    "Não dá pra dividir dinheiro ({0}) por {1}.": "Can't divide money ({0}) by {1}.",
    "Dica: valor.dividir(3) reparte em 3; valor.vezes(0.5) multiplica e arredonda.":
        "Tip: value.split(3) splits it in 3; value.times(0.5) multiplies and rounds.",
    "'%' e 'div' não existem pra dinheiro.": "'%' and 'div' do not exist for money.",
    "Dica: valor.dividir(3) reparte sem perder centavo.":
        "Tip: value.split(3) splits it without losing a cent.",
    "Não dá pra dividir {0} por dinheiro ({1}).": "Can't divide {0} by money ({1}).",
    "O número de vezes()": "The number in times()",
    "O número de partes": "The number of parts",
    "A cotação": "The exchange rate",
    'valor.converter("BRL", 5.43)': 'value.convert("BRL", 5.43)',
    "Não conheço a moeda {0}.": "Unknown currency {0}.",
    "esperava texto ou número, mas veio {0}": "expected a text or a number, but got {0}",
    "{0} não tem centavos": "{0} has no cents",
    "centavos() recebe um número inteiro, mas veio {0}.": "cents() takes a whole number, but got {0}.",
    "somar() recebe uma lista com pelo menos um valor.": "total() takes a list with at least one value.",
    "Dica: lista vazia não diz a moeda; use fin.reais(0) nesse caso.":
        "Tip: an empty list does not say the currency; use fin.reais(0) in that case.",
    'Dica: fin.reais("100,00")': 'Tip: fin.reais("100.00")',
    "{0} precisa de um valor maior que zero, mas veio {1}.":
        "{0} needs a value greater than zero, but got {1}.",
    "Não conheço o período {0}.": "Unknown period {0}.",
    'Use "mes", "ano" ou "dia util".': 'Use "month", "year" or "business day".',
    "Não dá pra fazer conta direto com a taxa {0}.": "Can't do math directly with the rate {0}.",
    "Dica: use fin.juros_compostos(valor, taxa, periodos), ou taxa.valor se quer só o número.":
        "Tip: use fin.compound_interest(value, rate, periods), or rate.value if you only want "
        "the number.",
    "A taxa precisa ser maior que -100%, mas veio {0}.":
        "The rate must be greater than -100%, but got {0}.",
    "{0} recebe uma taxa com período, mas veio {1}.": "{0} takes a rate with a period, but got {1}.",
    'Dica: fin.taxa(2, "mes") é 2% ao mês.': 'Tip: fin.rate(2, "month") is 2% per month.',
    "{0} precisa de taxa {1}, mas veio {2}.": "{0} needs a rate {1}, but got {2}.",
    'Dica: taxa.em("{0}") dá a taxa equivalente.': 'Tip: rate.to("{0}") gives the equivalent rate.',
    "A taxa do empréstimo não pode ser negativa.": "The loan rate can't be negative.",
    "cet() recebe a lista de pagamentos.": "total_cost() takes the list of payments.",
    "Os pagamentos somam menos do que a pessoa recebeu: não há custo pra calcular.":
        "The payments add up to less than the person received: there is no cost to calculate.",
    "Multa e juros não podem ser negativos.": "The fine and the interest can't be negative.",
    "o CPF precisa vir como texto: número perde o zero da frente":
        "the CPF must come as text: a number loses the leading zero",
    "o CPF tem 11 números": "a CPF has 11 digits",
    "os dígitos do CPF não conferem": "the check digits of the CPF do not match",
    "o CNPJ precisa vir como texto: número perde o zero da frente":
        "the CNPJ must come as text: a number loses the leading zero",
    "o CNPJ tem 12 letras ou números e mais 2 números no fim":
        "a CNPJ has 12 letters or digits plus 2 digits at the end",
    "os dígitos do CNPJ não conferem": "the check digits of the CNPJ do not match",
    "a chave Pix precisa vir como texto": "the Pix key must come as text",
    "o e-mail da chave Pix não está certo": "the email of the Pix key is not right",
    "o celular da chave Pix é +55, DDD e 9 números (ex.: +5543999998888)":
        "a mobile Pix key is +55, area code and 9 digits (e.g. +5543999998888)",
    "falta o nome de quem recebe": "the name of who receives is missing",
    "falta a cidade de quem recebe": "the city of who receives is missing",
    "o identificador do Pix tem de 1 a 25 letras e números, sem espaço nem acento":
        "the Pix id has 1 to 25 letters and digits, with no spaces or accents",
    "o Pix copia e cola precisa vir como texto": "the Pix code must come as text",
    "isso não é um Pix copia e cola": "this is not a Pix code",
    "o código de conferência não bate: o Pix foi cortado ou alterado":
        "the check code does not match: the Pix code was cut or changed",
    "os campos do código não fecham": "the fields of the code do not add up",
    "o código não é de Pix": "the code is not a Pix one",
    "o código não está em reais": "the code is not in reais",
    "o boleto precisa vir como texto": "the boleto must come as text",
    "o boleto tem 47 números (banco), 48 (conta de consumo) ou 44 (código de barras)":
        "a boleto has 47 digits (bank), 48 (utility bill) or 44 (barcode)",
    "o dígito geral do boleto não confere": "the general digit of the boleto does not match",
    "o boleto não está em reais": "the boleto is not in reais",
    "não é uma conta de consumo: o começo do código não é o esperado":
        "not a utility bill: the start of the code is not the expected one",
    "o dígito geral da conta não confere": "the general digit of the bill does not match",
    "Confraternização Universal": "New Year's Day",
    "Paixão de Cristo": "Good Friday",
    "Dia do Trabalho": "Labor Day",
    "Independência": "Independence Day",
    "Proclamação da República": "Republic Day",
    "Consciência Negra": "Black Awareness Day",
    "O número de dias precisa ser inteiro, mas veio {0}.":
        "The number of days must be whole, but got {0}.",
    "A primeira data ({0}) vem depois da segunda ({1}).":
        "The first date ({0}) comes after the second ({1}).",
    "O nome da conta": "The account name",
    "O id do lançamento": "The entry id",
    "A descrição": "The description",
    "O id do estorno": "The reversal id",
    "Não dá pra {0} dinheiro ({1}) com {2}.": "Can't {0} money ({1}) and {2}.",
    'Dica: transforme em dinheiro antes, ex.: fin.reais("10,00").':
        'Tip: turn it into money first, e.g. fin.reais("10.00").',
    "Não dá pra {0} {1} com {2}: {3} e {4}.": "Can't {0} {1} and {2}: {3} and {4}.",
    'Dica: converta antes, com a cotação que você escolheu: valor.converter("{0}", cotacao).':
        'Tip: convert it first, with the exchange rate you chose: value.convert("{0}", '
        "exchange_rate).",
    "Não dá pra multiplicar dinheiro por dinheiro ({0} * {1}).":
        "Can't multiply money by money ({0} * {1}).",
    "{0} * {1} pode não dar centavo certo, e a Fuji não arredonda calada.":
        "{0} * {1} may not give an exact cent, and Fuji does not round silently.",
    "Dica: use valor.vezes({0}), que arredonda no centavo, ou valor.porcento(10).":
        "Tip: use value.times({0}), which rounds to the cent, or value.percent(10).",
    "{0} dividido por {1} não dá centavo certo: sobrariam centavos.":
        "{0} divided by {1} does not give an exact cent: cents would be left over.",
    "Dica: valor.dividir({0}) devolve {1} partes que somam o total.":
        "Tip: value.split({0}) returns {1} parts that add up to the total.",
    "repartir() recebe uma lista de pesos.": "allocate() takes a list of weights.",
    "A cotação precisa ser maior que zero.": "The exchange rate must be greater than zero.",
    "As que existem: ": "The ones that exist: ",
    "{0} não é um valor em dinheiro": "{0} is not a money value",
    "{0} tem mais casas do que {1} aceita. Isso costuma ser sobra de conta com número "
    "quebrado":
        "{0} has more decimal places than {1} accepts. That is usually left over from math with "
        "decimals",
    '"{0}" não é um valor em dinheiro (ex.: "1.234,56" ou "1234.56")':
        '"{0}" is not a money value (e.g. "1,234.56" or "1234.56")',
    "Só dá pra comparar taxa com taxa, mas veio {0}.":
        "You can only compare a rate with a rate, but got {0}.",
    "Não dá pra comparar {0} com {1}: os períodos são diferentes.":
        "Can't compare {0} with {1}: the periods are different.",
    'Dica: converta antes, ex.: taxa.em("{0}").': 'Tip: convert it first, e.g. rate.to("{0}").',
    "{0} é pouco pra {1} parcelas: arredondada no centavo, a parcela não paga nem os juros.":
        "{0} is too little for {1} installments: rounded to the cent, the installment does not "
        "even pay the interest.",
    "Dica: use menos parcelas.": "Tip: use fewer installments.",
    'Cada pagamento precisa de "data" e "valor".': 'Each payment needs a "date" and a "value".',
    "O pagamento de {0} não é depois de {1}, o dia em que o dinheiro saiu.":
        "The payment on {0} is not after {1}, the day the money went out.",
    "Pix é em reais, mas o valor veio em {0}": "Pix is in reais, but the value came in {0}",
    "o valor do Pix precisa ser maior que zero": "the Pix value must be greater than zero",
    "o valor não cabe no código do Pix": "the value does not fit in the Pix code",
    "o valor dentro do código não está certo": "the value inside the code is not right",
    "O calendário bancário da Fuji começa em 2001, mas veio {0}.":
        "Fuji's bank calendar starts in 2001, but got {0}.",
    "a conta '{0}' já existe": "the account '{0}' already exists",
    "a conta '{0}' tem tipo ou moeda que não existe":
        "the account '{0}' has a type or currency that does not exist",
    "o lançamento '{0}' já existe": "the entry '{0}' already exists",
    "A conta {0} não existe no livro.": "The account {0} does not exist in the ledger.",
    'Dica: crie antes com livro.conta("caixa", "ativo").':
        'Tip: create it first with ledger.account("cash", "asset").',
    "{0} precisa ser um texto, mas veio {1}.": "{0} must be a text, but got {1}.",
    "Não conheço o tipo de conta {0}.": "Unknown account type {0}.",
    "Saldo de cliente é passivo: é dinheiro que a empresa deve a ele.":
        "A customer balance is a liability: it is money the company owes them.",
    "O terceiro valor de conta() diz se ela pode ficar negativa: true ou false.":
        "The third value of account() says if it can go negative: true or false.",
    "a transferência sai e entra na mesma conta ('{0}')":
        "the transfer leaves and enters the same account ('{0}')",
    "'{0}' é {1} e '{2}' é {3}: entre elas, tirar de uma não é pôr na outra.":
        "'{0}' is {1} and '{2}' is {3}: between them, taking from one is not putting in the "
        "other.",
    "Dica: use livro.lancar(id, descricao, debitos, creditos).":
        "Tip: use ledger.post(id, description, debits, credits).",
    "linha {0}: não é uma linha de livro-razão": "line {0}: it is not a ledger line",
    "linha {0}: não continua a anterior (alguém tirou, pôs ou trocou linha)":
        "line {0}: it does not continue the previous one (someone removed, added or swapped a "
        "line)",
    "linha {0}: o conteúdo foi alterado depois de gravado":
        "line {0}: the content was changed after it was saved",
    "não deu pra ler o arquivo do livro ({0})": "could not read the ledger file ({0})",
    "não deu pra abrir o arquivo do livro ({0})": "could not open the ledger file ({0})",
    "não deu pra consertar o arquivo do livro ({0})": "could not repair the ledger file ({0})",
    "Não dá pra dividir {0} por {1}: é divisão por zero.":
        "Can't divide {0} by {1}: it is a division by zero.",
    "Os pesos não podem ser negativos nem somar zero.":
        "The weights can't be negative or add up to zero.",
    '"{0}" tem dois sentidos: o separador é de milhar ou de centavo? Escreva com os '
    'centavos, ex.: "1.234,00"':
        '"{0}" can be read in two ways: does the separator mark thousands or cents? Write it '
        'with the cents, e.g. "1,234.00"',
    "O custo passou de qualquer taxa razoável. Confira os valores e as datas.":
        "The cost went over any reasonable rate. Check the values and the dates.",
    "o {0} bloco do boleto tem número errado": "the {0} block of the boleto has a wrong digit",
    "o {0}º bloco da conta tem número errado": "block {0} of the bill has a wrong digit",
    "o lançamento '{0}' não existe": "the entry '{0}' does not exist",
    "'{0}' já é um estorno: faça um lançamento novo": "'{0}' is already a reversal: post a new entry",
    "'{0}' já foi estornado por '{1}'": "'{0}' was already reversed by '{1}'",
    "o estorno não é o contrário exato de '{0}'": "the reversal is not the exact opposite of '{0}'",
    "a conta '{0}' não existe no livro": "the account '{0}' does not exist in the ledger",
    "tem partida com valor zero ou que não é dinheiro":
        "there is a posting with value zero or that is not money",
    "débito e crédito não batem: diferença de {0}": "debit and credit do not match: difference of {0}",
    "saldo insuficiente em '{0}': tem {1}, e o lançamento tira {2}":
        "not enough balance in '{0}': it has {1}, and the entry takes {2}",
    "não deu pra gravar no arquivo do livro ({0})": "could not write to the ledger file ({0})",
    "Débitos e créditos são dicionários com pelo menos uma conta.":
        "Debits and credits are dictionaries with at least one account.",
    'Exemplo: livro.lancar("dep-1", "Depósito", {"caixa": v}, {"cliente:ana": v})':
        'Example: ledger.post("dep-1", "Deposit", {"cash": v}, {"customer:ana": v})',
    "O lançamento": "The entry",
    "a conta {0} não existe no livro": "the account {0} does not exist in the ledger",
    "o lançamento '{0}' já existe com outros dados": "the entry '{0}' already exists with other data",
    "o arquivo não é mais o que este livro gravou": "the file is no longer what this ledger wrote",
    "o livro não termina no selo que você guardou": "the ledger does not end in the seal you kept",
    "linha {0}: {1}": "line {0}: {1}",
    "linha {0}: não dá pra ler": "line {0}: can't be read",
    "a última linha foi cortada no meio (queda de energia?). Ela não chegou a valer: abra "
    "com fin.abrir_razao(caminho, true) pra tirar só essa linha":
        "the last line was cut in the middle (power outage?). It never counted: open it with "
        "fin.open_ledger(path, true) to remove only that line",
    "outro programa mexeu no arquivo do livro: abra de novo antes de lançar":
        "another program changed the ledger file: open it again before posting",
    "o valor precisa ser maior que zero, mas veio {0}":
        "the value must be greater than zero, but got {0}",
    "a conta '{0}' é em {1}, mas o valor é {2}": "the account '{0}' is in {1}, but the value is {2}",
    "ao ano": "per year",
    'fin.taxa(1.99, "mes")': 'fin.rate(1.99, "month")',
    "prefeitura": "city hall",
    "telefonia": "phone",
    "orgao publico": "public agency",
    "empresa (CNPJ)": "company (CNPJ)",
    "somar()": "total()",
    "A taxa": "The rate",
    "juros_simples()": "simple_interest()",
    "juros_compostos()": "compound_interest()",
    "cet()": "total_cost()",
    "atraso()": "late_fee()",
    "O ano": "The year",
    "fin.feriados(2027)": "fin.holidays(2027)",
    "valor.vezes(1.05)": "value.times(1.05)",
    "A porcentagem": "The percentage",
    "valor.porcento(2.5)": "value.percent(2.5)",
    "valor.dividir(3)": "value.split(3)",
    'Exemplo: fin.dinheiro("10,50", "BRL")': 'Example: fin.money("10.50", "BRL")',
    "Exemplo: fin.centavos(1050)": "Example: fin.cents(1050)",
    "{0} recebe dinheiro, mas veio {1}.": "{0} takes money, but got {1}.",
    "O pagamento": "The payment",
    "pix_copia_e_cola()": "pix_code()",
    "Carnaval": "Carnival",
    "Tiradentes": "Tiradentes Day",
    "Nossa Senhora Aparecida": "Our Lady of Aparecida",
    "Finados": "All Souls' Day",
    "Natal": "Christmas",
    'Exemplo: fin.somar_dias_uteis("2027-01-15", 2)': 'Example: fin.add_business_days("2027-01-15", 2)',
    "O motivo": "The reason",
    "O peso": "The weight",
    "Os tipos: ativo, passivo, patrimonio, receita, despesa.":
        "The types: asset, liability, equity, income, expense.",
    "primeiro": "first",
    "segundo": "second",
    "terceiro": "third",
    # ── io ──
    "arquivo não encontrado: {0}": "file not found: {0}",
    "{0} é uma pasta, não um arquivo": "{0} is a folder, not a file",
    "sem permissão pra acessar {0}": "no permission to access {0}",
    "read_csv_pandas: pandas nao instalado (pip install pandas)":
        "read_csv_pandas: pandas is not installed (pip install pandas)",
    "{0} não é um arquivo de texto UTF-8": "{0} is not a UTF-8 text file",
    "uma parte do caminho {0} não é pasta": "a part of the path {0} is not a folder",
    "o sistema não deixou usar {0} ({1})": "the system did not allow using {0} ({1})",
    "não deu pra ler/escrever {0}": "could not read/write {0}",
    "erro do sistema": "system error",
    "write_csv: lista vazia": "write_csv: empty list",
    # ── json ──
    "a chave precisa estar entre aspas duplas": "the key must be in double quotes",
    "esperava um valor (texto, número, lista, objeto, true, false ou null)":
        "expected a value (text, number, list, object, true, false or null)",
    "faltou uma vírgula": "a comma is missing",
    "faltou ':' entre a chave e o valor": "a ':' is missing between the key and the value",
    "um texto abriu aspas e não fechou": "a text opened quotes and did not close them",
    "sobrou coisa depois do fim do JSON": "there is something left after the end of the JSON",
    "tem quebra de linha ou tab dentro de um texto": "there is a line break or tab inside a text",
    "número com vírgula": "number with a comma",
    "json.parse: precisa de texto, mas veio {0}": "json.parse: needs a text, but got {0}",
    "json.canonico: {0} não tem forma canônica única (use texto, número inteiro, bool, null, "
    "lista e dicionário)":
        "json.canonical: {0} has no single canonical form (use text, whole number, bool, null, "
        "list and dictionary)",
    "o texto não é um JSON válido": "the text is not valid JSON",
    "json.parse: {0} (linha {1}, coluna {2})": "json.parse: {0} (line {1}, column {2})",
    "json.to_json: {0} não tem como virar JSON (só texto, número, bool, null, lista e "
    "dicionário)":
        "json.to_json: {0} can't become JSON (only text, number, bool, null, list and dictionary)",
    "chave de dicionário que não é texto": "dictionary key that is not a text",
    "valor que não é texto, número, bool, null, lista ou dicionário":
        "value that is not a text, number, bool, null, list or dictionary",
    # ── log ──
    "nivel de log invalido: '{0}'. Use: debug, info, warn, error":
        "invalid log level: '{0}'. Use: debug, info, warn, error",
    # ── math ──
    "\n"
    "╔══ ERRO FUJI — Matemática ═════════════════\n"
    "{0}\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Math ══════════════════════\n"
        "{0}\n"
        "╚═══════════════════════════════════════════",
    "{0}() recebe um número sem unidade, mas veio {1}.":
        "{0}() takes a number without a unit, but got {1}.",
    "Dica: divida pela unidade antes, ex.: {0}(x / (1 {1})).":
        "Tip: divide by the unit first, e.g. {0}(x / (1 {1})).",
    "{0}() recebe um número, mas veio {1}.": "{0}() takes a number, but got {1}.",
    "A raiz quadrada de {0} não existe nos números reais.":
        "The square root of {0} does not exist in the real numbers.",
    "Dica: confira o sinal das contas que vieram antes.":
        "Tip: check the sign of the math that came before.",
    "{0}() só existe para número maior que zero, mas veio {1}.":
        "{0}() only exists for numbers greater than zero, but got {1}.",
    "sum() recebe uma lista.": "sum() takes a list.",
    "{0}() precisa de pelo menos um valor, e a lista está vazia.":
        "{0}() needs at least one value, and the list is empty.",
    "Dica: confira antes com  if len(lista) > 0 { ... }":
        "Tip: check first with  if len(list) > 0 { ... }",
    "exp({0}) ficou grande demais pra Fuji calcular.": "exp({0}) got too big for Fuji to calculate.",
    "sum() só soma números ou medidas, mas na lista tem {0}.":
        "sum() only adds numbers or measurements, but the list has {0}.",
    "Dica: se o texto é um número, converta antes com float(texto).":
        "Tip: if the text is a number, convert it first with float(text).",
    '"{0}" (texto)': '"{0}" (text)',
    "Exemplo: fuji.math.sum([1, 2, 3])": "Example: fuji.math.sum([1, 2, 3])",
    # ── ml ──
    "Modelo nulo: voce passou 'null' como estimador.\n"
    "  Dica: treine o modelo com .fit(X, y) antes de usar.":
        "Null model: you passed 'null' as the estimator.\n"
        "  Tip: train the model with .fit(X, y) before using it.",
    "Dados nulos: X ou y nao podem ser 'null'.\n"
    "  Dica: carregue os dados antes de chamar fit().":
        "Null data: X or y can't be 'null'.\n"
        "  Tip: load the data before calling fit().",
    "Conjunto vazio: X ou y tem 0 amostras.\n"
    "  Dica: verifique se o dataset foi carregado corretamente.":
        "Empty set: X or y has 0 samples.\n"
        "  Tip: check if the dataset was loaded correctly.",
    "Incompatibilidade de dimensoes: X tem {0} amostras, y tem {1}.\n"
    "  Dica: cada linha de X deve corresponder a um rotulo em y.\n"
    "  Exemplo: X.shape = (150, 4)  →  y.shape = (150,)":
        "Sizes do not match: X has {0} samples, y has {1}.\n"
        "  Tip: each row of X must have a label in y.\n"
        "  Example: X.shape = (150, 4)  →  y.shape = (150,)",
    "Dados nulos: '{0}' nao pode ser 'null'.\n"
    "  Dica: preencha valores ausentes com df.fillna() antes de treinar.":
        "Null data: '{0}' can't be 'null'.\n"
        "  Tip: fill missing values with df.fillna() before training.",
    "Scaler nulo: voce passou 'null' como scaler.\n"
    "  Dica: crie o scaler com 'let scaler = StandardScaler()' antes de usar.":
        "Null scaler: you passed 'null' as the scaler.\n"
        "  Tip: create the scaler with 'let scaler = StandardScaler()' before using it.",
    "Numero de clusters (k) deve ser um inteiro.\n"
    "  Dica: use 'KMeans(n_clusters = 3)'.":
        "The number of clusters (k) must be a whole number.\n"
        "  Tip: use 'KMeans(n_clusters = 3)'.",
    "k = {0} invalido: o numero de clusters deve ser >= 2.\n"
    "  Dica: com k=1 nao ha agrupamento — todos os pontos pertencem ao mesmo grupo.":
        "k = {0} is not valid: the number of clusters must be >= 2.\n"
        "  Tip: with k=1 there is no grouping: all points belong to the same group.",
    "Numero de amostras deve ser um inteiro.": "The number of samples must be a whole number.",
    "k = {0} mas ha apenas {1} amostras.\n"
    "  Dica: o numero de clusters (k) nao pode exceder o numero de amostras.\n"
    "  Causa: KMeans precisa de pelo menos 1 amostra por cluster.":
        "k = {0} but there are only {1} samples.\n"
        "  Tip: the number of clusters (k) can't be larger than the number of samples.\n"
        "  Cause: KMeans needs at least 1 sample per cluster.",
    "sklearn nao esta instalado (pip install scikit-learn)":
        "sklearn is not installed (pip install scikit-learn)",
    "Erro ao verificar modelo: {0}\n"
    "  Dica: certifique-se de que o estimador e valido.":
        "Error while checking the model: {0}\n"
        "  Tip: make sure the estimator is valid.",
    "Nao foi possivel obter a dimensao dos dados: {0}\n"
    "  Dica: X e y devem ser arrays ou dataframes com .shape.":
        "Could not get the size of the data: {0}\n"
        "  Tip: X and y must be arrays or dataframes with .shape.",
    "NaN detectado em '{0}': o modelo nao aceita valores ausentes.\n"
    "  Dica: use pandas.DataFrame.fillna() ou sklearn.SimpleImputer.\n"
    "  Exemplo:\n"
    "      let imputer = SimpleImputer(strategy = 'median')\n"
    "      X_limpo = imputer.fit_transform(X)":
        "NaN found in '{0}': the model does not accept missing values.\n"
        "  Tip: use pandas.DataFrame.fillna() or sklearn.SimpleImputer.\n"
        "  Example:\n"
        "      let imputer = SimpleImputer(strategy = 'median')\n"
        "      X_clean = imputer.fit_transform(X)",
    "Infinito detectado em '{0}': substitua por valores finitos.\n"
    "  Dica: use np.nan_to_num(x, posinf=1e10, neginf=-1e10)":
        "Infinity found in '{0}': replace it with finite values.\n"
        "  Tip: use np.nan_to_num(x, posinf=1e10, neginf=-1e10)",
    "numpy nao instalado (pip install numpy)": "numpy is not installed (pip install numpy)",
    "Erro ao verificar NaN em '{0}': {1}": "Error while checking NaN in '{0}': {1}",
    "Divisao por zero na normalizacao: feature(s) {0} tem variancia zero.\n"
    "  Dica: remova features constantes antes de normalizar.\n"
    "  Causa: StandardScaler divide pelo desvio padrao; se variancia = 0, std = 0.\n"
    "  Solucao: verifique se ha colunas com valor unico no dataset.":
        "Division by zero in the scaling: feature(s) {0} have zero variance.\n"
        "  Tip: remove constant features before scaling.\n"
        "  Cause: StandardScaler divides by the standard deviation; if variance = 0, std = 0.\n"
        "  Solution: check if a column of the dataset has a single value.",
    "Erro ao ajustar scaler: {0}\n"
    "  Dica: verifique se os dados sao numericos e nao contem NaN.":
        "Error while fitting the scaler: {0}\n"
        "  Tip: check if the data is numeric and has no NaN.",
    "Modelo nao treinado: voce esta tentando prever sem treinar antes.\n"
    "  Dica: chame modelo.fit(X_treino, y_treino) antes de modelo.predict(X_teste).\n"
    "  Exemplo:\n"
    "      let modelo = KNeighborsClassifier(n_neighbors = 5)\n"
    "      modelo.fit(X_treino, y_treino)     # <-- essencial\n"
    "      let pred = modelo.predict(X_teste) # so entao":
        "Model not trained: you are trying to predict before training.\n"
        "  Tip: call model.fit(X_train, y_train) before model.predict(X_test).\n"
        "  Example:\n"
        "      let model = KNeighborsClassifier(n_neighbors = 5)\n"
        "      model.fit(X_train, y_train)     # <-- essential\n"
        "      let pred = model.predict(X_test) # only then",
    # ── nuvem ──
    "\n"
    "╔══ ERRO FUJI — Nuvem ══════════════════════\n"
    "{0}\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Cloud ═════════════════════\n"
        "{0}\n"
        "╚═══════════════════════════════════════════",
    "Ok/Err não vai dentro da resposta: devolva o Ok ou o Err inteiro, ou só o valor dele.":
        "Ok/Err does not go inside the response: return the whole Ok or Err, or only its value.",
    "O status da resposta é um número de 200 a 599, mas veio {0}.":
        "The response status is a number from 200 to 599, but got {0}.",
    'Exemplo: nuvem.resposta(404, {"erro": "não achei"})':
        'Example: cloud.response(404, {"error": "not found"})',
    "html() recebe o texto da página, mas veio {0}.": "html() takes the text of the page, but got {0}.",
    "{0}: atendendo em http://localhost:{1}  (Ctrl+C para parar)":
        "{0}: running at http://localhost:{1}  (Ctrl+C to stop)",
    "O serviço precisa de um nome em texto, mas veio {0}.":
        "The service needs a name as text, but got {0}.",
    "O endereço é um texto, mas veio {0}.": "The address is a text, but got {0}.",
    "{0}: o endereço precisa começar com https:// (ou http:// neste computador)":
        "{0}: the address must start with https:// (or http:// on this computer)",
    "{0}: a resposta não é um JSON válido": "{0}: the response is not valid JSON",
    "segredo() recebe o nome da variável, mas veio {0}.":
        "secret() takes the name of the variable, but got {0}.",
    "a variável de ambiente {0} não está definida": "the environment variable {0} is not set",
    "Não dá pra mandar {0} como JSON.": "Can't send {0} as JSON.",
    "Vai texto, número, bool, null, lista e dicionário.":
        "Text, number, bool, null, list and dictionary are fine.",
    'Medida vai como número ou texto: v.em("m/s")  ou  str(v)':
        'A measurement goes as a number or text: v.to("m/s")  or  str(v)',
    "o corpo não é um JSON válido": "the body is not valid JSON",
    "o pedido veio sem corpo": "the request came without a body",
    "Método desconhecido: {0}.": "Unknown method: {0}.",
    "Os que existem: {0}": "The ones that exist: {0}",
    "O caminho começa com / e não leva ?, mas veio {0}.":
        "The path starts with / and has no ?, but got {0}.",
    "A rota precisa de uma função, mas veio {0} ({1}).": "The route needs a function, but got {0} ({1}).",
    'Passe só o nome dela, sem parênteses: app.rota("GET", "/", inicio)':
        'Pass only its name, without parentheses: app.route("GET", "/", home)',
    "Os parâmetros de {0} precisam de nome, um diferente do outro.":
        "The parameters of {0} need names, all different from each other.",
    "Sem a chave, o serviço não abre. Defina a variável antes de rodar.":
        "Without the key, the service does not open. Set the variable before running.",
    "Nunca escreva a chave dentro do programa.": "Never write the key inside the program.",
    "A chave em {0} é curta demais: use {1} caracteres ou mais.":
        "The key in {0} is too short: use {1} characters or more.",
    "Dica: fuji.criptografia tem gerar_chave().": "Tip: fuji.crypto has generate_key().",
    "a_cada() recebe um tempo maior que zero, mas veio {0}.":
        "every() takes a time greater than zero, but got {0}.",
    "a_cada() precisa de uma função que não recebe nada.": "every() needs a function that takes nothing.",
    "Use a_cada() antes de abrir o serviço.": "Use every() before opening the service.",
    "falta a chave ou ela não confere": "the key is missing or does not match",
    "O caminho começa com /, mas veio {0}.": "The path starts with /, but got {0}.",
    "A porta é um número de 0 a 65535, mas veio {0}.":
        "The port is a number from 0 to 65535, but got {0}.",
    "O serviço {0} já está aberto na porta {1}.": "The service {0} is already open on port {1}.",
    "A chave é um texto de uma linha só.": "The key is a text with a single line.",
    "{0}: não mando a chave por http://, qualquer um na rede leria. Use https://":
        "{0}: the key is not sent over http://, anyone on the network could read it. Use https://",
    "{0}: não consegui falar com {1} ({2})": "{0}: could not reach {1} ({2})",
    "A função da rota {0} precisa receber só o pedido.":
        "The function of the route {0} must take only the request.",
    "A rota {0} {1} já existe.": "The route {0} {1} already exists.",
    "este caminho não aceita esse método": "this path does not accept that method",
    "caminho não encontrado": "path not found",
    "[{0}] erro em {1} {2}: {3}": "[{0}] error in {1} {2}: {3}",
    "erro interno": "internal error",
    "Não consegui abrir a porta {0}: outro programa está usando, ou ela é reservada.":
        "Could not open port {0}: another program is using it, or it is reserved.",
    "Detalhe técnico: {0}": "Technical detail: {0}",
    "[{0}] erro na conexão: {1}: {2}": "[{0}] connection error: {1}: {2}",
    "{0}: o serviço respondeu {1}": "{0}: the service answered {1}",
    "[{0}] erro na tarefa que se repete: {1}": "[{0}] error in the repeating task: {1}",
    "A variável PORT precisa ser um número, mas veio {0}.":
        "The PORT variable must be a number, but got {0}.",
    "mande o tamanho do corpo (Content-Length)": "send the size of the body (Content-Length)",
    "Content-Length inválido": "invalid Content-Length",
    "o corpo não é texto UTF-8": "the body is not UTF-8 text",
    "Pedido({0} {1})": "Request({0} {1})",
    "Resposta({0}, {1})": "Response({0}, {1})",
    "{0}: parou.": "{0}: stopped.",
    'Servidor("{0}", {1} rota(s), {2})': 'Server("{0}", {1} route(s), {2})',
    "aberto": "open",
    "fechado": "closed",
    'Exemplo: let app = nuvem.servidor("estufa")': 'Example: let app = cloud.server("greenhouse")',
    "nuvem.enviar": "cloud.send",
    "nuvem.buscar": "cloud.fetch",
    "{0}: resposta grande demais": "{0}: response too large",
    'Exemplo: nuvem.segredo("CHAVE_DA_ESTUFA")': 'Example: cloud.secret("GREENHOUSE_KEY")',
    'Exemplo: app.rota("GET", "/sensores/:id", ler)': 'Example: app.route("GET", "/sensors/:id", read)',
    "Exemplo: /robos/:robo/sensores/:sensor": "Example: /robots/:robot/sensors/:sensor",
    "Exemplo: app.a_cada(5 s, trabalhar)": "Example: app.every(5 s, work)",
    "Exemplo: app.abrir(8080)": "Example: app.open(8080)",
    "Exemplo: fn {0}(pedido) { ... }": "Example: fn {0}(request) { ... }",
    "inicio": "home",
    "Escolha outra: app.abrir(8081)": "Pick another one: app.open(8081)",
    "corpo grande demais": "body too large",
    # ── pinos ──
    "saída": "output",
    "\n"
    "╔══ ERRO FUJI — Pinos ══════════════════════\n"
    "{0}\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Pins ══════════════════════\n"
        "{0}\n"
        "╚═══════════════════════════════════════════",
    "'{0}' precisa ser {1}, mas veio {2}.": "'{0}' must be {1}, but got {2}.",
    "Isso precisa rodar num Raspberry Pi: este computador não tem os pinos (GPIO).":
        "This must run on a Raspberry Pi: this computer does not have the pins (GPIO).",
    "Para treinar no PC, chame pinos.simulado() antes de criar o primeiro pino.":
        "To practice on a PC, call pins.simulated() before creating the first pin.",
    "A Fuji finge a placa e você vê tudo com print(pinos.estado()).":
        "Fuji simulates the board and you see everything with print(pins.state()).",
    "O Raspberry Pi recusou o comando no {0}.": "The Raspberry Pi refused the command on {0}.",
    "{0} (nível {1})": "{0} (level {1})",
    "um tempo": "a time",
    "Nenhum pino em uso ainda.": "No pin in use yet.",
    "{0}: nenhum pino em uso.": "{0}: no pin in use.",
    'Escreva só o número do pino: {0}, sem "GPIO".': 'Write only the pin number: {0}, without "GPIO".',
    "O pino é um número inteiro (o número GPIO), mas veio {0}.":
        "The pin is a whole number (the GPIO number), but got {0}.",
    "GPIO{0} não existe no conector do Raspberry Pi: use de 2 a 27.":
        "GPIO{0} does not exist on the Raspberry Pi connector: use 2 to 27.",
    "A Fuji usa o número GPIO (BCM), não a posição no conector.":
        "Fuji uses the GPIO number (BCM), not the position on the connector.",
    "Ex.: o GPIO17 fica na posição física 11.": "E.g. GPIO17 is at physical position 11.",
    "'{0}' é um número de 0 a 1, sem unidade, mas veio {1}.":
        "'{0}' is a number from 0 to 1, without a unit, but got {1}.",
    "'{0}' é um número de 0 a 1, mas veio {1}.": "'{0}' is a number from 0 to 1, but got {1}.",
    "'{0}' vai de 0 a 1, mas veio {1}.": "'{0}' goes from 0 to 1, but got {1}.",
    "0 é nada, 0.5 é metade e 1 é tudo. Para 75%, escreva 0.75.":
        "0 is nothing, 0.5 is half and 1 is everything. For 75%, write 0.75.",
    "'{0}' precisa ser {1}, mas veio {2} ({3}).": "'{0}' must be {1}, but got {2} ({3}).",
    "'{0}' veio como número sem unidade ({1}).": "'{0}' came as a number without a unit ({1}).",
    "Escreva a unidade junto. Exemplo: {0}": "Write the unit with it. Example: {0}",
    "{0} já está em uso por outro programa.": "{0} is already in use by another program.",
    "Feche o outro programa (ou o outro terminal) que mexe nesse pino.":
        "Close the other program (or the other terminal) that uses this pin.",
    "Este Raspberry Pi não aceitou o {0}.": "This Raspberry Pi did not accept {0}.",
    "Confira o número GPIO (BCM) no desenho do conector: pinout.xyz":
        "Check the GPIO number (BCM) on the connector drawing: pinout.xyz",
    "O {0} não faz PWM neste Raspberry Pi.": "{0} has no PWM on this Raspberry Pi.",
    "Tente o GPIO{0}, que têm PWM por hardware.": "Try GPIO{0}, which have hardware PWM.",
    "Sem permissão para mexer nos pinos.": "No permission to use the pins.",
    "Coloque seu usuário no grupo gpio: sudo usermod -a -G gpio $USER":
        "Put your user in the gpio group: sudo usermod -a -G gpio $USER",
    "e saia e entre de novo na sessão.": "then log out and log in again.",
    "ângulo": "angle",
    "um ângulo": "an angle",
    "let m = pinos.motor(23, 24)  // fios IN1 e IN2 do driver":
        "let m = pins.motor(23, 24)  // IN1 and IN2 wires of the driver",
    "ré {0}%": "backward {0}%",
    "pinos.simulado() precisa vir antes de criar o primeiro pino.":
        "pins.simulated() must come before creating the first pin.",
    "Ponha ele no começo do programa.": "Put it at the start of the program.",
    "pinos.{0}() só existe na placa simulada.": "pins.{0}() only exists on the simulated board.",
    "No Raspberry de verdade, aperte o botão com o dedo.":
        "On a real Raspberry, press the button with your finger.",
    "Para treinar no PC, chame pinos.simulado() no começo.":
        "To practice on a PC, call pins.simulated() at the start.",
    "o GPIO{0} é {1}": "GPIO{0} is {1}",
    "o GPIO{0} não foi criado": "GPIO{0} was not created",
    "pinos.{0}({1}) precisa de uma entrada nesse pino, mas {2}.":
        "pins.{0}({1}) needs an input on that pin, but {2}.",
    "Não dá pra pausar um tempo negativo ({0}).": "Can't pause for a negative time ({0}).",
    "Pausa de {0} é longa demais: o máximo é 1 h por vez.":
        "A pause of {0} is too long: the maximum is 1 h at a time.",
    "A Fuji não conseguiu acessar os pinos deste Raspberry Pi.":
        "Fuji could not access the pins of this Raspberry Pi.",
    "Confira se o seu usuário está no grupo gpio:": "Check if your user is in the gpio group:",
    "sudo usermod -a -G gpio $USER  (depois saia e entre de novo)":
        "sudo usermod -a -G gpio $USER  (then log out and log in again)",
    "Instale a biblioteca dos pinos: sudo apt install python3-lgpio":
        "Install the pin library: sudo apt install python3-lgpio",
    "e confira se o seu usuário está no grupo gpio.": "and check if your user is in the gpio group.",
    "O {0} não faz PWM neste Raspberry Pi agora.": "{0} has no PWM on this Raspberry Pi right now.",
    "Ele tem PWM por hardware: confira se o áudio ou outro programa":
        "It has hardware PWM: check if the audio or another program",
    "não está usando o PWM, ou tente o GPIO{0}.": "is using the PWM, or try GPIO{0}.",
    "O {0} é de uma placa antiga: depois de criar esse pino você chamou pinos.simulado() ou "
    "pinos.fechar().":
        "{0} belongs to an old board: after creating this pin you called pins.simulated() or "
        "pins.close().",
    "Crie o pino de novo depois disso.": "Create the pin again after that.",
    "O {0} já foi fechado.": "{0} was already closed.",
    "Crie o pino de novo se precisar dele.": "Create the pin again if you need it.",
    'resistor é "cima" ou "baixo", mas veio {0}.': 'resistor is "up" or "down", but got {0}.',
    '"cima" (padrão): botão entre o pino e o GND.': '"up" (default): button between the pin and GND.',
    '"baixo": botão entre o pino e o 3,3 V.': '"down": button between the pin and 3.3 V.',
    "uma frequência": "a frequency",
    "A frequência do PWM vai de 1 Hz a 10000 Hz, mas veio {0}.":
        "The PWM frequency goes from 1 Hz to 10000 Hz, but got {0}.",
    "LED: 100 Hz (o padrão) já não pisca. Motor: uns 1000 Hz.":
        "LED: 100 Hz (the default) no longer flickers. Motor: about 1000 Hz.",
    "O pulso do servo fica entre 0.3 ms e 3 ms, e o mínimo vem antes do máximo.":
        "The servo pulse is between 0.3 ms and 3 ms, and the minimum comes before the maximum.",
    "O comum é de 0.5 ms a 2.5 ms (o padrão) ou de 1 ms a 2 ms.":
        "The usual is 0.5 ms to 2.5 ms (the default) or 1 ms to 2 ms.",
    "O servo vai de 0 grau a 180 grau, mas veio {0}.":
        "The servo goes from 0 deg to 180 deg, but got {0}.",
    "Este fuji (instalado sem Python) não trouxe o gpiozero dos pinos.":
        "This fuji (installed without Python) does not include gpiozero for the pins.",
    "Só o pacote linux-arm64 leva: use o Raspberry Pi OS de 64 bits":
        "Only the linux-arm64 package has it: use the 64-bit Raspberry Pi OS",
    "e reinstale com o instalador, ou instale a Fuji pelo Python.":
        "and reinstall with the installer, or install Fuji through Python.",
    "Falta o gpiozero, a biblioteca que a Fuji usa pra mexer nos pinos.":
        "gpiozero is missing, the library Fuji uses to control the pins.",
    "(se a Fuji está num ambiente virtual: pip install gpiozero)":
        "(if Fuji is in a virtual environment: pip install gpiozero)",
    "O GPIO{0} já está em uso ({1}).": "GPIO{0} is already in use ({1}).",
    "Use a mesma variável, ou feche o outro antes com .fechar().":
        "Use the same variable, or close the other one first with .close().",
    "pino": "pin",
    "entrada": "input",
    "cima": "up",
    "baixo": "down",
    "let motor = pinos.pwm(18, frequencia = 1000 Hz)": "let motor = pins.pwm(18, frequency = 1000 Hz)",
    "let s = pinos.servo(12, pulso_min = 1 ms, pulso_max = 2 ms)":
        "let s = pins.servo(12, pulse_min = 1 ms, pulse_max = 2 ms)",
    "parado": "stopped",
    "simulado": "simulated",
    "pinos.{0}(27)": "pins.{0}(27)",
    "apertar": "press",
    "soltar": "release",
    "tempo": "time",
    "velocidade": "speed",
    "frequencia": "frequency",
    "pulso_min": "pulse_min",
    "pulso_max": "pulse_max",
    "pinos.pausar(500 ms)": "pins.pause(500 ms)",
    "Placa simulada (Raspberry Pi)": "Simulated board (Raspberry Pi)",
    " ou {0}": " or {0}",
    "let led = pinos.saida(17)": "let led = pins.output(17)",
    "ligado": "on",
    "desligado": "off",
    "let botao = pinos.entrada(27)": "let button = pins.input(27)",
    "motor.definir(0.5)  // metade": "motor.set(0.5)  // half",
    "let s = pinos.servo(12)": "let s = pins.servo(12)",
    "s.mover(90 grau)": "s.move(90 deg)",
    "solto": "released",
    "{0} grau": "{0} deg",
    "m.frente(0.6)": "m.forward(0.6)",
    "m.re(0.6)": "m.backward(0.6)",
    "frente {0}%": "forward {0}%",
    "Crie antes: let botao = pinos.entrada({0})": "Create it first: let button = pins.input({0})",
    "{0} fechado": "{0} closed",
    "Exemplo: s.mover(90 grau)  // meio": "Example: s.move(90 deg)  // middle",
    "No Raspberry Pi OS: sudo apt install python3-gpiozero":
        "On Raspberry Pi OS: sudo apt install python3-gpiozero",
    "O GPIO{0} apareceu duas vezes: cada fio vai num pino diferente.":
        "GPIO{0} showed up twice: each wire goes to a different pin.",
    "apertado": "pressed",
    # ── robo ──
    "um comprimento": "a length",
    "uma velocidade": "a speed",
    "\n"
    "╔══ ERRO FUJI — Robô ═══════════════════════\n"
    "{0}\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Robot ═════════════════════\n"
        "{0}\n"
        "╚═══════════════════════════════════════════",
    "'{0}' precisa ser {1}, mas veio '{2}'.": "'{0}' must be {1}, but got '{2}'.",
    "arena.caixa(1 m, 0.5 m, 40 cm, 40 cm)  // canto de baixo à esquerda, largura, altura":
        "arena.box(1 m, 0.5 m, 40 cm, 40 cm)  // bottom left corner, width, height",
    "Não chegou no alvo em {0} s, {1}": "Did not reach the target in {0} s, {1}",
    "Robo(x={0} m, y={1} m, direção={2} grau)": "Robot(x={0} m, y={1} m, heading={2} deg)",
    "No robô tudo que é físico leva unidade. Exemplo: {0}":
        "In the robot everything physical has a unit. Example: {0}",
    "Bateu em ({0} m, {1} m) aos {2} s, {3}": "Crashed at ({0} m, {1} m) at {2} s, {3}",
    "Chegou no alvo aos {0} s, {1}": "Reached the target at {0} s, {1}",
    "robo.conferir recebe um robô.": "robot.check takes a robot.",
    "A arena não tem alvo, então não tem o que conferir.":
        "The arena has no target, so there is nothing to check.",
    "Crie com arena.alvo(2.5 m, 1.5 m) antes de criar o robô.":
        "Create one with arena.target(2.5 m, 1.5 m) before creating the robot.",
    "A arena é menor que o robô (ele tem 20 cm de diâmetro).":
        "The arena is smaller than the robot (it is 20 cm wide).",
    "Arena de até 50 m x 50 m.": "Arena up to 50 m x 50 m.",
    "Largura e altura da caixa precisam ser maiores que zero.":
        "The width and height of the box must be greater than zero.",
    "Essa caixa cobre o alvo em ({0} m, {1} m): o robô nunca ia chegar.":
        "This box covers the target at ({0} m, {1} m): the robot would never arrive.",
    "Mude a caixa ou o alvo de lugar.": "Move the box or the target.",
    "O alvo em ({0} m, {1} m) está fora da arena ({2} m x {3} m).":
        "The target at ({0} m, {1} m) is outside the arena ({2} m x {3} m).",
    "x vai de 0 até a largura e y de 0 até a altura.":
        "x goes from 0 to the width and y from 0 to the height.",
    "O primeiro argumento de robo.robo é a arena.": "The first argument of robot.robot is the arena.",
    "direção": "heading",
    "O robô começa encostado em algo em ({0} m, {1} m).":
        "The robot starts touching something at ({0} m, {1} m).",
    "Ele é um círculo de 20 cm: deixe pelo menos 10 cm até parede e caixa.":
        "It is a 20 cm circle: leave at least 10 cm to walls and boxes.",
    "ângulo do sensor": "sensor angle",
    "r.distancia(-90 grau)  // olha pra direita": "r.distance(-90 deg)  // looks to the right",
    "A arena não tem alvo.": "The arena has no target.",
    "Crie com arena.alvo(2.5 m, 1.5 m)": "Create one with arena.target(2.5 m, 1.5 m)",
    "O dt precisa ser maior que zero, mas veio {0}.": "dt must be greater than zero, but got {0}.",
    "dt de {0} é grande demais: o robô andaria às cegas.":
        "dt of {0} is too large: the robot would move blind.",
    "Use até 1 s por passo; 50 ms a 200 ms é o comum.":
        "Use up to 1 s per step; 50 ms to 200 ms is the usual.",
    "O arquivo da animação precisa terminar em .html": "The animation file must end in .html",
    "A animação mostra só os primeiros {0} minutos simulados; o resumo acima vale pra "
    "simulação inteira.":
        "The animation shows only the first {0} simulated minutes; the summary above is for the "
        "whole simulation.",
    "O alvo em ({0} m, {1} m) está dentro de uma caixa: o robô nunca ia chegar.":
        "The target at ({0} m, {1} m) is inside a box: the robot would never arrive.",
    "Mude o alvo ou a caixa de lugar.": "Move the target or the box.",
    "arena.parede(1 m, 0 m, 1 m, 1.5 m)": "arena.wall(1 m, 0 m, 1 m, 1.5 m)",
    "arena.alvo(2.5 m, 1.5 m)": "arena.target(2.5 m, 1.5 m)",
    "Arena({0} m x {1} m, {2} caixas)": "Arena({0} m x {1} m, {2} boxes)",
    "robo.robo(arena, 0.3 m, 0.3 m, 0 grau)": "robot.robot(arena, 0.3 m, 0.3 m, 0 deg)",
    "r.rodas(0.3 m/s, 0.3 m/s)": "r.wheels(0.3 m/s, 0.3 m/s)",
    "andou {0} m": "moved {0} m",
    "robo.html": "robot.html",
    "largura": "width",
    "altura": "height",
    "robo.arena(3 m, 2 m)": "robot.arena(3 m, 2 m)",
    "roda esquerda": "left wheel",
    "roda direita": "right wheel",
    "r.passo(100 ms)": "r.step(100 ms)",
    "Exemplo: robo.conferir(r)": "Example: robot.check(r)",
    "Exemplo: let r = robo.robo(arena, 0.3 m, 0.3 m, 0 grau)":
        "Example: let r = robot.robot(arena, 0.3 m, 0.3 m, 0 deg)",
    'Exemplo: r.animar("robo.html")': 'Example: r.animate("robot.html")',
    # ── serial ──
    "Portas que existem agora: {0}": "Ports that exist now: {0}",
    "\n"
    "╔══ ERRO FUJI — Serial ═════════════════════\n"
    "{0}\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Serial ════════════════════\n"
        "{0}\n"
        "╚═══════════════════════════════════════════",
    "'{0}' precisa ser um tempo, mas veio {1}.": "'{0}' must be a time, but got {1}.",
    "Nenhuma porta serial apareceu: o Arduino está no USB? O cabo é de dados? (tem cabo que "
    "só carrega)":
        "No serial port showed up: is the Arduino on USB? Is it a data cable? (some cables only "
        "charge)",
    'Não consegui abrir a porta "{0}".': 'Could not open the port "{0}".',
    "'{0}' precisa ser um tempo, mas veio {1} ({2}).": "'{0}' must be a time, but got {1} ({2}).",
    "Não consegui listar as portas deste computador.": "Could not list the ports of this computer.",
    'Não achei a porta "{0}".': 'The port "{0}" was not found.',
    "No Windows a porta é COMn; no Linux e no Raspberry, /dev/ttyACM0 ou /dev/ttyUSB0.":
        "On Windows the port is COMn; on Linux and Raspberry, /dev/ttyACM0 or /dev/ttyUSB0.",
    'A porta "{0}" está ocupada ou sem permissão.': 'The port "{0}" is busy or has no permission.',
    "Feche o Monitor Serial da IDE do Arduino (ou outro programa usando a porta).":
        "Close the Serial Monitor of the Arduino IDE (or another program using the port).",
    "No Linux/Raspberry: sudo usermod -a -G dialout $USER e saia e entre de novo.":
        "On Linux/Raspberry: sudo usermod -a -G dialout $USER then log out and log in again.",
    "A porta é um texto com o nome dela, mas veio {0}.": "The port is a text with its name, but got {0}.",
    "Para ver as que existem: print(serial.portas())":
        "To see the ones that exist: print(serial.ports())",
    "Velocidade (baud) {0} não é uma das comuns.": "The speed (baud) {0} is not a common one.",
    "Use a mesma do Serial.begin(...) do Arduino: 9600 ou 115200 são as mais usadas.":
        "Use the same as Serial.begin(...) on the Arduino: 9600 or 115200 are the most used.",
    "'{0}' não pode ser negativo ({1}).": "'{0}' can't be negative ({1}).",
    "'{0}' de {1} é longo demais: o máximo é {2} s.": "'{0}' of {1} is too long: the maximum is {2} s.",
    "Falta o pyserial, a biblioteca que a Fuji usa pra conversar pela porta USB.":
        "pyserial is missing, the library Fuji uses to talk over USB.",
    "Se você instalou a Fuji pelo pip: pip install pyserial":
        "If you installed Fuji with pip: pip install pyserial",
    "Para treinar sem placa: serial.simulado()": "To practice without a board: serial.simulated()",
    "Não consegui listar as portas seriais deste computador.":
        "Could not list the serial ports of this computer.",
    'A porta "{0}" já foi fechada.': 'The port "{0}" was already closed.',
    'Abra de novo: serial.abrir("{0}", {1})': 'Open it again: serial.open("{0}", {1})',
    'Exemplo: ard.enviar("LED 1")  ou  ard.enviar("V " + str(120))':
        'Example: ard.send("LED 1")  or  ard.send("V " + str(120))',
    "Nada chegou em {0}.": "Nothing arrived in {0}.",
    "Chegou só um pedaço, sem fim de linha: {0}": "Only a piece arrived, without an end of line: {0}",
    "O sensor do Arduino lê de 0 a 1023 (número inteiro), mas veio {0}.":
        "The Arduino sensor reads 0 to 1023 (whole number), but got {0}.",
    "ERRO comando desconhecido": "ERROR unknown command",
    'A conexão com "{0}" caiu ao {1}.': 'The connection with "{0}" dropped while trying to {1}.',
    "O cabo saiu ou a placa reiniciou? Feche e abra a porta de novo.":
        "Did the cable come out or the board restart? Close the port and open it again.",
    'A placa em "{0}" não está recebendo (o envio travou).':
        'The board on "{0}" is not receiving (sending got stuck).',
    "Ela travou ou o programa dela não lê a serial. Aperte o reset dela.":
        "It froze or its program does not read the serial. Press its reset button.",
    'Porta("{0}", {1}, {2})': 'Port("{0}", {1}, {2})',
    "aberta": "open",
    "fechada": "closed",
    "ArduinoSimulado(led={0}, sensor={1})": "SimulatedArduino(led={0}, sensor={1})",
    'Exemplo: serial.abrir("COM3", 9600)  // Linux: "/dev/ttyACM0"':
        'Example: serial.open("COM3", 9600)  // Linux: "/dev/ttyACM0"',
    "espera": "wait",
    'serial.abrir("COM3", 9600, espera = 2 s)': 'serial.open("COM3", 9600, wait = 2 s)',
    "enviar": "send",
    "ler": "read",
    "limpar": "clear",
    "enviar() manda texto, mas veio {0}.": "send() sends text, but got {0}.",
    "tempo_limite": "timeout",
    "ard.ler_linha(2 s)": "ard.read_line(2 s)",
    "Exemplo: ard.arduino.sensor = 700": "Example: ard.arduino.sensor = 700",
    # ── unidades ──
    "frequência": "frequency",
    "área": "area",
    "aceleração": "acceleration",
    "força": "force",
    "potência": "power",
    "pressão": "pressure",
    "corrente elétrica": "electric current",
    "tensão elétrica": "voltage",
    "resistência elétrica": "electric resistance",
    "carga elétrica": "electric charge",
    "milímetro": "millimeter",
    "centímetro": "centimeter",
    "quilômetro": "kilometer",
    "rotação por minuto": "revolution per minute",
    "\n"
    "╔══ ERRO FUJI — Unidades ═══════════════════\n"
    "{0}\n"
    "╚═══════════════════════════════════════════":
        "\n"
        "╔══ FUJI ERROR — Units ═════════════════════\n"
        "{0}\n"
        "╚═══════════════════════════════════════════",
    "direcao(x, y) recebe dois números ou duas medidas do mesmo tipo, mas veio {0} e {1}.":
        "direction(x, y) takes two numbers or two measurements of the same kind, but got {0} and "
        "{1}.",
    "dividir por": "divide by",
    "div com medida só entre duas medidas do mesmo tipo ({0} div {1}).":
        "div on measurements only works between two of the same kind ({0} div {1}).",
    "Dica: 10 m div 3 m dá 3 (quantas vezes cabe).":
        "Tip: 10 m div 3 m gives 3 (how many times it fits).",
    "{0} não existe para medidas ({1}).": "{0} does not exist for measurements ({1}).",
    "O resto da divisão (%)": "The remainder (%)",
    'use m.valor_em("unidade") % n se precisar do resto de um número.':
        'use m.value_in("unit") % n if you need the remainder of a number.',
    "O expoente é um número sem unidade, mas veio {0}.":
        "The exponent is a number without a unit, but got {0}.",
    "Dica: divida pela unidade antes, ex.: pow(2, t / (1 s)).":
        "Tip: divide by the unit first, e.g. pow(2, t / (1 s)).",
    "tirar a raiz de": "take the root of",
    "Transformar em número com float()": "Turning it into a number with float()",
    'use m.valor (na unidade dela) ou m.valor_em("unidade").':
        'use m.value (in its unit) or m.value_in("unit").',
    "Transformar em número com int()": "Turning it into a number with int()",
    'use int(m.valor_em("unidade")).': 'use int(m.value_in("unit")).',
    "Usar medida como índice ou contagem": "Using a measurement as an index or a count",
    "Unidade '{0}' não existe na Fuji.": "The unit '{0}' does not exist in Fuji.",
    "O valor da medida precisa ser um número, mas veio '{0}'.":
        "The value of a measurement must be a number, but got '{0}'.",
    "{0}() recebe um ângulo, mas veio {1}.": "{0}() takes an angle, but got {1}.",
    "Dica: divida duas medidas do mesmo tipo, ex.: altura / hipotenusa.":
        "Tip: divide two measurements of the same kind, e.g. height / hypotenuse.",
    "{0}() só existe entre -1 e 1, mas veio {1}.": "{0}() only exists between -1 and 1, but got {1}.",
    "Dica: num triângulo, é o cateto dividido pela hipotenusa, que é sempre o lado maior.":
        "Tip: in a triangle, it is one leg divided by the hypotenuse, which is always the "
        "longest side.",
    "usar em direcao()": "use in direction()",
    "O raio do arco precisa ser um comprimento, mas veio {0}.":
        "The radius of the arc must be a length, but got {0}.",
    "media() recebe uma lista com pelo menos um valor.": "mean() takes a list with at least one value.",
    "Não dá pra {0} {1} com '{2}', que não é medida.":
        "Can't {0} {1} and '{2}', which is not a measurement.",
    "Dica: só dá pra fazer isso entre medidas do mesmo tipo.":
        "Tip: this only works between measurements of the same kind.",
    "Não dá pra somar duas temperaturas ({0} + {1}).": "Can't add two temperatures ({0} + {1}).",
    "Dica: 0 °C não é zero de calor, então a soma não tem sentido. Pra subir a temperatura, "
    "some uma diferença em K: t + 5 K (5 K é a mesma diferença que 5 °C). Pra média, use "
    "fuji.unidades.media([t1, t2]).":
        "Tip: 0 °C is not zero heat, so the sum makes no sense. To raise a temperature, add a "
        "difference in K: t + 5 K (5 K is the same difference as 5 °C). For the average, use "
        "fuji.units.mean([t1, t2]).",
    "Não dá pra tirar a temperatura {0} de {1}.": "Can't subtract the temperature {0} from {1}.",
    "Dica: o que dá é temperatura - diferença (t - 5 K) ou temperatura - temperatura (t2 - "
    "t1, que dá a diferença em K).":
        "Tip: you can do temperature - difference (t - 5 K) or temperature - temperature (t2 - "
        "t1, which gives the difference in K).",
    "Divisão por zero não é permitida.": "Division by zero is not allowed.",
    "Divisão por zero: a medida do divisor vale 0 {0}.": "Division by zero: the divisor is 0 {0}.",
    "Dica: confira se alguma das medidas não ficou grande demais.":
        "Tip: check if one of the measurements got too big.",
    "Potência com expoente {0}": "A power with exponent {0}",
    "o expoente vai inteiro (2, 3, -1). Pra raiz quadrada, use fuji.math.sqrt.":
        "the exponent is a whole number (2, 3, -1). For the square root, use fuji.math.sqrt.",
    "Divisão por zero: {0} elevado a {1}.": "Division by zero: {0} to the power of {1}.",
    "Não existe raiz quadrada de medida negativa ({0}).":
        "There is no square root of a negative measurement ({0}).",
    "A raiz quadrada de {0} não dá uma unidade que exista.":
        "The square root of {0} does not give a unit that exists.",
    "Dica: a raiz pede unidade ao quadrado: raiz de m2 é m, de m2/s2 é m/s. Confira se não "
    "faltou multiplicar por alguma medida.":
        "Tip: a root needs a squared unit: the root of m2 is m, of m2/s2 is m/s. Check if a "
        "multiplication is missing.",
    "Unidades disponíveis: ": "Available units: ",
    "media() precisa de valores do mesmo tipo: só números, ou só medidas do mesmo tipo.":
        "mean() needs values of the same kind: only numbers, or only measurements of the same "
        "kind.",
    "Veio {0} junto com {1}.": "Got {0} together with {1}.",
    "Não dá pra {0} a temperatura {1} direto: 0 {2} não é zero de calor.":
        "Can't {0} the temperature {1} directly: 0 {2} is not zero heat.",
    'Dica: converta pra kelvin antes: t.em("K"). Pra média, use fuji.unidades.media([t1, '
    "t2]).":
        'Tip: convert to kelvin first: t.to("K"). For the average, use fuji.units.mean([t1, t2]).',
    "{0} elevado a {1} ficou grande demais pra Fuji calcular.":
        "{0} to the power of {1} got too big for Fuji to calculate.",
    "comprimento": "length",
    "massa": "mass",
    "volume": "volume",
    "energia": "energy",
    "velocidade angular": "angular speed",
    "temperatura": "temperature",
    "metro": "meter",
    "grama": "gram",
    "quilograma": "kilogram",
    "tonelada": "tonne",
    "milissegundo": "millisecond",
    "minuto": "minute",
    "hora": "hour",
    "litro": "liter",
    "radiano": "radian",
    "grau": "deg",
    "grau Celsius": "degree Celsius",
    "grau Fahrenheit": "degree Fahrenheit",
    "miligrama": "milligram",
    "mililitro": "milliliter",
    "quilonewton": "kilonewton",
    "quilopascal": "kilopascal",
    "megapascal": "megapascal",
    "miliampere": "milliampere",
    "milivolt": "millivolt",
    "quilovolt": "kilovolt",
    "quilo-ohm": "kiloohm",
    "ampere-hora": "ampere-hour",
    "miliampere-hora": "milliampere-hour",
    "elevar": "raise",
    "Exemplo: fuji.unidades.direcao(3 m, 4 m)": "Example: fuji.units.direction(3 m, 4 m)",
    'Exemplo: fuji.unidades.medida(80, "km/h")': 'Example: fuji.units.measure(80, "km/h")',
    'Exemplo: fuji.unidades.{0}(fuji.unidades.medida(30, "grau"))': "Example: fuji.units.{0}(30 deg)",
    'Exemplo: fuji.unidades.arco(fuji.unidades.medida(90, "grau"), fuji.unidades.medida(2, '
    '"m"))':
        "Example: fuji.units.arc(90 deg, 2 m)",
    "Exemplo: fuji.unidades.media([20 °C, 30 °C])": "Example: fuji.units.mean([20 °C, 30 °C])",
    "sen": "sin",
    "arcsen": "arcsin",
    "arco": "arc",
    # ── validar ──
    "'{0}' nao e um email valido": "'{0}' is not a valid email",
    "{0} nao e um numero positivo": "{0} is not a positive number",
    "Texto deve ter no minimo {0} caractere(s), tem {1}":
        "The text must have at least {0} character(s), it has {1}",
    "Entrada deve ser uma string": "The input must be a text",
    "Entrada deve ser um numero": "The input must be a number",
    "Limite deve ser um inteiro": "The limit must be a whole number",
    "Texto nao pode ser vazio": "The text can't be empty",
    # ── test_runner ──
    "\n{0} suites, {1} casos, {2} falhas": "\n{0} suites, {1} cases, {2} failures",
    "\n╔══ ERRO FUJI ══════════════════════════════": "\n╔══ FUJI ERROR ═════════════════════════════",
    "║  Diretório não encontrado: '{0}'": "║  Folder not found: '{0}'",
    "║  Nenhum teste encontrado em '{0}'.": "║  No tests found in '{0}'.",
    '║  Dica: escreva blocos test "nome" { ... } num arquivo .fj':
        '║  Tip: write test "name" { ... } blocks in a .fj file',
    "║  e rode fuji --test <pasta-dos-testes>.": "║  and run fuji --test <tests-folder>.",
    "  ERRO DE PARSE em {0}:": "  PARSE ERROR in {0}:",
    "  ARQUIVO NAO ENCONTRADO: {0}": "  FILE NOT FOUND: {0}",
    "  ERRO: {0}": "  ERROR: {0}",
    # ── type_checker ──
    "{0}: esperava '{1}', mas expressão é '{2}'": "{0}: expected '{1}', but the expression is '{2}'",
    "Variável '{0}' tem tipo anotado": "The variable '{0}' has an annotated type",
    "Tipo do valor de retorno": "Type of the return value",
    "Linha {0}:{1} — {2}": "Line {0}:{1} — {2}",
    # ── nomes de tipos, chaves dos dicionários e valores ──
    "Medida": "Measure",
    "Robo": "Robot",
    "Dinheiro": "Money",
    "Taxa": "Rate",
    "Razao": "Ledger",
    "Pedido": "Request",
    "Resposta": "Response",
    "Servidor": "Server",
    "Saida": "Output",
    "Entrada": "Input",
    "Porta": "Port",
    "ArduinoSimulado": "SimulatedArduino",
    "ParDeChaves": "KeyPair",
    "arccos": "arccos",
    "arctan": "arctan",
    "direcao": "direction",
    "Os idiomas são: en, pt. Exemplo: fuji --lang pt programa.fj": "The languages are: en, pt. Example: fuji --lang pt program.fj",
    "     fuji --lang pt <arquivo.fj>   (mensagens em português)": "     fuji --lang pt <file.fj>      (messages in Portuguese)",
    "mes": "month",
    "ano": "year",
    "dia util": "business day",
    "multa": "fine",
    "juros": "interest",
    "numero": "number",
    "parcela": "installment",
    "amortizacao": "principal",
    "saldo": "balance",
    "data": "date",
    "nome": "name",
    "tipo": "kind",
    "cidade": "city",
    "identificador": "id",
    "vencimento": "due_date",
    "codigo_de_barras": "barcode",
    "linha": "line",
    "segmento": "segment",
    "banco": "bank",
    "outro": "other",
    "conta": "bill",
    "descricao": "description",
    "dinamico": "dynamic",
    "estatico": "static",
    "telefone": "phone",
    "aleatoria": "random",
    "ativo": "asset",
    "despesa": "expense",
    "passivo": "liability",
    "patrimonio": "equity",
    "receita": "income",
    "erro": "error",
    "servico": "service",
    "metodo": "method",
    "PRONTO": "READY",
}
