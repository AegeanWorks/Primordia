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

## Cycle 3 - 2026-11-07 - Spatial predation

**Area**: Simulation mechanics / combat feel (hunting).

**Defect**: `_seek_energy` attacked the weakest prey anywhere inside the sense radius without
moving. In a staged 10x6 world (hunter size 0.9 at (1,2), victim size 0.1 at (4,2), no standing
food), the before-fix replay was:

```text
tick 0: hunter (1,2) e=20.00; victim (4,2) e=20.00
tick 1: hunter (1,2) e=18.78; victim (4,2) e=8.88 alive
tick 2: hunter (1,2) e=21.56; victim (4,2) e=0.00 dead
```

The victim died 3 tiles away while the hunter never left its tile: no chase, and a blocked
hunter could strike across water.

**Fix**: hunters attack only when the victim is within Chebyshev distance 1; otherwise they move
a stride toward it, and when the move is blocked they fall through to the existing forage/wander
path. Damage, armor, target selection and action order are unchanged. ADR-021.

**Evidence (same staged save, tick 1, 1440x900)**: `cycle3-hunt-before-2026-11-07.png` and
`cycle3-hunt-after-2026-11-07.png`; the 8x crops `cycle3-hunt-before-zoom-2026-11-07.png` and
`cycle3-hunt-after-zoom-2026-11-07.png` show the green hunter at x=1 before and x=2 after, with
the purple victim fixed at x=4. After-fix replay:

```text
tick 0: hunter (1,2) e=20.00; victim (4,2) e=20.00
tick 1: hunter (2,2) e=19.54; victim (4,2) e=19.98 alive
tick 2: hunter (3,2) e=19.03; victim (4,2) e=19.90 alive
tick 3: hunter (3,2) e=17.85; victim (3,2) e=9.03 alive
tick 4: hunter (3,2) e=20.73; victim (3,2) e=0.00 dead
```

**Tests**: failing-first additions: `test_a_distant_hunter_pursues_instead_of_striking`,
`test_an_adjacent_hunter_strikes_without_moving`,
`test_a_blocked_hunter_forages_instead_of_freezing`. Suite: 190 -> 193, all pass.

**Played run**: Playwright (Edge, 1440x900) opened seed-7/tick-500, played 3 s, then stepped +100
and waited for tick >= 600. Before: tick 500, population 108, 3 species. After: tick 624,
population 125, 3 species; 122 history points (tick 0 to 624); 7 chart polylines; zero console
errors. Screenshot: `assets/screenshots/cycle3-played-2026-11-07.png`.

**Gates**: `python -m unittest discover` -> 193 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 193 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python chase_log.py` -> before/after chase logs above.
- `python capture_hunt.py 8774/8775 ...` -> before/after screenshots and state.
- `python play_cycle3.py` -> played-run outcome above.

## Cycle 4 - 2026-11-07 - God-mode controls: labelled and actually submitting

**Area**: UI readability / control panel (god mode and new world).

**Defects**: (1) The ten inputs in the God mode panel had empty `label`, `aria-label` and `title`
values; the panel read "18 9 2 meteor", so a first-time player could not tell x from y or radius
from share. (2) The cycle's played run exposed a blocking bug in the same panel: `app.js` posted
`new FormData(form)` (multipart), while the server parses urlencoded pairs. A meteor post
answered 400 with toast `the form needs x`, and `/new` silently used its defaults. Evidence:
`assets/screenshots/cycle4-god-before-2026-11-07.png`; the played-run log
`toast: 'the form needs x'`, `400 /god/meteor`.

**Fixes**: `_number_field` wraps every input in a visible `<label>` named after the field and a
small CSS rule lays labels inline; `formBody(form)` converts the form to
`new URLSearchParams(new FormData(form))` in both `createWorld` and `fire`, so fetch sends the
urlencoded body the server already parses. Request names, routes, bounds and shock behavior are
unchanged. ADR-022, ADR-023.

**Evidence (same seed 7/tick 500, 1440x900)**: before/after panel pair
`cycle4-god-before-2026-11-07.png` / `cycle4-god-after-2026-11-07.png`; all ten inputs report
their names as accessible labels after the fix (`x`, `y`, `radius`, `share`, `count`).

**Tests**: failing-first additions: `test_every_god_input_has_a_visible_label` (parser asserts
10 labelled inputs) and `test_the_ui_posts_forms_as_urlencoded_pairs` (both POST paths use the
helper, no raw FormData body). Suite: 193 -> 195, all pass.

**Played run**: Playwright (Edge, 1440x900) opened seed-7/tick-500, filled the labelled fields
and clicked meteor: toast `meteor: radius 2 at (18, 9) (11 tiles, 0 creatures)`, no 400, zero
console errors. Then **New world** with seed 7, 30 founders, 24x12: the served state reports
width 24, height 12, population 30, 1 species and autoplay at tick 4. Screenshots:
`cycle4-god-played-2026-11-07.png`, `cycle4-newworld-played-2026-11-07.png`.

**Gates**: `python -m unittest discover` -> 195 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 195 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python capture_god.py 8777/8778 ...` -> before/after panel captures and label report.
- `python play_cycle4.py` -> meteor + new-world played-run outcome above.

## Cycle 5 - 2026-11-07 - Opt-in audio cues

**Area**: Audio cues.

**Defect**: The observatory was silent. A play/pause, a step, a god-mode shock and a speciation
or extinction had no feedback beyond the page text, so an operator watching the charts could
miss the exact moment something happened. There was no audio code or toggle anywhere in the
project.

**Fix**: Added a top-bar **Sound off/on** button (default off) and a small synthesized WebAudio
layer in `app.js`: toggle, play, pause, step, shock, error, speciation and extinction cues, each
a short low-gain oscillator envelope. The AudioContext is created only after the toggle click;
live fragment loads compare the speciation/extinction counters and cue the first change; `s`
toggles sound. No assets, routes, payload keys, save format or determinism changed. ADR-024.

**Evidence (same seed 7/tick 500, 1440x900)**: control-bar pair
`cycle5-sound-before-2026-11-07.png` (no sound control) and
`cycle5-sound-after-2026-11-07.png` (`Sound off` between status and save).

**Played run**: Playwright (Edge, 1440x900) instrumented `AudioContext.prototype.createOscillator`.
With sound off: 0 oscillators. After clicking **Sound on**: 1; after 1.5 s of play: 3; after
**+100** (paused first): 5; after **meteor**: 7. The world moved tick 500 -> 612 and population
108 -> 129; the meteor toast read `meteor: radius 2 at (18, 9) (11 tiles, 1 creatures)`; zero
console errors. Screenshot: `assets/screenshots/cycle5-sound-played-2026-11-07.png`.

**Tests**: `test_the_ui_has_an_opt_in_audio_cue_layer` added and the dashboard token test now
requires `id="sound-toggle"` and `Sound off`. Suite: 195 -> 196, all pass.

**Gates**: `python -m unittest discover` -> 196 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Found in passing (next candidate)**: a `+N` step clicked while a `/live` fetch is in flight is
silently dropped (`load()` returns early on `busy`); the played run hit this once and paused
before stepping to work around it. Not fixed in this cycle.

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 196 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python capture_topbar.py 8783/8784 ...` -> before/after control-bar captures.
- `python play_cycle5.py` -> oscillator counts and played-run outcome above.

## Cycle 6 - 2026-11-07 - Rapid step clicks are queued, not dropped

**Area**: UI mechanics / input reliability.

**Defect**: `load()` returned early whenever `busy` was true, so step clicks made during a
`/live` fetch were silently discarded. Reproduced deterministically by dispatching three
synchronous +100 clicks on a paused seed-7/tick-500 world: the clock advanced only to tick 600
(delta 100) instead of 800 (delta 300). The same window could also drop the refresh that follows
a shock. This was found in the Cycle 5 played run and recorded there as the next candidate.

**Fix**: Added `pendingStep` and `pendingNotice`; while a load is in flight, requested steps
accumulate and the latest notice is kept. After `busy` clears, the load `finally` block drains
one queued `load(nextStep, nextNotice)`, which can drain again. Autoplay `pulse()` still skips
while busy, so the live loop does not accumulate ticks. ADR-025.

**Evidence (same seed 7/tick 500, 1440x900, same three synchronous clicks)**:
`cycle6-steps-before-2026-11-07.png` (tick 600) and `cycle6-steps-after-2026-11-07.png` (tick
800); the before/after state logs report deltas 100 and 300.

**Played run**: Playwright (Edge, 1440x900) clicked **Play**, let the world reach tick 508, then
dispatched two +100 clicks while the live loop was active. The clock finished at tick 708
(manual delta exactly 200), status paused, 140 history points, zero console errors. Screenshot:
`assets/screenshots/cycle6-played-2026-11-07.png`.

**Tests**: `test_the_ui_queues_steps_requested_during_a_load` added. Suite: 196 -> 197, all
pass.

**Gates**: `python -m unittest discover` -> 197 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 197 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python rapid_steps.py 8786 ...` -> before: 3 clicks, delta 100; `... 8787 ...` -> after:
  delta 300.
- `python play_cycle6.py` -> played-run outcome above.

## Cycle 7 - 2026-11-07 - Open a downloaded save in the observatory

**Area**: Progression and saves.

**Defect**: `/save` was one-way. The observatory could download the standard save file, but a
player who wanted to continue it had to leave the browser and run
`python -m primordia web PATH`; the primary UI had no way back into a saved world. The control
bar had no open/load control (`Open save` absent).

**Fix**: Added `save.loads(text)` around the existing verified decoder and an additive
`POST /load` JSON endpoint capped at 8 MiB. A valid upload swaps the session engine in place
(the `/new` pattern), resets history to one point and returns a notice; bad JSON, a non-save
object, a version mismatch and an oversized body answer 400 with Why/Fix without touching the
running world. The top bar gains **Open save** plus a hidden file input; `app.js` posts the file
text and resumes at `/?play=1&notice=...`. ADR-026.

**Evidence (same seed 7/tick 500, 1440x900)**: control-bar pair
`cycle7-open-before-2026-11-07.png` (no open control) and
`cycle7-open-after-2026-11-07.png` (`Open save` between Sound off and save).

**Played run**: Playwright (Edge, 1440x900) downloaded the seed-7 tick-500 save (78,019 bytes,
tick 500, population 108) from one observatory, started a fresh seed-3 tick-0 session (36x18,
population 60), set the file on the hidden input, and waited for the load. The reopened world
reported tick 500, population 108, 3 lineages, width 36, height 18; the page notice read
`save opened: tick 500, 108 creatures, 3 lineages`; zero console errors. Screenshot:
`assets/screenshots/cycle7-open-played-2026-11-07.png`.

**Tests**: `test_save_text_round_trips_through_loads`,
`test_loads_refuses_bad_json_with_why_and_fix`,
`test_loads_refuses_a_json_object_that_is_not_a_save`,
`test_an_uploaded_save_replaces_the_session`,
`test_a_bad_upload_is_refused_and_leaves_the_world`,
`test_an_oversized_upload_is_refused_before_reading`,
`test_the_ui_uploads_a_save_to_the_load_endpoint`. Suite: 197 -> 204, all pass.

**Gates**: `python -m unittest discover` -> 204 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 204 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python capture_topbar.py 8789/8790 ...` -> before/after control-bar captures.
- `python play_cycle7.py` -> download/open round-trip outcome above.

## Cycle 8 - 2026-11-07 - Introduce predators to expose the hunt

**Area**: Enemies/combat accessibility (god mode).

**Opportunity**: Hunting became spatial in Cycle 3, but evolution almost never reaches it:
3,000-tick runs on seeds 3, 7 and 11 ended with 0, 2 and 1 carnivores (0.0%, 1.5% and 0.6%).
An operator could watch a normal session without ever seeing a pursuit or a strike, so the
combat mechanic was invisible in practice.

**Fix**: Added a seventh shock, `predators`, releasing 1-60 hunter-morph near-clones built from
the ancestral founder genome (diet 0.85, aggression 0.85, size 0.85, sense 0.85, speed 0.50,
metabolism 0.70, plus bounded jitter). It reuses `engine.spawn` so the registry, fossil record
and classification behave like every other introduction; count, land and lineage are validated
before spawning. The god panel gains a labelled `count` row and `/god/predators`. ADR-027.

**Evidence (same seed 7/tick 500, 1440x900)**: god-panel pair
`cycle8-predators-before-2026-11-07.png` (six interventions) and
`cycle8-predators-after-2026-11-07.png` (seven, with `introduce predators`).

**Played run**: Playwright (Edge, 1440x900) opened seed-7/tick-500, filled the predators count
with 10 and clicked **introduce predators**. Before: 0 carnivores. After the shock: population
108 -> 118, 4 species alive, 10 carnivores; species 4 appeared as `0H/10C` with the fossil
event `speciation of species 4 (ancestor 3) introduced`. After 3 s of play: tick 524, population
123, 10 carnivores still alive. Toast: `predators: 10 hunter morphs (0 tiles, 10 creatures)`;
zero console errors. Screenshot: `assets/screenshots/cycle8-predators-played-2026-11-07.png`.

**Tests**: `test_predators_release_hunter_morphs`,
`test_a_released_predator_kills_a_smaller_neighbour`, `test_predators_refuse_bad_counts`,
`test_predators_need_an_ancestral_lineage`,
`test_the_predator_shock_route_adds_carnivores`. Suite: 204 -> 209, all pass.

**Gates**: `python -m unittest discover` -> 209 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 209 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python capture_god.py 8793/8794 ...` -> before/after god-panel captures.
- `python play_cycle8.py` -> predator played-run outcome above.

## Cycle 9 - 2026-11-08 - Lineage colour key in the species table

**Area**: UI readability / graphics.

**Defect**: The map dots and phylogeny nodes coloured every lineage with `(id * 137) % 360`, but
the species table had no colour key: at seed-7/tick-500 the table showed three living species and
0 swatches, while the map showed 105 green dots for species 1. Matching a table row to its rocks
on the map required doing the arithmetic by hand.

**Fix**: Extracted `lineage_hue(species_id)` and used it in the phylogeny, both map dot paths
(full and mini) and a new `.swatch` at the start of each species row. The table columns, ids and
payload are unchanged; one CSS rule sizes the swatch. ADR-028.

**Evidence (same seed 7/tick 500, 1440x900)**: species-panel pair
`cycle9-lineage-before-2026-11-07.png` (0 swatches) and
`cycle9-lineage-after-2026-11-07.png` (green species 1, yellow species 3, purple species 2).

**Played run**: Playwright (Edge, 1440x900) opened seed-7/tick-500, fired **introduce predators**
(count 10), then played 1.5 s. The table listed species 1, 4, 3 and 2 with swatch colours
`rgb(71,235,118)`, `rgb(71,213,235)`, `rgb(235,210,71)` and `rgb(164,71,235)`; the set of map dot
colours was exactly those four RGB values, and the world reached tick 512 with 4 species alive
and 3 speciations. Zero console errors. Screenshot:
`assets/screenshots/cycle9-lineage-played-2026-11-07.png`.

**Tests**: `test_the_species_table_matches_the_map_hues` staged species 1 and 2 and asserted
both swatches use the map formula. Suite: 209 -> 210, all pass.

**Gates**: `python -m unittest discover` -> 210 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Correction**: Cycle 8's commit described version 1.2.8 but did not stage the `__init__.py`
bump; this cycle sets `__version__` to 1.2.9 and the version flag now reports it. The README and
ADR-028 record the correction.

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 210 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python capture_species.py 8797/8798 ...` -> before/after species-panel captures.
- `python play_cycle9.py` -> swatch/dot colour match and played-run outcome above.

## Cycle 10 - 2026-11-08 - Malformed saves are refused, never crash the handler

**Area**: Progression and saves / robustness.

**Defect**: The save decoder wrapped KeyError/TypeError/ValueError, but a 3,000-case mutation
fuzz of a valid save found one escaped exception: a float `fossil.traces` raised
`AttributeError: 'float' object has no attribute 'items'`. Through the new `/load` endpoint the
handler thread closed the connection, the UI toast read `Failed to fetch`, and the browser
logged `net::ERR_EMPTY_RESPONSE` instead of the documented 400 Why/Fix. A non-finite `tick`
had the same class of gap (`OverflowError`).

**Fix**: Added `AttributeError`, `IndexError` and `OverflowError` to the decode catches in
`save.loads` and both `load_from` paths (primary and backup), and validated the fossil layer
shapes so a non-object `traces` or non-list `events` reports a precise reason. Valid saves, the
format and determinism are unchanged. ADR-029.

**Evidence (same seed 7/tick 500, 1440x900)**: malformed-upload toast pair
`cycle10-load-before-2026-11-08.png` (`Failed to fetch`, pre-fix worktree at `5c03150`) and
`cycle10-load-after-2026-11-08.png` (`the JSON is not a valid Primordia save (fossil traces must
be an object)`). Both runs kept the world at tick 500, population 108.

**Fuzz**: `python fuzz_load.py` mutated a valid save 3,000 times; before the fix it reported
`{'AttributeError': 1}`, after the fix `{}` (zero escapes).

**Tests**: `test_loads_refuses_a_malformed_fossil_with_why_and_fix`,
`test_loads_refuses_a_non_finite_tick`,
`test_a_non_object_fossil_trace_layer_is_refused`,
`test_a_malformed_snapshot_is_refused_as_json`. Suite: 210 -> 214, all pass.

**Gates**: `python -m unittest discover` -> 214 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 214 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python fuzz_load.py` -> before `{'AttributeError': 1}`, after `{}`.
- `python play_cycle10.py <before-worktree/main> 8801/8803 ...` -> toast pair above.

## Cycle 11 - 2026-11-08 - Put the ecology charts beside the map

**Area**: UI readability / dashboard layout.

**Defect**: At 1440x900 the map panel ended at y=503 while the right-side god/species/fossil
column ran to y=754, leaving 251 px of unused left-column space. The ecology trends panel began
at y=754, so only 146 px of the headline charts was visible in the first viewport beside empty
space.

**Fix**: Wrapped the map and trends panels in a `.main-column` flex column inside the existing
layout grid; the side column and the phylogeny section keep their places. The map keeps its
max-content width, the trends panel is capped at 100%, and the responsive breakpoints still
collapse to one column. ADR-030.

**Evidence (same seed 7/tick 500, 1440x900)**: `cycle11-layout-before-2026-11-08.png` (trends
top 754, 146 px visible) and `cycle11-layout-after-2026-11-08.png` (trends top 517, 383 px
visible).

**Played run**: Playwright (Edge, 1440x900) opened seed-7/tick-500, played 1.5 s and stepped
+100. Before and after the interaction the trends panel stayed at y=517 with 383 px visible;
the chart held 7 polylines; the world reached tick 612 and population 130; zero console errors.
Screenshot: `assets/screenshots/cycle11-layout-played-2026-11-08.png`. A 390x844 probe reports
`overflowX: false`.

**Tests**: `test_the_map_and_trends_share_the_main_column` asserts the map and trends sections
sit inside the main column before the side column. Suite: 214 -> 215, all pass.

**Gates**: `python -m unittest discover` -> 215 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 215 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python capture_layout.py 8804/8805 ...` -> before/after viewport captures and measurements.
- `python play_cycle11.py` -> played-run outcome above.

## Cycle 12 - 2026-11-08 - Explain the map with a legend

**Area**: UI readability / map graphics.

**Defect**: The map encodes food as a green gradient, water as dark blue and creatures as
lineage-coloured dots, but the page never explained the encoding; the only key was in the
README. A first-time viewer had to infer what the colours meant.

**Fix**: Added a legend under the map inside the map panel: a green gradient for food, a
dark-blue swatch for water, a round lineage dot, and a hint that hovering a tile shows its stock
and species mix. The species table and map keep the shared `lineage_hue` colours; one CSS block
sizes the legend. ADR-031.

**Evidence (same seed 7/tick 500, 1440x900)**: map-panel pair
`cycle12-legend-before-2026-11-08.png` (no legend) and
`cycle12-legend-after-2026-11-08.png` (food / water / lineage dot / hover hint).

**Played run**: Playwright (Edge, 1440x900) opened seed-7/tick-500, played 1.5 s and stepped
+100. The legend stayed visible, the trends panel moved from y=517 to y=543 with 357 px still in
the viewport, the chart kept 7 polylines, and the world reached tick 612/population 130 with
zero console errors. Screenshot: `assets/screenshots/cycle12-legend-played-2026-11-08.png`.

**Tests**: `test_the_map_carries_a_legend` checks the legend class, the three labels and the
hover hint. Suite: 215 -> 216, all pass.

**Gates**: `python -m unittest discover` -> 216 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 216 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python capture_map.py 8807/8808 ...` -> before/after map-panel captures.
- `python play_cycle12.py` -> played-run outcome above.

## Cycle 13 - 2026-11-08 - Name the lineage closest to speciation

**Area**: UI readability / speciation observability.

**Opportunity**: The CLI has long printed a closest-to-speciation line, but the observatory only
showed each species row's raw drift and near count. At seed-7/tick-500 the dashboard had three
species rows and no summary naming the one nearest its split; an operator had to scan the table
and divide drift by the threshold by hand.

**Fix**: Added `_closest_lineage_line(engine, payload)` under the mean-traits line. It uses the
same `(mean_drift, -id)` tie-break as the CLI, the same `.0%` share formatting, the near count,
and a `no positive threshold` fallback when the registry distance is zero. It reads only the
already-rounded payload rows; no payload key, save format or engine state changed. ADR-032.

**Evidence (same seed 7/tick 500, 1440x900)**: `cycle13-closest-before-2026-11-08.png` (no line)
and `cycle13-closest-after-2026-11-08.png` (line above the map). The after line reads
`closest to speciation: species 1 at drift 0.111 of 0.18 (62%), 10 near the threshold`,
matching the CLI.

**Played run**: Playwright (Edge, 1440x900) opened seed-7/tick-500, recorded the line, played
1.5 s and stepped +100. Before: tick 500, line `... 0.111 of 0.18 (62%), 10 near ...`. After:
tick 612, population 130, line `... 0.112 of 0.18 (62%), 12 near ...`; 7 chart polylines, zero
console errors. Screenshot: `assets/screenshots/cycle13-closest-played-2026-11-08.png`.

**Tests**: `test_dashboard_reports_the_closest_lineage` and
`test_dashboard_uses_a_zero_threshold_fallback`. Suite: 216 -> 218, all pass.

**Gates**: `python -m unittest discover` -> 218 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 218 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python capture_layout.py 8811/8812 ...` -> before/after viewport captures; trends top
  543 -> 567, 333 px still visible.
- `python play_cycle13.py` -> played-run outcome above.

## Cycle 14 - 2026-11-08 - Cull share bound matches the server

**Area**: UI controls / form validation.

**Defect**: The cull form rendered `share` with `min="0"`, while `shocks._check_share` refuses
zero. Submitting 0 from the browser produced a server 400 with the toast
`share must be greater than 0 and at most 1`; the ice-age and radiation fields already used
0.05, so the cull field was the odd one out.

**Fix**: Set the cull minimum to 0.05 and add an `input:invalid` rule (red border, dark-red
background) in `app.css` and the inline fallback style, so an out-of-range number is visibly
marked and the browser blocks submission with its native validation message. The server check
remains the authoritative boundary. ADR-033.

**Evidence (same seed 7/tick 500, 1440x900, same zero-share action)**:
- `cycle14-cull-before-2026-11-08.png` — normal field, server error toast.
- `cycle14-cull-after-2026-11-08.png` — red field, native validation popup, no toast/request.
- Valid follow-up: `cycle14-cull-after-valid-2026-11-08.png` — `cull: share 0.25 (0 tiles,
  27 creatures)`, population 108 -> 81.

**Played run**: Playwright/Edge opened seed-7/tick-500 and filled the cull share with 0.
Before: `rangeUnderflow=false`, border `rgb(42, 58, 74)`, toast `share must be greater than 0 and
at most 1`, console 400, world unchanged. After: `rangeUnderflow=true`, native message
`Value must be greater than or equal to 0.05` (localized), border `rgb(155, 44, 44)`, no toast,
no request, world unchanged; setting 0.25 then culled 27 creatures with zero console errors.

**Tests**: `test_every_share_field_excludes_zero`,
`test_invalid_form_fields_are_visibly_marked`,
`test_a_zero_cull_share_is_refused_by_the_server`, plus a zero-share case in the shock
validation test. Suite: 218 -> 221, all pass.

**Gates**: `python -m unittest discover` -> 221 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 221 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python play_cycle14.py <before-worktree/main> 8814/8815 ...` -> zero-share and valid-cull
  outcomes above.

## Cycle 15 - 2026-11-08 - Load notice names the world's seed and dimensions

**Area**: Progression and saves.

**Defect**: `/load` answered `save opened: tick 500, 108 creatures, 3 lineages`, omitting the
loaded world's seed and grid size. Those values are the identity of a Primordia world and are
already in the save, but an operator could not tell which world had been opened.

**Fix**: Added `seed`, `width` and `height` to the `/load` JSON response and put them at the
front of the notice: `save opened: seed 7, 36x18, tick 500, ...`. Existing keys, routes and the
save format are unchanged. ADR-034.

**Evidence (same save, fresh session, 1440x900)**: `cycle15-notice-before-2026-11-08.png`
(`save opened: tick 500, 108 creatures, 3 lineages`) and
`cycle15-notice-after-2026-11-08.png` (`save opened: seed 7, 36x18, tick 500, 108 creatures,
3 lineages`).

**Played run**: Playwright/Edge downloaded the seed-7 tick-500 save (78,019 bytes, 36x18,
population 108), started a fresh seed-3 tick-0/60 session, uploaded the file through **Open
save** and waited for the notice. The reopened state reported tick 500, population 108, 36x18;
the notice carried seed 7 and 36x18; zero console errors.

**Tests**: `test_the_load_notice_names_the_world_shape_and_seed` opens a 20x12 seed-9 save and
asserts the notice/payload names seed 9, 20x12 and tick 15. Suite: 221 -> 222, all pass.

