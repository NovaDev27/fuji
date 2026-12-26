#!/bin/sh
#
# install-dev.sh — installs Fuji with Python, for working on it (Linux / macOS)
#
# Use:  sh install-dev.sh   (for working on the code; to just use Fuji: install.sh)
#

set -e

FUJI_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$FUJI_DIR"

# ── 1. Find Python 3 ─────────────────────────────────────────────────────

PYTHON=""

if command -v python3 >/dev/null 2>&1; then
    PYTHON="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON="python"
else
    echo "╔══ FUJI ERROR ═════════════════════════════"
    echo "║  Python 3 was not found in the PATH."
    echo "║  Install Python 3.12+ from:"
    echo "║    https://python.org/downloads/"
    echo "╚═══════════════════════════════════════════"
    exit 1
fi

# ── 2. Check the version (>= 3.12) ───────────────────────────────────────

RAW_VER="$($PYTHON --version 2>&1)"
echo "$RAW_VER"

MAJOR="$(echo "$RAW_VER" | sed -n 's/Python \([0-9]*\)\..*/\1/p')"
MINOR="$(echo "$RAW_VER" | sed -n 's/Python [0-9]*\.\([0-9]*\).*/\1/p')"

if [ -z "$MAJOR" ] || [ "$MAJOR" -lt 3 ] || { [ "$MAJOR" -eq 3 ] && [ "$MINOR" -lt 12 ]; }; then
    echo "╔══ FUJI ERROR ═════════════════════════════"
    echo "║  Python version: $MAJOR.$MINOR"
    echo "║  Python 3.12 or newer is needed."
    echo "╚═══════════════════════════════════════════"
    exit 1
fi

echo "  ✓ Python $MAJOR.$MINOR found"

# ── 3. Virtual environment ───────────────────────────────────────────────

if [ -d ".venv" ]; then
    echo "  ∼ The virtual environment .venv already exists, creating it again..."
    rm -rf .venv
fi

echo "  → Creating the virtual environment..."
$PYTHON -m venv .venv

# ── 4. Install the fuji command ──────────────────────────────────────────

# Uses the Python inside .venv by its path, so nothing is installed into the
# system Python by mistake.
VENV_PY="$FUJI_DIR/.venv/bin/python"
FUJI_BIN="$FUJI_DIR/.venv/bin/fuji"

echo "  → Installing the fuji command..."
if ! "$VENV_PY" -m pip install --quiet -e .; then
    echo "╔══ FUJI ERROR ═════════════════════════════"
    echo "║  Could not install the fuji command."
    echo "║  Check your internet and run install-dev.sh again."
    echo "╚═══════════════════════════════════════════"
    exit 1
fi

echo "  → Installing pytest (for working on Fuji's code)..."
"$VENV_PY" -m pip install --quiet pytest pytest-cov

# ── 5. Check ─────────────────────────────────────────────────────────────

if ! VERSION="$("$FUJI_BIN" --version)"; then
    echo "╔══ FUJI ERROR ═════════════════════════════"
    echo "║  The fuji command was installed but did not answer."
    echo "║  Report it at https://github.com/NovaDev27/fuji/issues"
    echo "╚═══════════════════════════════════════════"
    exit 1
fi

# ── 6. Last message ──────────────────────────────────────────────────────

echo ""
echo "╔════════════════════════════════════════════╗"
echo "║          Fuji Language installed!          ║"
echo "╚════════════════════════════════════════════╝"
echo ""
echo "  $VERSION"
echo ""
echo "  In each new terminal, turn the environment on first:"
echo "    . .venv/bin/activate"
echo ""
echo "  Then just run:"
echo "    fuji tests/examples/hello.fj"
echo ""
echo "  To test the interpreter:"
echo "    python -m pytest tests/ -v"
echo ""
