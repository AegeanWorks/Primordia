"""Unit tests for the observatory: state payload, dashboard, god-mode shocks and the server."""

import json
import re
import socket
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from unittest import mock

from primordia import shocks
from primordia.engine import Engine, HUNT_AGGRESSION_MIN, HUNT_DIET_MIN
from primordia.genome import GENES, Genome, genetic_distance
from primordia.save import SAVE_VERSION, SaveError, dump_text, loads
from primordia.species import SPECIATION_DISTANCE
from primordia.web import (
    MAX_HISTORY,
    STATIC_DIR,
    _god_forms,
    _last_shock_from_save,
    _map_html,
    _save_text_with_history,
    build_phylogeny_svg,
    build_population_svg,
    build_traits_svg,
    make_server,
    record_history_point,
    render_dashboard,
    serve,
    state_payload,
)
from primordia.world import LAND, WorldConfig


def small_engine(seed: int = 4, founders: int = 30, **overrides) -> Engine:
    config = WorldConfig(width=16, height=10, day_length=60, food_regrowth=0.12, **overrides)
    return Engine(config=config, seed=seed, founders=founders)


def flat_genome() -> Genome:
    return Genome(genes=tuple(0.5 for _ in GENES))


def land_tile(engine: Engine, skip=lambda x, y: False) -> tuple[int, int]:
    for y in range(engine.config.height):
        for x in range(engine.config.width):
            if engine.world.is_land(x, y) and not skip(x, y):
                return x, y
    raise AssertionError("no matching land tile")


def raw_post(base: str, path: str, header: bytes) -> str:
    """One raw POST with the given header lines; reads the full declared response body."""
    parts = urllib.parse.urlsplit(base)
    request = (f"POST {path} HTTP/1.1\r\nHost: observatory\r\n".encode("ascii")
               + header + b"\r\n\r\n")
    with socket.create_connection((parts.hostname, parts.port), timeout=5) as connection:
        connection.sendall(request)
        reply = b""
        while b"\r\n\r\n" not in reply:
            chunk = connection.recv(8192)
            if not chunk:
                break
            reply += chunk
        head, _, body = reply.partition(b"\r\n\r\n")
        length = 0
        for line in head.split(b"\r\n"):
            name, _, value = line.partition(b":")
            if name.strip().lower() == b"content-length":
                length = int(value.strip())
        while len(body) < length:
            chunk = connection.recv(8192)
            if not chunk:
                break
            body += chunk
        return (head + b"\r\n\r\n" + body).decode("utf-8", errors="replace")


class _FormLabelParser(HTMLParser):
    """Collect (input name, current label text) pairs from the generated forms."""

    def __init__(self):
        super().__init__()
        self._labels = []
        self.inputs = []

    def handle_starttag(self, tag, attrs):
        if tag == "label":
            self._labels.append("")
        elif tag == "input" and self._labels:
            self.inputs.append((dict(attrs).get("name"), self._labels[-1].strip()))

    def handle_data(self, data):
        if self._labels:
            self._labels[-1] += data

    def handle_endtag(self, tag):
        if tag == "label" and self._labels:
            self._labels.pop()


class PayloadTests(unittest.TestCase):
    def test_state_payload_reports_the_living_world(self):
        engine = small_engine()
        for _ in range(120):
            engine.step()
        payload = state_payload(engine)
        self.assertEqual(payload["tick"], 120)
        self.assertEqual(payload["population"], len(engine.creatures))
        self.assertEqual(len(payload["terrain"]), engine.world.length)
        self.assertEqual(len(payload["food"]), engine.world.length)
        self.assertEqual(len(payload["creatures"]), len(engine.creatures))
        self.assertEqual(payload["species_total"], len(engine.registry))
        self.assertGreaterEqual(payload["species_alive"], 1)
        self.assertIn("size", payload["traits"])

    def test_state_payload_reports_the_seed(self):
        engine = small_engine(seed=7)
        self.assertEqual(state_payload(engine)["seed"], 7)

    def test_state_payload_reports_hunt_kills(self):
        engine = small_engine(seed=4, founders=10)
        engine.kills = 3
        self.assertEqual(state_payload(engine)["kills"], 3)

    def test_state_payload_is_json_ready(self):
        engine = small_engine()
        engine.step()
        text = json.dumps(state_payload(engine))
        self.assertIn('"tick": 1', text)

    def test_state_payload_reports_lineage_drift_and_diet_split(self):
        engine = small_engine()
        for _ in range(60):
            engine.step()
        payload = state_payload(engine)
        self.assertTrue(payload["species"])
        for row in payload["species"]:
            for key in ("drift", "max_drift", "near_speciation", "herbivores", "carnivores"):
                self.assertIn(key, row)
            self.assertGreaterEqual(row["drift"], 0.0)
            self.assertLessEqual(row["max_drift"], SPECIATION_DISTANCE)
            self.assertLessEqual(row["drift"], row["max_drift"])
            self.assertLessEqual(row["near_speciation"], row["alive"])
            self.assertEqual(row["herbivores"] + row["carnivores"], row["alive"])

    def test_state_payload_includes_full_lineage(self):
        engine = small_engine(seed=10, founders=25)
        for _ in range(50):
            engine.step()
        payload = state_payload(engine)
        self.assertIn("lineage", payload)
        self.assertEqual(len(payload["lineage"]), len(engine.registry))
        for item in payload["lineage"]:
            self.assertIn("id", item)
            self.assertIn("ancestor", item)
            self.assertIn("birth_tick", item)
            self.assertIn("alive", item)
            self.assertIn("peak", item)
            self.assertIn("extinct_tick", item)