**Gates**: `python -m unittest discover` -> 222 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 222 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python play_cycle15.py <before-worktree/main> 8816-8819 ...` -> download/open notices above.

## Cycle 16 - 2026-11-08 - Loaded-save charts name their history start

**Area**: UI readability / progression and saves.

**Defect**: Opening the seed-7 tick-500 save left one history point at tick 500, but both charts
still rendered the fresh-world prompt `Step the world to watch population trends unfold` (and
the trait equivalent). The loaded screenshot showed a tick-500 world being told to start
watching trends, as if it had never run.

**Fix**: Added `_history_note(history, fresh, loaded)` and used it in both chart builders. A
single point with tick > 0 now reads `history starts at tick N; step the world to record
population trends` (or trait trends); a tick-0 world keeps the original prompt. SVG geometry,
history data and the save format are unchanged. ADR-035.

**Evidence (same downloaded save, fresh session, 1440x900)**:
`cycle16-history-before-2026-11-08.png` (old prompt at tick 500) and
`cycle16-history-after-2026-11-08.png` (`history starts at tick 500; step the world to record
population trends`).

**Played run**: Playwright/Edge downloaded the seed-7 tick-500 save (78,019 bytes, 36x18,
population 108), opened it in a fresh seed-3 tick-0/60 session, and waited for the notice. The
reopened state reported tick 500, population 108 and 36x18; the chart named tick 500; zero
console errors.

**Tests**: `test_a_loaded_single_point_names_the_tick` and
`test_a_fresh_single_point_keeps_the_prompt`. Suite: 222 -> 224, all pass.

**Gates**: `python -m unittest discover` -> 224 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 224 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python play_cycle15.py <before-worktree/main> 8820-8823 ...` -> loaded-history pair above.

## Cycle 17 - 2026-11-08 - Single-point chart note clear of the markers

**Area**: UI readability / graphics.

**Defect**: Both single-point chart branches placed the empty-history note and the data markers
at the same `x0 + pw/2` column. The loaded-history copy
`history starts at tick 500; step the world to record population trends` crossed the species
dot, visible in `cycle16-history-after-2026-11-08.png`.

**Fix**: Left-align the single-point note at `x0 + 10` and place the single-point markers at
`x0 + pw * 0.92` in both chart builders. The wording, SVG geometry/data and save format are
otherwise unchanged. ADR-036.

**Evidence (same downloaded save, fresh session, 1440x900)**:
`cycle17-note-before-2026-11-08.png` (note centered over the cyan species dot) and
`cycle17-note-after-2026-11-08.png` (note left, population/species dots at the right edge).

**Played run**: Playwright/Edge downloaded the seed-7 tick-500 save, opened it in a fresh
seed-3 tick-0/60 session, and waited for the notice. The reopened state stayed tick 500,
population 108, 36x18; the chart caption and markers were separated; zero console errors.

**Tests**: `test_a_single_point_note_does_not_share_the_dot_column` asserts the note is
start-anchored and the markers use the new column. Suite: 224 -> 225, all pass.

**Gates**: `python -m unittest discover` -> 225 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 225 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python play_cycle15.py <before-worktree/main> 8824-8827 ...` -> note-separation pair above.

## Cycle 18 - 2026-11-08 - Single-point trait markers fan apart

**Area**: UI readability / graphics.

**Opportunity / defect**: The Cycle 17 trait-chart evidence was missing from its screenshot pair,
so this cycle captured the same-save trait panel from before and after Cycle 17. That confirmed
the note moved left, and exposed a new defect: all five single-point trait markers shared
`cx=583.6`, with diet (`cy=146`) and speed (`cy=152.2`) overlapping at radius 4.

**Confirmation pair (same save, tick 500)**:
- `cycle18-trait-before-cycle17-2026-11-08.png` (pre-Cycle 17: note centered over the marker
  column).
- `cycle18-trait-after-cycle17-2026-11-08.png` (note left, markers right; trait markers still
  stacked).

**Fix**: Fan the five single-point trait markers by 14 px around the marker column in legend
order (`dot_x + (index - 2) * 14`), giving `cx` values 555.6..611.6. The note, legend, trait data
and population/species markers are unchanged. ADR-037.

**Fix pair (same save, tick 500)**: `cycle18-trait-after-cycle17-2026-11-08.png` (stacked) and
`cycle18-trait-fanned-2026-11-08.png` (five distinct markers).

**Played run**: Playwright/Edge downloaded the seed-7 tick-500 save and opened it in a fresh
seed-3 tick-0/60 session; after pausing on the plain page, the state was tick 500, population
108, 36x18, the trait circles were at five distinct x positions, and the console was clean.

**Tests**: `test_single_point_trait_markers_have_distinct_x_positions`. Suite: 225 -> 226, all
pass.

**Gates**: `python -m unittest discover` -> 226 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 226 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python capture_traits.py <115439a-worktree/main> 8828-8835 ...` -> confirmation and fanned
  trait panels plus the circle geometry above.

## Cycle 19 - 2026-11-08 - Extinction events name their ancestor

**Area**: Progression and saves / fossil record observability.

**Defect**: Extinction events were written with `ancestor=0` even though the registry knew the
extinct lineage's ancestor. At seed-7 tick-3000 the fossil panel showed `extinction of species
31 (ancestor -)`, `species 20 (ancestor -)`, `species 7 (ancestor -)`, while the registry knows
31 -> 25, 20 -> 8 and 7 -> 1. `/state.json` and the shell's `fossil` listing repeated the raw
zero.

**Fix**: Added `SpeciesRegistry.ancestor_of`; `state_payload` resolves an event ancestor through
the registry when the stored value is zero, the dashboard renders the resolved payload, and
`cli._print_fossil` resolves the same way. The raw fossil event and save format are unchanged.
ADR-038.

**Evidence (same seed 7/tick 3000, 1440x900)**:
- `cycle19-fossil-before-2026-11-08.png` — extinction rows all `(ancestor -)`.
- `cycle19-fossil-after-2026-11-08.png` — sp 31 -> 25, sp 20 -> 8, sp 7 -> 1; founder sp 1
  correctly remains `-`.

**Played run**: Playwright/Edge opened the seed-7 tick-3000 world (132 creatures, 17
extinctions), played 1.2 s, and read tick 3008 with population 130. The fossil panel showed the
resolved ancestors and zero console errors. Screenshot:
`assets/screenshots/cycle19-fossil-played-2026-11-08.png`.

**Tests**: `test_extinction_events_name_the_registry_ancestor` (dashboard and payload),
`test_ancestor_of_returns_the_recorded_ancestor_and_zero_for_unknown`,
`test_repl_fossil_names_extinction_ancestors`. Suite: 226 -> 229, all pass.

**Gates**: `python -m unittest discover` -> 229 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 229 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python capture_fossil.py <before-worktree/main> 8836/8837/8839 ...` -> fossil pair above.
- `python play_cycle19.py` -> played-run outcome above.

## Cycle 20 - 2026-11-08 - Meteor and bloom stay outlined on the map

**Area**: Graphics and effects / god-mode feedback.

**Opportunity**: Meteor and bloom changed the food layer and population, but their only feedback
was the transient toast. After it faded the map showed the burned patch with no indication of
the disc that caused it, and stepping or playing made the event harder to relate to the map.

**Fix**: The session keeps `last_shock` for spatial shocks (`action`, `x`, `y`, `radius`).
`_map_html` adds a `shock-meteor` or `shock-bloom` class to every land tile inside the Euclidean
disc and appends `· last meteor/bloom` to the tile title; CSS draws a red or green inset ring.
Any other shock clears it, and `/new` and `/load` clear it; the marker is session-only and the
save format is unchanged. ADR-039.

**Evidence (same seed 7/tick 500, 1440x900, meteor at (18,9) radius 2)**:
- `cycle20-shock-before-2026-11-08.png` — no map outline.
- `cycle20-shock-after-2026-11-08.png` — 11 land tiles outlined in red.

**Played run**: Playwright/Edge opened seed-7/tick-500, fired meteor at (18,9) radius 2, then
played 1.2 s. Before the shock: tick 500, population 108, 0 highlighted tiles. After: tick 500,
population 108, 11 highlighted tiles. After play: tick 508, population 120, still 11 highlighted
tiles; zero console errors. Screenshot:
`assets/screenshots/cycle20-shock-after-played-2026-11-08.png`.

**Tests**: `test_a_spatial_shock_is_highlighted_on_the_map` (5 disc tiles for radius 1) and
`test_a_meteor_stays_highlighted_until_the_next_shock` (HTTP `/live` and cull clearing). Suite:
229 -> 231, all pass.

**Gates**: `python -m unittest discover` -> 231 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 231 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python play_cycle20.py <before-worktree/main> 8840/8841 ...` -> map pair and played run above.

## Cycle 21 - 2026-11-08 - The legend explains the shock outline

**Area**: Graphics and effects / map legend.

**Opportunity**: Cycle 20 added red and green inset rings for the latest meteor or bloom, but
the map legend still listed only food, water and lineage dots. The new encoding had no on-page
key.

**Fix**: Added one legend entry with a split red/green swatch and the label
`last meteor / bloom` (CSS `.legend .swatch.shock`). The existing entries and hover hint keep
their places; no map markup, payload or save change. ADR-040.

**Evidence (same seed 7/tick 500, meteor at (18,9) radius 2, 1440x900)**:
- `cycle21-legend-before-2026-11-08.png` — red 11-tile disc, legend without a shock key.
- `cycle21-legend-after-2026-11-08.png` — same disc, legend adds the split red/green
  `last meteor / bloom` key.

**Played run**: Playwright/Edge fired the meteor, then played 1.2 s. Before the shock: tick 500,
population 108. After: tick 500, population 108, 11 highlighted tiles. After play: tick 508,
population 120, 11 highlighted tiles and the legend key visible; zero console errors. Screenshot:
`assets/screenshots/cycle21-legend-after-played-2026-11-08.png`.

**Tests**: `test_the_legend_explains_the_shock_outline`. Suite: 231 -> 232, all pass.

**Gates**: `python -m unittest discover` -> 232 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 232 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python play_cycle20.py <9e0fc59-worktree/main> 8842/8843 ...` -> legend pair and played run
  above.

## Cycle 22 - 2026-11-08 - The hunt economy supports a predator niche

**Area**: Simulation mechanics / trophic balance.

**Defect**: Normal 3,000-tick runs ended with 0-2 table carnivores; the traced 10-predator
injection attacked 262 times in 80 ticks, drained its energy from 45 to zero and produced no
predator births. Each strike cost 1 and the victim's energy fell, but the hunter gained nothing
until a kill, and the kill reward was 45% of the victim's already drained remainder. The hunt
threshold was 0.55 while the tables call diet >= 0.5 a carnivore, so the observed normal maximum
diet (~0.51) could never hunt.

**Fix**: `_attack` transfers `HUNT_ENERGY_GAIN` (45%) of the energy actually removed by the
strike, capped by the victim's energy; a hunter that cannot pay the strike cost still lands the
damage but does not feed, preserving the suicidal-hunter contract. `HUNT_DIET_MIN` now equals
`DIET_SPLIT` (0.5), aligning the hunt threshold with the table split. ADR-041.

**Evidence (same seed 7/tick 3000, viewport 1440x1600)**:
- `cycle22-trophic-before-2026-11-08.png` — population 132, 23 species, mean diet 0.19, 2 table
  carnivores / 0 hunters; the species table is nearly all `H/0C`.
- `cycle22-trophic-after-2026-11-08.png` — population 69, 12 species, mean diet 0.33, 11
  carnivores; rows such as `10H/4C`, `7H/1C`, `3H/4C`; the diet trend line rises and body size
  is selected upward.

**Played run**: Playwright/Edge opened seed-7/tick-3000 on the fixed build and played 1.5 s.
Tick 3000 -> 3012, population 69, 12 species, 11 carnivores; zero console errors. Screenshot:
`assets/screenshots/cycle22-trophic-after-played-2026-11-08.png`.

**Stability probe** (not committed): seed 7 held 20 hunters at tick 5,000; seeds 1-10 at tick
3,000 had hunters on 7 seeds (4, 1, 43, 11, 6, 56 and others), all populations viable.

**Tests**: `test_a_non_lethal_strike_feeds_the_hunter`,
`test_the_hunt_threshold_matches_the_carnivore_split`,
`test_a_normal_seeded_run_sustains_carnivores`. All three fail on the pre-fix engine and pass
after. Suite: 232 -> 235.

**Gates**: `python -m unittest discover` -> 235 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 235 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python capture_trophic.py <9e0fc59-worktree/main> 8844/8845 ...` -> same-seed pair and played
  run above.
- Balance/stability probes: `balance_probe.py`, `balance_grid.py`, `stability_probe.py`.

## Cycle 23 - 2026-11-08 - The predator shock leaves a prey base standing

**Area**: Simulation mechanics / god-mode predator injection.

**Defect**: Under the per-strike hunt economy (ADR-041), the shock's apex template (size 0.85,
sense 0.85, diet 0.85, fecundity 0.30) overhunted. Seed 7 at tick 500 with 10 injected predators
reached tick 1000 with population 3, one species and 3 carnivores; injections of 3, 5, 8 and 10
all went extinct by tick 1000. The shock was a world-ending button.

**Fix**: Rebuilt `HUNTER_TRAITS` as a mesopredator: size 0.65, speed 0.30, metabolism 0.60,
diet 0.70, sense 0.55, aggression 0.85, social 0.40, fecundity 0.12, lifespan 0.60, curiosity
0.50. The shock function, count bounds, form and default count are unchanged; normal evolution
is untouched. ADR-042.

**Evidence (same seed 7, start tick 500, 10 predators, 500 steps, viewport 1440x1600)**:
- `cycle23-shock-before-2026-11-08.png` — tick 1000, population 3, 1 species, all carnivores;
  the map is nearly empty and the fossil record shows the collapse.
- `cycle23-shock-after-2026-11-08.png` — tick 1000, population 83, 3 species, 10 carnivores;
  species 1/4/5 alive, with the predator 0H/10C lineage in the table.

**Played run**: Playwright/Edge fired 10 predators, stepped 500 ticks, then played 1.2 s.
After the steps: tick 1000, population 83, 3 species, 10 carnivores. After play: tick 1008,
population 83, 3 species, 10 carnivores; zero console errors. Screenshot:
`assets/screenshots/cycle23-shock-after-played-2026-11-08.png`.

**Tests**: `test_the_predator_shock_does_not_collapse_the_prey_base` (population >40 and at
least one hunter after 500 post-shock ticks); the morph-gene assertions now use the live hunt
thresholds. Suite: 235 -> 236, all pass.

**Gates**: `python -m unittest discover` -> 236 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest discover` -> `Ran 236 tests ... OK`
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python play_cycle23.py <a189af6-worktree/main> 8846/8847 ...` -> shock pair and played run
  above.
- Template probes: `shock_balance_probe.py`, `shock_template_probe.py`, `shock_template_probe2.py`.

## Cycle 24 - 2026-11-08 - The header names the active world's seed and size

**Area**: Observatory header / world identity.

**Defect**: The save file and the `/new` and `/load` notices all name the seed and grid size,
but the rendered dashboard showed neither. After starting or opening a world, an operator could
not confirm which world was on screen without reading the JSON payload or the save file.

**Fix**: `state_payload` now carries `seed` as an additive key, and the server-rendered brand
shows a `seed N · WxH` pill. Both `/new` and `/load` reload the page, so the server-rendered
label stays authoritative with no new session state. ADR-043.

**Evidence (same seed 7, tick 500, viewport 1440x900, topbar crop)**:
- `cycle24-world-before-2026-11-08.png` - the brand reads only "Primordia evolution observatory".
- `cycle24-world-after-2026-11-08.png` - the same bar adds the blue `seed 7 · 36x18` pill; the
  controls are unchanged.

**Played run**: Playwright/Edge opened the seed-7 tick-500 world, used **New world** with seed
99, width 24, height 12 (60 founders), and confirmed the header changed from `seed 7 · 36x18`
to `seed 99 · 24x12`. The run stepped to tick 200, played 1.5 s to tick 212, and ended with
population 107 and 1 species; `/state.json` reported the same seed 99 and 24x12 size, and the
console log was empty. Screenshot:
`assets/screenshots/cycle24-world-played-2026-11-08.png`.

**Tests**: `test_state_payload_reports_the_seed` and
`test_the_header_names_the_world_seed_and_size`; suite 236 -> 238, all pass.

**Gates**: `python -m unittest discover` -> 238 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.PayloadTests.test_state_payload_reports_the_seed tests.test_web.DashboardTests.test_the_header_names_the_world_seed_and_size -v` -> 2 tests, OK
- `python -m unittest discover` -> `Ran 238 tests ... OK`
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
- `python capture_topbar.py 8849 .../cycle24-world-after-2026-11-08.png` -> tick 500, seed-7
  topbar pair
- `python play_cycle24.py <main> 8850 .../cycle24-world-played-2026-11-08.png` -> header
  7/36x18 -> 99/24x12, played tick 200 -> 212, zero console errors.

## Cycle 25 - 2026-11-08 - Radiation bursts actually speciate

**Area**: God-mode mechanics / radiation burst.

**Defect**: The burst promised "mutations and speciation" but applied exactly one `mutate` per
selected creature. One round moves a genome about 0.05 RMS versus the 0.18 speciation distance,
so the shock often did no speciation at all: seed 7 tick 500 at shares 0.3, 0.5 and 0.8, and
seed 3 at the same shares, all ended with the same registry and a "(0 speciations)" toast. The
old test only checked that mutated genomes stayed valid, so it never caught the gap.

**Fix**: `RADIATION_MUTATION_ROUNDS = 6`, applied as six `mutate` rounds per selected creature
before classification. The count, share bounds, report shape and normal reproduction mutation
are unchanged. A rounds probe showed 4 rounds still gave seed 3 zero speciations at share 0.3,
while 6 rounds gave three new species on both seed 7 and seed 3. ADR-044.

**Evidence (same seed 7, start tick 500, share 0.3, viewport 1440x900)**:
- `cycle25-radiation-before-2026-11-08.png` - toast `radiation_burst: share 0.3 (0 speciations)`;
  3 species / 3 lineages / 2 speciations.
- `cycle25-radiation-after-2026-11-08.png` - toast `radiation_burst: share 0.3 (3 speciations)`;
  6 species / 6 lineages / 5 speciations, with species 4, 5 and 6 in the table and three new
  tick-500 fossil events.

**Played run**: Playwright/Edge fired the burst, stepped 200 ticks to tick 700, then played
1.5 s to tick 712. After the steps: 103 creatures, 5 species alive; new species 4 and 6 held 2
and 3 creatures, while species 5 went extinct at tick 668. After play: 96 creatures, still 5
species alive, species 4 and 6 still present with 2 and 3; zero console errors. Screenshot:
`assets/screenshots/cycle25-radiation-played-2026-11-08.png`.

**Tests**: `test_radiation_burst_speciates_at_the_default_share` (fails on HEAD with
`3 not greater than 3`); suite 238 -> 239, all pass.

**Gates**: `python -m unittest discover` -> 239 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.RadiationBurstTests.test_radiation_burst_speciates_at_the_default_share -v` -> FAIL on HEAD (`3 not greater than 3`)
- `python -m unittest tests.test_web.RadiationBurstTests -v` -> 2 tests, OK after the fix
- `python -m unittest discover` -> `Ran 239 tests ... OK`
- `python capture_radiation.py <main> 8851 .../cycle25-radiation-before-2026-11-08.png` ->
  0 speciations, 3 species
- `python capture_radiation.py <main> 8852 .../cycle25-radiation-after-2026-11-08.png` ->
  3 speciations, 6 species
- `python play_cycle25.py <main> 8853 .../cycle25-radiation-played-2026-11-08.png` -> tick
  700/712, 5 species alive, zero console errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 26 - 2026-11-08 - The fossil record explains an empty history

**Area**: Observatory UI readability / fossil record empty state.

**Dead end**: Ice age was probed first and rejected. At seed 7 tick 500 it halves food and
shifts the 300-tick population (control 26 vs 43 at share 0.5), and seed 3 stays viable, so it
is not a no-op and has no defect to chase.

**Defect**: A fresh world rendered the Fossil record panel as an empty `<ol>` with no copy; at
seed 7 tick 0 the panel read only "FOSSIL RECORD". An operator could not tell whether the
silence was expected or the panel had failed. The suite only rendered worlds with events, so
the empty branch was never covered.

**Fix**: When the recent-event list is empty, render a muted `p.empty-note` ("No events yet.
Speciations and extinctions will appear here as the world runs."); otherwise keep the existing
`<ol>`. The note uses the chart-caption grey in both the inline fallback and `static/app.css`.
ADR-045.

**Evidence (same seed 7, tick 0, viewport 1440x900)**:
- `cycle26-fossil-before-2026-11-08.png` - the fossil panel shows only its heading; the panel is
  blank underneath.
- `cycle26-fossil-after-2026-11-08.png` - the same fresh world shows the muted empty-state note.

**Played run**: Playwright/Edge opened the seed-7 tick-0 world and stepped +100 five times to
tick 500. At tick 500 the note was gone and the panel listed two events (speciation of species
3 at tick 494, species 2 at tick 485); the world held 108 creatures and 3 species. Zero console
errors. Screenshot: `assets/screenshots/cycle26-fossil-played-2026-11-08.png`.

**Tests**: `test_the_fossil_record_explains_an_empty_history` (fails on HEAD because
`class="empty-note"` is absent) and `test_the_fossil_record_shows_events_instead_of_the_empty_note`;
suite 239 -> 241, all pass.

**Gates**: `python -m unittest discover` -> 241 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_fossil_record_explains_an_empty_history tests.test_web.DashboardTests.test_the_fossil_record_shows_events_instead_of_the_empty_note -v` -> 1 FAIL / 1 OK before the fix, 2 OK after
- `python -m unittest discover` -> `Ran 241 tests ... OK`
- `python probe_ice_age.py <main>` -> ice age halved food and shifted populations; rejected
- `python capture_fossil_empty.py <main> 8854 .../cycle26-fossil-before-2026-11-08.png` ->
  blank panel, 0 events
- `python capture_fossil_empty.py <main> 8855 .../cycle26-fossil-after-2026-11-08.png` ->
  empty note present, 0 events
- `python capture_fossil_empty.py <main> 8856 .../cycle26-fossil-played-2026-11-08.png 500` ->
  tick 500, 2 events, note gone, zero console errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 27 - 2026-11-08 - The New world form opens on the active world

**Area**: Observatory controls / New world dialog.

**Defect**: The header names the active world's seed and size, but the New world dialog always
opened at the hardcoded defaults 42 / 60 / 36x18. On a seed-99 / 24x12 world the dialog
contradicted the header and the "same seed, same history" hint, and restarting or branching the
current world required retyping its identity.

**Fix**: Render `engine.seed`, `engine.config.width` and `engine.config.height` into the
dialog's seed, width and height inputs. The founders field stays at 60 (the engine does not
store the founder count), and the server's `/new` defaults are unchanged for non-JS posts.
ADR-046.

**Evidence (same seed 99 / 24x12 world, viewport 1440x900, dialog open)**:
- `cycle27-newworld-before-2026-11-08.png` - header `seed 99 · 24x12`; dialog `42 / 60 / 36 / 18`.
- `cycle27-newworld-after-2026-11-08.png` - the same world; dialog `99 / 60 / 24 / 12`.

**Played run**: Playwright/Edge created the seed-99 / 24x12 world, stepped it to tick 100,
opened **New world**, and submitted the prefilled form unchanged. The header stayed
`seed 99 · 24x12`, the restarted world was at tick 0 with 60 creatures, and playing for 1.5 s
reached tick 12 with 63 creatures. Zero console errors. Screenshot:
`assets/screenshots/cycle27-newworld-played-2026-11-08.png`.

**Tests**: `test_the_new_world_form_prefills_the_active_seed_and_size` (fails on HEAD because
the seed input holds `42`); suite 241 -> 242, all pass.

**Gates**: `python -m unittest discover` -> 242 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_new_world_form_prefills_the_active_seed_and_size -v` -> FAIL on HEAD (`42` not `99`), OK after the fix
- `python -m unittest discover` -> `Ran 242 tests ... OK`
- `python capture_new_world.py <main> 8857 .../cycle27-newworld-before-2026-11-08.png dialog` ->
  header 99/24x12, dialog 42/60/36/18
- `python capture_new_world.py <main> 8858 .../cycle27-newworld-after-2026-11-08.png dialog` ->
  header 99/24x12, dialog 99/60/24/12
- `python capture_new_world.py <main> 8860 .../cycle27-newworld-played-2026-11-08.png play` ->
  tick 100 -> restart at 0 -> play to 12, zero console errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 28 - 2026-11-08 - The save action names the world it captures

**Area**: Progression and saves / save action identity.

**Defect**: `/save` downloaded `primordia-{tick}.json`, which names neither the seed nor the
grid, so saves from different worlds collided in the downloads folder. Clicking save also gave
no in-page confirmation: at seed 99 / 24x12 tick 12 the download was `primordia-12.json` and
the toast stayed empty.

**Fix**: The download is now
`primordia-seed{seed}-{width}x{height}-tick{tick}.json`, with identity read under the existing
lock. A save-link click shows `save: seed N · WxH at tick T` from the header pill and live tick
while the browser download proceeds; the save JSON and `/load` contract are unchanged. ADR-047.

**Evidence (same seed 99 / 24x12 tick-12 save, viewport 1440x900)**:
- `cycle28-save-before-2026-11-08.png` - no toast; scripted download name `primordia-12.json`.
- `cycle28-save-after-2026-11-08.png` - green toast `save: seed 99 · 24x12 at tick 12`; download
  name `primordia-seed99-24x12-tick12.json`.

**Played run**: Playwright/Edge opened the tick-12 seed-99 / 24x12 save, stepped +10 to tick 22
(81 creatures), and clicked save. The download was
`primordia-seed99-24x12-tick22.json` and the toast read `save: seed 99 · 24x12 at tick 22`.
Opening that download through **Open save** produced the notice `save opened: seed 99, 24x12,
tick 22, 81 creatures, 1 lineages`; the world then played to tick 34 with 98 creatures. Zero
console errors. Screenshot: `assets/screenshots/cycle28-save-played-2026-11-08.png`.

**Tests**: `test_save_filename_names_the_seed_and_size` (fails on HEAD with
`primordia-40.json`) and `test_the_save_link_confirms_the_world_in_a_toast`; suite 242 -> 244,
all pass.

**Gates**: `python -m unittest discover` -> 244 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.HttpSmokeTests.test_save_filename_names_the_seed_and_size -v` -> FAIL on HEAD (`primordia-40.json`), OK after the fix
- `python -m unittest tests.test_web.HttpSmokeTests.test_save_filename_names_the_seed_and_size tests.test_web.SaveFeedbackTests -v` -> 2 tests, OK
- `python -m unittest discover` -> `Ran 244 tests ... OK`
- `python make_save_fixture.py <main> .../cycle28-save99.json` -> seed 99, 24x12, tick 12, 63 creatures
- `python capture_save_identity.py <main> 8861 .../cycle28-save-before-2026-11-08.png .../cycle28-save99.json` -> `primordia-12.json`, no toast
- `python capture_save_identity.py <main> 8862 .../cycle28-save-after-2026-11-08.png .../cycle28-save99.json` -> `primordia-seed99-24x12-tick12.json`, toast shown
- `python play_cycle28.py <main> 8863 .../cycle28-save-played-2026-11-08.png .../cycle28-save99.json` -> tick 22 saved, reopened, played to 34, zero console errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 29 - 2026-11-08 - A small cull always removes one creature

