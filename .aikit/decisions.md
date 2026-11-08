# Decisions

Why this project is built the way it is, oldest first. One entry per decision that changes a
contract, a dependency, a data format or the architecture; IDs are consecutive and never reused.

### ADR-001: A versioned 12-gene normalized genome with all randomness injected

- **Date**: 2026-10-18
- **Status**: Accepted
- **Context**: Primordia must evolve visibly and stay reproducible: any run replays from its
  seed. That needs a genome small enough to reason about, variation operators that cannot
  leave their declared ranges, and one place where every random draw enters the model.
- **Decision**: A genome is twelve genes normalized to [0, 1] (`GENES` in `primordia/genome.py`):
  size, speed, metabolism, diet, sense, aggression, social, fecundity, lifespan, thermophily,
  curiosity and mutability. `Genome` is frozen and validates length and bounds; `mutate` takes
  a bounded step scaled by the genome's own mutability gene; `crossover` takes whole genes from
  either parent; `genetic_distance` is the root-mean-square gene difference speciation will
  read. Every operator takes an injected `random.Random`; no module draws from the global RNG.
- **Consequences**: One seed plus one tick count reproduces the same history, and tests replay
  it. Gene names and order become a frozen contract once saves exist: changes add genes only,
  bump `GENOME_VERSION` and migrate. Twelve genes cap the search space so speciation clustering
  stays cheap, at the cost of coarse traits.

### ADR-002: A deterministic tick loop with flow-limited forage, size armor and seasonal growth

- **Date**: 2026-10-18
- **Status**: Accepted
- **Context**: The engine must stay reproducible from one seed while producing an ecology worth
  watching: creatures that forage, compete, breed and die, and selection that visibly moves the
  gene pool. The first balance pass showed creatures stalling one step below breeding condition,
  and a later one showed an unconditional drift to minimum body size.
- **Decision**: One tick advances the world (seasonal food growth and temperature, both with a
  per-tile phase offset) and then every creature in cid order: it pays upkeep scaled by size,
  speed, metabolism and temperature mismatch, ages, forages while below breeding condition
  (hunting first when diet > 0.55 and aggression > 0.35, else grazing the richest tile within
  its sense radius), reproduces when a compatible mate or a rarer asexual birth allows, and
  wanders otherwise. Movement is one tile per stride with a second stride rolled against speed;
  body size insulates a comparable victim from attack damage; deaths return a carcass to the
  soil. Every random draw comes from the engine's one `random.Random`, in fixed order.
- **Consequences**: Determinism is a test (`snapshot_hash` replays exact), and the ecology runs
  at roughly a thousand ticks per second at default size. Under the default constants selection
  converges on small, efficient grazers - an honest basin attractor for a flow-limited world -
  while thermophily and metabolism keep wide spreads (climate sorting, efficiency ratchets).
  The constants are the knob: an environmental shock (the milestone-5 godmode events) or a
  constants change re-opens body size, and any change to them is an ADR-002 amendment.

### ADR-003: Phenetic species, a fossil record, and two ecology repairs the integration forced

- **Date**: 2026-10-18
- **Status**: Accepted
- **Context**: Milestone 3 adds visible evolution: genomes must cluster into named species,
  speciation must be an event worth watching, and the past must survive in bounded memory.
  Wiring the classifier into the engine exposed two engine flaws that made long runs fragile:
  independent random founders scattered across a hundred species and died on bad draws, and
  creatures chased the single richest tile, herding whole populations onto stripped ground
  while food rotted elsewhere.
- **Decision**: Species are phenetic and tree-shaped: `SpeciesRegistry` keeps each lineage's
  founding genome, a genome joins the nearest species when `genetic_distance` to that founder
  is at most `SPECIATION_DISTANCE` (0.18), and otherwise founds a new species that records its
  ancestor and birth tick. Species never merge; ids are 1-based, monotone and never reused.
  `FossilRecord` censuses the living population each tick into one `SpeciesTrace` per species
  (first and last seen, peak population, extinction tick) plus a bounded event log of
  speciations and extinctions, while the counters stay monotone even when old events drop.
  Founders are one ancestral species: a template drawn from the survivable ranges of the cost
  genes (metabolism, size, speed, sense, thermophily, diet) is jittered by `FOUNDER_JITTER`
  per founder, so the lineage starts with real variance inside one species. Two repairs ride
  along: the world starts with standing biomass (`initial_food_share`), and a tile is valued as
  its stock minus a travel cost per step, so creatures graze where they stand when local food
  is good and only walk when the walk pays.
- **Consequences**: A default-world run now sustains roughly ninety to a hundred and ninety
  creatures across seeds through four thousand ticks, radiating fifteen to a hundred species
  with visible extinctions, at about a thousand ticks per second; small test worlds still
  wobble between booms and crashes, which is the honest ecology, so tests that need radiation
  pin a seed with measured margin. This amends ADR-002: the forage rule reads best-value tile,
  not richest tile, and the world no longer starts barren; the rest of ADR-002 stands. A save
  must carry species ids and the fossil counters, so milestone 4 serializes them (G-002).

### ADR-004: One versioned JSON save with atomic rotation, and a command line that resumes it exactly

- **Date**: 2026-10-18
- **Status**: Accepted
- **Context**: A run that only lives in RAM dies with the process: watching evolution needs
  pause and resume, and the web observatory (milestone 5) needs a state file to read. Resuming
  must not disturb the replay contract - the resumed run has to produce the same future as the
  uninterrupted one - which means the save must carry everything the engine would have kept,
  including the raw state of its random number generator.
- **Decision**: `primordia/save.py` writes one versioned JSON snapshot (`SAVE_VERSION`) holding
  the world's four layers, every creature, the species registry, the fossil record and
  `random.Random.getstate()`, plus seed, tick and next cid. Writes are atomic: a temp file is
  flushed and fsynced, the previous save rotates to `.bak`, `os.replace` moves the new file in
  with retries, and the folder is fsynced where the platform allows. A corrupt primary is
  quarantined as `.corrupt_<stamp>`, the `.bak` is loaded and written back; when neither is
  usable, `SaveError` explains why and what to do. `primordia/cli.py` (with `__main__.py`) gives
  the same engine four doors - `run`, `resume` (in place), `stats` and an interactive `repl` -
  with injected streams, `Why:`/`Fix:` failures, exit codes 0/1/2 and a `primordia` console
  script in `pyproject.toml`.
- **Consequences**: A save is a text file anyone can read and diff; it weighs about 93 KB at
  default size after three thousand ticks, the RNG state alone being 625 integers - honest, and
  the web UI can parse the same shape. Resume-exactness is a test: save, load, step both and
  compare `snapshot_hash` and cids, plus a CLI run pinned against a fresh in-process run.
  Locking stays out on purpose: `os.replace` guarantees a reader never sees a half-written
  file, and the design has one writer per save. `SaveError` messages are the pattern for every
  later failure surface, including the web observatory.

### ADR-005: A server-rendered observatory, and god mode as pure state mutations

- **Date**: 2026-10-18
- **Status**: Accepted
- **Context**: Watching evolution should not require writing code: a run needs a view. The
  project is zero-dependency, so the view must come from the standard library alone - no
  framework, no front-end build, no third-party requests - and it must read the same state the
  CLI already owns, without forking the engine or its save format. What the milestone plan
  calls god mode must push a world around without breaking the replay contract.
- **Decision**: `primordia/web.py` serves one engine through `http.server`: the dashboard is
  server-rendered HTML (map, counters, species table, fossil events), `?step=N` advances the
  clock before rendering, `?step=N&auto=S` adds a meta refresh for auto-play, `/state.json`
  serves the observable facts as data and `/save` downloads the standard save file. God-mode
  interventions live in `primordia/shocks.py` - `meteor`, `bloom`, `cull` and `introduce` - as
  pure mutations of state the engine already carries, each returning a small `ShockReport`.
  Requests are serialized under one lock, refused with a 400 page carrying `Why:` and `Fix:`,
  and successful posts redirect with the report in the notice banner.
- **Consequences**: The dashboard renders a default world in about a millisecond (63 KB of
  HTML) and the state endpoint in well under one; the suite covers the payload, the dashboard,
  all four shocks and one real-socket smoke. Because shocks add no state, the save version
  stays 1 and a shocked world resumes exactly - a future sustained-climate shock would need
  stored world state and a save-version bump, so it waits. The observatory steps only the
  ticks the operator asked for; it never advances a world behind their back.

### ADR-006: MIT license and the 1.0.0 release

- **Date**: 2026-10-18
- **Status**: Accepted
- **Context**: The project is public, and a repository without a license is not legally usable;
  the six planned milestones are done, so the work needs a version to name it by.
- **Decision**: Primordia ships under the MIT license (`LICENSE`) and is versioned 1.0.0 in
  `primordia/__init__.py`, `pyproject.toml` and `python -m primordia --version`; the release is
  tagged `v1.0.0` in git and on GitHub.
- **Consequences**: Anyone may use, study, share and modify the sandbox. The save format stays
  version 1, and everything the ADRs promise holds at this tag - re-verified before it: a
  10,000-tick default run (about 800 ticks per second, deterministic across a save and reload at
  tick 5,000, 183 creatures over 69 species), a bounded fossil log at 173 events, and the
  83-test suite on the milestone-6 checklist.

### ADR-007: Audit fixes - honest shock geometry, protected saves, validated configs

- **Date**: 2026-10-18
- **Status**: Accepted
- **Context**: A post-release audit of 1.0.0 found four classes of defects. The shock
  documentation promises discs, but `meteor` and `bloom` swept a Chebyshev square. `load_from`
  treated a save written by a different `SAVE_VERSION` as corruption: it quarantined the file
  and could overwrite the primary from `.bak`, destroying the newer save. `WorldConfig`
  accepted values that break deep inside the tick loop (`day_length=0` divides by zero) or
  silently degrade a run. And the observatory lost every operator-driven change - session
  steps and all god-mode interventions - when the server exited.
- **Decision**: `meteor`, `bloom` and their `_disc` helper sweep a true Euclidean disc
  (distance squared at most radius squared, boundary inclusive). A save version this build
  cannot read raises `SaveError` with `Why:` and `Fix:` lines and is never quarantined. A
  missing primary with a live `.bak` restores itself on load, and a failed replace removes its
  temp file. `WorldConfig` validates its shape, pace, food, water and season ranges at
  construction, and the CLI turns that `ValueError` into a `Fix:`-carrying exit code 2. The
  observatory sends `Cache-Control: no-store`, answers `/favicon.ico` with 204, caps POST
  bodies at 4 KiB, and `web PATH` saves operator-driven changes back to the file on exit when
  the state changed (compared by `snapshot_hash`). The REPL refuses a zero-row listing count
  instead of quietly showing ten rows.
- **Consequences**: version 1.0.1. Shock geometry matches its name and the README; a save is
  quarantined only when it truly fails to parse, and version mismatches keep their file
  intact; crash windows between the two replaces have a recovery path; impossible configs fail
  loudly at construction, so `python -m primordia run --width 0` exits 2 with a message rather
  than building a zero-tile world. Determinism is untouched: the disc change alters which
  tiles a shock touches, not the order of any draw, and the suite still replays fixed seeds
  exactly.

### ADR-008: Filesystem and socket edges carry the same Why and Fix promise

- **Date**: 2026-10-18
- **Status**: Accepted
- **Context**: A second review of 1.0.1 found failure paths that still traceback, hang or
  destroy state. `save_to` onto a folder renamed the folder to `.bak`; `load_from` on a folder
  raised a raw `IsADirectoryError`; JSON without a version field fell through as a crash; a
  quarantine whose `os.replace` failed escaped as an `OSError`. In the observatory, a malformed
  `Content-Length` crashed the handler thread, a negative one made `read(-n)` wait for EOF, an
  out-of-range port raised `OverflowError`, `web --ticks` silently dropped its pre-roll because
  the session hash was sampled after the advance, and a bind beyond loopback exposed a mutating
  server without warning anyone.
- **Decision**: `save_to` refuses a directory path before touching the filesystem. `load_from`
  detects a directory (or an unreadable file) and raises `SaveError` with `Why:` and `Fix:`
  lines; the same happens when a corrupt file cannot be quarantined, leaving the file in place.
  JSON that is not an object or has no `version` key is reported as "not a primordia save" and
  is never quarantined. The observatory validates `Content-Length` before reading (whole,
  non-negative, within the 4 KiB cap), refuses anything else with the 400 page and closes the
  connection. `serve` turns a refused bind into a `SaveError` that asks for another port, and
  prints a no-authentication warning when the bound address is not loopback. The web session
  hash is captured before `--ticks` advance, so the pre-roll persists on exit like every other
  operator change while a bare view remains read-only.
- **Consequences**: version 1.0.2. The `Why:`/`Fix:` contract now holds on the filesystem and
  socket edges: no destructive rename, no request thread stuck reading, and no silent loss of
  requested work. The engine, save format and determinism are untouched, so existing saves
  still load and replay exactly.

### ADR-009: Live neighbour bookkeeping, treated snapshots and a full-state hash

- **Date**: 2026-10-19
- **Status**: Accepted
- **Context**: A full-code audit found defects that the earlier releases missed. The engine
  built one spatial hash at the start of a tick and never updated it, so every later creature
  queried its neighbours at start-of-tick positions: a victim that had moved away could still
  be struck and a mate that had moved into range was invisible. The founders were jittered
  around a template but the first jittered genome founded species 1, so 17 of 300 tested seeds
  split the herd into two species at tick 0. `WorldConfig` accepted `1.5` tiles and `NaN`
  fields, which failed later inside `range()`/arithmetic. A parseable save with a short layer or
  an out-of-bounds creature loaded and crashed the next tick with `IndexError`. `snapshot_hash`
  covered only creatures and food, so RNG-only divergence was invisible, and the analytics
  helpers counted dead creatures despite their docstrings.
- **Decision**: The neighbour hash is updated in `_move`, `_die` and `_birth`, and a newborn
  killed in its birth tick is not retained. The ancestral template is classified as species 1
  before the jittered founders are spawned, making one species a structural guarantee because
  the jitter is at most 0.15 RMS inside the 0.18 threshold. `WorldConfig` requires integer
  shapes and paces plus finite numeric fields; `Engine.spawn` requires integer coordinates and
  finite non-negative energy. `load_from` verifies the snapshot before returning: layer sizes
  and ranges, unique cids, land bounds, species references, sequential registry ids and
  ancestors, birth ticks, fossil traces/events and log capacity. `dump_text` sets
  `allow_nan=False`, and `save_to` turns the resulting refusal into a `SaveError`. The hash now
  covers the RNG state, terrain, phases, temperature, registry and fossil record. Analytics
  ignore dead creatures.
- **Consequences**: version 1.0.3. Interactions now use actual positions, at the cost of
  removing the creature from its old bucket on every move; selection outcomes change where
  stale versus live positions differed, but determinism and the save schema are unchanged. A
  malformed save that previously loaded is now quarantined with `Why:`/`Fix:` instead of
  crashing later, and non-finite state is refused rather than written. The richer hash costs
  about 1 ms per call on a populated world and is only computed on demand.

### ADR-010: Blocked steps, exact round trips and treated snapshot dates

