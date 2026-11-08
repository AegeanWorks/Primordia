# primordia

<!-- aegean:media:start -->
<p align="center"><img src="assets/social-preview.png" alt="Primordia social preview" width="100%"></p>
<p align="center"><a href="LICENSE"><img src="https://img.shields.io/badge/license-AL--1.1-2f9e44" alt="License"></a> <a href="https://github.com/AegeanWorks/AIKit"><img src="https://img.shields.io/badge/AIKit-integrated-6f42c1" alt="AIKit Integrated"></a></p>
<!-- aegean:media:end -->


Primordia is a zero-dependency evolution sandbox: seed a biosphere, run its clock, and watch
genomes vary, compete and speciate. A run replays exactly from its seed, and a fossil record
keeps the story of what happened.

> **Archived**: Cumulative history audit completed through commit 1; project retired as a reference artifact. (archived 2026-11-08). This project is read-only; its GitHub repository is archived.

> **Status**: v1.2.95 - all six milestones are in: the genome model, the seasonal world and the
> deterministic engine, phenetic species with a fossil record, atomic saves and a command line,
> and the web observatory with interactive phylogenetic cladograms, ecology time-series charts,
> lineage drift readings, and seven god-mode shocks; post-release audits hardened configs, saves,
> the filesystem edges, the observatory's request handling, the simulation's neighbour
> bookkeeping and blocked steps, and the round-trip, intervention-input and snapshot-date
> contracts. The observatory now has a start screen and live controls, a `--ticks` pre-roll
> opens with its sampled trend history already drawn, the map badges stacked creatures instead
> of hiding them, hunters chase prey until adjacent, every god-mode field is labelled and
> submits what you type, rapid step clicks queue instead of vanishing, a downloaded save can be
> reopened with **Open save**, an introduce-predators shock makes the hunt playable, the species
> table carries the map's lineage colours, sorts by its analysis columns and keeps its id column pinned while scrolling sideways, with a darker strip and edge that read as a fixed pane, live steps keep the table, map, chart and phylogeny scroll positions, the map and ecology charts share the left column so
> the trends open above the fold, a map legend explains food, water and lineage dots, a last-shock
> line names every intervention, a closest-to-speciation line names the lineage nearest a split, out-of-range god-mode fields are
> marked red and blocked before a request, typed god-mode fields keep their values through live steps, the open-save notice names the loaded seed, founder
> count, dimensions and kill count, web saves carry the sampled trend history, older saves name the tick where
> history starts, single-point chart notes sit clear of the data markers, single-point trait markers fan apart so close values stay
> visible, the ecology charts and phylogeny keep their reading width and pan on a phone, the
> bloom form exposes its share, extinction events name their ancestor lineage, the latest meteor or bloom stays
> outlined on the map and the legend keys that outline, strikes feed hunters as they wound and
> the hunt threshold matches the carnivore split, the predator shock releases a mesopredator that
> leaves the prey base standing, a radiation burst applies a storm of mutations that reliably
> founds new species, the header names the active world's seed, founder count and grid size,
> counting only the founders actually placed, the New world
> form opens on that same seed, founder count and size, which a save also round-trips, a new
> world keeps its confirmation notice through the first autoplay steps, the paused notice expires on the same timer, the save
> file and its toast name the active seed, founder count, size, tick and kill count, a cull always removes at least the weakest creature, a lethal shock records its extinctions at the shock tick, a fresh fossil record explains
> its empty state and says when it is showing only the latest 20 events, a dead world explains
> the extinction and names its recovery paths, map tiles outline the tile under the cursor,
> active hunters carry an orange map ring, the map is keyboard-inspectable with arrow keys
> and keeps focus through live steps, the inspected tile scrolls into view in a bounded map
> with its legend and status fixed, phylogeny nodes glow under the cursor and take keyboard focus, keep that focus through live steps, malformed saves are refused
> with a readable reason, the observatory stops its status pulse and transitions when the
> operating system asks for reduced motion, the chosen speed persists across reloads, CLI reports name the world's seed, founders, size, water and kills, save filenames name the kill count too, opt-in audio
> cues mark the controls and notable events, and `start.bat`, `start.sh` and `start.command` open
> it in one click.

