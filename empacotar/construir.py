"""
empacotar/construir.py — gera a Fuji sem Python (PyInstaller, modo pasta).

    python -m pip install . pyinstaller==6.22.3
    python empacotar/construir.py                 # gera dist-release/fuji-<versão>-<sistema>-<arq>.zip|.tar.gz
    python empacotar/construir.py --conferir-tag v0.3.0-rc1

A Fuji precisa estar instalada (pip install .) antes: o PyInstaller procura
os módulos da biblioteca padrão da Fuji (fuji.stdlib.*) antes de olhar o
caminho do código, e sem isso o executável sai sem fuji.math, fuji.robo etc.

No Linux arm64 (o pacote do Raspberry Pi) o fuji.pinos vai junto com o
gpiozero e o lgpio, que precisam estar instalados antes:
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

RAIZ = Path(__file__).resolve().parent.parent
TRABALHO = RAIZ / "build-release"
SAIDA = RAIZ / "dist-release"


def versao() -> str:
    with open(RAIZ / "pyproject.toml", "rb") as f:
        return tomllib.load(f)["project"]["version"]


def alvo() -> tuple[str, str]:
    sistema = {"win32": "windows", "darwin": "macos"}.get(sys.platform, "linux")
    maquina = platform.machine().lower()
    arq = {"amd64": "x64", "x86_64": "x64", "arm64": "arm64", "aarch64": "arm64"}.get(maquina, maquina)
    return sistema, arq


def nome_do_pacote() -> str:
    sistema, arq = alvo()
    ext = "zip" if sistema == "windows" else "tar.gz"
    return f"fuji-{versao()}-{sistema}-{arq}.{ext}"


def extras_pinos(sistema: str, arq: str) -> list[str]:
    """O que o PyInstaller precisa a mais pro fuji.pinos (só no pacote do Raspberry Pi).

    O gpiozero escolhe a "fábrica" de pinos por import dinâmico
    (gpiozero.pins.lgpio, .native, .mock...) e, com GPIOZERO_PIN_FACTORY,
    pelos entry points do metadado do pacote: sem o --copy-metadata o
    GPIOZERO_PIN_FACTORY=lgpio (ou mock) não acha nada. O lgpio é o que faz
    PWM e roda no Pi 5; o modo native do gpiozero não faz nenhum dos dois.
    """
    if (sistema, arq) != ("linux", "arm64"):
        return []
    return [
        "--collect-submodules", "gpiozero",
        "--collect-data", "gpiozero",
        "--copy-metadata", "gpiozero",
        "--hidden-import", "lgpio",
    ]


def conferir_pinos() -> None:
    """No Linux arm64 o gpiozero e o lgpio têm que estar instalados (e carregar)."""
    if not extras_pinos(*alvo()):
        return
    for mod in ("gpiozero", "lgpio"):
        try:
            importlib.import_module(mod)
        except Exception as e:      # o lgpio é extensão em C: pode falhar ao carregar
            sys.exit(f"O pacote linux-arm64 leva o {mod} (fuji.pinos), mas ele não carregou: {e}\n"
                     "Instale antes: python -m pip install gpiozero==2.0.1.post3 "
                     "lgpio==0.2.2.0 --only-binary lgpio")
    print("fuji.pinos: gpiozero e lgpio vão junto no pacote.")


def conferir_tag(tag: str) -> None:
    """A tag v0.3.0-rc1 tem que bater com version = "0.3.0rc1" (ou "0.3.0-rc1")."""
    v = versao()
    if tag.removeprefix("v").replace("-", "") != v.replace("-", ""):
        sys.exit(f"A tag {tag} não bate com a versão do pyproject.toml ({v}).")
    print(f"Tag {tag} confere com a versão {v}.")


def construir() -> Path:
    conferir_pinos()
    shutil.rmtree(TRABALHO, ignore_errors=True)
    shutil.rmtree(SAIDA, ignore_errors=True)
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--log-level", "WARN",
        "--onedir", "--console", "--name", "fuji",
        "--collect-submodules", "fuji.stdlib",
        "--collect-submodules", "fuji.bridges",
        # fuji.criptografia carrega a cryptography só na hora do uso: o
        # PyInstaller não enxerga esse import sozinho.
        "--hidden-import", "cryptography.hazmat.primitives.ciphers.aead",
        "--hidden-import", "cryptography.hazmat.primitives.asymmetric.ed25519",
        "--hidden-import", "cryptography.hazmat.primitives.serialization",
        "--hidden-import", "cryptography.hazmat.primitives.kdf.scrypt",
        "--hidden-import", "cryptography.exceptions",
        # fuji.serial: o pyserial carrega o "loop://" e as portas por import dinâmico
        "--collect-submodules", "serial",
        # fuji exemplos: as trilhas vão junto, para quem instalou sem o código
        "--add-data", f"{RAIZ / 'trilhas'}{os.pathsep}trilhas",
        "--add-data", f"{RAIZ / 'examples'}{os.pathsep}examples",
        # fuji.pinos: só no Linux arm64 (Raspberry Pi); nos outros sistemas, nada
        *extras_pinos(*alvo()),
        *(["--icon", str(RAIZ / "empacotar" / "fuji.ico")] if sys.platform == "win32" else []),
        "--distpath", str(TRABALHO / "dist"),
        "--workpath", str(TRABALHO / "work"),
        "--specpath", str(TRABALHO),
        str(RAIZ / "empacotar" / "fuji_entry.py"),
    ], check=True)

    pasta = TRABALHO / "dist" / "fuji"
    SAIDA.mkdir(parents=True)
    pacote = SAIDA / nome_do_pacote()
    if pacote.suffix == ".zip":
        shutil.make_archive(str(pacote.with_suffix("")), "zip", root_dir=pasta.parent, base_dir="fuji")
    else:
        with tarfile.open(pacote, "w:gz") as tar:      # guarda a permissão de execução
            tar.add(pasta, arcname="fuji")
    print(f"Pacote: {pacote} ({pacote.stat().st_size / 1e6:.1f} MB)")
    return pacote


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) == 3 and sys.argv[1] == "--conferir-tag":
        conferir_tag(sys.argv[2])
    else:
        construir()
