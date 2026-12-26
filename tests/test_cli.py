"""
tests/test_cli.py — `fuji --version`, the install scripts, the exit code,
`--test` without a folder and the `py.` tip in fuji.exe.
The installer uses `fuji --version` to check that it worked, so the version
has to answer and match the package's. The scripts have to install the real
`fuji` command (pip install -e .), which was the hole in phase 1.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

import fuji

ROOT = Path(__file__).resolve().parent.parent


def _run(*args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run(
        [sys.executable, "-m", "fuji", *args],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", env=env,
    )


def test_version_answers_with_the_package_version():
    r = _run("--version")
    assert r.returncode == 0
    assert r.stdout.strip() == f"Fuji {fuji.__version__}"


def test_version_matches_pyproject():
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    m = re.search(r'^version\s*=\s*"([^"]+)"', text, re.M)
    assert m and m.group(1) == fuji.__version__


def test_version_wins_over_other_arguments():
    # `fuji --version file.fj` only shows the version, it doesn't try to run anything.
    r = _run("--version", "does-not-exist.fj")
    assert r.returncode == 0
    assert r.stdout.strip() == f"Fuji {fuji.__version__}"


def test_repl_banner_uses_the_package_version():
    from fuji.cli import BANNER
    assert f"FUJI v{fuji.__version__}" in BANNER


def test_usage_lists_version():
    r = _run("--ast")          # without a file: shows the usage
    assert r.returncode == 1
    assert "fuji --version" in r.stdout


def test_install_dev_ps1_installs_the_command_and_checks():
    s = (ROOT / "install-dev.ps1").read_text(encoding="utf-8")
    assert "pip install --quiet -e ." in s
    assert "fuji.exe" in s and "--version" in s
    assert "python main.py" not in s


def test_install_dev_sh_installs_the_command_and_checks():
    s = (ROOT / "install-dev.sh").read_text(encoding="utf-8")
    assert "pip install --quiet -e ." in s
    assert '"$FUJI_BIN" --version' in s
    assert "python main.py" not in s


def test_install_ps1_without_python_downloads_checks_and_does_not_close_the_window():
    s = (ROOT / "install.ps1").read_text(encoding="utf-8")
    # PowerShell 5 reads a script without a BOM as ANSI: accents would turn into garbage.
    assert s.isascii()
    assert "SHA256SUMS.txt" in s and "Get-FileHash" in s
    assert "DoNotExpandEnvironmentNames" in s          # doesn't break %VARIABLES% in the PATH
    assert "FUJI_UNINSTALL" in s and "FUJI_VERSION" in s
    assert "pip install" not in s and "-m venv" not in s
    # With "irm | iex", an exit would close the person's PowerShell: the only exit
    # is the one at the end, and only when it runs as a file.
    exit_lines = [l.strip() for l in s.splitlines() if l.strip().startswith("exit") or " exit " in l]
    assert exit_lines == ['if ($PSCommandPath -and -not $FujiOk) { exit 1 }']
    # Running in the window itself, fuji already works in it and leaves it on uninstall.
    assert s.count("$env:Path = ") == 2
    assert "fuji --repl" not in s


def test_readme_says_to_paste_irm_iex_on_windows():
    # "powershell -ExecutionPolicy Bypass -c ..." gave a parse error on a real
    # Windows 11 (rehearsal of 2026-12-14); pasted directly it worked, even with
    # the default Restricted policy.
    line = "irm https://raw.githubusercontent.com/NovaDev27/fuji/master/install.ps1 | iex"
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert f"```powershell\n{line}\n```" in readme
    assert "-ExecutionPolicy Bypass -c" not in readme
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "Get-Content -Raw .\\install.ps1 | iex" in ci
    assert "-ExecutionPolicy Restricted" in ci


def test_installers_have_a_plan_b_when_the_github_api_refuses():
    # On 2026-12-14 the macOS CI got a 403 from the API (limit of 60 requests per
    # hour per IP). Without a stable release, the API can't be the only way.
    for name in ("install.sh", "install.ps1"):
        s = (ROOT / name).read_text(encoding="utf-8")
        api = s.index("api.github.com/repos/")
        feed = s.index("/releases.atom")
        assert api < feed, name   # the feed is the last resort
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert ci.count("127.0.0.1 api.github.com") == 2


def test_install_sh_avoids_the_snap_curl():
    # Like the uv and starship installers: snap's curl can't write to the
    # temporary folder, so wget goes instead (or a message that says what to do).
    s = (ROOT / "install.sh").read_text(encoding="utf-8")
    assert "/snap/*)" in s and "sudo snap remove curl" in s
    assert 'DOWNLOADER="$(downloader)" || exit 1' in s
    assert s.index("FUJI_UNINSTALL") < s.index('DOWNLOADER="$(downloader)"')  # uninstalling doesn't need a download
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "/snap/bin/curl" in ci


def test_ci_repeats_only_a_job_that_got_no_machine():
    # actions/runner-images#15291: macOS cancelled after 15 min without running anything.
    # Repeat only that case; never a real failure or a manual cancellation.
    s = (ROOT / ".github" / "workflows" / "retry-no-runner.yml").read_text(encoding="utf-8")
    assert "workflows: [CI, Release]" in s
    assert 'grep -q "not acquired by Runner"' in s and '[ "$steps" = 0 ]' in s
    assert 'grep -q "canceled by"' in s and "real-failure" in s
    assert '"$attempt" -ge 4' in s


def test_install_sh_without_python_downloads_checks_and_does_not_repeat_the_path():
    s = (ROOT / "install.sh").read_text(encoding="utf-8")
    assert s.startswith("#!/bin/sh") and "\r\n" not in s
    assert "SHA256SUMS.txt" in s and "sha256sum" in s and "shasum -a 256" in s
    assert 'grep -q "$MARK" "$RC"' in s                 # running twice changes PATH once
    assert "FUJI_UNINSTALL" in s and "FUJI_VERSION" in s
    assert "pip install" not in s and "-m venv" not in s
    for file in ("linux", "macos", "x64", "arm64"):
        assert file in s


def test_ci_runs_both_installers():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    for step in ("sh install-dev.sh", ".\\install-dev.ps1", "sh install.sh", ".\\install.ps1",
                  "FUJI_UNINSTALL"):
        assert step in ci, step


def test_pyproject_packages_only_the_fuji_folder():
    # Without this pip install -e . fails: setuptools finds fuji/ and tracks/
    # at the root and stops with "Multiple top-level packages discovered".
    import tomllib
    d = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    find = d["tool"]["setuptools"]["packages"]["find"]
    assert find["include"] == ["fuji", "fuji.*"]
    assert d["project"]["scripts"]["fuji"] == "fuji.cli:main"


# ── exit code, --test without a folder, stderr in UTF-8, py. tip ─────────────
# Findings of the fuji.exe proof of concept (2026-12-13).

def _run_in(folder, *args):
    """Runs `fuji` in the given folder WITHOUT forcing UTF-8 by environment variable
    (the way a user runs it), and returns the output in bytes."""
    env = {k: v for k, v in os.environ.items()
           if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    env["PYTHONPATH"] = str(ROOT)
    return subprocess.run([sys.executable, "-m", "fuji", *args],
                          cwd=folder, capture_output=True, env=env)


def _text(r):
    return (r.stdout + r.stderr).decode("utf-8")   # strict: a broken accent fails


def test_program_that_works_exits_with_0(tmp_path):
    (tmp_path / "ok.fj").write_text('print("hi")\n', encoding="utf-8")
    r = _run_in(tmp_path, "ok.fj")
    assert r.returncode == 0 and _text(r).strip() == "hi"


def test_runtime_error_exits_with_1(tmp_path):
    (tmp_path / "e.fj").write_text("let a = 2 m + 3 s\n", encoding="utf-8")
    r = _run_in(tmp_path, "e.fj")
    assert r.returncode == 1
    assert "FUJI ERROR" in _text(r) and "Can't add" in _text(r)


def test_syntax_error_exits_with_1(tmp_path):
    (tmp_path / "s.fj").write_text("print(1 +)\n", encoding="utf-8")
    assert _run_in(tmp_path, "s.fj").returncode == 1


def test_file_that_does_not_exist_exits_with_1(tmp_path):
    r = _run_in(tmp_path, "does_not_exist.fj")
    assert r.returncode == 1 and "not found" in _text(r)
    assert "Looked in:" in _text(r) and "cd folder-name" in _text(r)


def test_file_saved_with_txt_at_the_end_gets_a_rename_tip(tmp_path):
    # Notepad saves "hello.fj" as "hello.fj.txt": the number 1 stumble of beginners.
    (tmp_path / "hello.fj.txt").write_text('print("hi")\n', encoding="utf-8")
    t = _text(_run_in(tmp_path, "hello.fj"))
    assert "Found 'hello.fj.txt'" in t and "hello.fj.txt hello.fj" in t


def test_wrong_file_lists_the_fj_files_in_the_folder(tmp_path):
    (tmp_path / "other.fj").write_text('print("hi")\n', encoding="utf-8")
    t = _text(_run_in(tmp_path, "hello.fj"))
    assert ".fj files in this folder: other.fj" in t


HELLO_LINE = 'print("Zoë, Fuji")\r\n'


def test_hello_fj_saved_in_any_windows_encoding_runs(tmp_path):
    # Rehearsal of 2026-12-14: with a BOM Fuji saw an invisible character in
    # column 1; in ANSI and UTF-16 (PowerShell 5.1's "echo > hello.fj") a raw
    # UnicodeDecodeError from Python came out.
    ways = {
        "utf8_without_bom": HELLO_LINE.encode("utf-8"),
        "utf8_with_bom": HELLO_LINE.encode("utf-8-sig"),
        "ansi_1252": HELLO_LINE.encode("cp1252"),
        "utf16_echo_do_powershell": HELLO_LINE.encode("utf-16"),   # with BOM, little endian
        "utf16_big_endian": b"\xfe\xff" + HELLO_LINE.encode("utf-16-be"),
    }
    for name, data in ways.items():
        (tmp_path / f"{name}.fj").write_bytes(data)
        r = _run_in(tmp_path, f"{name}.fj")
        assert r.returncode == 0, (name, _text(r))
        assert "Zoë, Fuji" in _text(r), (name, _text(r))


def test_test_runner_reads_a_file_with_bom(tmp_path):
    (tmp_path / "count_test.fj").write_bytes(
        'test "total" {\r\n    expect(1 + 1).to_be(2)\r\n}\r\n'.encode("utf-8-sig"))
    r = _run_in(tmp_path, "--test", ".")
    assert r.returncode == 0, _text(r)


def test_several_files_one_with_an_error_runs_the_others_and_exits_with_1(tmp_path):
    (tmp_path / "a.fj").write_text("let x = 1 +\n", encoding="utf-8")
    (tmp_path / "b.fj").write_text('print("b ran")\n', encoding="utf-8")
    r = _run_in(tmp_path, "a.fj", "b.fj")
    assert r.returncode == 1 and "b ran" in _text(r)


def test_test_without_a_folder_uses_the_current_folder(tmp_path):
    (tmp_path / "count_tests.fj").write_text(
        'test "total" {\n    expect(1 + 1).to_be(2)\n}\n', encoding="utf-8")
    r = _run_in(tmp_path, "--test")
    assert r.returncode == 0
    assert "1 suites, 1 cases, 0 failures" in _text(r)


def test_test_in_a_folder_without_tests_is_an_error(tmp_path):
    (tmp_path / "hello.fj").write_text('print("hi")\n', encoding="utf-8")
    r = _run_in(tmp_path, "--test")
    assert r.returncode == 1
    assert "No tests found" in _text(r)


def test_test_error_comes_out_in_utf8_with_redirected_output(tmp_path):
    # The error that brings the suite down goes to stderr; it used to come out
    # as garbled boxes when the output wasn't the terminal.
    (tmp_path / "x_tests.fj").write_text(
        'import fuji.does_not_exist\ntest "t" {\n    expect(1).to_be(1)\n}\n',
        encoding="utf-8")
    r = _run_in(tmp_path, "--test", ".")
    assert r.returncode == 1
    error = r.stderr.decode("utf-8")
    assert "╔══ FUJI ERROR" in error and "The module 'fuji.does_not_exist' was not found" in error
    assert "\\u2554" not in error


def _py_import_error(monkeypatch, frozen):
    from fuji.bridges import python_bridge
    if frozen:
        monkeypatch.setattr(sys, "frozen", True, raising=False)
    else:
        monkeypatch.delattr(sys, "frozen", raising=False)
    try:
        python_bridge.import_py_module("module_that_does_not_exist_xyz")
    except RuntimeError as e:
        return str(e)
    raise AssertionError("it should have failed")


def test_missing_py_import_explains_and_says_how_to_install(monkeypatch):
    msg = _py_import_error(monkeypatch, frozen=False)
    assert "Python module 'module_that_does_not_exist_xyz' was not found" in msg
    assert "pip install module_that_does_not_exist_xyz" in msg
    assert "No module named" not in msg


def test_py_import_in_fuji_exe_does_not_say_to_use_pip(monkeypatch):
    msg = _py_import_error(monkeypatch, frozen=True)
    assert "without Python only includes Python's standard library" in msg
    assert "pip install" not in msg and "No module named" not in msg


# ── fuji examples ────────────────────────────────────────────────────────────

def _run_example(folder, *args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONPATH=str(ROOT))
    return subprocess.run(
        [sys.executable, "-m", "fuji", *args],
        cwd=folder, capture_output=True, text=True, encoding="utf-8", env=env,
    )


def test_examples_copies_the_tracks_with_the_track_paths(tmp_path):
    r = _run_example(tmp_path, "examples")
    assert r.returncode == 0, r.stdout + r.stderr
    ex = tmp_path / "fuji-examples" / "tracks"
    for file in ("robotics/examples/go-to-target.fj", "robotics/arduino/fuji_serial/fuji_serial.ino",
                "engineering/examples/water-heater.fj", "crypto/examples/signed-command.fj"):
        assert (ex / file).is_file(), file
    assert "cd fuji-examples" in r.stdout
    assert "fuji examples/01-hello.fj" in r.stdout


def test_examples_mission_1_runs_from_inside_the_folder(tmp_path):
    _run_example(tmp_path, "examples")
    ex = tmp_path / "fuji-examples"
    r = _run_example(ex, "tracks/robotics/examples/go-to-target.fj")
    assert r.returncode == 0 and "Reached the target" in r.stdout, r.stdout + r.stderr
    assert (ex / "go-to-target.html").is_file()


def test_examples_does_not_erase_what_the_student_changed(tmp_path):
    _run_example(tmp_path, "examples")
    file = tmp_path / "fuji-examples" / "tracks" / "robotics" / "examples" / "go-to-target.fj"
    file.write_text("// my robot\n", encoding="utf-8")
    r = _run_example(tmp_path, "examples")
    assert r.returncode == 0 and "nothing was deleted" in r.stdout
    assert file.read_text(encoding="utf-8") == "// my robot\n"


def test_examples_in_another_folder(tmp_path):
    r = _run_example(tmp_path, "examples", "lesson1")
    assert r.returncode == 0
    assert (tmp_path / "lesson1" / "tracks" / "robotics" / "examples" / "go-to-target.fj").is_file()
    assert "cd lesson1" in r.stdout


def test_examples_with_a_file_in_place_of_the_folder_is_an_error(tmp_path):
    (tmp_path / "fuji-examples").write_text("x", encoding="utf-8")
    r = _run_example(tmp_path, "examples")
    assert r.returncode == 1 and "FUJI ERROR" in r.stdout and "other-folder" in r.stdout


def test_examples_without_tracks_points_to_github(monkeypatch, capsys, tmp_path):
    from fuji import examples
    monkeypatch.setattr(examples, "find_folder", lambda folder: None)
    assert examples.copy_examples(str(tmp_path / "x")) is False
    assert "github.com/NovaDev27/fuji/tree/master/examples" in capsys.readouterr().out


def test_package_without_python_carries_the_tracks():
    text = (ROOT / "packaging" / "build.py").read_text(encoding="utf-8")
    assert "--add-data" in text and "tracks" in text
    assert '"examples"' in (ROOT / "packaging" / "check_exe.py").read_text(encoding="utf-8")