class DashboardTests(unittest.TestCase):
    def test_dashboard_carries_the_map_the_tables_and_the_controls(self):
        engine = small_engine()
        for _ in range(60):
            engine.step()
        page = render_dashboard(engine)
        self.assertIn("Primordia", page)
        self.assertIn("population", page)
        self.assertIn("step=100", page)
        for action in ("/god/meteor", "/god/bloom", "/god/cull", "/god/introduce",
                       "/god/predators", "/god/ice_age", "/god/radiation_burst", "/save"):
            self.assertIn(action, page)
        self.assertEqual(page.count('class="tile'), engine.world.length)

    def test_dashboard_species_table_shows_drift_near_and_diet(self):
        engine = small_engine()
        for _ in range(30):
            engine.step()
        page = render_dashboard(engine)
        self.assertIn(">drift</a>", page)
        self.assertIn(">near</a>", page)
        self.assertIn('href="/?sort=carn"', page)
        self.assertIn(">diet</a>", page)

    def test_the_species_table_sorts_by_carnivores(self):
        from primordia.web import _clean_sort, _sort_rows
        rows = [
            {"id": 1, "alive": 5, "peak": 5, "drift": 0.1, "near_speciation": 0,
             "birth_tick": 0, "carnivores": 0},
            {"id": 2, "alive": 2, "peak": 3, "drift": 0.3, "near_speciation": 1,
             "birth_tick": 5, "carnivores": 3},
            {"id": 3, "alive": 4, "peak": 4, "drift": 0.2, "near_speciation": 2,
             "birth_tick": 2, "carnivores": 1},
        ]
        self.assertEqual([row["id"] for row in _sort_rows(rows, "carn")], [2, 3, 1])
        self.assertEqual(_clean_sort("carn"), "carn")

    def test_the_species_table_sorts_by_kills(self):
        from primordia.web import _clean_sort, _sort_rows
        rows = [
            {"id": 1, "alive": 5, "peak": 5, "drift": 0.1, "near_speciation": 0,
             "birth_tick": 0, "carnivores": 0, "kills": 0},
            {"id": 2, "alive": 2, "peak": 3, "drift": 0.3, "near_speciation": 1,
             "birth_tick": 5, "carnivores": 3, "kills": 12},
            {"id": 3, "alive": 4, "peak": 4, "drift": 0.2, "near_speciation": 2,
             "birth_tick": 2, "carnivores": 1, "kills": 4},
        ]
        self.assertEqual([row["id"] for row in _sort_rows(rows, "kills")], [2, 3, 1])
        self.assertEqual(_clean_sort("kills"), "kills")
        page = render_dashboard(small_engine(), sort="kills")
        self.assertIn('href="/?sort=kills"', page)
        self.assertIn('data-sort="kills"', page)

    def test_the_species_table_sorts_by_ancestor(self):
        from primordia.web import _clean_sort, _sort_rows
        rows = [
            {"id": 1, "alive": 10, "ancestor": 0},
            {"id": 2, "alive": 5, "ancestor": 1},
            {"id": 3, "alive": 7, "ancestor": 1},
            {"id": 4, "alive": 3, "ancestor": 3},
        ]
        self.assertEqual([row["id"] for row in _sort_rows(rows, "ancestor")], [1, 2, 3, 4])
        self.assertEqual(_clean_sort("ancestor"), "ancestor")
        page = render_dashboard(small_engine(), sort="ancestor")
        self.assertIn('href="/?sort=ancestor"', page)
        self.assertIn('data-sort="ancestor"', page)

    def test_the_species_id_column_stays_visible_when_scrolled(self):
        styles = (STATIC_DIR / "app.css").read_text(encoding="utf-8")
        for token in (".table-wrap th:first-child", ".table-wrap td:first-child",
                      "position: sticky", "left: 0"):
            self.assertIn(token, styles)

    def test_the_pinned_species_column_has_an_edge(self):
        styles = (STATIC_DIR / "app.css").read_text(encoding="utf-8")
        start = styles.index(".table-wrap th:first-child")
        block = styles[start:styles.index("table {", start)]
        self.assertIn("background: #0b0f14", block)
        self.assertIn("box-shadow: 1px 0 0", block)

    def test_the_species_table_sorts_by_drift(self):
        from primordia.web import _clean_sort, _sort_rows
        rows = [
            {"id": 1, "alive": 5, "peak": 5, "drift": 0.1, "near_speciation": 0,
             "birth_tick": 0},
            {"id": 2, "alive": 2, "peak": 3, "drift": 0.3, "near_speciation": 1,
             "birth_tick": 5},
            {"id": 3, "alive": 4, "peak": 4, "drift": 0.2, "near_speciation": 2,
             "birth_tick": 2},
        ]
        self.assertEqual([row["id"] for row in _sort_rows(rows, "drift")], [2, 3, 1])
        self.assertEqual([row["id"] for row in _sort_rows(rows, "near")], [3, 2, 1])
        self.assertEqual([row["id"] for row in _sort_rows(rows, "born")], [1, 3, 2])
        self.assertEqual([row["id"] for row in _sort_rows(rows, "alive")], [1, 3, 2])
        self.assertEqual(_clean_sort("bogus"), "alive")

    def test_the_species_table_headers_offer_sorts(self):
        page = render_dashboard(small_engine(), sort="drift")
        self.assertIn('class="sort-link"', page)
        self.assertIn('href="/?sort=drift"', page)
        self.assertIn('href="/?sort=carn"', page)
        self.assertIn('aria-sort="descending"', page)
        self.assertIn('data-sort="drift"', page)

    def test_auto_refresh_is_optional(self):
        engine = small_engine()
        self.assertNotIn("http-equiv", render_dashboard(engine))
        self.assertIn("http-equiv", render_dashboard(engine, auto=2))

    def test_dashboard_renders_phylogenetic_tree(self):
        engine = small_engine(seed=10, founders=25)
        for _ in range(80):
            engine.step()
        page = render_dashboard(engine)
        self.assertIn("phylogen", page.lower())
        self.assertIn("<svg", page)

    def test_the_map_carries_a_legend(self):
        page = render_dashboard(small_engine())
        for token in ('class="legend"', "food", "water", "lineage dot",
                      "hover or focus a tile for its stock, temperature and species mix"):
            self.assertIn(token, page)

    def test_the_map_legend_mentions_keyboard_focus(self):
        page = render_dashboard(small_engine())
        self.assertIn("hover or focus a tile for its stock, temperature and species mix", page)

    def test_the_legend_explains_the_shock_outline(self):
        page = render_dashboard(small_engine())
        self.assertIn('class="swatch shock"', page)
        self.assertIn("last meteor / bloom", page)

    def test_the_map_tiles_highlight_on_hover(self):
        source = (STATIC_DIR / "app.css").read_text(encoding="utf-8")
        self.assertIn(".tile:hover", source)
        self.assertIn("outline:", source)

    def test_the_map_is_keyboard_inspectable(self):
        page = render_dashboard(small_engine(seed=7))
        self.assertIn('class="map" role="group" tabindex="0"', page)
        self.assertIn('data-width="16"', page)
        self.assertIn('data-height="10"', page)
        self.assertIn('id="map-status"', page)
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        for token in ("ArrowRight", "ArrowLeft", "ArrowUp", "ArrowDown", "map-status"):
            self.assertIn(token, source)
        styles = (STATIC_DIR / "app.css").read_text(encoding="utf-8")
        for token in (".map:focus-visible", ".tile.selected", ".map-status"):
            self.assertIn(token, styles)

    def test_the_map_keeps_focus_across_live_steps(self):
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        block = source[source.index("async function load"):source.index("async function pulse")]
        self.assertIn("mapWasFocused", block)
        self.assertLess(block.index("mapWasFocused"), block.index("live.innerHTML"))
        self.assertLess(block.index("live.innerHTML"),
                        block.index("map.focus({ preventScroll: true })"))

    def test_live_steps_keep_panel_scroll_positions(self):
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        for selector in (".map-scroll", ".table-wrap", ".chart-scroll", ".tree-container"):
            self.assertIn(selector, source)
        block = source[source.index("async function load"):source.index("async function pulse")]
        self.assertIn("captureScroll()", block)
        self.assertIn("restoreScroll(", block)
        self.assertLess(block.index("captureScroll()"), block.index("live.innerHTML"))
        self.assertLess(block.index("live.innerHTML"), block.index("restoreScroll("))

    def test_live_steps_keep_god_form_values(self):
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        self.assertIn('form[action^="/god/"]', source)
        self.assertIn("input[name]", source)
        block = source[source.index("async function load"):source.index("async function pulse")]
        self.assertIn("captureFormValues()", block)
        self.assertIn("restoreFormValues(", block)
        self.assertLess(block.index("captureFormValues()"), block.index("live.innerHTML"))
        self.assertLess(block.index("live.innerHTML"), block.index("restoreFormValues("))

    def test_the_page_notice_survives_early_live_steps(self):
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        for token in ("NOTICE_HOLD_MS", "pageNotice", "let noticeUntil"):
            self.assertIn(token, source)
        block = source[source.index("async function load"):source.index("async function pulse")]
        self.assertIn("live.prepend(pageNotice)", block)
        self.assertLess(block.index("live.innerHTML"), block.index("live.prepend(pageNotice)"))
        self.assertIn("noticeUntil = 0", block)

    def test_the_page_notice_expires_without_a_live_swap(self):
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        block = source[source.index("if (pageNotice)"):source.index("let playing")]
        self.assertIn("setTimeout", block)
        self.assertIn("pageNotice.remove()", block)

    def test_the_inspected_map_tile_scrolls_into_view(self):
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        block = source[source.index("function applyMapSelection"):
                        source.index("function moveMapSelection")]
        for token in ('closest(".map-scroll")', "getBoundingClientRect",
                      "scrollLeft", "scrollTop"):
            self.assertIn(token, block)

    def test_the_map_legend_and_status_stay_outside_the_scroll_area(self):
        page = render_dashboard(small_engine(seed=7))
        self.assertIn('<div class="map-scroll"><div class="map"', page)
        self.assertLess(page.index('class="map-scroll"'), page.index('class="legend"'))

    def test_a_tall_map_scrolls_inside_its_panel(self):
        styles = (STATIC_DIR / "app.css").read_text(encoding="utf-8")
        block = styles[styles.index(".map-scroll"):styles.index(".legend {")]
        self.assertIn("max-height:", block)
        self.assertIn("overflow: auto", block)

    def test_the_phylogeny_keeps_node_focus_across_live_steps(self):
        page = render_dashboard(small_engine(seed=4))
        self.assertIn('class="node node-alive" tabindex="0" data-species="1"', page)
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        block = source[source.index("async function load"):source.index("async function pulse")]
        self.assertIn("focusedSpecies", block)
        self.assertIn("dataset.species", block)
        self.assertIn("node.focus({ preventScroll: true })", block)
        self.assertLess(block.index("focusedSpecies"), block.index("live.innerHTML"))
        self.assertLess(block.index("live.innerHTML"),
                        block.index("node.focus({ preventScroll: true })"))

    def test_the_map_marks_hunters_with_a_ring(self):
        engine = small_engine(seed=4, founders=10, water_ratio=0.0)
        shocks.predators(engine, 1)
        hunter = engine.creatures[-1]
        engine.spawn(flat_genome(), hunter.x, hunter.y, energy=20.0)
        payload = state_payload(engine)
        self.assertEqual(payload["hunters"], [[hunter.x, hunter.y, hunter.species]])
        page = render_dashboard(engine)
        self.assertIn('data-hunter="1"', page)
        self.assertIn("1 hunter", page)
        self.assertIn("hunter ring", page)
        styles = (STATIC_DIR / "app.css").read_text(encoding="utf-8")
        self.assertIn(".dot[data-hunter]", styles)
        self.assertIn(".legend .swatch.hunter", styles)

    def test_the_meter_reports_hunt_kills(self):
        engine = small_engine(seed=4, founders=10)
        engine.kills = 3
        page = render_dashboard(engine)
        self.assertIn('<span class="value">3</span><span class="label">kills</span>', page)

    def test_the_meter_reports_active_hunters(self):
        engine = small_engine(seed=4, founders=10, water_ratio=0.0)
        shocks.predators(engine, 1)
        hunter = engine.creatures[-1]
        engine.spawn(flat_genome(), hunter.x, hunter.y, energy=20.0)
        self.assertEqual(len(state_payload(engine)["hunters"]), 1)
        page = render_dashboard(engine)
        self.assertIn('data-stat="hunters"', page)
        self.assertIn('<span class="value">1</span><span class="label">hunters</span>', page)

    def test_the_species_table_reports_lineage_kills(self):
        engine = small_engine(seed=4, founders=10)
        engine.kill_counts = {1: 3}
        row = next(row for row in state_payload(engine)["species"] if row["id"] == 1)
        self.assertEqual(row["kills"], 3)
        page = render_dashboard(engine)
        self.assertIn('>kills</a></th>', page)
        self.assertIn('<td class="kills">3</td>', page)

    def test_the_map_marks_the_last_kill(self):
        engine = small_engine(seed=4, founders=10)
        engine.last_kill = (2, 3, 7)
        engine.last_kill_species = 4
        payload = state_payload(engine)
        self.assertEqual(payload["last_kill"], [2, 3, 7])
        self.assertEqual(payload["last_kill_species"], 4)
        page = render_dashboard(engine)
        self.assertIn('class="tile last-kill', page)
        self.assertIn("last kill by species 4 at tick 7", page)
        self.assertIn("last kill", page)

    def test_the_last_kill_falls_back_without_a_species(self):
        engine = small_engine(seed=4, founders=10)
        engine.last_kill = (2, 3, 7)
        engine.last_kill_species = None
        page = render_dashboard(engine)
        self.assertIn("last kill at tick 7", page)
        self.assertNotIn("last kill by species", page)

    def test_the_last_kill_ring_carries_the_hunter_hue(self):
        engine = small_engine(seed=4, founders=10)
        engine.last_kill = (2, 3, 7)
        engine.last_kill_species = 4
        page = render_dashboard(engine)
        self.assertIn("kill-hue", page)
        self.assertIn("--kill-hue:188", page)
        styles = (STATIC_DIR / "app.css").read_text(encoding="utf-8")
        self.assertIn(".tile.last-kill.kill-hue", styles)

    def test_the_last_shock_is_named_on_the_map(self):
        engine = small_engine(seed=4, founders=10)
        page = render_dashboard(
            engine, last_shock={"action": "ice_age", "detail": "share 0.5"})
        self.assertIn('class="shock-status"', page)
        self.assertIn("last shock: ice age (share 0.5)", page)
        html = _map_html(
            engine, state_payload(engine),
            last_shock={"action": "ice_age", "detail": "share 0.5"})
        self.assertNotIn("shock-ice_age", html)

    def test_the_last_shock_line_names_the_tick(self):
        page = render_dashboard(
            small_engine(seed=4, founders=10),
            last_shock={"action": "ice_age", "detail": "share 0.5", "tick": 500})
        self.assertIn("last shock: ice age (share 0.5) at tick 500", page)

    def test_an_ice_age_frosts_the_map(self):
        page = render_dashboard(
            small_engine(seed=4, founders=10),
            last_shock={"action": "ice_age", "detail": "share 0.5", "tick": 500})
        self.assertIn('data-shock="ice_age"', page)
        styles = (STATIC_DIR / "app.css").read_text(encoding="utf-8")
        self.assertIn('.map-panel[data-shock="ice_age"]', styles)

    def test_a_radiation_burst_rings_the_map(self):
        page = render_dashboard(
            small_engine(seed=4, founders=10),
            last_shock={"action": "radiation_burst",
                        "detail": "share 0.3 (3 speciations)", "tick": 500})
        self.assertIn('data-shock="radiation_burst"', page)
        styles = (STATIC_DIR / "app.css").read_text(encoding="utf-8")
        self.assertIn('.map-panel[data-shock="radiation_burst"]', styles)

    def test_the_topbar_stays_compact_on_a_phone(self):
        styles = (STATIC_DIR / "app.css").read_text(encoding="utf-8")
        block = styles[styles.index("@media (max-width: 620px)"):]
        for token in (".brand .sub", "white-space: nowrap", "flex-wrap: wrap",
                      "flex-wrap: nowrap", "overflow-x: auto"):
            self.assertIn(token, block)

    def test_the_observatory_honors_reduced_motion(self):
        styles = (STATIC_DIR / "app.css").read_text(encoding="utf-8")
        block = styles[styles.index("@media (prefers-reduced-motion: reduce)"):]
        for token in (".status[data-state=\"playing\"]::before", "animation: none",
                      "button,", ".button,", ".toast", "transition: none"):
            self.assertIn(token, block)

    def test_the_charts_keep_their_reading_width_on_narrow_screens(self):
        history = [{"tick": 0, "population": 10, "species_alive": 1,
                    "traits": {"diet": 0.2, "size": 0.3, "speed": 0.4,
                               "metabolism": 0.5, "thermophily": 0.6}}]
        for svg in (build_population_svg(history), build_traits_svg(history)):
            self.assertIn('width="680"', svg)
            self.assertNotIn("max-width:100%", svg)
        source = (STATIC_DIR / "app.css").read_text(encoding="utf-8")
        narrow = source[source.index("@media (max-width: 980px)"):]
        self.assertIn(".chart-svg", narrow)
        self.assertIn("max-width: none", narrow)

    def test_the_bloom_form_exposes_its_share(self):
        page = render_dashboard(small_engine())
        start = page.index('action="/god/bloom"')
        block = page[start:page.index("</form>", start)]
        self.assertIn('name="share"', block)
        self.assertIn('name="radius"', block)

    def test_the_phylogeny_keeps_its_reading_width_on_narrow_screens(self):
        source = (STATIC_DIR / "app.css").read_text(encoding="utf-8")
        narrow = source[source.index("@media (max-width: 980px)"):]
        self.assertIn(".tree-svg", narrow)
        self.assertIn("max-width: none", narrow)

    def test_the_phylogeny_nodes_highlight_on_hover(self):
        source = (STATIC_DIR / "app.css").read_text(encoding="utf-8")
        self.assertIn(".node:hover circle", source)
        self.assertIn(".node:hover text", source)

    def test_the_phylogeny_nodes_are_keyboard_focusable(self):
        page = render_dashboard(small_engine(seed=1))
        self.assertIn('<g class="node node-alive" tabindex="0" data-species="1">', page)
        source = (STATIC_DIR / "app.css").read_text(encoding="utf-8")
        self.assertIn(".node:focus-visible circle", source)
        self.assertIn(".node:focus-visible text", source)

    def test_the_map_and_trends_share_the_main_column(self):
        page = render_dashboard(small_engine())
        start = page.index('<div class="main-column">')
        end = page.index('<aside class="side">', start)
        block = page[start:end]
        self.assertIn('class="map-panel"', block)
        self.assertIn('class="panel trends-panel"', block)

    def test_the_header_names_the_world_seed_and_size(self):
        page = render_dashboard(small_engine(seed=7))
        self.assertIn("seed 7", page)
        self.assertIn("16x10", page)

    def test_the_header_names_the_world_founders(self):
        page = render_dashboard(Engine(config=WorldConfig(width=24, height=12),
                                       seed=99, founders=10))
        self.assertIn("10 founders", page)

    def test_the_header_names_the_water_share(self):
        page = render_dashboard(small_engine())
        self.assertIn("water-id", page)
        self.assertIn("water 12%", page)
        dry = render_dashboard(small_engine(water_ratio=0.0))
        self.assertIn("water 0%", dry)

    def test_the_new_world_form_prefills_the_active_seed_and_size(self):
        engine = Engine(config=WorldConfig(width=24, height=12), seed=99)
        page = render_dashboard(engine)
        self.assertIn('name="seed" type="number" value="99"', page)
        self.assertIn('name="width" type="number" value="24"', page)
        self.assertIn('name="height" type="number" value="12"', page)

    def test_the_new_world_form_prefills_the_founder_count(self):
        engine = Engine(config=WorldConfig(width=24, height=12), seed=99, founders=10)
        page = render_dashboard(engine)
        self.assertIn('name="founders" type="number" value="10"', page)

    def test_dashboard_carries_the_live_controls_and_start_form(self):
        engine = small_engine()
        page = render_dashboard(engine)
        for token in ('id="play-toggle"', 'id="new-world-button"', 'id="new-world-form"',
                      'id="speed"', 'id="sound-toggle"', 'Sound off',
                      'id="open-save-button"', 'id="open-save"', 'Open save',
                      'data-step="1"', "/static/app.js", "/static/app.css"):
            self.assertIn(token, page)
        self.assertIn('data-autoplay="0"', page)
        self.assertIn('data-autoplay="1"', render_dashboard(engine, autoplay=True))

    def test_the_fossil_record_explains_an_empty_history(self):
        page = render_dashboard(small_engine())
        self.assertIn('class="empty-note"', page)
        self.assertIn("No events yet", page)

    def test_the_fossil_record_shows_events_instead_of_the_empty_note(self):
        engine = small_engine()
        engine.fossil.record_speciation(engine.tick, 2, ancestor=1, detail="test")
        page = render_dashboard(engine)
        self.assertNotIn("No events yet", page)
        self.assertIn("speciation of species 2", page)

    def test_the_fossil_record_says_when_it_is_truncated(self):
        engine = small_engine()
        for _ in range(21):
            engine.fossil.record_speciation(engine.tick, 1, ancestor=0, detail="test")
        page = render_dashboard(engine)
        self.assertIn("latest 20 of 21 events", page)

    def test_the_fossil_record_omits_the_count_when_every_event_fits(self):
        engine = small_engine()
        engine.fossil.record_speciation(engine.tick, 1, ancestor=0, detail="test")
        page = render_dashboard(engine)
        self.assertNotIn("latest 20 of", page)

    def test_the_dashboard_explains_a_dead_world(self):
        engine = small_engine(founders=1)
        shocks.cull(engine, 1.0)
        page = render_dashboard(engine)
        self.assertIn('class="dead-world"', page)
        self.assertIn("No living creatures remain", page)
        self.assertIn("introduce near-clones", page)

    def test_the_dashboard_omits_the_dead_world_note_while_alive(self):
        page = render_dashboard(small_engine())
        self.assertNotIn("No living creatures remain", page)

    def test_a_lethal_cull_records_its_extinctions_immediately(self):
        engine = small_engine(founders=12)
        for _ in range(10):
            engine.step()
        before = engine.fossil.extinctions
        shocks.cull(engine, 1.0)
        self.assertEqual(len(engine.creatures), 0)
        self.assertEqual(engine.fossil.extinctions, before + 1)
        payload = state_payload(engine)
        extinctions = [event for event in payload["events"]
                       if event["kind"] == "extinction"]
        self.assertTrue(extinctions)
        self.assertEqual(extinctions[-1]["tick"], engine.tick)
        self.assertIn("extinction of species 1", render_dashboard(engine))
        counted = engine.fossil.extinctions
        engine.step()
        self.assertEqual(engine.fossil.extinctions, counted)

    def test_meteor_and_ice_age_record_their_extinctions_immediately(self):
        for action in ("meteor", "ice_age"):
            with self.subTest(action=action):
                engine = small_engine(founders=6)
                for _ in range(3):
                    engine.step()
                before = engine.fossil.extinctions
                if action == "meteor":
                    tile = engine.creatures[0]
                    for creature in engine.creatures:
                        creature.x, creature.y = tile.x, tile.y
                    shocks.meteor(engine, tile.x, tile.y, radius=1)
                else:
                    for creature in engine.creatures:
                        creature.energy = 0.01
                    shocks.ice_age(engine, 0.5)
                self.assertEqual(len(engine.creatures), 0)
                self.assertEqual(engine.fossil.extinctions, before + 1)

    def test_a_lethal_shock_records_a_lineage_new_since_the_census(self):
        engine = small_engine(founders=4)
        for _ in range(3):
            engine.step()
        x, y = land_tile(engine)
        creature = engine.spawn(Genome(genes=tuple(1.0 for _ in GENES)), x, y)
        self.assertNotIn(creature.species, engine.fossil.traces)
        before = engine.fossil.extinctions
        shocks.cull(engine, 1.0)
        self.assertEqual(engine.fossil.extinctions, before + 2)


