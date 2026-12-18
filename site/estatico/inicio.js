// Página inicial: abas de instalação e botão de copiar o comando.
(function () {
  const abas = Array.from(document.querySelectorAll('.abas [role="tab"]'));

  function escolher(aba, focar) {
    for (const a of abas) {
      const ativa = a === aba;
      a.setAttribute("aria-selected", String(ativa));
      a.tabIndex = ativa ? 0 : -1;
      document.getElementById(a.getAttribute("aria-controls")).hidden = !ativa;
    }
    if (focar) aba.focus();
  }

  abas.forEach((aba, i) => {
    aba.addEventListener("click", () => escolher(aba, false));
    aba.addEventListener("keydown", (e) => {
      const passo = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      if (passo) {
        e.preventDefault();
        escolher(abas[(i + passo + abas.length) % abas.length], true);
      }
    });
  });

  // Quem chega pelo Mac ou Linux já vê o comando certo.
  const plataforma = (navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || "";
  if (abas.length > 1 && !/win/i.test(plataforma)) escolher(abas[1], false);

  for (const botao of document.querySelectorAll(".copiar")) {
    botao.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(botao.dataset.copiar);
        botao.textContent = "Copiado";
      } catch (_) {
        botao.textContent = "Selecione e copie";
      }
      setTimeout(() => { botao.textContent = "Copiar"; }, 2000);
    });
  }
})();
