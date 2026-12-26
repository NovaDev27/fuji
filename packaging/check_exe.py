"""
packaging/check_exe.py — tests the PACKAGE that was built (zip/tar.gz), not the source.

    python packaging/check_exe.py [dist-release/fuji-....zip]

Extracts the package into a new folder (with a space and an accent in the name)
and runs the program in an environment without Python variables: version, each
module of Fuji's standard library, the 5 native test suites, the code blocks of
the documentation pages, REPL, animated robot, the py. bridge, fuji.pins and
the exit code. On Linux arm64 (the Raspberry Pi package) it also checks that
gpiozero and lgpio went along, using gpiozero's make-believe board.
"""
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUITES = ["tests/examples", "tracks/engineering/examples",
          "tracks/robotics/examples", "tracks/crypto/examples",
          "tracks/finance/examples"]
PAGES = ["docs/reference.md", "docs/getting-started.md"]
PYTHONISM = re.compile(r"FujiOk|FujiErr|NoneType|Traceback|<fn _|Errno|_Expectation|\bNone\b")

failures: list[str] = []


def check(ok: bool, name: str, detail: str = "") -> None:
    print(("ok     " if ok else "FAILED ") + name)
    if not ok:
        failures.append(name)
        if detail:
            print("       " + detail[:600].replace("\n", "\n       "))


def environment() -> dict:
    """No PYTHONPATH/PYTHONHOME etc. and a minimal PATH, without the runner's Python."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env["PATH"] = (os.path.join(os.environ.get("SYSTEMROOT", r"C:\Windows"), "System32")
                   if sys.platform == "win32" else "/usr/bin:/bin")
    return env


def run(exe: Path, *args, folder: Path, stdin: str | None = None, env_extra: dict | None = None):
    env = {**environment(), **(env_extra or {})}
    r = subprocess.run([str(exe), *args], cwd=folder, env=env, capture_output=True,
                       input=stdin.encode("utf-8") if stdin is not None else None, timeout=120)
    return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")


def extract(package: Path, destination: Path) -> Path:
    shutil.unpack_archive(str(package), str(destination))
    exe = destination / "fuji" / ("fuji.cmd" if sys.platform == "win32" else "fuji")
    if not exe.exists():
        sys.exit(f"Program not found inside the package: {exe}")
    return exe


def run_checks(exe: Path, tmp: Path) -> None:
    with open(ROOT / "pyproject.toml", "rb") as f:
        version = tomllib.load(f)["project"]["version"]
    rc, out, err = run(exe, "--version", folder=tmp)
    check(rc == 0 and out.strip() == f"Fuji {version}", f"--version = Fuji {version}", out + err)

    # each module of the standard library must have gone along
    for mod in sorted(p.stem for p in (ROOT / "fuji" / "stdlib").glob("*.py") if p.stem != "__init__"):
        file = tmp / f"mod_{mod}.fj"
        file.write_text(f'import fuji.{mod}\nprint("ok")\n', encoding="utf-8")
        rc, out, err = run(exe, file.name, folder=tmp)
        check(rc == 0 and out.strip() == "ok", f"import fuji.{mod}", out + err)

    for suite in SUITES:
        rc, out, err = run(exe, "--test", folder=ROOT / suite)     # no folder = current folder
        check(rc == 0 and " 0 failures" in out, f"--test {suite}", out[-600:] + err)

    for page in PAGES:
        text = (ROOT / page).read_text(encoding="utf-8")
        for kind in ("fuji", "fuji-error"):
            for i, src in enumerate(re.findall(rf"```{kind}\n(.*?)```", text, flags=re.S)):
                d = Path(tempfile.mkdtemp(dir=tmp))
                (d / "block.fj").write_text(src, encoding="utf-8")
                rc, out, err = run(exe, "block.fj", folder=d)
                if kind == "fuji":
                    lines = [l.strip() for l in out.splitlines()
                             if l.strip() and not l.strip().startswith("test ")]
                    expected = [m.strip() for m in re.findall(r"//\s*→\s*(.*)$", src, flags=re.M)]
                    ok = rc == 0 and lines == expected and not PYTHONISM.search(out + err)
                else:
                    expected = re.search(r"//\s*error:\s*(.*)$", src, flags=re.M).group(1).strip()
                    ok = rc == 1 and "FUJI ERROR" in out + err and expected in out + err
                check(ok, f"{page} block {kind} {i + 1}", f"expected={expected!r}\n{out}{err}")

    rc, out, err = run(exe, "--repl", folder=tmp, stdin="let x = 2 + 3\nprint(x)\nexit\n")
    check(rc == 0 and "5" in out and "See you soon" in out, "REPL", out + err)

    # Who used the one-line command does not have the code: `fuji examples` hands out the programs.
    d = Path(tempfile.mkdtemp(dir=tmp))
    rc, out, err = run(exe, "examples", folder=d)
    ex = d / "fuji-examples"
    check(rc == 0 and (ex / "examples/01-hello.fj").is_file()
          and (ex / "tracks/robotics/examples/go-to-target.fj").is_file()
          and (ex / "tracks/engineering/examples/water-heater.fj").is_file(),
          "fuji examples copies the examples and the tracks", out + err)
    rc, out, err = run(exe, "tracks/robotics/examples/go-to-target.fj", folder=ex)
    check(rc == 0 and "Reached the target" in out and (ex / "go-to-target.html").exists()
          and (ex / "go-to-target.html").stat().st_size > 1000,
          "robot: mission 1 runs from inside fuji-examples and makes the HTML", out + err)
    for suite in ("tracks/robotics/examples", "examples"):
        rc, out, err = run(exe, "--test", suite, folder=ex)
        check(rc == 0 and " 0 failures" in out, f"fuji-examples: --test {suite}", out[-600:] + err)

    (tmp / "numpy.fj").write_text("import py.numpy as np\n", encoding="utf-8")
    rc, out, err = run(exe, "numpy.fj", folder=tmp)
    check(rc == 1 and "Python's standard library" in out + err and "pip install" not in out + err,
          "py.numpy: clear error, without telling people to use pip", out + err)

    (tmp / "pyjson.fj").write_text('import py.json as pj\nprint(pj.dumps([1, 2]))\n', encoding="utf-8")
    rc, out, err = run(exe, "pyjson.fj", folder=tmp)
    check(rc == 0 and out.strip() == "[1, 2]", "py.json (Python's standard library) works", out + err)

    (tmp / "error.fj").write_text("let a = 2 m + 3 s\n", encoding="utf-8")
    rc, out, err = run(exe, "error.fj", folder=tmp)
    check(rc == 1 and "FUJI ERROR" in out + err, "FUJI ERROR exits with code 1", out + err)

    # The way Windows editors save: with BOM, in UTF-16 (echo > of PowerShell 5.1) and in ANSI.
    for name, encoding in (("bom", "utf-8-sig"), ("utf16", "utf-16"), ("ansi", "cp1252")):
        (tmp / f"hello_{name}.fj").write_bytes('print("Café, Fuji")\r\n'.encode(encoding))
        rc, out, err = run(exe, f"hello_{name}.fj", folder=tmp)
        check(rc == 0 and "Café, Fuji" in out, f"hello.fj saved as {encoding} runs", out + err)

    empty = tmp / "empty-folder"
    empty.mkdir()
    rc, out, err = run(exe, "hello.fj", folder=empty)
    check(rc == 1 and "Looked in:" in out + err, "a missing file shows where it looked", out + err)

    check_pins(exe, tmp)


def is_linux_arm64() -> bool:
    return sys.platform.startswith("linux") and platform.machine().lower() in ("aarch64", "arm64")


PINS_MOCK = """import fuji.pins as pins