## ⚡ 30-Second Cold-Start Quick Reference

- **Runtime Prerequisites**: Python 3.10+ (standard library only - zero third-party packages) and git.
- **Start it (one click)**: double-click `start.bat` on Windows or `start.command` on macOS, or
  run `./start.sh`; the browser opens on a live world. `python start.py` does the same from a
  terminal, and `python -m primordia web` serves the observatory without opening a browser.
- **Run it headless (one click)**: double-click `run.bat` on Windows or `run.command` on macOS, or
  run `./run.sh`; a fresh biosphere steps and prints its report with no browser.
  `python run.py --seed 7 --ticks 500 --save world.json` does the same with flags.
- **Canonical Regression Shield Gate**:
  ```bash
  python aikit.py check primordia
  ```

### 🛠️ AIKit Commands (run from the AIKit folder)
| Role | Command |
|---|---|
| Status, task and gates | `python aikit.py status primordia` |
| Phase 4: every gate | `python aikit.py check primordia` |
| Repair memory and map, then check | `python aikit.py fix primordia` |
| Resume an interrupted task | `python aikit.py resume primordia` |

## 📦 What's Inside

```text
primordia/
├── .aikit/                   <- project memory: record, ledger, decisions, map
├── assets/                   <- reviewed brand art: logo and social preview
├── .gitignore                <- transient AIKit state and Python caches excluded
├── LICENSE                   <- Aegean License 1.1 (AL-1.1): free personal use
├── LICENSES/                 <- REUSE license texts
├── REUSE.toml                <- Machine-readable SPDX metadata
├── README.md
├── COMMERCIAL.md
├── .gitattributes            <- launcher line-ending policy for every checkout
├── start.py                  <- one-click entry point: serve and open the browser
├── start.bat                 <- Windows double-click launcher
├── start.sh                  <- POSIX launcher
├── start.command             <- macOS double-click launcher
├── run.py                    <- one-click entry point: headless run with no browser
├── run.bat                   <- Windows double-click headless run
├── run.sh                    <- POSIX headless run
├── run.command               <- macOS double-click headless run
├── pyproject.toml            <- build, package configuration and the `primordia` script
├── primordia/                <- core package
│   ├── __init__.py           <- package metadata
│   ├── __main__.py           <- `python -m primordia` entry point
│   ├── analytics.py          <- population statistics: counts by species, mean traits
│   ├── cli.py                <- the command line and the interactive shell
│   ├── creature.py           <- one genome plus the engine's mutable per-tick state
│   ├── engine.py             <- the deterministic tick loop
│   ├── fossil.py             <- the fossil record: sightings, peaks and events per species
│   ├── genome.py             <- bounded genes and variation operators
│   ├── save.py               <- versioned atomic saves and corrupt-file recovery
│   ├── shocks.py             <- god-mode interventions: meteor, bloom, cull, introduce, predators, ice_age, radiation_burst
│   ├── species.py            <- phenetic species: genomes cluster by genetic distance
│   ├── web.py                <- the observatory: live controls, cladogram, trends charts
│   ├── static/               <- the browser layer served by the observatory
│   │   ├── app.css           <- the dashboard's layout and controls
│   │   └── app.js            <- play, pause, step, new world and shock requests
│   └── world.py              <- tile grid, food layer and temperature field
└── tests/                    <- unit test suite
    ├── __init__.py
    ├── test_analytics.py     <- species counts and trait means
    ├── test_cli.py           <- run, resume, stats and the interactive shell
    ├── test_engine.py        <- determinism, invariants and behavioural mechanics
    ├── test_fossil.py        <- censuses, extinction and the bounded event log
    ├── test_genome.py        <- gene bounds, mutation, crossover and distance
    ├── test_launchers.py     <- one-click scripts, line endings and flag forwarding
    ├── test_save.py          <- round trips, atomic writes and backup recovery
    ├── test_species.py       <- classification, ancestry and monotone species ids
    ├── test_web.py           <- payload, dashboard, god-mode shocks and a socket smoke
    └── test_world.py         <- terrain, food and temperature
```

