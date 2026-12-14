#!/bin/sh
#
# install-dev.sh — Instalação da Fuji com Python, para desenvolver (Linux / macOS)
#
# Uso:  sh install-dev.sh   (para quem mexe no código; quem só usa a Fuji: install.sh)
#

set -e

FUJI_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$FUJI_DIR"

# ── 1. Encontrar o Python 3 ──────────────────────────────────────────────

PYTHON=""

if command -v python3 >/dev/null 2>&1; then
    PYTHON="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON="python"
else
    echo "╔══ ERRO FUJI ══════════════════════════════"
    echo "║  Python 3 não encontrado no PATH."
    echo "║  Instale o Python 3.12+ em:"
    echo "║    https://python.org/downloads/"
    echo "╚═══════════════════════════════════════════"
    exit 1
fi

# ── 2. Verificar versão (>= 3.12) ────────────────────────────────────────

RAW_VER="$($PYTHON --version 2>&1)"
echo "$RAW_VER"

MAJOR="$(echo "$RAW_VER" | sed -n 's/Python \([0-9]*\)\..*/\1/p')"
MINOR="$(echo "$RAW_VER" | sed -n 's/Python [0-9]*\.\([0-9]*\).*/\1/p')"

if [ -z "$MAJOR" ] || [ "$MAJOR" -lt 3 ] || { [ "$MAJOR" -eq 3 ] && [ "$MINOR" -lt 12 ]; }; then
    echo "╔══ ERRO FUJI ══════════════════════════════"
    echo "║  Versão do Python: $MAJOR.$MINOR"
    echo "║  É necessário Python 3.12 ou superior."
    echo "╚═══════════════════════════════════════════"
    exit 1
fi

echo "  ✓ Python $MAJOR.$MINOR detectado"

# ── 3. Ambiente virtual ──────────────────────────────────────────────────

if [ -d ".venv" ]; then
    echo "  ∼ Ambiente virtual .venv já existe, recriando..."
    rm -rf .venv
fi

echo "  → Criando ambiente virtual..."
$PYTHON -m venv .venv

# ── 4. Instalar o comando fuji ───────────────────────────────────────────

# Usa o Python de dentro do .venv pelo caminho, para não instalar no Python
# do sistema por engano.
VENV_PY="$FUJI_DIR/.venv/bin/python"
FUJI_BIN="$FUJI_DIR/.venv/bin/fuji"

echo "  → Instalando o comando fuji..."
if ! "$VENV_PY" -m pip install --quiet -e .; then
    echo "╔══ ERRO FUJI ══════════════════════════════"
    echo "║  Não deu para instalar o comando fuji."
    echo "║  Confira a internet e rode o install-dev.sh de novo."
    echo "╚═══════════════════════════════════════════"
    exit 1
fi

echo "  → Instalando o pytest (para quem mexe no código da Fuji)..."
"$VENV_PY" -m pip install --quiet pytest pytest-cov

# ── 5. Conferir ──────────────────────────────────────────────────────────

if ! VERSAO="$("$FUJI_BIN" --version)"; then
    echo "╔══ ERRO FUJI ══════════════════════════════"
    echo "║  O comando fuji foi instalado mas não respondeu."
    echo "║  Reporte em https://github.com/NovaDev27/fuji/issues"
    echo "╚═══════════════════════════════════════════"
    exit 1
fi

# ── 6. Mensagem final ────────────────────────────────────────────────────

echo ""
echo "╔════════════════════════════════════════════╗"
echo "║     Fuji Language instalada com sucesso!   ║"
echo "╚════════════════════════════════════════════╝"
echo ""
echo "  $VERSAO"
echo ""
echo "  Em cada terminal novo, ative o ambiente antes:"
echo "    . .venv/bin/activate"
echo ""
echo "  Depois é só rodar:"
echo "    fuji tests/examples/hello.fj"
echo ""
echo "  Para testar o interpretador:"
echo "    python -m pytest tests/ -v"
echo ""
