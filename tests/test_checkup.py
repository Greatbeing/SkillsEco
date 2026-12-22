"""Population checkup: scoring, unarmed-detector cap, read-only."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from skillseco.checkup import WEIGHTS, checkup, render_markdown
from skillseco.ledger import Ledger
from skillseco.registry import Skill


def mk(root, name, desc="does a thing", triggers=("thing",),
       role="build", family="core", source="frontmatter", chars=1000):
    p = Path(root) / f"{name}.md"
    p.write_text("x", encoding="utf-8")
    return Skill(name=name, path=str(p), description=desc,
                 trigger_description=desc, triggers=list(triggers),
                 role=role, family=family, description_source=source,
                 chars=chars)


class TestCheckup(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def ledger(self):
        return Ledger(self.root / "l.jsonl")

    def test_weights_sum_100_and_seven_dimensions(self):
        self.assertEqual(sum(WEIGHTS.values()), 100)
        out = checkup([mk(self.root, "a")], self.ledger())
        self.assertEqual(set(out["dimensions"]), set(WEIGHTS))
        self.assertTrue(0 <= out["overall_score"] <= 100)
        self.assertIn(out["grade"], "ABCD")

    def test_incomplete_contract_and_evidence_gap_are_issues(self):
        skills = [mk(self.root, "bare", desc="", triggers=()),
                  mk(self.root, "ok")]
        out = checkup(skills, self.ledger())
        titles = [i["title"] for i in out["issues"]]
        self.assertTrue(any("bare" in t and "契约" in t for t in titles))
        self.assertLess(out["dimensions"]["contract"]["score"], 100)
        # empty ledger: evidence dimension must score zero, not pass
        self.assertEqual(out["dimensions"]["evidence"]["score"], 0)
        self.assertTrue(out["top_actions"])

    def test_toxicity_capped_when_detector_unarmed(self):
        # No suspects but no baselines / thin runs: capped at 60,
        # verdict says unarmed instead of clean.
        skills = [mk(self.root, "a"), mk(self.root, "b")]
        ledger = self.ledger()
        ledger.record("t", ["a"], "success")
        out = checkup(skills, ledger)
        tox = out["dimensions"]["toxicity"]
        self.assertFalse(tox["metrics"]["detector_armed"])
        self.assertLessEqual(tox["score"], 60)
        self.assertIn("未武装", tox["verdict"])

    def test_checkup_is_read_only(self):
        skills = [mk(self.root, "a")]
        ledger = self.ledger()
        ledger.record("t", ["a"], "success")
        before = (self.root / "l.jsonl").read_bytes()
        checkup(skills, ledger)
        self.assertEqual((self.root / "l.jsonl").read_bytes(), before)
        self.assertEqual(skills[0].status, "active")

    def test_markdown_report_shape(self):
        out = checkup([mk(self.root, "a")], self.ledger())
        md = render_markdown(out, date="2026-12-22")
        self.assertIn("技能体检报告", md)
        self.assertIn("总分", md)
        self.assertIn("缺的 3 个动作", md)
        self.assertIn("问题清单", md)
        for dim in out["dimensions"].values():
            self.assertIn(dim["label"], md)


if __name__ == "__main__":
    unittest.main()
