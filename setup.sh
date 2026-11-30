#!/usr/bin/env bash
# lrc-tools setup — delegates to install.sh (same options: --minimal, --full, --extras a,b)
# Default extras: fetch,tui. Use --full to also get librosa onset detection.
# For Windows, use: powershell -ExecutionPolicy Bypass -File install.ps1
set -euo pipefail

cd "$(dirname "$0")"

case "$(uname -s)" in
  MINGW*|CYGWIN*|MSYS*)
    echo "On Windows, use install.ps1 (PowerShell) instead:"
    echo "  powershell -ExecutionPolicy Bypass -File install.ps1"
    exit 1 ;;
esac

exec bash ./install.sh "$@"
