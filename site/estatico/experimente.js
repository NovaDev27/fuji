// Experimente: editor simples + a Fuji rodando num Web Worker.
(function () {
  const $ = (id) => document.getElementById(id);
  const codigo = $("codigo"), linhas = $("linhas"), saida = $("saida");
  const rodar = $("rodar"), parar = $("parar"), estado = $("estado"), exemplo = $("exemplo");
  const animacao = $("animacao"), quadro = $("animacao-quadro"), animTitulo = $("animacao-titulo");
  const exemplos = window.FUJI_EXEMPLOS || [];
  const GUARDADO = "fuji-experimente-codigo";

  let worker = null, pronta = false, rodando = false;

  // ── Editor ────────────────────────────────────────────────────────────────

  function numerar() {
    const n = codigo.value.split("\n").length;
    let txt = "";
    for (let i = 1; i <= n; i++) txt += i + "\n";
    linhas.textContent = txt;
    linhas.scrollTop = codigo.scrollTop;
  }

  function mostrarCodigo(texto) {
    codigo.value = texto;
    codigo.scrollTop = 0;
    numerar();
  }

  codigo.addEventListener("input", () => {
    numerar();
    if (exemplo.value) marcarExemplo("");
    try { localStorage.setItem(GUARDADO, codigo.value); } catch (_) {}
  });
  codigo.addEventListener("scroll", () => { linhas.scrollTop = codigo.scrollTop; });
  codigo.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
      e.preventDefault();
      executar();
    } else if (e.key === "Tab" && !e.shiftKey && !e.ctrlKey && !e.altKey) {
      // Tab põe 4 espaços. Esc e depois Tab sai do editor (padrão do teclado).
      if (codigo.dataset.sair === "1") { codigo.dataset.sair = ""; return; }
      e.preventDefault();
      codigo.setRangeText("    ", codigo.selectionStart, codigo.selectionEnd, "end");
      codigo.dispatchEvent(new Event("input"));
    } else if (e.key === "Escape") {
      codigo.dataset.sair = "1";
    }
  });

  exemplo.addEventListener("change", () => {
    const ex = exemplos.find((x) => x.chave === exemplo.value);
    if (ex) {
      mostrarCodigo(ex.codigo);
      try { localStorage.removeItem(GUARDADO); } catch (_) {}
      history.replaceState(null, "", "#ex=" + ex.chave);
    }
  });

  function lerBase64url(txt) {
    const bin = atob(txt.replace(/-/g, "+").replace(/_/g, "/"));
    return new TextDecoder().decode(Uint8Array.from(bin, (c) => c.charCodeAt(0)));
  }

  function inicial() {
    const hash = location.hash;
    if (hash.startsWith("#c=")) {
      try { return { texto: lerBase64url(hash.slice(3)) }; } catch (_) { /* segue */ }
    }
    if (hash.startsWith("#ex=")) {
      const ex = exemplos.find((x) => x.chave === hash.slice(4));
      if (ex) return { texto: ex.codigo, chave: ex.chave };
    }
    try {
      const guardado = localStorage.getItem(GUARDADO);
      if (guardado) return { texto: guardado };
    } catch (_) {}
    return { texto: exemplos[0].codigo, chave: exemplos[0].chave };
  }

  // ── Saída ─────────────────────────────────────────────────────────────────

  function escrever(texto, classe) {
    const span = document.createElement("span");
    if (classe) span.className = classe;
    span.textContent = texto + "\n";
    saida.appendChild(span);
    saida.scrollTop = saida.scrollHeight;
  }

  $("limpar").addEventListener("click", () => { saida.textContent = ""; });

  function mostrarEstado(texto, erro) {
    estado.textContent = texto;
    estado.classList.toggle("erro", !!erro);
  }

  function atualizarBotoes() {
    rodar.disabled = !pronta || rodando;
    parar.disabled = !rodando;
  }

  // ── Worker ────────────────────────────────────────────────────────────────

  function iniciarWorker() {
    pronta = false;
    worker = new Worker(window.FUJI_WORKER || "fuji-worker.js");
    worker.onmessage = (e) => {
      const m = e.data;
      if (m.tipo === "pronta") {
        pronta = true;
        window.FUJI_LIMITES = { usado: m.limite, padrao: m.padrao };
        mostrarEstado("Fuji " + m.versao + " pronta. Ctrl+Enter também roda.");
      } else if (m.tipo === "saida") {
        escrever(m.texto);
      } else if (m.tipo === "aviso") {
        escrever(m.texto, "aviso");
      } else if (m.tipo === "html") {
        escrever("A animação (" + m.nome + ") aparece logo abaixo.", "aviso");
        animTitulo.textContent = "Animação: " + m.nome;
        quadro.srcdoc = m.conteudo;
        animacao.hidden = false;
      } else if (m.tipo === "fim") {
        rodando = false;
        if (!m.ok && /ERRO FUJI — Recursão/.test(saida.textContent)) {
          escrever("No navegador a Fuji aguenta umas 450 chamadas uma dentro da outra. " +
                   "Instalada no computador, passa de 5 mil.", "aviso");
        }
        const s = (m.ms / 1000).toLocaleString("pt-BR", { maximumFractionDigits: 2 });
        mostrarEstado(m.ok ? "Terminou em " + s + " s." : "O programa parou com erro.", !m.ok);
      } else if (m.tipo === "falha") {
        rodando = false;
        if (!pronta) {
          mostrarEstado("Não deu para carregar a Fuji no navegador. Confira a internet e recarregue a página.", true);
        } else {
          escrever("A Fuji parou de um jeito inesperado no navegador: " + m.texto, "falhou");
          escrever("Se for recursão muito funda, o navegador aguenta menos que a Fuji instalada.", "aviso");
          mostrarEstado("Parou com erro.", true);
          reiniciar();
          return;
        }
      }
      atualizarBotoes();
    };
    worker.onerror = (e) => {
      rodando = false;
      escrever("O navegador interrompeu a Fuji: " + (e.message || "erro desconhecido"), "falhou");
      reiniciar();
    };
    worker.postMessage({
      tipo: "iniciar",
      pyodide: window.FUJI_PYODIDE,
      limiteRecursao: Number(new URLSearchParams(location.search).get("recursao")) || undefined,
      zip: new URL(window.FUJI_ZIP || "fuji.zip", location.href).href,
    });
    atualizarBotoes();
  }

  function reiniciar() {
    if (worker) worker.terminate();
    mostrarEstado("Recarregando a Fuji…");
    iniciarWorker();
  }

  function executar() {
    if (!pronta || rodando) return;
    rodando = true;
    saida.textContent = "";
    animacao.hidden = true;
    quadro.removeAttribute("srcdoc");
    mostrarEstado("Rodando…");
    atualizarBotoes();
    // No celular a saída fica embaixo do editor, fora da tela.
    if (window.matchMedia("(max-width: 900px)").matches) {
      const calmo = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      saida.parentElement.scrollIntoView({ block: "start", behavior: calmo ? "auto" : "smooth" });
    }
    worker.postMessage({ tipo: "rodar", codigo: codigo.value });
  }

  rodar.addEventListener("click", executar);
  parar.addEventListener("click", () => {
    rodando = false;
    escrever("Parado.", "aviso");
    reiniciar();
  });

  function carregarDoEndereco() {
    const comeco = inicial();
    mostrarCodigo(comeco.texto);
    marcarExemplo(comeco.chave || "");
  }

  // Código guardado ou vindo da documentação não é nenhum dos exemplos:
  // o seletor diz isso em vez de mostrar o nome de um exemplo que não está ali.
  function marcarExemplo(chave) {
    let seu = exemplo.querySelector('option[value=""]');
    if (!chave && !seu) {
      seu = new Option("Seu código", "");
      seu.disabled = true;
      exemplo.prepend(seu);
    }
    exemplo.value = chave;
  }

  // Link para outro exemplo com a página já aberta só muda o #: o navegador
  // não recarrega, então o editor precisa ouvir a troca.
  window.addEventListener("hashchange", carregarDoEndereco);
  carregarDoEndereco();
  iniciarWorker();
})();
