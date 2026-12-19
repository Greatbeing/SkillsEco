"""Selector v0.2 tests: real activation-cost budgeting, transitive lineage
subsumption, task_type validation, and seed-only evidence in exploration."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from skillseco.ledger import Ledger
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


def mk(name, desc, role="other", chars=0, parents=None, origin="unknown"):
    return Skill(name, f"/x/{name}/SKILL.md", description=desc,
                 trigger_description=desc, triggers=desc.split(), role=role,
                 chars=chars, parents=parents or [], origin=origin)


class SelectorCostTest(unittest.TestCase):
    def test_metadata_and_activation_cost_are_separate(self):
        emb = StubEmbedder({"big": 0.9})
        skills = [mk("big", "research topics", role="research", chars=1000)]
        blocked = select("task", skills, embedder=emb, exploration_rate=0,
                         budget_chars=999)
        self.assertEqual(blocked["composition"], [])
        self.assertEqual(blocked["activation_chars"], 0)
        self.assertIn("fits within the context budget", blocked["note"])

        fits = select("task", skills, embedder=emb, exploration_rate=0,
                      budget_chars=1000)
        self.assertEqual([c["skill"] for c in fits["composition"]], ["big"])
        self.assertEqual(fits["activation_chars"], 1000)
        self.assertEqual(fits["metadata_chars"], len("research topics") + len("big"))

        # synthetic Skill without chars falls back to metadata cost
        fallback = mk("small", "research topics", role="research")
        self.assertEqual(fallback.chars, 0)
        self.assertEqual(fallback.activation_cost, fallback.metadata_cost)

    def test_budget_uses_full_body_cost_not_metadata(self):
        # 600 + 600 body chars; metadata would fit easily, real activation does not.
        emb = StubEmbedder({"one": 0.95, "two": 0.9})
        skills = [mk("one", "research task", role="research", chars=600),
                  mk("two", "review task", role="verify", chars=600)]
        r = select("task", skills, embedder=emb, exploration_rate=0,
                   budget_chars=700)
        self.assertEqual([c["skill"] for c in r["composition"]], ["one"])
        self.assertLessEqual(r["activation_chars"], 700)
        self.assertGreater(r["metadata_chars"], 0)


class TransitiveSubsumptionTest(unittest.TestCase):
    def test_offspring_subsumes_parent_and_grandparent(self):
        emb = StubEmbedder({"child": 0.9, "parent": 0.8, "grandparent": 0.7})
        skills = [
            mk("child", "repair verify fix", role="verify", parents=["parent"]),
            mk("parent", "repair verify", role="gate", parents=["grandparent"]),
            mk("grandparent", "repair", role="analyze"),
        ]
        r = select("repair verify fix", skills, embedder=emb, exploration_rate=0)
        self.assertEqual([c["skill"] for c in r["composition"]], ["child"])
        self.assertEqual(r["subsumed_parents"], ["grandparent", "parent"])

    def test_parent_keeps_niche_when_offspring_is_absent(self):
        emb = StubEmbedder({"child": 0.0, "parent": 0.8, "grandparent": 0.7})
        skills = [
            mk("child", "repair verify fix", role="verify", parents=["parent"]),
            mk("parent", "repair verify", role="gate", parents=["grandparent"]),
            mk("grandparent", "repair", role="analyze"),
        ]
        r = select("repair", skills, embedder=emb, exploration_rate=0)
        names = [c["skill"] for c in r["composition"]]
        self.assertNotIn("child", names)
        self.assertIn("parent", names)
        self.assertNotIn("grandparent", names)  # parent subsumes its own parent
        self.assertEqual(r["subsumed_parents"], ["grandparent"])

    def test_lineage_cycle_does_not_hang(self):
        emb = StubEmbedder({"a": 0.9, "b": 0.8})
        skills = [mk("a", "repair verify", role="verify", parents=["b"]),
                  mk("b", "repair verify", role="gate", parents=["a"])]
        r = select("repair verify", skills, embedder=emb, exploration_rate=0)
        self.assertEqual(sorted(c["skill"] for c in r["composition"]), ["a", "b"])
        self.assertEqual(r["subsumed_parents"], [])


class DenseCalibrationTest(unittest.TestCase):
    def test_centered_dense_scores_and_floor(self):
        class DenseStub:
            name = "dense-centered-stub"
            center_embeddings = True
            relevance_floor = 0.20
            VECTORS = {"main": [1.0, 0.0], "side": [0.8, 0.6]}

            def embed(self, texts):
                return [list(self.VECTORS[t.split()[0]]) for t in texts]

            def embed_query(self, text):
                return [1.0, 0.0]

            @staticmethod
            def cosine(a, b):
                import math
                dot = sum(x * y for x, y in zip(a, b))
                na = math.sqrt(sum(x * x for x in a)) or 1.0
                nb = math.sqrt(sum(y * y for y in b)) or 1.0
                return dot / (na * nb)

        skills = [mk("main", "research task", role="frame"),
                  mk("side", "review task", role="verify")]
        r = select("task", skills, embedder=DenseStub(), exploration_rate=0)
        # Raw cosine would be 1.0 and 0.8 -> a spurious composition.
        # Centering removes the shared baseline: side becomes negative.
        self.assertEqual(r["complexity"], "simple")
        self.assertEqual([c["skill"] for c in r["composition"]], ["main"])
        self.assertEqual(r["score_calibration"], "centered-cosine")

    def test_secondary_members_must_clear_relevance_floor(self):
        class Stub:
            name = "floor-stub"
            SCORES = {"main": 0.30, "near": 0.18}

            def embed(self, texts):
                return list(texts)

            def embed_query(self, text):
                return text

            @staticmethod
            def cosine(query, text):
                for name, score in Stub.SCORES.items():
                    if text.startswith(name + " "):
                        return score
                return 0.0

        skills = [mk("main", "research", role="frame"),
                  mk("near", "review", role="verify")]
        r = select("task", skills, embedder=Stub(), threshold=0.20,
                   exploration_rate=0)
        self.assertEqual([c["skill"] for c in r["composition"]], ["main"])

    def test_budget_trimming_demotes_complexity(self):
        emb = StubEmbedder({"one": 0.9, "two": 0.8})
        skills = [mk("one", "research task", role="frame", chars=600),
                  mk("two", "review task", role="verify", chars=600)]
        r = select("task", skills, embedder=emb, exploration_rate=0,
                   budget_chars=700)
        self.assertEqual([c["skill"] for c in r["composition"]], ["one"])
        self.assertEqual(r["complexity"], "simple")


class TaskTypeValidationTest(unittest.TestCase):
    def test_unknown_task_type_rejected(self):
        with self.assertRaisesRegex(ValueError, "task_type must be one of"):
            select("task", [], embedder=StubEmbedder({}), task_type="bogus")
        # None is fine
        r = select("task", [], embedder=StubEmbedder({}))
        self.assertEqual(r["composition"], [])


class SeedUnderSamplingTest(unittest.TestCase):
    def test_seed_runs_do_not_remove_under_sampled_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(Path(tmp) / "ledger.jsonl")
            for i in range(5):
                ledger.record(f"s{i}", ["near"], "success", seed=True)
            emb = StubEmbedder({"main": 1.0, "near": 0.45})
            skills = [mk("main", "research", role="research"),
                      mk("near", "research review", role="verify")]
            stats = ledger.contextual_credit()
            rep = ledger.report()
            self.assertEqual(stats["near"]["runs"], 5)
            self.assertEqual(stats["near"]["real_runs"], 0)
            r = select("research", skills, embedder=emb, ledger_stats=stats,
                       evidence_stats=rep["per_skill"], exploration_rate=1.0,
                       seed=7)
            explorers = [c for c in r["composition"] if c["exploration"]]
            self.assertEqual([c["skill"] for c in explorers], ["near"])

            for i in range(3):
                ledger.record(f"r{i}", ["near"], "success")
            stats2 = ledger.contextual_credit()
            rep2 = ledger.report()
            self.assertEqual(stats2["near"]["real_runs"], 3)
            r2 = select("research", skills, embedder=emb, ledger_stats=stats2,
                        evidence_stats=rep2["per_skill"], exploration_rate=1.0,
                        seed=7)
            self.assertEqual([c for c in r2["composition"] if c["exploration"]], [])
            self.assertEqual([c["skill"] for c in r2["composition"]], ["main"])


if __name__ == "__main__":
    unittest.main()
