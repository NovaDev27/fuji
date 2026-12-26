"""
empacotar/testar_exe.py — testa o PACOTE gerado (zip/tar.gz), não o código-fonte.

    python empacotar/testar_exe.py [dist-release/fuji-....zip]

Extrai o pacote numa pasta nova (com espaço e acento no nome) e roda o
executável com um ambiente sem variáveis do Python: versão, cada módulo da
biblioteca padrão da Fuji, as 4 suítes nativas, os blocos das páginas da
documentação, REPL, robô animado, ponte py., fuji.pinos e código de saída.
No Linux arm64 (pacote do Raspberry Pi) confere também que o gpiozero e o
lgpio foram junto, usando a placa de mentira do gpiozero.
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

RAIZ = Path(__file__).resolve().parent.parent
SUITES = ["tests/examples", "trilhas/engenharia/exemplos",
          "trilhas/robotica/exemplos", "trilhas/criptografia/exemplos",
          "trilhas/financeiro/exemplos"]
PAGINAS = ["docs/referencia.md", "docs/primeiros-passos.md"]
PITON = re.compile(r"FujiOk|FujiErr|NoneType|Traceback|<fn _|Errno|_Expectation|\bNone\b")

falhas: list[str] = []


def conferir(ok: bool, nome: str, detalhe: str = "") -> None:
    print(("ok     " if ok else "FALHOU ") + nome)
    if not ok:
        falhas.append(nome)
        if detalhe:
            print("       " + detalhe[:600].replace("\n", "\n       "))


def ambiente() -> dict:
    """Sem PYTHONPATH/PYTHONHOME etc. e com um PATH mínimo, sem o Python do runner."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env["PATH"] = (os.path.join(os.environ.get("SYSTEMROOT", r"C:\Windows"), "System32")
                   if sys.platform == "win32" else "/usr/bin:/bin")
    env["FUJI_LANG"] = "pt"              # as trilhas e os documentos estão em português
    return env


def rodar(exe: Path, *args, pasta: Path, entrada: str | None = None, env_extra: dict | None = None):
    env = {**ambiente(), **(env_extra or {})}
    r = subprocess.run([str(exe), *args], cwd=pasta, env=env, capture_output=True,
                       input=entrada.encode("utf-8") if entrada is not None else None, timeout=120)
    return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")


def extrair(pacote: Path, destino: Path) -> Path:
    shutil.unpack_archive(str(pacote), str(destino))
    exe = destino / "fuji" / ("fuji.exe" if sys.platform == "win32" else "fuji")
    if not exe.exists():
        sys.exit(f"Executável não encontrado dentro do pacote: {exe}")
    return exe


