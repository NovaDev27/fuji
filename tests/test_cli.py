"""
tests/test_cli.py — `fuji --version`, os scripts de instalação, o código de
saída, o `--test` sem pasta e a dica do `py.` no fuji.exe.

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


def test_install_dev_ps1_instala_o_comando_e_confere():
    s = (RAIZ / "install-dev.ps1").read_text(encoding="utf-8")
    assert "pip install --quiet -e ." in s
    assert "fuji.exe" in s and "--version" in s
    assert "python main.py" not in s


def test_install_dev_sh_instala_o_comando_e_confere():
    s = (RAIZ / "install-dev.sh").read_text(encoding="utf-8")
    assert "pip install --quiet -e ." in s
    assert '"$FUJI_BIN" --version' in s
    assert "python main.py" not in s


def test_install_ps1_sem_python_baixa_confere_e_nao_fecha_a_janela():
    s = (RAIZ / "install.ps1").read_text(encoding="utf-8")
    # O PowerShell 5 lê script sem BOM como ANSI: acento viraria lixo.
    assert s.isascii()
    assert "SHA256SUMS.txt" in s and "Get-FileHash" in s
    assert "DoNotExpandEnvironmentNames" in s          # não estraga %VARIAVEIS% do PATH
    assert "FUJI_DESINSTALAR" in s and "FUJI_VERSAO" in s
    assert "pip install" not in s and "-m venv" not in s
    # Com "irm | iex", um exit fecharia o PowerShell da pessoa: o único exit
    # é o do fim, e só quando roda como arquivo.
    linhas_exit = [l.strip() for l in s.splitlines() if l.strip().startswith("exit") or " exit " in l]
    assert linhas_exit == ['if ($PSCommandPath -and -not $FujiOk) { exit 1 }']
    # Rodando na própria janela, o fuji já funciona nela e some dela ao desinstalar.
    assert s.count("$env:Path = ") == 2
    assert "fuji --repl" not in s


def test_readme_manda_colar_irm_iex_direto_no_windows():
    # "powershell -ExecutionPolicy Bypass -c ..." deu erro de parse num
    # Windows 11 real (simulado de 14/12/2026); colado direto funcionou,
    # inclusive com a política padrão Restricted.
    linha = "irm https://raw.githubusercontent.com/NovaDev27/fuji/master/install.ps1 | iex"
    for nome in ("README.md", "README.pt-BR.md"):
        readme = (RAIZ / nome).read_text(encoding="utf-8")
        assert f"```powershell\n{linha}\n```" in readme
        assert "-ExecutionPolicy Bypass -c" not in readme
    ci = (RAIZ / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "Get-Content -Raw .\\install.ps1 | iex" in ci
    assert "-ExecutionPolicy Restricted" in ci


def test_instaladores_tem_plano_b_quando_a_api_do_github_recusa():
    # Em 14/12/2026 o CI do macOS tomou 403 da API (limite de 60 consultas por
    # hora por IP). Sem versão estável, a API não pode ser o único caminho.
    for nome in ("install.sh", "install.ps1"):
        s = (RAIZ / nome).read_text(encoding="utf-8")
        api = s.index("api.github.com/repos/")
        feed = s.index("/releases.atom")
        assert api < feed, nome   # o feed é o último recurso
    ci = (RAIZ / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert ci.count("127.0.0.1 api.github.com") == 2


def test_install_sh_desvia_do_curl_do_snap():
    # Como os instaladores da uv e do starship: o curl do snap não grava na
    # pasta temporária, então vai o wget (ou uma mensagem que diz o que fazer).
    s = (RAIZ / "install.sh").read_text(encoding="utf-8")
    assert "/snap/*)" in s and "sudo snap remove curl" in s
    assert 'BAIXADOR="$(baixador)" || exit 1' in s
    assert s.index("FUJI_DESINSTALAR") < s.index('BAIXADOR="$(baixador)"')  # desinstalar não precisa baixar
    ci = (RAIZ / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "/snap/bin/curl" in ci


def test_ci_repete_so_job_que_ficou_sem_maquina():
    # actions/runner-images#15291: macOS cancelado em 15 min sem rodar nada.
    # Repetir só esse caso; falha de verdade e cancelamento manual, nunca.
    s = (RAIZ / ".github" / "workflows" / "repetir-sem-maquina.yml").read_text(encoding="utf-8")
    assert "workflows: [CI, Release]" in s
    assert 'grep -q "not acquired by Runner"' in s and '[ "$passos" = 0 ]' in s
    assert 'grep -q "canceled by"' in s and "falha-de-verdade" in s
    assert '"$tentativa" -ge 4' in s


def test_install_sh_sem_python_baixa_confere_e_nao_repete_o_path():
    s = (RAIZ / "install.sh").read_text(encoding="utf-8")
    assert s.startswith("#!/bin/sh") and "\r\n" not in s
    assert "SHA256SUMS.txt" in s and "sha256sum" in s and "shasum -a 256" in s
    assert 'grep -q "$MARCA" "$RC"' in s                 # PATH idempotente
    assert "FUJI_DESINSTALAR" in s and "FUJI_VERSAO" in s
    assert "pip install" not in s and "-m venv" not in s
    for arq in ("linux", "macos", "x64", "arm64"):
        assert arq in s


def test_ci_roda_os_dois_instaladores():
    ci = (RAIZ / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    for passo in ("sh install-dev.sh", ".\\install-dev.ps1", "sh install.sh", ".\\install.ps1",
                  "FUJI_DESINSTALAR"):
        assert passo in ci, passo


def test_pyproject_empacota_so_a_pasta_fuji():
    # Sem isso o pip install -e . falha: o setuptools acha fuji/ e trilhas/
    # na raiz e para com "Multiple top-level packages discovered".
    import tomllib
    d = tomllib.loads((RAIZ / "pyproject.toml").read_text(encoding="utf-8"))
    achar = d["tool"]["setuptools"]["packages"]["find"]
    assert achar["include"] == ["fuji", "fuji.*"]
    assert d["project"]["scripts"]["fuji"] == "fuji.cli:main"


# ── código de saída, --test sem pasta, stderr em UTF-8, dica do py. ──────────
# Achados da prova de conceito do fuji.exe (13/12/2026).

def _rodar_em(pasta, *args):
    """Roda `fuji` na pasta dada, SEM forçar UTF-8 por variável de ambiente
    (do jeito que quem usa roda), e devolve a saída em bytes."""
    env = {k: v for k, v in os.environ.items()
           if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    env["PYTHONPATH"] = str(RAIZ)
    return subprocess.run([sys.executable, "-m", "fuji", *args],
                          cwd=pasta, capture_output=True, env=env)


def _texto(r):
    return (r.stdout + r.stderr).decode("utf-8")   # estrito: acento quebrado falha


def test_programa_certo_sai_com_0(tmp_path):
    (tmp_path / "ok.fj").write_text('print("oi")\n', encoding="utf-8")
    r = _rodar_em(tmp_path, "ok.fj")
    assert r.returncode == 0 and _texto(r).strip() == "oi"


def test_erro_de_execucao_sai_com_1(tmp_path):
    (tmp_path / "e.fj").write_text("let a = 2 m + 3 s\n", encoding="utf-8")
    r = _rodar_em(tmp_path, "e.fj")
    assert r.returncode == 1
    assert "ERRO FUJI" in _texto(r) and "Não dá pra somar" in _texto(r)


def test_erro_de_sintaxe_sai_com_1(tmp_path):
    (tmp_path / "s.fj").write_text("print(1 +)\n", encoding="utf-8")
    assert _rodar_em(tmp_path, "s.fj").returncode == 1


def test_arquivo_que_nao_existe_sai_com_1(tmp_path):
    r = _rodar_em(tmp_path, "nao_existe.fj")
    assert r.returncode == 1 and "não encontrado" in _texto(r)
    assert "Procurei em:" in _texto(r) and "cd nome-da-pasta" in _texto(r)


def test_arquivo_salvo_com_txt_no_fim_ganha_dica_de_renomear(tmp_path):
    # O Bloco de Notas salva "ola.fj" como "ola.fj.txt": o tropeço nº 1 de quem começa.
    (tmp_path / "ola.fj.txt").write_text('print("oi")\n', encoding="utf-8")
    t = _texto(_rodar_em(tmp_path, "ola.fj"))
    assert "Achei 'ola.fj.txt'" in t and "ola.fj.txt ola.fj" in t


def test_arquivo_errado_lista_os_fj_da_pasta(tmp_path):
    (tmp_path / "outro.fj").write_text('print("oi")\n', encoding="utf-8")
    t = _texto(_rodar_em(tmp_path, "ola.fj"))
    assert "Arquivos .fj nesta pasta: outro.fj" in t


LINHA_OLA = 'print("Olá, Fuji")\r\n'


def test_ola_fj_salvo_em_qualquer_codificacao_do_windows_roda(tmp_path):
    # Simulado de 14/12/2026: com BOM a Fuji via um caractere invisível na
    # coluna 1; em ANSI e UTF-16 (o "echo > ola.fj" do PowerShell 5.1) saía
    # um UnicodeDecodeError do Python, em inglês.
    jeitos = {
        "utf8_sem_bom": LINHA_OLA.encode("utf-8"),
        "utf8_com_bom": LINHA_OLA.encode("utf-8-sig"),
        "ansi_1252": LINHA_OLA.encode("cp1252"),
        "utf16_echo_do_powershell": LINHA_OLA.encode("utf-16"),   # com BOM, little endian
        "utf16_big_endian": b"\xfe\xff" + LINHA_OLA.encode("utf-16-be"),
    }
    for nome, dados in jeitos.items():
        (tmp_path / f"{nome}.fj").write_bytes(dados)
        r = _rodar_em(tmp_path, f"{nome}.fj")
        assert r.returncode == 0, (nome, _texto(r))
        assert "Olá, Fuji" in _texto(r), (nome, _texto(r))


def test_test_runner_le_arquivo_com_bom(tmp_path):
    (tmp_path / "conta_test.fj").write_bytes(
        'test "soma" {\r\n    esperar(1 + 1).ser(2)\r\n}\r\n'.encode("utf-8-sig"))
    r = _rodar_em(tmp_path, "--test", ".")
    assert r.returncode == 0, _texto(r)


def test_varios_arquivos_um_com_erro_roda_os_outros_e_sai_com_1(tmp_path):
    (tmp_path / "a.fj").write_text("let x = 1 +\n", encoding="utf-8")
    (tmp_path / "b.fj").write_text('print("b rodou")\n', encoding="utf-8")
    r = _rodar_em(tmp_path, "a.fj", "b.fj")
    assert r.returncode == 1 and "b rodou" in _texto(r)


def test_test_sem_pasta_usa_a_pasta_atual(tmp_path):
    (tmp_path / "conta_tests.fj").write_text(
        'test "soma" {\n    esperar(1 + 1).ser(2)\n}\n', encoding="utf-8")
    r = _rodar_em(tmp_path, "--test")
    assert r.returncode == 0
    assert "1 suites, 1 casos, 0 falhas" in _texto(r)


def test_test_em_pasta_sem_teste_e_erro(tmp_path):
    (tmp_path / "ola.fj").write_text('print("oi")\n', encoding="utf-8")
    r = _rodar_em(tmp_path, "--test")
    assert r.returncode == 1
    assert "Nenhum teste encontrado" in _texto(r)


def test_erro_do_test_sai_em_utf8_com_saida_redirecionada(tmp_path):
    # O erro que derruba a suíte vai pro stderr; antes saía como ╔ e
    # acento quebrado quando a saída não era o terminal.
    (tmp_path / "x_tests.fj").write_text(
        'import fuji.nao_existe\ntest "t" {\n    esperar(1).ser(1)\n}\n',
        encoding="utf-8")
    r = _rodar_em(tmp_path, "--test", ".")
    assert r.returncode == 1
    erro = r.stderr.decode("utf-8")
    assert "╔══ ERRO FUJI" in erro and "Módulo 'fuji.nao_existe' não encontrado" in erro
    assert "\\u2554" not in erro


def _erro_py_import(monkeypatch, congelado):
    from fuji.bridges import python_bridge
    if congelado:
        monkeypatch.setattr(sys, "frozen", True, raising=False)
    else:
        monkeypatch.delattr(sys, "frozen", raising=False)
    try:
        python_bridge.import_py_module("modulo_que_nao_existe_xyz")
    except RuntimeError as e:
        return str(e)
    raise AssertionError("devia ter dado erro")


def test_py_import_que_falta_fala_portugues_e_manda_instalar(monkeypatch):
    msg = _erro_py_import(monkeypatch, congelado=False)
    assert "Módulo Python 'modulo_que_nao_existe_xyz' não encontrado" in msg
    assert "pip install modulo_que_nao_existe_xyz" in msg
    assert "No module named" not in msg


def test_py_import_no_fuji_exe_nao_manda_usar_pip(monkeypatch):
    msg = _erro_py_import(monkeypatch, congelado=True)
    assert "sem Python traz só a biblioteca padrão" in msg
    assert "pip install" not in msg and "No module named" not in msg


# ── fuji exemplos ────────────────────────────────────────────────────────────

def _rodar_ex(pasta, *args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONPATH=str(RAIZ))
    return subprocess.run(
        [sys.executable, "-m", "fuji", *args],
        cwd=pasta, capture_output=True, text=True, encoding="utf-8", env=env,
    )


def test_exemplos_copia_as_trilhas_com_os_caminhos_da_trilha(tmp_path):
    r = _rodar_ex(tmp_path, "exemplos")
    assert r.returncode == 0, r.stdout + r.stderr
    ex = tmp_path / "fuji-exemplos" / "trilhas"
    for arq in ("robotica/exemplos/ir-ao-alvo.fj", "robotica/arduino/fuji_serial/fuji_serial.ino",
                "engenharia/exemplos/aquecedor.fj", "criptografia/exemplos/comando-assinado.fj"):
        assert (ex / arq).is_file(), arq
    assert "cd fuji-exemplos" in r.stdout
    assert "fuji trilhas/robotica/exemplos/ir-ao-alvo.fj" in r.stdout


def test_exemplos_a_missao_1_roda_de_dentro_da_pasta(tmp_path):
    _rodar_ex(tmp_path, "exemplos")
    ex = tmp_path / "fuji-exemplos"
    r = _rodar_ex(ex, "trilhas/robotica/exemplos/ir-ao-alvo.fj")
    assert r.returncode == 0 and "Chegou no alvo" in r.stdout, r.stdout + r.stderr
    assert (ex / "ir-ao-alvo.html").is_file()


def test_exemplos_nao_apaga_o_que_o_aluno_mudou(tmp_path):
    _rodar_ex(tmp_path, "exemplos")
    arq = tmp_path / "fuji-exemplos" / "trilhas" / "robotica" / "exemplos" / "ir-ao-alvo.fj"
    arq.write_text("// meu robô\n", encoding="utf-8")
    r = _rodar_ex(tmp_path, "exemplos")
    assert r.returncode == 0 and "nada foi apagado" in r.stdout
    assert arq.read_text(encoding="utf-8") == "// meu robô\n"


def test_exemplos_em_outra_pasta(tmp_path):
    r = _rodar_ex(tmp_path, "exemplos", "aula1")
    assert r.returncode == 0
    assert (tmp_path / "aula1" / "trilhas" / "robotica" / "exemplos" / "ir-ao-alvo.fj").is_file()
    assert "cd aula1" in r.stdout


def test_exemplos_com_arquivo_no_lugar_da_pasta_e_erro(tmp_path):
    (tmp_path / "fuji-exemplos").write_text("x", encoding="utf-8")
    r = _rodar_ex(tmp_path, "exemplos")
    assert r.returncode == 1 and "ERRO FUJI" in r.stdout and "outra-pasta" in r.stdout


def test_exemplos_sem_trilhas_manda_pro_github(monkeypatch, capsys, tmp_path):
    from fuji import exemplos
    monkeypatch.setattr(exemplos, "pasta_das_trilhas", lambda: None)
    assert exemplos.copiar_exemplos(str(tmp_path / "x")) is False
    assert "github.com/NovaDev27/fuji/tree/master/trilhas" in capsys.readouterr().out


def test_pacote_sem_python_leva_as_trilhas():
    texto = (RAIZ / "empacotar" / "construir.py").read_text(encoding="utf-8")
    assert "--add-data" in texto and "trilhas" in texto
    assert '"exemplos"' in (RAIZ / "empacotar" / "testar_exe.py").read_text(encoding="utf-8")
