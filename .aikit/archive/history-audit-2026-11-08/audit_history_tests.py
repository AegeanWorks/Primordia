"""Verify every cumulative history checkpoint: 1->3, 1->6, ..., 1->End."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Yunus-Emre\Desktop\portable_agent_kit\projects\primordia")
WT = Path(r"C:\Users\Yunus-Emre\AppData\Local\Temp\opencode\primordia-history")
OUT = Path(r"C:\Users\Yunus-Emre\AppData\Local\Temp\opencode\history_test_results.json")

log = subprocess.check_output(
    ["git", "-C", str(ROOT), "log", "--reverse", "--format=%H\t%s"], text=True)
commits = [line.split("\t", 1) for line in log.splitlines() if line]
checkpoints = list(range(3, len(commits) + 1, 3))
if checkpoints[-1] != len(commits):
    checkpoints.append(len(commits))

results = []
for number in checkpoints:
    commit, subject = commits[number - 1]
    subprocess.run(["git", "-C", str(WT), "checkout", "--detach", commit],
                   check=True, capture_output=True, text=True)
    proc = subprocess.run([sys.executable, "-m", "unittest", "discover"],
                          cwd=WT, capture_output=True, text=True, timeout=300)
    output = (proc.stdout or "") + (proc.stderr or "")
    lines = [line for line in output.splitlines()
             if line.startswith("Ran ") or line == "OK" or line.startswith("FAILED")]
    record = {"index": number, "commit": commit, "subject": subject,
              "returncode": proc.returncode, "summary": lines[-3:]}
    results.append(record)
    print(f"{number:3d} {commit[:8]} {proc.returncode} {' | '.join(lines[-3:])}", flush=True)

OUT.write_text(json.dumps(results, indent=2), encoding="utf-8")
print(f"wrote {OUT}")
