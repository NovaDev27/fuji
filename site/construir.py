"""site/construir.py — Monta o site da Fuji em site/_site/

Uso:
    python site/construir.py            # monta em site/_site
    python site/construir.py --servir   # monta e abre em http://localhost:8027

Tudo que o site mostra de código e de saída é rodado pela Fuji aqui, na hora
de montar: nada é escrito à mão, então o site nunca mente sobre a linguagem.
Precisa do pacote 'markdown' (pip install markdown).
"""

from __future__ import annotations

import hashlib
import html
import io
import json
import os
import re
import shutil
import sys
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SITE = Path(__file__).resolve().parent
SAIDA = SITE / "_site"
GITHUB = "https://github.com/NovaDev27/fuji"
PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.29.5/full/"

sys.path.insert(0, str(RAIZ))
import markdown  # noqa: E402

os.environ["FUJI_LANG"] = "pt"          # o site está em português; vale antes do import
import fuji  # noqa: E402
from fuji.cli import run_source  # noqa: E402
from fuji.lexer import _UNIDADES_LITERAIS  # noqa: E402
from fuji.token import KEYWORDS  # noqa: E402

VERSAO = fuji.__version__


# ── Rodar a Fuji de verdade ──────────────────────────────────────────────────

def rodar_fuji(codigo: str, pasta: Path | None = None) -> str:
    """Roda o programa pelo mesmo caminho da CLI e devolve o que ele imprimiu."""
    saida = io.StringIO()
    antes = os.getcwd()
    if pasta:
        os.chdir(pasta)
    try:
        with redirect_stdout(saida):
            run_source(codigo, filename="programa.fj")
    finally:
        os.chdir(antes)
    return saida.getvalue().strip("\n")


# ── Destaque de código Fuji (mesmas palavras e unidades do lexer) ────────────

_UNIDADE = "|".join(re.escape(u) for u in _UNIDADES_LITERAIS)
_PALAVRA = "|".join(sorted(KEYWORDS, key=len, reverse=True))
_TOKENS = re.compile(
    rf"""
    (?P<comentario>//[^\n]*)
  | (?P<texto>"(?:\\.|[^"\\\n])*")
  | (?P<numero>\b\d[\d_]*(?:\.\d+)?(?:[eE][+-]?\d+)?)(?P<unidade>[ \t]?(?:{_UNIDADE})(?![\w/]))?
  | (?P<palavra>\b(?:{_PALAVRA})\b)
  | (?P<chamada>\b[A-Za-z_À-ÿ][\wÀ-ÿ]*(?=\())
    """,
    re.VERBOSE,
)


def destacar(codigo: str) -> str:
    """HTML com <span> por tipo de pedaço: comentário, texto, número, unidade..."""
    partes, pos = [], 0
    for m in _TOKENS.finditer(codigo):
        partes.append(html.escape(codigo[pos:m.start()]))
        tipo = m.lastgroup
        if m.group("numero") is not None:
            partes.append(f'<span class="n">{html.escape(m.group("numero"))}</span>')
            if m.group("unidade"):
                partes.append(f'<span class="u">{html.escape(m.group("unidade"))}</span>')
        elif tipo == "texto":
            partes.append(f'<span class="s">{_destacar_texto(m.group(0))}</span>')
        else:
            classe = {"comentario": "c", "palavra": "k", "chamada": "f"}[tipo]
            partes.append(f'<span class="{classe}">{html.escape(m.group(0))}</span>')
        pos = m.end()
    partes.append(html.escape(codigo[pos:]))
    return "".join(partes)


def _destacar_texto(texto: str) -> str:
    """"oi {nome}": a parte entre chaves é código, não texto."""
    return re.sub(r"(\{[^}\n]*\})", r'<span class="i">\1</span>', html.escape(texto))


# ── Páginas de documentação (dos .md do repositório) ─────────────────────────

# arquivo .md → (endereço no site, título curto no menu)
DOCS = {
    "docs/primeiros-passos.md": ("docs/primeiros-passos.html", "Primeiros passos"),
    "docs/referencia.md": ("docs/referencia.html", "Referência da linguagem"),
    "trilhas/robotica/README.md": ("trilhas/robotica.html", "Trilha Robótica"),
    "trilhas/engenharia/README.md": ("trilhas/engenharia.html", "Trilha Engenharia"),
    "trilhas/criptografia/README.md": ("trilhas/criptografia.html", "Trilha Criptografia"),
    "trilhas/financeiro/README.md": ("trilhas/financeiro.html", "Trilha Financeiro"),
    "docs/objetivos.md": ("docs/objetivos.html", "Objetivos e limites"),
    "CHANGELOG.md": ("docs/mudancas.html", "O que mudou em cada versão"),
}


