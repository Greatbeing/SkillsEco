"""P2 capture adapter: observed != inferred, load != fulfillment."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from skillseco.capture import (CaptureLog, completeness, derive_runs,
                               ledger_kwargs, skill_version_hash,
                               sync_to_ledger)
from skillseco.ledger import Ledger


class Capture(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "capture.jsonl"

    def tearDown(self):
        self.dir.cleanup()

    def test_load_is_not_fulfillment(self):
        log = CaptureLog(self.path, enabled=True)
        log.record("selection_recommended", "run1", "reported",
                   payload={"composition": ["alpha"]})
        log.record("skill_loaded", "run1", "observed",
                   skill={"name": "alpha", "version_hash": "abc"})
        run = derive_runs(log.events())["run1"]
        self.assertFalse(run["fulfillment_known"])
        self.assertEqual(run["inferred_composition"], ["alpha"])
        self.assertIsNone(ledger_kwargs(run))

    def test_outcome_and_correction_chain(self):
        log = CaptureLog(self.path, enabled=True)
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
        log = CaptureLog(self.path, enabled=True)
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
        # Conservative default: bare construction is opt-in only.
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(CaptureLog(self.path).enabled)
        with mock.patch.dict(os.environ, {"SKILLSECO_CAPTURE": "on"}):
            self.assertTrue(CaptureLog(self.path).enabled)

    def test_task_text_excluded_and_secrets_dropped(self):
        log = CaptureLog(self.path, enabled=True)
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
        log = CaptureLog(self.path, enabled=True)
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


    def _seed_ledger(self):
        ledger = Ledger(Path(self.dir.name) / "ledger.jsonl")
        sel = ledger.record_selection(
            "write a memo", {"composition": [{"skill": "alpha"}]},
            task_type="write")
        return ledger, sel["run_id"]

    def test_sync_closed_loop_dry_run_then_apply_idempotent(self):
        ledger, run_id = self._seed_ledger()
        log = CaptureLog(self.path, enabled=True)
        log.record("selection_recommended", run_id, "reported",
                   payload={"composition": ["alpha"]})
        log.record("skill_loaded", run_id, "reported",
                   skill={"name": "alpha", "version_hash": "abc"})
        # Load alone never syncs.
        out = sync_to_ledger(log.events(), ledger, apply=True)
        self.assertEqual(out["skipped_no_outcome"], [run_id])
        self.assertEqual(ledger.evaluations(), [])
        log.record("outcome_reported", run_id, "reported",
                   payload={"outcome": "success",
                            "composition": ["alpha"]})
        # Dry-run default writes nothing.
        out = sync_to_ledger(log.events(), ledger)
        self.assertEqual(out["would_sync"], [run_id])
        self.assertEqual(ledger.evaluations(), [])
        # Apply closes the loop, linked to the selection.
        out = sync_to_ledger(log.events(), ledger, apply=True)
        self.assertEqual(out["synced"], [run_id])
        ev = ledger.evaluations()
        self.assertEqual(len(ev), 1)
        self.assertEqual(ev[0]["linkage"], "linked")
        self.assertEqual(ev[0]["evaluation_source"], "capture-reported")
        # Re-sync is idempotent.
        out = sync_to_ledger(log.events(), ledger, apply=True)
        self.assertEqual(out["skipped_already_evaluated"], [run_id])
        self.assertEqual(len(ledger.evaluations()), 1)

    def test_sync_skips_unknown_selection_and_reports_gaps(self):
        ledger, run_id = self._seed_ledger()
        log = CaptureLog(self.path, enabled=True)
        log.record("outcome_reported", "ghost-run", "reported",
                   payload={"outcome": "success",
                            "composition": ["alpha"]})
        log.record("skill_loaded", run_id, "reported",
                   skill={"name": "beta"})
        out = sync_to_ledger(log.events(), ledger, apply=True)
        self.assertEqual(out["skipped_no_selection"], ["ghost-run"])
        self.assertEqual(out["skipped_no_outcome"], [run_id])
        self.assertEqual(ledger.evaluations(), [])
        comp = completeness(log.events())
        self.assertEqual(comp["runs"], 2)
        self.assertEqual(comp["load_without_outcome"], 1)
        self.assertEqual(comp["load_without_outcome_run_ids"], [run_id])
        self.assertEqual(comp["full_chain"], 0)

    def test_baseline_default_field_counted_not_faked(self):
        # Exp019: baseline present counts, absent is listed missing;
        # linked baseline passes to ledger kwargs, bare claim does not.
        log = CaptureLog(self.path, enabled=True)
        log.record("outcome_reported", "run1", "reported",
                   payload={"outcome": "failure", "composition": ["alpha"],
                            "baseline_outcome": "success",
                            "baseline_run_id": "base1"})
        log.record("outcome_reported", "run2", "reported",
                   payload={"outcome": "success", "composition": ["beta"]})
        runs = derive_runs(log.events())
        kw = ledger_kwargs(runs["run1"])
        self.assertEqual(kw["baseline_run_id"], "base1")
        self.assertEqual(kw["baseline_outcome"], "success")
        self.assertNotIn("baseline_run_id", ledger_kwargs(runs["run2"]))
        comp = completeness(log.events())
        self.assertEqual(comp["baseline_coverage"], 0.5)
        self.assertEqual(comp["baseline_missing_run_ids"], ["run2"])


if __name__ == "__main__":
    unittest.main()
