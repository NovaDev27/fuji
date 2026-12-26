// Roda a Fuji de verdade (o mesmo pacote Python da instalação) dentro do
// Pyodide, num Web Worker: a página não trava, e Parar é só matar o worker.

let py = null;
let criptoCarregada = false;
let rodada = 0;

const PRELUDIO = `
import builtins, sys
sys.path.insert(0, "/fuji-lang")
import os
os.environ["FUJI_LANG"] = "pt"          # o site está em português; vale antes do import
import fuji
from fuji.cli import run_source

def _sem_input(*args):
    raise RuntimeError(
        "\\n╔══ ERRO FUJI — Navegador ═══════════════════\\n"
        "║  input() ainda não funciona no navegador.\\n"
        "║  Dica: troque por um valor fixo (let nome = \\"Ana\\") ou rode na Fuji\\n"
        "║        instalada no seu computador.\\n"
        "╚═══════════════════════════════════════════")

builtins.input = _sem_input

# O aviso do OpenSSL velho do Pyodide não diz nada pra quem está aprendendo.
import warnings
warnings.filterwarnings("ignore", message=".*OpenSSL.*")

# Limite de recursão para o navegador. A pilha do navegador é bem menor que a
# do computador: com o limite da Fuji instalada (50 mil), uma recursão sem fim
# derrubava o Python inteiro em vez de dar o erro da Fuji. Medido no Chromium
# em 17/12/2026: 3000 aguenta, 4000 cai. 2500 dá umas 450 chamadas Fuji
# aninhadas, que sobram para os exercícios.
import fuji.interpreter as _fi
_LIMITE_PADRAO = sys.getrecursionlimit()
_fi._LIMITE_RECURSAO = LIMITE_NAVEGADOR
sys.setrecursionlimit(LIMITE_NAVEGADOR)
[fuji.__version__, _LIMITE_PADRAO]
`;

const RODAR = `
import glob, os
# Pasta limpa a cada rodada: o programa vê só os arquivos que ele mesmo criou.
_pasta = "/navegador"
os.makedirs(_pasta, exist_ok=True)
os.chdir(_pasta)
for _velho in os.listdir(_pasta):
    if os.path.isfile(_velho):
        os.remove(_velho)
_ok = run_source(_codigo, filename="programa.fj")
_htmls = []
for _arq in sorted(glob.glob("*.html")):
    with open(_arq, encoding="utf-8") as _f:
        _htmls.append([_arq, _f.read()])
[_ok, _htmls]
`;

self.onmessage = async (evento) => {
  const msg = evento.data;
  if (msg.tipo === "iniciar") {
    try {
      importScripts(msg.pyodide + "pyodide.js");
      py = await loadPyodide({ indexURL: msg.pyodide });
      const zip = await (await fetch(msg.zip)).arrayBuffer();
      py.unpackArchive(zip, "zip", { extractDir: "/fuji-lang" });
      const limite = msg.limiteRecursao || 2500;
      const [versao, padrao] = py.runPython(PRELUDIO.replace(/LIMITE_NAVEGADOR/g, String(limite))).toJs();
      py.setStdout({ batched: (t) => postMessage({ tipo: "saida", texto: t }) });
      py.setStderr({ batched: (t) => postMessage({ tipo: "saida", texto: t }) });
      postMessage({ tipo: "pronta", versao, limite, padrao });
    } catch (erro) {
      postMessage({ tipo: "falha", texto: String(erro && erro.message || erro) });
    }
    return;
  }

  if (msg.tipo === "rodar") {
    const inicio = performance.now();
    try {
      // AES e o par de chaves usam a biblioteca 'cryptography': só baixa quando precisa.
      if (!criptoCarregada && /criptografia|crypto/.test(msg.codigo) &&
          /cifrar|gerar_par|com_privada|com_publica|encrypt|decrypt|generate_pair|with_private|with_public/.test(msg.codigo)) {
        postMessage({ tipo: "aviso", texto: "Baixando a biblioteca de criptografia…" });
        await py.loadPackage("cryptography", { messageCallback: () => {}, errorCallback: () => {} });
        criptoCarregada = true;
      }
      rodada += 1;
      py.globals.set("_codigo", msg.codigo);
      py.globals.set("_rodada", rodada);
      const resultado = py.runPython(RODAR);
      const [ok, htmls] = resultado.toJs();
      resultado.destroy();
      for (const [nome, conteudo] of htmls) postMessage({ tipo: "html", nome, conteudo });
      postMessage({ tipo: "fim", ok, ms: performance.now() - inicio });
    } catch (erro) {
      postMessage({ tipo: "falha", texto: String(erro && erro.message || erro) });
    }
  }
};
