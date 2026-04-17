#!/usr/bin/env bash
# bootstrap.sh — Validate system deps, create venv, install pdf2md.
#
# Usage: ./scripts/bootstrap.sh [--with-docling]
#
# This script:
#   1. Checks Python >= 3.11 is available
#   2. Checks qpdf is installed
#   3. Creates a virtual environment in .venv/
#   4. Installs pdf2md in editable mode with dev extras
#   5. Optionally installs docling extras
#   6. Runs preflight checks

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
NC='\033[0m'

info()  { echo -e "${GREEN}[✓]${NC} $*"; }
warn()  { echo -e "${YELLOW}[!]${NC} $*"; }
fail()  { echo -e "${RED}[✗]${NC} $*"; exit 1; }

WITH_DOCLING=0
for arg in "$@"; do
    case "$arg" in
        --with-docling) WITH_DOCLING=1 ;;
        *) fail "Unknown argument: $arg" ;;
    esac
done

# ── Python version check ──────────────────────────────────────────────────
PYTHON=""
for candidate in python3.13 python3.12 python3.11 python3; do
    if command -v "$candidate" &>/dev/null; then
        ver=$("$candidate" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
        major="${ver%%.*}"
        minor="${ver#*.}"
        if [ "$major" -ge 3 ] && [ "$minor" -ge 11 ]; then
            PYTHON="$candidate"
            break
        fi
    fi
done

if [ -z "$PYTHON" ]; then
    fail "Python >= 3.11 not found. Please install Python 3.11 or later."
fi
info "Found Python: $($PYTHON --version) ($PYTHON)"

# ── qpdf check ────────────────────────────────────────────────────────────
if command -v qpdf &>/dev/null; then
    info "Found qpdf: $(qpdf --version 2>&1 | head -1)"
else
    warn "qpdf not found. Install it for PDF repair/decrypt support:"
    warn "  macOS:  brew install qpdf"
    warn "  Debian: sudo apt install qpdf"
    warn "  pdf2md will still work but cannot repair malformed or decrypt encrypted PDFs."
fi

# ── Virtual environment ───────────────────────────────────────────────────
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
VENV_DIR="$PROJECT_DIR/.venv"

if [ -d "$VENV_DIR" ]; then
    info "Virtual environment already exists at $VENV_DIR"
else
    info "Creating virtual environment at $VENV_DIR"
    "$PYTHON" -m venv "$VENV_DIR"
fi

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"
info "Activated virtual environment"

# ── Install pdf2md ────────────────────────────────────────────────────────
info "Installing pdf2md in editable mode with dev extras..."
pip install --quiet --upgrade pip
pip install --quiet -e "$PROJECT_DIR[dev]"
info "pdf2md installed"

if [ "$WITH_DOCLING" -eq 1 ]; then
    info "Installing docling extras (this may take a while)..."
    pip install --quiet -e "$PROJECT_DIR[docling]"
    info "Docling extras installed"
fi

# ── Preflight ─────────────────────────────────────────────────────────────
info "Running preflight checks..."
"$PYTHON" "$PROJECT_DIR/scripts/preflight.py"

echo ""
info "Bootstrap complete. Activate the venv with:"
echo "  source $VENV_DIR/bin/activate"
