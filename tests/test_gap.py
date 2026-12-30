"""Evidence-grounded gap discovery: broken refs, chains, usage and demand."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from skillseco.cli import main
from skillseco.gap import analyze_gaps, render_markdown
from skillseco.ledger import Ledger
from skillseco.registry import Skill


def make_skill(name, description="", trigger=None, status="active",
               parents=None, role="other"):
    return Skill(name=name, path=f"/x/{name}", description=description,
                 trigger_description=trigger if trigger is not None else description,
                 triggers=["t"], status=status, role=role,
                 parents=list(parents or []))


class GapTest(unittest.TestCase):
    def setUp(self):
        self.skills = [
            make_skill("mao-writing",
                       "不适用：官方时评（用 zhexuan-writing）、红线检查（用 red-lines）。"),
            make_skill("zhexuan-writing", "官方时评写作"),
            make_skill("old-boundary", "不适用：改用 retired-skill。"),
            make_skill("retired-skill", "停用的技能", status="stopped"),
            make_skill("think", "思考"),
            make_skill("child", "子代", parents=["lost-parent"]),
        ]

    def test_missing_and_inactive_references(self):
        result = analyze_gaps(self.skills)
        by_subject = {g["subject"]: g for g in result["gaps"]}
        self.assertIn("red-lines", by_subject)
        self.assertEqual(by_subject["red-lines"]["kind"], "missing_reference")
        self.assertEqual(by_subject["red-lines"]["severity"], "high")
        self.assertIn("mao-writing",
                      by_subject["red-lines"]["evidence"]["referenced_by"])
        self.assertEqual(by_subject["retired-skill"]["kind"], "inactive_reference")
        self.assertEqual(by_subject["retired-skill"]["severity"], "medium")
        self.assertNotIn("zhexuan-writing", by_subject)
        self.assertIn("approval_gate", result)
        self.assertEqual(result["summary"]["gaps"], len(result["gaps"]))

    def test_sequence_and_lineage_gaps(self):
        sequences = [
            {"chain": "思考", "from": "think", "to": "missing-step"},
            {"chain": "思考", "from": "missing-step", "to": "think"},
            {"chain": "写作", "from": "mao-writing", "to": "zhexuan-writing"},
            {"chain": "写作", "from": "think", "to": "retired-skill"},
        ]
        result = analyze_gaps(self.skills, sequences=sequences)
        by_key = {(g["kind"], g["subject"]): g for g in result["gaps"]}
        step = by_key[("missing_sequence_step", "missing-step")]
        self.assertEqual(step["severity"], "high")
        self.assertEqual(step["evidence"]["chains"], ["思考"])
        self.assertEqual(step["evidence"]["links"], 2)
        self.assertIn(("inactive_sequence_step", "retired-skill"), by_key)
        self.assertNotIn(("missing_sequence_step", "zhexuan-writing"), by_key)
        self.assertIn(("missing_lineage_parent", "lost-parent"), by_key)

    def test_usage_gaps_ignore_archived_and_active_matches(self):
        usage = {
            "used-a-lot": {"use_count": 12, "state": "active"},
            "retired-skill": {"use_count": 3, "state": "active"},
            "MAO-WRITING": {"use_count": 99, "state": "active"},
            "archived-one": {"use_count": 50, "state": "archived"},
            "rare-one": {"use_count": 1, "state": "active"},
        }
        result = analyze_gaps(self.skills, usage=usage, min_uses=2)
        by_subject = {g["subject"]: g for g in result["gaps"]}
        self.assertEqual(by_subject["used-a-lot"]["kind"], "used_skill_absent")
        self.assertEqual(by_subject["used-a-lot"]["severity"], "high")
        self.assertEqual(by_subject["retired-skill"]["kind"], "used_skill_inactive")
        self.assertEqual(by_subject["retired-skill"]["severity"], "medium")
        self.assertNotIn("MAO-WRITING", by_subject)
        self.assertNotIn("archived-one", by_subject)
        self.assertNotIn("rare-one", by_subject)

    def test_ledger_empty_selections_become_unmet_demand(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(Path(tmp) / "ledger.jsonl")
            ledger.record_selection("帮我处理某个没有技能覆盖的任务", {
                "composition": [],
                "nearest": [{"skill": "think", "score": 0.12}],
                "note": "no skill cleared the relevance threshold",
            })
            ledger.record_selection("帮我处理某个没有技能覆盖的任务", {
                "composition": [],
                "nearest": [{"skill": "think", "score": 0.11}],
                "note": "no skill cleared the relevance threshold",
            })
            ledger.record_selection("已有覆盖的任务", {
                "composition": [{"skill": "think", "role": "other", "score": 0.5}],
            })
            result = analyze_gaps(self.skills, ledger=ledger)
            demand = [g for g in result["gaps"] if g["kind"] == "unmet_demand"]
            self.assertEqual(len(demand), 1)
            self.assertEqual(demand[0]["evidence"]["empty_selections"], 2)
            self.assertEqual(demand[0]["severity"], "medium")
            self.assertEqual(demand[0]["evidence"]["nearest"][0]["skill"], "think")
            self.assertTrue(demand[0]["evidence"]["task_hash"])
            # read-only: no evaluations or extra events were written
            self.assertEqual(ledger.evaluations(), [])
            self.assertEqual(len(ledger.entries()), 3)

    def test_render_markdown_and_cli_json_md(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "skills"
            root.mkdir()
            (root / "alpha").mkdir()
            (root / "alpha" / "SKILL.md").write_text(
                "---\nname: alpha\ndescription: 不适用：用 missing-skill。\n---\n",
                encoding="utf-8")
            usage = Path(tmp) / "usage.json"
            usage.write_text(json.dumps({
                "used-missing": {"use_count": 5, "state": "active"}}),
                encoding="utf-8")
            config = Path(tmp) / "config.json"
            config.write_text(json.dumps({
                "roots": [str(root)],
                "ledger": str(Path(tmp) / "ledger.jsonl"),
            }), encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = main(["--config", str(config), "gap",
                             "--usage", str(usage)])
            self.assertEqual(code, 0, err.getvalue())
            payload = json.loads(out.getvalue())
            self.assertEqual(payload["schema"], "skillseco.gap/1")
            subjects = {g["subject"] for g in payload["gaps"]}
            self.assertIn("missing-skill", subjects)
            self.assertIn("used-missing", subjects)
            # markdown + --out
            report = Path(tmp) / "gap.md"
            out2, err2 = io.StringIO(), io.StringIO()
            with redirect_stdout(out2), redirect_stderr(err2):
                code = main(["--config", str(config), "gap", "--format", "md",
                             "--out", str(report)])
            self.assertEqual(code, 0, err2.getvalue())
            self.assertIn("written", json.loads(out2.getvalue()))
            text = report.read_text(encoding="utf-8")
            self.assertIn("# Skill gaps", text)
            self.assertIn("missing-skill", text)
            self.assertIn("approval", text.lower())
        md = render_markdown({"summary": {"active_skills": 0, "registry_skills": 0,
                                          "gaps": 0}, "gaps": [],
                              "approval_gate": "read-only"})
        self.assertIn("No evidence-backed gaps", md)



class GapCoverageTest(unittest.TestCase):
    """Coverage denominators: a zero-gap result must carry its evidence."""

    def test_coverage_denominators_and_verdict(self):
        skills = [
            make_skill("alpha", "不适用：改用 ghost-skill。"),
            make_skill("beta", "普通技能"),
            make_skill("child", "子代", parents=["alpha"]),
            make_skill("retired", "停用", status="stopped"),
        ]
        result = analyze_gaps(skills)
        cov = result["summary"]["coverage"]
        self.assertEqual(cov["reference"]["active_skills"], 3)
        self.assertEqual(cov["reference"]["with_boundary_zone"], 1)
        self.assertEqual(cov["reference"]["with_redirect_targets"], 1)
        self.assertEqual(cov["reference"]["coverage_pct"], 33)
        self.assertEqual(cov["lineage"]["with_declared_parents"], 1)
        self.assertFalse(cov["ledger"]["supplied"])
        self.assertFalse(cov["usage"]["supplied"])
        self.assertFalse(cov["sequences"]["supplied"])
        verdict = result["summary"]["verdict"]
        self.assertIn("33% reference coverage (1/3", verdict)
        self.assertIn("usage evidence not supplied", verdict)
        self.assertIn("no sequence links supplied", verdict)
        self.assertIn("ledger not supplied", verdict)

    def test_zero_gaps_verdict_marks_unknown_outside_coverage(self):
        skills = [make_skill("alpha", "普通技能"),
                  make_skill("beta", "另一个技能")]
        result = analyze_gaps(skills)
        self.assertEqual(result["summary"]["gaps"], 0)
        self.assertIn("unknown, not established",
                      result["summary"]["verdict"])
        md = render_markdown(result)
        self.assertIn("Coverage:", md)
        self.assertIn("within the coverage above", md)

    def test_empty_sequences_list_is_not_supplied(self):
        skills = [make_skill("alpha", "普通技能")]
        result = analyze_gaps(skills, sequences=[])
        self.assertFalse(result["summary"]["sequences_supplied"])
        self.assertEqual(
            result["summary"]["coverage"]["sequences"]["links"], 0)
        result = analyze_gaps(skills, sequences=[
            {"chain": "c", "from": "alpha", "to": "alpha"}])
        self.assertTrue(result["summary"]["sequences_supplied"])
        self.assertEqual(
            result["summary"]["coverage"]["sequences"]["links"], 1)

    def test_ledger_coverage_counts_selection_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(Path(tmp) / "ledger.jsonl")
            ledger.record_selection("task one", {"composition": []})
            ledger.record_selection("task two", {"composition": [{"skill": "alpha", "role": "other", "score": 0.5}]})
            skills = [make_skill("alpha", "普通技能")]
            result = analyze_gaps(skills, ledger=ledger)
        cov = result["summary"]["coverage"]["ledger"]
        self.assertTrue(cov["supplied"])
        self.assertEqual(cov["selection_events"], 2)
        self.assertEqual(cov["empty_selections"], 1)
        self.assertNotIn("ledger not supplied",
                         result["summary"]["verdict"])

if __name__ == "__main__":
    unittest.main()
