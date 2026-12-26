"""
packaging/installer.py — builds the two-click installer (Windows only).

    python packaging/build.py          # first: makes the zip
    python packaging/installer.py      # makes dist-release/fuji-<version>-windows-x64-installer.exe

Uses csc.exe from .NET Framework 4, which already comes with Windows 10 and 11:
it downloads nothing. The installer code is in packaging/installer.cs.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

HERE = Path(__file__).resolve().parent
CSC = Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"


def installer_name() -> str:
    return f"fuji-{build.version()}-windows-x64-installer.exe"


def windows_version(version: str) -> str:
    """1.2.0rc1 → 1.2.0.0: the file properties only accept 4 numbers."""
    return ".".join((re.match(r"\d+(?:\.\d+)*", version).group().split(".") + ["0"] * 4)[:4])


def version_source(version: str) -> str:
    return f'''using System.Reflection;
[assembly: AssemblyTitle("Fuji Installer")]
[assembly: AssemblyProduct("Fuji")]
[assembly: AssemblyCompany("NovaDev27")]
[assembly: AssemblyVersion("{windows_version(version)}")]
[assembly: AssemblyInformationalVersion("{version}")]
namespace FujiInstaller {{ static class BuildVersion {{ public const string Number = "{version}"; }} }}
'''


def compile_it(output: Path, sources: list[Path], resources: dict[str, Path], *extras: str) -> None:
    subprocess.run([
        str(CSC), "/nologo", "/target:winexe", "/platform:x64", "/optimize+", "/warnaserror+", "/codepage:65001",
        f"/win32manifest:{HERE / 'installer.manifest'}", f"/win32icon:{HERE / 'fuji.ico'}",
        "/r:System.IO.Compression.dll", "/r:System.IO.Compression.FileSystem.dll",
        *[f"/resource:{file},{name}" for name, file in resources.items()],
        *extras, f"/out:{output}", *map(str, sources),
    ], check=True)


def assemble() -> Path:
    if sys.platform != "win32":
        sys.exit("The two-click installer is only built on Windows.")
    package = build.OUTPUT / build.package_name()
    if not package.is_file():
        sys.exit(f"The package {package.name} is missing: first run  python packaging/build.py")
    build.WORK.mkdir(exist_ok=True)
    version_cs = build.WORK / "version.cs"
    version_cs.write_text(version_source(build.version()), encoding="utf-8")
    sources = [HERE / "installer.cs", version_cs]
    uninstaller = build.WORK / "uninstall.exe"
    compile_it(uninstaller, sources, {})
    output = build.OUTPUT / installer_name()
    compile_it(output, sources, {"fuji.zip": package, "uninstall.exe": uninstaller})
    print(f"Installer: {output} ({output.stat().st_size / 1e6:.1f} MB)")
    return output


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    assemble()
