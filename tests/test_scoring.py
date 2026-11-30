# Copyright 2026 The UnloadBench Authors.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""Regression checks for public episode scoring, runnable with standard-library unittest."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from unloadbench.cli import main
from unloadbench.scoring import episode_scores, score_run


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def episode(name="A_0_1", task="A", tier=0, **kwargs):
    fields = dict(scene=name, task=task, tier=tier, items=8, delivered=6, disturbed=0,
                  collapsed=0, duration_s=74, valid=True)
    return {**fields, **kwargs}


class ScoreTests(unittest.TestCase):
    def test_aggregate_preserves_unique_damage(self):
        row = episode(collapsed=1, crushed=2, pressed=1, damaged=2, decision_s=5)
        result = score_run([row])
        self.assertEqual(result["overall"], {k: episode_scores(row)[k] for k in result["overall"]})
        self.assertEqual(result["overall"]["ubs"], 25)
        self.assertEqual(result["overall"]["ecph"], 3600*6 / (74 + 2*30 + 2*8))
        self.assertEqual(result["overall"]["ecph_decision"], 3600*6 / (74 + 2*30 + 2*8 + 5))
        self.assertEqual(episode_scores(episode(collapsed=4, damaged=0))["ubs"], 75)

    def test_legacy_damaged_fields(self):
        legacy = episode(collapsed=1, crushed=2)
        self.assertEqual(score_run([legacy])["overall"]["ubs"], 0)
        self.assertEqual(episode_scores(episode(collapsed=1))["ubs"], 50)
        self.assertEqual(episode_scores({**legacy, "damaged": None}), episode_scores(legacy))

    def test_invalid_and_missing_verdict(self):
        row = episode()
        del row["valid"]
        for value in (row, {**row, "valid": None}, {**row, "valid": False}):
            self.assertEqual(episode_scores(value)["ecph"], 0)
            self.assertEqual(episode_scores(value)["ubs"], 0)

    def test_scope_and_legacy_scene_identifier(self):
        rows = [episode("A:0:1", damaged=1), episode("B_1_2", task="B", tier=1, error="failed")]
        manifest = [{"scene": "A_0_1", "task": "A", "tier": 0, "items": 8},
                    {"scene": "B_1_2", "task": "B", "tier": 1, "items": 8},
                    {"seed": 3, "task": "B", "tier": 1, "items": 8}]
        result = score_run(rows, manifest)
        self.assertEqual(result["coverage"]["failures"], {"error": 1, "absent": 1})
        self.assertEqual(result["overall"]["ubs"], 25)
        self.assertEqual(result["coverage"]["valid"], 1)

    def test_equal_weighting_of_tiers_and_tasks(self):
        rows = [episode("A_0_1", delivered=8), episode("A_0_2", delivered=8),
                episode("A_1_3", tier=1, delivered=0), episode("B_0_4", "B", delivered=0)]
        self.assertEqual(score_run(rows)["overall"]["ubs"], 25.0)

    def test_coverage_mismatch_and_duplicates(self):
        manifest = [{"scene":"A_0_1", "task":"A", "tier":0, "items":8}]
        self.assertEqual(score_run([episode(items=9)], manifest)["coverage"]["failures"],
                         {"scene metadata mismatch":1})
        self.assertEqual(score_run([episode(horizon=41)], manifest)["coverage"]["failures"],
                         {"horizon":1})
        with self.assertRaisesRegex(ValueError, "duplicate"):
            score_run([episode(), episode("A:0:1")], manifest)
        with self.assertRaisesRegex(ValueError, "outside manifest"):
            score_run([episode("A_0_20")], manifest)

    def test_workload_cap_and_raw_floor(self):
        self.assertEqual(episode_scores(episode(items=80, delivered=70))["n_eff"], 40)
        self.assertEqual(episode_scores(episode(items=80, delivered=70))["ubs"], 100)
        result = episode_scores(episode(delivered=0, damaged=3))
        self.assertEqual(result["ubs_raw"], -75)
        self.assertEqual(result["ubs"], 0)

    def test_invalid_numbers_report_scene(self):
        for bad in (episode(duration_s=-1), episode(crushed=-5), episode(valid="false"),
                    episode(delivered=True), episode(decision_s=float("nan"))):
            with self.assertRaisesRegex(ValueError, "scene A_0_1"):
                score_run([bad])

    def test_cli_example_and_directory(self):
        path = EXAMPLES / "episodes.json"
        manifest = EXAMPLES / "manifest.json"
        def read_output(input_path):
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream):
                self.assertEqual(main(["score", str(input_path), "--manifest", str(manifest)]), 0)
            return json.loads(stream.getvalue())
        expected = read_output(path)
        self.assertEqual(expected["overall"]["ubs"], 75)
        self.assertEqual(expected["overall"]["ecph"], 210)
        with tempfile.TemporaryDirectory() as temp:
            for ix, row in enumerate(json.loads(path.read_text(encoding="utf-8"))):
                (Path(temp) / f"ep_{ix}.json").write_text(json.dumps(row), encoding="utf-8")
            self.assertEqual(read_output(temp), expected)


if __name__ == "__main__":
    unittest.main()
