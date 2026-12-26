"""
packaging/check_installer.py — tests the two-click installer (Windows).

    python packaging/check_installer.py          # in a separate corner of the registry
    python packaging/check_installer.py --real   # real PATH and Start Menu (CI only)

Without --real it uses FUJI_INSTALLER_TEST: the Fuji, the PATH and the Start
Menu of the person running the test do not change.
"""
import os
import subprocess
import sys
import tempfile
import uuid
import winreg
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
import installer  # noqa: E402

REAL = "--real" in sys.argv
MARKER = "FujiInstallerTest-" + uuid.uuid4().hex[:8]
PREFIX = "" if REAL else rf"Software\{MARKER}" + "\\"
APPS = PREFIX + r"Software\Microsoft\Windows\CurrentVersion\Uninstall\Fuji"
CLASSES = PREFIX + r"Software\Classes"
ENVIRONMENT = PREFIX + "Environment"

failures: list[str] = []


def check(ok: bool, name: str, detail: object = "") -> None:
    print(("ok     " if ok else "FAILED ") + name)
    if not ok:
        failures.append(name)
        print(f"       {detail}")


def read(key: str, name: str = ""):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as k:
            return winreg.QueryValueEx(k, name)[0]
    except FileNotFoundError:
        return None


def delete_key(key: str) -> None:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as k:
            children = [winreg.EnumKey(k, i) for i in range(winreg.QueryInfoKey(k)[0])]
    except FileNotFoundError:
        return
    for c in children:
        delete_key(key + "\\" + c)
    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key)


def run(exe: Path, *args: str, log: Path) -> tuple[int, str]:
    env = dict(os.environ)
    env.pop("FUJI_INSTALLER_TEST", None)
    if not REAL:
        env["FUJI_INSTALLER_TEST"] = MARKER
    log.unlink(missing_ok=True)
    r = subprocess.run([str(exe), "/quiet", f"/log={log}", *args], env=env, timeout=180)
    return r.returncode, log.read_text(encoding="utf-8") if log.exists() else ""