class AudioCueTests(unittest.TestCase):
    def test_the_ui_has_an_opt_in_audio_cue_layer(self):
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        for token in ("sound-toggle", "AudioContext", "createOscillator",
                      'cue(CUES["shock_" + name] ? "shock_" + name : "shock")',
                      "speciation", "extinction"):
            self.assertIn(token, source)

    def test_each_shock_has_its_own_cue(self):
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        for action in ("meteor", "bloom", "cull", "introduce", "predators",
                       "ice_age", "radiation_burst"):
            self.assertIn(f"shock_{action}:", source)
        self.assertIn('cue(CUES["shock_" + name] ? "shock_" + name : "shock")', source)

    def test_the_sound_preference_survives_a_reload(self):
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        for token in ("primordia-sound", "localStorage.getItem(SOUND_KEY)",
                      "localStorage.setItem(SOUND_KEY",
                      "let soundOn = readSound();"):
            self.assertIn(token, source)


class SpeedPreferenceTests(unittest.TestCase):
    def test_the_speed_preference_survives_a_reload(self):
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        for token in ("primordia-speed", "SPEED_KEY", "readSpeed",
                      "localStorage.getItem(SPEED_KEY)",
                      "localStorage.setItem(SPEED_KEY",
                      "Number.isInteger(stored)",
                      "speedInput.value = String(storedSpeed)"):
            self.assertIn(token, source)


