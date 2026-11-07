# Primordia Improvement Cycle Record

Append-only log of continuous-improvement cycles. Each entry names the area, the defect and its
evidence, the fix, the screenshot pair, the played run, and the gates.

## Cycle 1 - 2026-11-07 - Observatory trend history for pre-rolled worlds

**Area**: UI readability / observatory data (trend charts).

**Defect**: `python -m primordia web --seed 7 --ticks 500` stepped the world to tick 500 before
serving, but the CLI never sampled history. `make_handler` therefore opened the session with one
point, and the "Ecology trends & population history" panel rendered "Step the world to watch
population trends unfold" on a 500-tick world. This is the project's documented cold-start
command and the screenshot keeper's setup.

**Evidence**: `assets/screenshots/cycle-baseline-2026-11-07.png` (pre-fix build `7bfae7d`,
seed 7, tick 500, 1440x900, headless Edge); the chart panel is empty. After the fix, the same
command and viewport render the full population/species curves in
`assets/screenshots/cycle1-trends-after-2026-11-07.png`.

**Fix**: `cli._pre_roll` samples `web.record_history_point` from tick 0 at a fixed cadence
(`PRE_ROLL_POINTS = 60`); `web.serve` accepts an optional `history` and forwards it to
`make_server`; `make_handler` trims supplied history to `MAX_HISTORY` (500). Save format,
payload keys, stepping and determinism are untouched. ADR-019.

**Tests**: failing-first additions: `test_web_pre_roll_records_history_for_the_charts`,
`test_a_bare_web_view_starts_history_at_the_current_tick`,
`test_serve_passes_a_pre_rolled_history_to_the_server`,
`test_a_supplied_history_is_served_and_capped_to_the_ring`. Suite: 183 -> 187, all pass.

**Played run**: Playwright (Edge, 1440x900) opened the seed-7/tick-500 observatory, clicked
**Play**, waited for `playing 8x`, and played 3 s. Before: tick 500, population 108, 3 species.
After: tick 524, population 133, 3 species; DOM tick 524; `/history.json` 88 points (tick 0 to
524); 648 map tiles; 7 chart polylines; zero console errors. Screenshot:
`assets/screenshots/cycle1-played-2026-11-07.png`.

**Gates**: `python -m unittest discover` -> 187 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 187 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python -m primordia web --seed 7 --ticks 500 --port 8765` + headless Edge screenshot ->
  before/after pair above; `/history.json` 64 points (tick 0 to 500) after the fix.
- `python play_primordia.py` (Playwright scripted play) -> outcome above.

## Cycle 2 - 2026-11-07 - Map stack fidelity

**Area**: Graphics and effects / map readability.

**Defect**: `_map_html` drew every creature as a 10px dot at the same offset inside its tile, so
creatures sharing a tile overlapped exactly. At seed 7, tick 500: population 108, occupied tiles
77, max stack 8, 18 stacked tiles, 31 creatures invisible. The population meter and the primary
map disagreed, and a crowded tile looked like a lone creature.

**Evidence**: `assets/screenshots/cycle2-map-before-2026-11-07.png` (pre-fix tree, seed 7, tick
500, 1440x900, Playwright/Edge, `.map-panel` element) shows the unbadged map; the same state
after the fix is `assets/screenshots/cycle2-map-after-2026-11-07.png`, where 18 tiles carry count
badges (2, 3, 6, 8) and mixed tiles fan their species dots.

**Fix**: `_map_html` groups creatures per tile by species; `_creature_dots` keeps the plain dot
for one species and fans up to four 6px dots for a mix; `_stack_title` adds the exact species
breakdown to the hover title; tiles with more than one creature carry a `.stack` count badge.
CSS adds `.dot.mini` and `.stack`. Payload keys, tile count, save format and determinism are
unchanged. ADR-020.

**Tests**: failing-first additions: `test_a_stacked_tile_reports_every_creature`,
`test_a_mixed_tile_draws_one_dot_per_species`, `test_a_single_creature_tile_keeps_the_plain_dot`.
Suite: 187 -> 190, all pass.

**Played run**: Playwright (Edge, 1440x900) opened seed-7/tick-500, clicked **Play** for 2.5 s,
then **+100** and waited for tick >= 600. Before: tick 500, population 108. After: tick 620,
population 127. DOM accounting: 648 tiles, 122 full dots, 4 badges summing 9, 0 mixed tiles,
accounted 127 = population; hover title `(19, 0) food 0.00 - 2 creatures: 2 of species 1`;
zero console errors. Screenshot: `assets/screenshots/cycle2-map-played-2026-11-07.png`.

**Gates**: `python -m unittest discover` -> 190 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 190 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python capture_map.py 8771 ...` -> before capture (108 pop, 77 occupied, 31 hidden)
- `python capture_map.py 8772 ...` -> after capture (same state, 18 badges)
- `python play_map.py` -> played-run outcome above.