**Area**: God-mode mechanics / cull.

**Defect**: The cull form allows a minimum share of 0.05, but `cull` used
`int(len(living) * share)`. On a 10-creature world that is `int(0.5) = 0`, so the button
reported `cull: share 0.05 (0 tiles, 0 creatures)` and the population stayed at 10; the button
looked broken at its own minimum setting.

**Fix**: When any creature is alive, `doomed = max(1, int(len(living) * share))`; an empty
world keeps 0. The share bounds, weakest-first energy/cid order, report shape and save format
are unchanged. ADR-048.

**Evidence (same seed 7, 36x18, tick 0, 10-creature save, viewport 1440x900)**:
- `cycle29-cull-before-2026-11-08.png` - population 10, toast
  `cull: share 0.05 (0 tiles, 0 creatures)`.
- `cycle29-cull-after-2026-11-08.png` - population 9, toast
  `cull: share 0.05 (0 tiles, 1 creatures)`.

**Played run**: Playwright/Edge opened the 10-creature save and culled 5% twice: populations
10 -> 9 -> 8. The survivors then played for 1.5 s to tick 12 at population 8 with one species;
zero console errors. Screenshot: `assets/screenshots/cycle29-cull-played-2026-11-08.png`.

**Tests**: `test_a_small_cull_still_removes_one_creature` (fails on HEAD with `0 != 1`); the
existing 4-creature / 0.5 deterministic cull test still removes 2; suite 244 -> 245, all pass.

**Gates**: `python -m unittest discover` -> 245 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.CullTests.test_a_small_cull_still_removes_one_creature -v` -> FAIL on HEAD (`0 != 1`), OK after the fix
- `python -m unittest tests.test_web.CullTests -v` -> 2 tests, OK
- `python -m unittest discover` -> `Ran 245 tests ... OK`
- `python make_cull_fixture.py <main> .../cycle29-cull10.json` -> seed 7, 36x18, tick 0, 10 creatures
- `python capture_cull.py <main> 8864 .../cycle29-cull-before-2026-11-08.png .../cycle29-cull10.json` -> 10 -> 10, toast 0 creatures
- `python capture_cull.py <main> 8865 .../cycle29-cull-after-2026-11-08.png .../cycle29-cull10.json` -> 10 -> 9, toast 1 creatures
- `python play_cycle29.py <main> 8866 .../cycle29-cull-played-2026-11-08.png .../cycle29-cull10.json` -> 10 -> 9 -> 8, played to tick 12, zero console errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 30 - 2026-11-08 - The fossil record says when it is truncated

**Area**: UI readability / fossil history depth.

**Defect**: Seed 1 at tick 500 held 26 fossil events (23 speciations + 3 extinctions), but the
panel rendered only the latest 20 with no count. Six events were silently hidden, so an
operator could not tell the history was truncated.

**Fix**: Compute `total_events = speciations + extinctions` from the monotonic counters. When it
exceeds `RECENT_EVENTS`, render a muted `latest 20 of N events` caption above the event list;
when every event fits, render no caption. The empty note, order and 20-row window are
unchanged. ADR-049.

**Evidence (same seed 1, tick 500, 26-event save, viewport 1440x900)**:
- `cycle30-fossil-count-before-2026-11-08.png` - 20 list rows, no caption, 26 events known.
- `cycle30-fossil-count-after-2026-11-08.png` - the same 20 rows with
  `latest 20 of 26 events` above them.

**Played run**: Playwright/Edge opened the tick-500 save with the caption at 26, stepped +100 to
tick 600 (caption 27), and played 1.5 s to tick 612 (caption 28). The list stayed at 20 rows
throughout, and every caption matched `speciations + extinctions` from `/state.json`; zero
console errors. Screenshot:
`assets/screenshots/cycle30-fossil-count-played-2026-11-08.png`.

**Tests**: `test_the_fossil_record_says_when_it_is_truncated` (fails on HEAD because the caption
is absent) and `test_the_fossil_record_omits_the_count_when_every_event_fits`; suite 245 -> 247,
all pass.

**Gates**: `python -m unittest discover` -> 247 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_fossil_record_says_when_it_is_truncated tests.test_web.DashboardTests.test_the_fossil_record_omits_the_count_when_every_event_fits -v` -> 1 FAIL / 1 OK before the fix, 2 OK after
- `python -m unittest tests.test_web.DashboardTests.test_the_fossil_record_says_when_it_is_truncated tests.test_web.DashboardTests.test_the_fossil_record_omits_the_count_when_every_event_fits tests.test_web.DashboardTests.test_the_fossil_record_explains_an_empty_history tests.test_web.DashboardTests.test_the_fossil_record_shows_events_instead_of_the_empty_note -v` -> 4 tests, OK
- `python -m unittest discover` -> `Ran 247 tests ... OK`
- `python make_fossil_fixture.py <main> .../cycle30-fossil26.json` -> seed 1, tick 500, 26 events, 122 creatures
- `python capture_fossil_count.py <main> 8867 .../cycle30-fossil-count-before-2026-11-08.png .../cycle30-fossil26.json` -> 20 rows, no caption
- `python capture_fossil_count.py <main> 8868 .../cycle30-fossil-count-after-2026-11-08.png .../cycle30-fossil26.json` -> 20 rows, `latest 20 of 26 events`
- `python play_cycle30.py <main> 8869 .../cycle30-fossil-count-played-2026-11-08.png .../cycle30-fossil26.json` -> caption 26 -> 27 -> 28, zero console errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 31 - 2026-11-08 - The dashboard explains a dead world

**Area**: UI readability / world state.

**Defect**: After the last creature died, the dashboard showed population 0 and a species table
with only its header row, but no message. The world looked broken, and the two recovery paths
(start a new world or introduce near-clones) were invisible unless the operator knew the
god-mode forms.

**Fix**: When `population == 0`, render a red `p.dead-world` notice above the meter reading
"No living creatures remain." and, when the registry is non-empty, "Start a new world, or
introduce near-clones to revive the ancestral lineage."; a world with no registry says "Start a
new world to begin again." The engine, payload and save format are unchanged. ADR-050.

**Evidence (same seed 7, 36x18, tick 0, one-creature save, viewport 1440x900)**:
- `cycle31-dead-world-before-2026-11-08.png` - cull 1.0 leaves population 0 and a blank species
  table with no explanation.
- `cycle31-dead-world-after-2026-11-08.png` - the same dead world shows the red
  "No living creatures remain..." notice.

**Played run**: Playwright/Edge culled the only creature (population 0, notice present), then
introduced three near-clones: the notice disappeared and population returned to 3. The revived
world played 1.5 s to tick 12 with 3 creatures and one species; zero console errors.
Screenshot: `assets/screenshots/cycle31-dead-world-played-2026-11-08.png`.

**Tests**: `test_the_dashboard_explains_a_dead_world` (fails on HEAD because
`class="dead-world"` is absent) and `test_the_dashboard_omits_the_dead_world_note_while_alive`;
suite 247 -> 249, all pass.

**Gates**: `python -m unittest discover` -> 249 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_dashboard_explains_a_dead_world tests.test_web.DashboardTests.test_the_dashboard_omits_the_dead_world_note_while_alive -v` -> 1 FAIL / 1 OK before the fix, 2 OK after
- `python -m unittest discover` -> `Ran 249 tests ... OK`
- `python make_dead_fixture.py <main> .../cycle31-dead1.json` -> seed 7, 36x18, tick 0, 1 creature
- `python capture_dead_world.py <main> 8870 .../cycle31-dead-world-before-2026-11-08.png .../cycle31-dead1.json` -> population 0, no note
- `python capture_dead_world.py <main> 8871 .../cycle31-dead-world-after-2026-11-08.png .../cycle31-dead1.json` -> population 0, note present
- `python play_cycle31.py <main> 8872 .../cycle31-dead-world-played-2026-11-08.png .../cycle31-dead1.json` -> 0 -> 3, notice gone, played to tick 12, zero console errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 32 - 2026-11-08 - The map outlines the tile under the cursor

**Area**: Graphics and effects / map hover feedback.

**Defect**: The map legend tells the operator to hover a tile for its stock and species mix,
but the only feedback was the browser's delayed native title tooltip. The seed-7 tick-500 map
has 77 creature tiles on a dense 36x18 grid, and the tile under the cursor had no visible
outline, so the tooltip's target was ambiguous.

**Fix**: Add a CSS-only hover state: a 1px `#d7e0ea` inset outline (`outline-offset: -1px`) and
a brighter glow on the tile's lineage dot. `outline` is used instead of `box-shadow` so the
meteor/bloom shock outlines survive. The map markup, payload and save format are unchanged.
ADR-051.

**Evidence (same seed 7, tick 500, viewport 1440x900, map panel, first creature tile)**:
- `cycle32-map-hover-before-2026-11-08.png` - tile (14,0) hovered with outline `none`.
- `cycle32-map-hover-after-2026-11-08.png` - the same tile with a white `solid 1px` outline.

**Played run**: Playwright/Edge hovered three creature tiles in sequence: (14,0), (18,0) and
(20,0). Each retained exactly one `.tile:hover`, reported `solid 1px`, and exposed the correct
stock/species title; zero console errors. Screenshot:
`assets/screenshots/cycle32-map-hover-played-2026-11-08.png`.

**Tests**: `test_the_map_tiles_highlight_on_hover` (fails on HEAD because `.tile:hover` is
absent); suite 249 -> 250, all pass.

**Gates**: `python -m unittest discover` -> 250 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_map_tiles_highlight_on_hover -v` -> FAIL on HEAD, OK after the fix
- `python -m unittest discover` -> `Ran 250 tests ... OK`
- `python capture_map_hover.py <main> 8873 .../cycle32-map-hover-before-2026-11-08.png capture` -> 77 creature tiles, (14,0) outline `none`
- `python capture_map_hover.py <main> 8874 .../cycle32-map-hover-after-2026-11-08.png capture` -> (14,0) outline `solid 1px`
- `python capture_map_hover.py <main> 8875 .../cycle32-map-hover-played-2026-11-08.png play` -> (14,0), (18,0), (20,0) each `solid 1px`, zero console errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 33 - 2026-11-08 - The New world confirmation survives the reload

**Area**: Feedback persistence / New world.

**Defect**: The JS New world path showed a toast and then immediately navigated to `/?play=1`,
so the toast was destroyed by the reload. The non-JS `/new` redirect and **Open save** both
carry `notice=` through the reload, leaving the primary UI path inconsistent: after a new
world the header changed but no confirmation remained.

**Fix**: In `createWorld`, compute the notice, show the immediate toast, and navigate to
`/?play=1&notice=<encoded notice>`, matching `openSave`. The `/new` endpoint, payload and save
format are unchanged. ADR-052.

**Evidence (same seed 99 / 24x12 / 60 founders, viewport 1440x900, post-New-world page)**:
- `cycle33-new-world-notice-before-2026-11-08.png` - URL `?play=1`, no notice, header
  `seed 99 · 24x12`, tick 0.
- `cycle33-new-world-notice-after-2026-11-08.png` - URL
  `?play=1&notice=new%20world%3A%20seed%2099...`, green
  `new world: seed 99, 60 founders, 24x12` notice, same header, tick 0.

**Played run**: Playwright/Edge created the same world through the dialog. The notice
persisted, the header read `seed 99 · 24x12`, and the world played 1.5 s to tick 12 with 63
creatures and zero console errors. Screenshot:
`assets/screenshots/cycle33-new-world-notice-played-2026-11-08.png`.

**Tests**: `test_the_new_world_action_keeps_its_notice` (fails on HEAD because the `createWorld`
block has no `&notice=`); suite 250 -> 251, all pass.

**Gates**: `python -m unittest discover` -> 251 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.NewWorldNoticeTests.test_the_new_world_action_keeps_its_notice -v` -> FAIL on HEAD, OK after the fix
- `python -m unittest discover` -> `Ran 251 tests ... OK`
- `python capture_new_world_notice.py <main> 8876 .../cycle33-new-world-notice-before-2026-11-08.png capture` -> URL `?play=1`, no notice
- `python capture_new_world_notice.py <main> 8877 .../cycle33-new-world-notice-after-2026-11-08.png capture` -> notice present, tick 0
- `python capture_new_world_notice.py <main> 8878 .../cycle33-new-world-notice-played-2026-11-08.png play` -> notice persists, played to tick 12, zero console errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 34 - 2026-11-08 - The ecology charts stay readable on a phone

**Area**: UI readability / responsive charts.

**Defect**: The population and trait SVGs carried an inline `max-width:100%` plus a shared CSS
clamp. At a 390x844 viewport the 680px chart was squeezed to 334px, its labels rendered at 7px,
and `.chart-scroll` had no overflow to pan (`scrollWidth == clientWidth == 334`), so a phone
viewer could not read the chart.

**Fix**: Remove the inline `max-width:100%` from both chart SVGs and add
`.chart-svg { max-width: none; }` inside the existing `@media (max-width: 980px)` block. The
desktop shared `max-width:100%` rule stays; at narrow widths the 680px chart overflows and the
existing `.chart-scroll` pans. The phylogeny SVG is unchanged. ADR-053.

**Evidence (same seed 7, tick 500, viewport 390x844, trends panel)**:
- `cycle34-mobile-chart-before-2026-11-08.png` - charts 334x100, labels 7px, no overflow.
- `cycle34-mobile-chart-after-2026-11-08.png` - charts 680x201, labels 14px,
  `scrollWidth 680 > clientWidth 334`.

**Played run**: Playwright/Edge at 390x844 stepped +100 to tick 600 and scrolled the first chart
container to the right edge (`scrollLeft 346`). The chart kept its 680px width and readable
labels at the final tick; zero console errors. Screenshot:
`assets/screenshots/cycle34-mobile-chart-played-2026-11-08.png`.

**Tests**: `test_the_charts_keep_their_reading_width_on_narrow_screens` (fails on HEAD because
the inline `max-width:100%` is present); suite 251 -> 252, all pass.

**Gates**: `python -m unittest discover` -> 252 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_charts_keep_their_reading_width_on_narrow_screens -v` -> FAIL on HEAD, OK after the fix
- `python -m unittest discover` -> `Ran 252 tests ... OK`
- `python capture_mobile_chart.py <main> 8879 .../cycle34-mobile-chart-before-2026-11-08.png capture` -> 334x100, 7px labels, no overflow
- `python capture_mobile_chart.py <main> 8880 .../cycle34-mobile-chart-after-2026-11-08.png capture` -> 680x201, 14px labels, 680 > 334
- `python capture_mobile_chart.py <main> 8881 .../cycle34-mobile-chart-played-2026-11-08.png play` -> tick 600, scrollLeft 346, zero console errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 35 - 2026-11-08 - The bloom form exposes its share

**Area**: God-mode controls / bloom.

**Defect**: The `/god/bloom` form sent only `x`, `y` and `radius`, while `shocks.bloom` and
`_apply_god` already accepted a `share` with a default of 1.0. The cull, ice-age and radiation
forms all exposed their share, so a partial bloom was possible through the API but invisible in
the primary UI.

**Fix**: Add `_number_field("share", "1", "0.05", 1, "0.05")` to the bloom form. The default
of 1 preserves the previous full-bloom behavior; the shock, payload and save format are
unchanged. The god-mode inventory guards now expect 12 inputs and 4 share fields. ADR-054.

**Evidence (same seed 7, tick 500, viewport 1440x900, bloom form)**:
- `cycle35-bloom-before-2026-11-08.png` - the form has `x`, `y` and `radius` only.
- `cycle35-bloom-after-2026-11-08.png` - the same form adds `share` with the full-bloom default 1.

**Played run**: Playwright/Edge set bloom share to 0.2 at (18, 9), radius 1, and fired it. Food
rose from 1004.68 to 1014.68 across 5 tiles: +10.0 total, exactly 2.0 per tile (20% of the
10.0 cap). The toast read `bloom: share 0.2 radius 1 at (18, 9) (5 tiles, 0 creatures)`. The
world then played to tick 512 at population 118 with zero console errors. Screenshot:
`assets/screenshots/cycle35-bloom-share-played-2026-11-08.png`.

**Tests**: `test_the_bloom_form_exposes_its_share` (fails on HEAD because the bloom block has no
`name="share"`); the two god-mode inventory guards now expect 12 inputs and 4 share fields;
suite 252 -> 253, all pass.

**Gates**: `python -m unittest discover` -> 253 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_bloom_form_exposes_its_share -v` -> FAIL on HEAD, OK after the fix
- `python -m unittest discover` -> first run FAILED on the 11-input/3-share inventory guards, then 253 tests OK after updating their expected counts
- `python capture_bloom_share.py <main> 8882 .../cycle35-bloom-before-2026-11-08.png form` -> inputs x, y, radius
- `python capture_bloom_share.py <main> 8883 .../cycle35-bloom-after-2026-11-08.png form` -> inputs x, y, radius, share=1
- `python capture_bloom_share.py <main> 8884 .../cycle35-bloom-share-played-2026-11-08.png play` -> 5 tiles, +10.0 food, 2.0/tile, tick 512, zero console errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 36 - 2026-11-08 - The phylogeny stays readable on a phone

**Area**: UI readability / phylogeny.

**Defect**: The shared `.chart-svg, .tree-svg { max-width:100%; height:auto; }` rule clamped
the phylogeny at narrow widths. At 390x844 the seed-1 tick-500 tree shrank to 334x364 with 8px
labels, and `.tree-container` had no overflow to pan, even though it already had
`overflow-x:auto`.

**Fix**: Add `.tree-svg { max-width: none; }` inside the existing
`@media (max-width: 980px)` block, matching the chart override. Desktop keeps the shared
`max-width:100%` behavior; the tree markup, payload and save format are unchanged. ADR-055.

**Evidence (same seed 1 tick-500 save, viewport 390x844, identical panel/scroll framing)**:
- `cycle36-phylogeny-before-2026-11-08.png` - captured from a detached HEAD worktree: tree
  334x364, labels 8px, `scrollWidth == clientWidth == 334`.
- `cycle36-phylogeny-after-2026-11-08.png` - main tree: 610x666, labels 14px,
  `scrollWidth 610 > clientWidth 334`.
- The pair was recaptured after the first after-shot showed the sticky topbar over the heading,
  so both halves now use the same 390x844 viewport and the same panel-top scroll offset.

**Played run**: Playwright/Edge at 390x844 scrolled the tree container to the right edge
(`scrollLeft 276`). The tree kept its 610px width and readable labels; zero console errors.
Screenshot: `assets/screenshots/cycle36-phylogeny-played-2026-11-08.png`.

**Tests**: `test_the_phylogeny_keeps_its_reading_width_on_narrow_screens` (fails on HEAD because
`.tree-svg` is absent from the 980px block); suite 253 -> 254, all pass.

**Gates**: `python -m unittest discover` -> 254 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_phylogeny_keeps_its_reading_width_on_narrow_screens -v` -> FAIL on HEAD, OK after the fix
- `python -m unittest discover` -> `Ran 254 tests ... OK`
- `git worktree add --detach .../primordia-head HEAD` -> detached pre-fix worktree at 0f79e9c
- `python capture_phylogeny_mobile.py <worktree> 8889 .../cycle36-phylogeny-before-2026-11-08.png .../cycle30-fossil26.json capture` -> 334x364, 8px labels, no overflow
- `python capture_phylogeny_mobile.py <main> 8890 .../cycle36-phylogeny-after-2026-11-08.png .../cycle30-fossil26.json capture` -> 610x666, 14px labels, 610 > 334
- `python capture_phylogeny_mobile.py <main> 8891 .../cycle36-phylogeny-played-2026-11-08.png .../cycle30-fossil26.json play` -> scrollLeft 276, zero console errors
- `git worktree remove .../primordia-head` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 37 - 2026-11-08 - The founder count joins the world identity

**Area**: Progression and saves / world identity.

**Defect**: `Engine.__init__` accepted `founders` but kept no record; the save payload had no
founders key, and the New world dialog hardcoded 60. A world created with 10 founders could not
be replayed by submitting the prefilled dialog, so "same seed, same history" was incomplete.

**Fix**: Store `self.founders` on the engine; add an additive `"founders"` key to the save
payload; have the loader default missing keys to 60 and reject anything that is not a
non-negative whole number; prefill the dialog with
`max(1, min(engine.founders, MAX_FOUNDERS))` so the form stays inside its browser bounds.
`SAVE_VERSION` stays 1 and the simulation state hash is unchanged. ADR-056.

**Evidence (same 10-founder seed-7 save, viewport 1440x900, dialog open)**:
- `cycle37-founders-before-2026-11-08.png` - captured from a detached HEAD worktree: seed 7,
  founders 60, width 36, height 18.
- `cycle37-founders-after-2026-11-08.png` - main tree: the same save shows founders 10.

**Played run**: Playwright/Edge loaded the 10-founder save, opened the dialog at founders 10,
and submitted it unchanged. The notice read `new world: seed 7, 10 founders, 36x18`; the header
stayed `seed 7 · 36x18`, the restarted world held 10 creatures, and playing 1.5 s reached tick
16 at population 11. Zero console errors. Screenshot:
`assets/screenshots/cycle37-founders-played-2026-11-08.png`.

**Tests**: `test_the_engine_remembers_its_founder_count`,
`test_the_founder_count_survives_the_round_trip`,
`test_an_old_save_without_a_founder_count_uses_60` and
`test_the_new_world_form_prefills_the_founder_count` (all fail on HEAD); suite 254 -> 258, all
pass.

**Gates**: `python -m unittest discover` -> 258 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_engine.FounderCountTests tests.test_save.RoundTripTests.test_the_founder_count_survives_the_round_trip tests.test_save.RoundTripTests.test_an_old_save_without_a_founder_count_uses_60 tests.test_web.DashboardTests.test_the_new_world_form_prefills_the_founder_count -v` -> 3 errors / 1 failure on HEAD, 4 OK after
- `python -m unittest discover` -> `Ran 258 tests ... OK`
- `python make_founders_fixture.py <main> .../cycle37-founders10.json` -> founders 10, 10 creatures
- `git worktree add --detach .../primordia-head37 HEAD` -> pre-fix d2d3404
- `python capture_founders_prefill.py <worktree> 8892 .../cycle37-founders-before-2026-11-08.png .../cycle37-founders10.json capture` -> founders 60
- `python capture_founders_prefill.py <main> 8893 .../cycle37-founders-after-2026-11-08.png .../cycle37-founders10.json capture` -> founders 10
- `python capture_founders_prefill.py <main> 8894 .../cycle37-founders-played-2026-11-08.png .../cycle37-founders10.json play` -> notice 10 founders, tick 16, zero console errors
- `git worktree remove .../primordia-head37` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 38 - 2026-11-08 - The save name and toast carry the founder count

**Area**: Progression and saves / save identity.

**Defect**: After Cycle 37 the founder count identifies a world, but `/save` still named the
download `primordia-seed7-36x18-tick12.json` and the toast said only
`save: seed 7 · 36x18 at tick 12`. Two worlds with the same seed and size but different
founders were indistinguishable in the save name and confirmation.

**Fix**: Name the download
`primordia-seed{seed}-f{founders}-{width}x{height}-tick{tick}.json`; add a server-rendered
`data-founders` attribute to the save link; append ` · N founders` to the save toast. The save
JSON and `/load` contract are unchanged. ADR-057.

**Evidence (same 10-founder save, tick 12, viewport 1440x900)**:
- `cycle38-save-before-2026-11-08.png` - toast `save: seed 7 · 36x18 at tick 12`; scripted
  filename `primordia-seed7-36x18-tick12.json`.
- `cycle38-save-after-2026-11-08.png` - toast
  `save: seed 7 · 36x18 · 10 founders at tick 12`; filename
  `primordia-seed7-f10-36x18-tick12.json`.
- The pair was captured from a detached HEAD worktree and the main tree with the same save,
  tick and viewport.

**Played run**: Playwright/Edge saved the tick-12 10-founder world, captured
`primordia-seed7-f10-36x18-tick12.json`, and reopened that download through **Open save**. The
notice read `save opened: seed 7, 36x18, tick 12, 10 creatures, 1 lineages`, and the New world
dialog still prefilled seed 7, founders 10, width 36, height 18. Zero console errors.
Screenshot: `assets/screenshots/cycle38-save-founders-played-2026-11-08.png`.

**Tests**: `test_the_save_link_carries_the_founder_count` added; the filename test now expects
`-f30-` for the 30-founder smoke world; the toast source guard now requires `founders`; suite
258 -> 259, all pass.

