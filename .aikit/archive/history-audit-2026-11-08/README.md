# Primordia cumulative history audit archive (2026-11-08)

This archive preserves the completed cumulative history audit.

- `history_audit.md` - the committed report: baseline 1/2, 54 checkpoint sweep rows
  (`1->3` through `1->161`), the two post-sweep fixes (`162`, `163`), findings and commands.
- `history_test_results.json` - raw sweep results for the checkpoints (commit, subject,
  return code, test count/summary).
- `audit_history_tests.py` - the script that checked out every third commit in a detached
  worktree and ran `python -m unittest discover`.
- `baseline_check.txt` - explicit beginning check: commit 1 has no tests (scaffold), commit 2
  has 17 tests, checkpoint `1->3` has 37 tests.
- `CHECKSUMS.sha256` - SHA-256 for each file above.

The one non-clean sweep row was checkpoint 123 (`ee76e2f`); its three sequential reruns all
reported 284 tests OK. The two gaps found during the audit became Cycles 94 (spaced REPL save
paths, `f089eeb`) and 95 (1,000,000-tile world cap, `c91e87f`).

Current verification at the audit report commit: 338 tests OK and 4/4 gates.
