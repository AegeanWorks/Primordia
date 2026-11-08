"""The observatory: a local web view of a running world, with god-mode interventions.

`serve` puts one engine behind a small stdlib HTTP server: the dashboard renders the map, the
population, the species table and the fossil record; the control bar plays, pauses, steps and
starts a fresh world through `/live` and `/new`; the god-mode forms (meteor, bloom, cull,
introduce, ice age, radiation burst) post into `shocks`, `/state.json` serves the same facts
as data and `/save` downloads the standard save file. The page is server-rendered; the small
`static/app.js` layer only swaps fragments and the CSS makes it readable. Everything works
offline with no third-party requests.
"""

from __future__ import annotations

import html
import http.server
import json
import math
import threading
import urllib.parse
import webbrowser
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from primordia import shocks
from primordia.analytics import species_counts, species_metrics, trait_means
from primordia.engine import Engine, HUNT_AGGRESSION_MIN, HUNT_DIET_MIN
from primordia.save import SaveError, dump_text, loads
from primordia.world import LAND, WorldConfig

MAX_STEP_PER_REQUEST = 2000
MAX_POST_BYTES = 4096
MAX_SAVE_BYTES = 8 * 1024 * 1024
MAX_HISTORY = 500
RECENT_EVENTS = 20
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "::1", "localhost"})
MIN_WORLD_WIDTH, MAX_WORLD_WIDTH = 8, 120
MIN_WORLD_HEIGHT, MAX_WORLD_HEIGHT = 6, 80
MAX_FOUNDERS = 500
MIN_SEED, MAX_SEED = -2_147_483_648, 2_147_483_647
UI_HEADER = "X-Primordia-UI"
SHOCK_ACTIONS = frozenset({
    "meteor", "bloom", "cull", "introduce", "predators", "ice_age", "radiation_burst",
})
STATIC_DIR = Path(__file__).resolve().with_name("static")
STATIC_TYPES = {
    "app.css": "text/css; charset=utf-8",
    "app.js": "text/javascript; charset=utf-8",
}

_STYLE = """
:root { color-scheme: dark; }
* { box-sizing: border-box; }
body { margin: 0; padding: 24px; background: #0b0f14; color: #d7e0ea;
       font: 14px/1.5 ui-monospace, Menlo, Consolas, monospace; }
h1 { margin: 0 0 4px; font-size: 22px; }
h1 .sub { color: #6f8296; font-size: 14px; }
.world-id { color: #63b3ed; font-size: 12px; font-weight: 400; letter-spacing: 0.2px; }
h2 { margin: 18px 0 6px; font-size: 15px; color: #9fd0a8; }
a { color: #7fc7ff; text-decoration: none; margin-right: 12px; }
a:hover { text-decoration: underline; }
.stats { margin: 2px 0; }
.traits { margin: 2px 0; color: #93a5b8; }
.closest { margin: 2px 0; color: #9fd0a8; }
.empty-note { margin: 0; color: #6f8296; font-size: 12px; line-height: 1.5; }
.event-count { margin: 0 0 6px; color: #6f8296; font-size: 11px; }
.notice { background: #1c2a1e; border: 1px solid #2f6b3a; padding: 6px 10px; border-radius: 6px; }
.dead-world { background: #2a1618; border: 1px solid #9b2c2c; color: #fed7d7;
              padding: 6px 10px; border-radius: 6px; }
.layout { display: flex; gap: 24px; align-items: flex-start; margin-top: 14px; }
.map { display: grid; gap: 1px; background: #1a2430; padding: 1px; border-radius: 6px; }
.map-panel[data-shock="ice_age"] .map { box-shadow: 0 0 0 1px #63b3ed, 0 0 18px rgba(99, 179, 237, 0.35); }
.map-panel[data-shock="radiation_burst"] .map { box-shadow: 0 0 0 1px #b794f4, 0 0 18px rgba(183, 148, 244, 0.4); }
.map:focus-visible { outline: 2px solid #63b3ed; outline-offset: 4px;
                     box-shadow: 0 0 0 4px rgba(99, 179, 237, 0.15); }
.tile { width: 16px; height: 16px; position: relative; }
.tile:hover { outline: 1px solid #d7e0ea; outline-offset: -1px; z-index: 1; }
.tile:hover .dot { box-shadow: 0 0 8px rgba(255, 255, 255, 0.85); }
.tile.last-kill { outline: 2px solid #fc8181; outline-offset: -2px; z-index: 2; }
.tile.last-kill.kill-hue { outline-color: hsl(var(--kill-hue), 80%, 60%); }
.tile.selected { outline: 2px solid #63b3ed; outline-offset: -2px; z-index: 2;
                 box-shadow: 0 0 10px rgba(99, 179, 237, 0.75); }
.tile.selected .dot { box-shadow: 0 0 8px rgba(99, 179, 237, 0.95); }
.map-status { margin: 6px 0 0; color: #93a5b8; font-size: 11px; }
.shock-status { margin: 4px 0 0; color: #9fd0a8; font-size: 11px; }
.tile.shock-meteor { box-shadow: inset 0 0 0 2px #f56565; }
.tile.shock-bloom { box-shadow: inset 0 0 0 2px #68d391; }
.dot { position: absolute; left: 3px; top: 3px; width: 10px; height: 10px; border-radius: 50%;
       box-shadow: 0 0 4px rgba(255, 255, 255, 0.35); }
.dot[data-hunter] { outline: 1px solid #f6ad55; outline-offset: 1px; }
.swatch { display: inline-block; width: 9px; height: 9px; margin-right: 6px; border-radius: 50%;
          box-shadow: 0 0 4px rgba(255, 255, 255, 0.25); vertical-align: middle; }
aside { min-width: 360px; }
table { border-collapse: collapse; width: 100%; }
th, td { text-align: right; padding: 2px 8px; border-bottom: 1px solid #1a2430; }
th:first-child, td:first-child { text-align: left; }
th .sort-link { color: inherit; margin: 0; text-decoration: none; }
th[aria-sort] .sort-link { color: #9fd0a8; }
form { margin: 4px 0 10px; }
input, button { background: #121a23; color: #d7e0ea; border: 1px solid #2a3a4a;
                border-radius: 4px; padding: 3px 6px; font: inherit; }
input { width: 64px; }
input:invalid { border-color: #9b2c2c; background: #2a1618; }
button { cursor: pointer; }
button:hover { background: #1d2a38; }
ol { padding-left: 20px; margin: 4px 0; }
li { color: #b9c6d4; }
"""


def state_payload(engine: Engine) -> Dict[str, Any]:
    """The observable facts of one world, as JSON-ready data."""
    counts = species_counts(engine.creatures)
    metrics = species_metrics(engine.creatures, engine.registry)
    rows = []
    for species_id in sorted(counts):
        record = engine.registry.get(species_id)
        trace = engine.fossil.traces.get(species_id)
        row = metrics[species_id]
        rows.append({
            "id": species_id,
            "alive": counts[species_id],
            "peak": trace.peak_population if trace else counts[species_id],
            "birth_tick": record.birth_tick,
            "ancestor": record.ancestor,
            "drift": round(row.mean_drift, 3),
            "max_drift": round(row.max_drift, 3),
            "near_speciation": row.near_speciation,
            "herbivores": row.herbivores,
            "carnivores": row.carnivores,
            "kills": engine.kill_counts.get(species_id, 0),
        })
    lineage = []
    for species_id in range(1, len(engine.registry) + 1):
        record = engine.registry.get(species_id)
        trace = engine.fossil.traces.get(species_id)
        alive_count = counts.get(species_id, 0)
        lineage.append({
            "id": species_id,
            "ancestor": record.ancestor,
            "birth_tick": record.birth_tick,
            "alive": alive_count,
            "peak": trace.peak_population if trace else alive_count,
            "extinct_tick": trace.extinct_tick if trace else None,
        })
    return {
        "seed": engine.seed,
        "tick": engine.tick,
        "population": len(engine.creatures),
        "species_total": len(engine.registry),
        "species_alive": len(rows),
        "speciations": engine.fossil.speciations,
        "extinctions": engine.fossil.extinctions,
        "kills": engine.kills,
        "last_kill": (list(engine.last_kill) if engine.last_kill is not None else None),
        "last_kill_species": engine.last_kill_species,
        "traits": {name: round(value, 3) for name, value in trait_means(engine.creatures).items()},
        "width": engine.config.width,
        "height": engine.config.height,
        "terrain": list(engine.world.terrain),
        "food": [round(stock, 2) for stock in engine.world.food],
        "creatures": [[creature.x, creature.y, creature.species] for creature in engine.creatures],
        "hunters": [
            [creature.x, creature.y, creature.species]
            for creature in engine.creatures
            if (creature.genome.trait("diet") > HUNT_DIET_MIN
                and creature.genome.trait("aggression") > HUNT_AGGRESSION_MIN)
        ],
        "species": rows,
        "lineage": lineage,
        "events": [
            {"tick": event.tick, "kind": event.kind, "species": event.species_id,
             "ancestor": event.ancestor or engine.registry.ancestor_of(event.species_id),
             "detail": event.detail}
            for event in engine.fossil.events[-100:]
        ],
    }