def _ancora(texto: str, separador: str) -> str:
    """Mesma âncora do GitHub: minúsculas, sem pontuação, espaço vira '-'."""
    texto = re.sub(r"<[^>]+>", "", texto).strip().lower()
    texto = re.sub(r"[^\w\- ]", "", texto)
    return texto.replace(" ", "-")


def _link(href: str, origem: str, destino_html: str) -> str:
    """Troca link de .md por página do site; o resto do repositório vai pro GitHub."""
    if re.match(r"^[a-z]+:|^#|^mailto:", href):
        return href
    caminho, _, ancora = href.partition("#")
    alvo = os.path.normpath(os.path.join(os.path.dirname(origem), caminho)).replace("\\", "/")
    sufixo = f"#{ancora}" if ancora else ""
    if alvo in DOCS:
        return _relativo(destino_html, DOCS[alvo][0]) + sufixo
    if alvo == "README.pt-BR.md":
        # A seção citada (#instalação, #macos-e-linux…) existe no README, não
        # na página inicial: com âncora, vai pro README em português no GitHub.
        return f"{GITHUB}/blob/master/{alvo}{sufixo}" if ancora else _relativo(destino_html, "index.html")
    tipo = "tree" if not os.path.splitext(alvo)[1] else "blob"
    return f"{GITHUB}/{tipo}/master/{alvo}{sufixo}"


def _relativo(de: str, para: str) -> str:
    return os.path.relpath(para, os.path.dirname(de) or ".").replace("\\", "/")


def doc_html(origem: str, destino: str) -> tuple[str, str]:
    texto = (RAIZ / origem).read_text(encoding="utf-8")
    md = markdown.Markdown(extensions=["fenced_code", "tables", "toc", "sane_lists"],
                           extension_configs={"toc": {"slugify": _ancora}})
    corpo = md.convert(texto)
    corpo = re.sub(r'href="([^"]+)"', lambda m: f'href="{html.escape(_link(html.unescape(m.group(1)), origem, destino))}"', corpo)
    corpo = re.sub(r'src="([^"]+)"', lambda m: f'src="{html.escape(_link(html.unescape(m.group(1)), origem, destino).replace("/blob/", "/raw/"))}"', corpo)
    # Bloco ```fuji ganha cor e o botão de abrir no Experimente
    corpo = re.sub(
        r'<pre><code class="language-fuji">(.*?)</code></pre>',
        lambda m: _bloco_fuji(html.unescape(m.group(1))), corpo, flags=re.S)
    titulo = re.search(r"<h1[^>]*>(.*?)</h1>", corpo, re.S)
    titulo = re.sub(r"<[^>]+>", "", titulo.group(1)).strip() if titulo else DOCS[origem][1]
    return titulo, corpo


def _bloco_fuji(codigo: str) -> str:
    return f'<pre class="codigo fuji"><code>{destacar(codigo.rstrip())}</code></pre>'


# ── Molde comum ──────────────────────────────────────────────────────────────

FONTES = ("https://fonts.googleapis.com/css2?family=B612:ital,wght@0,400;0,700;1,400"
          "&family=Atkinson+Hyperlegible+Mono:wght@400;700&display=swap")
FONTE_KANJI = "https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@700&text=%E5%AF%8C%E5%A3%AB&display=swap"

MENU = [
    ("experimente.html", "Experimente"),
    ("docs/primeiros-passos.html", "Documentação"),
    ("trilhas/robotica.html", "Trilhas"),
]