def testar(exe: Path, tmp: Path) -> None:
    with open(RAIZ / "pyproject.toml", "rb") as f:
        versao = tomllib.load(f)["project"]["version"]
    rc, out, err = rodar(exe, "--version", pasta=tmp)
    conferir(rc == 0 and out.strip() == f"Fuji {versao}", f"--version = Fuji {versao}", out + err)

    # cada módulo da biblioteca padrão precisa ter ido junto
    for mod in sorted(p.stem for p in (RAIZ / "fuji" / "stdlib").glob("*.py") if p.stem != "__init__"):
        arq = tmp / f"mod_{mod}.fj"
        arq.write_text(f'import fuji.{mod}\nprint("ok")\n', encoding="utf-8")
        rc, out, err = rodar(exe, arq.name, pasta=tmp)
        conferir(rc == 0 and out.strip() == "ok", f"import fuji.{mod}", out + err)

    for suite in SUITES:
        rc, out, err = rodar(exe, "--test", pasta=RAIZ / suite)     # sem pasta = pasta atual
        conferir(rc == 0 and " 0 falhas" in out, f"--test {suite}", out[-600:] + err)

    for pagina in PAGINAS:
        texto = (RAIZ / pagina).read_text(encoding="utf-8")
        for tipo in ("fuji", "fuji-erro"):
            for i, src in enumerate(re.findall(rf"```{tipo}\n(.*?)```", texto, flags=re.S)):
                d = Path(tempfile.mkdtemp(dir=tmp))
                (d / "bloco.fj").write_text(src, encoding="utf-8")
                rc, out, err = rodar(exe, "bloco.fj", pasta=d)
                if tipo == "fuji":
                    linhas = [l.strip() for l in out.splitlines()
                              if l.strip() and not l.strip().startswith("teste ")]
                    esperado = [m.strip() for m in re.findall(r"//\s*→\s*(.*)$", src, flags=re.M)]
                    ok = rc == 0 and linhas == esperado and not PITON.search(out + err)
                else:
                    esperado = re.search(r"//\s*erro:\s*(.*)$", src, flags=re.M).group(1).strip()
                    ok = rc == 1 and "ERRO FUJI" in out + err and esperado in out + err
                conferir(ok, f"{pagina} bloco {tipo} {i + 1}", f"esperado={esperado!r}\n{out}{err}")

    rc, out, err = rodar(exe, "--repl", pasta=tmp, entrada="let x = 2 + 3\nprint(x)\nsair\n")
    conferir(rc == 0 and "5" in out and "Até logo" in out, "REPL", out + err)

    # O aluno do comando de uma linha não tem o código: `fuji exemplos` entrega as trilhas.
    d = Path(tempfile.mkdtemp(dir=tmp))
    rc, out, err = rodar(exe, "exemplos", pasta=d)
    ex = d / "fuji-exemplos"
    conferir(rc == 0 and (ex / "trilhas/robotica/exemplos/ir-ao-alvo.fj").is_file()
             and (ex / "trilhas/engenharia/exemplos/aquecedor.fj").is_file(),
             "fuji exemplos copia as trilhas", out + err)
    rc, out, err = rodar(exe, "trilhas/robotica/exemplos/ir-ao-alvo.fj", pasta=ex)
    conferir(rc == 0 and "Chegou no alvo" in out and (ex / "ir-ao-alvo.html").exists()
             and (ex / "ir-ao-alvo.html").stat().st_size > 1000,
             "robô: missão 1 roda de dentro do fuji-exemplos e gera o HTML", out + err)
    rc, out, err = rodar(exe, "--test", "trilhas/robotica/exemplos", pasta=ex)
    conferir(rc == 0 and " 0 falhas" in out, "fuji-exemplos: --test da robótica", out[-600:] + err)

    # O padrão é inglês: `fuji examples` entrega os programas em inglês.
    ingles = {"FUJI_LANG": ""}
    rc, out, err = rodar(exe, "examples", pasta=d, env_extra=ingles)
    en = d / "fuji-examples"
    conferir(rc == 0 and (en / "examples/01-hello.fj").is_file(), "fuji examples copia os exemplos", out + err)
    rc, out, err = rodar(exe, "--test", "examples", pasta=en, env_extra=ingles)
    conferir(rc == 0 and " 0 failures" in out, "fuji-examples: --test em inglês", out[-600:] + err)

    (tmp / "numpy.fj").write_text("import py.numpy as np\n", encoding="utf-8")
    rc, out, err = rodar(exe, "numpy.fj", pasta=tmp)
    conferir(rc == 1 and "biblioteca padrão do Python" in out + err and "pip install" not in out + err,
             "py.numpy: erro claro, sem mandar usar pip", out + err)

    (tmp / "pyjson.fj").write_text('import py.json as pj\nprint(pj.dumps([1, 2]))\n', encoding="utf-8")
    rc, out, err = rodar(exe, "pyjson.fj", pasta=tmp)
    conferir(rc == 0 and out.strip() == "[1, 2]", "py.json (biblioteca padrão do Python) funciona", out + err)

    (tmp / "erro.fj").write_text("let a = 2 m + 3 s\n", encoding="utf-8")
    rc, out, err = rodar(exe, "erro.fj", pasta=tmp)
    conferir(rc == 1 and "ERRO FUJI" in out + err, "ERRO FUJI sai com código 1", out + err)

    # Como os editores do Windows salvam: com BOM, em UTF-16 (echo > do PowerShell 5.1) e em ANSI.
    for nome, codif in (("bom", "utf-8-sig"), ("utf16", "utf-16"), ("ansi", "cp1252")):
        (tmp / f"ola_{nome}.fj").write_bytes('print("Olá, Fuji")\r\n'.encode(codif))
        rc, out, err = rodar(exe, f"ola_{nome}.fj", pasta=tmp)
        conferir(rc == 0 and "Olá, Fuji" in out, f"ola.fj salvo em {codif} roda", out + err)

    vazia = tmp / "pasta-vazia"
    vazia.mkdir()
    rc, out, err = rodar(exe, "ola.fj", pasta=vazia)
    conferir(rc == 1 and "Procurei em:" in out + err, "arquivo sumido mostra onde procurou", out + err)

    testar_pinos(exe, tmp)