def record_history_point(engine: Engine) -> Dict[str, Any]:
    """Capture one snapshot of population and trait trends for time-series charts."""
    return {
        "tick": engine.tick,
        "population": len(engine.creatures),
        "species_alive": len(species_counts(engine.creatures)),
        "traits": {name: round(value, 3) for name, value in trait_means(engine.creatures).items()},
    }


def _save_text_with_history(engine: Engine, history: List[Dict[str, Any]],
                            last_shock: Optional[Dict[str, Any]] = None) -> str:
    """The standard save text plus the web session's history and last shock."""
    data = json.loads(dump_text(engine))
    data["history"] = history[-MAX_HISTORY:]
    if last_shock:
        data["last_shock"] = last_shock
    return json.dumps(data, separators=(",", ":"), allow_nan=False)


def _history_from_save(raw: object, engine: Engine) -> List[Dict[str, Any]]:
    """Validate an optional web-save history and keep it only for this exact tick."""
    if not isinstance(raw, list):
        return []
    points: List[Dict[str, Any]] = []
    previous_tick = -1
    for row in raw[-MAX_HISTORY:]:
        if not isinstance(row, dict):
            return []
        tick = row.get("tick")
        population = row.get("population")
        species_alive = row.get("species_alive")
        traits = row.get("traits")
        if (isinstance(tick, bool) or not isinstance(tick, int) or tick < 0
                or isinstance(population, bool) or not isinstance(population, int)
                or population < 0
                or isinstance(species_alive, bool) or not isinstance(species_alive, int)
                or species_alive < 0
                or not isinstance(traits, dict)
                or tick < previous_tick):
            return []
        clean_traits: Dict[str, float] = {}
        for name, value in traits.items():
            if (not isinstance(name, str)
                    or isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not math.isfinite(value)
                    or not 0.0 <= value <= 1.0):
                return []
            clean_traits[name] = float(value)
        points.append({
            "tick": tick,
            "population": population,
            "species_alive": species_alive,
            "traits": clean_traits,
        })
        previous_tick = tick
    if not points:
        return []
    last = points[-1]
    if (last["tick"] != engine.tick
            or last["population"] != len(engine.creatures)
            or last["species_alive"] != len(species_counts(engine.creatures))):
        return []
    return points


def _last_shock_from_save(raw: object,
                          engine: Engine) -> Optional[Dict[str, Any]]:
    """Validate the optional web-only last shock before rendering it again."""
    if not isinstance(raw, dict):
        return None
    action = raw.get("action")
    if not isinstance(action, str) or action not in SHOCK_ACTIONS:
        return None
    detail = raw.get("detail", "")
    if not isinstance(detail, str):
        return None
    tick = raw.get("tick")
    if tick is not None and (isinstance(tick, bool)
                             or not isinstance(tick, int) or tick < 0):
        return None
    clean: Dict[str, Any] = {"action": action, "detail": detail}
    if tick is not None:
        clean["tick"] = tick
    if action in ("meteor", "bloom"):
        values: List[int] = []
        for name in ("x", "y", "radius"):
            value = raw.get(name)
            if isinstance(value, bool) or not isinstance(value, int):
                return None
            values.append(value)
        x, y, radius = values
        if not (0 <= x < engine.config.width and 0 <= y < engine.config.height
                and 1 <= radius <= max(engine.config.width, engine.config.height)):
            return None
        clean.update({"x": x, "y": y, "radius": radius})
    return clean


def _last_shock_line(last_shock: Optional[Dict[str, Any]]) -> str:
    """Name the latest intervention, including shocks that have no map radius."""
    if not last_shock or not last_shock.get("action"):
        return ""
    action = str(last_shock["action"]).replace("_", " ")
    detail = str(last_shock.get("detail", ""))
    suffix = f" ({html.escape(detail)})" if detail else ""
    tick = last_shock.get("tick")
    if tick is not None:
        suffix += f" at tick {int(tick)}"
    return (f'<p class="shock-status" id="shock-status">last shock: '
            f'{html.escape(action)}{suffix}</p>')


def _history_note(history: List[Dict[str, Any]], fresh: str, loaded: str) -> str:
    """The empty-history chart note: name a loaded tick, keep the fresh prompt at zero."""
    if history and history[0]["tick"] > 0:
        return f"history starts at tick {history[0]['tick']}; {loaded}"
    return fresh


def _shock_marker(shock: Optional[Dict[str, Any]], min_tick: int, max_tick: int,
                  x0: float, y0: float, pw: float, ph: float,
                  x_pos: Callable[[int], float]) -> str:
    """A dashed line and action label for the last shock inside the history span."""
    if not shock:
        return ""
    tick = shock.get("tick")
    if (isinstance(tick, bool) or not isinstance(tick, int)
            or not min_tick <= tick <= max_tick):
        return ""
    sx = x_pos(tick)
    action = str(shock.get("action", "shock")).replace("_", " ")
    anchor = "end" if sx > x0 + pw - 80 else "start"
    tx = sx - 4 if anchor == "end" else sx + 4
    return (f'<line class="shock-marker" x1="{sx:.1f}" y1="{y0}" x2="{sx:.1f}" '
            f'y2="{y0 + ph}" stroke="#f6ad55" stroke-width="1.5" stroke-dasharray="4 3"/>'
            f'<text x="{tx:.1f}" y="{y0 + 10:.1f}" fill="#f6ad55" '
            f'text-anchor="{anchor}" font-family="ui-monospace, monospace" '
            f'font-size="10">{html.escape(action)}</text>')