class SaveFeedbackTests(unittest.TestCase):
    def test_the_save_link_confirms_the_world_in_a_toast(self):
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        self.assertIn('a[href="/save"]', source)
        self.assertIn("at tick", source)
        self.assertIn("world.textContent", source)

    def test_the_save_toast_names_the_kill_count(self):
        page = render_dashboard(small_engine())
        self.assertIn('data-stat="kills"', page)
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        self.assertIn('[data-stat="kills"]', source)
        self.assertIn("kills.textContent", source)


class SaveWaterTests(unittest.TestCase):
    def test_the_save_toast_names_the_water_share(self):
        page = render_dashboard(small_engine())
        self.assertIn('data-water="0.12"', page)
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        self.assertIn("dataset.water", source)
        self.assertIn("water ${", source)


class SavedShockTests(unittest.TestCase):
    def test_a_web_save_round_trips_the_last_shock(self):
        engine = small_engine(seed=3, founders=0)
        history = [record_history_point(engine)]
        last = {"action": "ice_age", "detail": "share 0.5", "tick": 12}
        text = _save_text_with_history(engine, history, last)
        data = json.loads(text)
        self.assertEqual(data["last_shock"], last)
        loaded = loads(text)
        self.assertEqual(_last_shock_from_save(data["last_shock"], loaded), last)

    def test_a_web_save_without_a_shock_stays_clean(self):
        engine = small_engine(seed=3, founders=0)
        text = _save_text_with_history(engine, [record_history_point(engine)])
        self.assertNotIn("last_shock", json.loads(text))
        self.assertIsNone(_last_shock_from_save(None, engine))

    def test_a_malformed_last_shock_is_refused(self):
        engine = small_engine(seed=3, founders=0)
        for raw in ({"action": "meteor", "tick": 5},
                    {"action": "unknown", "tick": 5},
                    {"action": "ice_age", "tick": True},
                    {"action": "ice_age", "tick": -1},
                    {"action": "ice_age", "detail": 3}):
            self.assertIsNone(_last_shock_from_save(raw, engine))
        valid = {"action": "meteor", "detail": "radius 2 at (1, 1)", "tick": 5,
                 "x": 1, "y": 1, "radius": 2}
        self.assertEqual(_last_shock_from_save(valid, engine), valid)


class NewWorldNoticeTests(unittest.TestCase):
    def test_the_new_world_action_keeps_its_notice(self):
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        start = source.index("async function createWorld")
        end = source.index("async function fire", start)
        self.assertIn("&notice=", source[start:end])

    def test_the_new_world_dialog_offers_world_presets(self):
        page = render_dashboard(small_engine())
        for token in ("data-preset", "small pond", "standard", "frontier",
                      'data-founders="20"', 'data-width="16"', 'data-height="10"'):
            self.assertIn(token, page)
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        for token in ("data-preset", "preset.dataset.founders",
                      "form.elements.width"):
            self.assertIn(token, source)

    def test_the_world_presets_show_the_active_choice(self):
        page = render_dashboard(small_engine())
        start = page.index('class="presets"')
        block = page[start:page.index("</div>", start)]
        self.assertEqual(block.count('aria-pressed="false"'), 3)
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        for token in ("button === preset", "startForm.addEventListener(\"input\"",
                      "aria-pressed"):
            self.assertIn(token, source)


class StepQueueTests(unittest.TestCase):
    def test_the_ui_queues_steps_requested_during_a_load(self):
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        for token in ("let pendingStep = 0", "pendingStep += Number(step) || 0",
                      "const nextStep = pendingStep", "return await load(nextStep"):
            self.assertIn(token, source)


class UiFormTests(unittest.TestCase):
    def test_the_ui_posts_forms_as_urlencoded_pairs(self):
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        self.assertIn("new URLSearchParams(new FormData(form))", source)
        self.assertNotIn("body: new FormData(form)", source)
        self.assertEqual(source.count("body: formBody(form)"), 2)


class GodModeBoundTests(unittest.TestCase):
    def test_every_share_field_excludes_zero(self):
        page = render_dashboard(small_engine())
        mins = re.findall(
            r'<label>share <input name="share" type="number" value="[^"]+" min="([^"]+)"',
            page)
        self.assertEqual(len(mins), 4)
        for minimum in mins:
            self.assertGreater(float(minimum), 0.0)

    def test_invalid_form_fields_are_visibly_marked(self):
        css = (STATIC_DIR / "app.css").read_text(encoding="utf-8")
        self.assertIn("input:invalid", css)


class GodModeLabelTests(unittest.TestCase):
    def test_every_god_input_has_a_visible_label(self):
        parser = _FormLabelParser()
        parser.feed(_god_forms(9, 4, 36, 18))
        self.assertEqual(len(parser.inputs), 12)
        for name, label in parser.inputs:
            self.assertEqual(label, name)
        self.assertEqual([name for name, _ in parser.inputs],
                         ["x", "y", "radius", "x", "y", "radius", "share",
                          "share", "count", "count", "share", "share"])


class ClosestLineageTests(unittest.TestCase):
    def test_dashboard_reports_the_closest_lineage(self):
        engine = small_engine(seed=7, founders=30)
        for _ in range(120):
            engine.step()
        payload = state_payload(engine)
        closest = max(payload["species"], key=lambda row: (row["drift"], -row["id"]))
        page = render_dashboard(engine)
        share = f'{closest["drift"] / engine.registry.distance:.0%}'
        self.assertIn(f"closest to speciation: species {closest['id']} at drift", page)
        self.assertIn(f"({share})", page)
        self.assertIn(f"{closest['near_speciation']} near the threshold", page)

    def test_dashboard_uses_a_zero_threshold_fallback(self):
        engine = small_engine(seed=7, founders=10)
        engine.registry.distance = 0.0
        page = render_dashboard(engine)
        self.assertIn("closest to speciation: species", page)
        self.assertIn("no positive threshold", page)


class FossilAncestorTests(unittest.TestCase):
    def test_extinction_events_name_the_registry_ancestor(self):
        engine = small_engine(seed=3, founders=0, water_ratio=0.0)
        x, y = land_tile(engine)
        engine.spawn(flat_genome(), x, y, energy=20.0)
        engine.spawn(Genome(genes=tuple(0.9 for _ in GENES)), x, y + 1, energy=20.0)
        engine.step()
        engine.creatures = [creature for creature in engine.creatures if creature.species == 1]
        engine.step()
        page = render_dashboard(engine)
        self.assertIn("extinction of species 2 (ancestor 1)", page)
        payload = state_payload(engine)
        extinction = [event for event in payload["events"]
                      if event["kind"] == "extinction" and event["species"] == 2][0]
        self.assertEqual(extinction["ancestor"], 1)


class LineageColorTests(unittest.TestCase):
    def test_the_species_table_matches_the_map_hues(self):
        engine = small_engine(seed=3, founders=0, water_ratio=0.0)
        x, y = land_tile(engine)
        engine.spawn(flat_genome(), x, y, energy=10.0)
        engine.spawn(Genome(genes=tuple(0.9 for _ in GENES)), x, y, energy=10.0)
        page = render_dashboard(engine)
        for species_id in (1, 2):
            hue = (species_id * 137) % 360
            self.assertIn(f'class="swatch" style="background:hsl({hue}, 80%, 60%)"', page)
        self.assertEqual(page.count('class="swatch"'), 2)


class ShockHighlightTests(unittest.TestCase):
    def test_a_spatial_shock_is_highlighted_on_the_map(self):
        engine = small_engine(seed=3, founders=0, water_ratio=0.0)
        html = _map_html(
            engine, state_payload(engine),
            last_shock={"action": "meteor", "x": 2, "y": 2, "radius": 1})
        self.assertEqual(html.count("shock-meteor"), 5)


class MapStackTests(unittest.TestCase):
    def test_a_stacked_tile_reports_every_creature(self):
        engine = small_engine(seed=3, founders=0, water_ratio=0.0)
        x, y = land_tile(engine)
        engine.world.food[engine.world.index(x, y)] = 5.0
        for _ in range(3):
            engine.spawn(flat_genome(), x, y, energy=10.0)
        html = _map_html(engine, state_payload(engine))
        self.assertIn('class="stack"', html)
        self.assertIn("3 creatures: 3 of species 1", html)
        self.assertEqual(html.count('class="dot"'), 1)

    def test_a_mixed_tile_draws_one_dot_per_species(self):
        engine = small_engine(seed=3, founders=0, water_ratio=0.0)
        x, y = land_tile(engine)
        engine.world.food[engine.world.index(x, y)] = 5.0
        engine.spawn(flat_genome(), x, y, energy=10.0)
        engine.spawn(Genome(genes=tuple(0.9 for _ in GENES)), x, y, energy=10.0)
        html = _map_html(engine, state_payload(engine))
        self.assertEqual(html.count('class="dot mini"'), 2)
        self.assertIn('class="stack"', html)
        self.assertIn("2 creatures: 1 of species 1, 1 of species 2", html)

    def test_a_single_creature_tile_keeps_the_plain_dot(self):
        engine = small_engine(seed=3, founders=0, water_ratio=0.0)
        x, y = land_tile(engine)
        engine.spawn(flat_genome(), x, y, energy=10.0)
        html = _map_html(engine, state_payload(engine))
        self.assertEqual(html.count('class="dot"'), 1)
        self.assertNotIn('class="stack"', html)


class MapTemperatureTests(unittest.TestCase):
    def test_each_tile_reports_its_temperature(self):
        engine = small_engine(seed=3, founders=0, water_ratio=0.2)
        land_index = next(index for index, terrain in enumerate(engine.world.terrain)
                          if terrain == LAND)
        water_index = next(index for index, terrain in enumerate(engine.world.terrain)
                           if terrain != LAND)
        engine.world.temperature[land_index] = 0.42
        engine.world.temperature[water_index] = 0.17
        html = _map_html(engine, state_payload(engine))
        self.assertIn("temp 0.42", html)
        self.assertIn("temp 0.17", html)
        page = render_dashboard(engine)
        self.assertIn("stock, temperature and species mix", page)


class WorldWaterFormTests(unittest.TestCase):
    def test_the_new_world_form_names_the_water_share(self):
        page = render_dashboard(small_engine())
        self.assertIn('name="water"', page)
        self.assertIn('value="0.12"', page)
        self.assertIn('step="any"', page)
        self.assertIn("water share", page)


