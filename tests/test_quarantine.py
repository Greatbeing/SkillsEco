import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from skillseco.policy import evaluate
from skillseco.quarantine import graduated, quarantine_report, quarantined
from skillseco.registry import Skill, scan
from skillseco.selector import TfidfEmbedder, select


def skill(name, desc, origin="unknown", role="other"):
    return Skill(name=name, path=f"/tmp/{name}", description=desc,
                 trigger_description=desc, triggers=desc.split(),
                 role=role, origin=origin)


CURATED = skill("fix-verification",
                "修复 bug 后复跑验证确认修复有效 regression verify fix",
                origin="curated", role="verify")
# A generator's perfect contract: widest possible trigger description
# claiming the curated skill's whole niche plus everything around it.
FLOOD = skill("gen-fix-everything",
              "修复 bug 后复跑验证确认修复有效 regression verify fix "
              "修复一切问题 调试 代码 部署 优化 重构 测试 审查 写作 调研",
              origin="self-generated", role="verify")
TASK = "修复 bug 后复跑验证确认修复有效"


class QuarantineTest(unittest.TestCase):
    def test_self_generated_without_evidence_is_quarantined(self):
        self.assertTrue(quarantined(FLOOD))
        self.assertTrue(quarantined(FLOOD, {}))
        self.assertFalse(quarantined(CURATED))

    def test_unknown_origin_not_quarantined(self):
        legacy = skill("legacy", "修复 bug 验证", origin="unknown")
        self.assertFalse(quarantined(legacy))

    def test_quarantined_never_primary_or_strong(self):
        for seed in range(20):
            r = select(TASK, [CURATED, FLOOD], embedder=TfidfEmbedder(),
                       exploration_rate=0.0, seed=seed)
            names = [c["skill"] for c in r["composition"]]
            self.assertIn("fix-verification", names)
            self.assertNotIn("gen-fix-everything", names)
            self.assertIn("gen-fix-everything",
                          [c["skill"] for c in r["quarantine_candidates"]])

    def test_quarantined_joins_only_as_exploration_trial(self):
        r = select(TASK, [CURATED, FLOOD], embedder=TfidfEmbedder(),
                   exploration_rate=1.0, seed=1)
        trials = [c for c in r["composition"] if c["skill"] == FLOOD.name]
        if trials:  # exploration gate may or may not pick it
            self.assertTrue(trials[0]["exploration"])
            self.assertTrue(trials[0]["quarantine_trial"])

    def test_graduation_bar(self):
        good = {FLOOD.name: {"runs": 3, "success": 3, "success_rate": 1.0,
                             "regressions": 0}}
        self.assertTrue(graduated(FLOOD, good))
        self.assertFalse(quarantined(FLOOD, good))
        lucky = {FLOOD.name: {"runs": 1, "success": 1, "success_rate": 1.0,
                              "regressions": 0}}
        self.assertFalse(graduated(FLOOD, lucky))  # one lucky run != trust
        scarred = {FLOOD.name: {"runs": 5, "success": 4, "success_rate": 0.8,
                                "regressions": 1}}
        self.assertFalse(graduated(FLOOD, scarred))

    def test_graduated_skill_selectable_as_primary(self):
        good = {FLOOD.name: {"runs": 4, "success": 4, "success_rate": 1.0,
                             "regressions": 0}}
        r = select(TASK, [FLOOD], embedder=TfidfEmbedder(),
                   exploration_rate=0.0, evidence_stats=good)
        self.assertEqual([c["skill"] for c in r["composition"]], [FLOOD.name])

    def test_only_quarantined_relevant_selects_nothing(self):
        r = select(TASK, [FLOOD], embedder=TfidfEmbedder(),
                   exploration_rate=0.0)
        self.assertEqual(r["composition"], [])
        self.assertEqual(r["quarantine_candidates"][0]["skill"], FLOOD.name)

    def test_registry_parses_origin_and_counts_it(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td) / "gen-one"
            d.mkdir()
            (d / "SKILL.md").write_text(
                "---\nname: gen-one\norigin: self-generated\n"
                "description: 修复 bug 验证 fix verify\n---\nbody\n", encoding="utf-8")
            reg = scan([td])
            self.assertEqual(reg["skills"][0].origin, "self-generated")
            self.assertEqual(reg["summary"]["origins"], {"self-generated": 1})

    def test_policy_reports_quarantine_queue(self):
        out = evaluate([CURATED, FLOOD], {"per_skill": {}, "per_composition": []})
        self.assertEqual([q["skill"] for q in out["quarantine"]["quarantined"]],
                         [FLOOD.name])
        rep = quarantine_report([CURATED, FLOOD], {})
        self.assertEqual(rep["bar"]["min_runs"], 3)


if __name__ == "__main__":
    unittest.main()