def build_population_svg(history: List[Dict[str, Any]],
                         shock: Optional[Dict[str, Any]] = None) -> str:
    """Render population and living species count over time as an SVG chart."""
    if not history:
        return ('<svg width="680" height="200" class="chart-svg">'
                '<text x="20" y="30" fill="#6f8296" font-family="monospace" font-size="12">'
                'no history data</text></svg>')

    width, height = 680.0, 200.0
    x0, y0, pw, ph = 50.0, 30.0, 580.0, 135.0

    min_tick = min(p["tick"] for p in history)
    max_tick = max(p["tick"] for p in history)
    span_tick = max(1, max_tick - min_tick)

    max_pop = max(max(p["population"] for p in history), 10)
    max_sp = max(max(p["species_alive"] for p in history), 5)

    def x_pos(tick: int) -> float:
        return x0 + ((tick - min_tick) / span_tick) * pw

    def y_pop(val: float) -> float:
        return y0 + ph - (val / (max_pop * 1.15)) * ph

    def y_sp(val: float) -> float:
        return y0 + ph - (val / (max_sp * 1.25)) * ph

    marker = _shock_marker(shock, min_tick, max_tick, x0, y0, pw, ph, x_pos)

    grid_lines = []
    for frac in (0.25, 0.5, 0.75, 1.0):
        gy = y0 + ph * (1.0 - frac)
        grid_lines.append(f'<line x1="{x0}" y1="{gy:.1f}" x2="{x0 + pw}" y2="{gy:.1f}" stroke="#1a2430" stroke-width="1"/>')
        pop_val = int(max_pop * 1.15 * frac)
        grid_lines.append(f'<text x="{x0 - 6}" y="{gy + 4:.1f}" fill="#48bb78" font-family="ui-monospace, monospace" font-size="10" text-anchor="end">{pop_val}</text>')
        sp_val = int(max_sp * 1.25 * frac)
        grid_lines.append(f'<text x="{x0 + pw + 6}" y="{gy + 4:.1f}" fill="#38b2ac" font-family="ui-monospace, monospace" font-size="10" text-anchor="start">{sp_val}</text>')

    axis_box = f'<rect x="{x0}" y="{y0}" width="{pw}" height="{ph}" fill="#0e141b" stroke="#1a2430" stroke-width="1"/>'

    x_labels = [
        f'<text x="{x0}" y="{y0 + ph + 16}" fill="#6f8296" font-family="ui-monospace, monospace" font-size="10">tick {min_tick}</text>',
        f'<text x="{x0 + pw}" y="{y0 + ph + 16}" fill="#6f8296" font-family="ui-monospace, monospace" font-size="10" text-anchor="end">tick {max_tick}</text>',
    ]

    if len(history) == 1:
        pt = history[0]
        note_x = x0 + 10
        dot_x = x0 + pw * 0.92
        elements = [
            f'<circle cx="{dot_x:.1f}" cy="{y_pop(pt["population"]):.1f}" r="5" fill="#48bb78"/>',
            f'<circle cx="{dot_x:.1f}" cy="{y_sp(pt["species_alive"]):.1f}" r="5" fill="#38b2ac"/>',
            f'<text x="{note_x:.1f}" y="{y0 + ph/2:.1f}" fill="#6f8296" font-family="ui-monospace, monospace" font-size="11" text-anchor="start">{_history_note(history, "Step the world to watch population trends unfold", "step the world to record population trends")}</text>',
        ]
    else:
        pop_pts = " ".join(f"{x_pos(p['tick']):.1f},{y_pop(p['population']):.1f}" for p in history)
        sp_pts = " ".join(f"{x_pos(p['tick']):.1f},{y_sp(p['species_alive']):.1f}" for p in history)
        elements = [
            f'<polyline points="{pop_pts}" fill="none" stroke="#48bb78" stroke-width="2.5"/>',
            f'<polyline points="{sp_pts}" fill="none" stroke="#38b2ac" stroke-width="2.0"/>',
        ]

    cur_pop = history[-1]["population"]
    cur_sp = history[-1]["species_alive"]
    legend = (
        f'<text x="{x0}" y="18" fill="#48bb78" font-family="ui-monospace, monospace" font-size="12" font-weight="600">● Population ({cur_pop})</text>'
        f'<text x="{x0 + 170}" y="18" fill="#38b2ac" font-family="ui-monospace, monospace" font-size="12" font-weight="600">● Species ({cur_sp})</text>'
    )
    axis_labels = (
        f'<text x="{x0}" y="194" class="axis-label" fill="#48bb78" '
        f'font-family="ui-monospace, monospace" font-size="10">population</text>'
        f'<text x="{x0 + pw}" y="194" class="axis-label" fill="#38b2ac" '
        f'font-family="ui-monospace, monospace" font-size="10" text-anchor="end">species</text>'
    )

    return (
        f'<svg width="{int(width)}" height="{int(height)}" viewBox="0 0 {int(width)} {int(height)}" '
        f'class="chart-svg" style="background:#0b0f14; border-radius:6px; border:1px solid #1a2430; display:block;">'
        f'{axis_box}{"".join(grid_lines)}{"".join(x_labels)}{axis_labels}{marker}'
        f'{"".join(elements)}{legend}'
        f'</svg>'
    )


def build_traits_svg(history: List[Dict[str, Any]],
                     shock: Optional[Dict[str, Any]] = None) -> str:
    """Render average trait trajectories over time as an SVG chart."""
    if not history:
        return ('<svg width="680" height="200" class="chart-svg">'
                '<text x="20" y="30" fill="#6f8296" font-family="monospace" font-size="12">'
                'no history data</text></svg>')

    width, height = 680.0, 200.0
    x0, y0, pw, ph = 50.0, 30.0, 580.0, 135.0

    min_tick = min(p["tick"] for p in history)
    max_tick = max(p["tick"] for p in history)
    span_tick = max(1, max_tick - min_tick)

    def x_pos(tick: int) -> float:
        return x0 + ((tick - min_tick) / span_tick) * pw

    def y_pos(val: float) -> float:
        return y0 + ph - min(1.0, max(0.0, val)) * ph

    marker = _shock_marker(shock, min_tick, max_tick, x0, y0, pw, ph, x_pos)

    grid_lines = []
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        gy = y0 + ph * (1.0 - frac)
        grid_lines.append(f'<line x1="{x0}" y1="{gy:.1f}" x2="{x0 + pw}" y2="{gy:.1f}" stroke="#1a2430" stroke-width="1"/>')
        grid_lines.append(f'<text x="{x0 - 6}" y="{gy + 4:.1f}" fill="#6f8296" font-family="ui-monospace, monospace" font-size="10" text-anchor="end">{frac:.2f}</text>')

    axis_box = f'<rect x="{x0}" y="{y0}" width="{pw}" height="{ph}" fill="#0e141b" stroke="#1a2430" stroke-width="1"/>'

    x_labels = [
        f'<text x="{x0}" y="{y0 + ph + 16}" fill="#6f8296" font-family="ui-monospace, monospace" font-size="10">tick {min_tick}</text>',
        f'<text x="{x0 + pw}" y="{y0 + ph + 16}" fill="#6f8296" font-family="ui-monospace, monospace" font-size="10" text-anchor="end">tick {max_tick}</text>',
    ]

    trait_colors = {
        "diet": "#ed8936",
        "size": "#e53e3e",
        "speed": "#3182ce",
        "metabolism": "#9f7aea",
        "thermophily": "#ecc94b",
    }

    elements = []
    if len(history) == 1:
        pt = history[0]
        note_x = x0 + 10
        dot_x = x0 + pw * 0.92
        elements.append(
            f'<text x="{note_x:.1f}" y="{y0 + ph/2:.1f}" fill="#6f8296" font-family="ui-monospace, monospace" font-size="11" text-anchor="start">{_history_note(history, "Step the world to watch trait evolution unfold", "step the world to record trait trends")}</text>'
        )
        for index, (trait, color) in enumerate(trait_colors.items()):
            val = pt["traits"].get(trait, 0.5)
            marker_x = dot_x + (index - 2) * 14
            elements.append(f'<circle cx="{marker_x:.1f}" cy="{y_pos(val):.1f}" r="4" fill="{color}"/>')
    else:
        for trait, color in trait_colors.items():
            pts = " ".join(f"{x_pos(p['tick']):.1f},{y_pos(p['traits'].get(trait, 0.5)):.1f}" for p in history)
            elements.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.0"/>')

    last_traits = history[-1]["traits"]
    legend_items = []
    lx = x0
    for trait, color in trait_colors.items():
        val = last_traits.get(trait, 0.0)
        legend_items.append(
            f'<text x="{lx:.1f}" y="18" fill="{color}" font-family="ui-monospace, monospace" font-size="11" font-weight="600">● {trait} {val:.2f}</text>'
        )
        lx += 115.0

    return (
        f'<svg width="{int(width)}" height="{int(height)}" viewBox="0 0 {int(width)} {int(height)}" '
        f'class="chart-svg" style="background:#0b0f14; border-radius:6px; border:1px solid #1a2430; display:block;">'
        f'{axis_box}{"".join(grid_lines)}{"".join(x_labels)}{marker}{"".join(elements)}{"".join(legend_items)}'
        f'</svg>'
    )


SORT_KEYS = frozenset({"id", "alive", "peak", "drift", "near", "born", "carn", "kills",
                       "ancestor"})


def _clean_sort(value: str) -> str:
    """The species-table sort key, falling back to the live-count order."""
    return value if value in SORT_KEYS else "alive"