- **Date**: 2026-10-19
- **Status**: Accepted
- **Context**: The fourth full-code audit found five gaps past 1.0.3. `_move_towards` built a
  step for both axes even when one delta was zero, so a creature whose direct tile was water
  stepped sideways and a second stride could carry it away from the target. `Engine.spawn`
  stored an integer energy unchanged while `load_from` restores floats, so `spawn(...,
  energy=45)` changed the snapshot hash across a save/load. Saves omitted the species
  registry's threshold, so an engine with a custom distance reloaded at 0.18. Shock parameters
  were only compared, so a float coordinate reached `range()` as a `TypeError` and a string
  share failed a comparison. Snapshot verification checked layer shapes and creature bounds
  but trusted negative or future ages, impossible fossil windows, extinction ticks beyond the
  snapshot and events whose ancestor was outside the lineage.
- **Decision**: Steps are built only from nonzero deltas, larger axis first, so a blocked
  direct step waits or takes the other axis. `spawn` normalizes energy to a float, and
  `SpeciesRegistry` normalizes its threshold to a float. Saves carry `species_distance`;
  files without the field load at 0.18, and a non-finite or negative threshold is refused.
  Every shock checks whole-number x/y/radius/count and a boolean-free finite share before
  use. `load_from` refuses ages outside `[0, tick]`, sighting windows where `first_seen >
  last_seen` or `last_seen > tick`, extinction ticks beyond the snapshot, and events with a
  tick outside the run or `0 <= ancestor < species_id`.
- **Consequences**: version 1.0.4. A blocked direct step no longer turns into a sidestep, so
  fixed-seed histories change where the old sidestep happened; valid saves still replay
  exactly, and the format version stays 1 because the new field is optional and old files use
  the documented default. Malformed snapshots that previously loaded are now quarantined with
  `Why:`/`Fix:`, and direct shock API misuse raises a readable `ValueError` instead of a
  `TypeError`. Engine determinism for valid states, the save schema's existing fields and the
  web/CLI contracts are otherwise unchanged.

### ADR-011: Web observatory cladogram, ecology time-series charts and macro shocks

- **Date**: 2026-10-19
- **Status**: Accepted
- **Context**: The Web Observatory provided tile-map rendering, species counts and four localized
  shocks, but lacked tools to track evolutionary history over extended runs: operators could not
  visualize the phylogenetic cladogram of radiating lineages or monitor population and trait
  dynamics over time. Additionally, operators needed macro-level interventions to test environmental
  pressures (global cooling) and mutagenic radiation bursts.
- **Decision**: Added two new god-mode interventions to `primordia/shocks.py` and the web UI:
  `ice_age` (chills land food across the grid and imposes thermophily-scaled energy stress) and
  `radiation_burst` (samples living creatures deterministically via the engine RNG, mutates their
  genomes, and immediately records speciations if genetic distance exceeds the threshold). Both
  shocks mutate only state the engine already carries, preserving save schema version 1 and replay
  determinism. `state_payload` now includes a complete `lineage` array (every species in the
  registry, its ancestor, birth tick, living population, peak and extinction tick).
  `build_phylogeny_svg` renders an interactive orthogonal cladogram SVG displaying all ancestral
  connections, color-coded living/extinct status nodes, and rich tooltip metadata.
  `build_population_svg` and `build_traits_svg` generate crisp inline SVG charts tracking
  population, living species, and five key trait trajectories (diet, size, speed, metabolism,
  thermophily) over session history. `/history.json` serves the recorded time-series.
- **Consequences**: version 1.0.5. The observatory becomes an interactive evolutionary workbench
  with zero third-party dependencies and 100% offline standard-library rendering. Save format
  schemas and engine determinism contracts remain completely intact. 10 new tests bring the unit
  suite tally from 132 to 142 tests.

### ADR-012: Lineage drift observability in analytics, the CLI and the observatory

- **Date**: 2026-10-20
- **Status**: Accepted
- **Context**: Speciation is the sandbox's headline mechanic, but the tooling only exposed raw
  population counts, global trait means and post-hoc fossil events. An operator could see that a
  lineage had split only after a new species appeared; nothing reported how far a living lineage
  had drifted from its founder, how many of its creatures stood near the speciation threshold, or
  how its diet was divided. The observatory's species table repeated the same population facts.
- **Decision**: `analytics.species_metrics` returns one frozen `SpeciesMetrics` per living
  species: mean and worst `genetic_distance` to that species' founding genome, the count of
  creatures at or beyond 80% of `registry.distance` (`NEAR_SPECIATION_FRACTION`), a
  herbivore/carnivore split at the 0.5 diet gene, and mean age. Drift is reported raw so it can
  be compared with the registry's threshold. The CLI prints a "closest to speciation" line in
  every report and adds drift, near, diet and age to each `species` row; `state_payload` adds
  `drift`, `max_drift`, `near_speciation`, `herbivores` and `carnivores` to each living species
  row, and the dashboard renders drift, near and diet columns.
- **Consequences**: version 1.0.6. The metrics are a pure read over the current population: no
  engine, RNG, save-schema or replay change, and every existing CLI token, JSON key and table
  column survives. Drift is measured against each lineage's own founder by construction, so a
  young species starts at zero drift even when it split far from its ancestor's founder. 8 new
  tests bring the unit suite tally from 142 to 150 tests.

### ADR-013: Drift shares survive a zero speciation threshold

- **Date**: 2026-10-20
- **Status**: Accepted
- **Context**: The review of ADR-012 found that `_drift_line` and `_print_species` divided the
  mean drift by `registry.distance` without guarding it. `save.py` refuses only a negative or
  non-finite `species_distance`, so a save carrying `0.0` loads, and `stats` or
  `repl ... species` then raised an uncaught `ZeroDivisionError` instead of a readable report.
- **Decision**: One `_threshold_share` helper renders the drift share and reports "no positive
  threshold" when the distance is zero or negative; both report sites use it. A regression test
  loads a save, sets the registry distance to zero, saves it, and runs `stats` and `species` to
  assert exit code 0 and the fallback text.
- **Consequences**: Reports no longer crash on a zero threshold and the JSON payload is
  unchanged. A zero threshold remains an accepted (if degenerate) configuration where every
  creature is its own founder; the loader's contract is untouched. 1 new test brings the unit
  suite tally from 150 to 151 tests.

### ADR-014: A live observatory surface and one-click launchers

- **Date**: 2026-10-30
- **Status**: Accepted
- **Context**: The observatory already rendered the map, tables, charts and shocks, but reaching
  it required a command line, and the only way to advance it was a full-page reload through
  `?step=N` or a meta refresh. A request asked for a real UI and a one-click start, without
  giving up the zero-dependency, offline and deterministic contracts.
- **Decision**: Keep the server-rendered dashboard as the single source of truth and add the
  interactive layer beside it. The page now carries a sticky control bar (New world, Play/Pause,
  `+1`/`+10`/`+100`, a speed slider and a save link), a native `<dialog>` start form, and a
  `/live` fragment endpoint that advances and re-renders the world in place. The handler owns
  one session dict (`engine` plus bounded history); `POST /new` validates seed, founders, width
  and height against fixed safe bounds, builds a fresh `Engine`, and resets history under the
  same lock every other route already uses. God-mode posts answer JSON when the UI sends
  `X-Primordia-UI: 1`, and keep the existing 303 redirect for plain forms. `app.css` and
  `app.js` are static package assets served from an allow-list; the no-JavaScript links,
  `?step=N`, `?auto=S`, `/state.json`, `/history.json`, `/save` and every save/engine contract
  survive unchanged. `serve(..., open_browser=True)` and `web --open` open the playing page, and
  `start.py` with `start.bat`/`start.sh`/`start.command` provide the one-click entry point;
  `.gitattributes` pins CRLF for `.bat` and LF for shell launchers, and `setuptools` ships the
  static assets.
- **Consequences**: Version 1.2.0. The browser can start, watch, step and shock a world without a
  terminal, while the server remains the only owner of the rules and every old URL and JSON key
  still works. The UI adds no runtime dependency and no network request beyond the local server.
  The handler closure is now mutable through `/new`, so a session that started from a save file
  replaces the in-memory world; the existing exit-time save writes the observed world back as
  before. 17 new tests (151 to 168) cover live fragments, JSON refusals, session resets, static
  assets, browser opening and launcher line endings.

### ADR-015: First screenshot keeper is the seed-7 observatory; ui flag corrected
- **Date**: 2026-11-03
- **Status**: Accepted
- **Context**: No screenshots existed and `media.json` said `has_ui:false/cli` although the live observatory is a documented first-class UI next to the terminal.
- **Decision**: Correct `media.json` to `has_ui:true/web` and register `2026-11-03-observatory.png` (`python -m primordia web --seed 7 --ticks 500`, headless Edge 1440x900, commit `4b22927`) in `.aikit/media.json` and the README `aegean:screenshots` block. The text CLI stays README-documented.
- **Consequences**: README proves the live world with stats, map, god mode, species, fossils and trends. Reproduce with the serve command plus headless `--screenshot`.

### ADR-016: Sequential audit waves 0,10,20,30 over the first 30 commits
- **Date**: 2026-11-03
- **Status**: Accepted
- **Context**: The first 30 of 63 commits (scaffold through audit-v4) carry the genome, engine, species, save and observatory contracts; a wave-ordered re-read was needed to confirm evidence-backed defects and drop unverifiable claims.
- **Decision**: Wave 0 surveyed the oldest 10, wave 10 verified disc geometry, neighbour liveness and filesystem refusals, wave 20 analyzed the full-state hash, blocked steps and snapshot verification. Two findings were reproduced and repaired failing-first: (1) `SpeciesRegistry.classify` with the default ancestor now resolves to the nearest lineage and `Engine.spawn` records that ancestor in the fossil event instead of 0; (2) a hunter that spends its last energy still lands its strike, feeds on a kill, and is otherwise removed from the neighbour hash at once, with post-action death checks in `_tick_creature` so later creatures in the same tick never observe a dead hunter.
- **Consequences**: 3 new tests bring the suite from 168 to 171; save format version 1 and determinism for valid states are unchanged, while fixed-seed histories that hit a suicidal strike or a spawned speciation now follow the corrected lineage.

### ADR-017: CLI refuses negative ticks and founders instead of silently clamping
- **Date**: 2026-11-04
- **Status**: Accepted
- **Context**: `run --ticks -5` and `resume --ticks -5` exited 0 and re-saved an unchanged world, and `run --founders -3` exited 0 with an empty world, because `_advance` clamped with `max(0, ticks)` and `Engine._found` returns early on non-positive founders. The web query path already answers a negative `step` with 400, and the REPL already refuses negative counts, so the flags disagreed with both.
- **Decision**: Validate before touching the world: `_require_non_negative("ticks", ...)` in `_run`, `_resume`, `_web` (before any load or fresh `Engine`) and `_founders` in `_run`, plus a belt-and-braces check inside `_advance`. A negative value raises `ValueError`, which `main` already maps to exit 2 with a `Fix:` line. Zero stays legal, preserving the empty-world resilience the engine and save tests rely on. Also reverted an `aikit.py fix` side effect that rewrote `project.json` to `has_ui:false/cli`; ADR-015 (`true/web`) stands.
- **Consequences**: 2 new tests bring the suite from 171 to 173; `run/resume/web --ticks -N` and `run --founders -N` exit 2 with `Fix:` and never touch a save. Valid histories, the save format and determinism are unchanged.

### ADR-018: Verify-last-3 audit wave — web new-world persistence, registry and CLI hardening
- **Date**: 2026-11-06
- **Status**: Accepted
- **Context**: Review of the last 3 pushes (`c819dda` wave-30 ancestor/hunter, `ab78d06` negative-count refusal, `87d124e` README tally) found 6 residual gaps: (1) `web /new` replaced the session object so `cli._web` exit-time save kept the old world and lost the new one; (2) `SpeciesRegistry.classify` accepted impossible ancestors that later fail save verification; (3) `species_metrics` counted every creature as near-threshold when `distance == 0`; (4) `cli web --port` out-of-range fell through to `SaveError`/exit 1 instead of usage/exit 2; (5) `_require_non_negative` accepted bools/non-ints; (6) REPL `save` on a folder aborted the shell via uncaught `SaveError`.
- **Decision**: Swap the fresh world in place (`__dict__` clear/update, history slice) so the save-path reference still sees `/new`; validate `0 <= ancestor < new_id` (rejecting bools) in `classify`; return `near_speciation 0` when the threshold is non-positive; validate `0 <= port <= 65535` in `_web` before serving; harden `_require_non_negative` to whole ints and drop the dead `max(0, ticks)` clamp; catch `SaveError` inside the REPL `save` command and stay in the shell. Also reverted an `aikit.py fix` UI rewrite to `has_ui:false/cli`; ADR-015 (`true/web`) stands.
- **Consequences**: 6 new tests bring the suite from 173 to 179; save format version 1 and determinism for valid states are unchanged, `/new` worlds now persist via the existing exit-time save, and all CLI usage errors exit 2 with `Fix:`.

### ADR-019: Pre-rolled observatory worlds carry their trend history into the charts
- **Date**: 2026-11-07
- **Status**: Accepted
- **Context**: The documented `python -m primordia web --seed 7 --ticks 500` advanced the world
  before serving but recorded no history, so `make_handler` opened the session with exactly one
  point and both ecology charts rendered "Step the world to watch population trends unfold" on
  a tick-500 world. The baseline screenshot showed the headline panel idle on the project's own
  cold-start command.
- **Decision**: `cli._pre_roll` advances the pre-roll while sampling `web.record_history_point`
  at a fixed cadence (`PRE_ROLL_POINTS = 60`) plus the tick-0 point, and passes the list through
  the new optional `serve(..., history=...)` argument into the existing session. `make_handler`
  trims any supplied history to `MAX_HISTORY` (500) before serving. Stepping, shocking, saving,
  the payload keys and the save format are untouched; a bare `web` or a save file still starts
  with the one current point.
- **Consequences**: Version 1.2.1. A 500-tick pre-roll opens with 64 history points from tick 0
  to 500; `/history.json` serves the same series. 4 new tests (183 to 187) cover the CLI sampling
  cadence, the bare view, `serve` forwarding, and history-ring capping.

### ADR-020: Stacked creatures are drawn as a species fan plus a count badge
- **Date**: 2026-11-07
- **Status**: Accepted
- **Context**: `_map_html` drew one identically positioned 10px dot per creature, so creatures
  sharing a tile completely overlapped. At seed 7, tick 500 the population meter read 108 while
  the map showed 77 marks: 31 creatures were invisible, and one tile held 8 creatures that looked
  like a single dot.
- **Decision**: Group the payload's creatures per tile by species. A lone species keeps the
  existing 10px centered dot; a mixed tile fans up to four 6px dots into the tile quadrants with
  the same lineage hues. Any tile holding more than one creature carries a small count badge, and
  its hover title spells out the total and the per-species mix. No payload key, tile count, save
  format or engine state changes; the CSS adds `.dot.mini` and `.stack`.
- **Consequences**: Version 1.2.2. Every map is now auditable: single dots plus badge sums equal
  the population (seed 7 tick 500: 77 occupied marks + 31 in 18 badges = 108). 3 new tests
  (187 to 190) cover a single-species stack, a mixed-species fan, and the unchanged lone dot.

