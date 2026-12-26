// Runs the real Fuji (the same Python package you install) inside Pyodide, in a
// Web Worker: the page never freezes, and Stop just ends the worker.

let py = null;
let cryptoNames = [];
let cryptoLoaded = false;

const PRELUDE = `
import builtins, sys
sys.path.insert(0, "/fuji-lang")
import fuji
from fuji.cli import run_source

def _no_input(*args):
    raise RuntimeError(
        "\\n╔══ FUJI ERROR — Browser ═══════════════════\\n"
        "║  input() does not work in the browser yet.\\n"
        "║  Tip: use a fixed value (let name = \\"Ana\\") or run it with Fuji\\n"
        "║       installed on your computer.\\n"
        "╚═══════════════════════════════════════════")

builtins.input = _no_input

# The warning about Pyodide's old OpenSSL means nothing to someone who is learning.
import warnings
warnings.filterwarnings("ignore", message=".*OpenSSL.*")

# Recursion limit for the browser. The browser's stack is much smaller than the
# computer's: with the limit of the installed Fuji (50 thousand), an endless
# recursion brought down all of Python instead of giving Fuji's error. Measured in
# Chromium on 2026-12-17: 3000 holds, 4000 crashes. 2500 gives about 450 nested
# Fuji calls, more than enough for the exercises.
import fuji.interpreter as _fi
_STANDARD_LIMIT = sys.getrecursionlimit()
_fi._RECURSION_LIMIT = BROWSER_LIMIT
sys.setrecursionlimit(BROWSER_LIMIT)

# The functions of fuji.crypto that need the 'cryptography' library, also under
# the names they had before version 2.0.
from fuji.legacy import FUNCTIONS as _OLD
_crypto = ["encrypt", "decrypt", "generate_pair", "with_private", "with_public"]
_crypto += [old for old, new in _OLD["crypto"].items() if any(name in new for name in _crypto)]
[fuji.__version__, _STANDARD_LIMIT, _crypto]
`;

const RUN = `
import glob, os
# A clean folder every run: the program only sees the files it created itself.
_folder = "/browser"
os.makedirs(_folder, exist_ok=True)
os.chdir(_folder)
for _old_file in os.listdir(_folder):
    if os.path.isfile(_old_file):
        os.remove(_old_file)
_ok = run_source(_code, filename="program.fj")
_htmls = []
for _file in sorted(glob.glob("*.html")):
    with open(_file, encoding="utf-8") as _f:
        _htmls.append([_file, _f.read()])
[_ok, _htmls]
`;

self.onmessage = async (event) => {
  const msg = event.data;
  if (msg.kind === "start") {
    try {
      importScripts(msg.pyodide + "pyodide.js");
      py = await loadPyodide({ indexURL: msg.pyodide });
      const zip = await (await fetch(msg.zip)).arrayBuffer();
      py.unpackArchive(zip, "zip", { extractDir: "/fuji-lang" });
      const limit = msg.recursionLimit || 2500;
      const [version, standard, names] = py.runPython(PRELUDE.replace(/BROWSER_LIMIT/g, String(limit))).toJs();
      cryptoNames = names;
      py.setStdout({ batched: (t) => postMessage({ kind: "output", text: t }) });
      py.setStderr({ batched: (t) => postMessage({ kind: "output", text: t }) });
      postMessage({ kind: "ready", version, limit, standard });
    } catch (error) {
      postMessage({ kind: "failure", text: String(error && error.message || error) });
    }
    return;
  }

  if (msg.kind === "run") {
    const start = performance.now();
    try {
      // AES and the key pair use the 'cryptography' library: download it only when needed.
      if (!cryptoLoaded && /cr[iy]pto/.test(msg.code) && cryptoNames.some((name) => msg.code.includes(name))) {
        postMessage({ kind: "notice", text: "Downloading the cryptography library…" });
        await py.loadPackage("cryptography", { messageCallback: () => {}, errorCallback: () => {} });
        cryptoLoaded = true;
      }
      py.globals.set("_code", msg.code);
      const result = py.runPython(RUN);
      const [ok, htmls] = result.toJs();
      result.destroy();
      for (const [name, content] of htmls) postMessage({ kind: "html", name, content });
      postMessage({ kind: "done", ok, ms: performance.now() - start });
    } catch (error) {
      postMessage({ kind: "failure", text: String(error && error.message || error) });
    }
  }
};