def _sort_rows(rows: List[Dict[str, Any]], sort: str) -> List[Dict[str, Any]]:
    """Order species rows by the selected analysis column, id breaking ties."""
    if sort == "id":
        return sorted(rows, key=lambda row: row["id"])
    if sort == "peak":
        return sorted(rows, key=lambda row: (-row["peak"], row["id"]))
    if sort == "drift":
        return sorted(rows, key=lambda row: (-row["drift"], row["id"]))
    if sort == "near":
        return sorted(rows, key=lambda row: (-row["near_speciation"], row["id"]))
    if sort == "carn":
        return sorted(rows, key=lambda row: (-row["carnivores"], row["id"]))
    if sort == "kills":
        return sorted(rows, key=lambda row: (-row["kills"], row["id"]))
    if sort == "born":
        return sorted(rows, key=lambda row: (row["birth_tick"], row["id"]))
    if sort == "ancestor":
        return sorted(rows, key=lambda row: (row["ancestor"] or 0, row["id"]))
    return sorted(rows, key=lambda row: (-row["alive"], row["id"]))


def _species_header(sort: str) -> str:
    """The species header row: sortable columns link to their order."""
    cells = []
    for key, label in (("id", "id"), ("alive", "alive"), ("peak", "peak"),
                       ("drift", "drift"), ("near", "near")):
        ascending = key == "id"
        arrow = (" ▲" if ascending else " ▼") if key == sort else ""
        mark = (f' aria-sort="{"ascending" if ascending else "descending"}"'
                if key == sort else "")
        cells.append(f'<th{mark}><a class="sort-link" href="/?sort={key}">'
                     f'{label}{arrow}</a></th>')
    arrow = " ▼" if sort == "carn" else ""
    mark = ' aria-sort="descending"' if sort == "carn" else ""
    cells.append(f'<th{mark}><a class="sort-link" href="/?sort=carn">diet{arrow}</a></th>')
    arrow = " ▼" if sort == "kills" else ""
    mark = ' aria-sort="descending"' if sort == "kills" else ""
    cells.append(f'<th{mark}><a class="sort-link" href="/?sort=kills">kills{arrow}</a></th>')
    arrow = " ▲" if sort == "born" else ""
    mark = ' aria-sort="ascending"' if sort == "born" else ""
    cells.append(f'<th{mark}><a class="sort-link" href="/?sort=born">born{arrow}</a></th>')
    arrow = " ▲" if sort == "ancestor" else ""
    mark = ' aria-sort="ascending"' if sort == "ancestor" else ""
    cells.append(f'<th{mark}><a class="sort-link" href="/?sort=ancestor">ancestor{arrow}</a></th>')
    return "<tr>" + "".join(cells) + "</tr>"


def _dashboard_fragment(engine: Engine, notice: str = "",
                        history: Optional[List[Dict[str, Any]]] = None,
                        last_shock: Optional[Dict[str, Any]] = None,
                        sort: str = "alive") -> str:
    """The live part of the page: facts, map, tables and charts, rendered as one fragment."""
    if history is None:
        history = [record_history_point(engine)]
    payload = state_payload(engine)
    width, height = payload["width"], payload["height"]
    cx, cy = width // 2, height // 2
    notice_html = f'<p class="notice">{html.escape(notice)}</p>' if notice else ""
    shock_html = _last_shock_line(last_shock)
    shock_attr = (f' data-shock="{html.escape(str(last_shock["action"]))}"'
                  if last_shock else "")
    if payload["population"] == 0:
        recovery = ("Start a new world, or introduce near-clones to revive the"
                    " ancestral lineage." if payload["species_total"]
                    else "Start a new world to begin again.")
        dead_html = f'<p class="dead-world">No living creatures remain. {recovery}</p>'
    else:
        dead_html = ""
    traits = " ".join(f"{name} {value:.2f}" for name, value in payload["traits"].items())
    rows_html = "".join(
        f'<tr><td><span class="swatch" style="background:hsl({lineage_hue(row["id"])}, 80%, 60%)">'
        f'</span>{row["id"]}</td><td>{row["alive"]}</td><td>{row["peak"]}</td>'
        f'<td>{row["drift"]:.3f}</td><td>{row["near_speciation"]}</td>'
        f'<td>{row["herbivores"]}H/{row["carnivores"]}C</td>'
        f'<td class="kills">{row["kills"]}</td>'
        f'<td>{row["birth_tick"]}</td><td>{row["ancestor"] or "-"}</td></tr>'
        for row in _sort_rows(payload["species"], sort))
    events_html = "".join(
        f"<li>tick {event['tick']}: {html.escape(str(event['kind']))} of species"
        f" {event['species']} (ancestor {event['ancestor'] or '-'})"
        f"{html.escape(' ' + event['detail']) if event['detail'] else ''}</li>"
        for event in reversed(payload["events"][-RECENT_EVENTS:]))
    total_events = payload["speciations"] + payload["extinctions"]
    if events_html:
        count_html = (f'<p class="event-count">latest {RECENT_EVENTS} of'
                      f' {total_events} events</p>'
                      if total_events > RECENT_EVENTS else "")
        fossil_html = f"{count_html}<ol>{events_html}</ol>"
    else:
        fossil_html = ('<p class="empty-note">No events yet. Speciations and extinctions'
                       ' will appear here as the world runs.</p>')
    god_html = _god_forms(cx, cy, width, height)
    return f"""
{notice_html}
{dead_html}
<div class="meter" id="live-meter">
  <div class="stat"><span class="value">{payload['population']}</span><span class="label">population</span></div>
  <div class="stat"><span class="value">{payload['species_alive']}</span><span class="label">species alive</span></div>
  <div class="stat"><span class="value">{payload['species_total']}</span><span class="label">lineages ever</span></div>
  <div class="stat"><span class="value">{payload['speciations']}</span><span class="label">speciations</span></div>
  <div class="stat"><span class="value">{payload['extinctions']}</span><span class="label">extinctions</span></div>
  <div class="stat" data-stat="kills"><span class="value">{payload['kills']}</span><span class="label">kills</span></div>
  <div class="stat tick"><span class="value">{payload['tick']}</span><span class="label">tick</span></div>
  <div class="stat" data-stat="hunters"><span class="value">{len(payload['hunters'])}</span><span class="label">hunters</span></div>
</div>
<p class="traits">mean traits: {traits}</p>
{_closest_lineage_line(engine, payload)}
<div class="layout">
<div class="main-column">
<section class="map-panel"{shock_attr} aria-label="World map">
  <div class="map-scroll"><div class="map" role="group" tabindex="0" data-width="{width}" data-height="{height}" aria-label="World map; use the arrow keys to inspect tiles" style="grid-template-columns: repeat({width}, 16px)">{_map_html(engine, payload, last_shock=last_shock)}</div></div>
  <div class="legend">
    <span><i class="swatch land"></i>food</span>
    <span><i class="swatch water"></i>water</span>
    <span><i class="swatch creature"></i>lineage dot</span>
    <span><i class="swatch hunter"></i>hunter ring</span>
    <span><i class="swatch kill"></i>last kill (lineage hue)</span>
    <span><i class="swatch shock"></i>last meteor / bloom</span>
    <span class="legend-hint">hover or focus a tile for its stock, temperature and species mix</span>
  </div>
  <p class="map-status" id="map-status" aria-live="polite">focus the map and use the arrow keys to inspect tiles</p>
  {shock_html}
</section>
<section class="panel trends-panel">
<h2>Ecology trends &amp; population history</h2>
<div class="charts">
  <div class="chart-scroll">{build_population_svg(history, last_shock)}</div>
  <div class="chart-scroll">{build_traits_svg(history, last_shock)}</div>
</div>
</section>
</div>
<aside class="side">
  <section class="panel">{god_html}</section>
  <section class="panel">
    <h2>Species</h2>
    <div class="table-wrap">
      <table>{_species_header(sort)}{rows_html}</table>
    </div>
  </section>
  <section class="panel">
    <h2>Fossil record</h2>
    {fossil_html}
  </section>
</aside>
</div>
<section class="panel phylogeny-panel">
<h2>Phylogenetic tree</h2>
<div class="tree-container">{build_phylogeny_svg(payload)}</div>
</section>
"""