**Gates**: `python -m unittest discover` -> 259 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.HttpSmokeTests.test_save_filename_names_the_seed_and_size tests.test_web.SaveFeedbackTests tests.test_web.DashboardTests.test_the_save_link_carries_the_founder_count -v` -> 3 failures on HEAD, 3 OK after
- `python -m unittest discover` -> `Ran 259 tests ... OK`
- `git worktree add --detach .../primordia-head38 HEAD` -> pre-fix 5c9c95e
- `python capture_save_founders.py <worktree> 8895 .../cycle38-save-before-2026-11-08.png .../cycle37-founders10.json capture` -> old filename/toast
- `python capture_save_founders.py <main> 8896 .../cycle38-save-after-2026-11-08.png .../cycle37-founders10.json capture` -> f10 filename/toast
- `python capture_save_founders.py <main> 8897 .../cycle38-save-founders-played-2026-11-08.png .../cycle37-founders10.json play` -> reopened notice, dialog founders 10, zero console errors
- `git worktree remove .../primordia-head38` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 39 - 2026-11-08 - The save-opened notice names the founders

**Area**: Progression and saves / load identity.

**Defect**: After Cycles 37-38 the founder count identifies a world on the header, dialog, save
filename and save toast, but the `/load` notice still said only
`save opened: seed 9, 20x12, tick 15, ...`. The last identity confirmation omitted the founders.

**Fix**: Insert `{fresh.founders} founders` after the seed in the save-opened notice. The upload
body, snapshot verification, session replacement and save format are unchanged. ADR-058.

**Evidence (same 12-founder seed-9 tick-15 save, viewport 1440x900)**:
- `cycle39-load-notice-before-2026-11-08.png` - notice
  `save opened: seed 9, 20x12, tick 15, 16 creatures, 1 lineages`.
- `cycle39-load-notice-after-2026-11-08.png` - notice
  `save opened: seed 9, 12 founders, 20x12, tick 15, 16 creatures, 1 lineages`.
- The pair was captured from a detached HEAD worktree and the main tree with the same upload
  and viewport.

**Played run**: Playwright/Edge uploaded the save, confirmed the notice, then opened the New
world dialog: seed 9, founders 12, width 20, height 12, with header `seed 9 · 20x12` and 16
creatures at tick 15. Zero console errors. Screenshot:
`assets/screenshots/cycle39-load-notice-played-2026-11-08.png`.

**Tests**: `test_the_load_notice_names_the_founders` (fails on HEAD because the notice lacks
`12 founders`); the existing seed/size/tick notice test still passes; suite 259 -> 260.

**Gates**: `python -m unittest discover` -> 260 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.OpenSaveTests.test_the_load_notice_names_the_founders -v` -> FAIL on HEAD (`12 founders` absent), OK after the fix
- `python -m unittest tests.test_web.OpenSaveTests.test_the_load_notice_names_the_founders tests.test_web.OpenSaveTests.test_the_load_notice_names_the_world_shape_and_seed -v` -> 2 tests, OK
- `python -m unittest discover` -> `Ran 260 tests ... OK`
- `python make_load_fixture.py <main> .../cycle39-load12.json` -> seed 9, founders 12, 20x12, tick 15, 16 creatures
- `git worktree add --detach .../primordia-head39 HEAD` -> pre-fix b7bbe17
- `python capture_load_notice.py <worktree> 8898 .../cycle39-load-notice-before-2026-11-08.png .../cycle39-load12.json capture` -> notice without founders
- `python capture_load_notice.py <main> 8899 .../cycle39-load-notice-after-2026-11-08.png .../cycle39-load12.json capture` -> notice with 12 founders
- `python capture_load_notice.py <main> 8900 .../cycle39-load-notice-played-2026-11-08.png .../cycle39-load12.json play` -> dialog founders 12, zero console errors
- `git worktree remove .../primordia-head39` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 40 - 2026-11-08 - The header pill names the full world identity

**Area**: UI readability / world identity.

**Defect**: The header pill still showed only `seed 9 · 20x12` after founders became part of the
world identity in Cycles 37-39. Adding founders would have duplicated them in the save toast,
because the toast read the whole pill and separately appended `data-founders`.

**Fix**: Render `seed {seed} · {founders} founders · {width}x{height}` in the header and update
its title. Remove the save link's `data-founders` attribute and the toast's separate founder
append; the toast now reads the header as the single identity text. The save filename keeps its
`fN` segment, and the save JSON and `/load` contract are unchanged. ADR-059.

**Evidence (same 12-founder seed-9 tick-15 save, viewport 1440x900, topbar)**:
- `cycle40-header-before-2026-11-08.png` - pill `seed 9 · 20x12`.
- `cycle40-header-after-2026-11-08.png` - pill `seed 9 · 12 founders · 20x12`.

**Played run**: Playwright/Edge saved the tick-15 world. The toast read
`save: seed 9 · 12 founders · 20x12 at tick 15` (one mention, no duplication), the filename was
`primordia-seed9-f12-20x12-tick15.json`, and the New world dialog still prefilled seed 9,
founders 12, width 20, height 12. Zero console errors. Screenshot:
`assets/screenshots/cycle40-header-played-2026-11-08.png`.

**Tests**: the save-link `data-founders` test was replaced by
`test_the_header_names_the_world_founders` (fails on HEAD because the pill lacks founders); the
save feedback guard now requires `world.textContent`. Suite stays at 260, all pass.

**Gates**: `python -m unittest discover` -> 260 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_header_names_the_world_founders -v` -> FAIL on HEAD, OK after the fix
- `python -m unittest tests.test_web.DashboardTests.test_the_header_names_the_world_founders tests.test_web.DashboardTests.test_the_header_names_the_world_seed_and_size tests.test_web.SaveFeedbackTests -v` -> 3 tests, OK
- `python -m unittest discover` -> `Ran 260 tests ... OK`
- `git worktree add --detach .../primordia-head40 HEAD` -> pre-fix bf5ab8d
- `python capture_header_founders.py <worktree> 8901 .../cycle40-header-before-2026-11-08.png .../cycle39-load12.json capture` -> `seed 9 · 20x12`
- `python capture_header_founders.py <main> 8902 .../cycle40-header-after-2026-11-08.png .../cycle39-load12.json capture` -> `seed 9 · 12 founders · 20x12`
- `python capture_header_founders.py <main> 8903 .../cycle40-header-played-2026-11-08.png .../cycle39-load12.json play` -> toast once, filename f12, dialog founders 12, zero console errors
- `git worktree remove .../primordia-head40` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 41 - 2026-11-08 - Phylogeny nodes glow under the cursor

**Area**: Graphics and effects / phylogeny interaction.

**Defect**: The interactive cladogram's nodes expose rich title metadata, but the only hover
feedback was the browser's delayed native tooltip. On the 610px seed-1 tree the small circles
gave no visible target, unlike the map tiles that gained a hover ring.

**Fix**: Add CSS-only hover styling: `.node:hover circle` uses a `#63b3ed` stroke at 2.5px plus
a `drop-shadow` glow, `.node:hover text` turns white, and `.node` uses a help cursor. The tree
markup, payload and save format are unchanged. ADR-060.

**Evidence (same seed-1 tick-500 save, viewport 1440x900, first node)**:
- `cycle41-tree-hover-before-2026-11-08.png` - Species 1 with its inline white 1.5px stroke and
  `#d7e0ea` label.
- `cycle41-tree-hover-after-2026-11-08.png` - the same node with a cyan 2.5px glow and white
  label.

**Played run**: Playwright/Edge hovered Species 1, 2 and 3 in sequence. Each kept exactly one
`.node:hover`, reported the cyan 2.5px stroke and white label, and exposed the correct title;
zero console errors. Screenshot:
`assets/screenshots/cycle41-tree-hover-played-2026-11-08.png`.

**Tests**: `test_the_phylogeny_nodes_highlight_on_hover` (fails on HEAD because `.node:hover
circle` is absent); suite 260 -> 261, all pass.

**Gates**: `python -m unittest discover` -> 261 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_phylogeny_nodes_highlight_on_hover -v` -> FAIL on HEAD, OK after the fix
- `python -m unittest discover` -> `Ran 261 tests ... OK`
- `git worktree add --detach .../primordia-head41 HEAD` -> pre-fix 7a349c7
- `python capture_tree_hover.py <worktree> 8904 .../cycle41-tree-hover-before-2026-11-08.png .../cycle30-fossil26.json capture` -> white 1.5px stroke, first living node
- `python capture_tree_hover.py <main> 8905 .../cycle41-tree-hover-after-2026-11-08.png .../cycle30-fossil26.json capture` -> cyan 2.5px stroke, white label
- `python capture_tree_hover.py <main> 8906 .../cycle41-tree-hover-played-2026-11-08.png .../cycle30-fossil26.json play` -> Species 1/2/3, one hovered each, zero console errors
- `git worktree remove .../primordia-head41` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 42 - 2026-11-08 - The species table sorts by its analysis columns

**Area**: UI readability / table interaction.

**Defect**: The species table always ordered rows by living count then id. Drift,
near-threshold count, peak and birth tick were visible but could not drive the order, so the
operator could not inspect the speciation distribution without scanning every row; the
closest-lineage line named only the single maximum.

**Fix**: Accept a validated `?sort=` key (`id`, `alive`, `peak`, `drift`, `near` or `born`;
default `alive`, unknown keys fall back to `alive`). Render the sortable headers as links, mark
the active column with `aria-sort` and an arrow, carry the key in the body's `data-sort`, and
have `app.js` append it to every `/live` request so live steps and play keep the order. The
payload and save format are unchanged. ADR-061.

**Evidence (same seed-1 tick-500 save, viewport 1440x900, species panel)**:
- `cycle42-species-sort-before-2026-11-08.png` - 24 rows in the fixed alive order, species 1
  (43 alive) first, plain headers.
- `cycle42-species-sort-after-2026-11-08.png` - 24 rows in drift order, species 16 (drift 0.168)
  first, `DRIFT ▼` active.

**Played run**: Playwright/Edge clicked the drift header, then the near header, then +100. The
drift order started with species 16 (0.168); the near order started with species 1 (13 near);
after the step to tick 600 the near order was still active with species 1 at 11 near and 23
rows. Zero console errors. Screenshot:
`assets/screenshots/cycle42-species-sort-played-2026-11-08.png`.

**Tests**: `test_the_species_table_sorts_by_drift` (helper order and fallback) and
`test_the_species_table_headers_offer_sorts` (links, `aria-sort`, body sort); the existing
table test now checks the drift/near links. Suite 261 -> 263, all pass.

**Gates**: `python -m unittest discover` -> 263 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_species_table_sorts_by_drift tests.test_web.DashboardTests.test_the_species_table_headers_offer_sorts tests.test_web.DashboardTests.test_dashboard_species_table_shows_drift_near_and_diet -v` -> 1 failure / 2 errors on HEAD, 3 OK after
- `python -m unittest discover` -> `Ran 263 tests ... OK`
- `git worktree add --detach .../primordia-head42 HEAD` -> pre-fix 89f6d41
- `python capture_species_sort.py <worktree> 8907 .../cycle42-species-sort-before-2026-11-08.png .../cycle30-fossil26.json capture-alive` -> 24 rows, species 1 first
- `python capture_species_sort.py <main> 8908 .../cycle42-species-sort-after-2026-11-08.png .../cycle30-fossil26.json capture-drift` -> 24 rows, species 16 first, drift active
- `python capture_species_sort.py <main> 8909 .../cycle42-species-sort-played-2026-11-08.png .../cycle30-fossil26.json play` -> drift -> near -> +100, near persists at tick 600, zero console errors
- `git worktree remove .../primordia-head42` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 43 - 2026-11-08 - Phylogeny nodes are keyboard-focusable

**Area**: UI readability / keyboard accessibility.

**Defect**: The phylogeny nodes exposed rich title metadata on mouse hover, but they were absent
from the tab order and had no focus style. A keyboard user could not reach or see the selected
lineage, even though the tree has only 24 nodes.

**Fix**: Add `tabindex="0"` to each `<g class="node ...">` and extend the existing cyan hover
rules to `:focus-visible`; `.node:focus-visible` drops the default outline because the cyan
circle halo and white label are the focus indicator. The tree markup otherwise, payload and save
format are unchanged. The map remains pointer-only. ADR-062.

**Evidence (same seed-1 tick-500 save, viewport 1440x900, tree panel)**:
- `cycle43-tree-focus-before-2026-11-08.png` - after focusing the born sort link and pressing
  Tab, the active element is `BODY`; no tree node can take focus.
- `cycle43-tree-focus-after-2026-11-08.png` - the same Tab lands on `g.node-alive` Species 1
  with the cyan 2.5px halo, white label and `focus-visible`.

**Played run**: Playwright/Edge focused the born sort link, then pressed Tab twice. Focus moved
from Species 1 to Species 2, both reporting the cyan 2.5px halo, white label and `focus-visible`;
zero console errors. Screenshot:
`assets/screenshots/cycle43-tree-focus-played-2026-11-08.png`.

**Tests**: `test_the_phylogeny_nodes_are_keyboard_focusable` (fails on HEAD because the `<g>` has
no tabindex and the CSS has no focus-visible rules); suite 263 -> 264, all pass.

**Gates**: `python -m unittest discover` -> 264 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_phylogeny_nodes_are_keyboard_focusable -v` -> FAIL on HEAD, OK after the fix
- `python -m unittest discover` -> `Ran 264 tests ... OK`
- `git worktree add --detach .../primordia-head43 HEAD` -> pre-fix ea14a72
- `python capture_tree_focus.py <worktree> 8910 .../cycle43-tree-focus-before-2026-11-08.png .../cycle30-fossil26.json capture` -> active element BODY
- `python capture_tree_focus.py <main> 8911 .../cycle43-tree-focus-after-2026-11-08.png .../cycle30-fossil26.json capture` -> Species 1 cyan focus
- `python capture_tree_focus.py <main> 8912 .../cycle43-tree-focus-played-2026-11-08.png .../cycle30-fossil26.json play` -> Species 1 -> Species 2, zero console errors
- `git worktree remove .../primordia-head43` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 44 - 2026-11-08 - The map is keyboard-inspectable

**Area**: UI readability / keyboard accessibility.

**Defect**: The map's 648 tiles exposed food and species mix only through hover titles. The
map had no tab stop, no selection style and no live status, so a keyboard user could not inspect
the primary visualization; arrow keys still stepped the world because the map never held focus.

**Fix**: Render the map as one `role="group"` tab stop carrying `data-width` and `data-height`,
plus a polite `#map-status` line. `app.js` now selects the first tile on focus, moves a cyan
`.tile.selected` ring with the arrow keys, prevents those keys from reaching the global step
shortcut, and reapplies the in-memory selection after every `/live` fragment. The payload and
save format are unchanged. ADR-063.

**Evidence (same seed-7 tick-500 world, viewport 1440x900, map panel)**:
- `cycle44-map-keys-before-2026-11-08.png` - Tab from the save link leaves a sort `INPUT`
  active; the map is not focusable, has no selection and no status line.
- `cycle44-map-keys-after-2026-11-08.png` - the same Tab lands on the map with the cyan focus
  ring, tile (0, 0) selected and `inspecting tile (0, 0) food 5.65` in the live line.

**Played run**: Playwright/Edge focused the map from the save link, pressed Right then Down,
clicked `+100`, and returned to the map with Tab. Before the step the selection reported tile
(1, 1); after the step to tick 600 the same selection survived and Right moved it to tile (2, 1)
at food 0.03. Zero console errors. Screenshot:
`assets/screenshots/cycle44-map-keys-played-2026-11-08.png`.

**Tests**: `test_the_map_is_keyboard_inspectable` (markup, dimensions, JS arrow tokens and
selected/focus/status CSS) fails on HEAD and passes after the fix. Suite 264 -> 265, all pass.

**Gates**: `python -m unittest discover` -> 265 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_map_is_keyboard_inspectable -v` -> FAIL on HEAD, OK after the fix
- `python -m unittest discover` -> `Ran 265 tests ... OK`
- `python -m primordia run --seed 7 --ticks 500 --save .../cycle44-world.json` -> tick 500, 108 creatures, 3 species, 648 tiles
- `git worktree add --detach .../primordia-head44 HEAD` -> pre-fix de30be0
- `python capture_map_keys.py <worktree> 8920 .../cycle44-map-keys-before-2026-11-08.png .../cycle44-world.json capture` -> active INPUT, map tabindex -1, 0 selected, no status
- `python capture_map_keys.py <main> 8921 .../cycle44-map-keys-after-2026-11-08.png .../cycle44-world.json capture` -> map focused, tile (0, 0) selected, zero errors
- `python capture_map_keys.py <main> 8922 .../cycle44-map-keys-played-2026-11-08.png .../cycle44-world.json play` -> (0,0) -> (1,1) -> +100 -> (2,1), zero console errors
- `git worktree remove .../primordia-head44` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 45 - 2026-11-08 - Active hunters are ringed on the map

**Area**: Combat feel / predator visibility.

**Defect**: The species table exposed each lineage's herbivore/carnivore split, but the map
only encoded lineage hue. `state_payload` sent `[x, y, species]` per creature, `_map_html` could
not know which dots were hunters, and the legend had no hunter key. After **introduce
predators**, the new lineage looked like any other new lineage.

**Fix**: Add a `hunters` list to `state_payload`, using the engine's existing
`HUNT_DIET_MIN`/`HUNT_AGGRESSION_MIN` thresholds and adding no engine state. Hunter dots carry
`data-hunter="1"` and an orange outline, including fanned mini-dots; the legend gains a
`hunter ring` key and tile titles append `N hunter(s)` to the species mix. The simulation,
request contract and save format are unchanged. ADR-064.

**Evidence (same seed-7 tick-500 save with ten introduced predators, viewport 1440x900, map panel)**:
- `cycle45-hunters-before-2026-11-08.png` - 10 lineage dots, no hunter ring and no `hunter ring`
  legend key; 0 marked dots.
- `cycle45-hunters-after-2026-11-08.png` - the same 10 dots are ringed, the `hunter ring` key is
  present, and the computed outline is `rgb(246, 173, 85)`; 648 tiles, zero console errors.

**Played run**: Playwright/Edge loaded the base seed-7 tick-500 world, clicked **introduce
predators** with count 10, saw the rings appear, then clicked `+100` and focused the map from
the save link. At tick 600 the map held 13 ringed hunter dots, population was 107, species 2
had gone extinct, and the selected tile status still worked; zero console errors. Screenshot:
`assets/screenshots/cycle45-hunters-played-2026-11-08.png`.

**Tests**: `test_the_map_marks_hunters_with_a_ring` fails on HEAD with `KeyError: 'hunters'`
and passes after the fix; the existing mixed-tile exact class-count test stays green by keeping
`class="dot mini"` and adding only the data marker. Suite 265 -> 266, all pass.

**Gates**: `python -m unittest discover` -> 266 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_map_marks_hunters_with_a_ring -v` -> KeyError on HEAD, OK after
- `python -m unittest discover` -> `Ran 266 tests ... OK`
- `python - (predator fixture script)` -> loaded `cycle44-world.json`, `shocks.predators(engine, 10)`, saved `cycle45-hunters.json`; tick 500, 118 creatures, 4 species, 10 hunters
- `git worktree add --detach .../primordia-head45 5cfdfd5` -> pre-fix worktree
- `python capture_hunters.py <worktree> 8930 .../cycle45-hunters-before-2026-11-08.png .../cycle45-hunters.json capture` -> 0 hunter dots, no hunter key
- `python capture_hunters.py <main> 8931 .../cycle45-hunters-after-2026-11-08.png .../cycle45-hunters.json capture` -> 10 hunter dots, `rgb(246, 173, 85)` outline, zero errors
- `python capture_hunters.py <main> 8932 .../cycle45-hunters-played-2026-11-08.png .../cycle44-world.json play` -> predators -> +100 -> tick 600, 13 hunter dots, zero errors
- `git worktree remove .../primordia-head45` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 46 - 2026-11-08 - Web saves carry their trend history

**Area**: Progression and saves / saved trend history.

**Defect**: `/save` returned only the engine snapshot, and `/load` replaced the session history
with one point at the loaded tick. A player who downloaded a tick-500 world and reopened it lost
the ecology charts and saw the `history starts at tick 500` note instead of the run's lines.

**Fix**: Add an optional `history` field to saves served by the web observatory. `/load`
validates its shape and finite trait values, rejects stale or non-monotonic points, and restores
it only when the final point matches the loaded engine's tick, population and living-species
count. Old, CLI and malformed saves fall back to the existing one-point chart. `SAVE_VERSION`,
the engine and the CLI save format are unchanged. ADR-065.

**Evidence (same seed-7 tick-500 fixture with a 500-point history, viewport 1440x900, trends panel)**:
- `cycle46-history-before-2026-11-08.png` - one point at tick 500, 7 circles, the two
  `history starts at tick 500` notes, 1 history point.
- `cycle46-history-after-2026-11-08.png` - 7 polylines, ticks 1 to 500, 500 history points,
  zero console errors.

**Played run**: Playwright/Edge opened the history fixture, clicked `+100` to tick 600,
downloaded `/save`, then reopened that download through **Open save**. The reopened chart kept
500 points from tick 35 to 600, 7 polylines and the same selected state; zero console errors.
Screenshot: `assets/screenshots/cycle46-history-played-2026-11-08.png`.

**Tests**: `test_a_web_save_carries_the_served_history` failed with `KeyError: 'history'`;
`test_an_uploaded_web_save_restores_its_history` failed with `[15]` instead of `[0, 15]`;
`test_a_stale_saved_history_is_ignored` was already green. After the fix all three pass. Suite
266 -> 269, all pass.

**Gates**: `python -m unittest discover` -> 269 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest <history save/load tests> -v` -> KeyError + load mismatch on HEAD, OK after
- `python -m unittest discover` -> `Ran 269 tests ... OK`
- `python - (fixture script)` -> replayed seed 7 for 500 ticks, asserted the same snapshot hash as `cycle44-world.json`, wrote `cycle46-history.json` with 500 points, ticks 1-500
- `git worktree add --detach .../primordia-head46 06aa7ad` -> pre-fix worktree
- `python capture_history.py <worktree> 8941 .../cycle46-history-before-2026-11-08.png .../cycle44-world.json .../cycle46-history.json capture` -> 1 point, 0 polylines, history-start notes
- `python capture_history.py <main> 8942 .../cycle46-history-after-2026-11-08.png ...` -> 500 points, 7 polylines, zero errors
- `python capture_history.py <main> 8943 .../cycle46-history-played-2026-11-08.png ... play` -> +100 to tick 600, download/reopen keeps 500 points, zero errors
- `git worktree remove .../primordia-head46` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 47 - 2026-11-08 - Every intervention leaves a named last-shock line

**Area**: UI readability / shock feedback.

**Defect**: Meteor and bloom stored a `last_shock` and kept their map outline, but cull,
introduce, predators, ice age and radiation cleared the session value. Those non-spatial shocks
left only a transient toast, so once it faded the dashboard could not say which intervention had
changed the world.

**Fix**: Store `action` and `detail` for every successful shock and render a persistent
`last shock: ...` line below the map legend. Keep tile outlines only for the spatial meteor and
bloom actions by guarding `_map_html` on the action and retaining their radius fields. The save
format, engine state and request contract are unchanged. ADR-066.

**Evidence (same seed-7 tick-500 save, viewport 1440x900, map panel)**:
- `cycle47-shock-status-before-2026-11-08.png` - the ice-age notice is present, no persistent
  line, 0 shock tiles.
- `cycle47-shock-status-after-2026-11-08.png` - `last shock: ice age (share 0.5)`, still 0
  tile outlines; same tick and 563 chilled tiles.

**Played run**: Playwright/Edge fired the ice-age form, stepped `+100` to tick 600, then fired
cull. The persistent line stayed through the step and changed to
`last shock: cull (share 0.25)`, with no false tile outlines; zero console errors. Screenshot:
`assets/screenshots/cycle47-shock-status-played-2026-11-08.png`.

**Tests**: `test_the_last_shock_is_named_on_the_map` and
`test_an_ice_age_is_named_in_the_live_fragment` fail on HEAD (missing line, KeyError on the
non-spatial outline path) and pass after; the meteor-to-cull test now also checks the cull line.
Suite 269 -> 271, all pass.

**Gates**: `python -m unittest discover` -> 271 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest <shock-status tests> -v` -> missing line + KeyError on HEAD, OK after
- `python -m unittest discover` -> `Ran 271 tests ... OK`
- `git worktree add --detach .../primordia-head47 f7d89f2` -> pre-fix worktree
- `python capture_shock_status.py <worktree> 8950 .../cycle47-shock-status-before-2026-11-08.png .../cycle44-world.json capture` -> no line, 0 outline
- `python capture_shock_status.py <main> 8951 .../cycle47-shock-status-after-2026-11-08.png ...` -> `last shock: ice age (share 0.5)`, 0 outline
- `python capture_shock_status.py <main> 8953 .../cycle47-shock-status-played-2026-11-08.png ... play` -> ice age -> +100 -> cull, line updates, zero console errors
- `git worktree remove .../primordia-head47` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 48 - 2026-11-08 - Successful hunts are counted

**Area**: Mechanics / combat feedback.

**Defect**: Hunter rings made predators visible, but successful attacks only reduced the
population. `Engine`, `/state.json`, the save and the meter had no kill count, so combat had no
aggregate feedback and a predator shock could not be measured.

**Fix**: Add `Engine.kills`, incremented only when `_attack` kills its target. Carry it in the
snapshot hash and save data, default old saves to zero and reject negative/non-integer values;
expose it in `state_payload` and add a `kills` meter stat before `tick`, leaving app.js's
speciations/extinctions indices intact. The save version and request contract are unchanged.
ADR-067.

**Evidence (same seed-7 predator save at tick 700, viewport 1440x900, meter bar)**:
- `cycle48-kills-before-2026-11-08.png` - 60 population / 2 species / 4 lineages / 3
  speciations / 2 extinctions / tick 700; no kills stat.
- `cycle48-kills-after-2026-11-08.png` - the same six stats plus `89 kills`.

**Played run**: Playwright/Edge loaded the base seed-7 tick-500 save (kills 0), introduced 10
predators, stepped `+100`, downloaded `/save`, and reopened it. At tick 600 the meter and
`/state.json` both showed 43 kills; the reopened download still showed 43; zero console
errors. Screenshot: `assets/screenshots/cycle48-kills-played-2026-11-08.png`.

**Tests**: New payload, meter, save round-trip and old-save-default tests failed first (KeyError,
missing meter text, AttributeError); the staged predator test now asserts one kill. Suite
271 -> 275, all pass.