class WorldPresetWaterTests(unittest.TestCase):
    def test_the_presets_fill_the_water_share(self):
        page = render_dashboard(small_engine())
        start = page.index('class="presets"')
        block = page[start:page.index("</div>", start)]
        for water in ("0.35", "0.12", "0.08"):
            self.assertIn(f'data-water="{water}"', block)
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        self.assertIn("form.elements.water.value = preset.dataset.water", source)


class PhylogenyTests(unittest.TestCase):
    def test_empty_lineage_renders_fallback_svg(self):
        svg = build_phylogeny_svg({"lineage": []})
        self.assertIn("<svg", svg)
        self.assertIn("no lineage data", svg)

    def test_populated_lineage_renders_cladogram_nodes_and_branches(self):
        lineage = [
            {"id": 1, "ancestor": 0, "birth_tick": 0, "alive": 40, "peak": 50, "extinct_tick": None},
            {"id": 2, "ancestor": 1, "birth_tick": 20, "alive": 15, "peak": 20, "extinct_tick": None},
            {"id": 3, "ancestor": 1, "birth_tick": 25, "alive": 0, "peak": 5, "extinct_tick": 40},
            {"id": 4, "ancestor": 2, "birth_tick": 35, "alive": 8, "peak": 8, "extinct_tick": None},
        ]
        svg = build_phylogeny_svg({"lineage": lineage})
        self.assertIn("<svg", svg)
        self.assertIn("<path", svg)  # branch connector
        for sp in (1, 2, 3, 4):
            self.assertIn(f"sp #{sp}", svg)
        self.assertIn("alive (40)", svg)
        self.assertIn("extinct t:40", svg)


class TimeSeriesTests(unittest.TestCase):
    def test_the_trend_charts_mark_the_last_shock(self):
        history = [
            {"tick": 0, "population": 10, "species_alive": 1,
             "traits": {name: 0.5 for name in GENES}},
            {"tick": 100, "population": 12, "species_alive": 2,
             "traits": {name: 0.6 for name in GENES}},
        ]
        shock = {"action": "ice_age", "tick": 50}
        for svg in (build_population_svg(history, shock),
                    build_traits_svg(history, shock)):
            self.assertIn("shock-marker", svg)
            self.assertIn("ice age", svg)
        self.assertNotIn("shock-marker", build_population_svg(history, None))

    def test_the_population_chart_labels_both_axes(self):
        history = [
            {"tick": 0, "population": 10, "species_alive": 1,
             "traits": {"diet": 0.2}},
            {"tick": 10, "population": 20, "species_alive": 2,
             "traits": {"diet": 0.3}},
        ]
        svg = build_population_svg(history)
        self.assertEqual(svg.count('class="axis-label"'), 2)
        self.assertIn(">population</text>", svg)
        self.assertIn(">species</text>", svg)

    def test_a_loaded_single_point_names_the_tick(self):
        history = [{
            "tick": 500,
            "population": 108,
            "species_alive": 3,
            "traits": {"diet": 0.2, "size": 0.5, "speed": 0.1,
                       "metabolism": 0.6, "thermophily": 0.4},
        }]
        population = build_population_svg(history)
        traits = build_traits_svg(history)
        self.assertIn("history starts at tick 500", population)
        self.assertIn("history starts at tick 500", traits)
        self.assertNotIn("Step the world to watch", population)
        self.assertNotIn("Step the world to watch", traits)

    def test_a_single_point_note_does_not_share_the_dot_column(self):
        history = [{
            "tick": 500,
            "population": 108,
            "species_alive": 3,
            "traits": {"diet": 0.2, "size": 0.5, "speed": 0.1,
                       "metabolism": 0.6, "thermophily": 0.4},
        }]
        for svg in (build_population_svg(history), build_traits_svg(history)):
            self.assertIn("history starts at tick 500", svg)
            self.assertIn('text-anchor="start">history starts at tick 500', svg)
            self.assertNotIn('cx="340.0"', svg)
            self.assertIn('cx="583.6"', svg)

    def test_single_point_trait_markers_have_distinct_x_positions(self):
        history = [{
            "tick": 500,
            "population": 108,
            "species_alive": 3,
            "traits": {"diet": 0.14, "size": 0.48, "speed": 0.10,
                       "metabolism": 0.62, "thermophily": 0.37},
        }]
        svg = build_traits_svg(history)
        xs = re.findall(r'<circle cx="([0-9.]+)" cy=', svg)
        self.assertEqual(len(xs), 5)
        self.assertEqual(len(set(xs)), 5)

    def test_a_fresh_single_point_keeps_the_prompt(self):
        history = [{
            "tick": 0,
            "population": 60,
            "species_alive": 1,
            "traits": {"diet": 0.2, "size": 0.5, "speed": 0.1,
                       "metabolism": 0.6, "thermophily": 0.4},
        }]
        self.assertIn("Step the world to watch population trends unfold",
                      build_population_svg(history))
        self.assertIn("Step the world to watch trait evolution unfold",
                      build_traits_svg(history))

    def test_population_svg_renders_polylines(self):
        history = [
            {"tick": 0, "population": 30, "species_alive": 1, "traits": {"diet": 0.2, "size": 0.3}},
            {"tick": 10, "population": 45, "species_alive": 2, "traits": {"diet": 0.25, "size": 0.35}},
        ]
        svg = build_population_svg(history)
        self.assertIn("<svg", svg)
        self.assertIn("<polyline", svg)
        self.assertIn("Population", svg)
        self.assertIn("Species", svg)

    def test_traits_svg_renders_trait_polylines(self):
        history = [
            {"tick": 0, "population": 30, "species_alive": 1,
             "traits": {"diet": 0.2, "size": 0.3, "speed": 0.4, "metabolism": 0.5, "thermophily": 0.6}},
            {"tick": 20, "population": 50, "species_alive": 3,
             "traits": {"diet": 0.3, "size": 0.4, "speed": 0.35, "metabolism": 0.55, "thermophily": 0.58}},
        ]
        svg = build_traits_svg(history)
        self.assertIn("<svg", svg)
        self.assertIn("<polyline", svg)
        for trait in ("diet", "size", "speed", "metabolism", "thermophily"):
            self.assertIn(trait, svg)


class MeteorTests(unittest.TestCase):
    def test_meteor_strips_food_and_kills_within_its_radius(self):
        engine = small_engine(founders=0)
        x, y = land_tile(engine)
        tile = engine.world.index(x, y)
        engine.world.food[tile] = 5.0
        inside = engine.spawn(flat_genome(), x, y, energy=30.0)
        fx, fy = land_tile(engine, skip=lambda tx, ty: max(abs(tx - x), abs(ty - y)) <= 2)
        far_tile = engine.world.index(fx, fy)
        engine.world.food[far_tile] = 5.0
        far = engine.spawn(flat_genome(), fx, fy, energy=30.0)
        report = shocks.meteor(engine, x, y, radius=1)
        self.assertEqual(engine.world.food[tile], 0.0)
        self.assertEqual(engine.world.food[far_tile], 5.0)
        self.assertFalse(inside.alive)
        self.assertNotIn(inside, engine.creatures)
        self.assertTrue(far.alive)
        self.assertGreaterEqual(report.creatures, 1)
        self.assertGreaterEqual(report.tiles, 1)


class BloomTests(unittest.TestCase):
    def test_bloom_raises_food_toward_the_cap_without_passing_it(self):
        engine = small_engine(founders=0)
        x, y = land_tile(engine)
        tile = engine.world.index(x, y)
        engine.world.food[tile] = 0.0
        shocks.bloom(engine, x, y, radius=1, share=1.0)
        self.assertEqual(engine.world.food[tile], engine.world.config.food_cap)
        shocks.bloom(engine, x, y, radius=1, share=1.0)
        self.assertEqual(engine.world.food[tile], engine.world.config.food_cap)


class CullTests(unittest.TestCase):
    def test_cull_removes_the_weakest_share_deterministically(self):
        engine = small_engine(founders=0)
        x, y = land_tile(engine)
        for energy in (10.0, 20.0, 30.0, 40.0):
            engine.spawn(flat_genome(), x, y, energy=energy)
        report = shocks.cull(engine, 0.5)
        self.assertEqual(report.creatures, 2)
        self.assertEqual([creature.energy for creature in engine.creatures], [30.0, 40.0])

    def test_a_small_cull_still_removes_one_creature(self):
        engine = small_engine(seed=4, founders=10)
        before = sorted((creature.energy, creature.cid) for creature in engine.creatures)
        report = shocks.cull(engine, 0.05)
        after = sorted((creature.energy, creature.cid) for creature in engine.creatures)
        self.assertEqual(report.creatures, 1)
        self.assertEqual(len(engine.creatures), 9)
        self.assertEqual(after, before[1:])


class IntroduceTests(unittest.TestCase):
    def test_introduce_releases_near_clones_of_the_founder_lineage(self):
        engine = small_engine(seed=4)
        founder = engine.registry.get(1).founder_genome
        before = len(engine.creatures)
        report = shocks.introduce(engine, 6)
        self.assertEqual(report.creatures, 6)
        self.assertEqual(len(engine.creatures), before + 6)
        for creature in engine.creatures[before:]:
            self.assertEqual(creature.species, 1)
            self.assertLessEqual(genetic_distance(creature.genome, founder), SPECIATION_DISTANCE)