def render_dashboard(engine: Engine, auto: int = 0, notice: str = "",
                     history: Optional[List[Dict[str, Any]]] = None,
                     autoplay: bool = False,
                     last_shock: Optional[Dict[str, Any]] = None,
                     sort: str = "alive") -> str:
    """The whole dashboard as one HTML page."""
    if history is None:
        history = [record_history_point(engine)]
    meta = f'<meta http-equiv="refresh" content="{auto}">' if auto > 0 else ""
    play_flag = "1" if autoplay else "0"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">{meta}
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Primordia observatory</title>
<style>{_STYLE}</style>
<link rel="stylesheet" href="/static/app.css">
</head>
<body data-autoplay="{play_flag}" data-sort="{sort}" data-water="{engine.config.water_ratio:g}">
<header class="topbar">
  <div class="brand"><span class="mark" aria-hidden="true">&#9673;</span> Primordia
    <span class="sub">evolution observatory</span>
    <span class="world-id" title="active world seed, founders and grid size">seed {engine.seed} &middot; {engine.founders} founders &middot; {engine.config.width}x{engine.config.height}</span>
    <span class="world-id water-id" title="active world water share">water {engine.config.water_ratio * 100:g}%</span></div>
  <div class="controls" role="toolbar" aria-label="World controls">
    <button type="button" id="new-world-button" class="ghost">New world</button>
    <button type="button" id="play-toggle" class="primary" aria-pressed="false">Play</button>
    <span class="steps">
      <button type="button" data-step="1">+1</button>
      <button type="button" data-step="10">+10</button>
      <button type="button" data-step="100">+100</button>
    </span>
    <label class="speed">speed
      <input id="speed" type="range" min="1" max="30" value="8">
      <output id="speed-value" for="speed">8&times;</output>
    </label>
    <span id="status" class="status" data-state="paused">paused</span>
    <button type="button" id="sound-toggle" class="ghost" aria-pressed="false"
            title="toggle audio cues">Sound off</button>
    <button type="button" id="open-save-button" class="ghost">Open save</button>
    <input id="open-save" type="file" accept=".json,application/json" hidden>
    <a class="button ghost" href="/save">save</a>
  </div>
</header>
<dialog id="new-world-dialog" aria-labelledby="new-world-title">
  <form method="post" action="/new" id="new-world-form">
    <h2 id="new-world-title">Start a new world</h2>
    <p class="hint">Same seed, same history. The current world is discarded unless you save it first.</p>
    <div class="presets" role="group" aria-label="World presets">
      <span class="preset-label">presets</span>
      <button type="button" data-preset aria-pressed="false" data-founders="20" data-width="16" data-height="10" data-water="0.35" title="20 founders, 16x10, 35% water">small pond</button>
      <button type="button" data-preset aria-pressed="false" data-founders="60" data-width="36" data-height="18" data-water="0.12" title="60 founders, 36x18, 12% water">standard</button>
      <button type="button" data-preset aria-pressed="false" data-founders="100" data-width="60" data-height="30" data-water="0.08" title="100 founders, 60x30, 8% water">frontier</button>
    </div>
    <div class="fields">
      <label>seed <input name="seed" type="number" value="{engine.seed}" step="1"></label>
      <label>founders <input name="founders" type="number" value="{max(1, min(engine.founders, MAX_FOUNDERS))}" min="1" max="{MAX_FOUNDERS}"></label>
      <label>width <input name="width" type="number" value="{engine.config.width}" min="{MIN_WORLD_WIDTH}" max="{MAX_WORLD_WIDTH}"></label>
      <label>height <input name="height" type="number" value="{engine.config.height}" min="{MIN_WORLD_HEIGHT}" max="{MAX_WORLD_HEIGHT}"></label>
      <label>water share <input name="water" type="number" value="{engine.config.water_ratio:g}" min="0" max="1" step="any"></label>
    </div>
    <div class="dialog-actions">
      <button type="button" id="new-world-cancel" class="ghost">Cancel</button>
      <button type="submit" class="primary">Start world</button>
    </div>
  </form>
</dialog>
<main id="live">{_dashboard_fragment(engine, notice=notice, history=history, last_shock=last_shock, sort=sort)}</main>
<noscript><nav class="fallback"><a href="/?step=1">step 1</a><a href="/?step=25">step 25</a><a href="/?step=100">step 100</a><a href="/?step=400&amp;auto=2">auto-play</a><a href="/">refresh</a><a href="/state.json">state.json</a><a href="/history.json">history.json</a></nav></noscript>
<div id="toast" class="toast" role="status" aria-live="polite"></div>
<script src="/static/app.js" defer></script>
</body>
</html>
"""


def lineage_hue(species_id: int) -> int:
    """The stable hue shared by the species table, the map and the phylogeny."""
    return (species_id * 137) % 360


def build_phylogeny_svg(payload: Dict[str, Any]) -> str:
    """Render a phylogenetic tree as an SVG cladogram from lineage data."""
    lineage = payload.get("lineage", [])
    if not lineage:
        return ('<svg width="300" height="60" class="tree-svg">'
                '<text x="10" y="35" fill="#6f8296" font-family="monospace" font-size="12">'
                'no lineage data</text></svg>')

    nodes = {item["id"]: item for item in lineage}
    children: Dict[int, List[int]] = {}
    roots: List[int] = []

    for item in lineage:
        anc = item["ancestor"]
        if anc == 0 or anc not in nodes:
            roots.append(item["id"])
        else:
            children.setdefault(anc, []).append(item["id"])

    coords: Dict[int, Tuple[float, float]] = {}
    current_y = [24.0]
    row_height = 36.0
    col_width = 140.0

    def layout_node(node_id: int, depth: int) -> float:
        ch = children.get(node_id, [])
        if not ch:
            y = current_y[0]
            current_y[0] += row_height
        else:
            child_ys = [layout_node(cid, depth + 1) for cid in ch]
            y = sum(child_ys) / len(child_ys)
        x = 30.0 + depth * col_width
        coords[node_id] = (x, y)
        return y

    for root_id in roots:
        layout_node(root_id, 0)

    max_x = max(coords[nid][0] for nid in coords) + 160.0
    max_y = max(coords[nid][1] for nid in coords) + 30.0
    svg_width = max(450.0, max_x)
    svg_height = max(120.0, max_y)

    branches = []
    for parent_id, ch in children.items():
        if parent_id not in coords:
            continue
        px, py = coords[parent_id]
        for child_id in ch:
            if child_id not in coords:
                continue
            cx, cy = coords[child_id]
            mid_x = px + 24.0
            branches.append(
                f'<path d="M {px:.1f} {py:.1f} H {mid_x:.1f} V {cy:.1f} H {cx:.1f}" '
                f'stroke="#2a3d52" stroke-width="2" fill="none"/>'
            )

    node_elements = []
    for nid in sorted(coords):
        nx, ny = coords[nid]
        info = nodes[nid]
        is_alive = info["alive"] > 0
        hue = lineage_hue(nid)
        circle_color = f"hsl({hue}, 80%, 60%)" if is_alive else "#4a5568"
        radius = 6 if is_alive else 4
        stroke = "#ffffff" if is_alive else "#2d3748"

        status_text = f"alive ({info['alive']})" if is_alive else f"extinct t:{info['extinct_tick'] or '?'}"
        status_color = "#9fd0a8" if is_alive else "#6f8296"
        label_class = "node-alive" if is_alive else "node-extinct"
        tooltip = (
            f"Species {nid}&#10;"
            f"Ancestor: {info['ancestor'] or 'None (founder)'}&#10;"
            f"Born tick: {info['birth_tick']}&#10;"
            f"Peak population: {info['peak']}&#10;"
            f"Status: {status_text}"
        )

        node_elements.append(
            f'<g class="node {label_class}" tabindex="0" data-species="{nid}">'
            f'<title>{tooltip}</title>'
            f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="{radius}" fill="{circle_color}" '
            f'stroke="{stroke}" stroke-width="1.5"/>'
            f'<text x="{nx + 10:.1f}" y="{ny + 4:.1f}" fill="#d7e0ea" '
            f'font-family="ui-monospace, monospace" font-size="12" '
            f'font-weight="{600 if is_alive else 400}">sp #{nid}</text>'
            f'<text x="{nx + 62:.1f}" y="{ny + 4:.1f}" fill="{status_color}" '
            f'font-family="ui-monospace, monospace" font-size="10">[{status_text}]</text>'
            f'</g>'
        )

    return (
        f'<svg width="{int(svg_width)}" height="{int(svg_height)}" '
        f'viewBox="0 0 {int(svg_width)} {int(svg_height)}" '
        f'class="tree-svg" style="background:#0e141b; border-radius:6px; '
        f'border:1px solid #1a2430; display:block;">'
        f'{"".join(branches)}'
        f'{"".join(node_elements)}'
        f'</svg>'
    )


_DOT_QUADRANTS = ((2, 2), (8, 2), (2, 8), (8, 8))


def _creature_dots(species_counts: Dict[int, int],
                   hunter_counts: Optional[Dict[int, int]] = None) -> str:
    """One dot per species: the plain dot for a lone species, fanned quadrants for a mix."""
    ordered = sorted(species_counts)
    if not ordered:
        return ""
    hunter_counts = hunter_counts or {}
    if len(ordered) == 1:
        species_id = ordered[0]
        mark = ' data-hunter="1"' if hunter_counts.get(species_id) else ""
        return (f'<span class="dot"{mark} style="background:hsl({lineage_hue(species_id)}, 80%, 60%)">'
                f"</span>")
    dots = []
    for species_id, (left, top) in zip(ordered[:4], _DOT_QUADRANTS):
        mark = ' data-hunter="1"' if hunter_counts.get(species_id) else ""
        dots.append(
            f'<span class="dot mini"{mark} style="background:hsl({lineage_hue(species_id)}, 80%, 60%);'
            f'left:{left}px;top:{top}px"></span>')
    return "".join(dots)


def _stack_title(species_counts: Dict[int, int],
                 hunter_counts: Optional[Dict[int, int]] = None) -> str:
    """The hover breakdown behind a tile's stack, empty for an empty tile."""
    total = sum(species_counts.values())
    if not total:
        return ""
    label = "creature" if total == 1 else "creatures"
    mix = ", ".join(f"{count} of species {species_id}"
                    for species_id, count in sorted(species_counts.items()))
    hunters = sum((hunter_counts or {}).values())
    if hunters:
        mix += f" · {hunters} {'hunter' if hunters == 1 else 'hunters'}"
    return f" · {total} {label}: {mix}"