**Gates**: `python -m unittest discover` -> 275 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest <five kill tests> -v` -> 1 failure + 4 errors on HEAD, all OK after
- `python -m unittest discover` -> `Ran 275 tests ... OK`
- `python - (predator fixture)` -> loaded cycle44, introduced 10 predators, stepped 200, saved `cycle48-kills.json`; tick 700, 60 creatures, 89 kills
- `git worktree add --detach .../primordia-head48 6d79313` -> pre-fix worktree
- `python capture_kills.py <worktree> 8960 .../cycle48-kills-before-2026-11-08.png .../cycle48-kills.json capture` -> six stats, no kills
- `python capture_kills.py <main> 8961 .../cycle48-kills-after-2026-11-08.png ...` -> 89 kills
- `python capture_kills.py <main> 8962 .../cycle48-kills-played-2026-11-08.png ... play` -> 43 kills after +100, 43 after reopen, zero errors
- `git worktree remove .../primordia-head48` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 49 - 2026-11-08 - The population chart labels both axes

**Area**: UI readability / chart axes.

**Defect**: The population chart drew a green population series against the left y-axis and a
teal species series against the right y-axis, but neither axis was labelled. The top legend
named the series by colour only, so the unit of each scale had to be inferred.

**Fix**: Add small `population` (left) and `species` (right) labels at the bottom of the
population SVG, coloured to match the series and tagged with the `axis-label` class. The trait
chart, payload, save format and chart width are unchanged. ADR-068.

**Evidence (same pre-rolled seed-7 tick-500 chart, viewport 1440x900, trends panel)**:
- `cycle49-axis-before-2026-11-08.png` - 7 polylines, ticks 0 to 500, no axis labels.
- `cycle49-axis-after-2026-11-08.png` - the same 7 polylines plus `population` and `species`
  beneath the tick labels.

**Played run**: Playwright/Edge opened the pre-rolled world, stepped `+100` to tick 600 and
re-captured; both axis labels stayed in place and the chart showed 7 polylines from tick 0 to
600. Zero console errors. Screenshot:
`assets/screenshots/cycle49-axis-played-2026-11-08.png`.

**Tests**: `test_the_population_chart_labels_both_axes` fails on HEAD with 0 labels and passes
after; suite 275 -> 276, all pass.

**Gates**: `python -m unittest discover` -> 276 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.TimeSeriesTests.test_the_population_chart_labels_both_axes -v` -> 0 != 2 on HEAD, OK after
- `python -m unittest discover` -> `Ran 276 tests ... OK`
- `python -m primordia web --help` -> confirms `--seed`, `--ticks`, `--port`
- `git worktree add --detach .../primordia-head49 9e68a1d` -> pre-fix worktree
- `python capture_axis.py <worktree> 8970 .../cycle49-axis-before-2026-11-08.png capture` -> no axis labels
- `python capture_axis.py <main> 8971 .../cycle49-axis-after-2026-11-08.png capture` -> population + species labels
- `python capture_axis.py <main> 8972 .../cycle49-axis-played-2026-11-08.png play` -> +100 to tick 600, labels intact, zero errors
- `git worktree remove .../primordia-head49` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 50 - 2026-11-08 - The save toast names the kill count

**Area**: Progression and saves / save identity.

**Defect**: The save JSON carried kills, but the `/save` toast named only seed, founders, size and
tick. The meter had no stable selector for the value, so a player downloading a combat run got
no confirmation that its kill record was included.

**Fix**: Tag the kills meter stat with `data-stat="kills"` and have the save click handler read
it and append ` · N kills` to the existing toast. The save filename, JSON schema and request
contract are unchanged. ADR-069.

**Evidence (same seed-7 tick-700 save with 89 kills, viewport 1440x900, toast)**:
- `cycle50-save-toast-before-2026-11-08.png` - `save: seed 7 · 60 founders · 36x18 at tick 700`.
- `cycle50-save-toast-after-2026-11-08.png` - the same toast ending `· 89 kills`.

**Played run**: Playwright/Edge clicked the save link, captured the toast and downloaded the
file. The toast named 89 kills and the downloaded JSON carried `kills: 89` at tick 700; zero
console errors. Screenshot:
`assets/screenshots/cycle50-save-toast-played-2026-11-08.png`.

**Tests**: `test_the_save_toast_names_the_kill_count` fails on HEAD because the page has no
`data-stat="kills"` and the JS has no selector; it passes after. Suite 276 -> 277, all pass.

**Gates**: `python -m unittest discover` -> 277 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.SaveFeedbackTests.test_the_save_toast_names_the_kill_count -v` -> missing data-stat on HEAD worktree, OK after
- `python -m unittest discover` -> `Ran 277 tests ... OK`
- `Copy-Item .../test_web.py <worktree>/tests/test_web.py` -> enabled the pre-fix failing-test check
- `git worktree add --detach .../primordia-head50 7580bb3` -> pre-fix worktree
- `python capture_save_toast.py <worktree> 8980 .../cycle50-save-toast-before-2026-11-08.png .../cycle48-kills.json capture` -> toast without kills
- `python capture_save_toast.py <main> 8981 .../cycle50-save-toast-after-2026-11-08.png ...` -> toast with 89 kills
- `python capture_save_toast.py <main> 8982 .../cycle50-save-toast-played-2026-11-08.png ... play` -> toast + JSON `kills: 89`, zero errors
- `git worktree remove .../primordia-head50` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 51 - 2026-11-08 - The map legend hint names keyboard focus

**Area**: UI readability / keyboard discoverability.

**Defect**: The map is a focusable, arrow-inspectable grid, but its visible legend hint still
said only `hover a tile for its stock and species mix`. The hint contradicted the primary
affordance even though the status line named the keyboard path.

**Fix**: Change the hint to `hover or focus a tile for its stock and species mix`. The map
status line, ARIA label, focus ring, selection, pointer hover and payload are unchanged.
ADR-070.

**Evidence (same seed-7 tick-500 save, viewport 1440x900, map panel)**:
- `cycle51-legend-hint-before-2026-11-08.png` - map focused, tile (0,0) selected, hint says
  `hover a tile...`.
- `cycle51-legend-hint-after-2026-11-08.png` - same map state, hint says `hover or focus...`.

**Played run**: Playwright/Edge focused the save link, pressed Tab onto the map, used Right and
Down to reach tile (1,1), stepped `+100` to tick 600, then returned to the map and moved Right
to tile (2,1). The hint stayed visible in every state; zero console errors. Screenshot:
`assets/screenshots/cycle51-legend-hint-played-2026-11-08.png`.

**Tests**: `test_the_map_legend_mentions_keyboard_focus` fails on HEAD and passes after; the
existing legend test now expects the new wording. Suite 277 -> 278, all pass.

**Gates**: `python -m unittest discover` -> 278 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_map_legend_mentions_keyboard_focus -v` -> FAIL on HEAD, OK after
- `python -m unittest discover` -> `Ran 278 tests ... OK`
- `git worktree add --detach .../primordia-head51 5bd7996` -> pre-fix worktree
- `python capture_map_keys.py <worktree> 8990 .../cycle51-legend-hint-before-2026-11-08.png .../cycle44-world.json capture` -> old hint
- `python capture_map_keys.py <main> 8991 .../cycle51-legend-hint-after-2026-11-08.png ... capture` -> new hint
- `python capture_map_keys.py <main> 8992 .../cycle51-legend-hint-played-2026-11-08.png ... play` -> (0,0) -> (1,1) -> +100 -> (2,1), zero errors
- `git worktree remove .../primordia-head51` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 52 - 2026-11-08 - The map marks the last successful kill

**Area**: Graphics and effects / combat feedback.

**Defect**: The meter counted 89 kills in a predator run, but the map had no spatial record of
a successful hunt. `Engine.kills` was aggregate, `state_payload` exposed no kill location, and
`_map_html` could mark hunters and shocks but not kills.

**Fix**: Add optional `Engine.last_kill = (x, y, tick)`, set only when `_attack` kills. Include
it in the snapshot hash and save data (old saves default to None); validate three whole numbers,
world bounds and `0 <= tick <= engine.tick` on load. Expose it in `state_payload`, mark its map
tile with a red `.last-kill` ring and title `last kill at tick T`, and add a `last kill` legend
key. `SAVE_VERSION` and the request contract are unchanged. ADR-071.

**Evidence (same seed-7 tick-700 predator save, viewport 1440x900, map panel)**:
- `cycle52-last-kill-before-2026-11-08.png` - no marker, no `last kill` legend key.
- `cycle52-last-kill-after-2026-11-08.png` - one red ring on (6,5), title
  `last kill at tick 694`, legend key present.

**Played run**: Playwright/Edge introduced 10 predators, stepped `+100` to tick 600, and the map
marked (31,16) with `last kill at tick 599`; zero console errors. Screenshot:
`assets/screenshots/cycle52-last-kill-played-2026-11-08.png`.

**Tests**: New payload/map and save tests plus the old-save None fallback; the staged predator
test now checks the coordinate. Suite 278 -> 281, all pass.

**Gates**: `python -m unittest discover` -> 281 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest <last-kill focused tests> -v` -> 4 errors on HEAD, OK after
- `python -m unittest discover` -> `Ran 281 tests ... OK`
- `python - (predator fixture)` -> step to 700, kills 89, last_kill (6,5,694), saved `cycle52-last-kill.json`
- `git worktree add --detach .../primordia-head52 84c3896` -> pre-fix worktree
- `python capture_last_kill.py <worktree> 9000 .../cycle52-last-kill-before-2026-11-08.png ... capture` -> 0 markers, no key
- `python capture_last_kill.py <main> 9001 .../cycle52-last-kill-after-2026-11-08.png ...` -> 1 marker, last kill at tick 694
- `python capture_last_kill.py <main> 9002 .../cycle52-last-kill-played-2026-11-08.png ... play` -> marker (31,16) at tick 599, zero errors
- `git worktree remove .../primordia-head52` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 53 - 2026-11-08 - The species table sorts by carnivore count

**Area**: Combat feel / species analysis.

**Defect**: The species table exposed each lineage's H/C split, but the diet header was plain
text. Finding the predator lineage in a hunter world still meant scanning every diet cell, even
after hunters, kills and the last-kill ring became visible.

**Fix**: Add a `carn` sort key, render the diet header as a sort link, and order rows by
carnivore count descending with id breaking ties. Reuse the existing body `data-sort`, `/live`
sort propagation, `aria-sort` and arrow. The payload, save format and simulation are unchanged.
ADR-072.

**Evidence (same seed-7 tick-500 hunter save, viewport 1440x900, species panel)**:
- `cycle53-carn-sort-before-2026-11-08.png` - `?sort=carn` falls back to alive; species 1
  (105H/0C) is first.
- `cycle53-carn-sort-after-2026-11-08.png` - `diet ▼` is active and species 4 (0H/10C) is first.

**Played run**: Playwright/Edge clicked the diet header, then stepped `+100` to tick 600. The
same `diet ▼` order stayed active with species 4 first (16C) and 3 rows; zero console errors.
Screenshot: `assets/screenshots/cycle53-carn-sort-played-2026-11-08.png`.

**Tests**: `test_the_species_table_sorts_by_carnivores` and the updated header/table assertions
fail on HEAD and pass after. Suite 281 -> 282, all pass.

**Gates**: `python -m unittest discover` -> 282 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest <carn sort/header/table tests> -v` -> failures on HEAD, OK after
- `python -m unittest discover` -> `Ran 282 tests ... OK`
- `git worktree add --detach .../primordia-head53 082cd51` -> pre-fix worktree
- `python capture_carn_sort.py <worktree> 9010 .../cycle53-carn-sort-before-2026-11-08.png .../cycle45-hunters.json capture` -> alive fallback, species 1 first
- `python capture_carn_sort.py <main> 9011 .../cycle53-carn-sort-after-2026-11-08.png ... capture` -> diet active, species 4 first
- `python capture_carn_sort.py <main> 9012 .../cycle53-carn-sort-played-2026-11-08.png ... play` -> diet +100 to tick 600, species 4 first, zero errors
- `git worktree remove .../primordia-head53` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 54 - 2026-11-08 - New worlds offer scale presets

**Area**: Levels / world starts.

**Defect**: The New world dialog exposed only raw seed, founder, width and height inputs. A
player had to know the simulation's scale trade-offs to choose a pond-sized versus standard or
frontier world.

**Fix**: Add named `small pond` (20 founders, 16x10), `standard` (60, 36x18) and `frontier`
(100, 60x30) buttons with data attributes; a delegated click handler fills the existing
founder/width/height inputs and leaves the seed untouched. Add compact preset styling. The
server, request contract and save format are unchanged. ADR-073.

**Evidence (same seed-7 tick-500 save, viewport 1440x900, New world dialog)**:
- `cycle54-presets-before-2026-11-08.png` - no preset row; fields 60/36/18.
- `cycle54-presets-after-2026-11-08.png` - `small pond`, `standard` and `frontier` controls;
  fields still 60/36/18.

**Played run**: Playwright/Edge opened the dialog and selected each preset: small pond filled
20/16/10, standard 60/36/18, frontier 100/60/30. Starting frontier produced
`seed 7 · 100 founders · 60x30` at tick 0; zero console errors. Screenshot:
`assets/screenshots/cycle54-presets-played-2026-11-08.png`.

**Tests**: `test_the_new_world_dialog_offers_world_presets` fails on HEAD and passes after.
Suite 282 -> 283, all pass.

**Gates**: `python -m unittest discover` -> 283 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.NewWorldNoticeTests.test_the_new_world_dialog_offers_world_presets -v` -> FAIL on HEAD, OK after
- `python -m unittest discover` -> `Ran 283 tests ... OK`
- `git worktree add --detach .../primordia-head54 b6ab409` -> pre-fix worktree
- `python capture_presets.py <worktree> 9020 .../cycle54-presets-before-2026-11-08.png .../cycle44-world.json capture` -> no presets
- `python capture_presets.py <main> 9021 .../cycle54-presets-after-2026-11-08.png ... capture` -> three presets
- `python capture_presets.py <main> 9022 .../cycle54-presets-played-2026-11-08.png ... play` -> 20/16/10, 60/36/18, 100/60/30; frontier header, zero errors
- `git worktree remove .../primordia-head54` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 55 - 2026-11-08 - The last-shock line names its tick

**Area**: UI readability / intervention timing.

**Defect**: The persistent last-shock line named the action and detail, but not when it happened.
After 100 steps, an ice age fired at tick 500 still looked current.

**Fix**: Store the current engine tick in the session `last_shock` and append ` at tick T` in
`_last_shock_line` when a tick is present. Direct fixtures without a tick keep the old text; map
outlines, payload, save format and toast behavior are unchanged. ADR-074.

**Evidence (same seed-7 ice-age save, viewport 1440x900, map panel)**:
- `cycle55-shock-tick-before-2026-11-08.png` - `last shock: ice age (share 0.5)`.
- `cycle55-shock-tick-after-2026-11-08.png` - `... at tick 500`; still 0 shock tiles.

**Played run**: Playwright/Edge fired the ice age, stepped `+100` to tick 600, then culled. The
line stayed `last shock: ice age (share 0.5) at tick 500` through the step and changed to
`last shock: cull (share 0.25) at tick 600`; zero console errors. Screenshot:
`assets/screenshots/cycle55-shock-tick-played-2026-11-08.png`.

**Tests**: `test_the_last_shock_line_names_the_tick` and the server ice-age assertion fail on
HEAD and pass after. Suite 283 -> 284, all pass.

**Gates**: `python -m unittest discover` -> 284 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest <tick-line/ice-age tests> -v` -> failures on HEAD, OK after
- `python -m unittest discover` -> `Ran 284 tests ... OK`
- `git worktree add --detach .../primordia-head55 7e6ddfc` -> pre-fix worktree
- `python capture_shock_status.py <worktree> 9030 .../cycle55-shock-tick-before-2026-11-08.png .../cycle44-world.json capture` -> line without tick
- `python capture_shock_status.py <main> 9031 .../cycle55-shock-tick-after-2026-11-08.png ... capture` -> line at tick 500
- `python capture_shock_status.py <main> 9032 .../cycle55-shock-tick-played-2026-11-08.png ... play` -> tick 500 then cull tick 600, zero errors
- `git worktree remove .../primordia-head55` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 56 - 2026-11-08 - The Open save notice names the loaded kills

**Area**: Progression and saves / load identity.

**Defect**: The save toast and saved JSON named kills, but the Open save notice named only
seed, founders, size, tick, creatures and lineages. Reopening a combat save lost that identity
confirmation.

**Fix**: Insert `{fresh.kills} kills` into the `save opened:` notice between tick and creatures.
Save validation, schema, filename and existing notice fragments are unchanged. ADR-075.

**Evidence (same seed-7 tick-700 save with 89 kills, viewport 1440x900, load notice)**:
- `cycle56-load-kills-before-2026-11-08.png` - `save opened: seed 7, 60 founders, 36x18, tick 700, 60 creatures, 4 lineages`.
- `cycle56-load-kills-after-2026-11-08.png` - same notice with `89 kills` before creatures.

**Played run**: Playwright/Edge opened the saved file through the real **Open save** file input.
The page resumed at tick 700, showed `seed 7 · 60 founders · 36x18` and the notice with
`89 kills`; zero console errors. Screenshot:
`assets/screenshots/cycle56-load-kills-played-2026-11-08.png`.

**Tests**: `test_the_load_notice_names_the_kills` fails on HEAD and passes after. Suite
284 -> 285, all pass.

**Gates**: `python -m unittest discover` -> 285 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.OpenSaveTests.test_the_load_notice_names_the_kills -v` -> FAIL on HEAD, OK after
- `python -m unittest discover` -> `Ran 285 tests ... OK`
- `git worktree add --detach .../primordia-head56 ee76e2f` -> pre-fix worktree
- `python capture_load_notice.py <worktree> 9040 .../cycle56-load-kills-before-2026-11-08.png .../cycle44-world.json .../cycle48-kills.json capture` -> notice without kills
- `python capture_load_notice.py <main> 9041 .../cycle56-load-kills-after-2026-11-08.png ... capture` -> notice with 89 kills
- `python capture_load_notice.py <main> 9042 .../cycle56-load-kills-played-2026-11-08.png ... play` -> real upload, tick 700, 89 kills, zero errors
- `git worktree remove .../primordia-head56` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 57 - 2026-11-08 - Ice ages frost the map until the next shock

**Area**: Graphics and effects / shock feedback.

**Defect**: Ice age was named in the timestamped last-shock line, but the map itself had no
persistent frost cue; only the food shading darkened, and the map panel looked the same as after
any other non-spatial shock.

**Fix**: Add `data-shock` to the map panel from the existing session `last_shock` and a
frost-blue ring/shadow on the map for `ice_age`. Any next shock changes the attribute, so the
ring clears naturally. No payload, engine or save change. ADR-076.

**Evidence (same seed-7 ice-age state, viewport 1440x900, map panel)**:
- `cycle57-ice-frost-before-2026-11-08.png` - no `data-shock`, no frost shadow.
- `cycle57-ice-frost-after-2026-11-08.png` - `data-shock="ice_age"` and the blue frost shadow.

**Played run**: Playwright/Edge fired ice age, stepped `+100`, and the frost remained through
the step; cull at tick 600 changed the state to `cull` and cleared the shadow (zero errors).
Screenshots: `assets/screenshots/cycle57-ice-frost-played-2026-11-08.png` and
`assets/screenshots/cycle57-ice-frost-played-2026-11-08-cleared.png`.

**Tests**: `test_an_ice_age_frosts_the_map` fails on HEAD and passes after. Suite 285 -> 286,
all pass.

**Gates**: `python -m unittest discover` -> 286 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_an_ice_age_frosts_the_map -v` -> FAIL on HEAD, OK after
- `python -m unittest discover` -> `Ran 286 tests ... OK`
- `git worktree add --detach .../primordia-head57 9097342` -> pre-fix worktree
- `python capture_frost.py <worktree> 9050 .../cycle57-ice-frost-before-2026-11-08.png .../cycle44-world.json capture` -> no data-shock/shadow
- `python capture_frost.py <main> 9051 .../cycle57-ice-frost-after-2026-11-08.png ... capture` -> ice_age data-shock + frost shadow
- `python capture_frost.py <main> 9052 .../cycle57-ice-frost-played-2026-11-08.png ... play` -> frost through +100, cleared by cull, zero errors
- `git worktree remove .../primordia-head57` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 58 - 2026-11-08 - Kills are attributed to the hunter lineage

**Area**: Combat feel / lineage attribution.

**Defect**: Global kills and the last-kill ring showed that hunting worked, but the species table
named each lineage's H/C split without a kill count. A player could identify a hunter lineage but
not which lineage actually made the kills.

**Fix**: Add `Engine.kill_counts`, keyed by the hunter's species and incremented only on a kill.
Include it in the snapshot hash and save (old saves default to an empty mapping), validate
species keys/counts on load, expose the value on each species payload row, and add a `kills`
table column after diet. The table does not sort by kills; `SAVE_VERSION` and requests are
unchanged. ADR-077.

**Evidence (same seed-7 tick-700 predator save, viewport 1440x900, species panel)**:
- `cycle58-species-kills-before-2026-11-08.png` - no kills column.
- `cycle58-species-kills-after-2026-11-08.png` - `KILLS` column with species 4 at 89.

**Played run**: Playwright/Edge introduced predators and stepped `+100` to tick 600. The species
table showed species 4 at 43 kills; zero console errors. Screenshot:
`assets/screenshots/cycle58-species-kills-played-2026-11-08.png`.

**Tests**: New payload/table, save round-trip and old-save-empty tests; the staged predator test
now checks the per-species increment. Suite 286 -> 289, all pass.

**Gates**: `python -m unittest discover` -> 289 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest <four lineage-kill tests> -v` -> 4 errors on HEAD, OK after
- `python -m unittest discover` -> `Ran 289 tests ... OK`
- `python - (predator fixture)` -> tick 700, population 60, kill_counts {4: 89}
- `git worktree add --detach .../primordia-head58 837ff91` -> pre-fix worktree
- `python capture_species_kills.py <worktree> 9060 .../cycle58-species-kills-before-2026-11-08.png .../cycle58-species-kills.json capture` -> no kills column
- `python capture_species_kills.py <main> 9061 .../cycle58-species-kills-after-2026-11-08.png ... capture` -> kills column, species 4 89
- `python capture_species_kills.py <main> 9062 .../cycle58-species-kills-played-2026-11-08.png .../cycle44-world.json play` -> predator +100, species 4 43 kills, zero errors
- `git worktree remove .../primordia-head58` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 59 - 2026-11-08 - The chosen world preset stays visibly pressed

**Area**: UI readability / New world preset feedback.

**Defect**: The New world presets filled founders/width/height but none looked selected. After a
click the fields could be a preset or a manual edit, and the dialog gave no visual answer.

**Fix**: Give each preset `aria-pressed="false"`; a click sets exactly that preset to `true` and
fills the fields; any input on the start form clears all three; the active button gets the green
action style. No server, payload, save or request change. ADR-078.

**Evidence (same seed-7 tick-500 save, viewport 1440x900, New world dialog after selecting
`standard`)**: 
- `cycle59-preset-active-before-2026-11-08.png` - `standard` unmarked, all `aria-pressed:null`.
- `cycle59-preset-active-after-2026-11-08.png` - `standard` green, `standard:true`, fields 60/36/18.

**Played run**: Playwright/Edge opened the dialog and selected small pond (20/16/10), standard
(60/36/18) and frontier (100/60/30); each click left exactly its own `aria-pressed:true`, then
the frontier world started at `seed 7 - 100 founders - 60x30` with zero console errors.
Screenshot: `assets/screenshots/cycle59-preset-active-played-2026-11-08.png`.

**Tests**: New markup/JS test; suite 289 -> 290, all pass.

**Gates**: `python -m unittest discover` -> 290 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.NewWorldNoticeTests.test_the_world_presets_show_the_active_choice -v` -> fails on HEAD (no aria-pressed), OK after
- `python -m unittest discover` -> `Ran 290 tests ... OK`
- `git worktree add --detach .../primordia-head59 2559838` -> pre-fix worktree
- `python capture_presets.py <worktree> 9073 .../cycle59-preset-active-before-2026-11-08.png .../cycle44-world.json capture` -> after clicking standard, `aria-pressed:null`, no green
- `python capture_presets.py <main> 9074 .../cycle59-preset-active-after-2026-11-08.png ... capture` -> `standard:true`, green, fields 60/36/18
- `python capture_presets.py <main> 9072 .../cycle59-preset-active-played-2026-11-08.png .../cycle44-world.json play` -> small pond, standard, frontier each pressed in turn; frontier started, zero errors
- `git worktree remove .../primordia-head59` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 60 - 2026-11-08 - The opt-in sound preference survives navigation

**Area**: Audio cues / opt-in preferences.

**Defect**: The sound toggle was hard-coded to `false` on every load and `app.js` had no storage
API. Enabling sound survived only the current document; any reload - including the navigation
after New world or Open save - showed `Sound off` again and the next Play emitted no cue.

**Fix**: Persist the preference in `localStorage` under `primordia-sound`, read it during startup,
write it on every toggle, and keep both calls in `try/catch` so blocked storage falls back to the
off default. No server, payload, save or request change. ADR-079.

**Evidence (same seed-7 tick-500 save, viewport 1440x900, topbar after enabling sound and
reloading)**:
- `cycle60-sound-persist-before-2026-11-08.png` - `Sound off`, `aria-pressed:false`, stored null.
- `cycle60-sound-persist-after-2026-11-08.png` - `Sound on`, `aria-pressed:true`, stored `on`.

**Played run**: Playwright/Edge enabled sound, reloaded, confirmed `Sound on` persisted, then
clicked Play. Instrumented `AudioContext.createOscillator` counted 2 oscillators from the play
cue (before the fix: 0 after the same reload), with zero console errors. Screenshot:
`assets/screenshots/cycle60-sound-persist-played-2026-11-08.png`.

**Tests**: New storage/initialization source test; suite 290 -> 291, all pass.

