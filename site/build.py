"""site/build.py — Builds the Fuji website in site/_site/

Usage:
    python site/build.py            # builds in site/_site
    python site/build.py --serve    # builds and serves at http://localhost:8027

Every piece of code and output on the site is run by Fuji here, while building:
nothing is written by hand, so the site never lies about the language.
It needs the 'markdown' package (pip install markdown).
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
import tempfile
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = Path(__file__).resolve().parent
OUTPUT = SITE / "_site"
GITHUB = "https://github.com/NovaDev27/fuji"
PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.29.5/full/"

sys.path.insert(0, str(ROOT))
import markdown  # noqa: E402

import fuji  # noqa: E402
from fuji.cli import run_source  # noqa: E402
from fuji.lexer import _LITERAL_UNITS  # noqa: E402
from fuji.token import KEYWORDS  # noqa: E402

VERSION = fuji.__version__


# ── Running the real Fuji ────────────────────────────────────────────────────

def run_fuji(code: str) -> tuple[bool, str]:
    """Runs the program the same way the command line does.
    Returns whether it worked and what it printed."""
    output = io.StringIO()
    with redirect_stdout(output):
        ok = run_source(code, filename="program.fj")
    return ok, output.getvalue().strip("\n")


# ── Highlighting Fuji code (same words and units as the lexer) ───────────────

_UNIT = "|".join(re.escape(u) for u in _LITERAL_UNITS)
_WORD = "|".join(sorted(KEYWORDS, key=len, reverse=True))
_TOKENS = re.compile(
    rf"""
    (?P<comment>//[^\n]*)
  | (?P<text>"(?:\\.|[^"\\\n])*")
  | (?P<number>\b\d[\d_]*(?:\.\d+)?(?:[eE][+-]?\d+)?)(?P<unit>[ \t]?(?:{_UNIT})(?![\w/]))?
  | (?P<word>\b(?:{_WORD})\b)
  | (?P<call>\b[^\W\d]\w*(?=\())
    """,
    re.VERBOSE,
)


def highlight(code: str) -> str:
    """HTML with a <span> for each kind of piece: comment, text, number, unit..."""
    parts, pos = [], 0
    for m in _TOKENS.finditer(code):
        parts.append(html.escape(code[pos:m.start()]))
        kind = m.lastgroup
        if m.group("number") is not None:
            parts.append(f'<span class="n">{html.escape(m.group("number"))}</span>')
            if m.group("unit"):
                parts.append(f'<span class="u">{html.escape(m.group("unit"))}</span>')
        elif kind == "text":
            parts.append(f'<span class="s">{_highlight_text(m.group(0))}</span>')
        else:
            css_class = {"comment": "c", "word": "k", "call": "f"}[kind]
            parts.append(f'<span class="{css_class}">{html.escape(m.group(0))}</span>')
        pos = m.end()
    parts.append(html.escape(code[pos:]))
    return "".join(parts)


def _highlight_text(text: str) -> str:
    """"hi {name}": the part between braces is code, not text."""
    return re.sub(r"(\{[^}\n]*\})", r'<span class="i">\1</span>', html.escape(text))


# ── Documentation pages (from the .md files of the repository) ───────────────

# .md file → (address on the site, short title in the menu)
DOCS = {
    "docs/getting-started.md": ("docs/getting-started.html", "Getting started"),
    "docs/reference.md": ("docs/reference.html", "Fuji on one page"),
    "tracks/robotics/README.md": ("tracks/robotics.html", "Robotics track"),
    "tracks/engineering/README.md": ("tracks/engineering.html", "Engineering track"),
    "tracks/crypto/README.md": ("tracks/crypto.html", "Crypto track"),
    "tracks/finance/README.md": ("tracks/finance.html", "Finance track"),
    "docs/goals.md": ("docs/goals.html", "Goals and limits"),
    "CHANGELOG.md": ("docs/changelog.html", "What changed in each version"),
}

# Addresses published before version 2.1.0 → where they are now, so old links
# keep working. "#ex=" is a link to one example of the Playground.
REDIRECTS = {
    "experimente.html": "try.html",
    "experimente.html#ex=ola": "try.html#ex=hello",
    "experimente.html#ex=ir-ao-alvo": "try.html#ex=go-to-target",
    "experimente.html#ex=seguir-parede": "try.html#ex=follow-wall",
    "experimente.html#ex=aquecedor": "try.html#ex=water-heater",
    "experimente.html#ex=piloto-automatico": "try.html#ex=cruise-control",
    "experimente.html#ex=comando-assinado": "try.html#ex=signed-command",
    "experimente.html#ex=cobranca": "try.html#ex=billing",
    "experimente.html#ex=emprestimo": "try.html#ex=loan",
    "experimente.html#ex=pinos-raspberry": "try.html#ex=raspberry-pins",
    "docs/primeiros-passos.html": "docs/getting-started.html",
    "docs/referencia.html": "docs/reference.html",
    "docs/objetivos.html": "docs/goals.html",
    "docs/mudancas.html": "docs/changelog.html",
    "trilhas/robotica.html": "tracks/robotics.html",
    "trilhas/engenharia.html": "tracks/engineering.html",
    "trilhas/criptografia.html": "tracks/crypto.html",
    "trilhas/financeiro.html": "tracks/finance.html",
}


def _anchor(text: str, separator: str) -> str:
    """Same anchor as GitHub: lowercase, no punctuation, a space becomes '-'."""
    text = re.sub(r"<[^>]+>", "", text).strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def _link(href: str, source: str, page_path: str) -> str:
    """Turns a link to a .md into a page of the site; the rest of the repository goes to GitHub."""
    if re.match(r"^[a-z]+:|^#|^mailto:", href):
        return href
    path, _, anchor = href.partition("#")
    target = os.path.normpath(os.path.join(os.path.dirname(source), path)).replace("\\", "/")
    suffix = f"#{anchor}" if anchor else ""
    if target in DOCS:
        return _relative(page_path, DOCS[target][0]) + suffix
    if target == "README.md" and not anchor:
        # With an anchor it goes on to GitHub: the section exists in the README,
        # not on the home page.
        return _relative(page_path, "index.html")
    kind = "tree" if not os.path.splitext(target)[1] else "blob"
    return f"{GITHUB}/{kind}/master/{target}{suffix}"


def _relative(from_page: str, to_page: str) -> str:
    return os.path.relpath(to_page, os.path.dirname(from_page) or ".").replace("\\", "/")


def doc_html(source: str, page_path: str) -> tuple[str, str]:
    text = (ROOT / source).read_text(encoding="utf-8")
    md = markdown.Markdown(extensions=["fenced_code", "tables", "toc", "sane_lists"],
                           extension_configs={"toc": {"slugify": _anchor}})
    body = md.convert(text)
    body = re.sub(r'href="([^"]+)"', lambda m: f'href="{html.escape(_link(html.unescape(m.group(1)), source, page_path))}"', body)
    body = re.sub(r'src="([^"]+)"', lambda m: f'src="{html.escape(_link(html.unescape(m.group(1)), source, page_path).replace("/blob/", "/raw/"))}"', body)
    # A ```fuji block gets colors and the button that opens it in the Playground
    body = re.sub(
        r'<pre><code class="language-fuji">(.*?)</code></pre>',
        lambda m: _fuji_block(html.unescape(m.group(1))), body, flags=re.S)
    title = re.search(r"<h1[^>]*>(.*?)</h1>", body, re.S)
    title = html.unescape(re.sub(r"<[^>]+>", "", title.group(1))).strip() if title else DOCS[source][1]
    return title, body


def _fuji_block(code: str) -> str:
    return f'<pre class="code fuji"><code>{highlight(code.rstrip())}</code></pre>'


# ── Shared template ──────────────────────────────────────────────────────────

FONTS = ("https://fonts.googleapis.com/css2?family=B612:ital,wght@0,400;0,700;1,400"
         "&family=Atkinson+Hyperlegible+Mono:wght@400;700&display=swap")
KANJI_FONT = "https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@700&text=%E5%AF%8C%E5%A3%AB&display=swap"

MENU = [
    ("try.html", "Playground"),
    ("docs/getting-started.html", "Documentation"),
    ("tracks/robotics.html", "Tracks"),
]


def page(page_path: str, title: str, body: str, active: str = "", css_class: str = "",
         scripts: tuple[str, ...] = (), description: str = "") -> str:
    root = _relative(page_path, "index.html").removesuffix("index.html") or "./"
    items = "".join(
        f'<a href="{root}{href}"{" aria-current=\"page\"" if active == name else ""}>{name}</a>'
        for href, name in MENU)
    js = "".join(f'<script src="{root}{_v(s)}" defer></script>' for s in scripts)
    description = description or ("Fuji: a friendly programming language that understands units and "
                                  "explains every error. Robotics, engineering, crypto and finance.")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description)}">
<link rel="icon" href="{root}{_v("fuji.svg")}" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS}">
<link rel="stylesheet" href="{KANJI_FONT}">
<link rel="stylesheet" href="{root}{_v("style.css")}">
{js}
</head>
<body class="{css_class}" data-root="{root}">
<a class="skip" href="#content">Skip to the content</a>
<header class="top">
  <a class="brand" href="{root}index.html"><span class="kanji" lang="ja">富士</span> Fuji</a>
  <nav aria-label="Main">{items}<a href="{GITHUB}">GitHub</a></nav>
</header>
<main id="content">
{body}
</main>
<footer class="bottom">
  <p>Fuji {VERSION}. Open source, Apache 2.0 license. <a href="{GITHUB}">Code on GitHub</a>,
  <a href="{root}docs/changelog.html">what changed</a>,
  <a href="{GITHUB}/issues">report a problem</a>.
  Fuji is for sale: <a href="{GITHUB}#for-sale">see the details</a>.</p>
</footer>
</body>
</html>
"""


# ── Home ─────────────────────────────────────────────────────────────────────

HERO = """let speed = 2 m/s
let time = 3 s
print(speed * time)"""

ERROR = """let distance = 2 m
let time = 3 s
print(distance + time)"""

# (track, sentence, hidden prelude, code shown, page)
TRACKS = [
    ("Robotics",
     "A simulated two-wheeled robot, with a distance sensor, crashes and a target. "
     "You watch the animated path in the browser. The same way of writing drives "
     "the Raspberry Pi pins and an Arduino over USB.",
     "import fuji.robot as robot\nlet arena = robot.arena(3 m, 2 m)\n",
     "let r = robot.robot(arena, 0.5 m, 1 m, 0 deg)\n"
     "r.wheels(0.3 m/s, 0.3 m/s)\n"
     "r.step(1 s)\n"
     "print(r.x, r.distance())",
     "tracks/robotics.html"),
    ("Engineering",
     "Cars, drones, machines and energy. Fuji checks the units before running, "
     "converts them for you and comes with a PID controller.",
     "import fuji.units\n",
     "let heat = 1.5 kg * 4186 J/(1 kg * 1 K) * (100 °C - 22 °C)\n"
     "let time = heat / 2 kW\n"
     "print(time.to(\"min\"))",
     "tracks/engineering.html"),
    ("Crypto",
     "For connected systems: hashes, signed commands that the robot checks before "
     "obeying, key pair signatures and AES-256 encryption.",
     "import fuji.crypto as crypto\n"
     "let KEY = \"3f9c2a7d4b1e8f60a5c3d9e2b7f41806c2e9a3d5f7b1c4e8a6d2f9b3e5c7a1d4\"\n",
     "let signature = crypto.sign(\"move 2 m\", KEY)\n"
     "print(crypto.check_signature(\"move 2 m\", signature, KEY))\n"
     "print(crypto.check_signature(\"move 9 m\", signature, KEY))",
     "tracks/crypto.html"),
    ("Finance",
     "For systems that handle money: cents that never disappear, interest and "
     "installments, a ledger, and Brazil's Pix, boleto, CPF, CNPJ and business days.",
     "import fuji.finance as fin\n",
     "let bill = fin.money(\"100.00\", \"USD\")\n"
     "print(bill.split(3))\n"
     "print(fin.rate(2, \"month\").to(\"year\"))",
     "tracks/finance.html"),
]

INSTALL = [
    ("windows", "Windows",
     "irm https://raw.githubusercontent.com/NovaDev27/fuji/master/install.ps1 | iex",
     "Open PowerShell (Start menu, type PowerShell), paste this and press Enter. "
     "It does not ask for administrator rights."),
    ("unix", "macOS and Linux",
     "curl -fsSL https://raw.githubusercontent.com/NovaDev27/fuji/master/install.sh | sh",
     "Paste this in the terminal. It also works on a Raspberry Pi with the 64-bit "
     "system. Then open a new terminal."),
]


def home_page() -> str:
    ok, result = run_fuji(HERO)
    if not ok:
        raise SystemExit(f"The first example on the home page gave an error:\n{result}")
    ok, error = run_fuji(ERROR)
    if ok or "FUJI ERROR — Units" not in error:
        raise SystemExit(f"The home page example that should give a units error printed:\n{error}")
    track_rows = []
    for name, sentence, prelude, code, page_path in TRACKS:
        ok, output = run_fuji(prelude + code)
        if not ok:
            raise SystemExit(f"The example of the {name} track gave an error:\n{output}")
        track_rows.append(f"""
<article class="track">
  <div class="track-text">
    <h3><a href="{page_path}">{name}</a></h3>
    <p>{sentence}</p>
    <p><a href="{page_path}">Open the {name} track</a></p>
  </div>
  <div class="track-code">
    <pre class="code fuji"><code>{highlight(code)}</code></pre>
    <pre class="output" aria-label="Output"><code>{html.escape(output)}</code></pre>
  </div>
</article>""")
    tabs = "".join(
        f'<button type="button" role="tab" id="tab-{key}" aria-controls="panel-{key}" '
        f'aria-selected="{"true" if i == 0 else "false"}" tabindex="{0 if i == 0 else -1}">{name}</button>'
        for i, (key, name, *_rest) in enumerate(INSTALL))
    panels = "".join(f"""
<div class="panel" role="tabpanel" id="panel-{key}" aria-labelledby="tab-{key}"{"" if i == 0 else " hidden"}>
  <p>{explanation}</p>
  <div class="command"><pre><code>{html.escape(cmd)}</code></pre>
  <button type="button" class="copy" data-copy="{html.escape(cmd)}">Copy</button></div>
</div>""" for i, (key, _name, cmd, explanation) in enumerate(INSTALL))

    body = f"""
<section class="hero graph-paper">
  <div class="hero-text">
    <h1>The language that understands physics.</h1>
    <p class="lead">A friendly language for your first programs, from <code>print</code>
    to robots. The unit is part of the number: meters divided by seconds become a speed,
    and meters plus seconds is an error, explained before the program runs.</p>
    <p class="actions"><a class="button" href="try.html">Run it in the browser</a>
    <a class="button secondary" href="#install">Install</a></p>
  </div>
  <figure class="hero-code" aria-label="Example of Fuji code and its result">
    <pre class="code fuji"><code>{highlight(HERO)}</code></pre>
    <div class="result"><span class="result-value">{html.escape(result)}</span>
      <svg class="dimension" viewBox="0 0 300 28" preserveAspectRatio="none" aria-hidden="true">
        <line class="dimension-end" x1="1" y1="0" x2="1" y2="28"/>
        <line class="dimension-end" x1="299" y1="0" x2="299" y2="28"/>
        <line class="dimension-line" x1="2" y1="14" x2="298" y2="14"/>
        <path class="dimension-arrow" d="M2 14 L14 9 L14 19 Z"/>
        <path class="dimension-arrow" d="M298 14 L286 9 L286 19 Z"/>
      </svg>
      <figcaption>2 m/s for 3 s: Fuji does the math with the units and answers in meters.</figcaption>
    </div>
  </figure>
</section>

<section class="section teaching-error">
  <h2>Errors tell you what to do</h2>
  <p>Adding a distance to a time makes no sense in physics. In almost every
  language this goes unnoticed and becomes a wrong number. Fuji stops before
  running and says what happened:</p>
  <pre class="code fuji"><code>{highlight(ERROR)}</code></pre>
  <pre class="output error" aria-label="Output"><code>{html.escape(error)}</code></pre>
</section>

<section class="section">
  <h2>Four tracks to start with</h2>
  <p>Each track has programs that run, tests and what to do next.
  The code below is real, and the output next to it is what Fuji {VERSION} prints.</p>
  {"".join(track_rows)}
</section>

<section class="section" id="install">
  <h2>Install</h2>
  <p>You do not need Python. One command downloads Fuji, checks the file's
  SHA-256 and adds the <code>fuji</code> command to your terminal.</p>
  <div class="tabs" role="tablist" aria-label="System">{tabs}</div>
  {panels}
  <p>Then check it with <code>fuji --version</code> and run <code>fuji examples</code>
  to copy the example programs and the tracks to your folder. All versions are on the
  <a href="{GITHUB}/releases">releases page</a>, and other ways to install are in the
  <a href="{GITHUB}#install">README</a>.</p>
</section>

<section class="section limits">
  <h2>What Fuji does not do yet</h2>
  <ul>
    <li>The robot is simulated, with ideal physics: no sensor noise, no slipping.</li>
    <li>It does not run on microcontrollers and is not real time.</li>
    <li>The Raspberry Pi pins and the Arduino were tested on simulated boards,
    not on a physical board yet.</li>
  </ul>
  <p><a href="docs/goals.html">The goals and limits of each track</a></p>
</section>
"""
    return page("index.html", "Fuji — the language that understands physics", body,
                css_class="home", scripts=("home.js",))


# ── Playground ───────────────────────────────────────────────────────────────

HELLO = """// Change the numbers and press Run (or Ctrl+Enter).
import fuji.units

let distance = 100 m
let time = 9.58 s
let speed = distance / time

print("Bolt's speed: {speed}")
print("In km/h: {speed.to("km/h")}")

// Remove the slashes from the line below to see Fuji explain an error:
// print(distance + time)
"""

# (key, name in the menu, file or text)
EXAMPLES = [
    ("hello", "Hello, units", HELLO),
    ("go-to-target", "Robotics: go to the target", "tracks/robotics/examples/go-to-target.fj"),
    ("follow-wall", "Robotics: follow the wall", "tracks/robotics/examples/follow-wall.fj"),
    ("water-heater", "Engineering: water heater", "tracks/engineering/examples/water-heater.fj"),
    ("cruise-control", "Engineering: cruise control", "tracks/engineering/examples/cruise-control.fj"),
    ("signed-command", "Crypto: signed command", "tracks/crypto/examples/signed-command.fj"),
    ("billing", "Finance: Pix and boleto", "tracks/finance/examples/billing.fj"),
    ("loan", "Finance: loan", "tracks/finance/examples/loan.fj"),
    ("raspberry-pins", "Raspberry Pi (simulated)", "tracks/robotics/examples/raspberry-pins.fj"),
]


def examples_json() -> str:
    """The examples of the Playground. Each one is run first, in a temporary
    folder: the build stops if any of them gives an error."""
    items = []
    before = os.getcwd()
    for key, name, source in EXAMPLES:
        code = source if "\n" in source else (ROOT / source).read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as folder:
            os.chdir(folder)
            try:
                ok, output = run_fuji(code)
            finally:
                os.chdir(before)
        if not ok:
            raise SystemExit(f"The Playground example '{key}' gave an error:\n{output}")
        items.append({"key": key, "name": name, "code": code})
    # "<\/" so that no example can close the <script> it is in
    return json.dumps(items, ensure_ascii=False).replace("</", "<\\/")


def playground_page() -> str:
    options = "".join(f'<option value="{k}">{html.escape(n)}</option>' for k, n, _ in EXAMPLES)
    body = f"""
<section class="playground graph-paper">
  <h1>Playground</h1>
  <p class="lead">Fuji {VERSION} runs right here in the browser, with nothing to install.
  Choose an example or write your own.</p>
  <div class="toolbar">
    <label>Example <select id="example">{options}</select></label>
    <button type="button" class="button" id="run" disabled>Run</button>
    <button type="button" class="button secondary" id="stop" disabled>Stop</button>
    <span class="status" id="status" role="status">Loading Fuji…</span>
  </div>
  <div class="workspace">
    <div class="editor">
      <div class="line-numbers" id="line-numbers" aria-hidden="true"></div>
      <textarea id="code" spellcheck="false" autocapitalize="off" autocomplete="off"
        aria-label="Fuji code" wrap="off"></textarea>
    </div>
    <div class="terminal">
      <div class="terminal-top"><span>Output</span>
        <button type="button" class="clear" id="clear">Clear</button></div>
      <pre id="output" aria-live="polite" tabindex="0"></pre>
    </div>
  </div>
  <section class="animation" id="animation" hidden>
    <h2 id="animation-title">Robot animation</h2>
    <iframe id="animation-frame" title="Robot animation" sandbox="allow-scripts"></iframe>
  </section>
  <p class="note">The first time, the browser downloads about 6 MB (the Python that runs
  Fuji); after that it is saved. <code>input()</code> and real boards only work
  in the installed Fuji.</p>
</section>
<script>window.FUJI_EXAMPLES = {examples_json()};
window.FUJI_PYODIDE = {json.dumps(PYODIDE)};
window.FUJI_WORKER = {json.dumps(_v("fuji-worker.js"))};
window.FUJI_ZIP = {json.dumps(_v("fuji.zip"))};</script>
"""
    return page("try.html", "Try Fuji in the browser", body,
                active="Playground", css_class="playground-page", scripts=("try.js",),
                description="Run the Fuji language in the browser, with nothing to install.")


# ── Documentation ────────────────────────────────────────────────────────────

def doc_page(source: str, page_path: str) -> str:
    title, body = doc_html(source, page_path)
    root = _relative(page_path, "index.html").removesuffix("index.html") or "./"
    menu = "".join(
        f'<li><a href="{root}{d}"{" aria-current=\"page\"" if d == page_path else ""}>{name}</a></li>'
        for d, name in DOCS.values())
    body = f"""
<div class="docs">
  <nav class="docs-menu" aria-label="Documentation"><ul>{menu}</ul></nav>
  <article class="docs-text">
    {body}
    <p class="edit"><a href="{GITHUB}/blob/master/{source}">See this text on GitHub</a></p>
  </article>
</div>
"""
    active = "Tracks" if page_path.startswith("tracks/") else "Documentation"
    return page(page_path, f"{title} — Fuji", body, active=active, css_class="docs-page",
                scripts=("docs.js",))


# ── Old addresses ────────────────────────────────────────────────────────────

def redirect_page(old: str) -> str:
    """A tiny page that sends an old address to the new one. The script keeps
    what comes after the '#' (the code of a shared link); without JavaScript,
    the meta refresh and the link still work."""
    new = _relative(old, REDIRECTS[old])
    hashes = {o.partition("#")[2]: n.partition("#")[2]
              for o, n in REDIRECTS.items() if o.startswith(old + "#")}
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>This page has moved — Fuji</title>
<script>(function () {{
  const hashes = {json.dumps(hashes)}, hash = location.hash.slice(1);
  location.replace({json.dumps(new)} + location.search + (hash ? "#" + (hashes[hash] || hash) : ""));
}})();</script>
<meta http-equiv="refresh" content="1; url={new}">
<link rel="canonical" href="{new}">
</head>
<body>
<p>This page has moved: <a href="{new}">open the new page</a>.</p>
</body>
</html>
"""


# ── Putting it together ──────────────────────────────────────────────────────

def zip_fuji(target: Path) -> None:
    """The whole fuji/ package, for Pyodide to unpack in the browser.
    Fixed date inside the zip: the same code gives the same file (and the same ?v=)."""
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for file in sorted((ROOT / "fuji").rglob("*.py")):
            info = zipfile.ZipInfo(file.relative_to(ROOT).as_posix(), date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, file.read_bytes())


def _v(name: str) -> str:
    """name?v=<fingerprint of the content>: people who already visited the site
    download the new version as soon as it changes, instead of keeping the old one."""
    file = OUTPUT / name
    if not file.exists():
        file = SITE / "static" / name
    return f"{name}?v={hashlib.sha256(file.read_bytes()).hexdigest()[:10]}"


def build() -> None:
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    shutil.copytree(SITE / "static", OUTPUT)
    (OUTPUT / ".nojekyll").write_text("", encoding="utf-8")

    def save(page_path: str, content: str) -> None:
        file = OUTPUT / page_path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content, encoding="utf-8")

    zip_fuji(OUTPUT / "fuji.zip")   # before the pages: they quote its ?v=
    save("index.html", home_page())
    save("try.html", playground_page())
    for source, (page_path, _name) in DOCS.items():
        save(page_path, doc_page(source, page_path))
    old_pages = [old for old in REDIRECTS if "#" not in old]
    for old in old_pages:
        save(old, redirect_page(old))
    pages = len(list(OUTPUT.rglob("*.html"))) - len(old_pages)
    print(f"Fuji {VERSION} website built in {OUTPUT} ({pages} pages, {len(old_pages)} redirects)")


def serve(port: int = 8027) -> None:
    import functools
    import http.server
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUTPUT))
    print(f"Serving at http://localhost:{port} (Ctrl+C to stop)")
    http.server.ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever()


if __name__ == "__main__":
    build()
    if "--serve" in sys.argv:
        serve()