## 🧬 The Genome

A genome is twelve genes normalized to [0, 1]; the engine decodes them into physical traits.
Variation operators never leave the declared ranges, and every random draw comes from one
injected `random.Random`, so `same seed => same history` is a contract the tests replay.

| Gene | What it steers |
|---|---|
| `size` | body size: more energy capacity and defense, higher upkeep |
| `speed` | tiles moved per tick, paid for in energy |
| `metabolism` | metabolic efficiency: slow burn versus fast burn |
| `diet` | foraging mode: 0 grazes plants, 1 hunts other creatures |
| `sense` | perception radius for food, threats and mates |
| `aggression` | readiness to attack rather than avoid a neighbor |
| `social` | attraction to kin and crowds versus solitude |
| `fecundity` | offspring per successful reproduction |
| `lifespan` | resistance to aging and starvation damage |
| `thermophily` | preferred temperature band of the world |
| `curiosity` | wandering drive versus staying put in plenty |
| `mutability` | own mutation rate: how far its children may stray |

## 🌍 The World & The Engine

The world is a tile grid of land and water. Worlds are capped at 1,000,000 tiles. Every land tile carries a food layer that starts as
standing biomass, then regrows with the season (each tile on its own phase, so booms and famines
travel across the map), under a temperature field that drifts between a north-south gradient and
the seasonal sine.

One engine tick is one fixed sequence: the world updates first, then every creature acts in
ascending cid order. A creature pays upkeep (size, speed, metabolism, temperature mismatch),
ages, and either forages while it is below breeding condition - pursuing the weakest weaker
neighbour it can sense until adjacent and striking only there when its genes allow, otherwise
grazing the best tile it can sense, its stock
discounted by the walk, so it grazes where it stands when local food is good instead of herding
onto one maximum - or reproduces when a compatible mate is near, or wanders. Attacks are
softened by a comparable body (armor), and each strike feeds the hunter a share of the damage it
actually deals, so a chase pays as it wounds; the hunt threshold is the same 0.5 diet split the
tables call carnivore. Movement is one tile per stride with a second stride rolled against
speed, and a dead body returns to the soil as food for the next generation. A blocked direct
step waits or takes the other axis; it never turns into a sidestep.

Determinism is the contract: every random draw comes from one seeded `random.Random` in a fixed
order, so the same seed replays the same history exactly - a property the suite checks by
comparing full-state hashes that include the raw RNG, climate, species and fossil state. The
neighbour hash is rebuilt at the start of each tick and updated whenever a creature moves, dies
or is born, so every interaction is resolved against actual positions rather than the positions
held when the tick began.

## 🦕 Species & The Fossil Record

A species is phenetic: the registry keeps each lineage's founding genome, and a new genome joins
the nearest species when it lies within `SPECIATION_DISTANCE` of that founder; beyond it, the
drifting lineage founds a new species and names its ancestor. Species never merge, so ids stay
monotone and the record is a tree. The founders themselves are one ancestral species - a
template drawn from the survivable ranges of the cost genes, jittered per founder - so evolution
starts with real variance inside one lineage. The template itself is the species founder, so
the jittered herd is always one species: every offset is at most 0.15 per gene, well inside the
0.18 speciation distance.

Drift is the observable side of that rule: for every living lineage the analytics read the
mean and worst `genetic_distance` from its founding genome, so a lineage's distance can be
reported as a share of `SPECIATION_DISTANCE` (0.18) before it splits. A creature counts as
*near* the threshold when it reaches 80% of that distance, and each lineage also reports its
herbivore/carnivore split and mean age, so a radiation is legible while it happens rather than
only after a new species appears in the fossil record.