**Gates**: `python -m unittest discover` -> 291 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.AudioCueTests.test_the_sound_preference_survives_a_reload -v` -> FAIL on HEAD (`primordia-sound` missing), OK after
- `python -m unittest discover` -> `Ran 291 tests ... OK`
- `python capture_sound.py <main> 9080 .../cycle60-sound-persist-before-2026-11-08.png .../cycle44-world.json before` -> after enabling and reloading: Sound off, stored null, Play 0 oscillators
- `python capture_sound.py <main> 9081 .../cycle60-sound-persist-after-2026-11-08.png .../cycle44-world.json after` -> after enabling and reloading: Sound on, stored on, Play 2 oscillators
- `python capture_sound.py <main> 9082 .../cycle60-sound-persist-played-2026-11-08.png .../cycle44-world.json play` -> persisted on, Play 2 oscillators, zero console errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 61 - 2026-11-08 - Tile inspection names the temperature

**Area**: UI readability / map inspection.

**Defect**: The map title reported food or water, the creature stack, the last kill and the last
meteor/bloom, but never `world.temperature`. That field drives the per-tick temperature-mismatch
upkeep against `thermophily`, so a player inspecting a tile could not see the environmental cost
the creatures were paying. The legend promised only "stock and species mix".

**Fix**: Append `· temp {temperature:.2f}` to every land and water tile title and name
temperature in the legend hint. The title already feeds the hover/keyboard status line, so no JS,
payload, save or request change. ADR-080.

**Evidence (same seed-7 tick-500 save, viewport 1440x900, map panel after focusing and arrowing
to tile (5, 0))**:
- `cycle61-temperature-before-2026-11-08.png` - status `inspecting tile (5, 0) food 6.48`; no temp.
- `cycle61-temperature-after-2026-11-08.png` - status `food 6.48 · temp 0.29`; legend names temperature.

**Played run**: Playwright/Edge inspected (5, 0) at tick 500 (`food 6.48 · temp 0.29`), clicked
`+100`, and re-inspected at tick 600: `(10, 0) water · temp 0.36`, with zero console errors.
Screenshot: `assets/screenshots/cycle61-temperature-played-2026-11-08.png`.

**Tests**: New land/water temperature and legend test; suite 291 -> 292, all pass.

**Gates**: `python -m unittest discover` -> 292 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.MapTemperatureTests -v` -> FAIL on HEAD (`temp 0.42` absent), OK after
- `python -m unittest discover` -> `Ran 292 tests ... OK`
- `python -m unittest tests.test_web.MapTemperatureTests tests.test_web.MapLegendTests -v` -> MapTemperatureTests OK; `MapLegendTests` is not a class (invocation typo)
- `python -m unittest tests.test_web.DashboardTests.test_the_map_carries_a_legend tests.test_web.DashboardTests.test_the_map_legend_mentions_keyboard_focus tests.test_web.MapTemperatureTests -v` -> 3 tests OK
- `python capture_temperature.py <main> 9090 .../cycle61-temperature-before-2026-11-08.png .../cycle44-world.json before` -> `food 6.48`, no temp
- `python capture_temperature.py <main> 9091 .../cycle61-temperature-after-2026-11-08.png .../cycle44-world.json after` -> `food 6.48 · temp 0.29`
- `python capture_temperature.py <main> 9092 .../cycle61-temperature-played-2026-11-08.png .../cycle44-world.json play` -> tick 600, water `temp 0.36`, zero console errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 62 - 2026-11-08 - Web saves keep the last intervention

**Area**: Progression and saves.

**Defect**: A web save carried the sampled trend history but not the session's last shock.
`/load` explicitly set `last_shock` to `None`, so saving after an ice age and reopening the file
removed both the `last shock: ice age ...` line and the `data-shock="ice_age"` frost ring, even
though the trend history survived.

**Fix**: Write the optional web-only `last_shock` beside `history`; restore it through
`_last_shock_from_save`, which accepts only known actions, a string detail, an optional
non-negative integer tick, and in-bounds integer x/y/radius for meteor/bloom. Invalid or absent
metadata becomes `None`; old saves, CLI saves and older builds are unaffected. `SAVE_VERSION`
and the engine save schema do not change. ADR-081.

**Evidence (same fixed-built ice-age save, seed 7, tick 500, viewport 1440x900, map panel after
Open save)**:
- `cycle62-saved-shock-before-2026-11-08.png` - pre-fix build: `shock:null`, no line, no frost.
- `cycle62-saved-shock-after-2026-11-08.png` - fixed build: `shock:ice_age`, blue frost ring,
  `last shock: ice age (share 0.5) at tick 500`.

**Played run**: Playwright/Edge fired ice age, downloaded the save, reopened it through Open
save, confirmed the line/frost, then clicked `+100` to tick 600; the line and frost remained,
zero console errors. Screenshot:
`assets/screenshots/cycle62-saved-shock-played-2026-11-08.png`.

**Tests**: New round-trip, clean-default and malformed-metadata tests; suite 292 -> 295, all pass.

**Gates**: `python -m unittest discover` -> 295 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.SavedShockTests -v` -> ImportError on HEAD (`_last_shock_from_save` missing), 3 OK after
- `python -m unittest discover` -> `Ran 295 tests ... OK`
- `python capture_saved_shock.py <main> 9100 .../cycle62-saved-shock-before-2026-11-08.png .../cycle62-ice-age-save.json repro` -> after save/reopen: `shock:null`, no line
- `python capture_saved_shock.py <main> 9104 .../cycle62-saved-shock-after-2026-11-08.png .../cycle62-ice-age-save.json generate` -> fixed save written with `last_shock`
- `git worktree add --detach .../primordia-head62 3ba417c` -> pre-fix worktree
- `python capture_saved_shock.py <worktree> 9101 .../cycle62-saved-shock-before-2026-11-08.png .../cycle62-ice-age-save.json load` -> same save: `shock:null`
- `python capture_saved_shock.py <main> 9102 .../cycle62-saved-shock-after-2026-11-08.png .../cycle62-ice-age-save.json load` -> same save: `shock:ice_age`, line present
- `python capture_saved_shock.py <main> 9103 .../cycle62-saved-shock-played-2026-11-08.png .../cycle62-ice-age-play-save.json play` -> reopened, `+100` tick 600, line/frost intact, zero errors
- `git worktree remove .../primordia-head62` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 63 - 2026-11-08 - A radiation burst rings the map

**Area**: Graphics and effects / shock legibility.

**Defect**: The map panel carried `data-shock="radiation_burst"` and the last-shock line named
the burst, but only ice age had a map treatment (frost blue) and meteor/bloom had tile outlines.
A radiation burst left the map visually unchanged, even though the last shock now survives a
save/reopen.

**Fix**: Add a purple ring on `.map-panel[data-shock="radiation_burst"] .map` in both the inline
style block and `app.css`, matching the ice-age pattern. The next shock replaces `data-shock`, so
the ring clears naturally. No JS, server, payload or save change. ADR-082.

**Evidence (same radiation save, seed 7, tick 500, viewport 1440x900, map panel after Open
save)**:
- `cycle63-radiation-before-2026-11-08.png` - `shock:radiation_burst`, line present, `shadow:none`.
- `cycle63-radiation-after-2026-11-08.png` - purple ring and `shadow:rgb(183, 148, 244) ...`.

**Played run**: Playwright/Edge fired a radiation burst, downloaded and reopened the save, then
clicked `+100` to tick 600; the ring and line remained. A cull then changed `data-shock` to
`cull` and cleared the ring (`shadow:none`). Zero console errors. Screenshot:
`assets/screenshots/cycle63-radiation-played-2026-11-08.png`.

**Tests**: New radiation-ring attribute/CSS test; suite 295 -> 296, all pass.

**Gates**: `python -m unittest discover` -> 296 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_a_radiation_burst_rings_the_map -v` -> FAIL on HEAD (no radiation rule), OK after
- `python -m unittest discover` -> `Ran 296 tests ... OK`
- `python -m unittest tests.test_web.DashboardTests.test_a_radiation_burst_rings_the_map tests.test_web.DashboardTests.test_an_ice_age_frosts_the_map -v` -> 2 tests OK
- `python capture_radiation.py <main> 9204 ... generate` -> radiation save with `last_shock`, `shadow:none` before the fix
- `python capture_radiation.py <main> 9200 .../cycle63-radiation-before-2026-11-08.png ... load` -> `shock:radiation_burst`, `shadow:none`
- `python capture_radiation.py <main> 9201 .../cycle63-radiation-after-2026-11-08.png ... load` -> same save, purple ring shadow
- `python capture_radiation.py <main> 9202 .../cycle63-radiation-played-2026-11-08.png .../cycle63-radiation-play-save.json play` -> +100 tick 600 ring intact; cull clears, zero errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 64 - 2026-11-08 - The species table ranks lineages by kills

**Area**: Combat feel / species-table kills ranking.

**Defect**: Cycle 58 added the `kills` column, but ADR-077 deliberately deferred sorting by it:
the header stayed a plain `<th>kills</th>`, `SORT_KEYS` had no `kills`, and `_sort_rows` fell
through to the live-count order. A player could see hunter kills but could not rank the hunter
lineages.

**Fix**: Add `kills` to `SORT_KEYS`, order it descending with the species id as the tie breaker,
and turn the header into a `/?sort=kills` link with a descending arrow and `aria-sort`. The
existing sort is carried into live fragments by `body.dataset.sort`, so a stepped world keeps
the ranking. No server, payload or save change. ADR-083.

**Evidence (same predator save, seed 7, tick 700, 89 kills, viewport 1440x900, species table)**:
- `cycle64-kills-sort-before-2026-11-08.png` - plain `KILLS` header, rows 1 (0), 4 (89).
- `cycle64-kills-sort-after-2026-11-08.png` - `KILLS ▼`, rows 4 (89), 1 (0).

**Played run**: Playwright/Edge loaded the predator save, clicked the KILLS link, then clicked
`+100` to tick 800; the table stayed sorted by kills with species 4 first at 109 kills. Zero
console errors. Screenshot: `assets/screenshots/cycle64-kills-sort-played-2026-11-08.png`.

**Tests**: New kills-sort/header test; the existing exact `<th>kills</th>` assertion now pins the
sortable header while retaining the kills-cell check. Suite 296 -> 297, all pass.

**Gates**: `python -m unittest discover` -> 297 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_species_table_sorts_by_kills -v` -> FAIL on HEAD (`[1,3,2] != [2,3,1]`), OK after
- `python -m unittest discover` -> one failure in the old `<th>kills</th>` assertion; updated it to the sortable header
- `python -m unittest discover` -> `Ran 297 tests ... OK`
- `python capture_kills_sort.py <main> 9300 .../cycle64-kills-sort-before-2026-11-08.png .../cycle58-species-kills.json before` -> plain KILLS, rows 1,4
- `python capture_kills_sort.py <main> 9301 .../cycle64-kills-sort-after-2026-11-08.png .../cycle58-species-kills.json after` -> KILLS active, rows 4,1
- `python capture_kills_sort.py <main> 9302 .../cycle64-kills-sort-played-2026-11-08.png .../cycle58-species-kills.json play` -> +100 tick 800, species 4 at 109 first, zero errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 65 - 2026-11-08 - New worlds choose their water share

**Area**: Levels / world creation.

**Defect**: `WorldConfig.water_ratio` defaults to 0.12, is validated within [0, 1] and is already
stored in every save, but the New world form exposed only seed, founders, width and height and
`_new_world` built `WorldConfig(width, height)`. Every level had the same water fraction, so a
player could not choose a dry or wet world.

**Fix**: Add a `water share` number input (0..1, `step="any"`, prefilled from the active world),
parse the optional `water` field with a 0.12 default, validate it as finite and within [0, 1]
through `_bounded_float`, and pass `water_ratio` to `WorldConfig`. Old forms and CLI runs keep
0.12; the save schema and `WorldConfig` are unchanged. ADR-084.

**Evidence (same seed-7 base save, viewport 1440x900, New world dialog)**:
- `cycle65-water-field-before-2026-11-08.png` - no water field.
- `cycle65-water-field-after-2026-11-08.png` - `water share 0.12`, valid (no red border).

**LOOK catch**: the first after capture showed `0,12` with a red invalid border because
`step="0.05"` rejected the 0.12 default. The step became `step="any"`, the form test pins it,
and the dialog was re-captured; the field is valid.

**Played run**: Playwright/Edge created a dry 16x10 world (`water 0`) and a wet 16x10 world
(`water 0.6`): 0 of 160 water tiles versus 110 of 160, zero console errors. Screenshots:
`assets/screenshots/cycle65-water-dry-played-2026-11-08.png` and
`cycle65-water-wet-played-2026-11-08.png`.

**Tests**: New form, dry-request and invalid-water tests; suite 297 -> 300, all pass.

**Gates**: `python -m unittest discover` -> 300 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.WorldWaterFormTests tests.test_web.NewWorldTests.test_new_world_sets_the_water_ratio tests.test_web.NewWorldTests.test_new_world_refuses_out_of_bounds_water -v` -> 3 failures on HEAD, 3 OK after
- `python -m unittest discover` -> `Ran 300 tests ... OK`
- `python capture_water_field.py <main> 9400 .../cycle65-water-field-before-2026-11-08.png .../cycle44-world.json before` -> no water field
- `python capture_water_field.py <main> 9401 .../cycle65-water-field-after-2026-11-08.png .../cycle44-world.json after` -> first capture showed the invalid 0.12 border
- `python capture_water_field.py <main> 9402 .../cycle65-water-dry-played-2026-11-08.png .../cycle44-world.json play .../cycle65-water-wet-played-2026-11-08.png` -> dry 0/160, wet 110/160 water tiles, zero errors
- `python capture_water_field.py <main> 9403 .../cycle65-water-field-after-2026-11-08.png .../cycle44-world.json after` -> valid `0,12` after `step="any"`
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 66 - 2026-11-08 - The meter reports active hunters

**Area**: Enemies/bosses / predator pressure.

**Defect**: `state_payload` already counted active hunters (13 on the seed-7 tick-700 predator
save) and the map rings each one, but the meter showed only population, species, lineages,
speciations, extinctions, kills and tick. Judging predator pressure required scanning the whole
map, and the existing hunter test checked only the payload, ring and legend.

**Fix**: Add a `data-stat="hunters"` card at the end of the meter, after tick, showing
`len(payload["hunters"])` with the label `hunters`. Ending the meter after tick preserves the
JavaScript `eventCounters` indexes 3/4. No server, payload or save change. ADR-085.

**Evidence (same predator save, seed 7, tick 700, viewport 1440x900, meter)**:
- `cycle66-hunters-meter-before-2026-11-08.png` - seven cards, no hunter count.
- `cycle66-hunters-meter-after-2026-11-08.png` - eight cards, `13 hunters`.

**Played run**: Playwright/Edge loaded the predator save, introduced 10 predators (hunters
13 -> 23), stepped `+100` to tick 800 (20 hunters, 129 kills), then culled (21 population,
14 hunters). Zero console errors. Screenshot:
`assets/screenshots/cycle66-hunters-meter-played-2026-11-08.png`.

**Tests**: New meter hunter-count test; suite 300 -> 301, all pass.

**Gates**: `python -m unittest discover` -> 301 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_meter_reports_active_hunters -v` -> FAIL on HEAD (`data-stat="hunters"` absent), OK after
- `python -m unittest discover` -> `Ran 301 tests ... OK`
- `python capture_hunters_meter.py <main> 9500 .../cycle66-hunters-meter-before-2026-11-08.png .../cycle58-species-kills.json before` -> seven cards, no hunters
- `python capture_hunters_meter.py <main> 9501 .../cycle66-hunters-meter-after-2026-11-08.png .../cycle58-species-kills.json after` -> 13 hunters
- `python capture_hunters_meter.py <main> 9502 .../cycle66-hunters-meter-played-2026-11-08.png .../cycle58-species-kills.json play` -> 13 -> 23 -> 20 -> 14, zero errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 67 - 2026-11-08 - Saves name the water share

**Area**: Progression and saves.

**Defect**: After the water-share level control, two worlds could differ only by water, but
`/save` named `primordia-seed7-f60-36x18-tick500.json` and the toast named only world/tick/kills.
Dry and wet 16x10 worlds at the same seed/founders/size/tick both downloaded as
`primordia-seed7-f20-16x10-tick0.json` with the same toast. The save content already carried
`water_ratio`, so this was a naming/confirmation defect, not data loss.

**Fix**: Add `w{water_percent:g}` to the save filename, expose `data-water` on `<body>`, and
append ` · water N%` to the save toast. The save content and `SAVE_VERSION` are unchanged. The
existing exact filename test now pins the water segment. ADR-086.

**Evidence (same seed-7 tick-500 base save, viewport 1440x900, save toast)**:
- `cycle67-save-toast-before-2026-11-08.png` - `save: ... at tick 500 · 0 kills`.
- `cycle67-save-toast-after-2026-11-08.png` - `... · water 12%`.

**Played run**: Playwright/Edge created a dry 16x10 world (`water 0`) and a wet one (`water 0.6`)
and downloaded each save: before both were `primordia-seed7-f20-16x10-tick0.json`; after they are
`primordia-seed7-f20-16x10-w0-tick0.json` and `primordia-seed7-f20-16x10-w60-tick0.json`, with
toasts ending `water 0%` and `water 60%`. Zero console errors.

**Tests**: New toast/body and filename tests; the existing exact filename assertion now includes
the `w12` segment. Suite 301 -> 303, all pass.

**Gates**: `python -m unittest discover` -> 303 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.SaveWaterTests tests.test_web.NewWorldTests.test_the_save_filename_names_the_water_share -v` -> 2 failures on HEAD, 2 OK after
- `python -m unittest discover` -> one old filename assertion failure; updated it to `w12`
- `python -m unittest discover` -> `Ran 303 tests ... OK`
- `python capture_save_water.py <main> 9600 .../cycle67-save-toast-before-2026-11-08.png .../cycle44-world.json toast` -> no water in toast
- `python capture_save_water.py <main> 9601 ... downloads` -> both names `primordia-seed7-f20-16x10-tick0.json`
- `python capture_save_water.py <main> 9602 .../cycle67-save-toast-after-2026-11-08.png .../cycle44-world.json toast` -> `water 12%`
- `python capture_save_water.py <main> 9603 ... downloads` -> `-w0-` and `-w60-`, toasts 0%/60%
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 68 - 2026-11-08 - The last-kill ring names the hunter lineage

**Area**: Combat feel / last-kill attribution.

**Defect**: The last successful kill left a red ring and a title with only the kill tick.
`Engine.last_kill` was a `(x, y, tick)` tuple even though `hunter.species` was known at the kill
site, so a player seeing the ring could not tell which lineage made the kill without checking
the kill counts.

**Fix**: Keep the 3-tuple `last_kill` for old-build compatibility and add an optional
`last_kill_species` beside it. The engine records the hunter species at the kill and includes it
in `snapshot_hash`; the save writes, reads and validates it against the registry; the payload
exposes it; the map title says `last kill by species N at tick T` when known, with the old
`last kill at tick T` fallback for old saves. No stored snapshot hash exists, so older builds
ignore the extra key. ADR-087.

**Evidence (same fixed-build save, seed 7, tick 800, last_kill `[24, 6, 798]`, species 4,
viewport 1440x900, map panel at the kill tile)**:
- `cycle68-last-kill-species-before-2026-11-08.png` - `last kill at tick 798`.
- `cycle68-last-kill-species-after-2026-11-08.png` - `last kill by species 4 at tick 798`.

**Played run**: Playwright/Edge loaded the predator save, stepped `+100` to tick 800, focused the
last-kill tile and read `last kill by species 4 at tick 798`; zero console errors. Screenshot:
`assets/screenshots/cycle68-last-kill-species-played-2026-11-08.png`.

**Tests**: 2 new tests (map species title, old-save species default); the hunt, map and save
round-trip tests now pin the species. Suite 303 -> 305, all pass.

**Gates**: `python -m unittest discover` -> 305 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_map_marks_the_last_kill tests.test_save -v` -> 3 errors on HEAD (missing field), OK after
- `python -m unittest discover` -> `Ran 305 tests ... OK`
- `python capture_last_kill_species.py <main> 9700 ... generate` -> tick 800, last_kill [24,6,798], species 4, save downloaded
- `git worktree add --detach .../primordia-head68 0fceca9` -> pre-fix worktree
- `python capture_last_kill_species.py <worktree> 9701 .../cycle68-last-kill-species-before-2026-11-08.png ... load` -> `last_kill_species:null`, old title
- `python capture_last_kill_species.py <main> 9702 .../cycle68-last-kill-species-after-2026-11-08.png ... load` -> species 4, new title
- `python capture_last_kill_species.py <main> 9703 .../cycle68-last-kill-species-played-2026-11-08.png ... play` -> tick 800, species 4, zero errors
- `git worktree remove .../primordia-head68` -> clean
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 69 - 2026-11-08 - The header names the active water share

**Area**: UI readability / active world identity.

**Defect**: The header `world-id` pill named the seed, founder count and grid size, but not the
water share. Since Cycle 65 water is a level parameter, so dry and wet worlds looked identical
in the header even though the body carried `data-water` and save names carried the share. The
header tests covered only seed, size and founders.

**Fix**: Add a separate `water-id` pill after the world-id showing `water P%`, sharing the
`.world-id` styling. Keeping it separate leaves the save toast's `.world-id` lookup on the first
pill, so the toast's own water suffix is not duplicated. No server, payload or save change.
ADR-088.

**Evidence (same seed-7 base save, viewport 1440x900, topbar)**:
- `cycle69-water-header-before-2026-11-08.png` - `seed 7 · 60 founders · 36x18`, no water pill.
- `cycle69-water-header-after-2026-11-08.png` - the same pill plus `water 12%`.

**Played run**: Playwright/Edge created a dry 16x10 world (`water 0`) and a wet one
(`water 0.6`): the header showed `water 0%` and `water 60%`, with zero console errors.
Screenshot: `assets/screenshots/cycle69-water-header-played-2026-11-08.png`.

**Tests**: New header water test; suite 305 -> 306, all pass.

**Gates**: `python -m unittest discover` -> 306 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_header_names_the_water_share -v` -> FAIL on HEAD (`water-id` absent), OK after
- `python -m unittest discover` -> `Ran 306 tests ... OK`
- `python capture_water_header.py <main> 9800 .../cycle69-water-header-before-2026-11-08.png .../cycle44-world.json before` -> no water pill
- `python capture_water_header.py <main> 9801 .../cycle69-water-header-after-2026-11-08.png .../cycle44-world.json after` -> `water 12%`
- `python capture_water_header.py <main> 9802 .../cycle69-water-header-played-2026-11-08.png .../cycle44-world.json play` -> dry 0%, wet 60%, zero errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 70 - 2026-11-08 - World presets choose the water share

**Area**: Levels / world presets.

**Defect**: The New world presets filled founders, width and height but not the water share.
After the water control, clicking "small pond" still left water at the active world's 12%, so
the preset did not actually make a pond; the titles omitted the share. The preset test covered
scale and `aria-pressed` only.

**Fix**: Add `data-water` to the presets (small pond 0.35, standard 0.12, frontier 0.08), name
the share in their titles, and set `form.elements.water.value` from the preset in the click
handler. Manual edits still clear the pressed state. No server, payload or save change. ADR-089.

**Evidence (same seed-7 base save, viewport 1440x900, New world dialog after clicking small
pond)**:
- `cycle70-preset-water-before-2026-11-08.png` - small pond pressed, water still `0,12`.
- `cycle70-preset-water-after-2026-11-08.png` - small pond pressed, water `0,35`.

**Played run**: Playwright/Edge selected small pond, standard and frontier in turn:
20/16/10/0.35, 60/36/18/0.12 and 100/60/30/0.08, with exactly one pressed each time and zero
console errors. Screenshot: `assets/screenshots/cycle70-preset-water-played-2026-11-08.png`.

**Tests**: New preset water test; suite 306 -> 307, all pass.

**Gates**: `python -m unittest discover` -> 307 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.WorldPresetWaterTests -v` -> FAIL on HEAD (`data-water="0.35"` absent), OK after
- `python -m unittest discover` -> `Ran 307 tests ... OK`
- `python capture_preset_water.py <main> 9900 .../cycle70-preset-water-before-2026-11-08.png .../cycle44-world.json before` -> small pond water 0.12
- `python capture_preset_water.py <main> 9901 .../cycle70-preset-water-after-2026-11-08.png .../cycle44-world.json after` -> small pond water 0.35
- `python capture_preset_water.py <main> 9902 .../cycle70-preset-water-played-2026-11-08.png .../cycle44-world.json play` -> 0.35/0.12/0.08, one pressed each, zero errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 71 - 2026-11-08 - The New world notice names the water share

**Area**: Levels / New world confirmation.

**Defect**: The `/new` notice said `new world: seed 7, 20 founders, 16x10` and the JSON response
had no water field. Creating a dry or wet level therefore produced the same confirmation, even
though the header pill and save names carried the share. The notice tests covered seed, founders
and size only.

**Fix**: Append `, water {water * 100:g}%` to the notice and add `"water": water` to the `/new`
JSON response. No save schema, request field or persistent state change. ADR-090.

**Evidence (same seed-7 base save, viewport 1440x900, notice after creating a dry 16x10
world)**:
- `cycle71-new-world-water-before-2026-11-08.png` - `new world: seed 7, 20 founders, 16x10`.
- `cycle71-new-world-water-after-2026-11-08.png` - `... , water 0%`.

**Played run**: Playwright/Edge created a dry (`water 0`) and a wet (`water 0.6`) 16x10 world;
the notices read `water 0%` and `water 60%`, with zero console errors. Screenshot:
`assets/screenshots/cycle71-new-world-water-played-2026-11-08.png`.

**Tests**: New notice/JSON water test; suite 307 -> 308, all pass.

**Gates**: `python -m unittest discover` -> 308 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.NewWorldTests.test_new_world_notice_names_the_water_share -v` -> ERROR on HEAD (`KeyError: water`), OK after
- `python -m unittest discover` -> `Ran 308 tests ... OK`
- `python capture_new_world_water.py <main> 10000 .../cycle71-new-world-water-before-2026-11-08.png .../cycle44-world.json before` -> dry notice no water
- `python capture_new_world_water.py <main> 10001 .../cycle71-new-world-water-after-2026-11-08.png .../cycle44-world.json after` -> `water 0%`
- `python capture_new_world_water.py <main> 10002 .../cycle71-new-world-water-played-2026-11-08.png .../cycle44-world.json play` -> 0%/60%, zero errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 72 - 2026-11-08 - The Open save notice names the water share

