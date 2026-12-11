#!/bin/sh
#
# install.sh — Instalação da Fuji Language (Linux / macOS)
#
# Uso:  chmod +x install.sh && ./install.sh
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

# ── 4. Ativar e instalar dependências ────────────────────────────────────

echo "  → Ativando ambiente virtual..."
# shellcheck disable=SC1091
. .venv/bin/activate

echo "  → Instalando dependências de desenvolvimento..."
$PYTHON -m pip install --quiet pytest pytest-cov

# ── 5. Mensagem final ────────────────────────────────────────────────────

echo ""
echo "╔════════════════════════════════════════════╗"
echo "║     Fuji Language instalada com sucesso!   ║"
echo "╚════════════════════════════════════════════╝"
echo ""
echo "  Ambiente virtual: .venv"
echo ""
echo "  Para ativar o ambiente:"
echo "    . .venv/bin/activate"
echo ""
echo "  Para executar um programa Fuji:"
echo "    python main.py tests/examples/hello.fj"
echo ""
echo "  Para testar tudo:"
echo "    python -m pytest tests/ -v"
echo ""
