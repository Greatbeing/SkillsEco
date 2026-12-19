import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from skillseco.selector import select


class FixedEmbedder:
    name = "fixed-test-embedder"

    def embed(self, texts):
        return [0.9 for _ in texts]

    def embed_query(self, text):
        return 0.9

    @staticmethod
    def cosine(query, vector):
        return 0.9


def skill(name, cost, role="other"):
    return SimpleNamespace(
        name=name,
        status="active",
        trigger_description=f"supports {name}",
        triggers=[name],
        role=role,
        activation_cost=cost,
    )


class SelectorBudgetTests(unittest.TestCase):
    def test_exploration_cannot_exceed_budget(self):
        skills = [skill("research", 4, "research"),
                  skill("verify", 4, "verify"),
                  skill("build", 4, "build")]
        result = select("complex task", skills, embedder=FixedEmbedder(),
                        budget_chars=5, exploration_rate=1.0, seed=7)
        self.assertLessEqual(result["activation_chars"], 5)
        self.assertLessEqual(result["activation_chars"], result["budget_chars"])
        self.assertEqual(len(result["composition"]), 1)

    def test_returns_empty_when_no_relevant_skill_fits(self):
        result = select("complex task", [skill("large", 10)],
                        embedder=FixedEmbedder(), budget_chars=5,
                        exploration_rate=0, seed=1)
        self.assertEqual(result["composition"], [])
        self.assertEqual(result["activation_chars"], 0)
        self.assertIn("no relevant skill fits", result["note"])

    def test_negative_budget_rejected(self):
        with self.assertRaisesRegex(ValueError, "non-negative"):
            select("task", [], embedder=FixedEmbedder(), budget_chars=-1)

    def test_invalid_exploration_rate_rejected(self):
        with self.assertRaisesRegex(ValueError, "between 0 and 1"):
            select("task", [], embedder=FixedEmbedder(), exploration_rate=1.1)


if __name__ == "__main__":
    unittest.main()
