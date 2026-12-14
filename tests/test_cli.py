"""
tests/test_cli.py — `fuji --version` e os scripts de instalação.

O instalador usa `fuji --version` para conferir se deu certo, então a versão
precisa responder e bater com a do pacote. Os scripts precisam instalar o
comando `fuji` de verdade (pip install -e .), que era o furo da fase 1.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

import fuji

RAIZ = Path(__file__).resolve().parent.parent


def _rodar(*args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run(
        [sys.executable, "-m", "fuji", *args],
        cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", env=env,
    )


def test_version_responde_com_a_versao_do_pacote():
    r = _rodar("--version")
    assert r.returncode == 0
    assert r.stdout.strip() == f"Fuji {fuji.__version__}"


def test_version_bate_com_o_pyproject():
    texto = (RAIZ / "pyproject.toml").read_text(encoding="utf-8")
    m = re.search(r'^version\s*=\s*"([^"]+)"', texto, re.M)
    assert m and m.group(1) == fuji.__version__


def test_version_ganha_de_outros_argumentos():
    # `fuji --version arquivo.fj` só mostra a versão, não tenta rodar nada.
    r = _rodar("--version", "nao-existe.fj")
    assert r.returncode == 0
    assert r.stdout.strip() == f"Fuji {fuji.__version__}"


def test_banner_do_repl_usa_a_versao_do_pacote():
    from fuji.cli import BANNER
    assert f"FUJI v{fuji.__version__}" in BANNER


def test_uso_lista_o_version():
    r = _rodar("--ast")          # sem arquivo: mostra o uso
    assert r.returncode == 1
    assert "fuji --version" in r.stdout


def test_install_ps1_instala_o_comando_e_confere():
    s = (RAIZ / "install.ps1").read_text(encoding="utf-8")
    assert "pip install --quiet -e ." in s
    assert "fuji.exe" in s and "--version" in s
    assert "python main.py" not in s


def test_install_sh_instala_o_comando_e_confere():
    s = (RAIZ / "install.sh").read_text(encoding="utf-8")
    assert "pip install --quiet -e ." in s
    assert '"$FUJI_BIN" --version' in s
    assert "python main.py" not in s


def test_pyproject_empacota_so_a_pasta_fuji():
    # Sem isso o pip install -e . falha: o setuptools acha fuji/ e trilhas/
    # na raiz e para com "Multiple top-level packages discovered".
    import tomllib
    d = tomllib.loads((RAIZ / "pyproject.toml").read_text(encoding="utf-8"))
    achar = d["tool"]["setuptools"]["packages"]["find"]
    assert achar["include"] == ["fuji", "fuji.*"]
    assert d["project"]["scripts"]["fuji"] == "fuji.cli:main"
