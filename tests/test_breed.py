"""Speciation tests: eligibility by evidence, lineage, subsumption."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from skillseco.breed import eligible_pairs, pair_evidence, render_scaffold
from skillseco.registry import Skill
from skillseco.selector import select, TfidfEmbedder


def entry(comp, cls="gain", seed=False):
    return {"composition": comp, "class": cls, "seed": seed}



def paired(comp, count):
    out = []
    for i in range(count):
        task = comp[0] + str(i)
        common = dict(event_type='evaluation', task=task, host_model='test', environment={'harness':'local'})
        out.append(dict(common, run_id=task, composition=['control'], outcome='failure'))
        out.append(dict(common, run_id=task+'b', composition=comp, outcome='success',
                        baseline_run_id=task, baseline_source='linked_evaluation', baseline_outcome='failure'))
    return out


class BreedTests(unittest.TestCase):
    def test_eligibility_needs_repeated_gains_no_regression(self):
        entries = (paired(['a','b'], 3) + paired(['c','d'], 2)
                   + paired(['e','f'], 4) + [entry(['e','f'], 'regression')])
        pairs = {tuple(p["pair"]) for p in eligible_pairs(entries)}
        assert pairs == {("a", "b")}


    def test_seed_entries_do_not_count_as_heredity(self):
        entries = [entry(["a", "b"], seed=True)] * 5
        assert eligible_pairs(entries) == []
        assert pair_evidence(entries) == []

    def test_eligible_flag_respects_min_gains(self):
        entries = paired(['a','b'], 3)
        self.assertTrue(pair_evidence(entries, 3)[0]["eligible"])
        self.assertFalse(pair_evidence(entries, 5)[0]["eligible"])
        self.assertEqual(len(eligible_pairs(entries, 3)), 1)
        self.assertEqual(eligible_pairs(entries, 5), [])
        with self.assertRaises(ValueError):
            pair_evidence(entries, 0)

    def test_selection_events_ignored_and_legacy_class_inferred(self):
        entries = [
            {"event_type": "selection", "task": "t", "recommended_composition": ["a", "b"]},
            {"task": "legacy", "composition": ["a", "b"], "outcome": "success"},
            {"task": "legacy2", "composition": ["a", "b"], "outcome": "partial",
             "baseline_outcome": "failure"},
        ]
        pairs = pair_evidence(entries, 1)
        self.assertEqual(pairs, [{"pair": ["a", "b"], "runs": 2, "gains": 0,
                                  "regressions": 0, "eligible": False}])
        self.assertFalse(eligible_pairs([entry(['a','b'])] * 3))
        rows = paired(['a','b'], 3)
        rows[-1]['host_model'] = 'other'
        self.assertFalse(eligible_pairs(rows))


    def test_scaffold_carries_machine_readable_lineage(self):
        text = render_scaffold("kid", ["a", "b"],
                               {"gains": 8, "regressions": 0}, born="2026-12-19")
        assert "parents: a,b" in text
        assert "8 次共现 gain" in text


    def _skill(self, name, desc, role="other", parents=None):
        return Skill(name=name, path=f"/x/{name}/SKILL.md", description=desc,
                     trigger_description=desc, triggers=desc.split(),
                     role=role, parents=parents or [])


    def test_offspring_subsumes_parents_in_selection(self):
        skills = [
            self._skill("verified-repair",
                   "repair bug fix regression verify end to end 修复 验证",
                   role="verify", parents=["tdd", "fix_verification"]),
            self._skill("fix_verification",
                   "verify fix end to end repaired claim 验证 修复",
                   role="verify"),
            self._skill("tdd", "test first build feature red green refactor 开发",
                   role="build"),
        ]
        r = select("修复 bug 并验证 repair fix verify", skills,
                   exploration_rate=0, embedder=TfidfEmbedder())
        names = [c["skill"] for c in r["composition"]]
        assert "verified-repair" in names
        assert "fix_verification" not in names
        assert "fix_verification" in r["subsumed_parents"]


    def test_parents_keep_niche_when_offspring_absent(self):
        skills = [
            self._skill("verified-repair",
                   "repair bug fix regression verify end to end 修复 验证",
                   role="verify", parents=["tdd", "fix_verification"]),
            self._skill("tdd", "test first build feature red green refactor 开发",
                   role="build"),
        ]
        r = select("test first build feature red green refactor", skills,
                   exploration_rate=0, embedder=TfidfEmbedder())
        assert [c["skill"] for c in r["composition"]] == ["tdd"]
        assert r["subsumed_parents"] == []


if __name__ == "__main__":
    unittest.main()
