# Codebase Map & Symbol Catalog 🗺️

> **AUTO-GENERATED & VERIFIED BY `scripts/update_knowledge_base.py`**
> This document provides an automated, up-to-date registry of all modules, classes, and exported functions across this repository.

---

## 📊 Codebase Metrics
- **Total Python Modules**: `26`
- **Total Classes**: `82`
- **Total Top-Level Functions**: `113`
- **Total Class Methods**: `418`
- **Total Source Lines**: `7146`

---

## 📦 Modules & Exported Symbols

### [`primordia/__init__.py`](primordia/__init__.py)
> *Primordia: a zero-dependency evolution sandbox - genomes, selection, speciation and a fossil record.*

**Size**: `3` lines (`131` bytes)

---

### [`primordia/__main__.py`](primordia/__main__.py)
> *`python -m primordia` - the command line entry point.*

**Size**: `8` lines (`153` bytes)

---

### [`primordia/analytics.py`](primordia/analytics.py)
> *Small pure statistics over a population: counts by species, mean gene values and drift.*

**Size**: `84` lines (`3322` bytes)

**Classes:**
- `class SpeciesMetrics` - *One living lineage's spread: drift from its founder, and who is in it.*

**Functions:**
- `def species_counts(creatures)` - *How many living creatures belong to each species id.*
- `def trait_means(creatures)` - *The living population's mean value per gene; all zeros for an empty population.*
- `def species_metrics(creatures, registry)` - *Per living species: drift from its founding genome and its living composition.*

---

### [`primordia/cli.py`](primordia/cli.py)
> *The command line: run a biosphere, resume one, report on it, or step it interactively.*

**Size**: `347` lines (`14396` bytes)

**Functions:**
- `def main(argv, out, err, stdin)` - *Run one command; returns the exit code: 0 success, 1 failure, 2 usage.*
- `def _build_parser()`
- `def _run(args, out)`
- `def _resume(args, out)`
- `def _stats(args, out)`
- `def _web(args, out)`
- `def _persist_session(engine, path, start_hash, out)` - *Save an observatory session back to its file when the world changed while observed.*
- `def _repl(args, out, stdin)`
- `def _advance(engine, ticks)`
- `def _pre_roll(engine, ticks)` - *Step an observatory pre-roll while sampling the trend history its charts draw.*
- `def _report(engine, out)`
- `def _world_line(engine)` - *The save's identity and kill count, matching the observatory header.*
- `def _summary_line(engine)`
- `def _lineage_line(engine)`
- `def _traits_line(engine)`
- `def _threshold_share(engine, drift)` - *Drift as a share of the speciation threshold; a zero threshold has no ratio.*
- `def _drift_line(engine)`
- `def _print_species(engine, limit, out)`
- `def _print_fossil(engine, limit, out)`
- `def _count(words, default)`
- `def _repl_path(raw)` - *The `save` argument, preserving spaces and stripping one matching quote pair.*
- `def _require_non_negative(name, value)` - *Refuse a negative count before it silently clamps to zero ticks or an empty world.*

---

### [`primordia/creature.py`](primordia/creature.py)
> *The creature: one genome plus the mutable per-tick state the engine carries.*

**Size**: `21` lines (`441` bytes)

**Classes:**
- `class Creature` - *A living agent; `species` names the lineage the registry classified it into.*

---

### [`primordia/engine.py`](primordia/engine.py)
> *The deterministic tick loop: metabolism, sensing, action, birth and death.*

**Size**: `476` lines (`23230` bytes)

**Classes:**
- `class Engine` - *The simulation: a world plus its creatures, advanced one deterministic tick at a time.*
  - Method `.__init__(config, seed, founders)`
  - Method `.spawn(genome, x, y, energy)` - *Place one creature on a land tile; the door tests and tools stage a known state with.*
  - Method `.step()` - *Advance one tick: the world updates, then every living creature acts in cid order.*
  - Method `.snapshot_hash()` - *A SHA-256 over the full replay state: tick, RNG, world, creatures, species and fossil.*
  - Method `._found(founders)` - *Seed one ancestral species: a viable template with per-founder jitter around it.*
  - Method `._new_creature(genome, x, y, energy, species_id)`
  - Method `._neighbour_hash()` - *Living creatures by tile index; membership is kept current as they move and die.*
  - Method `._nearby(creature, radius, buckets)` - *Living others within `radius` tiles, in a deterministic tile-then-bucket order.*
  - Method `._tick_creature(creature, buckets, newborns)`
  - Method `._pay_upkeep(creature)`
  - Method `._seek_energy(creature, buckets)`
  - Method `._graze(creature)` - *Eat from the current tile; a pure hunter (diet 1) takes nothing.*
  - Method `._attack(hunter, victim, buckets)` - *One strike; size shields the victim, and the hunter feeds on the damage it deals.*
  - Method `._try_reproduce(creature, buckets)` - *A litter when energy allows and a mate shares the genome; asexual births are rarer.*
  - Method `._birth(parent, parents, buckets)` - *Invest energy into a litter; each child mixes or copies the parental genomes, then mutates.*
  - Method `._wander(creature, buckets)` - *Idle motion: a social pull toward a neighbour first, then a curious random stroll.*
  - Method `._move_towards(creature, x, y, buckets)` - *Step one tile toward (x, y), preferring the larger axis; a fast creature may stride twice.*
  - Method `._move(creature, x, y, buckets)` - *Move one tile and keep the neighbour hash pointing at the creature's new tile.*
  - Method `._random_free_neighbour(creature)`
  - Method `._richest_tile(creature, radius)` - *The most valuable tile in sight: its stock minus a travel cost per step of distance.*
  - Method `._weakest_prey(hunter, others)`
  - Method `._nearest(creature, candidates)`
  - Method `._die(creature, buckets)` - *Death returns the body to the soil and removes the creature from the neighbour hash.*
  - Method `._sense_radius(creature)`
  - Method `._satiation(creature)` - *A creature forages until it can afford a litter, then looks for a mate.*
  - Method `._repro_threshold(creature)`
  - Method `._max_age(creature)`
  - Method `._preferred_temperature(creature)`

