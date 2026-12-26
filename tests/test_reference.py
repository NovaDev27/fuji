"""
tests/test_referencia.py: the pages in docs/ can't lie.

Each ```fuji block of the page is run. What comes after `// →` in the comments
is the expected output, line by line and in order. ```fuji-errorr blocks have to
stop with FUJI ERROR containing the text of `// error:`.
"""
import io
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fuji.lexer       import Lexer
from fuji.parser      import Parser
from fuji.interpreter import Interpreter, FujiOutput

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "docs", "reference.md")
STEPS = os.path.join(ROOT, "docs", "getting-started.md")
PAGES = {"reference": PAGE, "getting-started": STEPS}
PYTHON = re.compile(r"FujiOk|FujiErr|NoneType|Traceback|<fn _|Errno|_Expectation|\bNone\b")


def _blocks(kind, page=PAGE):
    text = open(page, encoding="utf-8").read()
    return re.findall(rf"```{kind}\n(.*?)```", text, flags=re.S)


def _run(src, folder):
    out = io.StringIO()
    before = os.getcwd()
    os.chdir(folder)                       # r.animate and friends don't litter the repo
    try:
        Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(src).tokenize()).parse())
    finally:
        os.chdir(before)
    return out.getvalue()


def _expected(src):
    return [m.strip() for m in re.findall(r"//\s*→\s*(.*)$", src, flags=re.M)]


def _cases(kind):
    return [pytest.param(page, i, id=f"{name}-{i + 1}")
            for name, page in PAGES.items()
            for i in range(len(_blocks(kind, page)))]


def test_page_has_examples():
    assert len(_blocks("fuji")) >= 12
    assert len(_blocks("fuji-error")) >= 1
    assert len(_blocks("fuji", STEPS)) >= 6
    assert len(_blocks("fuji-error", STEPS)) >= 1


@pytest.mark.parametrize("page, i", _cases("fuji"))
def test_example_runs_and_shows_what_it_promises(page, i, tmp_path):
    src = _blocks("fuji", page)[i]
    out = _run(src, tmp_path)
    lines = [l.strip() for l in out.splitlines()
              if l.strip() and not l.strip().startswith("test ")]
    assert lines == _expected(src), f"block {i + 1}:\n{src}"
    assert not PYTHON.search(out)


@pytest.mark.parametrize("page, i", _cases("fuji-error"))
def test_error_example_stops_with_the_message(page, i, tmp_path):
    src = _blocks("fuji-error", page)[i]
    expected = re.search(r"//\s*error:\s*(.*)$", src, flags=re.M).group(1).strip()
    with pytest.raises(RuntimeError) as exc:
        _run(src, tmp_path)
    assert "FUJI ERROR" in str(exc.value) and expected in str(exc.value)


@pytest.mark.parametrize("page", PAGES.values(), ids=PAGES.keys())
def test_page_test_passes(page, tmp_path):
    blocks = [b for b in _blocks("fuji", page) if 'test "' in b]
    assert blocks, "the page shows at least one native test"
    for b in blocks:
        out = _run(b, tmp_path)
        assert "FAILED" not in out and "OK" in out


@pytest.mark.parametrize("page", PAGES.values(), ids=PAGES.keys())
def test_page_links_exist(page):
    text = open(page, encoding="utf-8").read()
    links = re.findall(r"\]\(([^)#]+\.md)(?:#([^)]+))?\)", text)
    assert links
    for target, anchor in links:
        path = os.path.normpath(os.path.join(ROOT, "docs", target))
        assert os.path.isfile(path), target
        if anchor:                        # #install → "## Install"
            titles = re.findall(r"^#+\s+(.*)$", open(path, encoding="utf-8").read(), flags=re.M)
            # same rule as GitHub: lowercase, no punctuation, a space becomes a hyphen
            slugs = [re.sub(r"[^\w\- ]", "", t.strip().lower()).replace(" ", "-") for t in titles]
            assert anchor in slugs, (target, anchor)


def test_wrong_unit_stops_before_running(tmp_path):
    """The unit error block promises that not even the print before it shows up."""
    block = next(b for b in _blocks("fuji-error") if 'print("started")' in b)
    out = io.StringIO()
    before = os.getcwd()
    os.chdir(tmp_path)
    try:
        with pytest.raises(RuntimeError) as exc:
            Interpreter(output=FujiOutput(file=out)).run(Parser(Lexer(block).tokenize()).parse())
    finally:
        os.chdir(before)
    assert out.getvalue() == ""
    assert "no line of the program ran" in str(exc.value)


# Each feature added in 0.3 shows up at least once in a tested block.
FEATURES_03 = {
    "value inside text": r'"[^"\n]*\{[a-z]',
    "literal brace {{ }}": r"\{\{",
    "map": r"\.map\(\|",
    "filter": r"\.filter\(\|",
    "for key, value": r"\bfor \w+, \w+ in\b",
    "div": r"\bdiv\b",
    "temperature": r"°C",
    "encrypt": r"\bencrypt\(",
    "decrypt": r"\bdecrypt\(",
    "generate_pair": r"\bgenerate_pair\(",
    "sign with a key pair": r"\bsign_with_private\(",
    "check with a key pair": r"\bcheck_with_public\(",
    "fuji.pins": r"import fuji\.pins",
    "fuji.serial": r"import fuji\.serial",
}


@pytest.mark.parametrize("feature", FEATURES_03)
def test_feature_of_03_has_a_tested_example(feature):
    blocks = "\n".join(_blocks("fuji"))
    assert re.search(FEATURES_03[feature], blocks), feature


def test_robot_has_the_lines_the_title_promises():
    text = open(PAGE, encoding="utf-8").read()
    n, block = re.search(r"## A robot in (\d+) lines\n.*?```fuji\n(.*?)```", text, flags=re.S).groups()
    assert len(block.splitlines()) == int(n)


def test_units_table_matches_the_code():
    from fuji.stdlib.units import _UNITS
    text = open(PAGE, encoding="utf-8").read()
    table = text[text.index("| Quantity |"):text.index("The unit goes right on")]
    on_page = set(re.findall(r"`([^`]+)`", table))
    old = {"grau", "grau/s"}           # old names: they work, but don't show up
    assert on_page == set(_UNITS) - old, set(_UNITS) ^ on_page
