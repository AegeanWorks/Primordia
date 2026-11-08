# Primordia cumulative history audit

This report verifies the project in cumulative commit ranges: **1 -> 3, 1 -> 6, 1 -> 9,
1 -> 12, 1 -> 15, 1 -> 18, ... 1 -> End**. Commit 1 is `7dcbc6c` (`chore(seed): scaffold
primordia via aikit new`). Each checkpoint was checked out in a detached worktree and its
own test suite was run there.

## Baseline: the beginning

| # | Commit | Subject | Tests | Result |
|---|---|---|---|---|
| 1 | `7dcbc6c` | chore(seed): scaffold primordia via aikit new | 0 | baseline scaffold; no code/tests |
| 2 | `0b9302c` | feat(genome): add bounded gene vector with mutation, crossover and distance | 17 | OK |

Commit 1 is the scaffold, so it has no test suite (`python -m unittest discover` reports
`Ran 0 tests` and `NO TESTS RAN`). Commit 2 adds the genome package and its 17 tests. The
first cumulative checkpoint, `1 -> 3`, covers commits 2 and 3 and runs 37 tests.

## Checkpoints

| # | Commit | Subject | Tests | Result |
|---|---|---|---|---|
| 3 | `a7b0d3c` | feat(engine): add the seasonal world and the deterministic tick loop | 37 tests | OK |
| 6 | `1949e5a` | feat(web): serve the observatory and add god-mode interventions | 79 tests | OK |
| 9 | `a751998` | fix(world,cli): validate world configs and fail friendly on impossible values | 86 tests | OK |
| 12 | `564afa1` | fix(web,cli): cache headers, quiet favicon, capped forms and session persistence | 95 tests | OK |
| 15 | `ebe815a` | fix(save): refuse folders and report unreadable saves cleanly | 99 tests | OK |
| 18 | `ecd1cbd` | chore(ledger): close the primordia-fixes-v2 task | 106 tests | OK |
| 21 | `5a1875e` | fix(determinism): hash the full replay state and count the living only | 125 tests | OK |
| 24 | `77435d8` | chore(web): record the deliberate ctrl-c discard for the hygiene gate | 125 tests | OK |
| 27 | `a75e173` | fix(save): preserve energy type and the species threshold | 129 tests | OK |
| 30 | `0f26359` | chore(ledger): close the primordia-audit-v4 task | 132 tests | OK |
| 33 | `1189b6d` | feat(web): add interactive phylogenetic tree to observatory | 139 tests | OK |
| 36 | `3273e9a` | chore(ledger): close the primordia-observatory-v5 task | 142 tests | OK |
| 39 | `d281ed0` | chore(license): switch project to AGPL-3.0 | 151 tests | OK |
| 42 | `f0c40aa` | docs(licensing): clarify AECL terms and declare package license metadata | 151 tests | OK |
| 45 | `fa34718` | feat(presentation): add reviewed media and project identity | 151 tests | OK |
| 48 | `8131536` | chore(media): approve social previews and drop rejected captures | 151 tests | OK |
| 51 | `6006e5f` | feat(brand): publish model-rendered, individually reviewed identity | 151 tests | OK |
| 54 | `099c82c` | docs(readme): explain AI-generated brand assets clearly | 151 tests | OK |
| 57 | `a590b77` | docs(readme): add license and AIKit badges under the banner | 151 tests | OK |
| 60 | `406879d` | docs(readme): document the assets directory in the tree | 151 tests | OK |
| 63 | `bf3a99b` | docs(media): add seed-7 observatory keeper, correct ui flag | 168 tests | OK |
| 66 | `87d124e` | docs(readme): record 173 tests and negative-count refusals (audit wave-2) | 173 tests | OK |
| 69 | `24d656e` | fix(web): draw pre-rolled observatory trend history | 187 tests | OK |
| 72 | `c4bc329` | fix(web): label god controls and post urlencoded forms | 195 tests | OK |
| 75 | `5aa3c0a` | feat(web): open downloaded saves in the observatory | 204 tests | OK |
| 78 | `1164884` | fix(save): refuse malformed snapshots instead of crashing | 214 tests | OK |
| 81 | `2cf00b0` | feat(web): name the closest lineage to speciation | 218 tests | OK |
| 84 | `115439a` | fix(web): name the history start for loaded saves | 224 tests | OK |
| 87 | `f1570da` | fix(fossil): name extinction ancestors in reports | 229 tests | OK |
| 90 | `a189af6` | fix(engine): make hunting pay per wound and align the hunt threshold | 235 tests | OK |
| 93 | `0b851c4` | fix(shocks): make radiation bursts speciate at the default share | 239 tests | OK |
| 96 | `943ef4f` | feat(web): name the world in the save action | 244 tests | OK |
| 99 | `87d2217` | feat(web): explain a dead world and name its recovery | 249 tests | OK |
| 102 | `e05bb17` | feat(web): keep the ecology charts readable on a phone | 252 tests | OK |
| 105 | `5c9c95e` | feat(save): remember the founder count | 258 tests | OK |
| 108 | `7a349c7` | feat(web): name the founders in the header | 260 tests | OK |
| 111 | `de30be0` | feat(web): make phylogeny nodes keyboard-focusable | 264 tests | OK |
| 114 | `f7d89f2` | feat(web): preserve trend history in web saves | 269 tests | OK |
| 117 | `7580bb3` | feat(web): label the ecology chart axes | 276 tests | OK |
| 120 | `082cd51` | feat(web): mark the last kill on the map | 281 tests | OK |
| 123 | `ee76e2f` | feat(web): timestamp the last shock line | 284 tests | FAILED (errors=1) |
| 126 | `2559838` | feat(engine): attribute kills to the hunter lineage | 289 tests | OK |
| 129 | `3ba417c` | feat(web): name the tile temperature on inspection | 292 tests | OK |
| 132 | `928e79e` | feat(web): rank species by kills | 297 tests | OK |
| 135 | `0fceca9` | feat(web): name the water share in saves | 303 tests | OK |
| 138 | `f1201cd` | feat(web): let presets choose the water share | 307 tests | OK |
| 141 | `82e53d4` | feat(web): hue the last-kill ring by hunter lineage | 310 tests | OK |
| 144 | `e221df0` | feat(web): mark the last shock on the trend charts | 313 tests | OK |
| 147 | `eee131b` | feat(web): honor reduced motion preferences | 316 tests | OK |
| 150 | `9d208a6` | fix(web): keep panel scroll through live steps | 321 tests | OK |
| 153 | `1b17b7a` | fix(web): keep the inspected map tile in view | 325 tests | OK |
| 156 | `5242a40` | feat(web): frame the pinned species column | 328 tests | OK |
| 159 | `0472433` | fix(sim): count the founders actually placed | 332 tests | OK |
| 161 | `55e522a` | fix(web): expire the page notice while paused | 334 tests | OK |
| 162 | `f089eeb` | fix(cli): accept spaced REPL save paths | 335 tests | OK |
| 163 | `c91e87f` | fix(config): cap a world at one million tiles | 338 tests | OK |