---

### [`primordia/fossil.py`](primordia/fossil.py)
> *The fossil record: species sightings, peaks, extinction episodes and a bounded event log.*

**Size**: `80` lines (`3179` bytes)

**Classes:**
- `class FossilEvent` - *One durable moment: a speciation or an extinction, with its tick and lineage ids.*
- `class SpeciesTrace` - *One lineage's sighting history, as censuses accumulate.*
- `class FossilRecord` - *Sightings and events per species; one census miss is one extinction episode.*
  - Method `.__init__(event_cap)`
  - Method `.record_speciation(tick, species_id, ancestor, detail)` - *Note a new lineage; the counter is monotonic even when the window forgets.*
  - Method `.census(counts, tick)` - *Update sightings and peaks from one count per species; a census miss is an episode.*
  - Method `._append(event)`

---

### [`primordia/genome.py`](primordia/genome.py)
> *Primordia genomes: a fixed vector of bounded genes and the operators that vary them.*

**Size**: `113` lines (`5006` bytes)

**Classes:**
- `class GeneSpec` - *One gene: the normalized range it lives in and what the engine decodes it to.*
- `class Genome` - *An immutable gene vector; every gene lies inside its `GeneSpec` range.*
  - Method `.__post_init__()`
  - Method `.trait(name)` - *The value of gene `name`, so readers decode by meaning rather than by index.*
  - Method `.as_dict()` - *The genome as a name-to-value mapping, the shape the save format and web UI read.*
  - Method `.from_dict(data)` - *Rebuild a genome from `as_dict` output; a missing gene raises KeyError.*

**Functions:**
- `def random_genome(rng)` - *A fresh genome with every gene drawn uniformly from its range.*
- `def mutate(genome, rng)` - *A child genome: each gene mutates with `MUTATION_CHANCE_PER_GENE`, then clamps.*
- `def crossover(parent_a, parent_b, rng)` - *A child genome assembled from whole genes of either parent, a coin flip per gene.*
- `def genetic_distance(a, b)` - *Root-mean-square gene difference in [0, 1]; species clustering reads this.*

---

### [`primordia/save.py`](primordia/save.py)
> *Persistence: one versioned JSON snapshot carries a whole run across processes.*

**Size**: `478` lines (`22197` bytes)

**Classes:**
- `class SaveError` - *A save could not be read or written; the message carries Why and Fix lines.*
  - Method `.__init__(summary, why, fix)`

**Functions:**
- `def dump_text(engine)` - *The engine's full state as the compact JSON text `save_to` writes.*
- `def loads(text)` - *Read one save from JSON text with the same verification as `load_from`.*
- `def save_to(engine, path)` - *Write the engine's full state to `path` atomically, rotating the old file to `.bak`.*
- `def load_from(path)` - *Read a saved engine back; quarantine a corrupt file and fall back to its `.bak`.*
- `def _replace(source, target)` - *`os.replace` with a few immediate retries; a busy indexer or scanner is transient.*
- `def _sync_directory(folder)` - *Ask the OS to persist the rename; not every platform allows opening a folder.*
- `def _quarantine(path)` - *Move a corrupt save aside so it can never be mistaken for a good one.*
- `def _read_json(path)`
- `def _engine_to_data(engine)`
- `def _engine_from_data(data)`
- `def _verify_engine(engine)` - *Reject a parseable but inconsistent snapshot before any tick can crash on it.*
- `def _verify_fossil(fossil, species_total, tick)` - *Keep traces and events inside the registry, the run and the declared event window.*
- `def _creature_from(row)`
- `def _species_from(row)`
- `def _fossil_from(data)`

---

### [`primordia/shocks.py`](primordia/shocks.py)
> *God-mode interventions: meteors, blooms, culls, introductions, ice ages and radiation bursts.*

**Size**: `234` lines (`10041` bytes)

**Classes:**
- `class ShockReport` - *What one intervention did, for the operator and the tests.*

**Functions:**
- `def meteor(engine, x, y, radius)` - *Burn a disc: its land tiles lose their food and every creature in it dies unburied.*
- `def bloom(engine, x, y, radius, share)` - *Feed a disc: its land tiles rise toward the food cap without ever passing it.*
- `def cull(engine, share)` - *Thin the population: the weakest share (at least one for a positive share) is removed.*
- `def introduce(engine, count)` - *Release near-clones of the ancestral lineage onto random land tiles.*
- `def predators(engine, count)` - *Release near-clones of a hunter morph built from the ancestral lineage.*
- `def ice_age(engine, share)` - *Climatic chill: land tiles lose a share of food and creatures suffer thermophily stress.*
- `def radiation_burst(engine, share)` - *Mutagenic pulse: a share of living creatures takes a storm of mutations, often speciating.*
- `def _disc(engine, x, y, radius)` - *Every land tile within `radius` Euclidean steps of `(x, y)`, boundary included.*
- `def _inside(dx, dy, radius)` - *True when an offset lies inside the closed disc of `radius`.*
- `def _check_whole(name, value)` - *Refuse floats and booleans before they reach a range() or a tile index.*
- `def _check_spot(engine, x, y)`
- `def _check_radius(radius)`
- `def _check_share(share)`
- `def _census(engine)` - *Record the survivors at the shock tick so a wiped lineage is immediately extinct.*

---

### [`primordia/species.py`](primordia/species.py)
> *Phenetic species: genomes cluster by distance to a founding representative.*

**Size**: `74` lines (`3000` bytes)

**Classes:**
- `class Species` - *A named lineage: who founded it, when, and from which species it split.*
- `class SpeciesRegistry` - *Assigns every genome a species id by distance to each species' founding genome.*
  - Method `.__init__(distance)`
  - Method `.__len__()`
  - Method `.get(species_id)` - *The species record for `species_id`, ids being 1-based in founding order.*
  - Method `.ancestor_of(species_id)` - *The recorded ancestor of a lineage, or 0 for the founder and unknown ids.*
  - Method `.from_species(species, distance)` - *Rebuild a registry from stored records, for example when a save resumes.*
  - Method `.classify(genome, tick, ancestor)` - *The (species_id, is_new) of `genome`; a new species records `ancestor` and `tick`.*

