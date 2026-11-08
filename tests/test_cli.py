"""Unit tests for the command line: run, resume, stats and the interactive shell."""

import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from primordia import __version__
from primordia.cli import _persist_session, main
from primordia.engine import Engine
from primordia.genome import GENES, Genome
from primordia.save import load_from, save_to
from primordia.world import WorldConfig


class CliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = str(Path(self.temp.name) / "run.json")

    def run_cli(self, argv, stdin=""):
        out, err = io.StringIO(), io.StringIO()
        code = main(argv, out=out, err=err, stdin=io.StringIO(stdin))
        return code, out.getvalue(), err.getvalue()

    def test_run_reports_a_summary_and_writes_a_save(self):
        code, out, err = self.run_cli(["run", "--seed", "5", "--ticks", "40",
                                       "--save", self.path])
        self.assertEqual(code, 0, err)
        self.assertIn("population", out)
        self.assertEqual(load_from(self.path).tick, 40)

    def test_resume_continues_the_saved_history(self):
        self.run_cli(["run", "--seed", "5", "--ticks", "20", "--save", self.path])
        code, out, err = self.run_cli(["resume", self.path, "--ticks", "20"])
        self.assertEqual(code, 0, err)
        self.assertEqual(load_from(self.path).tick, 40)

    def test_stats_prints_population_species_and_fossil_counters(self):
        self.run_cli(["run", "--seed", "4", "--ticks", "80", "--save", self.path])
        code, out, err = self.run_cli(["stats", self.path])
        self.assertEqual(code, 0, err)
        for token in ("tick", "population", "species", "speciations"):
            self.assertIn(token, out)

    def test_stats_names_the_world_identity_and_kills(self):
        engine = Engine(config=WorldConfig(width=20, height=12, water_ratio=0.35),
                        seed=7, founders=30)
        for _ in range(5):
            engine.step()
        engine.kills = 7
        save_to(engine, self.path)
        code, out, err = self.run_cli(["stats", self.path])
        self.assertEqual(code, 0, err)
        for token in ("world: seed 7", "30 founders", "20x12", "water 35%", "7 kills"):
            self.assertIn(token, out)

    def test_stats_names_the_lineage_closest_to_speciation(self):
        self.run_cli(["run", "--seed", "4", "--ticks", "80", "--save", self.path])
        code, out, err = self.run_cli(["stats", self.path])
        self.assertEqual(code, 0, err)
        self.assertIn("closest to speciation", out)
        self.assertIn("drift", out)

    def test_repl_species_rows_carry_drift_and_the_diet_split(self):
        script = "step 5\nspecies 5\nquit\n"
        code, out, err = self.run_cli(["repl", "--seed", "5"], stdin=script)
        self.assertEqual(code, 0, err)
        self.assertIn("drift", out)
        self.assertIn("diet", out)
        self.assertIn("near", out)

    def test_reports_survive_a_zero_speciation_threshold(self):
        self.run_cli(["run", "--seed", "5", "--ticks", "20", "--save", self.path])
        engine = load_from(self.path)
        engine.registry.distance = 0.0
        save_to(engine, self.path)
        code, out, err = self.run_cli(["stats", self.path])
        self.assertEqual(code, 0, err)
        self.assertIn("closest to speciation", out)
        self.assertIn("no positive threshold", out)
        code, out, err = self.run_cli(["repl", self.path], stdin="species 5\nquit\n")
        self.assertEqual(code, 0, err)
        self.assertIn("no positive threshold", out)

    def test_missing_save_exits_one_with_why_and_fix(self):
        code, out, err = self.run_cli(["stats", str(Path(self.temp.name) / "nope.json")])
        self.assertEqual(code, 1)
        self.assertIn("Why:", err)
        self.assertIn("Fix:", err)

    def test_usage_errors_exit_two(self):
        code, out, err = self.run_cli(["run", "--ticks", "many"])
        self.assertEqual(code, 2)

    def test_run_refuses_negative_ticks_and_founders(self):
        for argv in (["run", "--ticks", "-5"],
                     ["run", "--founders", "-3"],
                     ["run", "--ticks", "-1", "--founders", "-1"]):
            code, out, err = self.run_cli(argv)
            self.assertEqual(code, 2, argv)
            self.assertIn("Fix:", err)

    def test_run_refuses_a_world_over_the_tile_limit(self):
        code, out, err = self.run_cli(["run", "--width", "1001", "--height", "1000",
                                       "--ticks", "0"])
        self.assertEqual(code, 2)
        self.assertIn("1001000", err.replace(",", ""))
        self.assertIn("1000000", err.replace(",", ""))
        self.assertIn("Fix:", err)

    def test_resume_and_web_refuse_negative_ticks(self):
        self.run_cli(["run", "--seed", "5", "--ticks", "5", "--save", self.path])
        code, out, err = self.run_cli(["resume", self.path, "--ticks", "-5"])
        self.assertEqual(code, 2)
        self.assertIn("Fix:", err)
        with mock.patch("primordia.web.serve", return_value=0) as serve_mock:
            code, out, err = self.run_cli(["web", self.path, "--ticks", "-5"])
        self.assertEqual(code, 2)
        self.assertIn("Fix:", err)
        self.assertFalse(serve_mock.called)

    def test_web_refuses_ports_outside_the_valid_range(self):
        for bad in ("-1", "70000"):
            code, out, err = self.run_cli(["web", "--port", bad])
            self.assertEqual(code, 2, bad)
            self.assertIn("Fix:", err)

    def test_require_non_negative_refuses_bools_and_non_ints(self):
        from primordia.cli import _require_non_negative
        for bad in (True, False, 1.5, "3", None):
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    _require_non_negative("ticks", bad)
        _require_non_negative("ticks", 0)

    def test_an_impossible_world_exits_two_with_a_fix(self):
        code, out, err = self.run_cli(["run", "--width", "0", "--ticks", "1"])
        self.assertEqual(code, 2)
        self.assertIn("Fix:", err)

    def test_version_flag_prints_the_version(self):
        code, out, err = self.run_cli(["--version"])
        self.assertEqual(code, 0, err)
        self.assertIn(__version__, out)

    def test_repl_steps_stats_hashes_saves_and_quits(self):
        script = "step 10\nstats\nhash\nsave {}\nquit\n".format(self.path)
        code, out, err = self.run_cli(["repl", "--seed", "5"], stdin=script)
        self.assertEqual(code, 0, err)
        self.assertIn("tick 10", out)
        self.assertEqual(load_from(self.path).tick, 10)

    def test_repl_save_accepts_a_path_with_spaces(self):
        path = Path(self.temp.name) / "my world.json"
        code, out, err = self.run_cli(["repl", "--seed", "5"],
                                      stdin=f"save {path}\nquit\n")
        self.assertEqual(code, 0, err)
        self.assertTrue(path.exists())
        self.assertIn(f"saved {path}", out)
        quoted = Path(self.temp.name) / "quoted world.json"
        code, out, err = self.run_cli(["repl", "--seed", "5"],
                                      stdin=f'save "{quoted}"\nquit\n')
        self.assertEqual(code, 0, err)
        self.assertTrue(quoted.exists())
        self.assertIn(f"saved {quoted}", out)

    def test_repl_survives_unknown_commands(self):
        code, out, err = self.run_cli(["repl", "--seed", "5"], stdin="frobnicate\nquit\n")
        self.assertEqual(code, 0)
        self.assertIn("unknown", out.lower())

    def test_repl_refuses_zero_row_listings(self):
        code, out, err = self.run_cli(["repl", "--seed", "5"],
                                      stdin="species 0\nfossil 0\nquit\n")
        self.assertEqual(code, 0, err)
        self.assertEqual(out.count("positive whole number"), 2)

    def test_the_observatory_persists_session_changes_back_to_its_save(self):
        self.run_cli(["run", "--seed", "5", "--ticks", "20", "--save", self.path])
        engine = load_from(self.path)
        start = engine.snapshot_hash()
        for _ in range(5):
            engine.step()
        out = io.StringIO()
        self.assertTrue(_persist_session(engine, self.path, start, out))
        self.assertIn("saved", out.getvalue())
        self.assertEqual(load_from(self.path).tick, 25)

    def test_an_untouched_observatory_leaves_its_save_alone(self):
        self.run_cli(["run", "--seed", "5", "--ticks", "20", "--save", self.path])
        before = Path(self.path).stat().st_mtime_ns
        engine = load_from(self.path)
        out = io.StringIO()
        self.assertFalse(_persist_session(engine, self.path, engine.snapshot_hash(), out))
        self.assertEqual(Path(self.path).stat().st_mtime_ns, before)

    def test_a_web_pre_roll_is_persisted_when_the_observatory_exits(self):
        self.run_cli(["run", "--seed", "5", "--ticks", "20", "--save", self.path])
        with mock.patch("primordia.web.serve", return_value=0):
            code, out, err = self.run_cli(["web", self.path, "--ticks", "5"])
        self.assertEqual(code, 0, err)
        self.assertEqual(load_from(self.path).tick, 25)

    def test_a_bare_web_view_leaves_the_save_untouched(self):
        self.run_cli(["run", "--seed", "5", "--ticks", "20", "--save", self.path])
        before = Path(self.path).stat().st_mtime_ns
        with mock.patch("primordia.web.serve", return_value=0):
            code, out, err = self.run_cli(["web", self.path])
        self.assertEqual(code, 0, err)
        self.assertEqual(Path(self.path).stat().st_mtime_ns, before)

    def test_web_open_flag_reaches_the_observatory(self):
        with mock.patch("primordia.web.serve", return_value=0) as serve_mock:
            code, out, err = self.run_cli(["web", "--open", "--port", "0"])
        self.assertEqual(code, 0, err)
        self.assertTrue(serve_mock.call_args.kwargs["open_browser"])

    def test_web_pre_roll_records_history_for_the_charts(self):
        with mock.patch("primordia.web.serve", return_value=0) as serve_mock:
            code, out, err = self.run_cli(["web", "--seed", "5", "--ticks", "40"])
        self.assertEqual(code, 0, err)
        history = serve_mock.call_args.kwargs["history"]
        self.assertGreater(len(history), 2)
        self.assertEqual(history[0]["tick"], 0)
        self.assertEqual(history[-1]["tick"], 40)
        ticks = [point["tick"] for point in history]
        self.assertEqual(ticks, sorted(ticks))
        engine = serve_mock.call_args.args[0]
        self.assertEqual(history[-1]["population"], len(engine.creatures))

    def test_a_bare_web_view_starts_history_at_the_current_tick(self):
        with mock.patch("primordia.web.serve", return_value=0) as serve_mock:
            code, out, err = self.run_cli(["web", "--seed", "5"])
        self.assertEqual(code, 0, err)
        history = serve_mock.call_args.kwargs["history"]
        self.assertEqual([point["tick"] for point in history], [0])

    def test_repl_fossil_names_extinction_ancestors(self):
        engine = Engine(config=WorldConfig(width=16, height=10, water_ratio=0.0),
                        seed=3, founders=0)
        engine.spawn(Genome(genes=tuple(0.5 for _ in GENES)), 1, 1, energy=20.0)
        engine.spawn(Genome(genes=tuple(0.9 for _ in GENES)), 1, 2, energy=20.0)
        engine.step()
        engine.creatures = [creature for creature in engine.creatures
                            if creature.species == 1]
        engine.step()
        save_to(engine, self.path)
        code, out, err = self.run_cli(["repl", self.path], stdin="fossil 5\nquit\n")
        self.assertEqual(code, 0, err)
        self.assertIn("extinction of species 2 (ancestor 1)", out)

    def test_repl_save_error_stays_in_the_shell(self):
        code, out, err = self.run_cli(["repl", "--seed", "5"],
                                      stdin="save {}\nstats\nquit\n".format(self.temp.name))
        self.assertEqual(code, 0, err)
        self.assertIn("Why:", out)
        self.assertIn("tick", out)
