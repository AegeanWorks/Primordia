#!/bin/sh
# macOS double-click launcher for a headless run.
set -eu
cd "$(dirname "$0")"
exec sh ./run.sh "$@"