---

### [`primordia/web.py`](primordia/web.py)
> *The observatory: a local web view of a running world, with god-mode interventions.*

**Size**: `1398` lines (`67557` bytes)

**Functions:**
- `def state_payload(engine)` - *The observable facts of one world, as JSON-ready data.*
- `def record_history_point(engine)` - *Capture one snapshot of population and trait trends for time-series charts.*
- `def _save_text_with_history(engine, history, last_shock)` - *The standard save text plus the web session's history and last shock.*
- `def _history_from_save(raw, engine)` - *Validate an optional web-save history and keep it only for this exact tick.*
- `def _last_shock_from_save(raw, engine)` - *Validate the optional web-only last shock before rendering it again.*
- `def _last_shock_line(last_shock)` - *Name the latest intervention, including shocks that have no map radius.*
- `def _history_note(history, fresh, loaded)` - *The empty-history chart note: name a loaded tick, keep the fresh prompt at zero.*
- `def _shock_marker(shock, min_tick, max_tick, x0, y0, pw, ph, x_pos)` - *A dashed line and action label for the last shock inside the history span.*
- `def build_population_svg(history, shock)` - *Render population and living species count over time as an SVG chart.*
- `def build_traits_svg(history, shock)` - *Render average trait trajectories over time as an SVG chart.*
- `def _clean_sort(value)` - *The species-table sort key, falling back to the live-count order.*
- `def _sort_rows(rows, sort)` - *Order species rows by the selected analysis column, id breaking ties.*
- `def _species_header(sort)` - *The species header row: sortable columns link to their order.*
- `def _dashboard_fragment(engine, notice, history, last_shock, sort)` - *The live part of the page: facts, map, tables and charts, rendered as one fragment.*
- `def render_dashboard(engine, auto, notice, history, autoplay, last_shock, sort)` - *The whole dashboard as one HTML page.*
- `def lineage_hue(species_id)` - *The stable hue shared by the species table, the map and the phylogeny.*
- `def build_phylogeny_svg(payload)` - *Render a phylogenetic tree as an SVG cladogram from lineage data.*
- `def _creature_dots(species_counts, hunter_counts)` - *One dot per species: the plain dot for a lone species, fanned quadrants for a mix.*
- `def _stack_title(species_counts, hunter_counts)` - *The hover breakdown behind a tile's stack, empty for an empty tile.*
- `def _map_html(engine, payload, last_shock)` - *The tile grid: food shaded green, water blue, creatures dotted by lineage colour.*
- `def _number_field(name, value, low, high, step)` - *One labelled number input: the visible name also names the request field.*
- `def _closest_lineage_line(engine, payload)` - *The living lineage nearest its speciation threshold, matching the CLI report.*
- `def _god_forms(cx, cy, width, height)` - *The intervention forms, pre-filled with the world's centre.*
- `def make_handler(engine, lock, quiet, history)` - *The HTTP handler bound to one session; every engine touch happens under `lock`.*
- `def make_server(engine, host, port, quiet, history)` - *A server for `engine` on `(host, port)`; port 0 picks a free one.*
- `def serve(engine, host, port, out, open_browser, history)` - *Run the observatory until interrupted; returns the exit code 0.*
- `def _apply_god(engine, path, fields)` - *Map one god-mode POST path onto a shock; bad input raises ValueError.*
- `def _content_length(header, limit)` - *Validate the declared body size before reading; a bad header is a 400, never a wait.*
- `def _query_int(query, name, default, low, high)`
- `def _field_int(fields, name, default)`
- `def _bounded(name, value, low, high)` - *Refuse a value outside the world's safe creation bounds.*
- `def _bounded_float(name, value, low, high)` - *Refuse a non-finite or out-of-range float before world creation.*
- `def _field_float(fields, name, default)`
- `def _error_page(message)` - *A refusal page that names what was rejected and how to fix the request.*

---

### [`primordia/world.py`](primordia/world.py)
> *Primordia's world: the tile grid, its food layer and its drifting temperature field.*

**Size**: `139` lines (`6168` bytes)

**Classes:**
- `class WorldConfig` - *The world's shape and pace: fixed at creation and carried by every save.*
  - Method `.__post_init__()`
- `class World` - *A mutable tile grid: terrain, a regrowing food layer and a seasonal temperature field.*
  - Method `.__init__(config, rng)`
  - Property `.length` - *The number of tiles in the grid.*
  - Method `.index(x, y)` - *The flat storage index of tile (x, y).*
  - Method `.xy(index)` - *The (x, y) of a flat storage index.*
  - Method `.is_land(x, y)` - *True when (x, y) is inside the grid and dry.*
  - Method `.update(tick)` - *One tick of the world: the season drives food growth and the temperature field.*
  - Method `.take_food(index, amount)` - *Remove and return up to `amount` of food; a water tile holds none.*
  - Method `.add_food(index, amount)` - *Return nutrients to a land tile, never past the food cap.*

**Functions:**
- `def _require_int(name, value, minimum)` - *Refuse non-integer shapes and paces before they reach a range() or an index.*
- `def _require_finite(name, value)` - *Refuse strings, NaN and infinity, which poison arithmetic without raising early.*

---

### [`run.py`](run.py)
> *One-click headless run: step a fresh biosphere and print its report.*

**Size**: `28` lines (`890` bytes)

**Functions:**
- `def start(argv)` - *Run one headless biosphere; returns the CLI exit code.*

---

### [`start.py`](start.py)
> *One-click entry point: start the observatory and open it in the browser.*

**Size**: `26` lines (`810` bytes)

**Functions:**
- `def start(argv)` - *Start the web observatory and open its page; returns the CLI exit code.*

---

### [`tests/__init__.py`](tests/__init__.py)
**Size**: `0` lines (`0` bytes)

---

### [`tests/test_analytics.py`](tests/test_analytics.py)
> *Unit tests for the population statistics helpers.*

**Size**: `97` lines (`4706` bytes)