def eh_linux_arm64() -> bool:
    return sys.platform.startswith("linux") and platform.machine().lower() in ("aarch64", "arm64")


PINOS_MOCK = """import fuji.pinos as pinos

let led = pinos.saida(17)
led.ligar()
let luz = pinos.pwm(18)
luz.definir(0.25)
let braco = pinos.servo(12)
braco.mover(90 grau)
print(pinos.modo())
print(led.ligado)
print(luz.valor)
print(braco.angulo)
pinos.fechar()
"""


def testar_pinos(exe: Path, tmp: Path) -> None:
    """fuji.pinos no pacote. O runner não é um Raspberry: não há pino de verdade aqui."""
    # Em todo sistema: pino de verdade sem Raspberry = ERRO FUJI em português, sem traceback.
    (tmp / "pino_real.fj").write_text("import fuji.pinos as pinos\nlet led = pinos.saida(17)\n",
                                      encoding="utf-8")
    rc, out, err = rodar(exe, "pino_real.fj", pasta=tmp)
    conferir(rc == 1 and "ERRO FUJI — Pinos" in out + err and "Traceback" not in out + err,
             "fuji.pinos sem Raspberry: erro claro", out + err)

    if not eh_linux_arm64():
        return      # só o pacote linux-arm64 (Raspberry Pi) leva o gpiozero e o lgpio

    # O lgpio é extensão em C: carregar prova que a .so (e o que ela usa) foi junto.
    for mod in ("gpiozero", "lgpio"):
        (tmp / f"py_{mod}.fj").write_text(f'import py.{mod} as m\nprint("ok")\n', encoding="utf-8")
        rc, out, err = rodar(exe, f"py_{mod}.fj", pasta=tmp)
        conferir(rc == 0 and out.strip() == "ok", f"linux-arm64: {mod} vai junto e carrega", out + err)

    # O caminho do Raspberry de verdade (gpiozero), com a placa de mentira do gpiozero.
    # GPIOZERO_PIN_FACTORY só acha a fábrica pelos entry points: prova o --copy-metadata.
    (tmp / "pinos_mock.fj").write_text(PINOS_MOCK, encoding="utf-8")
    rc, out, err = rodar(exe, "pinos_mock.fj", pasta=tmp,
                         env_extra={"GPIOZERO_PIN_FACTORY": "mock",
                                    "GPIOZERO_MOCK_PIN_CLASS": "mockpwmpin"})
    linhas = [l.strip() for l in out.splitlines() if l.strip()]
    conferir(rc == 0 and linhas == ["raspberry", "true", "0.25", "90 grau"],
             "linux-arm64: fuji.pinos pelo gpiozero (placa de mentira, com PWM e servo)", out + err)


def main() -> None:
    if len(sys.argv) > 1:
        pacote = Path(sys.argv[1])
    else:
        achados = sorted((RAIZ / "dist-release").glob("fuji-*"))
        achados = [p for p in achados if p.suffix != ".exe"]     # o instalador tem teste próprio
        if len(achados) != 1:
            sys.exit(f"Esperava 1 pacote em dist-release/, achei {len(achados)}.")
        pacote = achados[0]
    print(f"Pacote: {pacote.name}")
    with tempfile.TemporaryDirectory() as base:
        tmp = Path(base) / "pasta com espaço e ção"
        tmp.mkdir()
        exe = extrair(pacote, tmp / "instalado")
        testar(exe, tmp)
    print(f"\n{len(falhas)} falha(s)" + (": " + ", ".join(falhas) if falhas else ""))
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
