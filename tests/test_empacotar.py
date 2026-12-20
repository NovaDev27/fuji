"""
tests/test_empacotar.py — o script que gera a Fuji sem Python.

O build de verdade (PyInstaller) roda no .github/workflows/release.yml, que
testa o pacote com empacotar/testar_exe.py. Aqui fica o que dá pra conferir
sem PyInstaller: nome do pacote, a conferência da tag com a versão e o
gpiozero/lgpio (fuji.pinos) indo só no pacote linux-arm64.
"""
import importlib.util
import re
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("construir", RAIZ / "empacotar" / "construir.py")
construir = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(construir)
_spec_i = importlib.util.spec_from_file_location("instalador", RAIZ / "empacotar" / "instalador.py")
instalador = importlib.util.module_from_spec(_spec_i)
_spec_i.loader.exec_module(instalador)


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


def test_release_monta_e_testa_o_instalador_de_dois_cliques():
    yml = (RAIZ / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    ordem = ["empacotar/construir.py\n", "empacotar/testar_exe.py", "empacotar/instalador.py",
             "empacotar/testar_instalador.py\n", "upload-artifact"]
    lugares = [yml.index(x) for x in ordem]
    assert lugares == sorted(lugares)


def test_nome_do_instalador_nao_confunde_o_install_ps1():
    # O install.ps1 escolhe no SHA256SUMS.txt a linha que termina em -windows-x64.zip.
    nome = instalador.nome_do_instalador()
    assert nome == f"fuji-{construir.versao()}-windows-x64-instalador.exe"


@pytest.mark.parametrize("versao, esperado", [("1.2.0", "1.2.0.0"), ("1.2.0rc1", "1.2.0.0"), ("1.2.0-rc1", "1.2.0.0")])
def test_versao_nas_propriedades_do_instalador(versao, esperado):
    assert instalador.versao_do_windows(versao) == esperado


@pytest.mark.skipif(sys.platform != "win32", reason="o instalador de dois cliques é só do Windows")
def test_instalador_compila(tmp_path):
    versao_cs = tmp_path / "versao.cs"
    versao_cs.write_text(instalador.fonte_da_versao("9.9.9"), encoding="utf-8")
    saida = tmp_path / "desinstalar.exe"
    instalador.compilar(saida, [instalador.AQUI / "instalador.cs", versao_cs], {})
    assert saida.stat().st_size > 10_000


def test_desinstalar_pelo_install_ps1_nao_apaga_a_pasta_da_pessoa():
    ps1 = (RAIZ / "install.ps1").read_text(encoding="ascii")     # ASCII: o PowerShell 5 lê como ANSI
    assert "Remove-Item -Recurse -Force -LiteralPath $Destino" not in ps1


@pytest.mark.parametrize("sistema, arq", [("windows", "x64"), ("macos", "arm64"), ("macos", "x64"),
                                          ("linux", "x64")])
def test_pinos_nao_mexe_nos_outros_sistemas(sistema, arq):
    assert construir.extras_pinos(sistema, arq) == []


def test_pinos_vao_junto_no_linux_arm64():
    extras = " ".join(construir.extras_pinos("linux", "arm64"))
    # import dinâmico das fábricas + entry points (GPIOZERO_PIN_FACTORY) + a extensão do lgpio
    for trecho in ("--collect-submodules gpiozero", "--copy-metadata gpiozero", "--hidden-import lgpio"):
        assert trecho in extras


def test_pinos_sem_gpiozero_para_o_build_do_linux_arm64(monkeypatch):
    monkeypatch.setattr(construir, "alvo", lambda: ("linux", "arm64"))
    monkeypatch.setitem(sys.modules, "lgpio", None)
    with pytest.raises(SystemExit) as exc:
        construir.conferir_pinos()
    assert "lgpio" in str(exc.value) and "pip install" in str(exc.value)


def test_pinos_conferir_nao_exige_nada_fora_do_linux_arm64(monkeypatch):
    monkeypatch.setattr(construir, "alvo", lambda: ("windows", "x64"))
    monkeypatch.setitem(sys.modules, "gpiozero", None)
    construir.conferir_pinos()      # não sai


def test_release_instala_gpiozero_e_lgpio_so_no_linux_arm64():
    yml = (RAIZ / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    passo = re.search(r"- name: Pinos do Raspberry Pi.*?\n(?=\n|\s*- )", yml, flags=re.S).group(0)
    assert "if: matrix.nome == 'linux-arm64'" in passo
    assert "gpiozero==" in passo and "lgpio==" in passo and "--only-binary lgpio" in passo
    # instala antes de construir (o construir.py confere e para se faltar)
    assert yml.index("- name: Pinos do Raspberry Pi") < yml.index("run: python empacotar/construir.py\n")


def test_testar_exe_confere_os_pinos_no_linux_arm64():
    src = (RAIZ / "empacotar" / "testar_exe.py").read_text(encoding="utf-8")
    assert "testar_pinos(exe, tmp)" in src and '"GPIOZERO_PIN_FACTORY": "mock"' in src