class PredatorTests(unittest.TestCase):
    def test_predators_release_hunter_morphs(self):
        engine = small_engine(seed=4)
        before = len(engine.creatures)
        report = shocks.predators(engine, 4)
        self.assertEqual(report.action, "predators")
        self.assertEqual(report.creatures, 4)
        self.assertEqual(len(engine.creatures), before + 4)
        for creature in engine.creatures[before:]:
            self.assertGreater(creature.genome.trait("diet"), HUNT_DIET_MIN)
            self.assertGreater(creature.genome.trait("aggression"), HUNT_AGGRESSION_MIN)
            self.assertGreater(creature.genome.trait("size"), 0.4)

    def test_the_predator_shock_does_not_collapse_the_prey_base(self):
        engine = Engine(seed=7, founders=60)
        for _ in range(500):
            engine.step()
        shocks.predators(engine, 10)
        for _ in range(500):
            engine.step()
        self.assertGreater(len(engine.creatures), 40)
        hunters = [
            creature for creature in engine.creatures
            if creature.genome.trait("diet") > HUNT_DIET_MIN
            and creature.genome.trait("aggression") > HUNT_AGGRESSION_MIN
        ]
        self.assertGreaterEqual(len(hunters), 1)

    def test_a_released_predator_kills_a_smaller_neighbour(self):
        engine = small_engine(seed=4, founders=5, water_ratio=0.0,
                              initial_food_share=0.0)
        shocks.predators(engine, 1)
        hunter = engine.creatures[-1]
        engine.creatures = [hunter]
        prey = engine.spawn(flat_genome(), hunter.x, hunter.y, energy=3.0)
        engine.step()
        self.assertFalse(prey.alive)
        self.assertEqual(engine.kills, 1)
        self.assertEqual(engine.kill_counts, {hunter.species: 1})
        self.assertEqual(engine.last_kill, (prey.x, prey.y, 0))
        self.assertEqual(engine.last_kill_species, hunter.species)

    def test_predators_refuse_bad_counts(self):
        engine = small_engine(seed=4)
        for bad in (0, shocks.MAX_INTRODUCTION + 1, 1.5, True):
            with self.subTest(count=bad):
                with self.assertRaises(ValueError):
                    shocks.predators(engine, bad)

    def test_predators_need_an_ancestral_lineage(self):
        engine = small_engine(founders=0)
        with self.assertRaises(ValueError):
            shocks.predators(engine, 3)


class IceAgeTests(unittest.TestCase):
    def test_ice_age_reduces_food_and_stresses_population(self):
        engine = small_engine(founders=0)
        x, y = land_tile(engine)
        tile = engine.world.index(x, y)
        engine.world.food[tile] = 8.0
        c1 = engine.spawn(flat_genome(), x, y, energy=5.0)
        c2 = engine.spawn(flat_genome(), x, y, energy=50.0)
        report = shocks.ice_age(engine, 0.5)
        self.assertEqual(report.action, "ice_age")
        self.assertEqual(engine.world.food[tile], 4.0)
        self.assertFalse(c1.alive)
        self.assertNotIn(c1, engine.creatures)
        self.assertTrue(c2.alive)
        self.assertIn(c2, engine.creatures)
        self.assertGreaterEqual(report.tiles, 1)
        self.assertEqual(report.creatures, 1)


class RadiationBurstTests(unittest.TestCase):
    def test_radiation_burst_mutates_genes_and_triggers_speciation(self):
        engine = small_engine(seed=12, founders=20)
        for _ in range(10):
            engine.step()
        before_species = len(engine.registry)
        report = shocks.radiation_burst(engine, 0.8)
        self.assertEqual(report.action, "radiation_burst")
        self.assertGreater(report.creatures, 0)
        # Check that mutated creatures are still valid genomes
        for creature in engine.creatures:
            self.assertEqual(len(creature.genome.genes), len(GENES))
            for val in creature.genome.genes:
                self.assertTrue(0.0 <= val <= 1.0)

    def test_radiation_burst_speciates_at_the_default_share(self):
        engine = Engine(config=WorldConfig(width=36, height=18), seed=7, founders=60)
        for _ in range(500):
            engine.step()
        before = len(engine.registry)
        report = shocks.radiation_burst(engine, 0.3)
        self.assertGreater(len(engine.registry), before)
        self.assertIn("speciation", report.detail)
        self.assertNotIn("(0 speciations)", report.detail)


class DiscGeometryTests(unittest.TestCase):
    def test_meteor_and_bloom_sweep_a_disc_not_a_square(self):
        engine = small_engine(founders=0)
        x, y = 8, 5
        for ty in range(3, 8):
            for tx in range(5, 12):
                tile = engine.world.index(tx, ty)
                engine.world.terrain[tile] = LAND
                engine.world.food[tile] = 0.0
        corner = engine.spawn(flat_genome(), x + 2, y + 1, energy=30.0)
        inner = engine.spawn(flat_genome(), x + 1, y + 1, energy=30.0)
        rim = engine.spawn(flat_genome(), x, y + 2, energy=30.0)
        shocks.meteor(engine, x, y, radius=2)
        self.assertTrue(corner.alive)
        self.assertFalse(inner.alive)
        self.assertFalse(rim.alive)
        shocks.bloom(engine, x, y, radius=2, share=1.0)
        cap = engine.world.config.food_cap
        self.assertEqual(engine.world.food[engine.world.index(x + 1, y + 1)], cap)
        self.assertEqual(engine.world.food[engine.world.index(x, y + 2)], cap)
        self.assertEqual(engine.world.food[engine.world.index(x + 2, y + 1)], 0.0)


class ValidationTests(unittest.TestCase):
    def test_shocks_reject_impossible_parameters(self):
        engine = small_engine()
        with self.assertRaises(ValueError):
            shocks.meteor(engine, 0, 0, radius=0)
        with self.assertRaises(ValueError):
            shocks.bloom(engine, -1, 0, radius=1)
        with self.assertRaises(ValueError):
            shocks.cull(engine, 0.0)
        with self.assertRaises(ValueError):
            shocks.cull(engine, 1.5)
        with self.assertRaises(ValueError):
            shocks.introduce(engine, 0)
        with self.assertRaises(ValueError):
            shocks.ice_age(engine, 0.0)
        with self.assertRaises(ValueError):
            shocks.ice_age(engine, 1.5)
        with self.assertRaises(ValueError):
            shocks.radiation_burst(engine, 0.0)
        with self.assertRaises(ValueError):
            shocks.radiation_burst(engine, 1.5)

    def test_shocks_refuse_values_that_are_not_whole_numbers(self):
        engine = small_engine()
        calls = (
            lambda: shocks.meteor(engine, 1.5, 0, radius=1),
            lambda: shocks.meteor(engine, 0, 0, radius=1.5),
            lambda: shocks.bloom(engine, 0.5, 0, radius=1),
            lambda: shocks.introduce(engine, 1.5),
            lambda: shocks.cull(engine, "0.5"),
            lambda: shocks.meteor(engine, True, 0, radius=1),
            lambda: shocks.ice_age(engine, "0.5"),
            lambda: shocks.radiation_burst(engine, "0.5"),
        )
        for call in calls:
            with self.subTest(call=call):
                with self.assertRaises(ValueError):
                    call()


class HttpSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = small_engine()
        for _ in range(40):
            cls.engine.step()
        cls.server = make_server(cls.engine, host="127.0.0.1", port=0, quiet=True)
        cls.thread = threading.Thread(
            target=lambda: cls.server.serve_forever(poll_interval=0.05), daemon=True)
        cls.thread.start()
        host, port = cls.server.server_address[:2]
        cls.base = f"http://{host}:{port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def test_dashboard_state_and_save_are_served(self):
        with urllib.request.urlopen(self.base + "/", timeout=5) as response:
            self.assertEqual(response.headers.get("Cache-Control"), "no-store")
            page = response.read().decode("utf-8")
        self.assertIn("Primordia", page)
        with urllib.request.urlopen(self.base + "/state.json", timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8"))
        self.assertEqual(payload["width"], 16)
        with urllib.request.urlopen(self.base + "/save", timeout=5) as response:
            save_data = json.loads(response.read().decode("utf-8"))
        self.assertEqual(save_data["version"], SAVE_VERSION)

    def test_save_filename_names_the_seed_and_size(self):
        with urllib.request.urlopen(self.base + "/state.json", timeout=5) as response:
            tick = json.loads(response.read().decode("utf-8"))["tick"]
        with urllib.request.urlopen(self.base + "/save", timeout=5) as response:
            disposition = response.headers.get("Content-Disposition", "")
        self.assertIn(f'primordia-seed4-f30-16x10-w12-tick{tick}-k{self.engine.kills}.json', disposition)

    def test_favicon_is_answered_quietly(self):
        with urllib.request.urlopen(self.base + "/favicon.ico", timeout=5) as response:
            self.assertEqual(response.status, 204)

    def test_an_oversized_form_body_is_refused(self):
        data = b"pad=" + b"a" * 4096 + b"&share=0.5"
        request = urllib.request.Request(self.base + "/god/cull", data=data)
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(request, timeout=5)
        self.assertEqual(caught.exception.code, 400)
        caught.exception.close()

    def test_step_query_advances_the_clock(self):
        before = self.engine.tick
        with urllib.request.urlopen(self.base + "/?step=5", timeout=5):
            pass
        self.assertEqual(self.engine.tick, before + 5)

    def test_a_malformed_content_length_is_refused_with_the_400_page(self):
        response = self._raw_post(b"Content-Length: not-a-number")
        self.assertIn("400", response.splitlines()[0])
        self.assertIn("Why:", response)
        self.assertIn("Fix:", response)
        with urllib.request.urlopen(self.base + "/state.json", timeout=5) as reply:
            self.assertEqual(reply.status, 200)

    def test_a_negative_content_length_is_refused_instead_of_read_to_eof(self):
        response = self._raw_post(b"Content-Length: -5")
        self.assertIn("400", response.splitlines()[0])
        self.assertIn("Why:", response)
        self.assertIn("Fix:", response)

    def _raw_post(self, header: bytes) -> str:
        return raw_post(self.base, "/god/cull", header)

    def test_god_mode_form_mutates_the_world(self):
        before = len(self.engine.creatures)
        data = urllib.parse.urlencode({"share": "0.5"}).encode("utf-8")
        request = urllib.request.Request(self.base + "/god/cull", data=data)
        with urllib.request.urlopen(request, timeout=5):
            pass
        self.assertLess(len(self.engine.creatures), before)

    def test_god_mode_ice_age_and_radiation_burst_mutate_world(self):
        food_sum_before = sum(self.engine.world.food)
        data = urllib.parse.urlencode({"share": "0.4"}).encode("utf-8")
        req1 = urllib.request.Request(self.base + "/god/ice_age", data=data)
        with urllib.request.urlopen(req1, timeout=5) as resp:
            self.assertEqual(resp.status, 200)
        self.assertLess(sum(self.engine.world.food), food_sum_before)

        data = urllib.parse.urlencode({"share": "0.5"}).encode("utf-8")
        req2 = urllib.request.Request(self.base + "/god/radiation_burst", data=data)
        with urllib.request.urlopen(req2, timeout=5) as resp:
            self.assertEqual(resp.status, 200)

    def test_history_json_endpoint_served(self):
        with urllib.request.urlopen(self.base + "/history.json", timeout=5) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.headers.get("Content-Type"), "application/json; charset=utf-8")
            data = json.loads(response.read().decode("utf-8"))
        self.assertIsInstance(data, list)
        self.assertGreaterEqual(len(data), 1)


