#!/usr/bin/env bash
# lrc-tools installer (Linux / macOS / WSL)
#
# Works both from a cloned repo and piped from the web:
#   bash install.sh                 # from a clone: editable install of the clone
#   curl -fsSL https://raw.githubusercontent.com/RicknotDev/lrc-tools/main/install.sh | bash
#
# Options:
#   --minimal          base dependencies only
#   --full             everything, including librosa (heavy: numba/llvmlite)
#   --extras a,b       pick extras explicitly (default: fetch,tui)
#   --ref REF          git branch/tag to install when not run from a clone (default: main)
#   --python PATH      use this Python interpreter
#
# Where it installs, in order of preference:
#   1. the active virtualenv / conda env, if any
#   2. pipx, if available and Python is "externally managed" (PEP 668)
#   3. a private venv in ~/.local/share/lrc-tools/venv, if Python is externally managed
#   4. pip --user
#
# Backwards compatible: a first positional argument such as '.' or '.[full]' is
# still accepted (this is how setup.sh used to call it).
set -euo pipefail

REPO_URL="https://github.com/RicknotDev/lrc-tools"
MIN_PY_MINOR=10
EXTRAS="fetch,tui"
REF="main"
PYTHON=""
LOCAL_SPEC=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --minimal) EXTRAS="" ;;
    --full) EXTRAS="full" ;;
    --extras) EXTRAS="${2:-}"; shift ;;
    --extras=*) EXTRAS="${1#*=}" ;;
    --ref) REF="${2:-main}"; shift ;;
    --ref=*) REF="${1#*=}" ;;
    --python) PYTHON="${2:-}"; shift ;;
    --python=*) PYTHON="${1#*=}" ;;
    -h|--help) sed -n '2,24p' "$0" 2>/dev/null || true; exit 0 ;;
    .|.\[*\]) LOCAL_SPEC="$1" ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done

echo "============================================"
echo " lrc-tools installer"
echo "============================================"

case "$(uname -s)" in
  Linux)  PLATFORM="linux" ;;
  Darwin) PLATFORM="macos" ;;
  CYGWIN*|MINGW*|MSYS*)
    echo "On Windows, use install.ps1 (PowerShell) instead:"
    echo "  powershell -ExecutionPolicy Bypass -File install.ps1"
    exit 1 ;;
  *) echo "Unsupported OS: $(uname -s)"; exit 1 ;;
esac
echo "Platform: $PLATFORM"

# ── Find a suitable Python (>= 3.10) ────────────────────────────────────
py_ok() {
  "$1" -c "import sys; sys.exit(0 if sys.version_info >= (3, $MIN_PY_MINOR) else 1)" 2>/dev/null
}

if [[ -n "$PYTHON" ]]; then
  py_ok "$PYTHON" || { echo "Error: $PYTHON is not Python 3.$MIN_PY_MINOR+."; exit 1; }
else
  for cand in python3 python3.14 python3.13 python3.12 python3.11 python3.10 python; do
    if command -v "$cand" &>/dev/null && py_ok "$cand"; then
      PYTHON="$(command -v "$cand")"
      break
    fi
  done
fi

if [[ -z "$PYTHON" ]]; then
  echo "Error: Python 3.$MIN_PY_MINOR or newer was not found."
  if [[ "$PLATFORM" == "macos" ]]; then
    echo "  Install it with: brew install python   (or from https://python.org)"
  else
    echo "  Install it with your package manager, e.g.:"
    echo "    sudo apt install python3 python3-venv python3-pip   # Debian/Ubuntu"
    echo "    sudo dnf install python3 python3-pip                # Fedora"
    echo "    sudo pacman -S python python-pip                    # Arch"
  fi
  exit 1
fi
echo "Python: $("$PYTHON" -c 'import sys; print(sys.version.split()[0])') ($PYTHON)"

# ── What to install ─────────────────────────────────────────────────────
SCRIPT_DIR=""
if [[ -n "${BASH_SOURCE[0]:-}" && -f "${BASH_SOURCE[0]}" ]]; then
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi

EDITABLE=()
if [[ -n "$LOCAL_SPEC" ]]; then
  # Legacy positional spec, resolved relative to the repo.
  [[ -n "$SCRIPT_DIR" ]] || { echo "Error: '$LOCAL_SPEC' needs install.sh to be run from a clone."; exit 1; }
  SPEC="$SCRIPT_DIR${LOCAL_SPEC#.}"
  EDITABLE=(-e)
elif [[ -n "$SCRIPT_DIR" && -f "$SCRIPT_DIR/pyproject.toml" ]] && grep -q '^name = "lrc-tools"' "$SCRIPT_DIR/pyproject.toml"; then
  SPEC="$SCRIPT_DIR${EXTRAS:+[$EXTRAS]}"
  EDITABLE=(-e)
  echo "Source: local clone ($SCRIPT_DIR, editable)"
else
  SPEC="lrc-tools${EXTRAS:+[$EXTRAS]} @ git+${REPO_URL}.git@${REF}"
  echo "Source: $REPO_URL ($REF)"