Each tick the engine censuses the living population. The fossil record keeps one trace per
species (first and last seen, peak population, extinction tick) plus a bounded event log of
speciations and extinction episodes; the counters stay monotone even when the window forgets an
old event, so a long run costs bounded memory and still tells its whole story. An extinction
episode is one census miss, and a species that reappears clears its date and can end again -
the counter counts moments, not gravestones. A lethal shock censuses the living population
before and after its strike, so a cull, meteor or ice age that wipes a lineage records the
extinction at the shock's own tick, including a lineage introduced since the last census.
Extinction rows resolve the lineage's recorded
ancestor from the registry (in the dashboard, `/state.json` and the shell's `fossil` listing),
so an extinct branch stays traceable even when the raw event was written without an ancestor.

## 💾 Saves & The Command Line

```bash
python -m primordia run --seed 7 --ticks 500 --save world.json
python -m primordia resume world.json --ticks 500     # continues and saves in place
python -m primordia stats world.json                  # report without stepping, with lineage drift
python -m primordia repl world.json                   # interactive shell
```

Every report (`run`, `resume`, `stats` and the REPL) starts with a `world:` line naming the
save's seed, founders, dimensions, water share and kill count, so `stats` identifies the file
it is reading.

A save is one versioned JSON snapshot: the world's layers, every creature, the species
registry, the fossil record and the raw state of the engine's `random.Random`. Resuming replays
the same future the uninterrupted run would have had, and the suite proves it by comparing
state hashes across a save/load boundary. Writes are atomic - a temp file is fsynced, the old
save rotates to `.bak` and `os.replace` moves the new file in with retries - a corrupt file is
quarantined while its `.bak` takes over, a save written by a different save version is refused
with a clear error and left untouched, a missing primary with a live `.bak` restores itself,
and every failure carries a `Why:` and a `Fix:` line with exit codes 0, 1 and 2. A snapshot is
verified before it is trusted: layer sizes, terrain and climate ranges, unique creature ids,
in-bounds land positions, species references, finite numbers, ages inside the run and fossil
dates inside the snapshot must all hold, or the file is treated as corrupt rather than crashing
or lying about the next tick. The species threshold travels with the save, and files written
before it did load at the default 0.18. Filesystem mistakes are refused before
anything moves: a path that is a folder is never renamed away, and reading one, a file without
a save version, or a save whose quarantine cannot move it all end in a readable `SaveError`
rather than a traceback. The shell answers `step [N]`, `stats`, `species [N]`, `fossil [N]`,
`hash`, `save PATH`, `help` and `quit`; a `save` path may contain spaces, quoted or unquoted.
Every report also names the lineage closest to
speciation, and each `species` row carries its drift against the threshold, how many of its
creatures are near it, its herbivore/carnivore split and its mean age. `pip install .` also
installs the same commands as a `primordia` script.

## 🔭 The Web Observatory

```bash
./start.sh                                  # or double-click start.bat / start.command
python start.py --seed 7 --ticks 500        # same, with a pre-rolled world
python -m primordia web --seed 7 --ticks 500   # serve without opening a browser
```

The observatory is a standard-library-only server rendering one world: a food-shaded map with
every creature dotted in its lineage's colour (a crowded tile fans its species dots and carries
a count badge, with the exact mix in the hover title) and a legend for food, water, lineage dots,
active hunters and the last meteor/bloom outline. Hovering or focusing a tile outlines it and brightens its
lineage dot, so the stock/temperature/mix tooltip has a visible target. Active hunters carry an orange ring
around their dot, and the tile title adds the hunter count to the species mix. The last successful
kill leaves a ring on its tile in the killer lineage's hue (red when the lineage is unknown), keyed as
`last kill (lineage hue)` and titled with the killer lineage and kill tick. A
last-shock line below the legend names the latest intervention and its tick, including non-spatial
culls and ice ages, while meteor and bloom also keep their tile outlines. An ice age rings
the map in frost blue and a radiation burst rings it in purple, both until the next shock. The map is also one tab stop: the arrow keys move
a cyan inspection ring across the grid, and an `aria-live` line below the legend names the
selected tile's food, creatures and species mix. The selection is reapplied after live steps,
and the map keeps keyboard focus across the fragment swap, so a keyboard user can inspect the
map while the world advances and the next arrow keeps moving the ring instead of stepping the
world. When the ring moves beyond the visible grid, the map scroll area follows it, while the
legend, tile status and last-shock line stay fixed below. A tall map scrolls inside a
`min(55vh, 460px)` area, keeping the trends near the fold. A meteor or bloom leaves its land tiles outlined in red or
green on the map until the next shock, so the affected disc stays visible while the world plays
on. The population, fossil, kill and active-hunter
counters, the species table with each lineage's drift,
near-threshold count, diet split, kill count and a colour swatch matching its map dots, and the recent
fossil events. The species-table headers sort by id, living count, peak, drift, near-threshold
count, carnivore count, kills, birth tick or ancestor; the active order is marked and survives live steps. The id column stays pinned at the left edge while the rest of the table scrolls sideways, so a row stays identifiable at the ancestor end. The pinned strip uses the page background and a soft right edge, reading as a fixed pane. Live steps also restore the table's scroll position, along with the map scroll area, chart and phylogeny pans, so a panned view stays where it was. A fresh world's fossil panel says that no events have been recorded yet; the
note gives way to the event list as soon as a speciation or extinction lands. When more than
20 events exist, the panel says `latest 20 of N events` rather than silently truncating the
history. When no creatures remain, a red notice explains the extinction and points to **New
world** or **introduce near-clones**. A closest-to-speciation line above the map names the lineage nearest its split,
its drift share of the threshold and how many of its creatures are near. The map and the two
ecology charts share
the left column, so the trends sit above the fold beside the god-mode, species and fossil
panels. The top bar is live: **Play/Pause**, `+1`/`+10`/`+100` steps, a speed slider, **New
world** (seed, founders, width, height and water share; seed, founders, size and water are
pre-filled from the active world, and small pond, standard and frontier presets fill the scale and water fields),
a save link, a `seed N · F founders · WxH` pill and a `water P%` pill that name
the active world and update after **New world** or **Open save**. The founder count is the
number actually placed: a water-only world reports 0 founders, and a crowded world reports the
number of land tiles it could seed. Play pulls a fresh fragment from
`/live` every half second, so the map, tables, counters and charts update in place without a
page reload; the god-mode forms carry visible `x`, `y`, `radius`, `share` and `count` labels,
post urlencoded pairs over the same channel, and report their result as a toast. The three
`share` fields start at 0.05, and an out-of-range number is marked red and blocked by the
browser before a request leaves the page. An opt-in
**Sound off/on** button synthesizes short WebAudio cues for play/pause, steps, each of the
seven shock types and speciation/extinction events, with no audio assets or network requests; it starts off and
remembers the opt-in across reloads in `localStorage`. The speed slider stores its validated 1-30
value under the same browser storage and restores it, so a reload or new world keeps the chosen
pace. Step
clicks made while a live fragment is still loading are queued and applied when it finishes, so a
quick burst of `+100` never loses a press.
The page works without JavaScript through the fallback links, `?step=N` still advances the
clock before rendering, and `?step=N&auto=S` adds a meta refresh so a tab can watch a world
live. A `--ticks` pre-roll samples the trend history from tick 0, so the charts open with the
whole run instead of one point. A web save carries that sampled history and the last intervention
too: reopening it restores the charts and the last-shock line and frost, while a CLI save or an
older file without those fields starts a fresh history and no last-shock line
there and the single-point charts say so (`history starts at tick N; step the world to record ...`) rather
than prompting as if the world were new. A single-point chart left-aligns that note and keeps
its markers at the right edge, so the caption never sits under a dot; the trait chart fans its
five single-point markers across a small band so close values stay visible. `/state.json` serves
the same facts as data, `/history.json`
serves the recorded time-series trend history, `/save` downloads the save file (with the web
session's sampled history and last shock) as `primordia-seedN-fF-WxH-wW-tickT-kK.json` and confirms the seed,
founders, size, water share, tick and kill count in a toast, and
`/new` resets the session from the start form and keeps its confirmation notice, including the
water share, through the reload. **Open save** reads a downloaded save file and
posts its JSON to `/load`, which verifies it with the same version and snapshot checks as the
CLI, resumes that exact tick in place and names the loaded seed, founder count, dimensions, water share and kill count in its notice
(the 8 MiB cap and every refusal leave the current world untouched). An initial notice stays
visible for 4.5 seconds across the first autoplay steps, then expires, even when paused. A
newer shock notice replaces it.

Below the map, the observatory renders two rich vector views:
1. **Ecology Trends & Population History**: inline SVG charts tracking total population, living
   species counts, and five key trait trajectories (`diet`, `size`, `speed`, `metabolism`,
   `thermophily`) across recent simulation ticks. The population chart labels its two y-axes
   directly (`population` left, `species` right), so the two units do not rely on colour alone.
   The last shock is marked with a dashed line and its action label at its tick.
   On a narrow screen the charts keep their 680px reading width and pan horizontally inside
   their scroll container, so labels stay legible instead of shrinking with the viewport. The
   topbar keeps one horizontally scrollable control row, hides the brand subtitle and wraps the
   world/water pills as whole chips, so the sticky header stays compact. With
   `prefers-reduced-motion: reduce` the playing dot stops pulsing and the button, link and toast
   transitions are removed; a normal-motion run keeps both. The save toast also names the current kill count,
so a downloaded combat run confirms the record it preserves.
2. **Interactive Phylogenetic Cladogram**: an SVG cladogram rendering the complete branching
   tree of all lineages ever founded, color-coded by lineage hue, with visual distinctions
   between living and extinct species, birth ticks, and rich tooltip metadata. On a narrow
   screen the tree keeps its intrinsic width and pans horizontally inside its container.
   Hovering a node glows its circle and brightens its label, so the tooltip target is clear.
   Each node is also a tab stop, and keyboard focus shares the same cyan halo. The focused node
   survives live steps, so its halo and keyboard position stay put while the world advances.

God mode provides seven interventions - `meteor` (burn a disc of food and everyone in it), `bloom`
(feed a disc by a share, default full), `cull` (thin the weakest share, at least one for a positive share), `introduce`
(release near-clones of the
ancestral lineage), `predators` (release mesopredator near-clones: high diet and aggression but
moderate size/sense and low fecundity, so the prey base survives), `ice_age` (chills land food
across the grid and imposes thermophily stress), and
`radiation_burst` (a storm of mutations on a share of living creatures, usually founding new
species).
Each one mutates only state the engine already carries, so a shocked world still saves, loads and
resumes exactly. Typed shock fields keep their values through live steps, keyed by form, so a
prepared meteor or cull survives a step or pulse. When given a save file, the observatory writes the operator-driven changes -
a `--ticks` pre-roll, session steps and shocks - back to it when the server exits, and leaves an
untouched save alone. A malformed, negative or oversized `Content-Length` is answered with the
400 refusal page instead of a crashed or hung request, a port the OS refuses becomes a readable
error asking for another one, and binding beyond loopback prints a warning that the mutating
server has no authentication.

## 🧪 Development

The unit suite runs with:

```bash
python -m unittest discover
```

338 tests replay fixed seeds: gene bounds and seeded reproducibility for the variation
operators; terrain, standing biomass, growth and temperature invariants plus config validation,
including non-finite and non-integer inputs, for the world; classification, ancestry, nearest-lineage
default ancestry, refused impossible ancestors and
monotone ids for the species registry; censuses, extinction and the bounded event log for the
fossil record, including extinction ancestor resolution; population statistics and lineage drift metrics (mean and worst distance to the
founder, near-threshold counts with zero-threshold silence, diet split, mean age); exact save round trips, atomic writes, backup recovery,
version-drift refusal, crash-window recovery, folder/quarantine edges, snapshot-shape
verification, save-text loads, uploaded-save round trips, load-notice world and kill identity,
malformed fossil/tick shapes and bad/oversized load refusals for persistence; empty-world and
dead-world resilience for the engine; run,
resume, stats, the CLI world identity line, the version flag, session persistence including in-place new-world swaps, reports under a zero speciation
threshold, refused negative ticks and founders, refused out-of-range ports and non-whole counts, the REPL spaced save path, repl save-error survival,
and the interactive shell for the command line; payload, dashboard rendering, disc
geometry for god-mode shocks, request body
validation, bind failures, predator-morph genes, kill counting and its save round trip, per-lineage kill counts, the last-kill lineage-hue ring, real-socket smoke,
full lineage payloads, phylogenetic cladograms,
and time-series trend SVG charts for the observatory, the last-shock chart marker, the predator shock route, pre-roll history
sampling, loaded-history chart copy and web-save history round trips, empty, populated and truncated fossil-record states, the
dead-world notice and revival, single-point chart
note separation, trait marker fanning, population-chart axis labels
and history-ring
capping, map species dots, stack badges, the map legend and hover outlines, each tile's temperature in the hover title, hunter rings on the
map, the timestamped last-shock line for spatial and non-spatial shocks, the ice-age frost ring and radiation ring, the map hint's keyboard wording, the map focus across live steps, the inspected tile scrolling into view, the bounded tall map, the live-step panel scroll preservation, phylogeny node hover and keyboard focus, the phylogeny node focus across live steps, the compact narrow-screen topbar, the reduced-motion CSS, narrow-screen chart
scrolling and phylogeny scrolling, last meteor/bloom map highlights and
their legend key, the closest-lineage line, species-table sorting by
alive/peak/drift/near/born, carnivore count, kills and ancestor, the pinned species-id column with its edge, the header's seed/founders/size label and the seed in
the JSON payload, the New world form's active-world prefill and world presets, the placed founder identity, the founder count's
engine/save/dialog round trip, the save filename's
seed/founders/size/tick identity and the save toast, the save filename kill count, the load-notice founder count, the New world notice persistence, the held page notice, the paused notice expiry, the one-creature cull floor,
the immediate shock extinctions, the bloom share field,
table-to-map lineage hue consistency, the main-column map/chart layout, labelled god-mode inputs,
the god-mode form persistence, share bounds and invalid-field styling, and urlencoded browser form
posts, opt-in per-shock WebAudio cue synthesis and the sound toggle, its persisted preference across reloads, the persisted speed, the rapid-step queue, live fragments,
session resets, JSON
shock responses and static assets for the interactive page, and the one-click start/run launchers with
their line-ending policy; byte-identical replays of the same seed,
live neighbour bookkeeping, staged grazing and hunting mechanics including immediate
suicidal-hunter removal, spatial pursuit with adjacent-only strikes and a blocked-hunter
forage fallback, per-strike feeding, hunt/carnivore threshold alignment, a 3,000-tick
carnivore reproducer, the predator-shock collapse regression, armored-defense arithmetic,
spawned-speciation ancestry,
a drift-to-speciation run, a blocked direct step that never sidesteps, integer-energy and
custom-threshold round trips, typed shock inputs, refused snapshot dates and a performance smoke test.

<!-- aegean:brand-assets:start -->
## 🎨 Brand Assets

> **AI-Generated Brand Artwork.** The banner and logo are **AI-generated brand assets**. They are illustrative and may not literally depict every feature or the full project scope.
<!-- aegean:brand-assets:end -->

## 📜 License

Free for personal use under the Aegean License 1.1 (AL-1.1); see [LICENSE](LICENSE). Any commercial use needs the Aegean Commercial License 1.0 (ACL-1.0); see [COMMERCIAL.md](COMMERCIAL.md).

<!-- aegean:screenshots:start -->
## Screenshots

<a href="https://github.com/AegeanWorks/Primordia/commit/4b22927"><img src="assets/screenshots/2026-11-03-observatory.png" alt="Primordia observatory at 2026-11-03"></a>

*commit `4b22927` · 2026-11-03 · viewport 1440x900 · seed-7 tick-500 world; CLI stays text-documented (ADR-015)*
<!-- aegean:screenshots:end -->
