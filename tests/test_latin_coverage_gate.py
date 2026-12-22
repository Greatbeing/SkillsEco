"""Exp014: Latin coverage gate — English off-topic queries that clear
the relevance floor on generic vocabulary overlap are refused; Chinese
tasks are exempt; gate can be disabled with latin_min_coverage=0."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from skillseco.registry import Skill
from skillseco.selector import TfidfEmbedder, select


def mk(name, desc, body=""):
    s = Skill(name, f"/x/{name}/SKILL.md", description=desc,
              trigger_description=desc, triggers=desc.split())
    s.body = body
    return s


POP = [
    mk("book-reader", "read and summarize books deeply",
       "This skill helps you read a book. Book analysis, book notes, "
       "chapter by chapter reading of any book you name."),
    mk("bug-fixer", "diagnose and fix software bugs",
       "Reproduce the bug, isolate the failing module, fix the code, "
       "run the regression tests for the bug fix."),
    mk("paper-reader", "explain academic papers",
       "Explain a research paper: problem, method, experiments, limits."),
] + [mk(f"filler-{i}", f"specialized domain number {i} workflow",
        f"Domain {i} procedures, checklists and templates for area {i}.")
     for i in range(20)]


class LatinCoverageGateTest(unittest.TestCase):
    def run_select(self, task, **kw):
        return select(task, POP, embedder=TfidfEmbedder(cross_lingual=True),
                      cross_lingual=True, seed=1, **kw)

    def test_off_topic_english_refused_by_gate(self):
        r = self.run_select("Book a flight to Tokyo next Friday morning")
        self.assertEqual(r["composition"], [])
        self.assertIn("coverage gate", r.get("note", ""))

    def test_gate_can_be_disabled(self):
        r = self.run_select("Book a flight to Tokyo next Friday morning",
                            latin_min_coverage=0.0)
        self.assertNotIn("coverage gate", r.get("note", ""))

    def test_on_topic_english_still_selected(self):
        r = self.run_select(
            "Diagnose and fix this software bug in the failing module, "
            "then run the regression tests")
        self.assertTrue(r["composition"])
        self.assertEqual(r["composition"][0]["skill"], "bug-fixer")

    def test_chinese_task_exempt_from_gate(self):
        r = self.run_select("帮我把这篇学术论文讲清楚，问题方法实验和边界")
        self.assertNotIn("coverage gate", r.get("note", ""))


if __name__ == "__main__":
    unittest.main()