def pagina(destino: str, titulo: str, corpo: str, ativo: str = "", classe: str = "",
           scripts: tuple[str, ...] = (), descricao: str = "") -> str:
    raiz = _relativo(destino, "index.html").removesuffix("index.html") or "./"
    itens = "".join(
        f'<a href="{raiz}{href}"{" aria-current=\"page\"" if ativo == nome else ""}>{nome}</a>'
        for href, nome in MENU)
    js = "".join(f'<script src="{raiz}{_v(s)}" defer></script>' for s in scripts)
    descricao = descricao or "Fuji: linguagem de programação em português que entende física. Robótica, engenharia e criptografia."
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(titulo)}</title>
<meta name="description" content="{html.escape(descricao)}">
<link rel="icon" href="{raiz}{_v("fuji.svg")}" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTES}">
<link rel="stylesheet" href="{FONTE_KANJI}">
<link rel="stylesheet" href="{raiz}{_v("estilo.css")}">
{js}
</head>
<body class="{classe}" data-raiz="{raiz}">
<a class="pular" href="#conteudo">Pular para o conteúdo</a>
<header class="topo">
  <a class="marca" href="{raiz}index.html"><span class="kanji" lang="ja">富士</span> Fuji</a>
  <nav aria-label="Principal">{itens}<a href="{GITHUB}">GitHub</a></nav>
</header>
<main id="conteudo">
{corpo}
</main>
<footer class="rodape">
  <p>Fuji {VERSAO}. Código aberto, licença Apache 2.0. <a href="{GITHUB}">Código no GitHub</a>,
  <a href="{raiz}docs/mudancas.html">o que mudou</a>,
  <a href="{GITHUB}/issues">avisar de um problema</a>.</p>
</footer>
</body>
</html>
"""


# ── Início ───────────────────────────────────────────────────────────────────

HEROI = """let velocidade = 2 m/s
let tempo = 3 s
print(velocidade * tempo)"""

ERRO = """let distancia = 2 m
let tempo = 3 s
print(distancia + tempo)"""

# (trilha, frase, prelúdio escondido, código mostrado, página)
TRILHAS = [
    ("Robótica",
     "Um robô de duas rodas simulado, com sensor de distância, batida e alvo. "
     "Você vê o percurso animado no navegador. O mesmo jeito de escrever comanda "
     "os pinos do Raspberry Pi e um Arduino pelo USB.",
     "import fuji.robo as robo\nlet arena = robo.arena(3 m, 2 m)\n",
     "let r = robo.robo(arena, 0.5 m, 1 m, 0 grau)\n"
     "r.rodas(0.3 m/s, 0.3 m/s)\n"
     "r.passo(1 s)\n"
     "print(r.x, r.distancia())",
     "trilhas/robotica.html"),
    ("Engenharia",
     "Carros, drones, máquinas e energia. A Fuji confere as unidades antes de "
     "rodar, converte sozinha e traz um controlador PID pronto.",
     "import fuji.unidades\n",
     "let calor = 1.5 kg * 4186 J/(1 kg * 1 K) * (100 °C - 22 °C)\n"
     "let tempo = calor / 2 kW\n"
     "print(tempo.em(\"min\"))",
     "trilhas/engenharia.html"),
    ("Criptografia",
     "Para sistemas conectados: resumo (hash), comando assinado que o robô "
     "confere antes de obedecer, assinatura com par de chaves e cifra AES-256.",
     "import fuji.criptografia as cripto\n"
     "let CHAVE = \"3f9c2a7d4b1e8f60a5c3d9e2b7f41806c2e9a3d5f7b1c4e8a6d2f9b3e5c7a1d4\"\n",
     "let assinatura = cripto.assinar(\"andar 2 m\", CHAVE)\n"
     "print(cripto.conferir_assinatura(\"andar 2 m\", assinatura, CHAVE))\n"
     "print(cripto.conferir_assinatura(\"andar 9 m\", assinatura, CHAVE))",
     "trilhas/criptografia.html"),
    ("Financeiro",
     "Para sistemas que mexem com dinheiro: centavo que não some, juros e parcelas, "
     "Pix copia e cola, boleto, CPF e CNPJ, dia útil e livro-razão.",
     "import fuji.financeiro as fin\n",
     "let conta = fin.reais(\"100,00\")\n"
     "print(conta.dividir(3))\n"
     "print(fin.taxa(2, \"mes\").em(\"ano\"))",
     "trilhas/financeiro.html"),
]

INSTALAR = [
    ("windows", "Windows", "PowerShell",
     "irm https://raw.githubusercontent.com/NovaDev27/fuji/master/install.ps1 | iex",
     "Abra o PowerShell (menu Iniciar, digite PowerShell), cole e aperte Enter. "
     "Não pede administrador."),
    ("unix", "macOS e Linux", "Terminal",
     "curl -fsSL https://raw.githubusercontent.com/NovaDev27/fuji/master/install.sh | sh",
     "Vale também para o Raspberry Pi com o sistema de 64 bits. Depois abra um "
     "terminal novo."),
]


def pagina_inicio() -> str:
    resultado = rodar_fuji(HEROI)
    erro = rodar_fuji(ERRO)
    linhas_trilhas = []
    for nome, frase, preludio, codigo, destino in TRILHAS:
        saida = rodar_fuji(preludio + codigo)
        if "ERRO" in saida:
            raise SystemExit(f"O exemplo da trilha {nome} deu erro:\n{saida}")
        linhas_trilhas.append(f"""
