// Documentation: each block of Fuji code gets a link that opens it in the Playground.
(function () {
  const root = document.body.dataset.root || "./";

  function base64url(text) {
    const bytes = new TextEncoder().encode(text);
    let bin = "";
    for (const b of bytes) bin += String.fromCharCode(b);
    return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }

  for (const pre of document.querySelectorAll(".docs-text pre.code.fuji")) {
    const code = pre.innerText.replace(/\n$/, "");
    const link = document.createElement("a");
    link.className = "open-in-playground";
    link.href = root + "try.html#c=" + base64url(code);
    link.textContent = "Open in the Playground";
    pre.appendChild(link);
  }
})();