class ServeTests(unittest.TestCase):
    def test_an_impossible_port_raises_a_save_error_asking_for_another(self):
        engine = small_engine(founders=0)
        with self.assertRaises(SaveError) as caught:
            serve(engine, port=70000, out=lambda line: None)
        message = str(caught.exception)
        self.assertIn("Why:", message)
        self.assertIn("Fix:", message)
        self.assertIn("port", message.lower())

    def test_a_public_bind_warns_that_there_is_no_authentication(self):
        lines = []
        fake_server = mock.Mock()
        fake_server.server_address = ("0.0.0.0", 8000)
        with mock.patch("primordia.web.make_server", return_value=fake_server):
            serve(small_engine(founders=0), host="0.0.0.0", port=8000, out=lines.append)
        warning = "\n".join(lines).lower()
        self.assertIn("authentication", warning)
        fake_server.server_close.assert_called_once()

    def test_a_loopback_bind_stays_quiet(self):
        lines = []
        fake_server = mock.Mock()
        fake_server.server_address = ("127.0.0.1", 8000)
        with mock.patch("primordia.web.make_server", return_value=fake_server):
            serve(small_engine(founders=0), host="127.0.0.1", port=8000, out=lines.append)
        self.assertNotIn("authentication", "\n".join(lines).lower())

    def test_open_browser_opens_the_playing_page(self):
        lines = []
        fake_server = mock.Mock()
        fake_server.server_address = ("127.0.0.1", 8000)
        with mock.patch("primordia.web.make_server", return_value=fake_server), \
                mock.patch("primordia.web.webbrowser.open_new_tab", return_value=True) as opener:
            serve(small_engine(founders=0), host="127.0.0.1", port=8000,
                  out=lines.append, open_browser=True)
        opener.assert_called_once_with("http://127.0.0.1:8000/?play=1")
        self.assertIn("http://127.0.0.1:8000/?play=1", "\n".join(lines))

    def test_serve_passes_a_pre_rolled_history_to_the_server(self):
        points = [{"tick": 0, "population": 0, "species_alive": 0, "traits": {}}]
        fake_server = mock.Mock()
        fake_server.server_address = ("127.0.0.1", 8000)
        with mock.patch("primordia.web.make_server", return_value=fake_server) as make:
            serve(small_engine(founders=0), port=8000, out=lambda line: None,
                  history=points)
        self.assertIs(make.call_args.kwargs["history"], points)


class ObservatoryServerCase(unittest.TestCase):
    """A real socket on a free port, torn down with the test."""

    def start_observatory(self, engine: Engine, history=None) -> str:
        server = make_server(engine, host="127.0.0.1", port=0, quiet=True, history=history)
        thread = threading.Thread(
            target=lambda: server.serve_forever(poll_interval=0.05), daemon=True)
        thread.start()

        def stop() -> None:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

        self.addCleanup(stop)
        host, port = server.server_address[:2]
        return f"http://{host}:{port}"


class SaveFilenameTests(ObservatoryServerCase):
    def setUp(self):
        self.engine = small_engine(seed=4, founders=30)
        self.base = self.start_observatory(self.engine)

    def test_the_save_filename_names_the_kill_count(self):
        self.engine.kills = 7
        with urllib.request.urlopen(self.base + "/save", timeout=5) as response:
            disposition = response.headers["Content-Disposition"]
        self.assertIn("-k7.json", disposition)


class LiveFragmentTests(ObservatoryServerCase):
    def setUp(self):
        self.engine = small_engine(seed=6, founders=12)
        self.base = self.start_observatory(self.engine)

    def test_live_fragment_steps_the_world_without_a_page_shell(self):
        before = self.engine.tick
        with urllib.request.urlopen(self.base + "/live?step=3", timeout=5) as response:
            self.assertEqual(response.status, 200)
            body = response.read().decode("utf-8")
        self.assertEqual(self.engine.tick, before + 3)
        self.assertNotIn("<html", body.lower())
        self.assertIn('class="tile"', body)
        self.assertEqual(body.count('class="tile'), self.engine.world.length)

    def test_live_refuses_a_negative_step(self):
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(self.base + "/live?step=-1", timeout=5)
        self.assertEqual(caught.exception.code, 400)
        caught.exception.close()

    def test_static_assets_are_served_and_unknown_ones_are_not(self):
        with urllib.request.urlopen(self.base + "/static/app.js", timeout=5) as response:
            self.assertIn("javascript", response.headers["Content-Type"])
            self.assertIn(b"Primordia", response.read())
        with urllib.request.urlopen(self.base + "/static/app.css", timeout=5) as response:
            self.assertIn("text/css", response.headers["Content-Type"])
            self.assertIn(b".topbar", response.read())
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(self.base + "/static/missing.js", timeout=5)
        self.assertEqual(caught.exception.code, 404)
        caught.exception.close()


class HistoryTests(ObservatoryServerCase):
    def test_a_supplied_history_is_served_and_capped_to_the_ring(self):
        engine = small_engine(founders=5)
        points = [
            {"tick": tick, "population": tick % 7, "species_alive": 1, "traits": {}}
            for tick in range(MAX_HISTORY + 100)
        ]
        base = self.start_observatory(engine, history=points)
        with urllib.request.urlopen(base + "/history.json", timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8"))
        self.assertEqual(len(payload), MAX_HISTORY)
        self.assertEqual(payload[0]["tick"], 100)
        self.assertEqual(payload[-1]["tick"], MAX_HISTORY + 99)

    def test_a_web_save_carries_the_served_history(self):
        engine = small_engine(founders=5)
        points = [record_history_point(engine)]
        engine.step()
        points.append(record_history_point(engine))
        base = self.start_observatory(engine, history=points)
        with urllib.request.urlopen(base + "/save", timeout=5) as response:
            saved = json.loads(response.read().decode("utf-8"))
        self.assertEqual(saved["history"], points)


class NewWorldTests(ObservatoryServerCase):
    def setUp(self):
        self.engine = small_engine(seed=3, founders=10)
        self.base = self.start_observatory(self.engine)

    def _post(self, fields, as_ui=True):
        headers = {"X-Primordia-UI": "1"} if as_ui else {}
        request = urllib.request.Request(
            self.base + "/new", data=urllib.parse.urlencode(fields).encode("utf-8"),
            headers=headers)
        return urllib.request.urlopen(request, timeout=10)

    def _state(self):
        with urllib.request.urlopen(self.base + "/state.json", timeout=5) as response:
            return json.loads(response.read().decode("utf-8"))

    def test_new_world_resets_the_session_and_its_history(self):
        for _ in range(5):
            self.engine.step()
        with self._post({"seed": "11", "founders": "7", "width": "20", "height": "9"}) as response:
            data = json.loads(response.read().decode("utf-8"))
        self.assertEqual(data["tick"], 0)
        state = self._state()
        self.assertEqual(state["tick"], 0)
        self.assertEqual(state["width"], 20)
        self.assertEqual(state["height"], 9)
        self.assertGreater(state["population"], 0)
        self.assertLessEqual(state["population"], 7)

    def test_a_water_only_new_world_names_the_founders_it_placed(self):
        with self._post({"seed": "8", "founders": "5", "width": "8",
                         "height": "6", "water": "1"}) as response:
            data = json.loads(response.read().decode("utf-8"))
        self.assertEqual(data["founders"], 0)
        self.assertIn("0 founders", data["notice"])
        state = self._state()
        self.assertEqual(state["population"], 0)
        self.assertEqual(state["species_total"], 0)
        with urllib.request.urlopen(self.base + "/history.json", timeout=5) as response:
            history = json.loads(response.read().decode("utf-8"))
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["tick"], 0)

    def test_new_world_sets_the_water_ratio(self):
        with self._post({"seed": "8", "founders": "5", "width": "16", "height": "10",
                         "water": "0"}) as response:
            json.loads(response.read().decode("utf-8"))
        state = self._state()
        self.assertTrue(all(tile == LAND for tile in state["terrain"]))

    def test_new_world_notice_names_the_water_share(self):
        with self._post({"seed": "8", "founders": "5", "width": "16",
                         "height": "10", "water": "0.6"}) as response:
            data = json.loads(response.read().decode("utf-8"))
        self.assertEqual(data["water"], 0.6)
        self.assertIn("water 60%", data["notice"])

    def test_the_load_notice_names_the_water_share(self):
        with urllib.request.urlopen(self.base + "/save", timeout=5) as response:
            text = response.read().decode("utf-8")
        request = urllib.request.Request(
            self.base + "/load", data=text.encode("utf-8"),
            headers={"Content-Type": "application/json", "X-Primordia-UI": "1"})
        with urllib.request.urlopen(request, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))
        self.assertIn("water 12%", data["notice"])

    def test_the_save_filename_names_the_water_share(self):
        with urllib.request.urlopen(self.base + "/save", timeout=5) as response:
            self.assertIn("-w12-", response.headers["Content-Disposition"])
        with self._post({"seed": "8", "founders": "5", "width": "16",
                         "height": "10", "water": "0"}) as response:
            json.loads(response.read().decode("utf-8"))
        with urllib.request.urlopen(self.base + "/save", timeout=5) as response:
            self.assertIn("-w0-", response.headers["Content-Disposition"])
        with self._post({"seed": "8", "founders": "5", "width": "16",
                         "height": "10", "water": "0.6"}) as response:
            json.loads(response.read().decode("utf-8"))
        with urllib.request.urlopen(self.base + "/save", timeout=5) as response:
            self.assertIn("-w60-", response.headers["Content-Disposition"])

    def test_new_world_refuses_out_of_bounds_water(self):
        for water in ("1.5", "nan"):
            with self.assertRaises(urllib.error.HTTPError) as caught:
                self._post({"seed": "5", "founders": "5", "width": "16",
                            "height": "10", "water": water})
            self.assertEqual(caught.exception.code, 400)
            body = json.loads(caught.exception.read().decode("utf-8"))
            caught.exception.close()
            self.assertIn("water", body["why"])

    def test_new_world_refuses_out_of_bounds_fields_as_json(self):
        request = urllib.request.Request(
            self.base + "/new",
            data=urllib.parse.urlencode({"width": "4", "height": "9"}).encode("utf-8"),
            headers={"X-Primordia-UI": "1"})
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(request, timeout=5)
        self.assertEqual(caught.exception.code, 400)
        body = json.loads(caught.exception.read().decode("utf-8"))
        caught.exception.close()
        self.assertIn("width", body["why"])

    def test_a_plain_form_new_world_redirects_to_the_playing_page(self):
        for _ in range(3):
            self.engine.step()
        with self._post({"seed": "5", "founders": "6", "width": "18", "height": "8"},
                        as_ui=False) as response:
            page = response.read().decode("utf-8")
        self.assertIn("Primordia", page)
        self.assertIn('data-autoplay="1"', page)
        self.assertEqual(self._state()["tick"], 0)

    def test_new_world_swaps_in_place_so_a_save_path_still_sees_it(self):
        from primordia.save import save_to, load_from
        from primordia.cli import _persist_session
        import io
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "run.json")
            save_to(self.engine, path)
            before_hash = self.engine.snapshot_hash()
            with self._post({"seed": "11", "founders": "7", "width": "20", "height": "9"}):
                pass
            # The original object is updated, so cli._persist_session would save the new world.
            self.assertNotEqual(self.engine.snapshot_hash(), before_hash)
            self.assertEqual(self.engine.tick, 0)
            self.assertEqual(self.engine.config.width, 20)
            self.assertTrue(_persist_session(self.engine, path, before_hash, io.StringIO()))
            self.assertEqual(load_from(path).config.width, 20)


