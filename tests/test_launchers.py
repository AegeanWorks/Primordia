"""One-click launchers: present, CRLF-safe on Windows and pointed at start/run."""

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import run  # noqa: E402  (the project root must be importable first)
import start  # noqa: E402  (the project root must be importable first)

START = ROOT / "start.py"
BATCH = ROOT / "start.bat"
SHELL = ROOT / "start.sh"
COMMAND = ROOT / "start.command"
RUN = ROOT / "run.py"
RUN_BATCH = ROOT / "run.bat"
RUN_SHELL = ROOT / "run.sh"
RUN_COMMAND = ROOT / "run.command"
ATTRIBUTES = ROOT / ".gitattributes"


class LauncherTests(unittest.TestCase):
    def test_every_launcher_exists(self):
        for path in (START, BATCH, SHELL, COMMAND, RUN, RUN_BATCH, RUN_SHELL,
                     RUN_COMMAND, ATTRIBUTES):
            self.assertTrue(path.is_file(), path.name)

    def test_the_batch_file_uses_crlf(self):
        for batch in (BATCH, RUN_BATCH):
            data = batch.read_bytes()
            self.assertEqual(0, data.replace(b"\r\n", b"").count(b"\n"),
                             f"{batch.name} must use CRLF so cmd.exe parses it reliably")

    def test_the_launchers_point_at_start_py(self):
        self.assertIn("start.py", BATCH.read_text(encoding="utf-8"))
        self.assertIn("start.py", SHELL.read_text(encoding="utf-8"))
        self.assertIn("start.sh", COMMAND.read_text(encoding="utf-8"))
        self.assertIn("--open", START.read_text(encoding="utf-8"))

    def test_a_batch_failure_stays_visible(self):
        self.assertIn("pause", BATCH.read_text(encoding="utf-8").lower())

    def test_gitattributes_pins_launcher_line_endings(self):
        attributes = ATTRIBUTES.read_text(encoding="utf-8")
        self.assertIn("*.bat text eol=crlf", attributes)
        self.assertIn("*.sh text eol=lf", attributes)
        self.assertIn("*.command text eol=lf", attributes)

    def test_start_forwards_flags_to_the_web_command(self):
        with mock.patch.object(start, "main", return_value=0) as main:
            self.assertEqual(start.start(["--seed", "7", "--port", "9000"]), 0)
        main.assert_called_once_with(["web", "--open", "--seed", "7", "--port", "9000"])

    def test_the_run_launchers_point_at_run_py(self):
        self.assertIn("run.py", RUN_BATCH.read_text(encoding="utf-8"))
        self.assertIn("run.py", RUN_SHELL.read_text(encoding="utf-8"))
        self.assertIn("run.sh", RUN_COMMAND.read_text(encoding="utf-8"))
        self.assertNotIn("--open", RUN.read_text(encoding="utf-8"))

    def test_a_run_batch_failure_stays_visible(self):
        self.assertIn("pause", RUN_BATCH.read_text(encoding="utf-8").lower())

    def test_run_forwards_flags_to_the_run_command(self):
        with mock.patch.object(run, "main", return_value=0) as main:
            self.assertEqual(run.start(["--seed", "7", "--ticks", "10"]), 0)
        main.assert_called_once_with(["run", "--seed", "7", "--ticks", "10"])

    def test_run_with_no_flags_uses_the_cli_defaults(self):
        with mock.patch.object(run, "main", return_value=0) as main:
            self.assertEqual(run.start([]), 0)
        main.assert_called_once_with(["run"])


if __name__ == "__main__":
    unittest.main()
