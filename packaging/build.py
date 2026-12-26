"""
packaging/build.py — builds Fuji without Python (PyInstaller, folder mode).

    python -m pip install . pyinstaller==6.22.3
    python packaging/build.py                 # makes dist-release/fuji-<version>-<system>-<arch>.zip|.tar.gz
    python packaging/build.py --check-tag v0.3.0-rc1

Fuji must be installed (pip install .) first: PyInstaller looks for the
modules of Fuji's standard library (fuji.stdlib.*) before it looks at the
source path, and without this the program comes out without fuji.math,
fuji.robot and so on.

On Linux arm64 (the Raspberry Pi package) fuji.pins goes along with gpiozero
and lgpio, which must be installed first:
    python -m pip install gpiozero==2.0.1.post3 lgpio==0.2.2.0 --only-binary lgpio
"""
import importlib
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "build-release"
OUTPUT = ROOT / "dist-release"


def version() -> str:
    with open(ROOT / "pyproject.toml", "rb") as f:
        return tomllib.load(f)["project"]["version"]


def target() -> tuple[str, str]:
    system = {"win32": "windows", "darwin": "macos"}.get(sys.platform, "linux")
    machine = platform.machine().lower()
    arch = {"amd64": "x64", "x86_64": "x64", "arm64": "arm64", "aarch64": "arm64"}.get(machine, machine)
    return system, arch


def package_name() -> str:
    system, arch = target()
    ext = "zip" if system == "windows" else "tar.gz"
    return f"fuji-{version()}-{system}-{arch}.{ext}"


def pin_extras(system: str, arch: str) -> list[str]:
    """What else PyInstaller needs for fuji.pins (only in the Raspberry Pi package).

    gpiozero picks the pin "factory" with a dynamic import
    (gpiozero.pins.lgpio, .native, .mock...) and, with GPIOZERO_PIN_FACTORY,
    through the entry points in the package metadata: without --copy-metadata,
    GPIOZERO_PIN_FACTORY=lgpio (or mock) finds nothing. lgpio is the one that
    does PWM and runs on the Pi 5; gpiozero's native mode does neither.
    """
    if (system, arch) != ("linux", "arm64"):
        return []
    return [
        "--collect-submodules", "gpiozero",
        "--collect-data", "gpiozero",
        "--copy-metadata", "gpiozero",
        "--hidden-import", "lgpio",
    ]


def check_pins() -> None:
    """On Linux arm64, gpiozero and lgpio must be installed (and load)."""
    if not pin_extras(*target()):
        return
    for mod in ("gpiozero", "lgpio"):
        try:
            importlib.import_module(mod)
        except Exception as e:      # lgpio is a C extension: it can fail to load
            sys.exit(f"The linux-arm64 package carries {mod} (fuji.pins), but it did not load: {e}\n"
                     "Install it first: python -m pip install gpiozero==2.0.1.post3 "
                     "lgpio==0.2.2.0 --only-binary lgpio")
    print("fuji.pins: gpiozero and lgpio go into the package.")


def check_tag(tag: str) -> None:
    """The tag v0.3.0-rc1 must match version = "0.3.0rc1" (or "0.3.0-rc1")."""
    v = version()
    if tag.removeprefix("v").replace("-", "") != v.replace("-", ""):
        sys.exit(f"The tag {tag} does not match the version in pyproject.toml ({v}).")
    print(f"Tag {tag} matches version {v}.")


def build() -> Path:
    check_pins()
    shutil.rmtree(WORK, ignore_errors=True)
    shutil.rmtree(OUTPUT, ignore_errors=True)
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--log-level", "WARN",
        "--onedir", "--console", "--name", "fuji",
        "--collect-submodules", "fuji.stdlib",
        "--collect-submodules", "fuji.bridges",
        # fuji.crypto loads cryptography only when it is used: PyInstaller
        # does not see that import on its own.
        "--hidden-import", "cryptography.hazmat.primitives.ciphers.aead",
        "--hidden-import", "cryptography.hazmat.primitives.asymmetric.ed25519",
        "--hidden-import", "cryptography.hazmat.primitives.serialization",
        "--hidden-import", "cryptography.hazmat.primitives.kdf.scrypt",
        "--hidden-import", "cryptography.exceptions",
        # fuji.serial: pyserial loads "loop://" and the ports with a dynamic import
        "--collect-submodules", "serial",
        # fuji examples: the tracks go along, for people who installed without the code
        "--add-data", f"{ROOT / 'tracks'}{os.pathsep}tracks",
        "--add-data", f"{ROOT / 'examples'}{os.pathsep}examples",
        # fuji.pins: only on Linux arm64 (Raspberry Pi); nothing on the other systems
        *pin_extras(*target()),
        *(["--icon", str(ROOT / "packaging" / "fuji.ico")] if sys.platform == "win32" else []),
        "--distpath", str(WORK / "dist"),
        "--workpath", str(WORK / "work"),
        "--specpath", str(WORK),
        str(ROOT / "packaging" / "fuji_entry.py"),
    ], check=True)

    folder = WORK / "dist" / "fuji"
    OUTPUT.mkdir(parents=True)
    package = OUTPUT / package_name()
    if package.suffix == ".zip":
        shutil.make_archive(str(package.with_suffix("")), "zip", root_dir=folder.parent, base_dir="fuji")
    else:
        with tarfile.open(package, "w:gz") as tar:      # keeps the execute permission
            tar.add(folder, arcname="fuji")
    print(f"Package: {package} ({package.stat().st_size / 1e6:.1f} MB)")
    return package


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) == 3 and sys.argv[1] == "--check-tag":
        check_tag(sys.argv[2])
    else:
        build()
