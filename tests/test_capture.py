"""P2 capture adapter: observed != inferred, load != fulfillment."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from skillseco.capture import (CaptureLog, derive_runs, ledger_kwargs,
                               skill_version_hash)


class Capture(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "capture.jsonl"

    def tearDown(self):
        self.dir.cleanup()

    def test_load_is_not_fulfillment(self):
        log = CaptureLog(self.path)
        log.record("selection_recommended", "run1", "reported",
                   payload={"composition": ["alpha"]})
        log.record("skill_loaded", "run1", "observed",
                   skill={"name": "alpha", "version_hash": "abc"})
        run = derive_runs(log.events())["run1"]
        self.assertFalse(run["fulfillment_known"])
        self.assertEqual(run["inferred_composition"], ["alpha"])
        self.assertIsNone(ledger_kwargs(run))

    def test_outcome_and_correction_chain(self):
        log = CaptureLog(self.path)
        log.record("skill_loaded", "run1", "observed",
                   skill={"name": "alpha"})
        log.record("outcome_reported", "run1", "reported",
                   payload={"outcome": "success",
                            "composition": ["alpha", "beta"]})
        run = derive_runs(log.events())["run1"]
        kw = ledger_kwargs(run)
        self.assertEqual(kw["composition"], ["alpha", "beta"])
        self.assertEqual(kw["evaluation_source"], "capture-reported")
        # Owner correction supersedes, original event stays in stream.
        log.record("correction", "run1", "reported",
                   payload={"outcome": "partial"})
        run = derive_runs(log.events())["run1"]
        self.assertEqual(run["outcome"], "partial")
        self.assertTrue(run["corrected"])
        self.assertEqual(run["events"], 3)

    def test_inferred_composition_labelled(self):
        log = CaptureLog(self.path)
        log.record("skill_invoked", "run1", "observed",
                   skill={"name": "alpha"})
        log.record("outcome_reported", "run1", "reported",
                   payload={"outcome": "failure"})
        kw = ledger_kwargs(derive_runs(log.events())["run1"])
        self.assertEqual(kw["composition"], ["alpha"])
        self.assertEqual(kw["evaluation_source"],
                         "capture-inferred-composition")

    def test_opt_out_writes_nothing(self):
        log = CaptureLog(self.path, enabled=False)
        self.assertIsNone(log.record("skill_loaded", "r", "observed",
                                     skill={"name": "a"}))
        self.assertFalse(self.path.exists())
        with mock.patch.dict(os.environ, {"SKILLSECO_CAPTURE": "off"}):
            log = CaptureLog(self.path)
            self.assertFalse(log.enabled)

    def test_task_text_excluded_and_secrets_dropped(self):
        log = CaptureLog(self.path)
        e = log.record("selection_recommended", "run1", "reported",
                       task="confidential task text", task_type="write",
                       host={"model": "m", "api_key": "nope"},
                       payload={"composition": ["a"],
                                "nested": {"password": "nope", "ok": 1}})
        self.assertNotIn("task", e)
        self.assertIn("task_hash", e)
        self.assertNotIn("api_key", e["host"])
        self.assertNotIn("password", e["payload"]["nested"])
        self.assertEqual(e["payload"]["nested"]["ok"], 1)

    def test_validation_and_version_hash(self):
        log = CaptureLog(self.path)
        with self.assertRaises(ValueError):
            log.record("bogus", "r", "observed")
        with self.assertRaises(ValueError):
            log.record("skill_loaded", "r", "guessed")
        with self.assertRaises(ValueError):
            log.record("outcome_reported", "r", "reported",
                       payload={"outcome": "great"})
        f = Path(self.dir.name) / "SKILL.md"
        f.write_text("---\nname: a\n---\nbody", encoding="utf-8")
        h1 = skill_version_hash(f)
        f.write_text("---\nname: a\n---\nbody v2", encoding="utf-8")
        self.assertNotEqual(h1, skill_version_hash(f))


if __name__ == "__main__":
    unittest.main()
