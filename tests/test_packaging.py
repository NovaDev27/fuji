"""
tests/test_packaging.py — the script that builds Fuji without Python.
The real build (PyInstaller) runs in .github/workflows/release.yml, which
tests the package with packaging/check_exe.py. Here is what can be checked
without PyInstaller: the package name, the tag against the version, and
gpiozero/lgpio (fuji.pins) going only into the linux-arm64 package.
"""
import importlib.util
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("build", ROOT / "packaging" / "build.py")
build = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build)
_spec_i = importlib.util.spec_from_file_location("installer", ROOT / "packaging" / "installer.py")
installer = importlib.util.module_from_spec(_spec_i)
_spec_i.loader.exec_module(installer)


def test_package_name_has_version_system_and_architecture():
    name = build.package_name()
    assert re.fullmatch(rf"fuji-{re.escape(build.version())}-(windows|macos|linux)-(x64|arm64)\.(zip|tar\.gz)", name)
    assert name.endswith(".zip") == name.startswith(f"fuji-{build.version()}-windows")


def test_tag_that_matches_the_version_passes(monkeypatch, capsys):
    monkeypatch.setattr(build, "version", lambda: "0.3.0rc1")
    build.check_tag("v0.3.0-rc1")
    build.check_tag("v0.3.0rc1")
    assert "matches" in capsys.readouterr().out


def test_tag_that_does_not_match_stops_the_build(monkeypatch):
    monkeypatch.setattr(build, "version", lambda: "0.2.1")
    with pytest.raises(SystemExit) as exc:
        build.check_tag("v0.3.0-rc1")
    assert "does not match" in str(exc.value)


def test_release_tests_the_package_and_publishes_only_on_a_tag():
    yml = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert "python -m pip install . pyinstaller==" in yml       # without this fuji.stdlib.* is missing
    assert "python packaging/check_exe.py" in yml
    assert "if: startsWith(github.ref, 'refs/tags/v')" in yml
    for runner in ("windows-latest", "macos-latest", "macos-15-intel", "ubuntu-22.04", "ubuntu-22.04-arm"):
        assert f"runner: {runner}," in yml


def test_release_builds_and_tests_the_two_click_installer():
    yml = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    order = ["packaging/build.py\n", "packaging/check_exe.py", "packaging/installer.py",
             "packaging/check_installer.py\n", "upload-artifact"]
    places = [yml.index(x) for x in order]
    assert places == sorted(places)


def test_installer_name_does_not_confuse_install_ps1():
    # install.ps1 picks the line of SHA256SUMS.txt that ends in -windows-x64.zip.
    name = installer.installer_name()
    assert name == f"fuji-{build.version()}-windows-x64-installer.exe"


@pytest.mark.parametrize("version, expected", [("1.2.0", "1.2.0.0"), ("1.2.0rc1", "1.2.0.0"), ("1.2.0-rc1", "1.2.0.0")])
def test_version_in_the_installer_properties(version, expected):
    assert installer.windows_version(version) == expected


@pytest.mark.skipif(sys.platform != "win32", reason="the two-click installer is only for Windows")
def test_installer_compiles(tmp_path):
    version_cs = tmp_path / "version.cs"
    version_cs.write_text(installer.version_source("9.9.9"), encoding="utf-8")
    out = tmp_path / "uninstall.exe"
    installer.compile_it(out, [installer.HERE / "installer.cs", version_cs], {})
    assert out.stat().st_size > 10_000


def test_uninstall_by_install_ps1_does_not_erase_the_persons_folder():
    ps1 = (ROOT / "install.ps1").read_text(encoding="ascii")     # ASCII: PowerShell 5 reads it as ANSI
    assert "Remove-Item -Recurse -Force -LiteralPath $Dest" not in ps1


@pytest.mark.parametrize("system, file", [("windows", "x64"), ("macos", "arm64"), ("macos", "x64"),
                                          ("linux", "x64")])
def test_pins_do_not_touch_the_other_systems(system, file):
    assert build.pin_extras(system, file) == []


def test_pins_go_along_on_linux_arm64():
    extras = " ".join(build.pin_extras("linux", "arm64"))
    # dynamic import of the factories + entry points (GPIOZERO_PIN_FACTORY) + the lgpio
    # extension
    for piece in ("--collect-submodules gpiozero", "--copy-metadata gpiozero", "--hidden-import lgpio"):
        assert piece in extras


def test_pins_without_gpiozero_stop_the_linux_arm64_build(monkeypatch):
    monkeypatch.setattr(build, "target", lambda: ("linux", "arm64"))
    monkeypatch.setitem(sys.modules, "lgpio", None)
    with pytest.raises(SystemExit) as exc:
        build.check_pins()
    assert "lgpio" in str(exc.value) and "pip install" in str(exc.value)


def test_pins_check_asks_for_nothing_outside_linux_arm64(monkeypatch):
    monkeypatch.setattr(build, "target", lambda: ("windows", "x64"))
    monkeypatch.setitem(sys.modules, "gpiozero", None)
    build.check_pins()      # doesn't exit


def test_release_installs_gpiozero_and_lgpio_only_on_linux_arm64():
    yml = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    step = re.search(r"- name: Raspberry Pi pins.*?\n(?=\n|\s*- )", yml, flags=re.S).group(0)
    assert "if: matrix.name == 'linux-arm64'" in step
    assert "gpiozero==" in step and "lgpio==" in step and "--only-binary lgpio" in step
    # installs before building (build.py checks and stops if it is missing)
    assert yml.index("- name: Raspberry Pi pins") < yml.index("run: python packaging/build.py\n")


def test_check_exe_checks_the_pins_on_linux_arm64():
    src = (ROOT / "packaging" / "check_exe.py").read_text(encoding="utf-8")
    assert "check_pins(exe, tmp)" in src and '"GPIOZERO_PIN_FACTORY": "mock"' in src