The sweep stopped at `55e522a` (334 tests); the report adds the two fix commits that followed,
`f089eeb` (335) and current HEAD `c91e87f` (338).

## Findings

1. **Checkpoint 123 (`ee76e2f`, Cycle 55) was the only non-clean sweep row.** The first run
   reported `Ran 284 tests ... FAILED (errors=1)`. Three sequential reruns of the same
   checkpoint each reported `Ran 284 tests ... OK`, and the checkpoint is otherwise clean. The
   one-off error did not reproduce; the sweep ran while the main-tree suite was also active, so
   this is recorded as a load/concurrency flake, not a red commit. No code at that checkpoint
   was changed.
2. **Cycle 94 gap: the REPL split save paths on spaces.** The early `save`/CLI commit used
   `raw.split()`, so `save C:\...\repl space\world.json` wrote a file named `repl` and
   ignored the rest. Fixed in `f089eeb`; the REPL now takes the full remainder and strips one
   matching quote pair. Before/after: wrong path `True`/intended `False` -> wrong `False`/
   intended `True`; 335 tests.
3. **Cycle 95 gap: `WorldConfig` did not cap the tile product.** A huge CLI size or a save
   with huge dimensions could reach `Engine` and allocate a huge world. Fixed in `c91e87f`
   with `MAX_WORLD_TILES = 1_000_000`; a 1001x1000 world now fails before allocation with
   `the world has 1001000 tiles; the limit is 1000000`. The CLI exits 2 and save loading raises
   `SaveError`; 338 tests.

## Verification commands

- Per checkpoint: `python -m unittest discover` in a detached worktree at the commit. The
  table above is the result of the full 54-row sweep.
- Current HEAD:
  - `python -m unittest discover` -> `Ran 338 tests ... OK`
  - `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- Cycle 95 refusal:
  - `python -m primordia run --width 1001 --height 1000 --ticks 0` ->
    `error: the world has 1001000 tiles; the limit is 1000000` and exit 2.
- Cycle 94 refusal:
  - before: `saved C:\...\opencode\repl`; wrong path `True`, intended `False`.
  - after: `saved C:\...\opencode\repl space\world.json`; wrong `False`, intended `True`.

The sweep's raw result file is `history_test_results.json` in the session temp directory; the
table above is the durable record. The one non-clean row is explicitly rerun and explained.

## Archive

The completed audit is archived under `.aikit/archive/history-audit-2026-11-08/` and as
`.aikit/archive/primordia-history-audit-2026-11-08.zip`. The folder holds this report, the raw
sweep result, the sweep script, the baseline transcript and a `CHECKSUMS.sha256` manifest.

The full project snapshot (code, tests, assets, docs and this report) is archived as
`.aikit/archive/primordia-project-2026-11-08.zip` with a top-level `primordia/` folder; its
SHA-256 is in `.aikit/archive/primordia-project-2026-11-08.zip.sha256`.

