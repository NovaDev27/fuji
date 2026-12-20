"""
empacotar/instalador.py — gera o instalador de dois cliques (só no Windows).

    python empacotar/construir.py      # antes: gera o zip
    python empacotar/instalador.py     # gera dist-release/fuji-<versão>-windows-x64-instalador.exe

Usa o csc.exe do .NET Framework 4, que já vem no Windows 10 e 11: não baixa nada.
O código do instalador está em empacotar/instalador.cs.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construir  # noqa: E402

AQUI = Path(__file__).resolve().parent
CSC = Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"


def nome_do_instalador() -> str:
    return f"fuji-{construir.versao()}-windows-x64-instalador.exe"


def versao_do_windows(versao: str) -> str:
    """1.2.0rc1 → 1.2.0.0: as propriedades do arquivo só aceitam 4 números."""
    return ".".join((re.match(r"\d+(?:\.\d+)*", versao).group().split(".") + ["0"] * 4)[:4])


def fonte_da_versao(versao: str) -> str:
    return f'''using System.Reflection;
[assembly: AssemblyTitle("Instalador da Fuji")]
[assembly: AssemblyProduct("Fuji")]
[assembly: AssemblyCompany("NovaDev27")]
[assembly: AssemblyVersion("{versao_do_windows(versao)}")]
[assembly: AssemblyInformationalVersion("{versao}")]
namespace FujiInstalador {{ static class Versao {{ public const string Numero = "{versao}"; }} }}
'''


def compilar(saida: Path, fontes: list[Path], recursos: dict[str, Path], *extras: str) -> None:
    subprocess.run([
        str(CSC), "/nologo", "/target:winexe", "/platform:x64", "/optimize+", "/warnaserror+", "/codepage:65001",
        f"/win32manifest:{AQUI / 'instalador.manifest'}", f"/win32icon:{AQUI / 'fuji.ico'}",
        "/r:System.IO.Compression.dll", "/r:System.IO.Compression.FileSystem.dll",
        *[f"/resource:{arq},{nome}" for nome, arq in recursos.items()],
        *extras, f"/out:{saida}", *map(str, fontes),
    ], check=True)


def montar() -> Path:
    if sys.platform != "win32":
        sys.exit("O instalador de dois cliques só é montado no Windows.")
    pacote = construir.SAIDA / construir.nome_do_pacote()
    if not pacote.is_file():
        sys.exit(f"Falta o pacote {pacote.name}: rode antes  python empacotar/construir.py")
    construir.TRABALHO.mkdir(exist_ok=True)
    versao_cs = construir.TRABALHO / "versao.cs"
    versao_cs.write_text(fonte_da_versao(construir.versao()), encoding="utf-8")
    fontes = [AQUI / "instalador.cs", versao_cs]
    desinstalar = construir.TRABALHO / "desinstalar.exe"
    compilar(desinstalar, fontes, {})
    saida = construir.SAIDA / nome_do_instalador()
    compilar(saida, fontes, {"fuji.zip": pacote, "desinstalar.exe": desinstalar})
    print(f"Instalador: {saida} ({saida.stat().st_size / 1e6:.1f} MB)")
    return saida


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    montar()