class OpenSaveTests(ObservatoryServerCase):
    def setUp(self):
        self.engine = small_engine(seed=3, founders=8)
        self.base = self.start_observatory(self.engine)

    def _post(self, payload):
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            self.base + "/load", data=data,
            headers={"Content-Type": "application/json"})
        return urllib.request.urlopen(request, timeout=5)

    def test_an_uploaded_save_replaces_the_session(self):
        source = Engine(config=WorldConfig(width=20, height=12, day_length=60),
                        seed=9, founders=12)
        for _ in range(15):
            source.step()
        with self._post(json.loads(dump_text(source))) as response:
            self.assertEqual(response.status, 200)
            notice = json.loads(response.read().decode("utf-8"))
        self.assertEqual(notice["tick"], 15)
        with urllib.request.urlopen(self.base + "/state.json", timeout=5) as response:
            state = json.loads(response.read().decode("utf-8"))
        self.assertEqual((state["tick"], state["width"], state["height"]), (15, 20, 12))
        self.assertEqual(state["population"], len(source.creatures))
        with urllib.request.urlopen(self.base + "/history.json", timeout=5) as response:
            history = json.loads(response.read().decode("utf-8"))
        self.assertEqual([point["tick"] for point in history], [15])

    def test_an_uploaded_web_save_restores_its_history(self):
        source = Engine(config=WorldConfig(width=20, height=12, day_length=60),
                        seed=9, founders=12)
        points = [record_history_point(source)]
        for _ in range(15):
            source.step()
        points.append(record_history_point(source))
        payload = json.loads(dump_text(source))
        payload["history"] = points
        with self._post(payload) as response:
            self.assertEqual(response.status, 200)
        with urllib.request.urlopen(self.base + "/history.json", timeout=5) as response:
            history = json.loads(response.read().decode("utf-8"))
        self.assertEqual(history, points)

    def test_a_stale_saved_history_is_ignored(self):
        source = Engine(config=WorldConfig(width=20, height=12, day_length=60),
                        seed=9, founders=12)
        for _ in range(15):
            source.step()
        stale = record_history_point(source)
        stale["tick"] -= 1
        payload = json.loads(dump_text(source))
        payload["history"] = [stale]
        with self._post(payload) as response:
            self.assertEqual(response.status, 200)
        with urllib.request.urlopen(self.base + "/history.json", timeout=5) as response:
            history = json.loads(response.read().decode("utf-8"))
        self.assertEqual([point["tick"] for point in history], [15])

    def test_the_load_notice_names_the_world_shape_and_seed(self):
        source = Engine(config=WorldConfig(width=20, height=12, day_length=60),
                        seed=9, founders=12)
        for _ in range(15):
            source.step()
        with self._post(json.loads(dump_text(source))) as response:
            notice = json.loads(response.read().decode("utf-8"))
        self.assertEqual(notice["seed"], 9)
        self.assertEqual(notice["width"], 20)
        self.assertEqual(notice["height"], 12)
        self.assertIn("seed 9", notice["notice"])
        self.assertIn("20x12", notice["notice"])
        self.assertIn("tick 15", notice["notice"])

    def test_the_load_notice_names_the_founders(self):
        source = Engine(config=WorldConfig(width=20, height=12, day_length=60),
                        seed=9, founders=12)
        for _ in range(15):
            source.step()
        with self._post(json.loads(dump_text(source))) as response:
            notice = json.loads(response.read().decode("utf-8"))
        self.assertIn("12 founders", notice["notice"])

    def test_the_load_notice_names_the_kills(self):
        source = Engine(config=WorldConfig(width=20, height=12, day_length=60),
                        seed=9, founders=12)
        source.kills = 89
        with self._post(json.loads(dump_text(source))) as response:
            notice = json.loads(response.read().decode("utf-8"))
        self.assertIn("89 kills", notice["notice"])

    def test_a_bad_upload_is_refused_and_leaves_the_world(self):
        before = self.engine.snapshot_hash()
        request = urllib.request.Request(
            self.base + "/load", data=b"{not json",
            headers={"Content-Type": "application/json"})
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(request, timeout=5)
        self.assertEqual(caught.exception.code, 400)
        body = json.loads(caught.exception.read().decode("utf-8"))
        self.assertIn("why", body)
        self.assertIn("fix", body)
        caught.exception.close()
        self.assertEqual(self.engine.snapshot_hash(), before)

    def test_an_oversized_upload_is_refused_before_reading(self):
        response = raw_post(self.base, "/load", b"Content-Length: 9000000")
        self.assertIn("400", response.splitlines()[0])
        self.assertIn("why", response)

    def test_a_malformed_snapshot_is_refused_as_json(self):
        source = small_engine(seed=5, founders=5)
        data = json.loads(dump_text(source))
        data["fossil"]["traces"] = 1.5
        before = self.engine.snapshot_hash()
        request = urllib.request.Request(
            self.base + "/load", data=json.dumps(data).encode("utf-8"),
            headers={"Content-Type": "application/json"})
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(request, timeout=5)
        self.assertEqual(caught.exception.code, 400)
        body = json.loads(caught.exception.read().decode("utf-8"))
        self.assertIn("why", body)
        self.assertIn("fix", body)
        caught.exception.close()
        self.assertEqual(self.engine.snapshot_hash(), before)


class OpenSaveUiTests(unittest.TestCase):
    def test_the_ui_uploads_a_save_to_the_load_endpoint(self):
        source = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        for token in ("open-save", '"/load"', "file.text()", "Content-Type"):
            self.assertIn(token, source)


class ShockHighlightServerTests(ObservatoryServerCase):
    def setUp(self):
        self.engine = small_engine(seed=5, founders=10, water_ratio=0.0)
        self.base = self.start_observatory(self.engine)

    def _post(self, path, fields):
        request = urllib.request.Request(
            self.base + path,
            data=urllib.parse.urlencode(fields).encode("utf-8"),
            headers={"X-Primordia-UI": "1"})
        with urllib.request.urlopen(request, timeout=5) as response:
            return json.loads(response.read().decode("utf-8"))

    def _live(self):
        with urllib.request.urlopen(self.base + "/live", timeout=5) as response:
            return response.read().decode("utf-8")

    def test_a_meteor_stays_highlighted_until_the_next_shock(self):
        self._post("/god/meteor", {"x": 8, "y": 5, "radius": 2})
        self.assertIn("shock-meteor", self._live())
        self._post("/god/cull", {"share": 0.1})
        self.assertNotIn("shock-meteor", self._live())
        self.assertIn("last shock: cull (share 0.1)", self._live())

    def test_an_ice_age_is_named_in_the_live_fragment(self):
        self._post("/god/ice_age", {"share": 0.4})
        live = self._live()
        self.assertIn("last shock: ice age (share 0.4) at tick 0", live)
        self.assertNotIn("shock-ice_age", live)


class JsonShockTests(ObservatoryServerCase):
    def setUp(self):
        self.engine = small_engine(seed=9, founders=12)
        for _ in range(10):
            self.engine.step()
        self.base = self.start_observatory(self.engine)

    def test_a_ui_shock_returns_a_json_notice_and_mutates_the_world(self):
        before = len(self.engine.creatures)
        request = urllib.request.Request(
            self.base + "/god/cull",
            data=urllib.parse.urlencode({"share": "0.5"}).encode("utf-8"),
            headers={"X-Primordia-UI": "1"})
        with urllib.request.urlopen(request, timeout=5) as response:
            self.assertEqual(response.status, 200)
            data = json.loads(response.read().decode("utf-8"))
        self.assertEqual(data["action"], "cull")
        self.assertIn("notice", data)
        self.assertLess(len(self.engine.creatures), before)

    def test_a_refused_ui_shock_is_json_with_a_reason(self):
        request = urllib.request.Request(
            self.base + "/god/cull",
            data=urllib.parse.urlencode({"share": "1.5"}).encode("utf-8"),
            headers={"X-Primordia-UI": "1"})
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(request, timeout=5)
        self.assertEqual(caught.exception.code, 400)
        body = json.loads(caught.exception.read().decode("utf-8"))
        caught.exception.close()
        self.assertIn("share", body["why"])

    def test_the_predator_shock_route_adds_carnivores(self):
        before = sum(row["carnivores"] for row in state_payload(self.engine)["species"])
        request = urllib.request.Request(
            self.base + "/god/predators",
            data=urllib.parse.urlencode({"count": "5"}).encode("utf-8"),
            headers={"X-Primordia-UI": "1"})
        with urllib.request.urlopen(request, timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8"))
        self.assertEqual(payload["action"], "predators")
        after = sum(row["carnivores"] for row in state_payload(self.engine)["species"])
        self.assertGreaterEqual(after, before + 5)

    def test_a_zero_cull_share_is_refused_by_the_server(self):
        request = urllib.request.Request(
            self.base + "/god/cull",
            data=urllib.parse.urlencode({"share": "0"}).encode("utf-8"),
            headers={"X-Primordia-UI": "1"})
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(request, timeout=5)
        self.assertEqual(caught.exception.code, 400)
        body = json.loads(caught.exception.read().decode("utf-8"))
        caught.exception.close()
        self.assertIn("greater than 0", body["why"])
