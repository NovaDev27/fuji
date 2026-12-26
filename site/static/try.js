// Playground: a simple editor + Fuji running in a Web Worker.
(function () {
  const $ = (id) => document.getElementById(id);
  const code = $("code"), lineNumbers = $("line-numbers"), output = $("output");
  const runButton = $("run"), stopButton = $("stop"), status = $("status"), picker = $("example");
  const animation = $("animation"), frame = $("animation-frame"), animationTitle = $("animation-title");
  const examples = window.FUJI_EXAMPLES || [];
  const SAVED = "fuji-playground-code";

  let worker = null, ready = false, running = false;

  // ── Editor ────────────────────────────────────────────────────────────────

  function numberLines() {
    const n = code.value.split("\n").length;
    let text = "";
    for (let i = 1; i <= n; i++) text += i + "\n";
    lineNumbers.textContent = text;
    lineNumbers.scrollTop = code.scrollTop;
  }

  function showCode(text) {
    code.value = text;
    code.scrollTop = 0;
    numberLines();
  }

  code.addEventListener("input", () => {
    numberLines();
    if (picker.value) markExample("");
    try { localStorage.setItem(SAVED, code.value); } catch (_) {}
  });
  code.addEventListener("scroll", () => { lineNumbers.scrollTop = code.scrollTop; });
  code.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
      e.preventDefault();
      run();
    } else if (e.key === "Tab" && !e.shiftKey && !e.ctrlKey && !e.altKey) {
      // Tab adds 4 spaces. Esc and then Tab leaves the editor (keyboard standard).
      if (code.dataset.leave === "1") { code.dataset.leave = ""; return; }
      e.preventDefault();
      code.setRangeText("    ", code.selectionStart, code.selectionEnd, "end");
      code.dispatchEvent(new Event("input"));
    } else if (e.key === "Escape") {
      code.dataset.leave = "1";
    }
  });

  picker.addEventListener("change", () => {
    const ex = examples.find((x) => x.key === picker.value);
    if (ex) {
      showCode(ex.code);
      try { localStorage.removeItem(SAVED); } catch (_) {}
      history.replaceState(null, "", "#ex=" + ex.key);
    }
  });

  function readBase64url(text) {
    const bin = atob(text.replace(/-/g, "+").replace(/_/g, "/"));
    return new TextDecoder().decode(Uint8Array.from(bin, (c) => c.charCodeAt(0)));
  }

  function startingCode() {
    const hash = location.hash;
    if (hash.startsWith("#c=")) {
      try { return { text: readBase64url(hash.slice(3)) }; } catch (_) { /* go on */ }
    }
    if (hash.startsWith("#ex=")) {
      const ex = examples.find((x) => x.key === hash.slice(4));
      if (ex) return { text: ex.code, key: ex.key };
    }
    try {
      const saved = localStorage.getItem(SAVED);
      if (saved) return { text: saved };
    } catch (_) {}
    return { text: examples[0].code, key: examples[0].key };
  }

  // ── Output ────────────────────────────────────────────────────────────────

  function write(text, className) {
    const span = document.createElement("span");
    if (className) span.className = className;
    span.textContent = text + "\n";
    output.appendChild(span);
    output.scrollTop = output.scrollHeight;
  }

  $("clear").addEventListener("click", () => { output.textContent = ""; });

  function showStatus(text, isError) {
    status.textContent = text;
    status.classList.toggle("error", !!isError);
  }

  function updateButtons() {
    runButton.disabled = !ready || running;
    stopButton.disabled = !running;
  }

  // ── Worker ────────────────────────────────────────────────────────────────

  function startWorker() {
    ready = false;
    worker = new Worker(window.FUJI_WORKER || "fuji-worker.js");
    worker.onmessage = (e) => {
      const m = e.data;
      if (m.kind === "ready") {
        ready = true;
        window.FUJI_LIMITS = { used: m.limit, standard: m.standard };
        showStatus("Fuji " + m.version + " is ready. Ctrl+Enter also runs.");
      } else if (m.kind === "output") {
        write(m.text);
      } else if (m.kind === "notice") {
        write(m.text, "notice");
      } else if (m.kind === "html") {
        write("The animation (" + m.name + ") is just below.", "notice");
        animationTitle.textContent = "Animation: " + m.name;
        frame.srcdoc = m.content;
        animation.hidden = false;
      } else if (m.kind === "done") {
        running = false;
        if (!m.ok && /FUJI ERROR — Recursion/.test(output.textContent)) {
          write("In the browser, Fuji handles about 450 calls one inside the other. " +
                "Installed on your computer, it goes past 5 thousand.", "notice");
        }
        const s = (m.ms / 1000).toLocaleString("en-US", { maximumFractionDigits: 2 });
        showStatus(m.ok ? "Finished in " + s + " s." : "The program stopped with an error.", !m.ok);
      } else if (m.kind === "failure") {
        running = false;
        if (!ready) {
          showStatus("Could not load Fuji in the browser. Check your internet connection and reload the page.", true);
        } else {
          write("Fuji stopped in an unexpected way in the browser: " + m.text, "failed");
          write("If it was a very deep recursion, the browser handles less than the installed Fuji.", "notice");
          showStatus("Stopped with an error.", true);
          restart();
          return;
        }
      }
      updateButtons();
    };
    worker.onerror = (e) => {
      running = false;
      write("The browser interrupted Fuji: " + (e.message || "unknown error"), "failed");
      restart();
    };
    worker.postMessage({
      kind: "start",
      pyodide: window.FUJI_PYODIDE,
      recursionLimit: Number(new URLSearchParams(location.search).get("recursion")) || undefined,
      zip: new URL(window.FUJI_ZIP || "fuji.zip", location.href).href,
    });
    updateButtons();
  }

  function restart() {
    if (worker) worker.terminate();
    showStatus("Reloading Fuji…");
    startWorker();
  }

  function run() {
    if (!ready || running) return;
    running = true;
    output.textContent = "";
    animation.hidden = true;
    frame.removeAttribute("srcdoc");
    showStatus("Running…");
    updateButtons();
    // On a phone the output is below the editor, off the screen.
    if (window.matchMedia("(max-width: 900px)").matches) {
      const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      output.parentElement.scrollIntoView({ block: "start", behavior: calm ? "auto" : "smooth" });
    }
    worker.postMessage({ kind: "run", code: code.value });
  }

  runButton.addEventListener("click", run);
  stopButton.addEventListener("click", () => {
    running = false;
    write("Stopped.", "notice");
    restart();
  });

  function loadFromAddress() {
    const start = startingCode();
    showCode(start.text);
    markExample(start.key || "");
  }

  // Saved code, or code that came from the documentation, is not one of the
  // examples: the picker says so instead of showing the name of another one.
  function markExample(key) {
    let yours = picker.querySelector('option[value=""]');
    if (!key && !yours) {
      yours = new Option("Your code", "");
      yours.disabled = true;
      picker.prepend(yours);
    }
    picker.value = key;
  }

  // A link to another example with the page already open only changes the #: the
  // browser does not reload, so the editor has to listen for the change.
  window.addEventListener("hashchange", loadFromAddress);
  loadFromAddress();
  startWorker();
})();