**Classes:**
- `class AnalyticsTests`
  - Method `.test_counts_and_means_on_a_seeded_population()`
  - Method `.test_empty_population_has_no_counts_and_zero_means()`
  - Method `.test_dead_creatures_are_not_counted_or_measured()`
- `class SpeciesMetricsTests`
  - Method `.test_metrics_mirror_the_living_counts_and_stay_inside_the_threshold()`
  - Method `.test_an_empty_population_has_no_metrics()`
  - Method `.test_diet_split_and_mean_age_describe_one_lineage()`
  - Method `.test_near_speciation_counts_creatures_close_to_the_threshold()`
  - Method `.test_zero_threshold_reports_no_near_speciation()`

**Functions:**
- `def flat_genome(value)`
- `def diet_genome(diet)`
- `def land_tiles(engine, count)`

---

### [`tests/test_cli.py`](tests/test_cli.py)
> *Unit tests for the command line: run, resume, stats and the interactive shell.*

**Size**: `260` lines (`12154` bytes)

**Classes:**
- `class CliTests`
  - Method `.setUp()`
  - Method `.run_cli(argv, stdin)`
  - Method `.test_run_reports_a_summary_and_writes_a_save()`
  - Method `.test_resume_continues_the_saved_history()`
  - Method `.test_stats_prints_population_species_and_fossil_counters()`
  - Method `.test_stats_names_the_world_identity_and_kills()`
  - Method `.test_stats_names_the_lineage_closest_to_speciation()`
  - Method `.test_repl_species_rows_carry_drift_and_the_diet_split()`
  - Method `.test_reports_survive_a_zero_speciation_threshold()`
  - Method `.test_missing_save_exits_one_with_why_and_fix()`
  - Method `.test_usage_errors_exit_two()`
  - Method `.test_run_refuses_negative_ticks_and_founders()`
  - Method `.test_run_refuses_a_world_over_the_tile_limit()`
  - Method `.test_resume_and_web_refuse_negative_ticks()`
  - Method `.test_web_refuses_ports_outside_the_valid_range()`
  - Method `.test_require_non_negative_refuses_bools_and_non_ints()`
  - Method `.test_an_impossible_world_exits_two_with_a_fix()`
  - Method `.test_version_flag_prints_the_version()`
  - Method `.test_repl_steps_stats_hashes_saves_and_quits()`
  - Method `.test_repl_save_accepts_a_path_with_spaces()`
  - Method `.test_repl_survives_unknown_commands()`
  - Method `.test_repl_refuses_zero_row_listings()`
  - Method `.test_the_observatory_persists_session_changes_back_to_its_save()`
  - Method `.test_an_untouched_observatory_leaves_its_save_alone()`
  - Method `.test_a_web_pre_roll_is_persisted_when_the_observatory_exits()`
  - Method `.test_a_bare_web_view_leaves_the_save_untouched()`
  - Method `.test_web_open_flag_reaches_the_observatory()`
  - Method `.test_web_pre_roll_records_history_for_the_charts()`
  - Method `.test_a_bare_web_view_starts_history_at_the_current_tick()`
  - Method `.test_repl_fossil_names_extinction_ancestors()`
  - Method `.test_repl_save_error_stays_in_the_shell()`

---

### [`tests/test_engine.py`](tests/test_engine.py)
> *Unit tests for the engine: determinism, invariants and the behavioural mechanics.*

**Size**: `383` lines (`17467` bytes)

**Classes:**
- `class DeterminismTests`
  - Method `.test_same_seed_replays_the_same_history()`
  - Method `.test_different_seeds_diverge()`
  - Method `.test_the_hash_sees_rng_temperature_registry_and_fossil_changes()`
- `class FounderCountTests`
  - Method `.test_the_engine_remembers_its_founder_count()`
  - Method `.test_the_engine_counts_only_the_creatures_it_placed()`
- `class InvariantTests`
  - Method `.test_creatures_stay_alive_on_land_within_bounds()`
  - Method `.test_world_layers_stay_in_their_ranges()`
  - Method `.test_population_dynamics_move_over_time()`
- `class ResilienceTests`
  - Method `.test_an_empty_world_keeps_ticking_without_incident()`
  - Method `.test_a_dead_world_keeps_ticking_and_records_the_extinction()`
- `class BehaviourTests`
  - Method `.test_moving_a_creature_updates_the_neighbour_buckets()`
  - Method `.test_a_dead_creature_leaves_the_neighbour_buckets()`
  - Method `.test_a_newborn_joins_the_neighbour_buckets_at_its_parent()`
  - Method `.test_the_second_stride_stops_on_its_target()`
  - Method `.test_a_blocked_direct_step_never_sidesteps_off_the_target_axis()`
  - Method `.test_grazing_moves_energy_from_the_soil_to_the_grazer()`
  - Method `.test_spawn_refuses_non_finite_or_negative_energy()`
  - Method `.test_grazer_grazes_where_it_stands_instead_of_marching_to_equal_stock()`
  - Method `.test_attack_kills_a_weaker_neighbour_and_feeds_the_hunter()`
  - Method `.test_a_distant_hunter_pursues_instead_of_striking()`
  - Method `.test_a_non_lethal_strike_feeds_the_hunter()`
  - Method `.test_the_hunt_threshold_matches_the_carnivore_split()`
  - Method `.test_a_normal_seeded_run_sustains_carnivores()`
  - Method `.test_an_adjacent_hunter_strikes_without_moving()`
  - Method `.test_a_blocked_hunter_forages_instead_of_freezing()`
  - Method `.test_suicidal_hunter_leaves_the_neighbour_buckets_at_once()`
  - Method `.test_spawned_speciation_names_the_nearest_lineage()`
  - Method `.test_armored_victim_takes_less_damage()`
  - Method `.test_two_creatures_reproduce_and_children_hold_bounded_genomes()`
- `class SpeciesIntegrationTests`
  - Method `.test_founders_start_as_one_species()`
  - Method `.test_every_seed_founds_one_species_for_the_whole_herd()`
  - Method `.test_census_populates_the_fossil_record()`
  - Method `.test_drift_grows_the_registry_over_time()`
