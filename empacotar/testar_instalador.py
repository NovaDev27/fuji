"""
empacotar/testar_instalador.py — testa o instalador de dois cliques (Windows).

    python empacotar/testar_instalador.py            # num canto separado do registro
    python empacotar/testar_instalador.py --de-verdade   # PATH e Menu Iniciar reais (só no CI)

Sem --de-verdade, usa FUJI_INSTALADOR_TESTE: a Fuji, o PATH e o Menu Iniciar
de quem está rodando o teste não mudam.
"""
import os
import subprocess
import sys
import tempfile
import uuid
import winreg
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construir  # noqa: E402
import instalador  # noqa: E402

DE_VERDADE = "--de-verdade" in sys.argv
MARCA = "FujiInstaladorTeste-" + uuid.uuid4().hex[:8]
PREFIXO = "" if DE_VERDADE else rf"Software\{MARCA}" + "\\"
APPS = PREFIXO + r"Software\Microsoft\Windows\CurrentVersion\Uninstall\Fuji"
CLASSES = PREFIXO + r"Software\Classes"
AMBIENTE = PREFIXO + "Environment"

falhas: list[str] = []


def conferir(ok: bool, nome: str, detalhe: object = "") -> None:
    print(("ok     " if ok else "FALHOU ") + nome)
    if not ok:
        falhas.append(nome)
        print(f"       {detalhe}")


def ler(chave: str, nome: str = ""):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, chave) as k:
            return winreg.QueryValueEx(k, nome)[0]
    except FileNotFoundError:
        return None


def apagar_chave(chave: str) -> None:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, chave) as k:
            filhas = [winreg.EnumKey(k, i) for i in range(winreg.QueryInfoKey(k)[0])]
    except FileNotFoundError:
        return
    for f in filhas:
        apagar_chave(chave + "\\" + f)
    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, chave)


def rodar(exe: Path, *args: str, log: Path) -> tuple[int, str]:
    env = dict(os.environ)
    env.pop("FUJI_INSTALADOR_TESTE", None)
    if not DE_VERDADE:
        env["FUJI_INSTALADOR_TESTE"] = MARCA
    log.unlink(missing_ok=True)
    r = subprocess.run([str(exe), "/quieto", f"/log={log}", *args], env=env, timeout=180)
    return r.returncode, log.read_text(encoding="utf-8") if log.exists() else ""


