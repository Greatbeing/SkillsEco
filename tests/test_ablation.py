"""Experiment 001 arm-B ablation: use_fulfillment_memory=False must change
only the fulfillment-memory input (ledger credit + ledger-derived
under-sampling). Relevance gates, budget, lineage, and quarantine stay on.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from skillseco.registry import Skill
from skillseco.selector import select


class StubEmbedder:
    name = "stub"

    def __init__(self, scores):
        self.scores = scores

    def embed(self, texts):
        return list(texts)

    def embed_query(self, text):
        return text

    def cosine(self, query, text):
        for name, score in self.scores.items():
            if text == name or text.startswith(name + " "):
                return score
        return 0.0


def mk(name, desc, role="other", chars=0, origin="unknown"):
    return Skill(name, f"/x/{name}/SKILL.md", description=desc,
                 trigger_description=desc, triggers=desc.split(), role=role,
                 chars=chars, origin=origin)


class NoMemoryAblationTest(unittest.TestCase):
    def setUp(self):
        # alpha is slightly more relevant; beta carries strong credit.
        self.skills = [mk("alpha", "research task", role="research"),
                       mk("beta", "research task", role="research")]
        self.emb = StubEmbedder({"alpha": 0.50, "beta": 0.48})
        self.stats = {"beta": {"runs": 10, "real_runs": 10, "credit": 1.0}}

    def test_credit_applies_with_memory(self):
        r = select("research", self.skills, embedder=self.emb,
                   ledger_stats=self.stats, exploration_rate=0)
        self.assertEqual(r["credit_mode"], "contextual")
        self.assertTrue(r["fulfillment_memory"])
        self.assertEqual(r["composition"][0]["skill"], "beta")

    def test_no_memory_ignores_credit(self):
        r = select("research", self.skills, embedder=self.emb,
                   ledger_stats=self.stats, exploration_rate=0,
                   use_fulfillment_memory=False)
        self.assertEqual(r["credit_mode"], "none")
        self.assertFalse(r["fulfillment_memory"])
        self.assertEqual(r["composition"][0]["skill"], "alpha")
        self.assertEqual(r["composition"][0]["score"], 0.5)

    def test_no_memory_equals_no_ledger_stats(self):
        ablated = select("research", self.skills, embedder=self.emb,
                         ledger_stats=self.stats, exploration_rate=0,
                         use_fulfillment_memory=False)
        plain = select("research", self.skills, embedder=self.emb,
                       ledger_stats=None, exploration_rate=0)
        for key in ("composition", "complexity", "credit_mode",
                    "activation_chars", "quarantine_candidates"):
            self.assertEqual(ablated[key], plain[key], key)

    def test_quarantine_stays_on_without_memory(self):
        skills = [mk("curated", "research task", role="research"),
                  mk("generated", "research task", role="research",
                     origin="self-generated")]
        emb = StubEmbedder({"curated": 0.50, "generated": 0.95})
        r = select("research", skills, embedder=emb,
                   ledger_stats=self.stats, exploration_rate=0,
                   evidence_stats={}, use_fulfillment_memory=False)
        names = [c["skill"] for c in r["composition"]]
        self.assertEqual(names, ["curated"])
        self.assertEqual([c["skill"] for c in r["quarantine_candidates"]],
                         ["generated"])

    def test_budget_and_gates_unchanged_without_memory(self):
        skills = [mk("big", "research task", role="research", chars=1000)]
        emb = StubEmbedder({"big": 0.9})
        r = select("research", skills, embedder=emb,
                   ledger_stats={"big": {"runs": 5, "credit": 1.0}},
                   exploration_rate=0, budget_chars=999,
                   use_fulfillment_memory=False)
        self.assertEqual(r["composition"], [])
        self.assertIn("fits within the context budget", r["note"])


if __name__ == "__main__":
    unittest.main()