**Area**: Progression and saves / load confirmation.

**Defect**: The `/load` notice named the seed, founders, grid size, tick, kills, creatures and
lineages, but not the water share. Loading a dry or wet save therefore gave the same
confirmation even though the header pill and save names carried the share. The load tests did
not cover water.

**Fix**: Append `water {fresh.config.water_ratio * 100:g}%` to the load notice after the grid
size. No save schema, request field or persistent state change. ADR-091.

**Evidence (same dry 16x10 save, seed 7, viewport 1440x900, notice after Open save)**:
- `cycle72-load-notice-before-2026-11-08.png` - `save opened: ... 16x10, tick 0, ...`.
- `cycle72-load-notice-after-2026-11-08.png` - `... 16x10, water 0%, tick 0, ...`.

**Played run**: Playwright/Edge loaded the dry save (`water 0%`) and the wet save
(`water 60%`); zero console errors. The capture reloads the base page between the two file
inputs so the previous `notice=` URL cannot be mistaken for the new one. Screenshot:
`assets/screenshots/cycle72-load-notice-played-2026-11-08.png`.

**Tests**: New load-notice water test; suite 308 -> 309, all pass.

**Gates**: `python -m unittest discover` -> 309 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.NewWorldTests.test_the_load_notice_names_the_water_share -v` -> FAIL on HEAD (`water 12%` absent), OK after
- `python -m unittest discover` -> `Ran 309 tests ... OK`
- `python capture_load_notice_water.py <main> 10100 ... generate` -> dry/wet saves `-w0-`/`-w60-`
- `python capture_load_notice_water.py <main> 10101 .../cycle72-load-notice-before-2026-11-08.png .../cycle72-dry-save.json before` -> no water in notice
- `python capture_load_notice_water.py <main> 10102 .../cycle72-load-notice-after-2026-11-08.png .../cycle72-dry-save.json after` -> `water 0%`
- `python capture_load_notice_water.py <main> 10104 .../cycle72-load-notice-played-2026-11-08.png .../cycle72-dry-save.json play .../cycle72-wet-save.json` -> dry 0%, wet 60%, zero errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 73 - 2026-11-08 - The last-kill ring carries the hunter lineage hue

**Area**: Graphics and effects / last-kill ring.

**Defect/opportunity**: The last-kill ring was red and its title named the killer species, but
the ring itself did not use the `lineage_hue` that colours the map dots and species-table swatch.
A player had to read the title or table to connect the kill to a lineage.

**Fix**: When `last_kill_species` is known, add `kill-hue` and
`--kill-hue:{lineage_hue(species)}` to the kill tile and set its outline colour to that hue; the
red outline remains for saves without a species. The legend swatch becomes a multi-hue gradient
and reads `last kill (lineage hue)`. No server, payload or save change. ADR-092.

**LOOK iterations**: a 2px inner ring, a 3px inset plus glow, and a 6px corner badge were all
invisible at 16px tiles; the full outline hue plus the legend is the clear cue. The final
before/after pair is the same save (seed 7, tick 800, species 4, hue 188, viewport 1440x900).

**Evidence**:
- `cycle73-kill-hue-before-2026-11-08.png` - red ring, red `last kill` swatch.
- `cycle73-kill-hue-after-2026-11-08.png` - cyan hue ring, multi-hue `last kill (lineage hue)` swatch.

**Played run**: Playwright/Edge stepped `+100` to tick 800, focused the kill tile and read
`last kill by species 4 at tick 798`; the ring is cyan and there are zero console errors.
Screenshot: `assets/screenshots/cycle73-kill-hue-played-2026-11-08.png`.

**Tests**: 1 new test (309 -> 310); the old exact class assertion now accepts the hue class.

**Gates**: `python -m unittest discover` -> 310 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_last_kill_ring_carries_the_hunter_hue -v` -> FAIL on HEAD (no `kill-hue`), OK after
- `python -m unittest discover` -> one old class assertion failure; updated it, then `Ran 310 tests ... OK`
- `python capture_kill_hue.py <main> 10200/10203 ... load` -> pre-fix red ring
- `python capture_kill_hue.py <main> 10210 .../cycle73-kill-hue-after-2026-11-08.png ... load` -> cyan hue ring
- `python capture_kill_hue.py <main> 10211 .../cycle73-kill-hue-played-2026-11-08.png ... play` -> cyan ring, species 4, zero errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 74 - 2026-11-08 - Every shock has its own audio cue

**Area**: Audio cues / shock feedback.

**Defect**: All seven god-mode shocks called `cue("shock")`, the same `[196 sawtooth, 98]`
signature, even though the last-shock line named the action. The opt-in audio layer could not
distinguish a meteor from a cull, predators, an ice age or a radiation burst.

**Fix**: Add seven `shock_<action>` cues with distinct two-tone signatures; `fire(form)` derives
the action name from the `/god/<action>` path and calls
`cue(CUES["shock_" + name] ? "shock_" + name : "shock")`, keeping the generic fallback. No
server, payload or save change. ADR-093.

**Evidence (played run, sound on, oscillator frequencies)**:
- Before: meteor/bloom/cull/introduce/predators/ice age/radiation all start `[196, 98]`
  (predators and radiation add the speciation pair).
- After: meteor `[130.81, 98]`, bloom `[523.25, 659.25]`, cull `[329.63, 220]`, introduce
  `[440, 554.37]`, predators `[174.61, 130.81]`, ice age `[392, 293.66]`, radiation
  `[880, 1108.73]`; predators and radiation then add the speciation pair.
- Screenshots: `cycle74-shock-cues-before-2026-11-08.png` and
  `cycle74-shock-cues-after-2026-11-08.png` show `Sound on` and the `radiation burst` last-shock
  line; zero console errors.

**Tests**: New per-shock cue test; the old audio test now pins the dispatch. Suite 310 -> 311.

**Gates**: `python -m unittest discover` -> 311 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python capture_shock_audio.py <main> 10300 .../cycle74-shock-cues-before-2026-11-08.png .../cycle44-world.json before` -> all seven start [196, 98]
- `python -m unittest tests.test_web.AudioCueTests -v` -> 3 tests OK after the change
- `python -m unittest discover` -> `Ran 311 tests ... OK`
- `python capture_shock_audio.py <main> 10301 .../cycle74-shock-cues-after-2026-11-08.png .../cycle44-world.json after` -> distinct signatures, zero errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 75 - 2026-11-08 - The species table sorts by ancestor

**Area**: UI readability / species table.

**Defect**: The ancestor column was the only displayed species column without a sort link.
`SORT_KEYS` had no `ancestor`, and `_sort_rows` fell through to the live-count order, so a
player could not group lineages by parent.

**Fix**: Add `ancestor` to `SORT_KEYS`; sort ascending as `(ancestor or 0, id)` so the founder
(0/None) comes first and children group by parent; turn the header into a `/?sort=ancestor` link
with a `▲` arrow and `aria-sort`. No server, payload or save change. ADR-094.

**Evidence (same `cycle45-hunters` save, seed 7, tick 500, 4 living species, viewport
1440x900, table wrap scrolled to the ancestor column)**:
- `cycle75-ancestor-sort-before-2026-11-08.png` - plain `ANCESTOR`, alive order 1,4,3,2,
  ancestor values `-`,3,1,1.
- `cycle75-ancestor-sort-after-2026-11-08.png` - `ANCESTOR ▲`, ancestor order 1,2,3,4,
  ancestor values `-`,1,1,3.

**Played run**: Playwright/Edge clicked `ANCESTOR`, stepped `+100` to tick 600; the sort
persisted, species 2 died and the table read 1,3,4. Zero console errors. Screenshot:
`assets/screenshots/cycle75-ancestor-sort-played-2026-11-08.png`.

**Tests**: New ancestor sort/header test; suite 311 -> 312, all pass.

**Gates**: `python -m unittest discover` -> 312 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_species_table_sorts_by_ancestor -v` -> FAIL on HEAD (`[1,3,2,4] != [1,2,3,4]`), OK after
- `python -m unittest discover` -> `Ran 312 tests ... OK`
- `python capture_ancestor_sort.py <main> 10400/10403 .../cycle75-ancestor-sort-before-2026-11-08.png .../cycle45-hunters.json before` -> plain ANCESTOR, rows 1,4,3,2
- `python capture_ancestor_sort.py <main> 10404 .../cycle75-ancestor-sort-after-2026-11-08.png .../cycle45-hunters.json after` -> ANCESTOR active, rows 1,2,3,4
- `python capture_ancestor_sort.py <main> 10405 .../cycle75-ancestor-sort-played-2026-11-08.png .../cycle45-hunters.json play` -> +100 keeps the sort, rows 1,3,4, zero errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 76 - 2026-11-08 - The trend charts mark the last shock

**Area**: Graphics and effects / ecology trends.

**Defect**: The last-shock line named the intervention and tick, and the ecology charts showed
population, species and trait trends, but neither chart marked when the shock landed.
`build_population_svg` and `build_traits_svg` took only history, so a saved ice age could not be
related to the trend at tick 500.

**Fix**: Add an optional `shock` dict to both chart builders. When its tick falls inside the
history span, draw a dashed `#f6ad55` vertical line at the tick and label it with the action
(underscores to spaces), anchored end at the right edge. `_dashboard_fragment` passes
`last_shock`; no server, payload or save change. ADR-095.

**Evidence (same `cycle46-history` save with an ice age at tick 500, 500 history points, seed 7,
tick 500, viewport 1440x900, `.charts`)**:
- `cycle76-chart-shock-before-2026-11-08.png` - no marker.
- `cycle76-chart-shock-after-2026-11-08.png` - two `ice age` labels and dashed lines at tick 500.

**Played run**: Playwright/Edge loaded the save, stepped `+100` to tick 600; both charts keep the
`ice age` marker at tick 500 (now mid-chart), with zero console errors. Screenshot:
`assets/screenshots/cycle76-chart-shock-played-2026-11-08.png`.

**Tests**: New chart-marker test covering both charts and the no-shock case; suite 312 -> 313.

**Gates**: `python -m unittest discover` -> 313 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.TimeSeriesTests.test_the_trend_charts_mark_the_last_shock -v` -> ERROR on HEAD (builder takes one argument), OK after
- `python -m unittest discover` -> `Ran 313 tests ... OK`
- `python capture_chart_shock.py <main> 10413 ... generate` -> history 500, last_shock ice age at tick 500
- `python capture_chart_shock.py <main> 10414 .../cycle76-chart-shock-before-2026-11-08.png ... before` -> marker count 0
- `python capture_chart_shock.py <main> 10415 .../cycle76-chart-shock-after-2026-11-08.png ... after` -> marker count 2, `ice age`
- `python capture_chart_shock.py <main> 10416 .../cycle76-chart-shock-played-2026-11-08.png ... play` -> marker count 2 after +100, zero errors
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 77 - 2026-11-08 - The phone topbar stays compact

**Area**: UI readability / narrow-screen topbar.

**Defect**: At 390x844 the sticky topbar was 208px tall, a quarter of the viewport: the brand
subtitle wrapped, the world pill broke over three lines, and the controls occupied three rows.
The charts and phylogeny already had phone behavior, but the header did not.

**Fix**: In the `max-width: 620px` media block, hide `.brand .sub`, let the brand wrap its pills
as whole chips, keep the world/water pills on one line, and put the controls on one horizontally
scrollable row with non-shrinking children. No server, payload or save change. ADR-096.

**Evidence (same seed-7 base save, viewport 390x844)**:
- `cycle77-narrow-before-2026-11-08.png` - topbar 208px, controls on three rows.
- `cycle77-narrow-after-2026-11-08.png` - topbar 130px, controls on one 32px scrollable row,
  document width 390=390.

**LOOK catch**: the first compact attempt measured a 101px topbar but a 416px document width;
the brand `flex-wrap: wrap` fixed the overflow and raised the topbar to 130px. Re-captured and
verified 390=390. The played run scrolls the control row, turns sound on, plays and steps
(tick 505), with zero console errors. Screenshot:
`assets/screenshots/cycle77-narrow-played-2026-11-08.png`.

**Tests**: New compact-topbar CSS test; suite 313 -> 314, all pass.

**Gates**: `python -m unittest discover` -> 314 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_topbar_stays_compact_on_a_phone -v` -> FAIL on HEAD (no `.brand .sub` in the media block), OK after
- `python audit_narrow.py <main> 10500 .../cycle77-narrow-before-2026-11-08.png ... audit` -> topbar 208, controls 3 rows, 390 wide
- `python audit_narrow.py <main> 10501 .../cycle77-narrow-after-2026-11-08.png ... audit` -> topbar 101, document 416 wide (overflow); added brand wrap
- `python audit_narrow.py <main> 10503 .../cycle77-narrow-after-2026-11-08.png ... audit` -> topbar 130, document 390 wide
- `python audit_narrow.py <main> 10504 .../cycle77-narrow-played-2026-11-08.png ... play` -> sound on, play/step, zero errors
- `python -m unittest discover` -> `Ran 314 tests ... OK`
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 78 - 2026-11-08 - The species id column stays visible

**Area**: UI readability / species table.

**Defect**: The species table is wider than its panel and scrolls sideways inside `.table-wrap`.
At the ancestor end the id column scrolled out of view, so a row could not be matched to its
lineage dots or to the other columns without scrolling back.

**Fix**: Pin the first `th` and `td` at `left: 0` with `position: sticky`, the panel background
`#0e141b` and `z-index: 1`; give the pinned cell the same `#121b25` background on row hover. No
server, payload, sort-key or save change. ADR-097.

**Evidence (same `cycle45-hunters` save, seed 7, tick 500, 1440x900 viewport, `.table-wrap`
scrolled to its right edge)**:
- `cycle78-sticky-id-before-2026-11-08.png` - no id column at the ancestor end.
- `cycle78-sticky-id-after-2026-11-08.png` - the id column stays pinned while the ancestor
  column is visible.

**Played run**: Playwright/Edge clicked the ancestor sort and `+100`; at tick 600 the pinned
column stays over rows 1, 3 and 4 (species 2 died), the ancestor order is active, and the run
reports zero console errors. Screenshot:
`assets/screenshots/cycle78-sticky-id-played-2026-11-08.png`.

**Tests**: New sticky-ID test pins the first-child selectors, `position: sticky` and `left: 0`;
suite 314 -> 315.

**Gates**: `python -m unittest discover` -> 315 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_species_id_column_stays_visible_when_scrolled -v` -> FAIL on HEAD (no `.table-wrap th:first-child`), OK after
- `python capture_ancestor_sort.py <main> <port> .../cycle78-sticky-id-before-2026-11-08.png .../cycle45-hunters.json before` -> table scrolled to the ancestor end, no id visible
- `python capture_ancestor_sort.py <main> <port> .../cycle78-sticky-id-after-2026-11-08.png .../cycle45-hunters.json after` -> ancestor sort, id pinned, rows 1,4,3,2
- `python capture_ancestor_sort.py <main> <port> .../cycle78-sticky-id-played-2026-11-08.png .../cycle45-hunters.json play` -> tick 600, rows 1,3,4, zero console errors
- `python -m unittest discover` -> `Ran 315 tests ... OK`
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 79 - 2026-11-08 - The observatory honors reduced-motion preferences

**Area**: Accessibility / motion preferences.

**Defect**: Under `prefers-reduced-motion: reduce`, the playing status dot still ran an infinite
1.2s pulse and the buttons and toast kept 0.16s transitions. In an emulated reduced-motion run
the dot reported `animationName: pulse`, the toast `transitionDuration: 0.16s, 0.16s`, and two
status frames 600ms apart had different hashes.

**Fix**: Append a `@media (prefers-reduced-motion: reduce)` block to `app.css`: `transition:
none` on buttons, `.button` links and the toast, and `animation: none` on the playing status dot.
Markup, payload, controls and saves are unchanged. ADR-098.

**Evidence (same `cycle45-hunters` save, seed 7, 1440x900 viewport, Playwright/Edge with
`reduced_motion=reduce`)**:
- `cycle79-motion-before-2026-11-08.png` - `pulse`, `0.16s` toast transition, frames differ.
- `cycle79-motion-after-2026-11-08.png` - `animationName: none`, `transitionDuration: 0s`, two
  600ms frames byte-identical.
- A normal-motion control run still reports `pulse`, `0.16s` and differing frames, so the block
  stays scoped to the preference.

**Played run**: Playwright/Edge with reduced motion clicked **Play**; the same save advanced from
tick 512 to 516 with zero console errors. Screenshot:
`assets/screenshots/cycle79-motion-played-2026-11-08.png`.

**Tests**: New reduced-motion CSS test; suite 315 -> 316.

**Gates**: `python -m unittest discover` -> 316 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_observatory_honors_reduced_motion -v` -> ERROR on HEAD (no media block), OK after
- `python audit_reduced_motion.py <main> 10540 .../cycle79-motion-before-2026-11-08.png .../cycle45-hunters.json before` -> pulse, 0.16s, frames_differ true
- `python audit_reduced_motion.py <main> 10541 .../cycle79-motion-after-2026-11-08.png .../cycle45-hunters.json after` -> none, 0s, frames_differ false
- `python audit_reduced_motion.py <main> 10542 .../cycle79-motion-played-2026-11-08.png .../cycle45-hunters.json play` -> tick 512 -> 516, zero errors
- `python audit_reduced_motion.py <main> 10543 .../cycle79-motion-normal.png .../cycle45-hunters.json play no-preference` -> pulse, 0.16s, frames_differ true
- `python -m unittest discover` -> `Ran 316 tests ... OK`
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 80 - 2026-11-08 - A lethal shock records its extinctions immediately

**Area**: Simulation state / fossil record and shock feedback.

**Defect**: A 100% cull on the seed-7 save left population 0 and species alive 0, but the
extinctions meter stayed 0 and the fossil record kept only the three older speciations until
the next step. The cull showed a second edge: species 4 had been introduced at tick 500 and
had no fossil trace yet, so a post-shock census alone counted only 3 of the 4 wiped lineages.

**Fix**: Add `shocks._census`, a `fossil.census(species_counts(...), engine.tick)` call, and
run it before and after the three lethal shocks - meteor, cull and ice age. The pre-strike
census gives every living lineage a trace; the post-strike census records the wiped lineages
at the shock's own tick. Non-lethal shocks and the step loop are unchanged. ADR-099.

**Evidence (same `cycle45-hunters` save, seed 7, tick 500, 1440x900 viewport, cull share 1)**:
- `cycle80-extinction-before-2026-11-08.png` - population 0 and the dead-world notice, but
  extinctions 0 and only the 3 older speciation events.
- `cycle80-extinction-after-2026-11-08.png` - extinctions 4 and 7 events: the 3 speciations
  plus 4 extinctions, all at tick 500.

**LOOK catch**: censusing only after the strike reported 3 extinctions because species 4 had no
trace. The pre-strike census gives it a trace; the final run reports all four with no duplicate
on the following step.

**Played run**: Playwright/Edge fired the 100% cull, then `+100` to tick 600; extinctions stay
at 4 and the event list at 7, with zero console errors. Screenshot:
`assets/screenshots/cycle80-extinction-played-2026-11-08.png`.

**Tests**: New tests for cull, for meteor and ice age, and for a lineage introduced since the
last census; suite 316 -> 319.

**Gates**: `python -m unittest discover` -> 319 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_a_lethal_cull_records_its_extinctions_immediately tests.test_web.DashboardTests.test_meteor_and_ice_age_record_their_extinctions_immediately -v` -> FAIL on HEAD (`0 != 1` for cull, meteor and ice age), OK after
- `python -m unittest tests.test_web.DashboardTests.test_a_lethal_shock_records_a_lineage_new_since_the_census -v` -> FAIL on HEAD (`1 != 2`), OK after
- `python audit_shock_extinction.py <main> 10550 .../cycle80-extinction-before-2026-11-08.png .../cycle45-hunters.json before` -> extinctions 0, events 3
- `python audit_shock_extinction.py <main> 10552 .../cycle80-extinction-after-2026-11-08.png .../cycle45-hunters.json after` -> extinctions 4, events 7
- `python audit_shock_extinction.py <main> 10553 .../cycle80-extinction-played-2026-11-08.png .../cycle45-hunters.json play` -> tick 600, extinctions 4, events 7, zero errors
- `python -m unittest discover` -> `Ran 319 tests ... OK`
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 81 - 2026-11-08 - The map keeps keyboard focus through live steps

**Area**: Accessibility / keyboard map inspection.

**Defect**: Every live update replaced `#live`'s inner HTML, so the focused map node was
destroyed and focus fell to the body after the first pulse. After playing and pausing at tick
512, the next ArrowRight hit the global step shortcut: the tick moved to 513 while the
inspection ring stayed on tile 37. The map could not be inspected with the arrow keys while
the world advanced, despite the dashboard's promise.

**Fix**: In `app.js`, capture whether the map was `document.activeElement` before the fragment
swap, then refocus the new map after `applyMapSelection()` with `focus({ preventScroll: true })`.
Only the map is restored; markup, payload and saves are unchanged. ADR-100.

**Evidence (same `cycle45-hunters` save, seed 7, 1440x900 viewport, map focused, Space to play,
Space to pause, then ArrowRight)**:
- `cycle81-map-arrows-before-2026-11-08.png` - focus lost, paused at tick 512, ArrowRight
  steps to tick 513 and the ring stays on tile 37; no map focus outline.
- `cycle81-map-arrows-after-2026-11-08.png` - focus kept, paused at tick 512, ArrowRight moves
  the ring to tile 38 and the tick stays 512; the map focus outline is visible.

**Played run**: The same save played from tick 500 to 508 with the map focused; the focus ring
stays and the inspection line updates with the creatures, with zero console errors. Screenshot:
`assets/screenshots/cycle81-map-arrows-played-2026-11-08.png`.

**Tests**: New focus-preservation test; suite 319 -> 320.

**Gates**: `python -m unittest discover` -> 320 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_map_keeps_focus_across_live_steps -v` -> FAIL on HEAD (`mapWasFocused` missing), OK after
- `python audit_map_arrows.py <main> 10561 .../cycle81-map-arrows-before-2026-11-08.png .../cycle45-hunters.json before` -> played/paused focused false, tick 512; ArrowRight tick 513, selected 37
- `python audit_map_arrows.py <main> 10562 .../cycle81-map-arrows-after-2026-11-08.png .../cycle45-hunters.json after` -> played/paused focused true, tick 512; ArrowRight selected 38, tick 512
- `python audit_map_arrows.py <main> 10563 .../cycle81-map-arrows-final.png .../cycle45-hunters.json play .../cycle81-map-arrows-played-2026-11-08.png` -> tick 508, focused true, zero errors
- `python -m unittest discover` -> `Ran 320 tests ... OK`
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 82 - 2026-11-08 - Live steps keep panel scroll positions

**Area**: UI state / live fragment scroll preservation.

**Defect**: Every live update rebuilt the scroll containers inside `#live`, so a panned view
snapped back to its start. The species table scrolled to the ancestor end (`scrollLeft` 84 of
84) reset to 0 after `+100` and hid the ancestor column; the map panel, both chart pans and the
phylogeny pan had the same reset, which breaks the documented narrow-screen reading mode.

**Fix**: Add `SCROLL_AREAS` for `.map-panel`, `.table-wrap`, `.chart-scroll` and
`.tree-container`; `captureScroll()` records each node's `scrollLeft`/`scrollTop` before the
fragment swap and `restoreScroll()` reapplies them after it, before the map refocus. Markup,
payload and saves are unchanged. ADR-101.

**Evidence (same `cycle82-base` copy of the seed-7 save, 1440x900 viewport, table scrolled to
`scrollWidth`, then `+100`)**:
- `cycle82-table-scroll-before-2026-11-08.png` - tick 600, `scrollLeft` 0 of 77, ancestor
  column hidden.
- `cycle82-table-scroll-after-2026-11-08.png` - tick 600, `scrollLeft` 77 of 77, ancestor
  column visible; the browser clamps the old 84 to the shorter table's new maximum.

**Played run**: With the table at the ancestor end, Play advanced the save from tick 500 to
508 while `scrollLeft` stayed at 84 of 84 and the ancestor column stayed visible, with zero
console errors. Screenshot:
`assets/screenshots/cycle82-table-scroll-played-2026-11-08.png`.

**Tests**: New scroll-preservation test; suite 320 -> 321.

**Gates**: `python -m unittest discover` -> 321 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_live_steps_keep_panel_scroll_positions -v` -> FAIL on HEAD (no `.map-panel` in `app.js`), OK after
- `python audit_scroll_restore.py <main> 10570 .../cycle82-table-scroll-before-2026-11-08.png .../cycle82-base.json before` -> scrolled 84; after +100 scroll 0, ancestor hidden
- `python audit_scroll_restore.py <main> 10571 .../cycle82-table-scroll-after-2026-11-08.png .../cycle82-base.json after` -> scrolled 84; after +100 scroll 77, ancestor visible
- `python audit_scroll_restore.py <main> 10572 .../cycle82-table-scroll-played-2026-11-08.png .../cycle82-base.json play` -> tick 508, scroll 84, ancestor visible, zero errors
- `python -m unittest discover` -> `Ran 321 tests ... OK`
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 83 - 2026-11-08 - God-mode form values survive live steps

**Area**: UI state / god-mode intervention forms.

**Defect**: The god-mode forms live inside the live fragment, so every step or pulse rebuilt
them with their server defaults. A meteor prepared at x 3, y 4, radius 5 reset to 18, 9, 2
after `+100`; the cull, bloom and other forms lost custom shares and counts the same way.
Several forms repeat the names `x`, `y`, `share` and `count`, so a flat value map would copy
one form's values into another.

**Fix**: `captureFormValues()` keys each `/god/` input by `form.action + "::" + input.name`
before the fragment swap; `restoreFormValues()` reapplies those values after it. Only the god
forms are touched; markup, payload and saves are unchanged. ADR-102.

**Evidence (same `cycle83-base` copy of the seed-7 save, 1440x900 viewport, meteor x 3, y 4,
radius 5, then `+100`)**:
- `cycle83-god-form-before-2026-11-08.png` - meteor back at 18/9/2 after the step.
- `cycle83-god-form-after-2026-11-08.png` - meteor still 3/4/5, while the bloom form keeps its
  own 18/9 defaults; the per-form keys do not collide.

**Played run**: With the same custom meteor fields, Play advanced the save to tick 508 while
the fields stayed at 3/4/5, with zero console errors. Screenshot:
`assets/screenshots/cycle83-god-form-played-2026-11-08.png`.

**Tests**: New god-form persistence test; suite 321 -> 322.

**Gates**: `python -m unittest discover` -> 322 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_live_steps_keep_god_form_values -v` -> FAIL on HEAD (no `form[action^="/god/"]` in `app.js`), OK after
- `python audit_form_persistence.py <main> 10580 .../cycle83-god-form-before-2026-11-08.png .../cycle83-base.json before` -> typed 3/4/5; after +100 back to 18/9/2
- `python audit_form_persistence.py <main> 10581 .../cycle83-god-form-after-2026-11-08.png .../cycle83-base.json after` -> typed 3/4/5; after +100 still 3/4/5
- `python audit_form_persistence.py <main> 10582 .../cycle83-god-form-played-2026-11-08.png .../cycle83-base.json play` -> tick 508, values 3/4/5, zero errors
- `python -m unittest discover` -> `Ran 322 tests ... OK`
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 84 - 2026-11-08 - The page notice survives the first autoplay steps