- `class PerformanceTests`
  - Method `.test_a_short_default_run_stays_fast()`

**Functions:**
- `def small_engine(seed, founders, **overrides)`
- `def land_tile(engine)`
- `def adjacent_land(engine)`
- `def staged_genome(mutability, **traits)`

---

### [`tests/test_fossil.py`](tests/test_fossil.py)
> *Unit tests for the fossil record: sightings, peaks, extinctions and the event log.*

**Size**: `46` lines (`1910` bytes)

**Classes:**
- `class CensusTests`
  - Method `.test_census_records_first_last_and_peak()`
  - Method `.test_extinction_when_a_species_leaves_the_census()`
  - Method `.test_extinct_species_can_reappear_without_a_new_speciation()`
  - Method `.test_event_log_is_bounded_and_counters_stay_monotonic()`

---

### [`tests/test_genome.py`](tests/test_genome.py)
> *Unit tests for the genome model: bounds, determinism and the variation operators.*

**Size**: `143` lines (`5919` bytes)

**Classes:**
- `class GeneCatalogTests`
  - Method `.test_names_are_unique_and_indexes_match()`
- `class GenomeModelTests`
  - Method `.test_random_genome_is_full_length_and_bounded()`
  - Method `.test_random_genome_is_seeded_reproducible()`
  - Method `.test_genome_rejects_wrong_length()`
  - Method `.test_genome_rejects_out_of_range_gene()`
  - Method `.test_genome_is_immutable()`
  - Method `.test_trait_reads_by_name()`
  - Method `.test_as_dict_and_from_dict_round_trip()`
  - Method `.test_from_dict_requires_every_gene()`
- `class MutationTests`
  - Method `.test_mutation_never_leaves_bounds()`
  - Method `.test_mutation_is_seeded_reproducible()`
  - Method `.test_mutation_changes_genes_over_time()`
  - Method `.test_mutability_gene_scales_the_step()`
  - Method `._drift(genome, seed)`
- `class CrossoverTests`
  - Method `.test_child_genes_come_whole_from_either_parent()`
  - Method `.test_crossover_mixes_both_parents_across_seeds()`
  - Method `.test_crossover_is_seeded_reproducible()`
- `class DistanceTests`
  - Method `.test_distance_is_zero_symmetric_and_bounded()`

**Functions:**
- `def genome_with(mutability)` - *A genome centered at 0.5 with one chosen mutability gene.*

---

### [`tests/test_launchers.py`](tests/test_launchers.py)
> *One-click launchers: present, CRLF-safe on Windows and pointed at start/run.*

**Size**: `79` lines (`3305` bytes)

**Classes:**
- `class LauncherTests`
  - Method `.test_every_launcher_exists()`
  - Method `.test_the_batch_file_uses_crlf()`
  - Method `.test_the_launchers_point_at_start_py()`
  - Method `.test_a_batch_failure_stays_visible()`
  - Method `.test_gitattributes_pins_launcher_line_endings()`
  - Method `.test_start_forwards_flags_to_the_web_command()`
  - Method `.test_the_run_launchers_point_at_run_py()`
  - Method `.test_a_run_batch_failure_stays_visible()`
  - Method `.test_run_forwards_flags_to_the_run_command()`
  - Method `.test_run_with_no_flags_uses_the_cli_defaults()`

---

### [`tests/test_save.py`](tests/test_save.py)
> *Unit tests for persistence: exact round trips, atomic writes, backup fallback and quarantine.*

**Size**: `475` lines (`20791` bytes)

**Classes:**
- `class RoundTripTests`
  - Method `.setUp()`
  - Method `.test_resumed_run_replays_the_same_history()`
  - Method `.test_species_registry_and_fossil_record_survive_the_round_trip()`
  - Method `.test_an_integer_energy_keeps_the_hash_across_the_round_trip()`
  - Method `.test_a_custom_species_threshold_survives_the_round_trip()`
  - Method `.test_a_save_without_a_species_threshold_uses_the_default()`
  - Method `.test_save_carries_the_format_version()`
  - Method `.test_a_newer_save_version_is_refused_without_quarantine()`
  - Method `.test_a_json_file_without_a_version_is_not_taken_for_a_save()`
  - Method `.test_a_shocked_world_round_trips_exactly()`
  - Method `.test_save_text_round_trips_through_loads()`
  - Method `.test_the_founder_count_survives_the_round_trip()`
  - Method `.test_an_old_save_without_a_founder_count_uses_60()`
  - Method `.test_the_kill_count_survives_the_round_trip()`
  - Method `.test_an_old_save_without_kills_uses_zero()`
  - Method `.test_the_last_kill_survives_the_round_trip()`
  - Method `.test_an_old_save_without_a_last_kill_species_uses_none()`
  - Method `.test_an_old_save_without_a_last_kill_uses_none()`
  - Method `.test_species_kill_counts_survive_the_round_trip()`
  - Method `.test_an_old_save_without_kill_counts_uses_empty()`
  - Method `.test_loads_refuses_bad_json_with_why_and_fix()`
  - Method `.test_loads_refuses_a_json_object_that_is_not_a_save()`
  - Method `.test_loads_refuses_a_malformed_fossil_with_why_and_fix()`
  - Method `.test_loads_refuses_a_non_finite_tick()`
  - Method `.test_loads_refuses_a_save_over_the_tile_limit()`
- `class SnapshotValidationTests`
  - Method `.setUp()`
  - Method `.saved_data()`
  - Method `.load_tampered(data)`
  - Method `.assert_refused(data)`
  - Method `.test_a_non_object_fossil_trace_layer_is_refused()`
  - Method `.test_a_short_terrain_layer_is_refused_before_the_tick_loop()`
  - Method `.test_a_short_food_layer_is_refused()`
  - Method `.test_an_out_of_bounds_creature_is_refused()`
  - Method `.test_a_creature_with_an_unknown_species_is_refused()`
  - Method `.test_a_creature_with_non_finite_energy_is_refused()`
  - Method `.test_a_missing_species_record_is_refused()`
  - Method `.test_an_age_outside_the_run_is_refused()`
  - Method `.test_impossible_fossil_dates_are_refused()`
  - Method `.test_duplicate_creature_ids_are_refused()`
  - Method `.test_saving_non_finite_state_is_a_save_error()`
  - Method `.test_a_directory_backup_is_unusable_instead_of_a_raw_oserror()`