### ADR-021: Hunters pursue prey and strike only when adjacent
- **Date**: 2026-11-07
- **Status**: Accepted
- **Context**: `_seek_energy` handed any prey inside the sense radius straight to `_attack`, so a
  strike ignored distance. A staged hunter at (1,2) killed a victim at (4,2) in two ticks while
  both stayed put; the map showed a kill with no chase, and a hunter blocked by water still hit
  across it.
- **Decision**: A hunter attacks only when the victim is at Chebyshev distance 1 or less.
  Otherwise it moves one stride toward the victim and returns; if the move changed nothing (a
  blocked axis), it falls through to the existing richest-tile/graze/wander path instead of
  freezing. Target selection, armor arithmetic, damage, carcass food and the action order stay
  unchanged. The extra movement can draw a second-stride RNG roll, so fixed-seed histories where
  a hunt used to resolve at range intentionally diverge.
- **Consequences**: Version 1.2.3. The staged scene now shows hunter (1,2) -> (2,2) -> (3,2),
  then an adjacent strike and a kill on the following tick, with the victim untouched at range.
  3 new tests (190 to 193) cover the chase, the adjacent strike and the blocked-hunter fallback;
  save format and payload keys are unchanged.

### ADR-022: Every god-mode input carries a visible label
- **Date**: 2026-11-07
- **Status**: Accepted
- **Context**: `_god_forms` rendered ten bare number inputs with no label, `aria-label` or title.
  The panel read "18 9 2 meteor" and a screen reader announced unnamed spin buttons, so the
  operator's only direct control surface was cryptic on first use.
- **Decision**: `_number_field` wraps each existing input in a `<label>` whose text is the field
  name (`x`, `y`, `radius`, `share` or `count`); the request names, routes, values and bounds are
  unchanged, and one CSS rule lays the labels inline. A parser test feeds the generated form and
  asserts all ten inputs are wrapped with the matching name.
- **Consequences**: Version 1.2.4. The panel is self-describing on screen and through the
  accessibility tree, and clicking a label focuses its input; 1 new test.

### ADR-023: The browser posts forms as urlencoded pairs, matching the server parser
- **Date**: 2026-11-07
- **Status**: Accepted
- **Context**: `app.js` sent `new FormData(form)`, which fetch encodes as multipart, while the
  server reads the body with `urllib.parse.parse_qs` (urlencoded). The played run reproduced the
  gap: a meteor post answered 400 "the form needs x", and `/new` silently fell back to the
  default 36x18 world because every field was missing. Unit tests only posted urlencoded bodies,
  so the browser path was never exercised.
- **Decision**: Add `formBody(form)` returning `new URLSearchParams(new FormData(form))` and use
  it in both `createWorld` and `fire`; fetch then sends `application/x-www-form-urlencoded`, the
  format every existing route and test already uses. A static-source test asserts the helper is
  used in both POST paths and that raw `FormData` is no longer a body.
- **Consequences**: Version 1.2.4. God-mode shocks and the new-world dialog now honour the
  entered values; the played run reports `meteor: radius 2 at (18, 9) (11 tiles, 0 creatures)`
  and starts the submitted 24x12 world with 30 founders. 1 new test.

### ADR-024: Opt-in synthesized audio cues for controls and ecological events
- **Date**: 2026-11-07
- **Status**: Accepted
- **Context**: The observatory was completely silent, so a play/pause, a step, a shock and a
  speciation or extinction were easy to miss while watching the tables and charts. Shipping
  audio files would add binary assets and package-data plumbing for a feature that can be
  synthesized.
- **Decision**: Add a `#sound-toggle` button to the top bar, default **Sound off**, and a small
  WebAudio cue layer in `app.js`: short low-gain oscillator tones for toggling, play/pause,
  steps, a successful shock, a refused shock, speciation and extinction. The AudioContext is
  created only after the toggle click (a user gesture), every cue is guarded by the toggle, and
  live fragment loads compare the speciation/extinction counters to cue the first change. The
  `s` key toggles sound. No routes, payloads, save format, assets or determinism change.
- **Consequences**: Version 1.2.5. The feature is session-only and off by default, so it cannot
  surprise a silent observer. 1 new static-source test plus the existing dashboard tokens cover
  the toggle and cue layer; the played run counts 0 oscillators while off and 7 after
  toggle/play/step/shock with zero console errors.

### ADR-025: Queue step requests made while a live fragment is loading
- **Date**: 2026-11-07
- **Status**: Accepted
- **Context**: `load()` returned immediately when `busy` was true, so a step click made during a
  `/live` fetch was silently discarded. Three synchronous +100 clicks advanced the clock only 100
  ticks (500 -> 600), and the same window could swallow the refresh that follows a shock. The
  live loop makes this easy to hit at the default 500 ms cadence.
- **Decision**: Keep `pendingStep` and `pendingNotice` while a load is in flight, accumulating
  every requested step and the latest notice. The `finally` block clears `busy` and, if anything
  is pending, drains it with one `load(nextStep, nextNotice)` call (which may drain again). The
  autoplay `pulse()` still skips while busy, so the live loop does not queue ticks on its own.
- **Consequences**: Version 1.2.6. Three synchronous +100 clicks now move 500 -> 800, and two
  +100 clicks during autoplay move the paused clock exactly +200. 1 new source test (196 to 197);
  routes, payloads, save format and engine determinism are unchanged.

### ADR-026: The observatory opens downloaded saves through a verified /load endpoint
- **Date**: 2026-11-07
- **Status**: Accepted
- **Context**: `/save` was one-way. A player could download the standard save, but resuming it
  meant leaving the browser and running `python -m primordia web PATH`; the primary UI had no
  way back into a saved world.
- **Decision**: Add `save.loads(text)` around the existing `_engine_from_data` verification and a
  `POST /load` JSON endpoint capped at `MAX_SAVE_BYTES` (8 MiB). A valid upload swaps the
  session engine in place (`__dict__` clear/update, the same pattern as `/new`), resets the
  history to one point and answers a notice with tick, population and lineage count. Bad JSON,
  a non-save object, a version mismatch and an oversized body answer 400 with Why/Fix and leave
  the running world untouched. The top bar gains **Open save** (a button that opens a hidden
  file input); `app.js` posts the file text as `application/json` and navigates to
  `/?play=1&notice=...`.
- **Consequences**: Version 1.2.7. A tick-500/108-creature save downloaded from one session was
  reopened in a fresh tick-0/60-creature session and reported tick 500, population 108, 3
  lineages. 7 new tests (197 to 204) cover save-text round trips, upload round trips, bad and
  oversized refusals, and the UI wiring; save format, determinism and every existing route are
  unchanged, and `/load` is additive.

### ADR-027: An introduce-predators shock exposes the hunt
- **Date**: 2026-11-07
- **Status**: Accepted
- **Context**: Hunting became spatial in ADR-021, but evolution rarely reaches it: 3,000-tick
  runs on seeds 3, 7 and 11 ended with 0, 2 and 1 carnivores (0.0%, 1.5% and 0.6%). An operator
  could watch a whole session without seeing a pursuit or a strike, so the game's combat
  mechanic was effectively invisible.
- **Decision**: Add a seventh shock, `predators`, that releases 1-60 near-clones of a hunter
  morph built from the ancestral founder genome: high diet (0.85), aggression, size and sense,
  moderate speed and metabolism, with the usual `FOUNDER_JITTER` around each value. It reuses
  `engine.spawn`, so the registry, fossil record and species classification behave like every
  other introduction; count, land and lineage are validated before anything spawns. The god
  panel gains a labelled `count` row and `/god/predators` maps onto the shock.
- **Consequences**: Version 1.2.8. The seed-7 tick-500 run had 0 carnivores; introducing 10
  produced a 10-member 0H/10C lineage (species 4) that still had 10 carnivores 24 ticks later.
  The core simulation and the six existing shocks are unchanged; 5 new tests (204 to 209) cover
  morph genes, a staged kill, refusals, the missing-lineage case and the HTTP route.

### ADR-028: The species table carries the map's lineage colours
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The map dots, the stack fans and the phylogeny nodes all used the hue
  `(species_id * 137) % 360`, but the species table had no colour at all. With 105 green dots
  for species 1, a viewer could not tell which table row owned which marks on the map without
  doing the arithmetic.
- **Decision**: Extract `lineage_hue(species_id)` and use it in the phylogeny, both map dot
  paths and a new `.swatch` at the start of each species row. The table keeps its columns and
  ids; the swatch is the only markup change, and one CSS rule sizes it like a small dot. A test
  stages two species and asserts the table carries exactly the hues the map formula produces.
- **Consequences**: Version 1.2.9 (this also records the version bump that ADR-027 described but
  the commit missed; `--version` now reports 1.2.9). The table, map and phylogeny read from one
  helper, so a future palette change cannot drift between them. 1 new test (209 to 210). No
  payload, save-format or determinism change.

### ADR-029: Malformed saves are refused as SaveError, not escaped exceptions
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: `loads` and `load_from` wrapped `KeyError`, `TypeError` and `ValueError` from the
  verified decoder, but a malformed shape can raise other exceptions. A 3,000-case mutation fuzz
  against a valid save found one: a float `fossil.traces` raised `AttributeError: 'float' object
  has no attribute 'items'`. Through `/load` this closed the handler connection
  (`net::ERR_EMPTY_RESPONSE`, toast `Failed to fetch`) instead of returning the documented 400
  with Why/Fix; a non-finite `tick` had the same class of gap via `OverflowError`.
- **Decision**: Add `AttributeError`, `IndexError` and `OverflowError` to the decode catches in
  `save.loads` and in both the primary and backup paths of `load_from`, and validate the fossil
  layer shapes up front so a non-object `traces` or non-list `events` reports
  `fossil traces must be an object` / `fossil events must be a list`. Valid saves, the save
  format and determinism are unchanged.
- **Consequences**: Version 1.2.10. The 3,000-case fuzz now escapes zero exceptions; the same
  malformed upload answers 400 JSON and leaves the world at tick 500/108 creatures, with the
  toast `the JSON is not a valid Primordia save (fossil traces must be an object)` instead of
  `Failed to fetch`. 4 new tests (210 to 214) cover text loads, file loads with quarantine and
  the HTTP refusal.

### ADR-030: The map and ecology charts share the left column
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: At 1440x900 the map panel ended at y=503 while the right-hand god/species/fossil
  column ran to y=754, leaving 251 px of unused left-column space; the ecology trends panel
  began at y=754 and only 146 px of it was visible in the first viewport, so the headline charts
  were cut off beside empty space.
- **Decision**: Wrap the map panel and the trends panel in a `.main-column` flex column inside
  the existing `.layout` grid; the god/species/fossil side column stays where it was and the
  phylogeny panel follows the layout. The map keeps its max-content width, the trends panel is
  capped at 100%, and the responsive breakpoints still collapse the grid to one column.
- **Consequences**: Version 1.2.11. The trends panel moves from y=754 to y=517 and its visible
  height in a 1440x900 viewport grows from 146 px to 383 px; a 390x844 check still reports no
  page-level horizontal overflow. 1 structural guard test (214 to 215). No payload, save or
  engine change.

### ADR-031: The map carries a legend for food, water and lineage dots
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The map used a green food gradient, dark-blue water and lineage-coloured dots,
  but the page never explained them. A first-time viewer had to infer the encoding, while the
  README carried the only key.
- **Decision**: Add a small legend under the map inside the map panel: a green gradient swatch
  for food, a dark-blue swatch for water, a round lineage dot, and a hint that hovering a tile
  shows its stock and species mix. The species table and map hues stay the existing
  `lineage_hue` values; one CSS block sizes the legend swatches.
- **Consequences**: Version 1.2.12. The legend adds 26 px to the map panel; the trends panel
  moves from y=517 to y=543 but still shows 357 px in a 1440x900 viewport, above the fold. 1 new
  test (215 to 216). No payload, save or engine change.

### ADR-032: The dashboard names the lineage closest to speciation
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The CLI has reported `closest to speciation: species ... at drift ... of ...` for
  several versions, but the observatory only showed each row's raw drift and near count. An
  operator had to scan the species table and divide by the threshold to learn which lineage was
  about to split, even though speciation is the sandbox's headline mechanic.
- **Decision**: Add `_closest_lineage_line(engine, payload)` under the mean-traits line. It picks
  the row with the CLI's `(mean_drift, -id)` tie-break, formats the share with the same `.0%`
  rule, reports the near count, and falls back to `no positive threshold` when the registry
  distance is zero or negative. The line reads only the already-rounded payload rows; no data,
  save or engine change.
- **Consequences**: Version 1.2.13. At seed 7/tick 500 the dashboard reads `closest to
  speciation: species 1 at drift 0.111 of 0.18 (62%), 10 near the threshold`, matching the CLI.
  The line adds 24 px, leaving the trends panel at y=567 with 333 px still in a 1440x900
  viewport. 2 new tests (216 to 218) cover the populated line and the zero-threshold fallback.

### ADR-033: The cull share excludes zero and invalid fields are visibly marked
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The cull form accepted `share=0` (`min="0"`), but `shocks._check_share` requires
  `0 < share <= 1`, so a browser submit reached the server and returned 400 `share must be
  greater than 0 and at most 1`. The ice-age and radiation fields already used `min="0.05"`;
  the cull field was the odd one out, and no input showed an invalid state before submission.
- **Decision**: Set the cull minimum to 0.05 and add an `input:invalid` rule (red border,
  dark-red background) in both the static stylesheet and the inline fallback style, so an
  out-of-range number is visibly marked and the browser blocks submission with its native
  validation message. The server check stays as the authoritative boundary. Tests assert every
  rendered `share` field has a positive minimum, the invalid styling exists, and a zero-share
  HTTP post is still refused.
- **Consequences**: Version 1.2.14. Before: a zero share submitted and produced a 400 toast plus
  a console 400. After: `rangeUnderflow` is true, the native message asks for at least 0.05, the
  border is `rgb(155, 44, 44)`, no request leaves the page, and the world stays at tick 500/108.
  A valid 0.25 cull still runs (27 creatures, population 108 to 81). 3 new tests (218 to 221).

### ADR-034: The load notice names the loaded world's seed and dimensions
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: `/load` replaced the session with a verified save and answered
  `save opened: tick ..., N creatures, M lineages`, but the seed and grid size - the identity of
  a Primordia world - were missing. After opening a save the operator could not tell which world
  had been loaded without reading the file.
- **Decision**: Add `seed`, `width` and `height` to the `/load` JSON response and put them at the
  front of the notice (`save opened: seed 7, 36x18, tick 500, ...`). The values come from the
  freshly loaded engine; all existing keys and the save format are unchanged.
- **Consequences**: Version 1.2.15. A seed-7 36x18 tick-500/108-creature save opened in a fresh
  seed-3 tick-0/60 session now reports the exact identity, tick and population; 1 new test
  (221 to 222).

### ADR-035: Loaded-save charts name the tick where their history starts
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: A save opened at tick 500 starts a fresh session history with one point, so both
  chart builders took their single-point branch and rendered "Step the world to watch population
  trends unfold" / "Step the world to watch trait evolution unfold" - the fresh-world prompt - at
  tick 500. The screenshot of the loaded world showed the contradiction.
