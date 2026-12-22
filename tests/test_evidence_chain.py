"""Evidence-chain tests (v0.2): selection -> run_id -> execution record,
plus seed-threshold separation, CLI end-to-end flow, and breed gating."""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from skillseco.cli import main
from skillseco.ledger import Ledger
from skillseco.policy import evaluate
from skillseco.quarantine import quarantine_report
from skillseco.registry import Skill
from skillseco.selector import EmbeddingError, TfidfEmbedder, select


def make_skill(root, name, text):
    d = Path(root) / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(text, encoding="utf-8")
    return d


class EvidenceChainLedgerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ledger = Ledger(Path(self.tmp.name) / "ledger.jsonl")

    def tearDown(self):
        self.tmp.cleanup()

    def _select(self, task, composition=("a",), task_type="research",
                host_model="m1"):
        sel = {"composition": [{"skill": n, "role": "other", "score": 0.9}
                               for n in composition],
               "task_type": task_type, "host_model": host_model,
               "embedder": "stub"}
        return self.ledger.record_selection(task, sel,
                                            environment={"harness": "test"})

    def test_selection_event_persisted_not_counted_as_run(self):
        ev = self.ledger.record_selection(
            "深度调研任务",
            {"composition": [{"skill": "a", "role": "other", "score": 0.9}],
             "task_type": "research", "embedder": "stub"})
        self.assertEqual(len(ev["run_id"]), 16)
        self.assertEqual(ev["event_type"], "selection")
        r = self.ledger.report()
        self.assertEqual((r["runs"], r["selection_events"], r["linked_runs"]), (0, 1, 0))
        self.assertEqual(r["per_skill"], {})
        row = self.ledger.entries()[0]
        self.assertEqual(row["recommended_composition"], ["a"])
        self.assertEqual(row["task"], "深度调研任务")
        self.assertEqual(self.ledger.evaluations(), [])

    def test_linked_record_inherits_and_matches_context(self):
        ev_base = self._select("task one", composition=("a",), task_type="build",
                               host_model="m9")
        self.ledger.record(run_id=ev_base["run_id"], composition=["a"],
                           outcome="partial")
        ev = self._select("task one", composition=("a", "b"), task_type="build",
                          host_model="m9")
        rec = self.ledger.record(run_id=ev["run_id"], composition=["a"],
                                 outcome="success",
                                 baseline_run_id=ev_base["run_id"],
                                 review_burden=2, elapsed_min=12)
        self.assertEqual(rec["task"], "task one")
        self.assertEqual(rec["task_type"], "build")
        self.assertEqual(rec["host_model"], "m9")
        self.assertEqual(rec["linkage"], "linked")
        self.assertEqual(rec["run_id"], ev["run_id"])
        self.assertEqual(rec["recommended_composition"], ["a", "b"])
        self.assertFalse(rec["followed_recommendation"])
        self.assertEqual(rec["class"], "gain")
        self.assertEqual(rec["baseline_source"], "linked_evaluation")
        self.assertEqual(rec["baseline_outcome"], "partial")
        self.assertEqual(rec["environment"].get("harness"), "test")

        with self.assertRaisesRegex(ValueError, "already has an evaluation"):
            self.ledger.record(run_id=ev["run_id"], composition=["a"],
                               outcome="failure")
        with self.assertRaisesRegex(ValueError, "unknown run_id"):
            self.ledger.record(run_id="0123456789abcdef", composition=["a"],
                               outcome="success")
        ev2 = self._select("task one", task_type="build", host_model="m9")
        with self.assertRaisesRegex(ValueError, "task does not match"):
            self.ledger.record("different task", run_id=ev2["run_id"],
                               composition=["a"], outcome="success")
        with self.assertRaisesRegex(ValueError, "task_type conflicts"):
            self.ledger.record(run_id=ev2["run_id"], composition=["a"],
                               outcome="success", task_type="review")
        with self.assertRaisesRegex(ValueError, "host_model conflicts"):
            self.ledger.record(run_id=ev2["run_id"], composition=["a"],
                               outcome="success", host_model="m2")

    def test_unknown_run_id_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "unknown run_id"):
            self.ledger.record(run_id="deadbeefdeadbeef", composition=["a"],
                               outcome="success")

    def test_task_mismatch_is_rejected(self):
        ev = self._select("task one")
        with self.assertRaisesRegex(ValueError, "task does not match"):
            self.ledger.record("another task", run_id=ev["run_id"],
                               composition=["a"], outcome="success")

    def test_duplicate_evaluation_for_same_run_is_rejected(self):
        ev = self._select("task one")
        self.ledger.record(run_id=ev["run_id"], composition=["a"],
                           outcome="success")
        with self.assertRaisesRegex(ValueError, "already has an evaluation"):
            self.ledger.record(run_id=ev["run_id"], composition=["a"],
                               outcome="failure")

    def test_linked_run_requires_baseline_run_reference_for_baseline_label(self):
        # PR #1 rule: on a linked run a self-reported baseline_outcome is
        # rejected; only baseline_run_id pointing at a recorded same-task
        # evaluation can support an incremental-gain claim.
        ev = self._select("task one")
        with self.assertRaisesRegex(
                ValueError, "baseline_outcome requires baseline_run_id"):
            self.ledger.record(run_id=ev["run_id"], composition=["a"],
                               outcome="success", baseline_outcome="partial")
        # the rejected attempt must not consume the run_id
        rec = self.ledger.record(run_id=ev["run_id"], composition=["a"],
                                 outcome="success")
        self.assertEqual(rec["class"], "neutral")
        # legacy unlinked records may still carry a reported_claim baseline
        legacy = self.ledger.record("task one", ["a"], "success",
                                    baseline_outcome="partial")
        self.assertEqual(legacy["baseline_source"], "reported_claim")
        self.assertEqual(legacy["linkage"], "legacy_unlinked")

    def test_baseline_must_reference_same_task_evaluation(self):
        ev1 = self._select("task one")
        self.ledger.record(run_id=ev1["run_id"], composition=["a"],
                           outcome="partial")
        ev2 = self._select("task two")
        with self.assertRaisesRegex(ValueError, "baseline task must match"):
            self.ledger.record(run_id=ev2["run_id"], composition=["a"],
                               outcome="success",
                               baseline_run_id=ev1["run_id"])

    def test_conflicting_baseline_label_is_rejected(self):
        ev1 = self._select("task one")
        self.ledger.record(run_id=ev1["run_id"], composition=["a"],
                           outcome="partial")
        ev2 = self._select("task one")
        with self.assertRaisesRegex(
                ValueError, "conflicts with the referenced baseline_run_id"):
            self.ledger.record(run_id=ev2["run_id"], composition=["a"],
                               outcome="success",
                               baseline_run_id=ev1["run_id"],
                               baseline_outcome="failure")

    def test_linked_success_without_baseline_is_neutral(self):
        ev = self._select("task one")
        self.ledger.record(run_id=ev["run_id"], composition=["a"],
                           outcome="success")
        entry = self.ledger.evaluations()[0]
        self.assertEqual(entry["class"], "neutral")
        r = self.ledger.report()
        self.assertEqual((r["gains"], r["regressions"], r["neutral"]), (0, 0, 1))
        self.assertEqual(r["linked_success_without_baseline"], 1)
        # credit (ranking signal) is still recorded; only the gain claim is neutral
        self.assertAlmostEqual(
            self.ledger.contextual_credit("research", "m1")["a"]["credit"], 1.0)

    def test_baseline_run_id_links_to_recorded_evaluation(self):
        ev1 = self._select("same task")
        e1 = self.ledger.record(run_id=ev1["run_id"], composition=["a"],
                                outcome="success")
        # linked success with no traceable baseline is neutral, not a gain
        self.assertEqual(e1["class"], "neutral")
        ev2 = self._select("same task")
        e2 = self.ledger.record(run_id=ev2["run_id"], composition=["a"],
                                outcome="failure", baseline_run_id=ev1["run_id"])
        self.assertEqual(e2["baseline_outcome"], "success")
        self.assertEqual(e2["baseline_source"], "linked_evaluation")
        self.assertEqual(e2["baseline_run_id"], ev1["run_id"])
        self.assertEqual(e2["class"], "regression")

        ev3 = self._select("same task")
        with self.assertRaisesRegex(ValueError, "conflicts with the referenced baseline_run_id"):
            self.ledger.record(run_id=ev3["run_id"], composition=["a"],
                               outcome="failure", baseline_run_id=ev1["run_id"],
                               baseline_outcome="failure")
        ev4 = self._select("another task entirely")
        with self.assertRaisesRegex(ValueError, "baseline task must match"):
            self.ledger.record(run_id=ev4["run_id"], composition=["a"],
                               outcome="success", baseline_run_id=ev1["run_id"])
        with self.assertRaisesRegex(ValueError, "must reference one recorded evaluation"):
            self.ledger.record("x", ["a"], "success",
                               baseline_run_id="nonexistent")
        r = self.ledger.report()
        self.assertEqual(r["runs"], 2)
        self.assertEqual(r["linked_runs"], 2)
        self.assertEqual(r["baseline_linked_runs"], 1)
        # linked runs can no longer carry a self-reported baseline claim
        self.assertEqual(r["baseline_claimed_runs"], 0)

    def test_legacy_unlinked_records_keep_classification(self):
        e = self.ledger.record("t", ["a"], "success", baseline_outcome="partial")
        self.assertEqual(e["linkage"], "legacy_unlinked")
        self.assertIsNone(e["run_id"])
        self.assertIsNone(e["followed_recommendation"])
        self.assertEqual(e["class"], "gain")
        r = self.ledger.report()
        self.assertEqual((r["runs"], r["linked_runs"], r["unlinked_runs"]), (1, 0, 1))
        self.assertEqual(r["linked_success_without_baseline"], 0)

    def test_seed_and_run_id_mutually_exclusive(self):
        ev = self._select("t")
        with self.assertRaisesRegex(ValueError, "seed records cannot link"):
            self.ledger.record(run_id=ev["run_id"], composition=["a"],
                               outcome="success", seed=True)

    def test_corrupt_lines_are_skipped_and_counted(self):
        self.ledger.record("valid", ["a"], "success")
        with self.ledger.path.open("a", encoding="utf-8", newline="\n") as f:
            f.write("\n")
            f.write("{not json}\n")
            f.write("[1, 2, 3]\n")
        r = self.ledger.report()
        self.assertEqual(r["runs"], 1)
        self.assertEqual(r["corrupt_lines"], 2)
        self.assertEqual(len(self.ledger.entries()), 1)
        # a later valid append still works after corrupt lines
        self.ledger.record("later", ["b"], "negative_transfer")
        r2 = self.ledger.report()
        self.assertEqual(r2["runs"], 2)
        self.assertEqual(r2["regressions"], 1)
        self.assertEqual(r2["corrupt_lines"], 2)

    def test_legacy_row_without_class_is_classified_on_read(self):
        with self.ledger.path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"task": "legacy", "composition": ["a"],
                                "outcome": "success",
                                "baseline_outcome": "failure"},
                               ensure_ascii=False) + "\n")
        r = self.ledger.report()
        self.assertEqual((r["runs"], r["gains"], r["linked_runs"]), (1, 1, 0))


class SeedThresholdTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ledger = Ledger(Path(self.tmp.name) / "ledger.jsonl")

    def tearDown(self):
        self.tmp.cleanup()

    def _skill(self, name, origin="curated"):
        return Skill(name, f"/x/{name}/SKILL.md", trigger_description=name,
                     triggers=[name], origin=origin)

    def test_seed_records_never_promote_or_retire(self):
        for i in range(3):
            self.ledger.record(f"p{i}", ["x", "y"], "success", seed=True)
        for i in range(5):
            self.ledger.record(f"s{i}", ["seedling"], "negative_transfer", seed=True)
        skills = [self._skill("x"), self._skill("y"), self._skill("seedling")]
        rep = self.ledger.report()
        # top-level accounting includes seeds...
        self.assertEqual(rep["per_skill"]["seedling"]["runs"], 5)
        self.assertEqual(rep["per_skill"]["seedling"]["regressions"], 5)
        # ...but the evidence block does not
        self.assertEqual(rep["per_skill"]["seedling"]["evidence"]["runs"], 0)
        res = evaluate(skills, rep, [])
        self.assertEqual([a for a in res["actions"]
                          if a["action"] in ("promote_to_workflow", "retire_candidate",
                                             "demote_or_fix_contract")], [])
        self.assertIn("seedling", res["exploration_candidates"])
        self.assertIn("seed", res["thresholds"]["seed_policy"])

    def test_non_seed_regressions_override_cold_start(self):
        self.ledger.record("r1", ["c"], "negative_transfer")
        self.ledger.record("r2", ["c"], "failure", baseline_outcome="success")
        res = evaluate([self._skill("c")], self.ledger.report(), [])
        retire = [a for a in res["actions"] if a["action"] == "retire_candidate"]
        self.assertEqual(len(retire), 1)
        self.assertIn("override cold-start", retire[0]["reason"])
        self.assertEqual(retire[0]["evidence"]["runs"], 2)
        self.assertNotIn("c", res["exploration_candidates"])

    def test_three_non_seed_gains_promote_composition(self):
        for i in range(2):
            self.ledger.record(f"t{i}", ["x", "y"], "success")
        res = evaluate([self._skill("x"), self._skill("y")],
                       self.ledger.report(), [])
        self.assertEqual(res["actions"], [])
        self.ledger.record("t2", ["x", "y"], "success")
        res = evaluate([self._skill("x"), self._skill("y")],
                       self.ledger.report(), [])
        promote = [a for a in res["actions"] if a["action"] == "promote_to_workflow"]
        self.assertEqual(len(promote), 1)
        self.assertEqual(promote[0]["evidence"]["runs"], 3)

    def test_quarantine_graduation_ignores_seeds(self):
        gen = self._skill("gen", origin="self-generated")
        for i in range(4):
            self.ledger.record(f"s{i}", ["gen"], "success", seed=True)
        rep = self.ledger.report()
        q = quarantine_report([gen], rep["per_skill"])
        self.assertEqual(q["graduated"], [])
        self.assertEqual([x["skill"] for x in q["quarantined"]], ["gen"])
        r = select("gen", [gen], embedder=TfidfEmbedder(),
                   evidence_stats=rep["per_skill"], exploration_rate=0)
        self.assertEqual(r["composition"], [])
        self.assertIn("gen", [c["skill"] for c in r["quarantine_candidates"]])

        for i in range(3):
            self.ledger.record(f"r{i}", ["gen"], "success")
        rep2 = self.ledger.report()
        q2 = quarantine_report([gen], rep2["per_skill"])
        self.assertEqual([x["skill"] for x in q2["graduated"]], ["gen"])
        r2 = select("gen", [gen], embedder=TfidfEmbedder(),
                    evidence_stats=rep2["per_skill"], exploration_rate=0)
        self.assertEqual([c["skill"] for c in r2["composition"]], ["gen"])