def _map_html(engine: Engine, payload: Dict[str, Any],
              last_shock: Optional[Dict[str, Any]] = None) -> str:
    """The tile grid: food shaded green, water blue, creatures dotted by lineage colour."""
    cap = max(engine.world.config.food_cap, 1e-9)
    occupied: Dict[int, Dict[int, int]] = {}
    for x, y, species_id in payload["creatures"]:
        mix = occupied.setdefault(y * payload["width"] + x, {})
        mix[species_id] = mix.get(species_id, 0) + 1
    hunter_mix: Dict[int, Dict[int, int]] = {}
    for x, y, species_id in payload.get("hunters", []):
        mix = hunter_mix.setdefault(y * payload["width"] + x, {})
        mix[species_id] = mix.get(species_id, 0) + 1
    last_kill = payload.get("last_kill")
    kill_index = (last_kill[1] * payload["width"] + last_kill[0]
                  if last_kill is not None else None)
    tiles = []
    for index, terrain in enumerate(payload["terrain"]):
        x, y = engine.world.xy(index)
        if terrain == LAND:
            fraction = min(1.0, payload["food"][index] / cap)
            background = f"rgb(20,{int(45 + 120 * fraction)},{int(30 + 40 * fraction)})"
            title = (f"({x}, {y}) food {payload['food'][index]:.2f}"
                     f" · temp {engine.world.temperature[index]:.2f}")
        else:
            background = "rgb(16,32,54)"
            title = (f"({x}, {y}) water"
                     f" · temp {engine.world.temperature[index]:.2f}")
        mix = occupied.get(index, {})
        hunters = hunter_mix.get(index, {})
        total = sum(mix.values())
        dots = _creature_dots(mix, hunters)
        stack = f'<span class="stack">{total}</span>' if total > 1 else ""
        title += _stack_title(mix, hunters)
        tile_class = "tile"
        kill_hue = None
        if index == kill_index:
            tile_class += " last-kill"
            last_species = payload.get("last_kill_species")
            if last_species is not None:
                tile_class += " kill-hue"
                kill_hue = lineage_hue(last_species)
                title += (f" · last kill by species {last_species}"
                          f" at tick {last_kill[2]}")
            else:
                title += f" · last kill at tick {last_kill[2]}"
        shock_class = ""
        if (last_shock is not None and last_shock.get("action") in ("meteor", "bloom")
                and terrain == LAND):
            dx = x - int(last_shock["x"])
            dy = y - int(last_shock["y"])
            if dx * dx + dy * dy <= int(last_shock["radius"]) ** 2:
                shock_class = f' shock-{last_shock["action"]}'
                title += f' · last {last_shock["action"]}'
        style = f"background:{background}"
        if kill_hue is not None:
            style += f";--kill-hue:{kill_hue}"
        tiles.append(f'<div class="{tile_class}{shock_class}" style="{style}"'
                     f' title="{title}">{dots}{stack}</div>')
    return "".join(tiles)


def _number_field(name: str, value: object, low: object, high: object,
                  step: Optional[str] = None) -> str:
    """One labelled number input: the visible name also names the request field."""
    extra = f' step="{step}"' if step else ""
    return (f'<label>{name} <input name="{name}" type="number" value="{value}"'
            f' min="{low}" max="{high}"{extra}></label>')


def _closest_lineage_line(engine: Engine, payload: Dict[str, Any]) -> str:
    """The living lineage nearest its speciation threshold, matching the CLI report."""
    rows = payload["species"]
    if not rows:
        return ""
    closest = max(rows, key=lambda row: (row["drift"], -row["id"]))
    distance = engine.registry.distance
    if distance <= 0.0:
        return (f'<p class="closest">closest to speciation: species {closest["id"]} '
                f"(no positive threshold)</p>")
    return (f'<p class="closest">closest to speciation: species {closest["id"]} at drift '
            f'{closest["drift"]:.3f} of {distance:.2f} '
            f'({closest["drift"] / distance:.0%}), '
            f'{closest["near_speciation"]} near the threshold</p>')


def _god_forms(cx: int, cy: int, width: int, height: int) -> str:
    """The intervention forms, pre-filled with the world's centre."""
    spot = _number_field("x", cx, 0, width - 1) + _number_field("y", cy, 0, height - 1)
    radius_max = shocks.MAX_RADIUS
    return f"""<h2>God mode</h2>
<form method="post" action="/god/meteor">{spot}{_number_field("radius", 2, 1, radius_max)}<button>meteor</button></form>
<form method="post" action="/god/bloom">{spot}{_number_field("radius", 1, 1, radius_max)}{_number_field("share", "1", "0.05", 1, "0.05")}<button>bloom</button></form>
<form method="post" action="/god/cull">{_number_field("share", "0.25", "0.05", 1, "0.05")}<button>cull the weakest</button></form>
<form method="post" action="/god/introduce">{_number_field("count", 10, 1, shocks.MAX_INTRODUCTION)}<button>introduce near-clones</button></form>
<form method="post" action="/god/predators">{_number_field("count", 10, 1, shocks.MAX_INTRODUCTION)}<button>introduce predators</button></form>
<form method="post" action="/god/ice_age">{_number_field("share", "0.5", "0.05", 1, "0.05")}<button>ice age</button></form>
<form method="post" action="/god/radiation_burst">{_number_field("share", "0.3", "0.05", 1, "0.05")}<button>radiation burst</button></form>"""


