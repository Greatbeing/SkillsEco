"""Capture id sidecar, generic host event ingest and opt-in baseline linking."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from skillseco import evidence
from skillseco.capture import CaptureLog, sync_to_ledger
from skillseco.cli import main
from skillseco.ledger import Ledger


class CaptureIndexTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.path = self.root / "capture-events.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def test_has_run_id_sidecar_incremental_and_rebuild(self):
        log = CaptureLog(self.path, enabled=True)
        log.record("skill_loaded", "run-one", "observed",
                   skill={"name": "a"})
        self.assertTrue(log.has_run_id("run-one"))
        self.assertFalse(log.has_run_id("run-two"))
        # Another writer appends; the existing instance catches up incrementally.
        CaptureLog(self.path, enabled=True).record(
            "skill_invoked", "run-two", "observed", skill={"name": "b"})
        self.assertTrue(log.has_run_id("run-two"))
        # A corrupt sidecar rebuilds from the JSONL source of truth.
        ids_path, _ = log._index_paths()
        ids_path.write_text("broken\n", encoding="utf-8")
        self.assertTrue(log.has_run_id("run-one"))
        self.assertFalse(log.has_run_id("run-missing"))

    def test_ingest_host_event_validates_and_redacts(self):
        log = CaptureLog(self.path, enabled=True)
        result = evidence.ingest_host_event(log, {
            "event_type": "skill_invoked", "run_id": "host-1",
            "source": "observed", "skill_name": "alpha",
            "payload": {"note": "ok", "api_key": "secret"},
        })
        self.assertTrue(result["recorded"])
        events = log.events()
        self.assertEqual(events[0]["skill"], {"name": "alpha"})
        self.assertNotIn("secret", json.dumps(events))
        with self.assertRaisesRegex(ValueError, "event_type"):
            evidence.ingest_host_event(log, {"event_type": "bad", "run_id": "x"})
        with self.assertRaisesRegex(ValueError, "run_id"):
            evidence.ingest_host_event(log, {"event_type": "skill_invoked"})
        disabled = CaptureLog(self.root / "off.jsonl", enabled=False)
        self.assertFalse(evidence.ingest_host_event(
            disabled, {"event_type": "skill_invoked", "run_id": "x"})["recorded"])


class AutoBaselineTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.ledger_path = self.root / "ledger.jsonl"
        self.ledger = Ledger(self.ledger_path)
        self.selection = {"composition": [
            {"skill": "alpha", "role": "other", "score": 0.9}],
            "task_type": "build", "host_model": "m", "embedder": "stub"}
        self.sel1 = self.ledger.record_selection("same task", self.selection)
        self.ledger.record(run_id=self.sel1["run_id"], composition=["alpha"],
                           outcome="success")
        self.sel2 = self.ledger.record_selection("same task", self.selection)

    def tearDown(self):
        self.tmp.cleanup()

    def test_infer_baseline_latest_non_seed_same_task(self):
        candidate = self.ledger.infer_baseline("same task")
        self.assertEqual(candidate["run_id"], self.sel1["run_id"])
        self.assertEqual(candidate["outcome"], "success")
        self.assertIsNone(self.ledger.infer_baseline("other task"))
        self.assertIsNone(self.ledger.infer_baseline(
            "same task", exclude_run_id=self.sel1["run_id"]))

    def test_cli_record_auto_baseline_is_opt_in_and_marked(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main([
                "--ledger", str(self.ledger_path), "record", "same task",
                "--composition", "alpha", "--outcome", "partial",
                "--run-id", self.sel2["run_id"], "--allow-unknown",
                "--auto-baseline",
            ])
        self.assertEqual(code, 0, err.getvalue())
        entry = self.ledger.evaluations()[-1]
        self.assertEqual(entry["baseline_run_id"], self.sel1["run_id"])
        self.assertEqual(entry["baseline_source"], "linked_evaluation")
        self.assertTrue(entry["environment"].get("baseline_inferred"))
        self.assertEqual(entry["class"], "regression")

    def test_capture_sync_auto_baseline(self):
        log = CaptureLog(self.root / "capture-events.jsonl", enabled=True)
        log.record("skill_loaded", self.sel2["run_id"], "observed",
                   skill={"name": "alpha"})
        log.record("outcome_reported", self.sel2["run_id"], "reported",
                   payload={"outcome": "partial", "composition": ["alpha"]})
        dry = sync_to_ledger(log.events(), self.ledger, apply=False,
                             auto_baseline=True)
        self.assertEqual(dry["would_sync"], [self.sel2["run_id"]])
        self.assertEqual(dry["baseline_inferred"], [self.sel2["run_id"]])
        sync_to_ledger(log.events(), self.ledger, apply=True,
                       auto_baseline=True)
        entry = [e for e in self.ledger.evaluations()
                 if e.get("run_id") == self.sel2["run_id"]][0]
        self.assertEqual(entry["baseline_run_id"], self.sel1["run_id"])
        self.assertTrue(entry["environment"].get("baseline_inferred"))
        # Without the opt-in flag no baseline is fabricated.
        sel3 = self.ledger.record_selection("same task", self.selection)
        log.record("outcome_reported", sel3["run_id"], "reported",
                   payload={"outcome": "partial", "composition": ["alpha"]})
        sync_to_ledger(log.events(), self.ledger, apply=True,
                       auto_baseline=False)
        entry3 = [e for e in self.ledger.evaluations()
                  if e.get("run_id") == sel3["run_id"]][0]
        self.assertIsNone(entry3["baseline_run_id"])


if __name__ == "__main__":
    unittest.main()