<article class="trilha">
  <div class="trilha-texto">
    <h3><a href="{destino}">{nome}</a></h3>
    <p>{frase}</p>
    <p><a href="{destino}">Abrir a trilha {nome}</a></p>
  </div>
  <div class="trilha-codigo">
    <pre class="codigo fuji"><code>{destacar(codigo)}</code></pre>
    <pre class="saida" aria-label="Saída"><code>{html.escape(saida)}</code></pre>
  </div>
</article>""")
    abas = "".join(
        f'<button type="button" role="tab" id="aba-{chave}" aria-controls="painel-{chave}" '
        f'aria-selected="{"true" if i == 0 else "false"}" tabindex="{0 if i == 0 else -1}">{nome}</button>'
        for i, (chave, nome, *_resto) in enumerate(INSTALAR))
    paineis = "".join(f"""
<div class="painel" role="tabpanel" id="painel-{chave}" aria-labelledby="aba-{chave}"{"" if i == 0 else " hidden"}>
  <p>{explica}</p>
  <div class="comando"><pre><code>{html.escape(cmd)}</code></pre>
  <button type="button" class="copiar" data-copiar="{html.escape(cmd)}">Copiar</button></div>
</div>""" for i, (chave, _n, _app, cmd, explica) in enumerate(INSTALAR))

    corpo = f"""
<section class="heroi milimetrado">
  <div class="heroi-texto">
    <h1>A linguagem que entende física.</h1>
    <p class="lide">Programe robôs, máquinas e sistemas conectados em português.
    A unidade faz parte do número: metro com segundo vira velocidade, e metro
    mais segundo é erro, explicado antes de o programa rodar.</p>
    <p class="acoes"><a class="botao" href="experimente.html">Rodar no navegador</a>
    <a class="botao secundario" href="#instalar">Instalar</a></p>
  </div>
  <figure class="heroi-codigo" aria-label="Exemplo de código Fuji e o resultado">
    <pre class="codigo fuji"><code>{destacar(HEROI)}</code></pre>
    <div class="resultado"><span class="resultado-valor">{html.escape(resultado)}</span>
      <svg class="cota" viewBox="0 0 300 28" preserveAspectRatio="none" aria-hidden="true">
        <line class="cota-ext" x1="1" y1="0" x2="1" y2="28"/>
        <line class="cota-ext" x1="299" y1="0" x2="299" y2="28"/>
        <line class="cota-linha" x1="2" y1="14" x2="298" y2="14"/>
        <path class="cota-seta" d="M2 14 L14 9 L14 19 Z"/>
        <path class="cota-seta" d="M298 14 L286 9 L286 19 Z"/>
      </svg>
      <figcaption>2 m/s durante 3 s: a Fuji faz a conta com as unidades e responde em metros.</figcaption>
    </div>
  </figure>
</section>

<section class="secao erro-que-ensina">
  <h2>Quando erra, explica</h2>
  <p>Somar distância com tempo não faz sentido em física. Em quase toda
  linguagem isso passa calado e vira um número errado. A Fuji para antes de
  rodar e diz o que aconteceu, em português:</p>
  <pre class="codigo fuji"><code>{destacar(ERRO)}</code></pre>
  <pre class="saida erro" aria-label="Saída"><code>{html.escape(erro)}</code></pre>
</section>

<section class="secao">
  <h2>Quatro trilhas para começar</h2>
  <p>Cada trilha tem missões com exemplo pronto, teste e o que fazer depois.
  O código abaixo é de verdade, e a saída ao lado é o que a Fuji {VERSAO} imprime.</p>
  {"".join(linhas_trilhas)}
</section>