class CliE2ETest(unittest.TestCase):
    TASK = "深度调研社交媒体痛点"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.skills_root = root / "skills"
        make_skill(self.skills_root, "deep-research",
                   "---\nname: deep-research\n"
                   "description: 深度调研与深度研究：中文任务、调研报告、多 agent 并行。\n"
                   "---\n# Deep research\n" + "深度调研正文内容。" * 40)
        make_skill(self.skills_root, "social-research",
                   "---\nname: social-research\n"
                   "description: 社交媒体调研：微博、抖音、知乎趋势与舆情痛点、社交平台调研。\n"
                   "---\n# Social research\n" + "社交媒体调研正文。" * 30)
        make_skill(self.skills_root, "tdd",
                   "---\nname: tdd\n"
                   "description: 测试驱动开发：先写测试再实现，修复 bug 验证，test first tdd。\n"
                   "---\n# TDD\n" + "测试驱动开发正文。" * 30)
        self.config = root / "config.json"
        self.ledger_path = root / "ledger.jsonl"
        self.config.write_text(json.dumps({
            "roots": [str(self.skills_root)],
            "ledger": str(self.ledger_path),
        }, ensure_ascii=False), encoding="utf-8")
        self._saved_env = {}
        for key in ("SKILLSECO_EMBEDDING_BASE_URL", "SKILLSECO_EMBEDDING_MODEL",
                    "SKILLSECO_EMBEDDING_API_KEY"):
            if key in os.environ:
                self._saved_env[key] = os.environ.pop(key)

    def tearDown(self):
        os.environ.update(self._saved_env)
        self.tmp.cleanup()

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["--config", str(self.config), *argv])
        return code, out.getvalue(), err.getvalue()

    def ledger_lines(self):
        if not self.ledger_path.exists():
            return []
        return [ln for ln in self.ledger_path.read_text(encoding="utf-8").splitlines() if ln]

    def test_version(self):
        out = io.StringIO()
        with redirect_stdout(out), self.assertRaises(SystemExit) as cm:
            main(["--version"])
        self.assertEqual(cm.exception.code, 0)
        from skillseco import __version__
        self.assertIn(f"skillseco {__version__}", out.getvalue())

    def test_scan_utf8_and_summary(self):
        code, out, err = self.run_cli("scan")
        self.assertEqual(code, 0, err)
        reg = json.loads(out)
        self.assertEqual(reg["summary"]["total"], 3)
        self.assertEqual(reg["encoding_errors"], [])
        self.assertTrue(reg["embedder"].startswith("tfidf"))
        by_name = {s["name"]: s for s in reg["skills"]}
        self.assertIn("深度调研", by_name["deep-research"]["trigger_description"])
        self.assertGreater(by_name["deep-research"]["activation_cost"],
                           by_name["deep-research"]["metadata_cost"])
        self.assertEqual(by_name["deep-research"]["activation_cost"],
                         by_name["deep-research"]["chars"])

    def test_roots_flag_repeatable(self):
        other = Path(self.tmp.name) / "more-skills"
        make_skill(other, "extra-skill", "---\nname: extra-skill\n"
                   "description: extra skill for testing root flags.\n---\nbody\n")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["--roots", str(self.skills_root), "--roots", str(other),
                         "--ledger", str(self.ledger_path), "scan"])
        self.assertEqual(code, 0, err.getvalue())
        names = {s["name"] for s in json.loads(out.getvalue())["skills"]}
        self.assertEqual(names, {"deep-research", "social-research", "tdd", "extra-skill"})
        # a path with spaces survives one --roots value
        spaced = Path(self.tmp.name) / "with space"
        make_skill(spaced, "space-skill", "---\nname: space-skill\n"
                   "description: space path skill.\n---\nbody\n")
        out2, err2 = io.StringIO(), io.StringIO()
        with redirect_stdout(out2), redirect_stderr(err2):
            code2 = main(["--roots", str(spaced), "--ledger", str(self.ledger_path), "scan"])
        self.assertEqual(code2, 0, err2.getvalue())
        self.assertEqual([s["name"] for s in json.loads(out2.getvalue())["skills"]],
                         ["space-skill"])

    def test_select_record_link_report_chain(self):
        code, out, err = self.run_cli("select", self.TASK, "--task-type", "research",
                                      "--seed", "7")
        self.assertEqual(code, 0, err)
        sel = json.loads(out)
        run_id = sel["run_id"]
        self.assertTrue(sel["selection_persisted"])
        self.assertEqual(len(run_id), 16)
        self.assertTrue(sel["composition"])
        names = [c["skill"] for c in sel["composition"]]
        self.assertTrue(set(names) <= {"deep-research", "social-research", "tdd"})
        self.assertTrue(set(names) & {"deep-research", "social-research"})
        self.assertEqual(sel["task_type"], "research")
        self.assertEqual(sel["credit_mode"], "none")
        self.assertGreater(sel["activation_chars"], sel["metadata_chars"])
        self.assertLessEqual(sel["activation_chars"], sel["budget_chars"])
        lines = self.ledger_lines()
        self.assertEqual(len(lines), 1)
        event = json.loads(lines[0])
        self.assertEqual(event["event_type"], "selection")
        self.assertEqual(event["recommended_composition"], names)

        code, out, err = self.run_cli("report")
        rep = json.loads(out)
        self.assertEqual((rep["runs"], rep["selection_events"]), (0, 1))

        # a traceable baseline: an earlier recorded evaluation of the same
        # task (a self-reported --baseline-outcome is rejected on linked runs)
        code, out, err = self.run_cli("select", self.TASK, "--task-type",
                                      "research", "--seed", "7")
        self.assertEqual(code, 0, err)
        baseline_run_id = json.loads(out)["run_id"]
        code, out, err = self.run_cli(
            "record", "--run-id", baseline_run_id, "--composition",
            ",".join(names), "--outcome", "partial")
        self.assertEqual(code, 0, err)

        code, out, err = self.run_cli(
            "record", "--run-id", run_id, "--composition", ",".join(names),
            "--outcome", "success", "--baseline-run-id", baseline_run_id,
            "--review-burden", "2", "--elapsed-min", "12", "--harness", "claude-code")
        self.assertEqual(code, 0, err)
        rec = json.loads(out)
        self.assertEqual(rec["task"], self.TASK)
        self.assertEqual(rec["task_type"], "research")
        self.assertEqual(rec["linkage"], "linked")
        self.assertEqual(rec["run_id"], run_id)
        self.assertTrue(rec["followed_recommendation"])
        self.assertEqual(rec["class"], "gain")
        self.assertEqual(rec["environment"]["harness"], "claude-code")

        code, out, err = self.run_cli("report")
        rep = json.loads(out)
        self.assertEqual(rep["runs"], 2)
        self.assertEqual(rep["selection_events"], 2)
        self.assertEqual(rep["linked_runs"], 2)
        self.assertEqual(rep["unlinked_runs"], 0)
        self.assertEqual(rep["gains"], 1)
        self.assertEqual(rep["baseline_linked_runs"], 1)
        self.assertEqual(rep["baseline_claimed_runs"], 0)
        self.assertAlmostEqual(rep["objective_vector"]["T_elapsed_min"]["total"], 12)

        # duplicate evaluation for the same run is rejected and does not append
        before = len(self.ledger_lines())
        code, out, err = self.run_cli(
            "record", "--run-id", run_id, "--composition", ",".join(names),
            "--outcome", "failure")
        self.assertEqual(code, 2)
        self.assertIn("already has an evaluation", err)
        self.assertEqual(len(self.ledger_lines()), before)

        # run_id's task must match the explicit task
        code, out, err = self.run_cli("select", self.TASK, "--seed", "7")
        sel2 = json.loads(out)
        code, out, err = self.run_cli(
            "record", "完全不同任务", "--run-id", sel2["run_id"],
            "--composition", ",".join(names), "--outcome", "success")
        self.assertEqual(code, 2)
        self.assertIn("task does not match", err)

        # baseline_run_id links to an earlier evaluation of the same task
        code, out, err = self.run_cli("select", self.TASK, "--seed", "7")
        sel3 = json.loads(out)
        code, out, err = self.run_cli(
            "record", "--run-id", sel3["run_id"], "--composition", ",".join(names),
            "--outcome", "failure", "--baseline-run-id", run_id)
        self.assertEqual(code, 0, err)
        rec3 = json.loads(out)
        self.assertEqual(rec3["baseline_source"], "linked_evaluation")
        self.assertEqual(rec3["baseline_outcome"], "success")
        self.assertEqual(rec3["class"], "regression")
        code, out, err = self.run_cli("report")
        rep = json.loads(out)
        self.assertEqual(rep["runs"], 3)
        self.assertEqual(rep["baseline_linked_runs"], 2)
        self.assertEqual(rep["regressions"], 1)

        # linked success without baseline is neutral, not a measured gain
        code, out, err = self.run_cli("select", self.TASK, "--seed", "7")
        sel4 = json.loads(out)
        code, out, err = self.run_cli(
            "record", "--run-id", sel4["run_id"], "--composition", ",".join(names),
            "--outcome", "success")
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)["class"], "neutral")

    def test_ghost_skill_rejected_unless_allowed(self):
        before = len(self.ledger_lines())
        code, out, err = self.run_cli("record", "任务", "--composition",
                                      "deep-research,ghost-skill", "--outcome", "success")
        self.assertEqual(code, 2)
        self.assertIn("unknown skill(s)", err)
        self.assertIn("ghost-skill", err)
        self.assertEqual(len(self.ledger_lines()), before)
        code, out, err = self.run_cli("record", "任务", "--composition",
                                      "deep-research,ghost-skill", "--outcome", "success",
                                      "--allow-unknown")
        self.assertEqual(code, 0, err)
        rec = json.loads(out)
        self.assertEqual(rec["linkage"], "legacy_unlinked")
        self.assertEqual(rec["composition"], ["deep-research", "ghost-skill"])
        self.assertEqual(len(self.ledger_lines()), before + 1)

    def test_no_record_option_and_bad_task_type(self):
        before = len(self.ledger_lines())
        code, out, err = self.run_cli("select", self.TASK, "--no-record", "--seed", "3")
        self.assertEqual(code, 0, err)
        sel = json.loads(out)
        self.assertIsNone(sel["run_id"])
        self.assertFalse(sel["selection_persisted"])
        self.assertEqual(len(self.ledger_lines()), before)

        code, out, err = self.run_cli("select", self.TASK, "--task-type", "bogus")
        self.assertEqual(code, 2)
        self.assertIn("task_type must be one of", err)
        self.assertEqual(len(self.ledger_lines()), before)

        code, out, err = self.run_cli("record", "t", "--composition", "tdd",
                                      "--outcome", "success", "--task-type", "bogus")
        self.assertEqual(code, 2)
        self.assertIn("task_type must be one of", err)

    def test_embedding_error_is_reported_without_traceback(self):
        with mock.patch("skillseco.cli.select",
                        side_effect=EmbeddingError("embedding request failed: HTTP 429")):
            code, out, err = self.run_cli("select", self.TASK, "--no-record")
        self.assertEqual(code, 2)
        self.assertIn("error: embedding request failed: HTTP 429", err)
        self.assertNotIn("Traceback", err)

    def test_breed_cli_enforces_eligibility(self):
        ledger = Ledger(self.ledger_path)
        for i in range(3):
            task = f'pair task {i}'
            base = ledger.record_selection(task, {}, host_model='test')['run_id']
            candidate = ledger.record_selection(task, {}, host_model='test')['run_id']
            ledger.record(task, ['deep-research'], 'failure', run_id=base, harness='test')
            ledger.record(task, ['deep-research','social-research'], 'success',
                          run_id=candidate, baseline_run_id=base, harness='test')
        for i in range(3):
            self.run_cli("record", f"seed task {i}",
                         "--composition", "deep-research,tdd",
                         "--outcome", "success", "--seed")

        code, out, err = self.run_cli("breed")
        self.assertEqual(code, 0, err)
        data = json.loads(out)
        self.assertEqual(data["min_gains"], 3)
        self.assertEqual([p["pair"] for p in data["eligible"]],
                         [["deep-research", "social-research"]])
        # pairs seen only in seed records have no non-seed evidence at all
        self.assertFalse(any(p["pair"] == ["deep-research", "tdd"]
                             for p in data["all_pairs"]))

        code, out, err = self.run_cli("breed", "--min-gains", "5")
        self.assertEqual(code, 0, err)
        data = json.loads(out)
        self.assertEqual(data["eligible"], [])
        pair = next(p for p in data["all_pairs"]
                    if p["pair"] == ["deep-research", "social-research"])
        self.assertEqual(pair["gains"], 3)
        self.assertFalse(pair["eligible"])

        code, out, err = self.run_cli("breed", "--parents",
                                      "social-research,deep-research", "--name", "kid")
        self.assertEqual(code, 0, err)
        self.assertIn("name: kid", out)
        self.assertIn("parents: deep-research,social-research", out)

        code, out, err = self.run_cli("breed", "--parents",
                                      "deep-research,tdd", "--name", "kid")
        self.assertEqual(code, 2)
        self.assertIn("not eligible to breed", err)
        code, out, err = self.run_cli("breed", "--parents",
                                      "deep-research,social-research", "--min-gains", "5")
        self.assertEqual(code, 2)
        self.assertIn("need >=5 gains", err)
        code, out, err = self.run_cli("breed", "--parents",
                                      "deep-research,social-research,tdd")
        self.assertEqual(code, 2)
        self.assertIn("exactly two", err)
        code, out, err = self.run_cli("breed", "--parents",
                                      "deep-research,social-research", "--name", "bad name")
        self.assertEqual(code, 2)
        self.assertIn("--name", err)

    def test_network_ignores_selection_events_in_ledger(self):
        # Regression: `network` passed raw ledger entries including selection
        # events (no outcome) to complement_edges -> KeyError('outcome').
        code, out, err = self.run_cli("select", self.TASK, "--seed", "7")
        self.assertEqual(code, 0, err)
        self.assertEqual(len(self.ledger_lines()), 1)
        code, out, err = self.run_cli("network")
        self.assertEqual(code, 0, err)
        net = json.loads(out)
        self.assertEqual(net["summary"]["nodes"], 3)
        self.assertEqual(net["summary"]["ledger_entries"], 0)
        for n in net["nodes"]:
            self.assertEqual(n["ledger"]["runs"], 0)
        # with a linked evaluation the selection event still isn't counted
        run_id = json.loads(self.run_cli("select", self.TASK, "--seed", "7")[1])["run_id"]
        code, out, err = self.run_cli(
            "record", "--run-id", run_id, "--composition",
            "deep-research,social-research", "--outcome", "success")
        self.assertEqual(code, 0, err)
        code, out, err = self.run_cli("network")
        self.assertEqual(code, 0, err)
        net = json.loads(out)
        self.assertEqual(net["summary"]["ledger_entries"], 1)
        comp = [e for e in net["edges"] if e["type"] == "complement"]
        self.assertEqual(len(comp), 1)
        self.assertEqual(comp[0]["detail"]["runs"], 1)
        self.assertEqual(comp[0]["source"], "deep-research")
        self.assertEqual(comp[0]["target"], "social-research")

    def test_network_html_output_utf8_and_script_safe(self):
        evil_task = "任务</script><script>alert(1)</script>"
        code, out, err = self.run_cli("record", evil_task, "--composition",
                                      "deep-research,social-research", "--outcome", "success")
        self.assertEqual(code, 0, err)
        code, out, err = self.run_cli("network")
        self.assertEqual(code, 0, err)
        net = json.loads(out)
        self.assertEqual(net["summary"]["nodes"], 3)
        self.assertEqual(net["summary"]["edges_by_type"]["sequence"], 0)
        # no overlay -> no hardcoded sequence or family names
        self.assertNotIn("ljg", [n["family"] for n in net["nodes"]])

        page = Path(self.tmp.name) / "out" / "network.html"
        code, out, err = self.run_cli("network", "--format", "html", "--out",
                                      str(page))
        self.assertEqual(code, 0, err)
        summary = json.loads(out)
        self.assertEqual(Path(summary["written"]), page)
        raw = page.read_bytes()
        text = raw.decode("utf-8")  # strict: file really is UTF-8
        self.assertIn("任务", text)
        self.assertNotIn("<script>alert(1)", text)
        self.assertEqual(text.count("</script>"), 1)
        self.assertIn("\\u003c/script\\u003e", text)


if __name__ == "__main__":
    unittest.main()