- `class AtomicityTests`
  - Method `.setUp()`
  - Method `.test_overwriting_keeps_the_previous_save_as_a_backup()`
  - Method `.test_a_corrupt_save_falls_back_to_the_backup_and_quarantines_the_wreck()`
  - Method `.test_double_corruption_raises_with_why_and_fix()`
  - Method `.test_missing_file_raises_with_guidance()`
  - Method `.test_a_missing_primary_with_a_live_backup_restores_itself()`
  - Method `.test_a_failed_replace_leaves_no_temp_file()`
  - Method `.test_reading_a_folder_raises_a_save_error_not_a_crash()`
  - Method `.test_writing_onto_a_folder_is_refused_before_anything_moves()`
  - Method `.test_a_quarantine_that_cannot_move_the_file_raises_cleanly()`

**Functions:**
- `def small_config(**overrides)` - *A fast test world; the overrides let a test pin what it stages.*
- `def flat_genome()`
- `def land_tile(engine)`

---

### [`tests/test_species.py`](tests/test_species.py)
> *Unit tests for the species registry: phenetic clustering around founding genomes.*

**Size**: `77` lines (`3359` bytes)

**Classes:**
- `class RegistryTests`
  - Method `.test_first_genome_founds_species_one()`
  - Method `.test_near_clones_join_the_same_species()`
  - Method `.test_far_drift_founds_a_new_species_with_its_ancestor()`
  - Method `.test_ancestor_of_returns_the_recorded_ancestor_and_zero_for_unknown()`
  - Method `.test_representative_is_the_founding_genome()`
  - Method `.test_ids_are_monotonic_and_unique()`
  - Method `.test_default_ancestor_resolves_to_the_nearest_species()`
  - Method `.test_impossible_ancestors_are_refused_before_they_corrupt_the_tree()`

**Functions:**
- `def centered(**traits)`

---

### [`tests/test_web.py`](tests/test_web.py)
> *Unit tests for the observatory: state payload, dashboard, god-mode shocks and the server.*

**Size**: `1918` lines (`89319` bytes)

**Classes:**
- `class _FormLabelParser` - *Collect (input name, current label text) pairs from the generated forms.*
  - Method `.__init__()`
  - Method `.handle_starttag(tag, attrs)`
  - Method `.handle_data(data)`
  - Method `.handle_endtag(tag)`
- `class PayloadTests`
  - Method `.test_state_payload_reports_the_living_world()`
  - Method `.test_state_payload_reports_the_seed()`
  - Method `.test_state_payload_reports_hunt_kills()`
  - Method `.test_state_payload_is_json_ready()`
  - Method `.test_state_payload_reports_lineage_drift_and_diet_split()`
  - Method `.test_state_payload_includes_full_lineage()`
- `class DashboardTests`
  - Method `.test_dashboard_carries_the_map_the_tables_and_the_controls()`
  - Method `.test_dashboard_species_table_shows_drift_near_and_diet()`
  - Method `.test_the_species_table_sorts_by_carnivores()`
  - Method `.test_the_species_table_sorts_by_kills()`
  - Method `.test_the_species_table_sorts_by_ancestor()`
  - Method `.test_the_species_id_column_stays_visible_when_scrolled()`
  - Method `.test_the_pinned_species_column_has_an_edge()`
  - Method `.test_the_species_table_sorts_by_drift()`
  - Method `.test_the_species_table_headers_offer_sorts()`
  - Method `.test_auto_refresh_is_optional()`
  - Method `.test_dashboard_renders_phylogenetic_tree()`
  - Method `.test_the_map_carries_a_legend()`
  - Method `.test_the_map_legend_mentions_keyboard_focus()`
  - Method `.test_the_legend_explains_the_shock_outline()`
  - Method `.test_the_map_tiles_highlight_on_hover()`
  - Method `.test_the_map_is_keyboard_inspectable()`
  - Method `.test_the_map_keeps_focus_across_live_steps()`
  - Method `.test_live_steps_keep_panel_scroll_positions()`
  - Method `.test_live_steps_keep_god_form_values()`
  - Method `.test_the_page_notice_survives_early_live_steps()`
  - Method `.test_the_page_notice_expires_without_a_live_swap()`
  - Method `.test_the_inspected_map_tile_scrolls_into_view()`
  - Method `.test_the_map_legend_and_status_stay_outside_the_scroll_area()`
  - Method `.test_a_tall_map_scrolls_inside_its_panel()`
  - Method `.test_the_phylogeny_keeps_node_focus_across_live_steps()`
  - Method `.test_the_map_marks_hunters_with_a_ring()`
  - Method `.test_the_meter_reports_hunt_kills()`
  - Method `.test_the_meter_reports_active_hunters()`
  - Method `.test_the_species_table_reports_lineage_kills()`
  - Method `.test_the_map_marks_the_last_kill()`
  - Method `.test_the_last_kill_falls_back_without_a_species()`
  - Method `.test_the_last_kill_ring_carries_the_hunter_hue()`
  - Method `.test_the_last_shock_is_named_on_the_map()`
  - Method `.test_the_last_shock_line_names_the_tick()`
  - Method `.test_an_ice_age_frosts_the_map()`
  - Method `.test_a_radiation_burst_rings_the_map()`
  - Method `.test_the_topbar_stays_compact_on_a_phone()`
  - Method `.test_the_observatory_honors_reduced_motion()`
  - Method `.test_the_charts_keep_their_reading_width_on_narrow_screens()`
  - Method `.test_the_bloom_form_exposes_its_share()`
  - Method `.test_the_phylogeny_keeps_its_reading_width_on_narrow_screens()`
  - Method `.test_the_phylogeny_nodes_highlight_on_hover()`
  - Method `.test_the_phylogeny_nodes_are_keyboard_focusable()`
  - Method `.test_the_map_and_trends_share_the_main_column()`
  - Method `.test_the_header_names_the_world_seed_and_size()`
  - Method `.test_the_header_names_the_world_founders()`
  - Method `.test_the_header_names_the_water_share()`
  - Method `.test_the_new_world_form_prefills_the_active_seed_and_size()`
  - Method `.test_the_new_world_form_prefills_the_founder_count()`
  - Method `.test_dashboard_carries_the_live_controls_and_start_form()`
  - Method `.test_the_fossil_record_explains_an_empty_history()`
  - Method `.test_the_fossil_record_shows_events_instead_of_the_empty_note()`
  - Method `.test_the_fossil_record_says_when_it_is_truncated()`
  - Method `.test_the_fossil_record_omits_the_count_when_every_event_fits()`
  - Method `.test_the_dashboard_explains_a_dead_world()`
  - Method `.test_the_dashboard_omits_the_dead_world_note_while_alive()`
  - Method `.test_a_lethal_cull_records_its_extinctions_immediately()`
  - Method `.test_meteor_and_ice_age_record_their_extinctions_immediately()`
  - Method `.test_a_lethal_shock_records_a_lineage_new_since_the_census()`