def testar(tmp: Path) -> None:
    setup = construir.SAIDA / instalador.nome_do_instalador()
    versao = construir.versao()
    log = tmp / "log.txt"
    destino = tmp / "Programas do João" / "Fuji"
    pasta = destino / "fuji"
    exe = pasta / "fuji.exe"
    menu = (Path(os.environ["APPDATA"]) / r"Microsoft\Windows\Start Menu\Programs" if DE_VERDADE
            else Path(str(destino) + "-menu")) / "Fuji.lnk"

    if not DE_VERDADE:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, AMBIENTE) as k:
            winreg.SetValueEx(k, "Path", 0, winreg.REG_EXPAND_SZ, r"%USERPROFILE%\bin;C:\outra coisa;")
    path_antes = ler(AMBIENTE, "Path")

    rc, saida = rodar(setup, f"/destino={destino}", log=log)
    conferir(rc == 0 and f"Fuji {versao} instalada" in saida, "instala", saida)
    (tmp / "ola.fj").write_text('print("Olá, " + "Fuji")\nprint(5 V * 2 A)\n', encoding="utf-8")
    r = subprocess.run([str(exe), "ola.fj"], cwd=tmp, capture_output=True)
    conferir(r.stdout.decode("utf-8").split("\n")[0].strip() == "Olá, Fuji", "a Fuji instalada roda um programa",
             r.stdout + r.stderr)
    path = ler(AMBIENTE, "Path") or ""
    conferir(path.startswith(path_antes or "") and path.count(str(pasta)) == 1,
             "PATH: entra uma vez e o resto fica igual (com %VARIÁVEIS%)", path)
    conferir(ler(APPS, "DisplayVersion") == versao and ler(APPS, "InstallLocation") == str(destino),
             "aparece em Aplicativos instalados")
    conferir(menu.is_file(), "atalho no Menu Iniciar", menu)
    conferir(ler(CLASSES + r"\.fj") == "Fuji.Programa"
             and "notepad" in ler(CLASSES + r"\Fuji.Programa\shell\open\command")
             and str(exe) in ler(CLASSES + r"\Fuji.Programa\shell\rodar\command"),
             "arquivos .fj: abrir no Bloco de Notas, rodar pelo botão direito")
    comando = ler(CLASSES + r"\Fuji.Programa\shell\rodar\command").replace("/k", "/c").replace("%1", str(tmp / "ola.fj"))
    r = subprocess.run(os.path.expandvars(comando), capture_output=True, stdin=subprocess.DEVNULL)
    conferir("Olá, Fuji" in r.stdout.decode("utf-8", "replace"), "o comando do botão direito roda (pasta com espaço e acento)",
             r.stdout + r.stderr)

    (pasta / "lixo-da-versao-velha.txt").write_text("x")
    rc, saida = rodar(setup, f"/destino={destino}", log=log)
    conferir(rc == 0 and not (pasta / "lixo-da-versao-velha.txt").exists(), "instalar por cima troca a pasta inteira", saida)
    conferir((ler(AMBIENTE, "Path") or "").count(str(pasta)) == 1, "instalar por cima não repete o PATH")

    # Fuji aberta: não troca, e a que estava continua funcionando.
    aberta = subprocess.Popen([str(exe)], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    aberta.stdout.readline()
    for nome, args in (("instalar", (setup, f"/destino={destino}")), ("desinstalar", (destino / "desinstalar.exe",))):
        rc, saida = rodar(*args, log=log)
        conferir(rc == 1 and "Feche os terminais" in saida and exe.is_file(), f"{nome} com a Fuji aberta: avisa e nada muda", saida)
    aberta.communicate(b"sair\n", timeout=20)
    sobras = [p.name for p in destino.iterdir()]
    conferir(sorted(sobras) == ["desinstalar.exe", "fuji"], "não sobra pasta temporária", sobras)

    alheia = tmp / "alheia"
    (alheia / "fuji").mkdir(parents=True)
    (alheia / "fuji" / "fotos.txt").write_text("minhas fotos")
    rc, saida = rodar(setup, f"/destino={alheia}", log=log)
    conferir(rc == 1 and (alheia / "fuji" / "fotos.txt").is_file() and "não é da Fuji" in saida,
             "pasta de outra coisa: recusa e não mexe", saida)
    rc, saida = rodar(setup, "/destino=" + os.environ["SYSTEMROOT"] + r"\System32\fuji-teste", log=log)
    admin = rc == 0      # o CI roda como administrador: lá a gravação passa
    conferir(admin or "não deixa gravar" in saida, "pasta proibida: explica", saida)
    if admin:
        rodar(Path(os.environ["SYSTEMROOT"]) / r"System32\fuji-teste\desinstalar.exe", log=log)
        rodar(setup, f"/destino={destino}", log=log)
    rc, _ = rodar(setup, "/nao-existe", log=log)
    conferir(rc == 1, "opção desconhecida sai com erro")

    (destino / "meu-programa.fj").write_text("print(1)")
    rc, saida = rodar(destino / "desinstalar.exe", log=log)
    conferir(rc == 0 and [p.name for p in destino.iterdir()] == ["meu-programa.fj"],
             "desinstala e deixa o arquivo da pessoa", [saida, [p.name for p in destino.iterdir()]])
    conferir((ler(AMBIENTE, "Path") or "").rstrip(";") == (path_antes or "").rstrip(";"), "PATH volta a ser o de antes",
             ler(AMBIENTE, "Path"))
    conferir(ler(APPS, "DisplayName") is None and ler(CLASSES + r"\.fj") is None
             and ler(CLASSES + r"\Fuji.Programa") is None and not menu.exists(), "não sobra registro nem atalho")

    (destino / "meu-programa.fj").unlink()
    rodar(setup, f"/destino={destino}", log=log)
    rc, saida = rodar(destino / "desinstalar.exe", log=log)
    conferir(rc == 0 and not destino.exists(), "desinstalar sem arquivos da pessoa apaga a pasta toda", saida)


def main() -> None:
    try:
        with tempfile.TemporaryDirectory() as base:
            testar(Path(base).resolve())
    finally:
        if not DE_VERDADE:
            apagar_chave(rf"Software\{MARCA}")
    print(f"\n{len(falhas)} falha(s)" + (": " + ", ".join(falhas) if falhas else ""))
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