def make_handler(engine: Engine, lock: threading.Lock, quiet: bool = False,
                 history: Optional[List[Dict[str, Any]]] = None) -> type:
    """The HTTP handler bound to one session; every engine touch happens under `lock`."""
    session: Dict[str, Any] = {
        "engine": engine,
        "history": (history[-MAX_HISTORY:] if history is not None
                    else [record_history_point(engine)]),
        "last_shock": None,
    }

    class Observatory(http.server.BaseHTTPRequestHandler):
        server_version = "PrimordiaObservatory/1.1"

        def log_message(self, fmt: str, *args: Any) -> None:
            if not quiet:
                super().log_message(fmt, *args)

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            query = urllib.parse.parse_qs(parsed.query)
            if parsed.path == "/":
                try:
                    step = _query_int(query, "step", 0, 0, MAX_STEP_PER_REQUEST)
                    auto = _query_int(query, "auto", 0, 0, 3600)
                    play = _query_int(query, "play", 0, 0, 1)
                except ValueError as error:
                    self._fail(400, str(error))
                    return
                notice = query.get("notice", [""])[0]
                sort = _clean_sort(query.get("sort", ["alive"])[0])
                with lock:
                    self._advance_locked(step)
                    page = render_dashboard(session["engine"], auto=auto, notice=notice,
                                            history=session["history"], autoplay=bool(play),
                                            last_shock=session["last_shock"], sort=sort)
                self._send_page(200, page)
            elif parsed.path == "/live":
                try:
                    step = _query_int(query, "step", 0, 0, MAX_STEP_PER_REQUEST)
                except ValueError as error:
                    self._fail(400, str(error))
                    return
                notice = query.get("notice", [""])[0]
                sort = _clean_sort(query.get("sort", ["alive"])[0])
                with lock:
                    self._advance_locked(step)
                    page = _dashboard_fragment(session["engine"], notice=notice,
                                               history=session["history"],
                                               last_shock=session["last_shock"], sort=sort)
                self._send_page(200, page)
            elif parsed.path == "/state.json":
                with lock:
                    body = json.dumps(state_payload(session["engine"]),
                                      separators=(",", ":")).encode("utf-8")
                self._send(200, body, "application/json; charset=utf-8")
            elif parsed.path == "/history.json":
                with lock:
                    body = json.dumps(session["history"], separators=(",", ":")).encode("utf-8")
                self._send(200, body, "application/json; charset=utf-8")
            elif parsed.path == "/favicon.ico":
                self._send(204, b"", "image/x-icon")
            elif parsed.path == "/save":
                with lock:
                    engine_now = session["engine"]
                    body = _save_text_with_history(
                        engine_now, session["history"],
                        session["last_shock"]).encode("utf-8")
                    water = f"{engine_now.config.water_ratio * 100:g}"
                    filename = (f"primordia-seed{engine_now.seed}-f{engine_now.founders}-"
                                f"{engine_now.config.width}x{engine_now.config.height}-"
                                f"w{water}-tick{engine_now.tick}-k{engine_now.kills}.json")
                self._send(200, body, "application/json; charset=utf-8",
                           extra={"Content-Disposition":
                                  f'attachment; filename="{filename}"'})
            elif parsed.path.startswith("/static/"):
                self._send_static(parsed.path[len("/static/"):])
            else:
                self._send(404, b"not found\n", "text/plain; charset=utf-8")

        def do_POST(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path == "/load":
                self._open_save()
                return
            try:
                length = _content_length(self.headers.get("Content-Length"))
                fields = urllib.parse.parse_qs(self.rfile.read(length).decode("utf-8"))
            except ValueError as error:
                self.close_connection = True
                self._fail(400, str(error))
                return
            if parsed.path == "/new":
                self._new_world(fields)
                return
            with lock:
                try:
                    report = _apply_god(session["engine"], parsed.path, fields)
                except ValueError as error:
                    self._fail(400, str(error))
                    return
                self._record_locked()
                session["last_shock"] = {
                    "action": report.action,
                    "detail": report.detail,
                    "tick": session["engine"].tick,
                }
                if report.action in ("meteor", "bloom"):
                    session["last_shock"].update({
                        "x": _field_int(fields, "x"),
                        "y": _field_int(fields, "y"),
                        "radius": _field_int(fields, "radius"),
                    })
                tick = session["engine"].tick
            summary = (f"{report.action}: {report.detail}"
                       f" ({report.tiles} tiles, {report.creatures} creatures)")
            if self._wants_json():
                self._send_json(200, {"notice": summary, "tick": tick,
                                      "action": report.action, "detail": report.detail,
                                      "tiles": report.tiles,
                                      "creatures": report.creatures})
                return
            self.send_response(303)
            self.send_header("Location", "/?notice=" + urllib.parse.quote(summary))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def _open_save(self) -> None:
            """Replace the session with a save uploaded as JSON text."""
            try:
                length = _content_length(self.headers.get("Content-Length"), MAX_SAVE_BYTES)
                if length <= 0:
                    raise ValueError("the save upload is empty")
                text = self.rfile.read(length).decode("utf-8")
                fresh = loads(text)
                raw = json.loads(text)
            except UnicodeDecodeError as error:
                self._send_json(400, {
                    "error": "the save must be UTF-8 JSON",
                    "why": f"the upload was not UTF-8 ({error})",
                    "fix": "choose a save file downloaded from /save or written by the CLI",
                })
                return
            except SaveError as error:
                self._send_json(400, {"error": error.summary, "why": error.why,
                                      "fix": error.fix})
                return
            except (OSError, ValueError) as error:
                self.close_connection = True
                self._send_json(400, {
                    "error": "the save was refused",
                    "why": str(error),
                    "fix": "choose a whole Primordia save under 8 MiB",
                })
                return
            with lock:
                current = session["engine"]
                current.__dict__.clear()
                current.__dict__.update(fresh.__dict__)
                saved_history = _history_from_save(raw.get("history"), fresh)
                session["history"][:] = (saved_history
                                         or [record_history_point(current)])
                session["last_shock"] = _last_shock_from_save(
                    raw.get("last_shock"), fresh)
            notice = (f"save opened: seed {fresh.seed}, {fresh.founders} founders,"
                      f" {fresh.config.width}x{fresh.config.height},"
                      f" water {fresh.config.water_ratio * 100:g}%, tick {fresh.tick},"
                      f" {fresh.kills} kills, {len(fresh.creatures)} creatures,"
                      f" {len(fresh.registry)} lineages")
            self._send_json(200, {"notice": notice, "tick": fresh.tick,
                                  "seed": fresh.seed, "width": fresh.config.width,
                                  "height": fresh.config.height,
                                  "population": len(fresh.creatures),
                                  "species_total": len(fresh.registry)})

        def _new_world(self, fields: Dict[str, List[str]]) -> None:
            """Replace the observed session with a fresh world from the start form."""
            try:
                seed = _field_int(fields, "seed", default=42)
                founders = _field_int(fields, "founders", default=60)
                width = _field_int(fields, "width", default=36)
                height = _field_int(fields, "height", default=18)
                water = _field_float(fields, "water",
                                     default=WorldConfig().water_ratio)
                _bounded("seed", seed, MIN_SEED, MAX_SEED)
                _bounded("founders", founders, 1, MAX_FOUNDERS)
                _bounded("width", width, MIN_WORLD_WIDTH, MAX_WORLD_WIDTH)
                _bounded("height", height, MIN_WORLD_HEIGHT, MAX_WORLD_HEIGHT)
                _bounded_float("water", water, 0.0, 1.0)
                fresh = Engine(config=WorldConfig(width=width, height=height,
                                                  water_ratio=water),
                               seed=seed, founders=founders)
            except ValueError as error:
                self._fail(400, str(error),
                           "use a seed inside the signed 32-bit range, 1-500 founders,"
                           " a width of 8-120, a height of 6-80 and water within 0-1")
                return
            with lock:
                # Swap in place so a `cli._web` save-path reference still sees the new world;
                # replacing the dict entry would orphan the original object and lose the
                # `/new` world when the observatory exits with a save file.
                current = session["engine"]
                current.__dict__.clear()
                current.__dict__.update(fresh.__dict__)
                session["history"][:] = [record_history_point(current)]
                session["last_shock"] = None
            notice = (f"new world: seed {seed}, {fresh.founders} founders,"
                      f" {width}x{height}, water {water * 100:g}%")
            if self._wants_json():
                self._send_json(200, {"notice": notice, "tick": 0,
                                      "width": width, "height": height,
                                      "founders": fresh.founders, "seed": seed,
                                      "water": water})
                return
            self.send_response(303)
            self.send_header("Location", "/?play=1&notice=" + urllib.parse.quote(notice))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def _advance_locked(self, step: int) -> None:
            """Step the session and sample its history; the caller holds the lock."""
            if step <= 0:
                return
            engine_now = session["engine"]
            cadence = max(1, step // 30)
            for index in range(step):
                engine_now.step()
                if (index + 1) % cadence == 0 or (index + 1) == step:
                    self._record_locked()

        def _record_locked(self) -> None:
            """Append one history point and keep the ring bounded; the caller holds the lock."""
            points = session["history"]
            points.append(record_history_point(session["engine"]))
            if len(points) > MAX_HISTORY:
                del points[0]

        def _wants_json(self) -> bool:
            """Whether the caller is the interactive page rather than a plain form."""
            header = (self.headers.get(UI_HEADER) or "").strip().lower()
            accept = (self.headers.get("Accept") or "").lower()
            return header in {"1", "true"} or "application/json" in accept

        def _fail(self, status: int, message: str, fix: str = "") -> None:
            """Answer a bad request as JSON for the UI or as the readable error page."""
            if self._wants_json():
                self._send_json(status, {"error": message, "why": message,
                                         "fix": fix or "send whole numbers inside the bounds"})
                return
            self._send_page(status, _error_page(message))

        def _send_json(self, status: int, value: Dict[str, Any]) -> None:
            self._send(status, json.dumps(value, separators=(",", ":")).encode("utf-8"),
                       "application/json; charset=utf-8")

        def _send_static(self, name: str) -> None:
            """Serve the allow-listed UI assets; anything else is a plain 404."""
            content_type = STATIC_TYPES.get(name)
            if content_type is None:
                self._send(404, b"not found\n", "text/plain; charset=utf-8")
                return
            try:
                body = (STATIC_DIR / name).read_bytes()
            except OSError:
                self._send(404, b"not found\n", "text/plain; charset=utf-8")
                return
            self._send(200, body, content_type)

        def _send(self, status: int, body: bytes, content_type: str,
                  extra: Optional[Dict[str, str]] = None) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            for name, value in (extra or {}).items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def _send_page(self, status: int, page: str) -> None:
            self._send(status, page.encode("utf-8"), "text/html; charset=utf-8")

    return Observatory


def make_server(engine: Engine, host: str = "127.0.0.1", port: int = 8000,
                quiet: bool = False,
                history: Optional[List[Dict[str, Any]]] = None) -> http.server.ThreadingHTTPServer:
    """A server for `engine` on `(host, port)`; port 0 picks a free one."""
    handler = make_handler(engine, threading.Lock(), quiet=quiet, history=history)
    return http.server.ThreadingHTTPServer((host, port), handler)


def serve(engine: Engine, host: str = "127.0.0.1", port: int = 8000,
          out: Optional[Callable[[str], None]] = None,
          open_browser: bool = False,
          history: Optional[List[Dict[str, Any]]] = None) -> int:
    """Run the observatory until interrupted; returns the exit code 0."""
    emit = print if out is None else out
    try:
        server = make_server(engine, host, port, history=history)
    except (OSError, OverflowError) as error:
        raise SaveError(
            f"could not open the observatory on {host}:{port}",
            why=f"the operating system refused that address ({error})",
            fix="choose another port, for example --port 8001, or let the system pick"
                " a free one with --port 0",
        ) from error
    bound_host, bound_port = server.server_address[:2]
    url = f"http://{bound_host}:{bound_port}/"
    if open_browser:
        url += "?play=1"
    emit(f"observatory at {url} (ctrl-c stops)")
    if open_browser:
        try:
            opened = webbrowser.open_new_tab(url)
        except webbrowser.Error:
            opened = False
        if not opened:
            emit("open the address above in a browser; automatic opening was refused")
    if str(bound_host).lower() not in LOOPBACK_HOSTS:
        emit("warning: the observatory has no authentication; anyone who can reach"
             " this address can step the world and fire god-mode shocks")
    try:
        server.serve_forever()
    except KeyboardInterrupt:  # hygiene: allow ctrl-c is the documented stop; serve returns 0
        pass
    finally:
        server.server_close()
    return 0


def _apply_god(engine: Engine, path: str, fields: Dict[str, List[str]]) -> shocks.ShockReport:
    """Map one god-mode POST path onto a shock; bad input raises ValueError."""
    if path == "/god/meteor":
        return shocks.meteor(engine, _field_int(fields, "x"), _field_int(fields, "y"),
                             _field_int(fields, "radius"))
    if path == "/god/bloom":
        return shocks.bloom(engine, _field_int(fields, "x"), _field_int(fields, "y"),
                            _field_int(fields, "radius"),
                            share=_field_float(fields, "share", default=1.0))
    if path == "/god/cull":
        return shocks.cull(engine, _field_float(fields, "share"))
    if path == "/god/introduce":
        return shocks.introduce(engine, _field_int(fields, "count"))
    if path == "/god/predators":
        return shocks.predators(engine, _field_int(fields, "count"))
    if path == "/god/ice_age":
        return shocks.ice_age(engine, _field_float(fields, "share", default=0.5))
    if path == "/god/radiation_burst":
        return shocks.radiation_burst(engine, _field_float(fields, "share", default=0.3))
    raise ValueError(f"unknown intervention: {path}")


def _content_length(header: Optional[str], limit: int = MAX_POST_BYTES) -> int:
    """Validate the declared body size before reading; a bad header is a 400, never a wait."""
    if not header:
        return 0
    try:
        length = int(header)
    except ValueError:
        raise ValueError("Content-Length must be a whole number") from None
    if length < 0:
        raise ValueError("Content-Length cannot be negative")
    if length > limit:
        raise ValueError(f"the request body must be at most {limit} bytes")
    return length


def _query_int(query: Dict[str, List[str]], name: str, default: int, low: int, high: int) -> int:
    values = query.get(name)
    if not values:
        return default
    try:
        value = int(values[0])
    except ValueError:
        raise ValueError(f"{name} must be a whole number") from None
    if not low <= value <= high:
        raise ValueError(f"{name} must be between {low} and {high}")
    return value


def _field_int(fields: Dict[str, List[str]], name: str,
               default: Optional[int] = None) -> int:
    values = fields.get(name)
    if not values:
        if default is None:
            raise ValueError(f"the form needs {name}")
        return default
    try:
        return int(values[0])
    except ValueError:
        raise ValueError(f"{name} must be a whole number") from None


def _bounded(name: str, value: int, low: int, high: int) -> int:
    """Refuse a value outside the world's safe creation bounds."""
    if not low <= value <= high:
        raise ValueError(f"{name} must be between {low} and {high}, got {value}")
    return value


def _bounded_float(name: str, value: float, low: float, high: float) -> float:
    """Refuse a non-finite or out-of-range float before world creation."""
    if not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"{name} must be between {low:g} and {high:g}, got {value}")
    return value


def _field_float(fields: Dict[str, List[str]], name: str,
                 default: Optional[float] = None) -> float:
    values = fields.get(name)
    if not values:
        if default is None:
            raise ValueError(f"the form needs {name}")
        return default
    try:
        return float(values[0])
    except ValueError:
        raise ValueError(f"{name} must be a number") from None


def _error_page(message: str) -> str:
    """A refusal page that names what was rejected and how to fix the request."""
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
            f"<title>Primordia: refused</title></head><body>"
            f"<h1>Refused</h1><p>Why: {html.escape(message)}</p>"
            f"<p>Fix: send whole numbers inside the shown bounds and try again.</p>"
            f'<p><a href="/">back to the observatory</a></p></body></html>')