- `class AudioCueTests`
  - Method `.test_the_ui_has_an_opt_in_audio_cue_layer()`
  - Method `.test_each_shock_has_its_own_cue()`
  - Method `.test_the_sound_preference_survives_a_reload()`
- `class SpeedPreferenceTests`
  - Method `.test_the_speed_preference_survives_a_reload()`
- `class SaveFeedbackTests`
  - Method `.test_the_save_link_confirms_the_world_in_a_toast()`
  - Method `.test_the_save_toast_names_the_kill_count()`
- `class SaveWaterTests`
  - Method `.test_the_save_toast_names_the_water_share()`
- `class SavedShockTests`
  - Method `.test_a_web_save_round_trips_the_last_shock()`
  - Method `.test_a_web_save_without_a_shock_stays_clean()`
  - Method `.test_a_malformed_last_shock_is_refused()`
- `class NewWorldNoticeTests`
  - Method `.test_the_new_world_action_keeps_its_notice()`
  - Method `.test_the_new_world_dialog_offers_world_presets()`
  - Method `.test_the_world_presets_show_the_active_choice()`
- `class StepQueueTests`
  - Method `.test_the_ui_queues_steps_requested_during_a_load()`
- `class UiFormTests`
  - Method `.test_the_ui_posts_forms_as_urlencoded_pairs()`
- `class GodModeBoundTests`
  - Method `.test_every_share_field_excludes_zero()`
  - Method `.test_invalid_form_fields_are_visibly_marked()`
- `class GodModeLabelTests`
  - Method `.test_every_god_input_has_a_visible_label()`
- `class ClosestLineageTests`
  - Method `.test_dashboard_reports_the_closest_lineage()`
  - Method `.test_dashboard_uses_a_zero_threshold_fallback()`
- `class FossilAncestorTests`
  - Method `.test_extinction_events_name_the_registry_ancestor()`
- `class LineageColorTests`
  - Method `.test_the_species_table_matches_the_map_hues()`
- `class ShockHighlightTests`
  - Method `.test_a_spatial_shock_is_highlighted_on_the_map()`
- `class MapStackTests`
  - Method `.test_a_stacked_tile_reports_every_creature()`
  - Method `.test_a_mixed_tile_draws_one_dot_per_species()`
  - Method `.test_a_single_creature_tile_keeps_the_plain_dot()`
- `class MapTemperatureTests`
  - Method `.test_each_tile_reports_its_temperature()`
- `class WorldWaterFormTests`
  - Method `.test_the_new_world_form_names_the_water_share()`
- `class WorldPresetWaterTests`
  - Method `.test_the_presets_fill_the_water_share()`
- `class PhylogenyTests`
  - Method `.test_empty_lineage_renders_fallback_svg()`
  - Method `.test_populated_lineage_renders_cladogram_nodes_and_branches()`
- `class TimeSeriesTests`
  - Method `.test_the_trend_charts_mark_the_last_shock()`
  - Method `.test_the_population_chart_labels_both_axes()`
  - Method `.test_a_loaded_single_point_names_the_tick()`
  - Method `.test_a_single_point_note_does_not_share_the_dot_column()`
  - Method `.test_single_point_trait_markers_have_distinct_x_positions()`
  - Method `.test_a_fresh_single_point_keeps_the_prompt()`
  - Method `.test_population_svg_renders_polylines()`
  - Method `.test_traits_svg_renders_trait_polylines()`
- `class MeteorTests`
  - Method `.test_meteor_strips_food_and_kills_within_its_radius()`
- `class BloomTests`
  - Method `.test_bloom_raises_food_toward_the_cap_without_passing_it()`
- `class CullTests`
  - Method `.test_cull_removes_the_weakest_share_deterministically()`
  - Method `.test_a_small_cull_still_removes_one_creature()`
- `class IntroduceTests`
  - Method `.test_introduce_releases_near_clones_of_the_founder_lineage()`
- `class PredatorTests`
  - Method `.test_predators_release_hunter_morphs()`
  - Method `.test_the_predator_shock_does_not_collapse_the_prey_base()`
  - Method `.test_a_released_predator_kills_a_smaller_neighbour()`
  - Method `.test_predators_refuse_bad_counts()`
  - Method `.test_predators_need_an_ancestral_lineage()`
- `class IceAgeTests`
  - Method `.test_ice_age_reduces_food_and_stresses_population()`
- `class RadiationBurstTests`
  - Method `.test_radiation_burst_mutates_genes_and_triggers_speciation()`
  - Method `.test_radiation_burst_speciates_at_the_default_share()`
- `class DiscGeometryTests`
  - Method `.test_meteor_and_bloom_sweep_a_disc_not_a_square()`
- `class ValidationTests`
  - Method `.test_shocks_reject_impossible_parameters()`
  - Method `.test_shocks_refuse_values_that_are_not_whole_numbers()`
