// Documentação: cada bloco de código Fuji ganha um link que abre ele no Experimente.
(function () {
  const raiz = document.body.dataset.raiz || "./";

  function base64url(texto) {
    const bytes = new TextEncoder().encode(texto);
    let bin = "";
    for (const b of bytes) bin += String.fromCharCode(b);
    return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }

  for (const pre of document.querySelectorAll(".docs-texto pre.codigo.fuji")) {
    const codigo = pre.innerText.replace(/\n$/, "");
    const link = document.createElement("a");
    link.className = "abrir-no-experimente";
    link.href = raiz + "experimente.html#c=" + base64url(codigo);
    link.textContent = "Abrir no Experimente";
    pre.appendChild(link);
  }
})();