- **Decision**: Add `_history_note(history, fresh, loaded)` and use it in both chart builders.
  When the first point's tick is greater than zero the note reads
  `history starts at tick N; step the world to record population trends` (or trait trends);
  at tick 0 the original fresh-world prompt is unchanged. SVG geometry, data and history remain
  untouched.
- **Consequences**: Version 1.2.16. A seed-7 tick-500 save opened in a fresh session now explains
  that history starts at tick 500, while a fresh tick-0 world keeps the old prompt. 2 new tests
  (222 to 224) cover the loaded and fresh single-point cases.

### ADR-036: Single-point chart notes sit beside the data markers
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: Both single-point chart branches placed the empty-history note and the population,
  species or trait markers at the same `x0 + pw/2` column. Once the loaded-history copy grew to
  `history starts at tick 500; step the world to record population trends`, it crossed the
  species dot, as visible in the Cycle 16 loaded-save screenshot.
- **Decision**: In both chart builders, left-align the single-point note at `x0 + 10` and place
  the single-point markers at `x0 + pw * 0.92`. The note and markers no longer share a column;
  the fresh-world prompt and loaded-history copy keep their existing wording, and the SVG
  geometry/data are otherwise unchanged.
- **Consequences**: Version 1.2.17. The loaded save at tick 500 now shows the caption on the
  left and the population/species dots at the right edge with no crossing; the trait chart uses
  the same layout. 1 new test (224 to 225) asserts the note is start-anchored and the markers
  no longer use `cx="340.0"`.

### ADR-037: Single-point trait markers fan apart
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: ADR-036 moved the single-point markers to the right edge, but the trait chart's
  five markers all stayed at the same `cx=583.6`. In the seed-7 loaded save, diet (`cy=146`) and
  speed (`cy=152.2`) were 6.2 px apart with radius 4, so one marker partially hid the other;
  the same column also made the five trait values harder to read as a group.
- **Decision**: Fan the single-point trait markers by 14 px around the marker column using their
  legend order (`dot_x + (index - 2) * 14`), giving the five traits distinct x positions from
  555.6 to 611.6. The note, legend, trait data, population/species markers and chart geometry
  are otherwise unchanged.
- **Consequences**: Version 1.2.18. The loaded save now shows five distinct trait markers, with
  the note clear on the left; the population/species charts keep their two-marker layout. 1 new
  test (225 to 226) asserts five distinct `cx` values. The trait panel pair also confirms the
  Cycle 17 note separation on the same save.

### ADR-038: Extinction rows resolve the lineage's recorded ancestor
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: `FossilRecord.census` writes extinction events with `ancestor=0` because it only
  receives counts, while the registry still knows the extinct lineage's ancestor. The dashboard,
  `/state.json` and the shell's `fossil` listing all showed `ancestor -` for extinctions; at
  seed-7 tick-3000 the registry knows sp 31 -> 25, sp 20 -> 8 and sp 7 -> 1, but every extinction
  row read `-`.
- **Decision**: Add `SpeciesRegistry.ancestor_of(species_id)` (0 for the founder or an unknown
  id). `state_payload` keeps the event's own ancestor when present and otherwise resolves it
  through the registry; the dashboard renders the resolved payload, and `cli._print_fossil`
  does the same resolution. The raw fossil event and save format are unchanged.
- **Consequences**: Version 1.2.19. The seed-7 tick-3000 fossil panel now shows sp 31 -> 25,
  sp 20 -> 8 and sp 7 -> 1 instead of `-`; a founder extinction (sp 1) correctly stays `-`.
  `/state.json` and the shell agree with the dashboard. 3 new tests (226 to 229) cover the
  registry helper, the payload/dashboard resolution and the CLI listing.

### ADR-039: The map keeps the latest meteor or bloom outlined
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: Meteor and bloom change the food layer and the population, but their only
  feedback was the transient toast; after it faded the map showed the burned patch but no
  indication of the disc that caused it. Stepping or playing made the event even harder to
  relate to the map.
- **Decision**: The session keeps `last_shock` for spatial shocks (`action`, `x`, `y`,
  `radius`). `_map_html` adds a `shock-meteor` or `shock-bloom` class to every land tile inside
  the Euclidean disc and appends `· last meteor/bloom` to the tile title; the outline is a red or
  green inset ring. Any other shock clears it, and `/new` and `/load` clear it as they replace
  the world. The marker is session-only; the save format and engine state are unchanged.
- **Consequences**: Version 1.2.20. A seed-7 tick-500 meteor at (18,9) radius 2 highlights 11
  land tiles and the outline persists through 8 ticks of play. 2 new tests (229 to 231) cover
  the disc tiles and the clear-on-next-shock behaviour.

### ADR-040: The map legend keys the meteor/bloom outline
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: ADR-039 added red and green inset rings for the latest meteor or bloom, but the
  map legend still listed only food, water and lineage dots. A player seeing the rings had no
  on-page key for what they meant.
- **Decision**: Add one legend entry with a split red/green swatch and the label
  `last meteor / bloom` (CSS `.legend .swatch.shock`). The existing food, water and lineage
  entries and the hover hint keep their places; no map markup, payload or save change.
- **Consequences**: Version 1.2.21. The same post-meteor map at seed-7/tick-500 now shows the
  red disc and a legend that explains it; the legend still fits on one line at 1440 px. 1 new
  test (231 to 232).

### ADR-041: Strikes feed hunters per wound and the hunt threshold matches the carnivore split
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: Normal 3,000-tick runs ended with 0-2 carnivores. A traced 10-predator injection
  attacked 262 times in 80 ticks, drained its own energy from 45 to zero and produced no
  predator births: each strike cost 1, the victim's energy was reduced by the damage, but the
  hunter gained nothing until the kill, and the kill reward was 45% of the victim's already
  drained remainder. Separately, `HUNT_DIET_MIN` was 0.55 while the tables call diet >= 0.5 a
  carnivore, so the observed normal maximum diet (~0.51) could never hunt.
- **Decision**: `_attack` now transfers `HUNT_ENERGY_GAIN` (45%) of the energy actually removed
  by the strike to the hunter, capped by the victim's remaining energy; a hunter that cannot pay
  the strike cost still lands the damage but does not feed, preserving the suicidal-hunter
  contract. `HUNT_DIET_MIN` now equals `analytics.DIET_SPLIT` (0.5), so every creature the
  tables count as a carnivore can hunt.
- **Consequences**: Version 1.2.22. Seed-7/tick-3000 changes from 132 population / 23 species /
  2 table carnivores / 0 hunters to 69 / 12 / 11 / 11, and seed 7 holds 20 hunters at tick
  5,000; 7 of seeds 1-10 show hunters at 3,000. 3 new tests (232 to 235) cover the per-strike
  transfer, the threshold alignment and a 3,000-tick carnivore reproducer. The save format is
  unchanged; fixed-seed histories diverge by design. The predator shock can still overshoot a
  small prey base, but the normal evolutionary niche now persists.

### ADR-042: The predator shock releases a mesopredator, not a world-ending apex morph
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: ADR-041 made normal hunter lineages viable, but the shock's apex template (size
  0.85, sense 0.85, diet 0.85, fecundity 0.30) overhunted: seed 7 at tick 500, ten injected
  predators left 3 creatures and one species by tick 1000; injections of 3, 5, 8 and 10 all
  ended in extinction by tick 1000. The shock was a world-ending button rather than a viable
  predator introduction.
- **Decision**: Rebuild `HUNTER_TRAITS` as a mesopredator: size 0.65, speed 0.30, metabolism
  0.60, diet 0.70, sense 0.55, aggression 0.85, social 0.40, fecundity 0.12, lifespan 0.60,
  curiosity 0.50. The shock's function, count bounds, form and default count (10) are unchanged;
  normal evolution and the hunt economy are untouched.
- **Consequences**: Version 1.2.23. The same seed-7 tick-500 injection with 10 predators now
  reaches tick 1000 with population 83, 3 species and 10 carnivores, versus 3/1/3 before; a
  played run at tick 1008 kept all 83 and 10 carnivores. A 20-predator injection also stays
  viable. 1 new test (235 to 236) asserts the prey base stays above 40 with at least one hunter;
  save format and normal-run dynamics are unchanged.

### ADR-043: The header names the active world's seed and grid size
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: A Primordia run is identified by its seed and grid size; the save file, the
  `/new` notice and the `/load` notice all carry them, but the main view showed neither. After
  **New world** or **Open save**, an operator could not verify which world the observatory was
  actually rendering without opening the JSON payload or the save file.
- **Decision**: Add `seed` to `state_payload` as an additive key and render a
  `seed N · WxH` pill in the server-rendered top bar beside the brand. Both `/new` and `/load`
  reload the page, so the server-rendered label is always the authoritative identity; no new
  session state or polling is introduced.
- **Consequences**: Version 1.2.24. The header and `/state.json` agree on the active identity;
  the pill updates from seed 7/36x18 to seed 99/24x12 after a New world in a played run. 2 new
  tests (236 to 238) cover the payload key and the header label. The save format and simulation
  are unchanged.

### ADR-044: A radiation burst applies a storm of mutations, not one child mutation
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The radiation burst advertised "mutations and speciation", but it called
  `mutate` exactly once per irradiated creature. One mutation round moves a genome about
  0.05 RMS, well under the 0.18 speciation distance, so the speciation half of the shock was
  usually absent: at seed 7 tick 500, shares 0.3, 0.5 and 0.8 all produced zero new species,
  and seed 3 did the same; the toast read "(0 speciations)". Rounds of 2, 4, 6 and 8 were
  probed: 4 rounds still gave seed 3 zero at share 0.3, while 6 rounds gave three new species
  on both seed 7 and seed 3.
- **Decision**: Add `RADIATION_MUTATION_ROUNDS = 6` and apply six `mutate` rounds to each
  selected creature before classifying it. The `share` bounds, selected count, report shape,
  and normal reproduction mutation remain unchanged.
- **Consequences**: Version 1.2.25. Seed 7 tick 500 at the default 0.3 now raises the registry
  from 3 to 6 species with three speciation events; after 200 stepped ticks, species 4 and 6
  still carry 2 and 3 living creatures while species 5 went extinct. Fixed-seed histories
  diverge by design once a burst fires; the save format is unchanged. 1 new test (238 to 239)
  pins the default-share speciation, and the old radiation test still passes.

### ADR-045: The fossil record explains an empty history
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: A fresh world rendered the Fossil record panel as an empty `<ol>` with no copy;
  at seed 7 tick 0 the panel contained only its heading, so an operator could not tell whether
  the silence was expected or the panel had failed to load. The test suite only rendered worlds
  with events, so the empty branch was uncovered.