- `class HttpSmokeTests`
  - Method `.setUpClass()`
  - Method `.tearDownClass()`
  - Method `.test_dashboard_state_and_save_are_served()`
  - Method `.test_save_filename_names_the_seed_and_size()`
  - Method `.test_favicon_is_answered_quietly()`
  - Method `.test_an_oversized_form_body_is_refused()`
  - Method `.test_step_query_advances_the_clock()`
  - Method `.test_a_malformed_content_length_is_refused_with_the_400_page()`
  - Method `.test_a_negative_content_length_is_refused_instead_of_read_to_eof()`
  - Method `._raw_post(header)`
  - Method `.test_god_mode_form_mutates_the_world()`
  - Method `.test_god_mode_ice_age_and_radiation_burst_mutate_world()`
  - Method `.test_history_json_endpoint_served()`
- `class ServeTests`
  - Method `.test_an_impossible_port_raises_a_save_error_asking_for_another()`
  - Method `.test_a_public_bind_warns_that_there_is_no_authentication()`
  - Method `.test_a_loopback_bind_stays_quiet()`
  - Method `.test_open_browser_opens_the_playing_page()`
  - Method `.test_serve_passes_a_pre_rolled_history_to_the_server()`
- `class ObservatoryServerCase` - *A real socket on a free port, torn down with the test.*
  - Method `.start_observatory(engine, history)`
- `class SaveFilenameTests`
  - Method `.setUp()`
  - Method `.test_the_save_filename_names_the_kill_count()`
- `class LiveFragmentTests`
  - Method `.setUp()`
  - Method `.test_live_fragment_steps_the_world_without_a_page_shell()`
  - Method `.test_live_refuses_a_negative_step()`
  - Method `.test_static_assets_are_served_and_unknown_ones_are_not()`
- `class HistoryTests`
  - Method `.test_a_supplied_history_is_served_and_capped_to_the_ring()`
  - Method `.test_a_web_save_carries_the_served_history()`
- `class NewWorldTests`
  - Method `.setUp()`
  - Method `._post(fields, as_ui)`
  - Method `._state()`
  - Method `.test_new_world_resets_the_session_and_its_history()`
  - Method `.test_a_water_only_new_world_names_the_founders_it_placed()`
  - Method `.test_new_world_sets_the_water_ratio()`
  - Method `.test_new_world_notice_names_the_water_share()`
  - Method `.test_the_load_notice_names_the_water_share()`
  - Method `.test_the_save_filename_names_the_water_share()`
  - Method `.test_new_world_refuses_out_of_bounds_water()`
  - Method `.test_new_world_refuses_out_of_bounds_fields_as_json()`
  - Method `.test_a_plain_form_new_world_redirects_to_the_playing_page()`
  - Method `.test_new_world_swaps_in_place_so_a_save_path_still_sees_it()`
- `class OpenSaveTests`
  - Method `.setUp()`
  - Method `._post(payload)`
  - Method `.test_an_uploaded_save_replaces_the_session()`
  - Method `.test_an_uploaded_web_save_restores_its_history()`
  - Method `.test_a_stale_saved_history_is_ignored()`
  - Method `.test_the_load_notice_names_the_world_shape_and_seed()`
  - Method `.test_the_load_notice_names_the_founders()`
  - Method `.test_the_load_notice_names_the_kills()`
  - Method `.test_a_bad_upload_is_refused_and_leaves_the_world()`
  - Method `.test_an_oversized_upload_is_refused_before_reading()`
  - Method `.test_a_malformed_snapshot_is_refused_as_json()`
- `class OpenSaveUiTests`
  - Method `.test_the_ui_uploads_a_save_to_the_load_endpoint()`
- `class ShockHighlightServerTests`
  - Method `.setUp()`
  - Method `._post(path, fields)`
  - Method `._live()`
  - Method `.test_a_meteor_stays_highlighted_until_the_next_shock()`
  - Method `.test_an_ice_age_is_named_in_the_live_fragment()`
- `class JsonShockTests`
  - Method `.setUp()`
  - Method `.test_a_ui_shock_returns_a_json_notice_and_mutates_the_world()`
  - Method `.test_a_refused_ui_shock_is_json_with_a_reason()`
  - Method `.test_the_predator_shock_route_adds_carnivores()`
  - Method `.test_a_zero_cull_share_is_refused_by_the_server()`

**Functions:**
- `def small_engine(seed, founders, **overrides)`
- `def flat_genome()`
- `def land_tile(engine, skip)`
- `def raw_post(base, path, header)` - *One raw POST with the given header lines; reads the full declared response body.*

---

### [`tests/test_world.py`](tests/test_world.py)
> *Unit tests for the world: terrain, the food layer and the temperature field.*

**Size**: `159` lines (`6098` bytes)

**Classes:**
- `class TerrainTests`
  - Method `.test_terrain_is_binary_and_holds_land()`
  - Method `.test_index_and_xy_round_trip()`
  - Method `.test_generation_is_seeded_reproducible()`
- `class FoodTests`
  - Method `.test_land_starts_with_standing_biomass()`
  - Method `.test_food_regrows_but_never_exceeds_the_cap()`
  - Method `.test_water_tiles_are_barren()`
  - Method `.test_take_food_is_bounded_and_leaves_no_debt()`
  - Method `.test_add_food_returns_a_carcass_to_the_soil()`
- `class TemperatureTests`
  - Method `.test_temperature_stays_in_the_unit_interval()`
  - Method `.test_temperature_advances_seasonally()`
  - Method `.test_food_growth_follows_the_season()`
- `class ConfigValidationTests`
  - Method `.test_the_default_config_is_valid()`
  - Method `.test_impossible_configs_are_refused_at_construction()`
  - Method `.test_non_integer_shapes_and_paces_are_refused()`
  - Method `.test_a_world_larger_than_the_tile_limit_is_refused()`
  - Method `.test_non_finite_and_wrong_typed_numbers_are_refused()`

**Functions:**
- `def make_world(seed, **overrides)`

---