<section class="secao" id="instalar">
  <h2>Instalar</h2>
  <p>Não precisa de Python. Um comando baixa a Fuji, confere o arquivo pelo
  SHA-256 e deixa o comando <code>fuji</code> pronto no terminal.</p>
  <div class="abas" role="tablist" aria-label="Sistema">{abas}</div>
  {paineis}
  <p>Depois, confira com <code>fuji --version</code> e rode <code>fuji exemplos</code>
  para copiar as trilhas para a sua pasta. Outras formas de instalar, atualizar
  e desinstalar estão no <a href="{GITHUB}#instalação">README</a>.</p>
</section>

<section class="secao limites">
  <h2>O que a Fuji ainda não faz</h2>
  <ul>
    <li>O robô é simulado, com física ideal: sem ruído de sensor nem escorregamento.</li>
    <li>Não roda dentro de microcontrolador e não é de tempo real.</li>
    <li>Os pinos do Raspberry Pi e o Arduino foram testados em placa simulada,
    ainda não numa placa de verdade.</li>
  </ul>
  <p><a href="docs/objetivos.html">Os objetivos e limites de cada trilha</a></p>
</section>
"""
    return pagina("index.html", "Fuji — a linguagem que entende física", corpo,
                  classe="inicio", scripts=("inicio.js",))


# ── Experimente ──────────────────────────────────────────────────────────────

OLA = """// Mude os números e aperte Rodar (ou Ctrl+Enter).
import fuji.unidades

let distancia = 100 m
let tempo = 9.58 s
let velocidade = distancia / tempo

print("Velocidade do Bolt: {velocidade}")
print("Em km/h: {velocidade.em("km/h")}")

// Tire as barras da linha abaixo pra ver a Fuji explicar um erro:
// print(distancia + tempo)
"""

# (chave, nome no menu, arquivo ou texto)
EXEMPLOS = [
    ("ola", "Olá, unidades", OLA),
    ("ir-ao-alvo", "Robótica: ir até o alvo", "trilhas/robotica/exemplos/ir-ao-alvo.fj"),
    ("seguir-parede", "Robótica: seguir a parede", "trilhas/robotica/exemplos/seguir-parede.fj"),
    ("aquecedor", "Engenharia: aquecedor", "trilhas/engenharia/exemplos/aquecedor.fj"),
    ("piloto-automatico", "Engenharia: piloto automático", "trilhas/engenharia/exemplos/piloto-automatico.fj"),
    ("comando-assinado", "Criptografia: comando assinado", "trilhas/criptografia/exemplos/comando-assinado.fj"),
    ("cobranca", "Financeiro: Pix e boleto", "trilhas/financeiro/exemplos/cobranca.fj"),
    ("emprestimo", "Financeiro: empréstimo", "trilhas/financeiro/exemplos/emprestimo.fj"),
    ("pinos-raspberry", "Raspberry Pi (simulado)", "trilhas/robotica/exemplos/pinos-raspberry.fj"),
]


def exemplos_json() -> str:
    lista = []
    for chave, nome, origem in EXEMPLOS:
        codigo = origem if "\n" in origem else (RAIZ / origem).read_text(encoding="utf-8")
        lista.append({"chave": chave, "nome": nome, "codigo": codigo})
    return json.dumps(lista, ensure_ascii=False)


def pagina_experimente() -> str:
    opcoes = "".join(f'<option value="{c}">{html.escape(n)}</option>' for c, n, _ in EXEMPLOS)
    corpo = f"""
<section class="experimente milimetrado">
  <h1>Experimente</h1>
  <p class="lide">A Fuji {VERSAO} roda aqui no navegador, sem instalar nada.
  Escolha um exemplo ou escreva o seu.</p>
  <div class="barra">
    <label>Exemplo <select id="exemplo">{opcoes}</select></label>
    <button type="button" class="botao" id="rodar" disabled>Rodar</button>
    <button type="button" class="botao secundario" id="parar" disabled>Parar</button>
    <span class="estado" id="estado" role="status">Carregando a Fuji…</span>
  </div>
  <div class="area">
    <div class="editor">
      <div class="linhas" id="linhas" aria-hidden="true"></div>
      <textarea id="codigo" spellcheck="false" autocapitalize="off" autocomplete="off"
        aria-label="Código Fuji" wrap="off"></textarea>
    </div>
    <div class="terminal">
      <div class="terminal-topo"><span>Saída</span>
        <button type="button" class="limpar" id="limpar">Limpar</button></div>
      <pre id="saida" aria-live="polite" tabindex="0"></pre>
    </div>
  </div>
  <section class="animacao" id="animacao" hidden>
    <h2 id="animacao-titulo">Animação do robô</h2>
    <iframe id="animacao-quadro" title="Animação do robô" sandbox="allow-scripts"></iframe>
  </section>
  <p class="nota">Na primeira vez o navegador baixa uns 6 MB (o Python que roda
  a Fuji); depois fica guardado. <code>input()</code> e as placas de verdade só
  funcionam na Fuji instalada.</p>