fi
echo "Extras: ${EXTRAS:-none}"

# ── Pick an install method ──────────────────────────────────────────────
in_venv() {
  "$PYTHON" -c "import sys; sys.exit(0 if sys.prefix != sys.base_prefix else 1)" 2>/dev/null \
    || [[ -n "${CONDA_PREFIX:-}" ]]
}
externally_managed() {
  "$PYTHON" - <<'EOF' 2>/dev/null
import sys, sysconfig, pathlib
p = pathlib.Path(sysconfig.get_path("stdlib")) / "EXTERNALLY-MANAGED"
sys.exit(0 if p.is_file() else 1)
EOF
}

BIN_DIR="$HOME/.local/bin"
VENV_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/lrc-tools/venv"
COMMANDS=(lrc-tools lt lrc-fetch lrc-processor lrc-vis)

ensure_pip() {
  "$1" -m pip --version &>/dev/null && return 0
  echo "pip not found for $1, trying ensurepip..."
  "$1" -m ensurepip --upgrade &>/dev/null && return 0
  echo "Error: pip is not available for $1."
  echo "  Debian/Ubuntu: sudo apt install python3-pip    Fedora: sudo dnf install python3-pip"
  exit 1
}

echo ""
if in_venv; then
  METHOD="active environment"
  echo "Installing into the active environment..."
  ensure_pip "$PYTHON"
  "$PYTHON" -m pip install --upgrade ${EDITABLE[@]+"${EDITABLE[@]}"} "$SPEC"
  VERIFY_PY="$PYTHON"
elif externally_managed && command -v pipx &>/dev/null; then
  METHOD="pipx"
  echo "Python is externally managed (PEP 668); installing with pipx..."
  pipx install --force --python "$PYTHON" ${EDITABLE[@]+"${EDITABLE[@]}"} "$SPEC"
  VERIFY_PY=""
elif externally_managed; then
  METHOD="private venv"
  echo "Python is externally managed (PEP 668); creating a private venv at $VENV_DIR..."
  if ! "$PYTHON" -m venv "$VENV_DIR"; then
    echo "Error: could not create a virtualenv."
    echo "  Debian/Ubuntu: sudo apt install python3-venv   (or install pipx and re-run)"
    exit 1
  fi
  "$VENV_DIR/bin/python" -m pip install --quiet --upgrade pip
  "$VENV_DIR/bin/python" -m pip install --upgrade ${EDITABLE[@]+"${EDITABLE[@]}"} "$SPEC"
  mkdir -p "$BIN_DIR"
  for c in "${COMMANDS[@]}"; do
    [[ -e "$VENV_DIR/bin/$c" ]] && ln -sf "$VENV_DIR/bin/$c" "$BIN_DIR/$c"
  done
  VERIFY_PY="$VENV_DIR/bin/python"
else
  METHOD="pip --user"
  echo "Installing with pip --user..."
  # macOS framework builds put user scripts in ~/Library/Python/X.Y/bin, not ~/.local/bin.
  BIN_DIR="$("$PYTHON" -c 'import os, sysconfig; print(sysconfig.get_path("scripts", os.name + "_user"))' 2>/dev/null || echo "$BIN_DIR")"
  ensure_pip "$PYTHON"
  "$PYTHON" -m pip install --user --upgrade ${EDITABLE[@]+"${EDITABLE[@]}"} "$SPEC"
  VERIFY_PY="$PYTHON"
fi

# ── Verify ──────────────────────────────────────────────────────────────
echo ""
echo "Verifying installation ($METHOD)..."
if [[ -n "$VERIFY_PY" ]]; then
  VER="$("$VERIFY_PY" -c 'from lrc_tools import __version__; print(__version__)' 2>/dev/null || true)"
else
  VER="$("$BIN_DIR/lrc-tools" --version 2>/dev/null | awk '{print $2}' || true)"
fi
if [[ -n "$VER" ]]; then
  echo "  ✓ lrc-tools v$VER installed"
else
  echo "  ✗ Installation could not be verified"
  exit 1
fi

if [[ "$METHOD" != "active environment" && ":$PATH:" != *":$BIN_DIR:"* ]]; then
  # shellcheck disable=SC2088  # "~" is only shown to the user, not expanded
  case "${SHELL:-}" in
    */zsh) RC="~/.zshrc" ;;
    */fish) RC="~/.config/fish/config.fish" ;;
    *) RC="~/.bashrc" ;;
  esac
  echo ""
  echo "NOTE: $BIN_DIR is not in your PATH. Add it with:"
  if [[ "$RC" == *fish* ]]; then
    echo "  fish_add_path $BIN_DIR"
  else
    echo "  echo 'export PATH=\"$BIN_DIR:\$PATH\"' >> $RC && source $RC"
  fi
fi

echo ""
echo "Available commands:"
echo "  lrc-tools       # Open the TUI"
echo "  lrc-fetch       # Download lyrics"
echo "  lrc-processor   # Process lyrics to word-level"
echo "  lrc-vis         # Launch visualizer"
echo ""
echo "Quick start: lrc-tools"