def run_checks(tmp: Path) -> None:
    setup = build.OUTPUT / installer.installer_name()
    version = build.version()
    log = tmp / "log.txt"
    destination = tmp / "Programs of Zoë" / "Fuji"
    folder = destination / "fuji"
    exe = folder / "fuji.cmd"
    menu = (Path(os.environ["APPDATA"]) / r"Microsoft\Windows\Start Menu\Programs" if REAL
            else Path(str(destination) + "-menu")) / "Fuji.lnk"

    if not REAL:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, ENVIRONMENT) as k:
            winreg.SetValueEx(k, "Path", 0, winreg.REG_EXPAND_SZ, r"%USERPROFILE%\bin;C:\another thing;")
    path_before = read(ENVIRONMENT, "Path")

    rc, output = run(setup, f"/dest={destination}", log=log)
    check(rc == 0 and f"Fuji {version} installed" in output, "installs", output)
    (tmp / "hello.fj").write_text('print("Café, " + "Fuji")\nprint(5 V * 2 A)\n', encoding="utf-8")
    r = subprocess.run([str(exe), "hello.fj"], cwd=tmp, capture_output=True)
    check(r.stdout.decode("utf-8").split("\n")[0].strip() == "Café, Fuji", "the installed Fuji runs a program",
          r.stdout + r.stderr)
    path = read(ENVIRONMENT, "Path") or ""
    check(path.startswith(path_before or "") and path.count(str(folder)) == 1,
          "PATH: added once and the rest stays the same (with %VARIABLES%)", path)
    check(read(APPS, "DisplayVersion") == version and read(APPS, "InstallLocation") == str(destination),
          "shows up in Installed apps")
    check(menu.is_file(), "Start Menu shortcut", menu)
    check(read(CLASSES + r"\.fj") == "Fuji.Program"
          and "notepad" in read(CLASSES + r"\Fuji.Program\shell\open\command")
          and str(exe) in read(CLASSES + r"\Fuji.Program\shell\run\command"),
          ".fj files: open in Notepad, run from the right-click menu")
    command = read(CLASSES + r"\Fuji.Program\shell\run\command").replace("/k", "/c").replace("%1", str(tmp / "hello.fj"))
    r = subprocess.run(os.path.expandvars(command), capture_output=True, stdin=subprocess.DEVNULL)
    check("Café, Fuji" in r.stdout.decode("utf-8", "replace"), "the right-click command runs (folder with space and accent)",
          r.stdout + r.stderr)

    (folder / "junk-from-the-old-version.txt").write_text("x")
    rc, output = run(setup, f"/dest={destination}", log=log)
    check(rc == 0 and not (folder / "junk-from-the-old-version.txt").exists(),
          "installing over it replaces the whole folder", output)
    check((read(ENVIRONMENT, "Path") or "").count(str(folder)) == 1, "installing over it does not repeat the PATH")

    # Fuji is open: it is not replaced, and the one that was there keeps working.
    opened = subprocess.Popen([str(exe)], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    opened.stdout.readline()
    for name, args in (("install", (setup, f"/dest={destination}")), ("uninstall", (destination / "uninstall.exe",))):
        rc, output = run(*args, log=log)
        check(rc == 1 and "Close the terminals" in output and exe.is_file(),
              f"{name} with Fuji open: warns and nothing changes", output)
    opened.communicate(b"exit\n", timeout=20)
    leftovers = [p.name for p in destination.iterdir()]
    check(sorted(leftovers) == ["fuji", "uninstall.exe"], "no temporary folder is left", leftovers)

    other = tmp / "other"
    (other / "fuji").mkdir(parents=True)
    (other / "fuji" / "photos.txt").write_text("my photos")
    rc, output = run(setup, f"/dest={other}", log=log)
    check(rc == 1 and (other / "fuji" / "photos.txt").is_file() and "is not Fuji's" in output,
          "a folder of something else: refuses and does not touch it", output)
    rc, output = run(setup, "/dest=" + os.environ["SYSTEMROOT"] + r"\System32\fuji-test", log=log)
    admin = rc == 0      # CI runs as administrator: writing works there
    check(admin or "does not allow writing" in output, "forbidden folder: explains", output)
    if admin:
        run(Path(os.environ["SYSTEMROOT"]) / r"System32\fuji-test\uninstall.exe", log=log)
        run(setup, f"/dest={destination}", log=log)
    rc, _ = run(setup, "/does-not-exist", log=log)
    check(rc == 1, "unknown option exits with an error")

    (destination / "my-program.fj").write_text("print(1)")
    rc, output = run(destination / "uninstall.exe", log=log)
    check(rc == 0 and [p.name for p in destination.iterdir()] == ["my-program.fj"],
          "uninstalls and leaves the person's file", [output, [p.name for p in destination.iterdir()]])
    check((read(ENVIRONMENT, "Path") or "").rstrip(";") == (path_before or "").rstrip(";"),
          "PATH is back to what it was", read(ENVIRONMENT, "Path"))
    check(read(APPS, "DisplayName") is None and read(CLASSES + r"\.fj") is None
          and read(CLASSES + r"\Fuji.Program") is None and not menu.exists(), "no registry entry or shortcut left")

    (destination / "my-program.fj").unlink()
    run(setup, f"/dest={destination}", log=log)
    rc, output = run(destination / "uninstall.exe", log=log)
    check(rc == 0 and not destination.exists(), "uninstalling without the person's files removes the whole folder", output)


def main() -> None:
    try:
        with tempfile.TemporaryDirectory() as base:
            run_checks(Path(base).resolve())
    finally:
        if not REAL:
            delete_key(rf"Software\{MARKER}")
    print(f"\n{len(failures)} failure(s)" + (": " + ", ".join(failures) if failures else ""))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
