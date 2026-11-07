#!/usr/bin/env python3
"""One-click headless run: step a fresh biosphere and print its report.

Double-click `run.bat` on Windows, `run.command` on macOS or run `./run.sh`.
Any flag the `run` command accepts (`--seed`, `--ticks`, `--founders`,
`--width`, `--height`, `--save`) is forwarded, so
`python run.py --seed 7 --ticks 500 --save world.json` works too.
Unlike `start.py`, this never opens a browser; it exits after the report.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from primordia.cli import main  # noqa: E402  (path setup must come first)


def start(argv=None) -> int:
    """Run one headless biosphere; returns the CLI exit code."""
    args = list(sys.argv[1:] if argv is None else argv)
    return main(["run", *args])


if __name__ == "__main__":
    sys.exit(start())
