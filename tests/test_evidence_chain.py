import tempfile
import unittest
from pathlib import Path

from skillseco.ledger import Ledger


class EvidenceChainTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ledger = Ledger(Path(self.tmp.name) / "ledger.jsonl")

    def tearDown(self):
        self.tmp.cleanup()

    def test_selection_and_actual_execution_are_distinct_and_linked(self):
        selection = {
            "composition": [
                {"skill": "skill-a", "role": "research"},
                {"skill": "skill-b", "role": "verify"},
            ],
            "activation_chars": 120,
        }
        event = self.ledger.record_selection("investigate issue", selection,
                                             environment={"model": "model-x"})
        run_id = event["run_id"]

        result = self.ledger.record(
            "investigate issue", ["skill-a", "skill-c"], "success",
            run_id=run_id, environment={"model": "model-x"},
        )

        self.assertEqual(result["recommended_composition"], ["skill-a", "skill-b"])
        self.assertEqual(result["actual_composition"], ["skill-a", "skill-c"])
        report = self.ledger.report()
        self.assertEqual(report["runs"], 1)
        self.assertEqual(report["linked_runs"], 1)
        self.assertEqual(report["selection_events"], 1)
        self.assertIn("skill-c", report["per_skill"])
        self.assertNotIn("skill-b", report["per_skill"])

    def test_unknown_run_id_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "unknown run_id"):
            self.ledger.record("task", ["skill-a"], "success", run_id="missing")

    def test_task_mismatch_is_rejected(self):
        event = self.ledger.record_selection("task A", {"composition": []})
        with self.assertRaisesRegex(ValueError, "task does not match"):
            self.ledger.record("task B", [], "success", run_id=event["run_id"])

    def test_duplicate_evaluation_for_same_run_is_rejected(self):
        event = self.ledger.record_selection("task", {"composition": []})
        self.ledger.record("task", [], "success", run_id=event["run_id"])
        with self.assertRaisesRegex(ValueError, "already has an evaluation"):
            self.ledger.record("task", [], "success", run_id=event["run_id"])

    def test_legacy_records_remain_readable_and_are_marked_unlinked(self):
        self.ledger.record("legacy task", ["skill-a"], "success")
        report = self.ledger.report()
        self.assertEqual(report["runs"], 1)
        self.assertEqual(report["linked_runs"], 0)
        self.assertEqual(report["unlinked_runs"], 1)

    def test_success_without_baseline_is_not_counted_as_incremental_gain(self):
        event = self.ledger.record_selection("task", {"composition": ["skill-a"]})
        result = self.ledger.record("task", ["skill-a"], "success",
                                    run_id=event["run_id"])
        self.assertEqual(result["class"], "neutral")

    def test_linked_run_requires_baseline_run_reference_for_baseline_label(self):
        event = self.ledger.record_selection("task", {"composition": ["skill-a"]})
        with self.assertRaisesRegex(ValueError, "requires baseline_run_id"):
            self.ledger.record("task", ["skill-a"], "success",
                               run_id=event["run_id"], baseline_outcome="partial")

    def test_baseline_must_reference_same_task_evaluation(self):
        baseline_selection = self.ledger.record_selection("same task", {"composition": []})
        baseline = self.ledger.record("same task", [], "partial",
                                      run_id=baseline_selection["run_id"])
        treatment_selection = self.ledger.record_selection("same task", {"composition": []})
        result = self.ledger.record("same task", [], "success",
                                    run_id=treatment_selection["run_id"],
                                    baseline_run_id=baseline["run_id"])
        self.assertEqual(result["baseline_run_id"], baseline["run_id"])

    def test_conflicting_baseline_label_is_rejected(self):
        baseline_selection = self.ledger.record_selection("same task", {"composition": []})
        baseline = self.ledger.record("same task", [], "partial",
                                      run_id=baseline_selection["run_id"])
        treatment_selection = self.ledger.record_selection("same task", {"composition": []})
        with self.assertRaisesRegex(ValueError, "conflicts"):
            self.ledger.record("same task", [], "success",
                               run_id=treatment_selection["run_id"],
                               baseline_run_id=baseline["run_id"],
                               baseline_outcome="failure")


if __name__ == "__main__":
    unittest.main()
