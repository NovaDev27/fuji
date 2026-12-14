"""
tests/test_empacotar.py — o script que gera a Fuji sem Python.

O build de verdade (PyInstaller) roda no .github/workflows/release.yml, que
testa o pacote com empacotar/testar_exe.py. Aqui fica o que dá pra conferir
sem PyInstaller: nome do pacote e a conferência da tag com a versão.
"""
import importlib.util
import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("construir", RAIZ / "empacotar" / "construir.py")
construir = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(construir)


def test_nome_do_pacote_tem_versao_sistema_e_arquitetura():
    nome = construir.nome_do_pacote()
    assert re.fullmatch(rf"fuji-{re.escape(construir.versao())}-(windows|macos|linux)-(x64|arm64)\.(zip|tar\.gz)", nome)
    assert nome.endswith(".zip") == nome.startswith(f"fuji-{construir.versao()}-windows")


def test_tag_que_bate_com_a_versao_passa(monkeypatch, capsys):
    monkeypatch.setattr(construir, "versao", lambda: "0.3.0rc1")
    construir.conferir_tag("v0.3.0-rc1")
    construir.conferir_tag("v0.3.0rc1")
    assert "confere" in capsys.readouterr().out


def test_tag_que_nao_bate_para_o_build(monkeypatch):
    monkeypatch.setattr(construir, "versao", lambda: "0.2.1")
    with pytest.raises(SystemExit) as exc:
        construir.conferir_tag("v0.3.0-rc1")
    assert "não bate" in str(exc.value)


def test_release_testa_o_pacote_e_publica_so_em_tag():
    yml = (RAIZ / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert "python -m pip install . pyinstaller==" in yml       # sem isso falta fuji.stdlib.*
    assert "python empacotar/testar_exe.py" in yml
    assert "if: startsWith(github.ref, 'refs/tags/v')" in yml
    for runner in ("windows-latest", "macos-latest", "macos-15-intel", "ubuntu-22.04", "ubuntu-22.04-arm"):
        assert f"runner: {runner}," in yml