- **Decision**: When the recent-event list is empty, render a muted
  `p.empty-note` ("No events yet. Speciations and extinctions will appear here as the world
  runs."); otherwise render the existing `<ol>` unchanged. Style the note with the same muted
  grey as the chart captions in both the inline fallback style and `static/app.css`.
- **Consequences**: Version 1.2.26. A fresh seed-7 tick-0 world shows the note and no console
  errors; stepping to tick 500 replaces it with the two real speciation rows at ticks 485 and
  494. 2 new tests (239 to 241) cover the empty and populated branches. The payload, save
  format and event list markup are unchanged.

### ADR-046: The New world form opens on the active world's identity
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The header names the active world's seed and size, but the New world dialog
  always opened at the hardcoded defaults 42 / 60 / 36x18. On a seed-99 / 24x12 world the
  dialog contradicted both the header and the "same seed, same history" hint, and restarting
  or branching the current world required retyping its identity.
- **Decision**: Render `engine.seed`, `engine.config.width` and `engine.config.height` into the
  dialog's seed, width and height inputs. The founders field stays at its documented default
  (the engine does not store the founder count), and the server's `/new` request defaults are
  unchanged, so non-JS and empty-field posts behave as before.
- **Consequences**: Version 1.2.27. On a seed-99 / 24x12 world the dialog now opens at
  99 / 60 / 24x12; submitting it unchanged restarts seed 99 / 24x12 at tick 0, then plays to
  tick 12. 1 new test (241 to 242) pins the prefill. The payload, save format and `/new`
  contract are unchanged.

### ADR-047: The save action names the world it captures
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: `/save` downloaded `primordia-{tick}.json`, which names neither the seed nor
  the grid. Saves from different worlds collided in the downloads folder, and clicking save
  gave no in-page confirmation of which world or tick had been captured. At seed 99 / 24x12
  tick 12 the download was `primordia-12.json` and no toast appeared.
- **Decision**: Name the download
  `primordia-seed{seed}-{width}x{height}-tick{tick}.json`, reading the identity under the
  existing lock. On a save-link click, show a toast
  (`save: seed N · WxH at tick T`) built from the header pill and the live tick, while the
  browser download proceeds. The save JSON and the `/load` contract are unchanged.
- **Consequences**: Version 1.2.28. The seed-99 / 24x12 tick-12 fixture downloads
  `primordia-seed99-24x12-tick12.json` and shows the matching toast. At tick 22 the download
  is `primordia-seed99-24x12-tick22.json`; opening it restores seed 99 / 24x12 / tick 22 with
  81 creatures, then plays to tick 34. 2 new tests (242 to 244) cover the filename and the
  save-toast source guard. The save format is unchanged.

### ADR-048: A positive cull share always removes at least one creature
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The cull form allows a minimum share of 0.05, but `cull` used
  `int(len(living) * share)`. On a 10-creature world that is `int(0.5) = 0`, so the button
  reported "(0 creatures)" and changed nothing; a god-mode intervention that silently does
  nothing at its own minimum setting looks broken.
- **Decision**: When any creature is alive, use
  `doomed = max(1, int(len(living) * share))`; when the world is empty, keep `doomed = 0`.
  The share bounds, weakest-first energy/cid order, report shape and save format are unchanged.
- **Consequences**: Version 1.2.29. A 10-creature seed-7 world at share 0.05 now goes to 9 and
  the toast says 1 creature; two successive culls go 10 -> 9 -> 8 and the survivors play to
  tick 12. The existing 4-creature / 0.5 deterministic test still removes 2. 1 new test
  (244 to 245) pins the one-creature floor. The save format is unchanged.

### ADR-049: The fossil record says when it is showing only the latest 20 events
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: Seed 1 at tick 500 held 26 fossil events (23 speciations + 3 extinctions),
  but the panel rendered only the latest 20 with no count. Six events were silently hidden, so
  an operator could not tell the fossil history was truncated.
- **Decision**: Compute `total_events = speciations + extinctions` from the monotonic counters.
  When it exceeds `RECENT_EVENTS`, render a muted `p.event-count` reading
  `latest 20 of N events` above the event list; when every event fits, render no caption. The
  empty-world note, event order and 20-row window are unchanged.
- **Consequences**: Version 1.2.30. The seed-1 tick-500 save shows `latest 20 of 26 events`;
  stepping to tick 600 raises the caption to 27, and playing to tick 612 raises it to 28, while
  the list stays at 20 rows. 2 new tests (245 to 247) cover the truncated and complete branches.
  The payload and save format are unchanged.

### ADR-050: The dashboard explains a dead world and names its recovery paths
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: After the last creature died, the dashboard showed population 0 and a species
  table with only its header row, but no message. The world looked broken, and the two ways to
  recover (start a new world or introduce near-clones) were invisible unless the operator knew
  the god-mode forms.
- **Decision**: When `population == 0`, render a red `p.dead-world` notice above the meter
  reading "No living creatures remain." and, when the registry is non-empty, "Start a new
  world, or introduce near-clones to revive the ancestral lineage."; a world with no registry
  says "Start a new world to begin again." The engine, payload and save format are unchanged.
- **Consequences**: Version 1.2.31. Culling the only creature on a seed-7 one-creature save
  shows the notice; introducing three near-clones clears it, restores population 3, and the
  revived world plays to tick 12 with zero console errors. 2 new tests (247 to 249) cover the
  dead and alive branches. The save format is unchanged.

### ADR-051: Map tiles outline the tile under the cursor
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The map legend tells the operator to hover a tile for its stock and species mix,
  but the only feedback was the browser's delayed native title tooltip. On a dense 36x18 grid
  the tile under the cursor was not visually marked, so the tooltip's target was ambiguous.
- **Decision**: Add a CSS-only hover state: a 1px `#d7e0ea` inset outline (`outline-offset:
  -1px`) and a brighter glow on the tile's lineage dot. `outline` is used instead of
  `box-shadow` so the meteor/bloom shock outlines survive. The map markup, payload and save
  format are unchanged.
- **Consequences**: Version 1.2.32. On the seed-7 tick-500 map the first creature tile (14,0)
  reports no outline before and `solid 1px` after; a three-tile sweep (14,0), (18,0), (20,0)
  keeps exactly one tile hovered with the correct title each time. 1 new test (249 to 250)
  guards the CSS tokens. The save format is unchanged.

### ADR-052: The New world action keeps its confirmation notice
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The JS New world path showed a toast and then immediately navigated to
  `/?play=1`, so the toast was destroyed by the reload. The non-JS `/new` redirect and the
  **Open save** path both carry `notice=` through the reload, leaving the primary UI path
  inconsistent: after a new world the header changed but no confirmation remained.
- **Decision**: In `createWorld`, compute the notice, show the immediate toast, and navigate to
  `/?play=1&notice=<encoded notice>`, matching `openSave`. The `/new` endpoint, payload and save
  format are unchanged.
- **Consequences**: Version 1.2.33. After creating seed 99 / 24x12 / 60 founders, the page keeps
  the green `new world: seed 99, 60 founders, 24x12` notice above the meter, shows the matching
  header and tick 0, and plays to tick 12. 1 new test (250 to 251) pins the notice in the
  `createWorld` block. The save format is unchanged.

### ADR-053: The ecology charts keep their reading width on a phone
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The population and trait SVGs carried an inline `max-width:100%` plus a shared
  CSS clamp. At a 390x844 viewport the 680px chart was squeezed to 334px, its labels rendered
  at 7px, and `.chart-scroll` had no overflow to pan (`scrollWidth == clientWidth == 334`), so a
  phone viewer could not read the chart.
- **Decision**: Remove the inline `max-width:100%` from both chart SVGs and add
  `.chart-svg { max-width: none; }` inside the existing `@media (max-width: 980px)` block. The
  shared desktop `max-width:100%` rule stays, so desktop behavior is unchanged; at narrow
  widths the 680px chart overflows and the existing `.chart-scroll` pans. The phylogeny SVG is
  unchanged.
- **Consequences**: Version 1.2.34. At 390x844 the charts now render at 680x201 with 14px
  labels and `scrollWidth 680 > clientWidth 334`; the played +100 to tick 600 scrolls the
  container to 346. 1 new test (251 to 252) pins the inline/CSS width contract. The payload and
  save format are unchanged.

### ADR-054: The bloom form exposes its share
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The `/god/bloom` form sent only `x`, `y` and `radius`, while `shocks.bloom`
  and `_apply_god` already accepted a `share` with a default of 1.0. The cull, ice-age and
  radiation forms all exposed their share, so a partial bloom was possible through the API but
  invisible in the primary UI.
- **Decision**: Add `_number_field("share", "1", "0.05", 1, "0.05")` to the bloom form. The
  default of 1 preserves the previous full-bloom behavior; the shock, payload and save format
  are unchanged. The god-mode inventory guards now expect 12 inputs and 4 share fields.
- **Consequences**: Version 1.2.35. A 20% bloom at the default radius adds 10.0 food across
  5 tiles (2.0 per tile, exactly 20% of the 10.0 cap), and its toast reads
  `bloom: share 0.2 radius 1 at (18, 9) (5 tiles, 0 creatures)`; the world then plays to tick
  512. 1 new test (252 to 253) pins the bloom-form share, with the two inventory guards updated
  for the new field. The save format is unchanged.

### ADR-055: The phylogeny keeps its reading width on a phone
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The shared `.chart-svg, .tree-svg { max-width:100%; height:auto; }` rule
  clamped the phylogeny at narrow widths. At 390x844 the seed-1 tick-500 tree shrank to
  334x364 with 8px labels, and `.tree-container` had no overflow to pan, even though it already
  had `overflow-x:auto`.
- **Decision**: Add `.tree-svg { max-width: none; }` inside the existing
  `@media (max-width: 980px)` block, matching the chart override. Desktop keeps the shared
  `max-width:100%` behavior; the tree markup, payload and save format are unchanged.
- **Consequences**: Version 1.2.36. At 390x844 the same tree renders at 610x666 with 14px
  labels and `scrollWidth 610 > clientWidth 334`; a played scroll reaches 276. 1 new test
  (253 to 254) pins the narrow-tree CSS contract. The before/after pair was recaptured from a
  detached HEAD worktree with identical 390x844 framing. The save format is unchanged.

### ADR-056: The founder count joins the world identity
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: `Engine.__init__` accepted `founders` but kept no record; the save payload
  had no founders key, and the New world dialog hardcoded 60. A world created with 10 founders
  could not be replayed by submitting the prefilled dialog, so "same seed, same history" was
  incomplete.
- **Decision**: Store `self.founders` on the engine; add an additive `"founders"` key to the
  save payload; have the loader default missing keys to 60 and reject anything that is not a
  non-negative whole number; prefill the dialog with
  `max(1, min(engine.founders, MAX_FOUNDERS))` so the form stays inside its browser bounds.
  `SAVE_VERSION` stays 1 and the simulation state hash is unchanged.
- **Consequences**: Version 1.2.37. The same 10-founder save opens the dialog at founders 60
  on the pre-fix build and 10 after; submitting it unchanged yields
  `new world: seed 7, 10 founders, 36x18`, then plays to tick 16 at population 11. 4 new tests
  (254 to 258) cover the engine field, the save round trip, the 60 default for old saves and
  the dialog prefill. Old saves remain readable; new saves carry one extra integer.

### ADR-057: The save name and toast carry the founder count
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: After ADR-056 the founder count identifies a world, but `/save` still named the
  download `primordia-seed7-36x18-tick12.json` and the toast said only
  `save: seed 7 · 36x18 at tick 12`. Two worlds with the same seed and size but different
  founders were indistinguishable in the save name and confirmation.
- **Decision**: Name the download
  `primordia-seed{seed}-f{founders}-{width}x{height}-tick{tick}.json`; add a server-rendered
  `data-founders` attribute to the save link; append ` · N founders` to the save toast. The
  save JSON and `/load` contract are unchanged.
- **Consequences**: Version 1.2.38. The same 10-founder save at tick 12 downloads
  `primordia-seed7-f10-36x18-tick12.json` and toasts
  `save: seed 7 · 36x18 · 10 founders at tick 12`; reopening that download still pre-fills
  founders 10. 1 new test plus the filename and toast guards (258 to 259) pin the identity.
  The save format is unchanged.

### ADR-058: The save-opened notice names the founders
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: After ADR-056 and ADR-057 the founder count identifies a world on the header,
  dialog, save filename and save toast, but the `/load` notice still said only
  `save opened: seed 9, 20x12, tick 15, ...`. The last identity confirmation omitted the
  founders.
- **Decision**: Insert `{fresh.founders} founders` after the seed in the save-opened notice.
  The upload body, snapshot verification, session replacement and save format are unchanged.
- **Consequences**: Version 1.2.39. The same 12-founder save now reads
  `save opened: seed 9, 12 founders, 20x12, tick 15, 16 creatures, 1 lineages`; the New world
  dialog after loading still prefills founders 12. 1 new test (259 to 260) pins the notice.
  The save format is unchanged.

### ADR-059: The header pill names the full world identity
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The header pill still showed only `seed 9 · 20x12` after founders became part
  of the world identity in Cycles 37-39. Adding founders would have duplicated them in the save
  toast, because the toast read the whole pill and separately appended `data-founders`.
- **Decision**: Render `seed {seed} · {founders} founders · {width}x{height}` in the header and
  update its title. Remove the save link's `data-founders` attribute and the toast's separate
  founder append; the toast now reads the header as the single identity text. The save filename
  keeps its `fN` segment, and the save JSON and `/load` contract are unchanged.
- **Consequences**: Version 1.2.40. The same 12-founder save now shows
  `seed 9 · 12 founders · 20x12`; the save toast reads
  `save: seed 9 · 12 founders · 20x12 at tick 15` with no duplication, the filename remains
  `primordia-seed9-f12-20x12-tick15.json`, and the dialog still prefills founders 12. The
  save-link data test was replaced by a header-founder test; the suite stays at 260.

### ADR-060: Phylogeny nodes glow under the cursor
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The interactive cladogram's nodes expose rich title metadata, but the only hover
  feedback was the browser's delayed native tooltip. On the 610px seed-1 tree the small circles
  gave no visible target, unlike the map tiles that gained a hover ring in ADR-051.
- **Decision**: Add CSS-only hover styling: `.node:hover circle` uses a `#63b3ed` stroke at
  2.5px plus a `drop-shadow` glow, and `.node:hover text` turns white; `.node` uses a help
  cursor. The tree markup, payload and save format are unchanged.
- **Consequences**: Version 1.2.41. On the seed-1 tick-500 tree the first node changes from a
  white 1.5px stroke with `#d7e0ea` text to a cyan 2.5px glow with white text; a played sweep
  over Species 1, 2 and 3 keeps exactly one hovered node. 1 new test (260 to 261) pins the CSS
  tokens. The save format is unchanged.

### ADR-061: The species table sorts by its analysis columns
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The species table always ordered rows by living count then id. Drift,
  near-threshold count, peak and birth tick were visible but could not drive the order, so the
  operator could not inspect the speciation distribution without scanning every row; the
  closest-lineage line named only the single maximum.
- **Decision**: Accept a validated `?sort=` key (`id`, `alive`, `peak`, `drift`, `near` or
  `born`; default `alive`, unknown keys fall back to `alive`). Render the sortable headers as
  links, mark the active column with `aria-sort` and an arrow, carry the key in the body's
  `data-sort`, and have `app.js` append it to every `/live` request so live steps and play keep
  the order. The payload and save format are unchanged.
- **Consequences**: Version 1.2.42. On the seed-1 tick-500 save the default alive order starts
  with species 1 (43 alive), while `?sort=drift` starts with species 16 at drift 0.168; a played
  drift → near → +100 sequence reaches tick 600 with `near ▼` still active, the first row at 11
  near-threshold creatures and 23 rows. 2 new tests (261 to 263) pin the helper and the header
  markup. The save format is unchanged.

### ADR-062: Phylogeny nodes are keyboard-focusable
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The phylogeny nodes exposed rich title metadata on mouse hover, but they were
  absent from the tab order and had no focus style. A keyboard user could not reach or see the
  selected lineage, even though the tree has only 24 nodes.
- **Decision**: Add `tabindex="0"` to each `<g class="node ...">` and extend the existing cyan
  hover rules to `:focus-visible`; `.node:focus-visible` drops the default outline because the
  cyan circle halo and white label are the focus indicator. The tree markup otherwise, payload
  and save format are unchanged. The map remains pointer-only.
- **Consequences**: Version 1.2.43. On the seed-1 tick-500 tree, Tab from the born sort link
  lands on `BODY` before and on `g.node-alive` Species 1 (cyan 2.5px, white label) after; a
  played two-Tab sequence reaches Species 1 and Species 2. 1 new test (263 to 264) pins the
  markup and CSS. The save format is unchanged.

### ADR-063: The map is keyboard-inspectable
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The map is the primary visualization, but its 648 tiles were divs with hover
  titles only. A keyboard user could not inspect a tile's food and species mix, even after the
  phylogeny nodes became tab stops. Arrow keys also stepped the world because the map never
  received focus.
- **Decision**: Make the map one `role="group"` tab stop with `data-width`/`data-height`, move a
  cyan `.tile.selected` ring with the arrow keys, and report the selected tile's title in a
  polite `#map-status` live line. Delegate `focusin`/`keydown` on `#live`, prevent the map's
  arrow keys from reaching the global step shortcut, and reapply the in-memory selection after
  every `/live` fragment so steps and play keep it. The payload and save format are unchanged.
- **Consequences**: Version 1.2.44. On the seed-7 tick-500 world, Tab from the save link lands
  on an `INPUT` before and on the focused map with tile (0, 0) selected after; a played
  right/down sequence reports tile (1, 1), and after `+100` to tick 600 Tab returns to the map
  with tile (2, 1) selected. 1 new test (264 to 265) pins the markup, JS tokens and CSS. The
  save format is unchanged.

### ADR-064: Active hunters are ringed on the map
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: After ADR-063 the map was inspectable, but the predator mechanic was only
  legible in the species table's H/C column. `state_payload` sent only `[x, y, species]` per
  creature, so `_map_html` could not mark a hunter; the legend explained food, water, lineage
  dots and shock outlines only. A released predator lineage looked like any other new lineage.
- **Decision**: Add a `hunters` list to `state_payload`, filtered with the engine's existing
  `HUNT_DIET_MIN` and `HUNT_AGGRESSION_MIN` thresholds, without adding engine state. Mark the
  matching dots with `data-hunter="1"` and an orange CSS ring, including fanned mini-dots, add
  the `hunter ring` legend key, and append the hunter count to the map tile title. The save
  format, simulation and request contracts are unchanged.
- **Consequences**: Version 1.2.45. On the same seed-7 tick-500 save with ten introduced
  predators, the map before shows no hunter key or rings while the after shows ten ringed dots
  and `hunter ring`; a played predator shock and `+100` reaches tick 600 with 13 ringed hunter
  dots and an extinction event. 1 new test (265 to 266) pins the payload, marker and CSS, while
  the existing class-count test stays exact. The save format is unchanged.

### ADR-065: Web saves carry their sampled trend history
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: `/save` wrote only `dump_text(engine)`, and `/load` replaced the session history
  with one point at the loaded tick. Reopening a tick-500 download therefore lost the ecology
  charts, even though the live session had the points in memory. CLI saves and older files must
  keep loading unchanged.
- **Decision**: Add an optional `history` field to saves served by the web observatory. On
  `/load`, validate the field's shape and finite trait values, reject stale or non-monotonic
  points, and restore it only when the final point matches the loaded engine's tick, population
  and living-species count. Old, CLI or malformed saves fall back to the existing one-point
  chart. The engine state, `SAVE_VERSION`, CLI save format and request contract are unchanged.
- **Consequences**: Version 1.2.46. The same seed-7 tick-500 fixture shows one point and
  `history starts at tick 500` before, and 500 points with 7 polylines after; a played
  predator-free load, `+100` to tick 600, download and reopen keeps 500 points from tick 35 to
  600. 3 new tests (266 to 269) cover save export, load restore and stale-history fallback. The
  engine save format is unchanged.

### ADR-066: Every intervention leaves a named last-shock line
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: Meteor and bloom stored a `last_shock` radius and kept their map outline, but
  cull, introduce, predators, ice age and radiation cleared the session value. Those shocks
  left only a transient toast, so after it faded the map could not say which intervention had
  changed the world.
- **Decision**: Store the action and detail for every successful shock, and render a persistent
  `last shock: ...` line below the map legend. Keep map outlines only for the spatial meteor and
  bloom actions by guarding `_map_html` on the action and retaining their radius fields. The
  save format, engine state and request contract are unchanged.
- **Consequences**: Version 1.2.47. On the same seed-7 tick-500 save, an ice age leaves no map
  outline in either build but adds `last shock: ice age (share 0.5)` after; a played ice age,
  `+100` to tick 600 and cull changes the line to `last shock: cull (share 0.25)`. 2 new tests
  (269 to 271) cover the line and the no-outline path. The save format is unchanged.

### ADR-067: Successful hunts are counted in the meter and saves
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: Hunter rings made active predators visible, but a successful attack only reduced
  the population. Neither the engine, `/state.json`, nor the save kept a kill count, so combat
  had no aggregate feedback and a predator shock could not be measured.
- **Decision**: Add `Engine.kills`, incremented only when `_attack` kills its target. Include the
  counter in the snapshot hash and save data, defaulting old/CLI saves to zero and rejecting
  negative or non-integer saved values. Expose it as `state_payload["kills"]` and add a `kills`
  meter stat before `tick`, leaving the existing app.js speciations/extinctions indices intact.
  The save version and request contract are unchanged.
- **Consequences**: Version 1.2.48. On the same seed-7 predator save at tick 700, the meter before
  ends at extinctions/tick while after adds `89 kills`; a played predator shock and `+100` to
  tick 600 records 43 kills, and save/reopen keeps 43. 4 new tests (271 to 275) cover payload,
  meter, round trip and old-save default; the staged predator test also checks the increment.
  The save format gains only the optional counter.

### ADR-068: The population chart labels both y-axes
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The population chart draws a green population series against the left y-axis and
  a teal species series against the right y-axis. The top legend named the series by colour, but
  neither axis had a label, leaving readers to infer which scale belonged to which series.
- **Decision**: Add small `population` (left) and `species` (right) labels at the bottom of the
  population SVG, coloured to match the series and tagged with the `axis-label` class. The trait
  chart, payload, save format and layout width are unchanged.
- **Consequences**: Version 1.2.49. On the same pre-rolled seed-7 tick-500 chart, before has no
  axis labels while after shows both beneath the 0—500 tick labels; a played `+100` to tick 600
  keeps them. 1 new test (275 to 276) pins both labels. The save format is unchanged.

### ADR-069: The save toast names the kill count
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: Web saves now carry `kills`, but the `/save` toast still named only the seed,
  founders, size and tick. The meter had no stable selector for the value either, so a player
  downloading a combat run got no confirmation that its kill record was included.
- **Decision**: Tag the kills meter stat with `data-stat="kills"`, have the save click handler
  read that value, and append ` · N kills` to the existing toast. The save filename, JSON schema
  and request contract are unchanged.
- **Consequences**: Version 1.2.50. On the same seed-7 tick-700 save, before the toast ends at
  `tick 700`; after it ends at `tick 700 · 89 kills`. A played save click reports the same toast
  and the downloaded JSON carries `kills: 89`. 1 new test (276 to 277) pins the selector and JS.
  The save format is unchanged.

### ADR-070: The map legend hint names keyboard focus
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The map became a focusable, arrow-inspectable grid in ADR-063, but its visible
  legend hint still said only `hover a tile for its stock and species mix`, contradicting the
  primary affordance.
- **Decision**: Change the hint to `hover or focus a tile for its stock and species mix`. Keep
  the map status line, ARIA label, focus ring, tile selection and pointer hover unchanged.
- **Consequences**: Version 1.2.51. The same seed-7 tick-500 map shows the hover-only hint before
  and the hover-or-focus hint after; a played Tab-to-map, arrow and `+100` run reaches (2,1) at
  tick 600 with the new hint. 1 new test (277 to 278) pins the wording. The payload and save
  format are unchanged.

### ADR-071: The map marks the last successful kill
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The meter counted 89 kills in a predator run, but the map had no spatial record
  of a successful hunt. `Engine.kills` was aggregate, `state_payload` exposed no kill location,
  and `_map_html` could mark hunters and shocks but not kills.
- **Decision**: Add optional `Engine.last_kill = (x, y, tick)`, set only when `_attack` kills.
  Include it in the snapshot hash and save data (old saves default to None); validate three
  whole numbers, world bounds and `0 <= tick <= engine.tick` on load. Expose it in
  `state_payload`, mark its map tile with a red `.last-kill` ring and title
  `last kill at tick T`, and add a `last kill` legend key. `SAVE_VERSION` and the request
  contract are unchanged.
- **Consequences**: Version 1.2.52. On the same seed-7 tick-700 predator save, before has no
  marker or legend key; after marks (6,5) at tick 694. A played predator run and `+100` marks
  (31,16) at tick 599. 3 new tests (278 to 281) cover payload/map, save round trip and old-save
  default; the staged predator test also checks the coordinate. The save format gains only the
  optional field.

### ADR-072: The species table sorts by carnivore count
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The species table showed each lineage's `H/C` diet split, but the diet header
  was plain text. After hunters, kills and the last-kill ring became visible, finding the
  predator lineage still meant scanning every diet cell; the available sort keys were id,
  alive, peak, drift, near and born only.
- **Decision**: Add a `carn` sort key, render the diet header as a sort link, and order rows by
  carnivore count descending with id breaking ties. Keep the existing body `data-sort` and
  `/live` sort propagation, `aria-sort` marking and arrow. The payload, save format and
  simulation are unchanged.
- **Consequences**: Version 1.2.53. On the same seed-7 tick-500 hunter save, `?sort=carn`
  before is ignored (alive first, species 1 at 105H/0C) while after marks `diet ▼` and puts
  species 4 (0H/10C) first; a played diet sort and `+100` keeps species 4 at the top with 16
  carnivores at tick 600. 1 new test (281 to 282) pins the helper and header. The save format is
  unchanged.

### ADR-073: New worlds offer scale presets
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The New world dialog exposed only raw seed, founder, width and height inputs. A
  player had to know the simulation's scale trade-offs to choose a starter world.
- **Decision**: Add named `small pond` (20 founders, 16x10), `standard` (60, 36x18) and
  `frontier` (100, 60x30) buttons carrying data attributes; a delegated click handler fills the
  existing founder/width/height inputs and leaves the seed untouched. Add compact preset styling.
  The server, request contract and save format are unchanged.
- **Consequences**: Version 1.2.54. The dialog before has no presets; after offers all three.
  A played sequence fills 20/16/10, 60/36/18 and 100/60/30, then starts
  `seed 7 · 100 founders · 60x30` at tick 0. 1 new test (282 to 283) pins the markup and JS.
  The save format is unchanged.

### ADR-074: The last-shock line names its tick
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The persistent last-shock line named the action and detail, but not when it
  happened. After 100 steps an ice age from tick 500 still looked current.
- **Decision**: Store the current engine tick in the session `last_shock` and append
  ` at tick T` in `_last_shock_line` when a tick is present. Direct fixtures without a tick keep
  the old text; map outlines, payload, save format and toast behavior are unchanged.
- **Consequences**: Version 1.2.55. On the same seed-7 ice-age state, before shows
  `last shock: ice age (share 0.5)` and after adds `at tick 500`; a played ice age → `+100` → cull
  shows tick 500 then `last shock: cull (share 0.25) at tick 600`. 1 new test (283 to 284) pins
  the timestamp. The save format is unchanged.

### ADR-075: The Open save notice names the loaded kills
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The save toast and saved JSON named kills, but the Open save notice named only
  seed, founders, size, tick, creatures and lineages. Reopening a combat save lost that identity
  confirmation.
- **Decision**: Insert `{fresh.kills} kills` into the `save opened:` notice between tick and
  creatures. Save validation, schema, filename and the old notice fragments stay unchanged.
- **Consequences**: Version 1.2.56. The same seed-7 tick-700 save with 89 kills shows
  `tick 700, 60 creatures, 4 lineages` before and inserts `89 kills` after; the played file-input
  load reports the same notice at tick 700. 1 new test (284 to 285) pins the notice. The save
  format is unchanged.

### ADR-076: Ice ages frost the map until the next shock
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: Ice age was named in the timestamped last-shock line, but the map itself had no
  persistent frost cue; only the food shading darkened. The map panel looked the same as after
  any other non-spatial shock.
- **Decision**: Add `data-shock` to the map panel from the existing session `last_shock` and a
  frost-blue ring on the map for `ice_age`. Any next shock updates the attribute, so the ring
  clears naturally; no payload, engine or save change.
- **Consequences**: Version 1.2.57. On the same seed-7 ice-age state, before has no
  `data-shock` or shadow; after has `data-shock="ice_age"` and the blue shadow. A played ice age,
  `+100` keeps the frost, then cull changes the attribute to `cull` and clears the shadow. 1 new
  test (285 to 286) pins the data/CSS path. The save format is unchanged.

### ADR-077: Kills are attributed to the hunter lineage
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: Global kills and the last-kill ring showed that hunting worked, but the species
  table named each lineage's H/C split without a kill count. A player could identify a hunter
  lineage but not which lineage actually made the kills.
- **Decision**: Add `Engine.kill_counts`, keyed by the hunter's species and incremented only on a
  kill. Include it in the snapshot hash and save (old saves default to an empty mapping),
  validate species keys/counts on load, expose the value on each species payload row, and add a
  `kills` table column after diet. The table does not sort by kills; `SAVE_VERSION` and requests
  are unchanged.
- **Consequences**: Version 1.2.58. On the same seed-7 tick-700 predator save, before has no
  kills column and after shows species 4 at 89; a fresh predator `+100` run shows species 4 at
  43 kills at tick 600. 3 new tests (286 to 289) cover payload/table, save round trip and
  old-save empty. The save format gains only the optional mapping.

### ADR-078: The preset that filled the form stays visibly pressed
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The New world presets filled founders/width/height but never showed which preset
  was active. After a click the fields could be a preset or a manual edit, and the dialog gave
  no visual answer.
- **Decision**: Give all three preset buttons `aria-pressed="false"`. A preset click sets exactly
  that button to `aria-pressed="true"` and fills the fields; any `input` event on the start form
  clears all three to `false`. Style `[aria-pressed="true"]` with the green action colour. No
  server, payload, save or request change.
- **Consequences**: Version 1.2.59. On the same seed-7 dialog with 60/36/18, before has no
  pressed attribute and after selecting `standard` shows `standard:true` with a green button;
  a played run selects small pond, standard and frontier in turn and starts frontier at
  100 founders/60x30. 1 new test (289 to 290) pins the markup/JS path. The save format is
  unchanged.

### ADR-079: The opt-in sound preference survives navigation
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The audio cue layer was opt-in, but `soundOn` started as a hard-coded `false`
  and nothing was stored. A player who enabled sound lost it on every reload, including the
  reload that follows New world and Open save, and the next Play emitted no cue.
- **Decision**: Persist the preference in `localStorage` under `primordia-sound`, read it during
  startup, and write it on every toggle. Both calls sit in `try/catch` so blocked storage falls
  back to off for the page. The default with no stored value stays off.
- **Consequences**: Version 1.2.60. On the same seed-7 tick-500 save, before has `Sound off`
  after a reload and Play emits 0 oscillators; after has `Sound on` after the reload and Play
  emits 2. The value is a client preference only; the save format, server and requests are
  unchanged. 1 new test (290 to 291) pins the storage key, read/write calls and initialization.

### ADR-080: Tile inspection names the temperature
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The map title reported food or water, the creature stack, the last kill and the
  last meteor/bloom, but never `world.temperature`. That field drives the per-tick
  `TEMPERATURE_MISMATCH_COST` against `thermophily`, so a player inspecting a tile could not
  see the environmental cost the creatures were paying.
- **Decision**: Append ` · temp {temperature:.2f}` to every land and water tile title and name
  temperature in the legend hint. The title already feeds the keyboard/hover status line, so
  the server-rendered markup carries the value with no JS, payload, save or request change.
- **Consequences**: Version 1.2.61. On the same seed-7 tick-500 save, tile (5, 0) reads
  `food 6.48` before and `food 6.48 · temp 0.29` after; the played `+100` reaches tick 600 and
  a water tile reads `temp 0.36`. 1 new test (291 to 292) pins both branches and the legend
  hint. The save format is unchanged.

### ADR-081: Web saves keep the last intervention
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: A web save carried the sampled trend history but not the session's last shock.
  `/load` explicitly reset `last_shock` to `None`, so saving after an ice age and reopening the
  file removed both the `last shock: ice age ...` line and the `data-shock="ice_age"` frost ring.
  The save already tolerates the web-only `history` key, so the layer existed.
- **Decision**: Write the optional `last_shock` beside `history` in web saves and restore it on
  `/load` through `_last_shock_from_save`, which accepts only known shock actions, a string
  detail, an optional non-negative integer tick, and in-bounds integer x/y/radius for
  meteor/bloom. Invalid or absent metadata becomes `None`; old saves and CLI saves are
  unchanged, and older builds ignore the extra key. `SAVE_VERSION` and the engine save schema
  do not change.
- **Consequences**: Version 1.2.62. The same fixed-built ice-age save loaded in the pre-fix
  build shows `shock: null` and no line; in the fixed build it shows `data-shock="ice_age"` and
  `last shock: ice age (share 0.5) at tick 500`, and the line/frost survive a played `+100` to
  tick 600. 3 new tests (292 to 295) cover the round trip, the clean-save default and malformed
  metadata. The save file gains only the optional web key.

### ADR-082: A radiation burst rings the map
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The map panel already carried `data-shock="radiation_burst"` and the last-shock
  line named the burst, but only `ice_age` had a map treatment (frost blue). Meteor and bloom
  keep tile outlines; a radiation burst had no visual cue at all, even though the last shock now
  survives a save/reopen.
- **Decision**: Add a purple ring on `.map-panel[data-shock="radiation_burst"] .map` in both
  the inline style block and `app.css`, matching the ice-age ring pattern. The next shock
  replaces `data-shock`, so the ring clears naturally. No JS, server, payload or save change.
- **Consequences**: Version 1.2.63. The same radiation save loaded in the pre-fix build shows
  `shadow: none`; in the fixed build it shows the purple ring and
  `last shock: radiation burst (share 0.3 (3 speciations)) at tick 500`. A played run keeps the
  ring through `+100` to tick 600 and clears it on the next cull. 1 new test (295 to 296) pins
  the attribute and both stylesheet paths. The save format is unchanged.

### ADR-083: The species table ranks lineages by kills
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: Cycle 58 added the `kills` column, but ADR-077 deliberately deferred sorting by
  it: the header stayed a plain `<th>kills</th>`, `SORT_KEYS` had no `kills`, and `_sort_rows`
  fell through to the live-count order. A player could see hunter kills but not rank the hunter
  lineages.
- **Decision**: Add `kills` to `SORT_KEYS`, order it descending with the species id as the tie
  breaker, and turn the header into a `/?sort=kills` link with a descending arrow and
  `aria-sort`. The existing sort is carried into live fragments by `body.dataset.sort`, so a
  stepped world keeps the ranking. No server, payload or save change.
- **Consequences**: Version 1.2.64. On the same predator save (seed 7, tick 700, species 4 at
  89 kills), before shows the plain `KILLS` header and rows 1, 4; after shows `KILLS ▼` and
  rows 4 (89), 1. A played `+100` to tick 800 keeps the sort and shows species 4 at 109 first.
  1 new test (296 to 297); the existing `<th>kills</th>` assertion now pins the sortable header
  while keeping the kills-cell check. The save format is unchanged.

### ADR-084: New worlds choose their water share
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: `WorldConfig.water_ratio` defaults to 0.12, is validated within [0, 1] and is
  already stored in every save, but the New world form exposed only seed, founders, width and
  height. `_new_world` built `WorldConfig(width, height)`, so every level had the same water
  fraction and a player could not choose a dry or wet world.
- **Decision**: Add a `water share` number input (0..1, `step="any"`, prefilled from the active
  world), parse the optional `water` form field with a 0.12 default, validate it as finite and
  within [0, 1] through `_bounded_float`, and pass it as `water_ratio`. Old forms and CLI runs
  keep 0.12; the save schema and `WorldConfig` are unchanged.
- **Consequences**: Version 1.2.65. The same seed-7 base dialog shows no water field before and
  `water share 0.12` after; a played dry world (0.0) has 0 of 160 water tiles and a wet world
  (0.6) has 110 of 160. 3 new tests (297 to 300) cover the form, the dry request and invalid
  water. LOOK caught the first capture showing the 0.12 default with a red invalid border
  because `step="0.05"` rejected it; `step="any"` fixes it and the form test pins the step.

### ADR-085: The meter reports active hunters
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: `state_payload` already counted active hunters (13 on the seed-7 tick-700
  predator save) and the map rings each one, but the meter showed only population, species,
  lineages, speciations, extinctions, kills and tick. Judging predator pressure required
  scanning the whole map; the existing hunter test checked the payload, ring and legend only.
- **Decision**: Add a `data-stat="hunters"` card at the end of the meter, after tick, showing
  `len(payload["hunters"])` with the label `hunters`. Ending the meter after tick preserves the
  JavaScript `eventCounters` indexes 3/4 for speciations and extinctions. No server, payload or
  save change.
- **Consequences**: Version 1.2.66. The same predator save shows seven cards with no hunter
  count before and eight cards with `13 hunters` after. A played run raised the count from 13
  to 23 with the predator shock, showed 20 after `+100` to tick 800, and 14 after a cull, with
  zero console errors. 1 new test (300 to 301) pins the card and value. The save format is
  unchanged.

### ADR-086: Saves name the water share
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: After Cycle 65, two levels could differ only by water share, but `/save` named
  `primordia-seed7-f60-36x18-tick500.json` and the toast named only world/tick/kills. Dry and
  wet worlds at the same seed/founders/size/tick downloaded under the same filename and showed
  the same confirmation. The save content already carries `water_ratio`, so this was a
  naming/confirmation defect, not data loss.
- **Decision**: Add `w{water_percent:g}` to the `/save` filename, expose
  `data-water="{water_ratio:g}"` on `<body>`, and append ` · water N%` to the save toast. The
  save content and `SAVE_VERSION` are unchanged; older downloaded files keep their names.
- **Consequences**: Version 1.2.67. The base save becomes
  `primordia-seed7-f60-36x18-w12-tick500.json` and the toast ends `water 12%`; dry and wet
  16x10 worlds become `...-w0-...` and `...-w60-...` with `water 0%` and `water 60%`, where
  both previously collided on `primordia-seed7-f20-16x10-tick0.json`. 2 new tests (301 to 303);
  the existing exact filename test now pins the water segment. Zero console errors.

### ADR-087: The last-kill ring names the hunter lineage
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The last successful kill left a red ring and a title with only the kill tick;
  `Engine.last_kill` was a `(x, y, tick)` tuple even though the hunter's species was known at the
  kill site. A player seeing the ring could not tell which lineage made the kill without
  cross-referencing the kill counts.
- **Decision**: Keep the 3-tuple `last_kill` so older builds still validate it, and add an
  optional `last_kill_species` beside it. The engine records `hunter.species` at the kill and
  includes the field in `snapshot_hash`; the save writes, reads and validates it against the
  registry; the payload exposes it; the map title says `last kill by species N at tick T` when
  known and falls back to `last kill at tick T` for old saves. The save has no stored snapshot
  hash, so older builds ignore the extra key and still load the file.
- **Consequences**: Version 1.2.68. The same fixed-build save (tick 800, last_kill
  `[24, 6, 798]`, species 4) loaded in the pre-fix build says `last kill at tick 798`; the fixed
  build says `last kill by species 4 at tick 798`, and a played `+100` shows the same species 4.
  2 new tests (303 to 305); the hunt, map and round-trip tests now pin the species. `SAVE_VERSION`
  is unchanged.

### ADR-088: The header names the active water share
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The header's `world-id` pill named the seed, founder count and grid size, but
  not the water share. Since Cycle 65 water is a level parameter, so dry and wet worlds looked
  identical in the header even though the body carried `data-water` and save names carried the
  share. The header tests covered only seed, size and founders.
- **Decision**: Add a separate `water-id` pill after the world-id showing
  `water {water_ratio * 100:g}%`, sharing the `.world-id` styling. Keeping it separate leaves
  the save toast's `.world-id` lookup on the first pill, so the toast's own water suffix is not
  duplicated. No server, payload or save change.
- **Consequences**: Version 1.2.69. The base seed-7 header shows `water 12%`; a played dry
  world shows `water 0%` and a wet world `water 60%`. 1 new test (305 to 306) pins the pill and
  the dry value. The save toast and save filename are unchanged.

### ADR-089: World presets choose the water share
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The New world presets filled founders, width and height but not the water share.
  After the water control, clicking "small pond" still left water at the active world's 12%, so
  the preset did not actually make a pond; the preset titles also omitted the share. The preset
  test covered scale and `aria-pressed` only.
- **Decision**: Add `data-water` to the three presets (small pond 0.35, standard 0.12, frontier
  0.08), name the share in their titles, and set `form.elements.water.value` from the preset in
  the click handler. Manual edits still clear the pressed state, so the active choice remains
  honest. No server, payload or save change.
- **Consequences**: Version 1.2.70. After clicking small pond the water field changes from 0.12
  to 0.35; the played sequence gives 20/16/10/0.35, 60/36/18/0.12 and 100/60/30/0.08 with
  exactly one pressed each time. 1 new test (306 to 307) pins the preset shares and handler.
  The save format is unchanged.

### ADR-090: The New world notice names the water share
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The `/new` notice said `new world: seed 7, 20 founders, 16x10` and the JSON
  response had no water field. Creating a dry or wet level therefore produced the same
  confirmation, even though the header pill and save names carried the share. The notice tests
  covered seed, founders and size only.
- **Decision**: Append `, water {water * 100:g}%` to the notice and add `"water": water` to the
  `/new` JSON response. No save schema, request field or persistent state change.
- **Consequences**: Version 1.2.71. A dry level confirms `water 0%` and a wet one `water 60%`;
  the JSON response gains the same numeric value. 1 new test (307 to 308) pins both. The Open
  save notice remains a separate follow-up.

### ADR-091: The Open save notice names the water share
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The `/load` notice named the seed, founders, grid size, tick, kills, creatures and
  lineages, but not the water share. Loading a dry or wet save therefore gave the same
  confirmation even though the header pill and save names carried the share. The load tests did
  not cover water.
- **Decision**: Append `water {fresh.config.water_ratio * 100:g}%` to the load notice after the
  grid size. No save schema, request field or persistent state change.
- **Consequences**: Version 1.2.72. Loading a dry save confirms `water 0%` and a wet one
  `water 60%`; the capture reloads the base page between two file-input loads so the previous
  `notice=` URL cannot be mistaken for the new one. 1 new test (308 to 309) pins the notice.
  The header, save name and save toast already carry the same value.

### ADR-092: The last-kill ring carries the hunter lineage hue
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The last-kill ring was red and its title named the killer species, but the ring
  itself did not use the `lineage_hue` that colours the map dots and species-table swatch. A
  player had to read the title or table to connect the kill to a lineage.
- **Decision**: When `last_kill_species` is known, add `kill-hue` and
  `--kill-hue:{lineage_hue(species)}` to the kill tile and set its outline colour to that hue;
  the red outline remains for saves without a species. The legend swatch becomes a multi-hue
  gradient and the label reads `last kill (lineage hue)`. No server, payload or save change.
- **Consequences**: Version 1.2.73. On the same save (species 4, hue 188) the ring is red before
  and cyan after; a played `+100` shows the same cyan ring. 1 new test (309 to 310); the old
  exact class assertion now accepts the hue class. LOOK rejected a 2px inner ring, a 3px glow
  and a 6px corner badge as invisible at 16px tiles; the full outline hue plus the legend is
  the clear cue.

### ADR-093: Every shock has its own audio cue
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: All seven god-mode shocks called `cue("shock")`, the same `[196 sawtooth, 98]`
  signature, even though the last-shock line named the action. The opt-in audio layer could not
  distinguish a meteor from a cull, predators, an ice age or a radiation burst.
- **Decision**: Add seven `shock_<action>` cues with distinct two-tone signatures; `fire(form)`
  derives the action name from the `/god/<action>` path and calls
  `cue(CUES["shock_" + name] ? "shock_" + name : "shock")`, keeping the generic fallback. No
  server, payload or save change.
- **Consequences**: Version 1.2.74. Before the fix every shock starts `[196, 98]` (predators and
  radiation then add the speciation pair); after it, meteor is `[130.81, 98]`, bloom
  `[523.25, 659.25]`, cull `[329.63, 220]`, introduce `[440, 554.37]`, predators
  `[174.61, 130.81]`, ice age `[392, 293.66]` and radiation `[880, 1108.73]`. A played run
  instruments the oscillators and records zero console errors. 1 new test (310 to 311); the old
  audio test now pins the dispatch. The audio signatures are the mechanics proof; the screenshots
  record the sound-on state and the last-shock line.

### ADR-094: The species table sorts by ancestor
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The species table displayed an ancestor column but it was the only displayed
  column without a sort link. `SORT_KEYS` had no `ancestor`, and `_sort_rows` fell through to
  the live-count order, so a player could not group lineages by parent.
- **Decision**: Add `ancestor` to `SORT_KEYS`; sort ascending as `(ancestor or 0, id)` so the
  founder (0/None) comes first and children group by parent; turn the header into a
  `/?sort=ancestor` link with a `▲` arrow and `aria-sort`. No server, payload or save change.
- **Consequences**: Version 1.2.75. The `cycle45-hunters` table (4 living species) shows the
  alive order 1,4,3,2 with a plain `ANCESTOR` header before, and the ancestor order 1,2,3,4 with
  `ANCESTOR ▲` after. A played `+100` keeps the ancestor order; species 2 dies and the table
  reads 1,3,4. 1 new test (311 to 312). The evidence scrolls the table wrap to the ancestor
  column at the same 1440x900 viewport.

### ADR-095: The trend charts mark the last shock
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The last-shock line named the intervention and its tick, and the ecology charts
  showed population, species and trait trends, but neither chart marked when the shock landed.
  `build_population_svg` and `build_traits_svg` took only the history, so a player could not
  relate a saved ice age to the trend at tick 500.
- **Decision**: Add an optional `shock` dict to both chart builders. When its tick falls inside
  the history span, draw a dashed vertical line in `#f6ad55` at the tick and label it with the
  action (underscores to spaces), anchored end at the right edge. `_dashboard_fragment` passes
  `last_shock`; no server, payload or save change.
- **Consequences**: Version 1.2.76. The same `cycle46-history` save with an ice age at tick 500
  (500 history points) shows no marker before and two `ice age` labels/dashed lines after; a
  played `+100` to tick 600 keeps both markers at 500. 1 new test (312 to 313) pins the marker
  class and label in both charts. The marker is absent when the shock tick is outside the range.

### ADR-096: The phone topbar stays compact
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: At 390x844 the sticky topbar was 208px tall, a quarter of the viewport: the brand
  subtitle wrapped, the world pill broke over three lines, and the controls occupied three rows.
  The charts and phylogeny already had phone behavior, but the header did not.
- **Decision**: In the `max-width: 620px` media block, hide the brand subtitle, let the brand
  wrap its pills as whole chips, keep the world/water pills on one line, and put the controls on
  one horizontally scrollable row with non-shrinking children. The world pill stays and the
  secondary controls remain reachable by swipe. No server, payload or save change.
- **Consequences**: Version 1.2.77. The topbar drops from 208px to 130px with no horizontal
  document overflow; the first compact attempt measured 416px wide and the brand `flex-wrap`
  fixes it. A played run scrolls the control row, turns sound on, plays and steps, with zero
  console errors. 1 new test (313 to 314) pins every compact rule.

### ADR-097: The species table pins its id column
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The species table has more sortable columns than fit a narrow viewport, so its
  `.table-wrap` scrolls sideways. At the ancestor end the id column scrolled out of view, and
  the rows could no longer be identified against the map's lineage dots without scrolling back.
- **Decision**: Make the first header and body cell sticky at `left: 0` with the panel
  background `#0e141b`, `z-index: 1`, and a matching `#121b25` background on row hover. The
  table markup, payload, sort keys and save format are unchanged.
- **Consequences**: Version 1.2.78. With the table scrolled to the ancestor column, the before
  capture shows no id while the after capture keeps the id visible; a played ancestor sort and
  `+100` to tick 600 keep the pinned column over rows 1, 3 and 4. 1 new test (314 to 315) pins
  the sticky rules and the hover background.

### ADR-098: The observatory honors reduced-motion preferences
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The playing status dot ran an infinite 1.2s pulse, and buttons and the toast kept
  their 0.16s transitions, even when the operating system reported
  `prefers-reduced-motion: reduce`. An emulated reduced-motion run confirmed `animationName:
  pulse`, a `0.16s` toast transition, and two status frames 600ms apart that differed.
- **Decision**: Append a `@media (prefers-reduced-motion: reduce)` block to `app.css` that sets
  `transition: none` on buttons, `.button` links and the toast, and `animation: none` on the
  playing status dot. The status text, controls, markup and payload are unchanged.
- **Consequences**: Version 1.2.79. Under reduced motion the dot reports `animationName: none`,
  the toast `transitionDuration: 0s`, and two 600ms frames are byte-identical; a normal-motion
  run still pulses and transitions. A played reduced-motion run advanced the same save from
  tick 512 to 516 with zero console errors. 1 new test (315 to 316) pins the media block.

### ADR-099: A lethal shock records its extinctions at the shock tick
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: A 100% cull on the seed-7 save left population 0 and species alive 0, but the
  extinctions meter stayed 0 and the fossil record kept only the older speciations until the
  next step. A lineage introduced at the current tick had no fossil trace at all, so even a
  post-shock census could not record its extinction.
- **Decision**: `shocks._census` wraps `fossil.census(species_counts(...), engine.tick)`. The
  three lethal shocks - meteor, cull and ice age - census before the strike, giving every
  living lineage a trace, and again after it, recording the wiped lineages at the current tick.
  Non-lethal shocks and the step loop are unchanged, and no state or save key is added.
- **Consequences**: Version 1.2.80. The same culled save now reports 4 extinctions and 7 fossil
  events (3 speciations and 4 extinctions) at tick 500; a played `+100` to tick 600 keeps that
  count with no duplicates. 3 new tests (316 to 319) cover cull, meteor, ice age and a lineage
  introduced since the last census.

### ADR-100: The map keeps keyboard focus across live steps
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The map is a tab stop whose arrow keys move an inspection ring, but every live
  update replaced `#live`'s inner HTML. After the first pulse the focused map node was gone and
  focus fell to the body; the next ArrowRight hit the global step shortcut instead of moving
  the ring, and the player had to tab back to the map. On the seed-7 run, pausing at tick 512
  and pressing ArrowRight stepped to 513 while the ring stayed on tile 37.
- **Decision**: In `app.js`, remember whether the map was `document.activeElement` before the
  fragment swap, then refocus the new map after `applyMapSelection()` with
  `focus({ preventScroll: true })`. Only the map is restored; other focused elements keep
  their existing behavior. Markup, payload and saves are unchanged.
- **Consequences**: Version 1.2.81. The same run keeps `focused: true` through play and pause;
  after pausing at tick 512, ArrowRight moves the ring from tile 37 to 38 and the tick stays
  512. The played screenshot at tick 508 keeps the focus ring while the world advances. 1 new
  test (319 to 320) pins the capture-before-swap and refocus-after-swap order.

### ADR-101: Live steps keep panel scroll positions
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: Live updates rebuilt every scroll container inside `#live`, so the species table
  snapped back to its left edge after a step. On the seed-7 save, scrolling the table to the
  ancestor end (`scrollLeft` 84 of 84) and pressing `+100` reset it to 0 and hid the ancestor
  column. The same swap reset the map panel, both chart pans and the phylogeny pan, which
  matters on narrow screens where those panes are the documented reading mode.
- **Decision**: Add `SCROLL_AREAS = [".map-panel", ".table-wrap", ".chart-scroll",
  ".tree-container"]` to `app.js`. `captureScroll()` records `scrollLeft` and `scrollTop` for
  every node per selector before the fragment swap; `restoreScroll()` reapplies them after it,
  before the map refocus. Markup, payload and saves are unchanged.
- **Consequences**: Version 1.2.82. After `+100` the table stays at its new maximum of 77 and
  the ancestor column remains visible; the played run to tick 508 keeps the full 84. When the
  table shrinks because a species dies, the browser clamps to the new maximum, which is the
  intended stop. 1 new test (320 to 321) pins the selectors and the capture/swap/restore order.

### ADR-102: God-mode form values survive live steps
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The god-mode forms live inside the live fragment, so every step or pulse rebuilt
  them with their server defaults. A meteor prepared at x 3, y 4, radius 5 reset to 18, 9, 2
  after `+100`; cull, bloom and the other forms lost custom shares and counts the same way.
  Several forms repeat the field names `x`, `y`, `share` and `count`, so a flat name map would
  copy values between forms.
- **Decision**: In `app.js`, `captureFormValues()` keys each `/god/` input by
  `form.action + "::" + input.name` before the fragment swap, and `restoreFormValues()`
  reapplies those values after it. Only the god forms are touched; markup, payload and saves
  are unchanged.
- **Consequences**: Version 1.2.83. After `+100`, the meteor fields stay at 3/4/5 while the
  bloom fields stay at their own 18/9 defaults, proving the keys do not collide; a played pulse
  to tick 508 keeps the typed values. 1 new test (321 to 322).

### ADR-103: The page notice survives the first autoplay steps
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The save, load and new-world confirmations are rendered inside the live fragment,
  and autoplay starts a pulse after 500ms. On the seed-7 save the full notice was readable at
  tick 500 but gone by tick 508, so the seed, water, tick and kill identity the notices carry
  could not be read.
- **Decision**: `app.js` keeps the initial `.notice` node and a `NOTICE_HOLD_MS` deadline of
  4.5 seconds. After each fragment swap it prepends that node again while the deadline is live,
  unless the fresh fragment carries a newer notice; a newer notice retires the hold. The notice
  is dropped by the first swap after the deadline. Markup, payload and saves are unchanged.
- **Consequences**: Version 1.2.84. The same autoplay save still shows the notice at 1.1s
  (tick 508) and has dropped it by 5.6s (tick 544); before the fix it was gone at 1.1s. Shock
  notices keep taking precedence. 1 new test (322 to 323) pins the hold and the prepend order.

### ADR-104: Keyboard map inspection keeps its tile and legend in view
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: At 390x844 the map panel is 366px wide and the seed-7 map is 611px wide.
  Pressing ArrowRight 30 times selected tile (30, 0) at x 536 while the panel stayed at
  `scrollLeft` 0, so the cyan ring was off-screen and only the status line named it. The whole
  panel is the scroll container, so manually scrolling to the ring also clipped the legend and
  status line.
- **Decision**: In `applyMapSelection`, after describing the tile, measure the tile and
  `.map-panel` boxes and adjust only the panel's `scrollLeft`/`scrollTop` by the overflow plus a
  2px margin; the page scroll is untouched. Add
  `.legend, .map-status, .shock-status { position: sticky; left: 0; }` so the legend, tile status
  and last-shock line stay pinned while the grid scrolls.
- **Consequences**: Version 1.2.85. The same 390x844 run moves tile 30 to 360-376 inside the
  366px panel with `scrollLeft` 176 (before: 536-552 and 0), and a played pulse to tick 508
  keeps both. The legend and status stay readable while the grid is scrolled. 2 new tests
  (323 to 325) cover the panel scroll and the pinned overlay.

### ADR-105: The phylogeny keeps node focus across live steps
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: Phylogeny nodes are tab stops with a cyan keyboard halo, but the live fragment
  replacement destroyed the focused `<g>` node. Tabbing to species 1, pressing Space to play
  and waiting to tick 508 left `document.activeElement` on the body, so the halo and keyboard
  position were lost on the first pulse.
- **Decision**: Add `data-species="{nid}"` to each phylogeny node. In `app.js`, capture the
  focused node's species id before the fragment swap and, after the swap and restores, focus
  the matching `.node` with `focus({ preventScroll: true })`. The payload and saves are
  unchanged; the tree gains one data attribute.
- **Consequences**: Version 1.2.86. The same run keeps the species 1 `<g>` focused at tick 508
  while playing and after pausing, with the cyan halo visible; before the fix the body held
  focus. 1 new test (325 to 326) pins the data attribute and the capture/restore order.

### ADR-106: The speed preference survives a reload
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The speed slider reset to 8x on every reload and new-world navigation, even
  though the adjacent sound toggle already persisted. Setting the slider to 20x showed 20x but
  reloaded to 8x and stored nothing.
- **Decision**: Add a `SPEED_KEY = "primordia-speed"` localStorage entry. `readSpeed()` accepts
  only an integer from 1 to 30; at load it sets `speed`, the slider value and its output before
  autoplay or the status line render. The input listener writes the value, and missing, invalid
  or blocked storage falls back to the server-rendered 8x.
- **Consequences**: Version 1.2.87. Setting 20x and reloading now shows 20x with `stored: "20"`
  instead of 8x; a played run reports `playing 20x` and advances the seed-7 save from tick 500
  to 520 in 1.2s. 1 new test (326 to 327) pins the key, validation and restore.

### ADR-107: The pinned species column reads as a fixed pane
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The sticky ID cells used the panel background `#0e141b` and had no edge, so at
  the ancestor end the pinned strip blended into the table and the partly covered PEAK header
  looked like clipped content. A 1px edge alone was too subtle in the 390px capture.
- **Decision**: Use the page background `#0b0f14` for the pinned first cells and give them a
  `1px 0 0 #26384a` edge plus a `6px 0 8px -6px rgba(0, 0, 0, 0.9)` soft shadow; the hover
  background stays `#121b25`. Markup and payload are unchanged.
- **Consequences**: Version 1.2.88. The same table at the ancestor end now shows a darker ID
  strip with a visible right edge, and a played pulse to tick 508 keeps `scrollLeft` 84 and the
  strip. 1 new test (327 to 328) pins the background and the edge.

### ADR-108: CLI reports name the world's identity and kills
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: `stats` reported tick, population, species, fossil counters, top lineage,
  mean traits and closest-to-speciation, but not the save's seed, founders, dimensions, water
  share or kill count. Two different worlds with similar counters read identically, even
  though the observatory header and save filename already carry that identity.
- **Decision**: Add `cli._world_line` and print it first in `_report`, so `run`, `resume`,
  `stats` and the REPL all start with
  `world: seed N, F founders, WxH, water P%, K kills`. The save format and payload are
  unchanged.
- **Consequences**: Version 1.2.89. On a staged 20x12, 35%-water, 7-kill save, `stats` now
  starts with the world line before the same tick-5 summary; `resume --ticks 20` reports the
  line and tick 25 and saves the file. 1 new test (328 to 329).

### ADR-109: Save filenames name the kill count
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: `/save` named the seed, founders, dimensions, water share and tick in the
  `Content-Disposition` filename, but not the kill count. The toast and the CLI world line name
  kills, so once the toast disappeared a downloaded combat run lost that part of its identity.
- **Decision**: Append `-k{kills}` before `.json`, yielding
  `primordia-seedN-fF-WxH-wW-tickT-kK.json`. The save payload is unchanged. The existing exact
  filename test now expects the kill token, and a staged 7-kill save pins it.
- **Consequences**: Version 1.2.90. The staged 20x12, 35%-water save at tick 5 changes from
  `...-tick5.json` to `...-tick5-k7.json`; after 20 live steps it is
  `...-tick25-k7.json`. 1 new test (329 to 330).

### ADR-110: The founder identity names the creatures actually placed
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: A water-only 8x6 world requested with 5 founders had 0 creatures and 0
  lineages, but the header, new-world notice and save name said 5 founders. The engine stored
  the requested count, not the number `_found` could place on the available land.
- **Decision**: After `_found`, set `self.founders = len(self.creatures)`, and use
  `fresh.founders` in the `/new` notice and JSON. The save format is unchanged; old saves keep
  their stored count, while new saves, the header, the new-world notice and prefill, the save
  filename and the CLI world line name the placed count.
- **Consequences**: Version 1.2.91. A 1x1 world requested with 10 founders reports 1; a
  water-only 8x6 world requested with 5 reports 0 in the header and notice. Normal worlds are
  unchanged. 2 new tests (330 to 332) cover the engine count and the `/new` response.

### ADR-111: A tall map scrolls inside a bounded map area
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The 36x80 save's map is 1360px tall; the map panel measured 1435px, its bottom
  was 1673px, the trends began at 1687px and its horizontal scrollbar sat at the bottom of the
  whole grid. The trends were far below a 900px viewport, and panning a tall map meant
  scrolling the page to the panel's bottom.
- **Decision**: Wrap only the map in `.map-scroll` with
  `max-height: min(55vh, 460px); overflow: auto; padding: 8px`; remove the panel's own
  `overflow: auto`; keep the legend, tile status and last-shock line outside the wrapper; drop
  the now-unnecessary sticky rule. `SCROLL_AREAS` and `applyMapSelection` target
  `.map-scroll`, so live scroll preservation and keyboard inspection follow the new scroll
  container. Payload and saves are unchanged.
- **Consequences**: Version 1.2.92. On the tall save the panel is 534px, the scroll area 460px,
  and the trends begin at 786px, visible in a 900px viewport (before: 1435/1687, hidden).
  Fifty ArrowDown presses scroll the map to 417px and a played pulse to tick 108 keeps the
  trends visible. Standard maps below 460px are unchanged. 1 net new test (333 total) plus the
  updated scroll target assertions.

### ADR-112: The held page notice expires while the world is paused
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The 4.5s notice hold was re-checked only inside `load()`, so a page opened with
  `?notice=...` and no autoplay never performed a live swap. At 5.2s the paused seed-7 page
  still showed the full save-opened notice, contradicting the documented expiry.
- **Decision**: At module load, if an initial `.notice` node exists, set a `NOTICE_HOLD_MS`
  timer that removes it when it is still attached to the document. A newer shock notice
  replaces and detaches the initial node, so the timer cannot remove it. Markup, payload and
  saves are unchanged.
- **Consequences**: Version 1.2.93. The paused page drops the notice at 4.5s while the tick
  stays 500; the played page reaches tick 540 with the notice gone. 1 new test (333 to 334)
  pins the timer and the attached-node guard.

### ADR-113: The REPL save command accepts spaced paths
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: The REPL split every input line with `raw.split()`, so
  `save C:\...\repl space\world.json` took only `C:\...\repl` as the path and saved
  a file named `repl`, silently ignoring the rest. The CLI `run --save` already handles spaces
  through shell quoting.
- **Decision**: `cli._repl_path(raw)` takes the full remainder after `save`, strips outer
  whitespace, and removes one matching pair of single or double quotes. Only the `save`
  command uses it; the other REPL commands keep their word parsing, and the save format is
  unchanged.
- **Consequences**: Version 1.2.94. The same spaced path now prints
  `saved C:\...\repl space\world.json` and creates that file while the wrong `repl` file stays
  absent; the quoted form is covered too. 1 new test (334 to 335).

### ADR-114: WorldConfig refuses more than one million tiles
- **Date**: 2026-11-08
- **Status**: Accepted
- **Context**: `WorldConfig` validated positive widths and heights but not their product, so a
  CLI `--width 100000 --height 100000` or a save with those dimensions could reach `Engine`
  and allocate a huge world instead of failing readably. The web `/new` form has its own small
  bounds, but `/load` goes through the same unbounded config.
- **Decision**: Add `MAX_WORLD_TILES = 1_000_000` and refuse any `width * height` above it in
  `WorldConfig.__post_init__`. The web form's 120x80 bound stays tighter; normal saves and
  worlds up to 1000x1000 load and run.
- **Consequences**: Version 1.2.95. A 1001x1000 world is refused before allocation with
  `the world has 1001000 tiles; the limit is 1000000`; the CLI exits 2 and `loads` raises
  `SaveError`. 3 new tests (335 to 338) cover the config boundary, the CLI refusal and the save
  refusal.

## Licensing migration (v1.0.6-agpl)

- New versions use the Aegean License 1.1 (AL-1.1); versions up to and including `v1.0.6-agpl` remain under GNU AGPL-3.0.
- Rights holder: AegeanWorks; commercial use under ACL-1.0.
- Counsel review of the 1.1 texts remains pending.

## License notice cleanup (2026-10-26)

- The license-history notes were removed from README.md and COMMERCIAL.md: the project is offered only under the Aegean License 1.1 (AL-1.1), with commercial use under ACL-1.0.
