"""Opt-in evaluation amortization cache for paired bench checks."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from skillseco import bench
from skillseco.capture import CaptureLog


def make_pair(root, name="normalize"):
    folders = {}
    for label, op in [("before", "strip().lower()"), ("after", "casefold()"),
                      ("fixed", "strip().casefold()")]:
        folder = root / label / name
        (folder / "scripts").mkdir(parents=True)
        (folder / "SKILL.md").write_text(
            "---\nname: normalize\ndescription: Normalize text.\n---\n",
            encoding="utf-8")
        (folder / "scripts/run.py").write_text(
            f"import sys\nprint(sys.stdin.read().{op})\n", encoding="utf-8")
        folders[label] = folder
    return folders


class BenchCacheTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.skills = make_pair(self.root / "skills")
        self.cache = self.root / "cache"
        self.cases = [{"id": "spaces", "input": "  tea  ", "expected": "tea\n"},
                      {"id": "case", "input": "Tea", "expected": "tea\n"}]

    def tearDown(self):
        self.tmp.cleanup()

    def test_cache_reuses_both_sides_without_executing(self):
        first = bench.compare(self.skills["before"], self.skills["after"],
                              self.cases, cache_dir=self.cache)
        self.assertEqual(first["verdict"], "regression")
        with patch("skillseco.bench._execute",
                   side_effect=AssertionError("cache hit must not execute")):
            second = bench.compare(self.skills["before"], self.skills["after"],
                                   self.cases, cache_dir=self.cache)
        self.assertEqual(second["verdict"], first["verdict"])
        self.assertEqual(second["counts"], first["counts"])
        for first_row, row in zip(first["cases"], second["cases"]):
            self.assertTrue(row["before"]["cached"])
            self.assertTrue(row["after"]["cached"])
            self.assertEqual(row["before"]["status"], first_row["before"]["status"])
            self.assertEqual(row["after"]["status"], first_row["after"]["status"])

    def test_unchanged_baseline_reuses_only_that_side(self):
        bench.compare(self.skills["before"], self.skills["after"],
                      self.cases, cache_dir=self.cache)
        # The fixed candidate is a new revision: baseline stays cached, the
        # candidate side executes once per case.
        calls = []

        def spy(*args, **kwargs):
            calls.append(args[5]["name"])
            return {"status": "pass", "ms": 1, "run_id": "fresh"}

        with patch("skillseco.bench._execute", side_effect=spy):
            repaired = bench.compare(self.skills["before"], self.skills["fixed"],
                                     self.cases, cache_dir=self.cache)
        self.assertEqual(len(calls), len(self.cases))
        self.assertTrue(all(c["before"].get("cached") for c in repaired["cases"]))
        self.assertTrue(all(not c["after"].get("cached") for c in repaired["cases"]))
        self.assertEqual(repaired["verdict"], "all_pass")

    def test_recorded_or_uncached_runs_never_use_cache(self):
        log = CaptureLog(self.root / "events.jsonl", enabled=True)
        bench.compare(self.skills["before"], self.skills["after"],
                      self.cases, log=log, cache_dir=self.cache)
        self.assertEqual(list(self.cache.glob("bench-*.json")), [])
        # Explicit opt-out leaves no cache files either.
        bench.compare(self.skills["before"], self.skills["after"],
                      self.cases, cache_dir=None)
        self.assertEqual(list(self.cache.glob("bench-*.json")), [])


if __name__ == "__main__":
    unittest.main()