let led = pins.output(17)
led.on()
let light = pins.pwm(18)
light.set(0.25)
let arm = pins.servo(12)
arm.move(90 deg)
print(pins.mode())
print(led.is_on)
print(light.value)
print(arm.angle)
pins.close()
"""


def check_pins(exe: Path, tmp: Path) -> None:
    """fuji.pins in the package. The runner is not a Raspberry: there is no real pin here."""
    # On every system: a real pin without a Raspberry = FUJI ERROR, without a traceback.
    (tmp / "real_pin.fj").write_text("import fuji.pins as pins\nlet led = pins.output(17)\n",
                                     encoding="utf-8")
    rc, out, err = run(exe, "real_pin.fj", folder=tmp)
    check(rc == 1 and "FUJI ERROR — Pins" in out + err and "Traceback" not in out + err,
          "fuji.pins without a Raspberry: clear error", out + err)

    if not is_linux_arm64():
        return      # only the linux-arm64 package (Raspberry Pi) carries gpiozero and lgpio

    # lgpio is a C extension: loading it proves the .so (and what it uses) went along.
    for mod in ("gpiozero", "lgpio"):
        (tmp / f"py_{mod}.fj").write_text(f'import py.{mod} as m\nprint("ok")\n', encoding="utf-8")
        rc, out, err = run(exe, f"py_{mod}.fj", folder=tmp)
        check(rc == 0 and out.strip() == "ok", f"linux-arm64: {mod} goes along and loads", out + err)

    # The real Raspberry path (gpiozero), with gpiozero's make-believe board.
    # GPIOZERO_PIN_FACTORY only finds the factory through the entry points: proves --copy-metadata.
    (tmp / "pins_mock.fj").write_text(PINS_MOCK, encoding="utf-8")
    rc, out, err = run(exe, "pins_mock.fj", folder=tmp,
                       env_extra={"GPIOZERO_PIN_FACTORY": "mock",
                                  "GPIOZERO_MOCK_PIN_CLASS": "mockpwmpin"})
    lines = [l.strip() for l in out.splitlines() if l.strip()]
    check(rc == 0 and lines == ["raspberry", "true", "0.25", "90 deg"],
          "linux-arm64: fuji.pins through gpiozero (make-believe board, with PWM and servo)", out + err)


def main() -> None:
    if len(sys.argv) > 1:
        package = Path(sys.argv[1])
    else:
        found = sorted((ROOT / "dist-release").glob("fuji-*"))
        found = [p for p in found if p.suffix != ".exe"]     # the installer has its own test
        if len(found) != 1:
            sys.exit(f"Expected 1 package in dist-release/, found {len(found)}.")
        package = found[0]
    print(f"Package: {package.name}")
    with tempfile.TemporaryDirectory() as base:
        tmp = Path(base) / "folder with space and café"
        tmp.mkdir()
        exe = extract(package, tmp / "installed")
        run_checks(exe, tmp)
    print(f"\n{len(failures)} failure(s)" + (": " + ", ".join(failures) if failures else ""))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
