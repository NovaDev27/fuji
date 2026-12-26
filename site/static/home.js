// Home page: the install tabs and the button that copies the command.
(function () {
  const tabs = Array.from(document.querySelectorAll('.tabs [role="tab"]'));

  function choose(tab, focus) {
    for (const t of tabs) {
      const active = t === tab;
      t.setAttribute("aria-selected", String(active));
      t.tabIndex = active ? 0 : -1;
      document.getElementById(t.getAttribute("aria-controls")).hidden = !active;
    }
    if (focus) tab.focus();
  }

  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => choose(tab, false));
    tab.addEventListener("keydown", (e) => {
      const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      if (step) {
        e.preventDefault();
        choose(tabs[(i + step + tabs.length) % tabs.length], true);
      }
    });
  });

  // People arriving on a Mac or Linux see the right command straight away.
  const platform = (navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || "";
  if (tabs.length > 1 && !/win/i.test(platform)) choose(tabs[1], false);

  for (const button of document.querySelectorAll(".copy")) {
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(button.dataset.copy);
        button.textContent = "Copied";
      } catch (_) {
        button.textContent = "Select and copy";
      }
      setTimeout(() => { button.textContent = "Copy"; }, 2000);
    });
  }
})();