**Area**: UI feedback / save, load and new-world notices.

**Defect**: The initial confirmation notice lives inside the live fragment. With autoplay, the
first pulse at 500ms replaced the fragment and erased it: on the seed-7 save the full notice was
readable at tick 500 but gone by tick 508 (1.1s), so the long seed, water, tick and kill
identity could not be read.

**Fix**: `app.js` keeps the initial `.notice` node and a 4.5s `NOTICE_HOLD_MS` deadline. After
each fragment swap it prepends that node again while the deadline is live, unless the fresh
fragment carries a newer notice; a newer notice retires the hold, and the first swap after the
deadline drops the notice. Markup, payload and saves are unchanged. ADR-103.

**Evidence (same `cycle84-base` copy of the seed-7 save, 1440x900 viewport, autoplay at
`/?play=1&notice=...`, 1.1s after load)**:
- `cycle84-notice-before-2026-11-08.png` - tick 508, no notice.
- `cycle84-notice-after-2026-11-08.png` - tick 508, the full notice still visible above the
  meter while the world plays.

**Played run**: The after capture is the autoplay run (`playing 8x`, tick 500 -> 508); the same
run reached tick 544 by 5.6s with the notice gone at the deadline, zero console errors.

**Tests**: New notice-hold test; suite 322 -> 323.

**Gates**: `python -m unittest discover` -> 323 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_page_notice_survives_early_live_steps -v` -> FAIL on HEAD (`NOTICE_HOLD_MS` missing), OK after
- `python audit_notice_hold.py <main> 10590 .../cycle84-notice-before-2026-11-08.png .../cycle84-base.json before` -> immediate notice; at 1.1s tick 508, notice empty
- `python audit_notice_hold.py <main> 10591 .../cycle84-notice-after-2026-11-08.png .../cycle84-base.json after` -> immediate notice; at 1.1s tick 508, notice present; at 5.6s tick 544, notice empty
- `python -m unittest discover` -> `Ran 323 tests ... OK`
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 85 - 2026-11-08 - The inspected map tile scrolls into view

**Area**: Accessibility / keyboard map inspection on narrow screens.

**Defect**: At 390x844 the map panel is 366px wide and the seed-7 map is 611px wide. Thirty
ArrowRight presses selected tile (30, 0) at x 536 while the panel stayed at `scrollLeft` 0, so
the cyan ring was off-screen and only the status line named it. Scrolling the whole panel to
reach the ring also clipped the legend and status line.

**Fix**: `applyMapSelection` measures the tile and `.map-panel` boxes and adjusts only the
panel's `scrollLeft`/`scrollTop` by the overflow plus a 2px margin, never the page scroll. The
legend, tile status and last-shock line are `position: sticky; left: 0`, so they stay pinned
while the grid scrolls. Markup and payload are unchanged. ADR-104.

**Evidence (same `cycle85-base` copy of the seed-7 save, 390x844 viewport, map focused, 30
ArrowRight presses)**:
- `cycle85-map-scroll-before-2026-11-08.png` - `scrollLeft` 0, selected tile (30, 0) at
  536-552, outside the 366px panel; the visible map is the left side with no ring.
- `cycle85-map-scroll-after-2026-11-08.png` - `scrollLeft` 176, the selected tile at 360-376
  inside the panel, with the legend and status pinned at the left edge.

**Played run**: The same selection played to tick 508 with `scrollLeft` 176 and the tile still
visible, zero console errors. Screenshot:
`assets/screenshots/cycle85-map-scroll-played-2026-11-08.png`.

**Tests**: New tile-scroll and pinned-legend tests; suite 323 -> 325.

**Gates**: `python -m unittest discover` -> 325 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_inspected_map_tile_scrolls_into_view tests.test_web.DashboardTests.test_the_map_legend_and_status_stay_put_when_scrolled -v` -> FAIL on HEAD (`closest(".map-panel")` and the sticky selector group missing), OK after
- `python audit_map_scroll.py <main> 10600 .../cycle85-map-scroll-before-2026-11-08.png .../cycle85-base.json before` -> selected 30, scroll 0, tile 536-552, visible false
- `python audit_map_scroll.py <main> 10603 .../cycle85-map-scroll-after-2026-11-08.png .../cycle85-base.json after` -> selected 30, scroll 176, tile 360-376, visible true
- `python audit_map_scroll.py <main> 10604 .../cycle85-map-scroll-played-2026-11-08.png .../cycle85-base.json play` -> tick 508, scroll 176, visible true, zero errors
- `python -m unittest discover` -> `Ran 325 tests ... OK`
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 86 - 2026-11-08 - The phylogeny keeps node focus across live steps

**Area**: Accessibility / phylogeny keyboard focus.

**Defect**: The phylogeny nodes are tab stops with a cyan keyboard halo, but the live fragment
replacement destroyed the focused `<g>` node. Tabbing to species 1, pressing Space to play and
waiting to tick 508 left `document.activeElement` on the body, so the halo and keyboard position
were lost on the first pulse.

**Fix**: Add `data-species="{nid}"` to each phylogeny node. `app.js` captures the focused node's
species id before the fragment swap and, after the swap and restores, focuses the matching
`.node` with `focus({ preventScroll: true })`. The payload and saves are unchanged; the tree
gains one data attribute. ADR-105.

**Evidence (same `cycle86-base` copy of the seed-7 save, 1440x900 viewport, Tab to species 1,
Space to play, pause at tick 508)**:
- `cycle86-phylogeny-focus-before-2026-11-08.png` - focus on the body, no node halo.
- `cycle86-phylogeny-focus-after-2026-11-08.png` - species 1 `<g>` still focused with its
  cyan halo after the played pulse.

**Played run**: The after capture advanced the save from tick 500 to 508; the node stayed
focused while playing and after pausing, with zero console errors.

**Tests**: New phylogeny-focus test; the existing focusable-markup test was updated to expect
the new `data-species` attribute (it is not weakened); suite 325 -> 326.

**Gates**: `python -m unittest discover` -> 326 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_phylogeny_keeps_node_focus_across_live_steps -v` -> FAIL on HEAD (`data-species` missing), OK after
- `python audit_phylogeny_focus.py <main> 10610 .../cycle86-phylogeny-focus-before-2026-11-08.png .../cycle86-base.json before` -> at tick 508 active BODY, no node
- `python audit_phylogeny_focus.py <main> 10611 .../cycle86-phylogeny-focus-after-2026-11-08.png .../cycle86-base.json after` -> at tick 508 active `g.node`, species 1, playing and paused
- `python -m unittest discover` -> first run failed the old exact-markup assertion; after updating it, `Ran 326 tests ... OK`
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 87 - 2026-11-08 - The speed preference survives a reload

**Area**: UI preferences / speed control.

**Defect**: The speed slider reset to 8x on every reload and new-world navigation, even though
the adjacent sound toggle already persisted. Setting the slider to 20x showed 20x but reloaded
to 8x and stored nothing under `localStorage`.

**Fix**: Add a validated `primordia-speed` storage key. `readSpeed()` accepts only an integer
from 1 to 30; at load it sets `speed`, the slider and its output before autoplay or the status
line render. The slider stores its value on input; missing, invalid or blocked storage falls
back to the server-rendered 8x. Markup and payload are unchanged. ADR-106.

**Evidence (same `cycle87-base` copy of the seed-7 save, 1440x900 viewport, set 20x then
reload, `.controls` capture)**:
- `cycle87-speed-before-2026-11-08.png` - after reload the slider and output read 8x; storage
  is empty.
- `cycle87-speed-after-2026-11-08.png` - after reload the slider and output still read 20x;
  storage holds `"20"`.

**Played run**: The restored 20x page played the save from tick 500 to 520 in 1.2s and reported
`playing 20x` with zero console errors. Screenshot:
`assets/screenshots/cycle87-speed-played-2026-11-08.png`.

**Tests**: New speed-preference test; suite 326 -> 327.

**Gates**: `python -m unittest discover` -> 327 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.SpeedPreferenceTests.test_the_speed_preference_survives_a_reload -v` -> FAIL on HEAD (`primordia-speed` missing), OK after
- `python audit_speed_persist.py <main> 10620 .../cycle87-speed-before-2026-11-08.png .../cycle87-base.json before` -> set 20; reload slider 8, output 8x, stored null
- `python audit_speed_persist.py <main> 10621 .../cycle87-speed-after-2026-11-08.png .../cycle87-base.json after` -> set 20; reload slider 20, output 20x, stored "20"
- `python audit_speed_persist.py <main> 10622 .../cycle87-speed-played-2026-11-08.png .../cycle87-base.json play` -> tick 520, playing 20x, zero errors
- `python -m unittest discover` -> `Ran 327 tests ... OK`
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 88 - 2026-11-08 - The pinned species column reads as a fixed pane

**Area**: UI readability / pinned species table column.

**Defect**: The sticky ID cells used the panel background `#0e141b` and had no edge, so at the
ancestor end the pinned strip blended into the table and the partly covered PEAK header looked
like clipped content. A first attempt with only a 1px line was too subtle in the 390px capture.

**Fix**: Give the pinned first cells the page background `#0b0f14`, a `1px 0 0 #26384a` right
edge and a soft `6px 0 8px -6px rgba(0, 0, 0, 0.9)` shadow; the hover background stays
`#121b25`. Markup and payload are unchanged. ADR-107.

**Evidence (same `cycle88-base` copy of the seed-7 save, 1440x900 viewport, table scrolled to
`scrollWidth`, then `+100`, `.table-wrap` capture)**:
- `cycle88-table-edge-before-2026-11-08.png` - tick 600, `scrollLeft` 77, the ID strip blends
  into the panel with no boundary.
- `cycle88-table-edge-after-2026-11-08.png` - tick 600, `scrollLeft` 77, the darker ID strip
  and its soft right edge separate the pinned pane from the scrolled columns.

**Played run**: With the table at the ancestor end, Play advanced the save from tick 500 to
508 while `scrollLeft` stayed 84 and the edged strip stayed visible, with zero console errors.
Screenshot: `assets/screenshots/cycle88-table-edge-played-2026-11-08.png`.

**Tests**: New pinned-column edge test; suite 327 -> 328.

**Gates**: `python -m unittest discover` -> 328 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_pinned_species_column_has_an_edge -v` -> FAIL on HEAD (no edge or page background), OK after
- `python audit_scroll_restore.py <main> 10630 .../cycle88-table-edge-before-2026-11-08.png .../cycle88-base.json after` -> scroll 77, ancestor visible, no edge
- `python audit_scroll_restore.py <main> 10633 .../cycle88-table-edge-after-2026-11-08.png .../cycle88-base.json after` -> scroll 77, ancestor visible, darker strip and edge
- `python audit_scroll_restore.py <main> 10634 .../cycle88-table-edge-played-2026-11-08.png .../cycle88-base.json play` -> tick 508, scroll 84, ancestor visible, zero errors
- `python -m unittest discover` -> `Ran 328 tests ... OK`
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 89 - 2026-11-08 - CLI reports name the world's identity and kills

**Area**: CLI reporting / world identity.

**Defect**: `stats` reported tick, population, species, fossil counters, top lineage, mean
traits and closest-to-speciation, but not the save's seed, founders, dimensions, water share or
kill count. Two different worlds with similar counters read identically, even though the
observatory header and save filename already carry that identity.

**Fix**: Add `cli._world_line` and print it first in `_report`, so `run`, `resume`, `stats` and
the REPL all start with `world: seed N, F founders, WxH, water P%, K kills`. The save format
and payload are unchanged. ADR-108.

**Evidence (staged seed-7, 30-founders, 20x12, 35%-water save with 7 kills; the transcript
screenshots render the exact captured stdout in Edge)**:
- `cycle89-cli-world-before-2026-11-08.png` - `stats` starts at the tick-5 summary with no
  world identity.
- `cycle89-cli-world-after-2026-11-08.png` - the same `stats` starts with the world line.
- `cycle89-cli-world-played-2026-11-08.png` - `resume --ticks 20` reports the world line and
  tick 25, then saves the file.

**Tests**: New CLI world-line test; suite 328 -> 329.

**Gates**: `python -m unittest discover` -> 329 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_cli.CliTests.test_stats_names_the_world_identity_and_kills -v` -> FAIL on HEAD (`world: seed 7` missing), OK after
- staged save -> `stats` before: tick-5 summary with no world line
- staged save -> `stats` after: `world: seed 7, 30 founders, 20x12, water 35%, 7 kills` then the same summary
- `python -m primordia resume cycle89-play.json --ticks 20` -> world line + tick 25, `saved ...`
- `python render_cli_transcript.py` -> three transcript screenshots
- `python -m unittest discover` -> `Ran 329 tests ... OK`
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 90 - 2026-11-08 - Save filenames name the kill count

**Area**: Save identity / download filename.

**Defect**: `/save` named the seed, founders, dimensions, water share and tick in the
`Content-Disposition` filename, but not the kill count. The toast and the CLI world line name
kills, so once the toast disappeared a downloaded combat run lost that part of its identity.

**Fix**: Append `-k{kills}` before `.json`, yielding
`primordia-seedN-fF-WxH-wW-tickT-kK.json`. The save payload is unchanged. The existing exact
filename test now expects the kill token, and a staged 7-kill save pins it. ADR-109.

**Evidence (the transcript screenshots render the exact captured `Content-Disposition` headers
for the staged seed-7, 20x12, 35%-water, 7-kill save)**:
- `cycle90-save-name-before-2026-11-08.png` - tick 5, `...-tick5.json`.
- `cycle90-save-name-after-2026-11-08.png` - tick 5, `...-tick5-k7.json`.
- `cycle90-save-name-played-2026-11-08.png` - after 20 live steps, `...-tick25-k7.json`.

**Tests**: New staged kill-filename test; the existing exact filename test was updated for the
new token (it is not weakened); suite 329 -> 330.

**Gates**: `python -m unittest discover` -> 330 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_web.SaveFilenameTests.test_the_save_filename_names_the_kill_count -v` -> FAIL on HEAD (`-k7.json` missing), OK after
- `python audit_save_filename.py .../cycle89-world.json` before -> tick 5 `...-tick5.json`, tick 25 `...-tick25.json`
- `python audit_save_filename.py .../cycle89-world.json` after -> tick 5 `...-tick5-k7.json`, tick 25 `...-tick25-k7.json`
- `python render_save_transcript.py` -> three transcript screenshots
- `python -m unittest discover` -> `Ran 330 tests ... OK`
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 91 - 2026-11-08 - The founder identity names the founders actually placed

**Area**: World identity / founder count.

**Defect**: A water-only 8x6 world requested with 5 founders had 0 creatures and 0 lineages,
but the header, new-world notice and save name said 5 founders. The engine stored the request
instead of the number `_found` could place on the available land.

**Fix**: After `_found`, set `self.founders = len(self.creatures)`, and use `fresh.founders` in
the `/new` notice and JSON. Old saves keep their stored count; new saves, the header, the
new-world notice and prefill, the save filename and the CLI world line name the placed count.
The save format is unchanged. ADR-110.

**Evidence (same new-world action: seed 7, 5 requested founders, 8x6, water 100%, 1440x900)**:
- `cycle91-founders-before-2026-11-08.png` - population 0 but the header and notice say
  5 founders.
- `cycle91-founders-after-2026-11-08.png` - population 0 and the header and notice say
  0 founders.

**Played run**: The same dead world autoplayed from tick 0 to 12 with the 0-founder header and
notice, zero console errors. Screenshot:
`assets/screenshots/cycle91-founders-played-2026-11-08.png`.

**Tests**: New 1x1 engine test and water-only `/new` test; suite 330 -> 332.

**Gates**: `python -m unittest discover` -> 332 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_engine.FounderCountTests.test_the_engine_counts_only_the_creatures_it_placed tests.test_web.NewWorldTests.test_a_water_only_new_world_names_the_founders_it_placed -v` -> FAIL on HEAD (10 != 1, 5 != 0), OK after
- `git worktree add --detach .../primordia-before HEAD` -> pre-fix tree at `3f4b20d`
- `python audit_founders.py .../primordia-before 10640 .../cycle91-founders-before-2026-11-08.png .../cycle91-played-before.png` -> header/notice 5 founders, population 0
- `python audit_founders.py .../primordia 10641 .../cycle91-founders-after-2026-11-08.png .../cycle91-founders-played-2026-11-08.png` -> header/notice 0 founders, played tick 12, zero errors
- `git worktree remove .../primordia-before` then `git worktree prune` -> clean
- `python -m unittest discover` -> `Ran 332 tests ... OK`
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 92 - 2026-11-08 - A tall map scrolls inside a bounded map area

**Area**: Layout / tall-world map and trends.

**Defect**: The 36x80 save's map is 1360px tall; the map panel measured 1435px, its bottom was
1673px, the trends began at 1687px and its horizontal scrollbar sat at the bottom of the whole
grid. The trends were far below a 900px viewport, and panning a tall map meant scrolling the
page to the panel's bottom.

**Fix**: Wrap only the map in `.map-scroll` with
`max-height: min(55vh, 460px); overflow: auto; padding: 8px`; remove the panel's own overflow;
keep the legend, tile status and last-shock line outside the wrapper; drop the now-unnecessary
sticky rule. `SCROLL_AREAS` and `applyMapSelection` target `.map-scroll`, so live scroll
preservation and keyboard inspection follow the new scroll container. Payload and saves are
unchanged. ADR-111.

**Evidence (same `cycle92-tall` save, seed 7, 36x80, tick 100, 1440x900 viewport)**:
- `cycle92-tall-map-before-2026-11-08.png` - panel 1435px, trends top 1687px, not visible;
  the map fills the viewport.
- `cycle92-tall-map-after-2026-11-08.png` - panel 534px, scroll area 460px, trends top 786px,
  visible with the legend and status below the bounded map.

**Played run**: Fifty ArrowDown presses scrolled the map to 417px; Play advanced the save from
tick 100 to 108 with the trends still visible and zero console errors. Screenshot:
`assets/screenshots/cycle92-tall-map-played-2026-11-08.png`.

**Tests**: The new bounded-map and outside-legend tests replaced the sticky-legend test; suite
332 -> 333.

**Gates**: `python -m unittest discover` -> 333 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- pre-fix worktree at HEAD `0472433` with the updated tests -> `test_a_tall_map_scrolls_inside_its_panel` ERROR (`.map-scroll` missing), `test_the_map_legend_and_status_stay_outside_the_scroll_area` FAIL; worktree restored and removed
- `python audit_tall_map.py <main> 10650 .../cycle92-tall-map-before-2026-11-08.png .../cycle92-tall.json before` -> panel 1435, trends top 1687, visible false
- `python audit_tall_map.py <main> 10651 .../cycle92-tall-map-after-2026-11-08.png .../cycle92-tall.json after` -> panel 534, scroll 460, trends top 786, visible true
- `python audit_tall_map.py <main> 10652 .../cycle92-tall-map-played-2026-11-08.png .../cycle92-tall.json play` -> scrollTop 417, tick 108, trends visible, zero errors
- `python -m unittest discover` -> `Ran 333 tests ... OK`
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 93 - 2026-11-08 - The held page notice expires while paused

**Area**: UI feedback / notice expiry.

**Defect**: The 4.5s notice hold was re-checked only inside `load()`, so a page opened with
`?notice=...` and no autoplay never performed a live swap. At 5.2s the paused seed-7 page
still showed the full save-opened notice, contradicting the documented expiry.

**Fix**: At module load, if an initial `.notice` node exists, set a `NOTICE_HOLD_MS` timer that
removes it while it is still attached. A newer shock notice replaces and detaches the initial
node, so the timer cannot remove it. Markup, payload and saves are unchanged. ADR-112.

**Evidence (same `cycle93-base` copy of the seed-7 save, 1440x900, `?notice=...` without
autoplay, 5.2s after load)**:
- `cycle93-notice-paused-before-2026-11-08.png` - the full notice still visible, tick 500.
- `cycle93-notice-paused-after-2026-11-08.png` - the notice gone, tick still 500.

**Played run**: `?play=1&notice=...` reached tick 540 in 5.2s with the notice gone and zero
console errors. Screenshot:
`assets/screenshots/cycle93-notice-played-2026-11-08.png`.

**Tests**: New paused-notice expiry test; suite 333 -> 334.

**Gates**: `python -m unittest discover` -> 334 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets). The first map update flagged README at 32,533 chars
over the 32,500 limit; the redundant notice and map prose was trimmed, and the rerun passed.

**Commands run (results)**:
- `python -m unittest tests.test_web.DashboardTests.test_the_page_notice_expires_without_a_live_swap -v` -> ERROR on HEAD (`if (pageNotice)` missing), OK after
- `python audit_notice_expiry.py <main> 10660 .../cycle93-notice-paused-before-2026-11-08.png .../cycle93-base.json paused` -> notice present at 5.2s, tick 500
- `python audit_notice_expiry.py <main> 10661 .../cycle93-notice-paused-after-2026-11-08.png .../cycle93-base.json paused` -> notice empty at 5.2s, tick 500
- `python audit_notice_expiry.py <main> 10662 .../cycle93-notice-played-2026-11-08.png .../cycle93-base.json play` -> tick 540, notice empty, zero errors
- `python -m unittest discover` -> `Ran 334 tests ... OK`
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> README 32,533 -> trimmed -> map updated, checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 94 - 2026-11-08 - The REPL saves to paths with spaces

**Area**: CLI / interactive shell path handling. A historical gap from the early save/CLI
commits: the REPL split every line with `raw.split()`, so a spaced path was truncated.

**Defect**: `save C:\...\repl space\world.json` printed
`saved C:\...\repl`, created a file named `repl`, and ignored the rest. The intended file did
not exist.

**Fix**: `cli._repl_path(raw)` takes the full remainder after `save`, strips outer whitespace
and removes one matching pair of single or double quotes. Only the `save` command uses it; the
other REPL commands keep their word parsing and the save format is unchanged. ADR-113.

**Evidence (the transcript screenshots render the exact captured REPL output and path checks)**:
- `cycle94-repl-space-before-2026-11-08.png` - saved the wrong `repl` file; intended path
  false.
- `cycle94-repl-space-after-2026-11-08.png` - saved
  `...\repl space\world.json`; wrong path false, intended path true. The test also covers a
  quoted path.

**Tests**: New REPL spaced-path test; suite 334 -> 335.

**Gates**: `python -m unittest discover` -> 335 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_cli.CliTests.test_repl_save_accepts_a_path_with_spaces -v` -> FAIL on HEAD (`path.exists()` false), OK after
- before: `save C:\...\repl space\world.json` -> `saved C:\...\repl`; wrong path true, intended false
- after: same input -> `saved C:\...\repl space\world.json`; wrong path false, intended true
- `python render_repl_transcript.py` -> two transcript screenshots
- `python -m unittest discover` -> `Ran 335 tests ... OK`
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated,
  README/hygiene/structure checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`

## Cycle 95 - 2026-11-08 - A world is capped at one million tiles

**Area**: Configuration / allocation robustness. A gap found while auditing the early
world/config/save commits: `WorldConfig` checked positive dimensions but not their product.

**Defect**: A CLI `--width 100000 --height 100000` or a save with those dimensions could reach
`Engine` and allocate a huge world instead of failing readably. The web `/new` form has smaller
bounds, but `/load` uses the same unbounded config.

**Fix**: Add `MAX_WORLD_TILES = 1_000_000` and refuse `width * height` above it in
`WorldConfig.__post_init__`. A 1000x1000 world still works; a 1001x1000 world is refused before
allocation. The web form's 120x80 bound stays tighter. ADR-114.

**Evidence**:
- Boundary test: `WorldConfig(1000, 1000)` accepted; `WorldConfig(1001, 1000)` raises.
- CLI: `python -m primordia run --width 1001 --height 1000 --ticks 0` ->
  `error: the world has 1001000 tiles; the limit is 1000000` and `Fix: ...`, exit 2.
- Save: mutating a valid save's config to 1001x1000 makes `loads` raise `SaveError` containing
  the cap message instead of allocating.

**Tests**: New config, CLI and save-load cap tests; suite 335 -> 338.

**Gates**: `python -m unittest discover` -> 338 tests, OK; `python aikit.py check primordia` ->
4/4 (test, hygiene, guidelines, secrets).

**Commands run (results)**:
- `python -m unittest tests.test_world.ConfigValidationTests.test_a_world_larger_than_the_tile_limit_is_refused -v` -> FAIL on HEAD (`ValueError not raised`), OK after
- `python -m primordia run --width 1001 --height 1000 --ticks 0` -> cap error, exit 2
- `python -m unittest tests.test_cli.CliTests.test_run_refuses_a_world_over_the_tile_limit tests.test_save.RoundTripTests.test_loads_refuses_a_save_over_the_tile_limit -v` -> OK after
- `python -m unittest discover` -> `Ran 338 tests ... OK`
- `python scripts/update_knowledge_base.py --workspace projects/primordia` -> map updated, checks OK
- `python aikit.py check primordia` -> `4/4 gates passed for 'primordia'`
