#!/bin/sh
# Headless one-click run: step a fresh biosphere and print its report.
set -eu
cd "$(dirname "$0")"
if command -v python3 >/dev/null 2>&1; then
    exec python3 run.py "$@"
fi
if command -v python >/dev/null 2>&1; then
    exec python run.py "$@"
fi
echo "Primordia needs Python 3.10+ on PATH." >&2
exit 1