</section>
<script>window.FUJI_EXEMPLOS = {exemplos_json()};
window.FUJI_PYODIDE = {json.dumps(PYODIDE)};
window.FUJI_WORKER = {json.dumps(_v("fuji-worker.js"))};
window.FUJI_ZIP = {json.dumps(_v("fuji.zip"))};
window.FUJI_VERSAO = {json.dumps(VERSAO)};</script>
"""
    return pagina("experimente.html", "Experimente a Fuji no navegador", corpo,
                  ativo="Experimente", classe="pagina-experimente", scripts=("experimente.js",),
                  descricao="Rode a linguagem Fuji no navegador, sem instalar nada.")


# ── Documentação ─────────────────────────────────────────────────────────────

def pagina_doc(origem: str, destino: str) -> str:
    titulo, corpo = doc_html(origem, destino)
    raiz = _relativo(destino, "index.html").removesuffix("index.html") or "./"
    menu = "".join(
        f'<li><a href="{raiz}{d}"{" aria-current=\"page\"" if d == destino else ""}>{nome}</a></li>'
        for _o, (d, nome) in DOCS.items())
    fonte = f'{GITHUB}/blob/master/{origem}'
    corpo = f"""
<div class="docs">
  <nav class="docs-menu" aria-label="Documentação"><ul>{menu}</ul></nav>
  <article class="docs-texto">
    {corpo}
    <p class="editar"><a href="{fonte}">Ver este texto no GitHub</a></p>
  </article>
</div>
"""
    ativo = "Trilhas" if destino.startswith("trilhas/") else "Documentação"
    return pagina(destino, f"{titulo} — Fuji", corpo, ativo=ativo, classe="pagina-docs",
                  scripts=("docs.js",))


# ── Montagem ─────────────────────────────────────────────────────────────────

def zip_da_fuji(destino: Path) -> None:
    """O pacote fuji/ inteiro, para o Pyodide desempacotar no navegador.
    Data fixa dentro do zip: o mesmo código dá o mesmo arquivo (e o mesmo ?v=)."""
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        for arq in sorted((RAIZ / "fuji").rglob("*.py")):
            info = zipfile.ZipInfo(arq.relative_to(RAIZ).as_posix(), date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, arq.read_bytes())


def _v(nome: str) -> str:
    """nome?v=<impressão do conteúdo>: quem já visitou o site baixa a versão
    nova assim que ela muda, em vez de ficar com a antiga no cache."""
    arq = SAIDA / nome
    if not arq.exists():
        arq = SITE / "estatico" / nome
    return f"{nome}?v={hashlib.sha256(arq.read_bytes()).hexdigest()[:10]}"


def construir() -> None:
    if SAIDA.exists():
        shutil.rmtree(SAIDA)
    shutil.copytree(SITE / "estatico", SAIDA)
    (SAIDA / ".nojekyll").write_text("", encoding="utf-8")

    def gravar(destino: str, conteudo: str) -> None:
        arq = SAIDA / destino
        arq.parent.mkdir(parents=True, exist_ok=True)
        arq.write_text(conteudo, encoding="utf-8")

    zip_da_fuji(SAIDA / "fuji.zip")   # antes das páginas: elas citam o ?v= dele
    gravar("index.html", pagina_inicio())
    gravar("experimente.html", pagina_experimente())
    for origem, (destino, _nome) in DOCS.items():
        gravar(destino, pagina_doc(origem, destino))
    paginas = sorted(p.relative_to(SAIDA).as_posix() for p in SAIDA.rglob("*.html"))
    print(f"Site da Fuji {VERSAO} montado em {SAIDA} ({len(paginas)} páginas)")


def servir(porta: int = 8027) -> None:
    import functools
    import http.server
    manipulador = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(SAIDA))
    print(f"Abrindo em http://localhost:{porta} (Ctrl+C para parar)")
    http.server.ThreadingHTTPServer(("127.0.0.1", porta), manipulador).serve_forever()


if __name__ == "__main__":
    construir()
    if "--servir" in sys.argv:
        servir()
