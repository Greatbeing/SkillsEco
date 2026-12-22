"""Diagnostic 007 optimizations: coverage rerank, floor calibration, oversize fallback."""
import unittest

from skillseco.registry import Skill
from skillseco.selector import TfidfEmbedder, select


class StubEmbedder:
    name = "stub"

    def __init__(self, scores, floor=0.10):
        self.scores = scores
        self.relevance_floor = floor

    def embed(self, texts):
        return list(texts)

    def embed_query(self, text):
        return text

    def cosine(self, query, text):
        for name, score in self.scores.items():
            if text == name or text.startswith(name + " "):
                return score
        return 0.0


def mk(name, desc, body="", role="analyze", chars=None):
    return Skill(name=name, path=f"/{name}", description=desc,
                 trigger_description=desc, triggers=desc.split(),
                 role=role, chars=len(body) if chars is None else chars,
                 body=body)


class CoverageRerankTest(unittest.TestCase):
    # Synthetic case found by search: base combined ranks s1 first,
    # coverage rerank promotes s0 (more query terms covered).
    POP = [
        mk("s0", "beta", "alpha gamma"),
        mk("s1", "epsilon", "epsilon alpha"),
        mk("s2", "beta alpha", "delta alpha"),
    ]
    TASK = "beta zeta epsilon gamma alpha"

    def test_coverage_weight_changes_ranking(self):
        base = select(self.TASK, self.POP, embedder=TfidfEmbedder(),
                      exploration_rate=0, coverage_weight=0)
        self.assertEqual(base["composition"][0]["skill"], "s1")
        self.assertEqual(base["coverage_weight"], 0.0)

        reranked = select(self.TASK, self.POP, embedder=TfidfEmbedder(),
                          exploration_rate=0, coverage_weight=0.5)
        self.assertEqual(reranked["composition"][0]["skill"], "s0")
        self.assertEqual(reranked["coverage_weight"], 0.5)

    def test_default_reports_coverage_rerank(self):
        r = select(self.TASK, self.POP, embedder=TfidfEmbedder(),
                   exploration_rate=0)
        self.assertEqual(r["coverage_weight"], 0.1)
        self.assertFalse(r["allow_oversize_single"])


class FloorCalibrationTest(unittest.TestCase):
    def test_min_score_overrides_floor(self):
        skills = [mk("real", "research task", role="research")]
        emb = StubEmbedder({"real": 0.085}, floor=0.10)
        blocked = select("research", skills, embedder=emb, exploration_rate=0)
        self.assertEqual(blocked["composition"], [])
        allowed = select("research", skills, embedder=emb,
                         exploration_rate=0, min_score=0.08)
        self.assertEqual(allowed["composition"][0]["skill"], "real")

    def test_body_floor_scale_restores_old_threshold(self):
        # Two docs: metadata+body combined score sits between the old
        # floor (0.10 * 0.7 = 0.07) and the calibrated one (0.06).
        pop = [mk("alpha", "alpha", "alpha beta"),
               mk("beta", "unrelated words", "gamma delta"),
               mk("gamma", "other text", "epsilon zeta"),]
        default = select("alpha", pop, embedder=TfidfEmbedder(),
                         exploration_rate=0, coverage_weight=0)
        old = select("alpha", pop, embedder=TfidfEmbedder(),
                     exploration_rate=0, coverage_weight=0,
                     body_floor_scale=0.7)
        self.assertEqual(default["composition"][0]["skill"], "alpha")
        self.assertEqual(old["composition"][0]["skill"], "alpha")


class ExtendedConceptsTest(unittest.TestCase):
    def test_base_expansion_is_frozen(self):
        from skillseco import crosslingual
        base = crosslingual.expand_query("出了错，技能没被触发，帮我诊断")
        extended = crosslingual.expand_query(
            "出了错，技能没被触发，帮我诊断", extended=True)
        self.assertNotIn("wrong", base)
        self.assertNotIn("trigger", base)
        self.assertIn("wrong", extended)
        self.assertIn("trigger", extended)
        self.assertIn("diagnos", base)

    def test_extended_query_vector_differs(self):
        from skillseco.selector import TfidfEmbedder
        short = TfidfEmbedder(cross_lingual=True, extended_concepts=False)
        wide = TfidfEmbedder(cross_lingual=True, extended_concepts=True)
        short.embed(["dummy document"])
        wide.embed(["dummy document"])
        self.assertNotEqual(short.embed_query("建议稿先核实关键说法"),
                            wide.embed_query("建议稿先核实关键说法"))
        self.assertEqual(wide.extended_concepts, True)

    def test_select_reports_extended_concepts_and_heading_pool(self):
        r = select("alpha", [mk("alpha", "alpha")],
                   embedder=TfidfEmbedder(), exploration_rate=0,
                   extended_concepts=False)
        self.assertFalse(r["extended_concepts"])
        self.assertEqual(r["heading_top_k"], 250)


class BudgetAndRerankDefaultsTest(unittest.TestCase):
    def test_default_budget_is_32000(self):
        skills = [mk("big", "research task", role="research", chars=31000)]
        emb = StubEmbedder({"big": 0.9})
        r = select("research", skills, embedder=emb, exploration_rate=0)
        self.assertEqual(r["budget_chars"], 32000)  # Exp012: 40000 tuned default failed holdout
        self.assertEqual([c["skill"] for c in r["composition"]], ["big"])
        self.assertEqual(r["activation_chars"], 31000)

    def test_heading_raw_query_defaults_and_wrapper_flags(self):
        r = select("alpha", [mk("alpha", "alpha")],
                   embedder=TfidfEmbedder(), exploration_rate=0)
        self.assertFalse(r["heading_raw_query"])  # Exp012 opt-in
        self.assertEqual(r["heading_raw_max_features"], 6)
        self.assertFalse(r["strip_wrapper"])
        self.assertEqual(r["wrapper_strip_max_features"], 2)
        self.assertFalse(r["heading_normalize"])

    def test_stopword_only_heading_query_matches_literal_heading(self):
        from skillseco.crosslingual import (
            features, strip_prompt_wrapper)
        self.assertEqual(features("When not to"), ["when", "not", "to"])
        self.assertEqual(
            strip_prompt_wrapper("Help me with the following: When not to"),
            "When not to")


class HeadingRerankTest(unittest.TestCase):
    FILLER = " ".join(["process", "workflow", "details", "notes",
                       "guidelines", "example", "steps"] * 20)

    def _pop(self):
        return [
            mk("target-skill", "general helper",
               "# Quantum Banana Protocol\n\n" + self.FILLER
               + " quantum banana protocol"),
            mk("distractor-skill", "quantum banana protocol helper",
               "quantum banana protocol helper " + self.FILLER),
        ]

    def test_heading_match_promotes_target(self):
        pop = self._pop()
        base = select("quantum banana protocol", pop,
                      embedder=TfidfEmbedder(), exploration_rate=0,
                      heading_weight=0.0)
        self.assertEqual(base["composition"][0]["skill"], "distractor-skill")

        reranked = select("quantum banana protocol", pop,
                          embedder=TfidfEmbedder(), exploration_rate=0,
                          heading_weight=0.5, heading_min_score=0.3)
        self.assertEqual(reranked["composition"][0]["skill"], "target-skill")
        self.assertEqual(reranked["heading_weight"], 0.5)
        self.assertEqual(reranked["heading_min_score"], 0.3)

    def test_heading_min_score_gate_blocks_bonus(self):
        pop = self._pop()
        base = select("quantum banana protocol", pop,
                      embedder=TfidfEmbedder(), exploration_rate=0,
                      heading_weight=0.0)
        gated = select("quantum banana protocol", pop,
                       embedder=TfidfEmbedder(), exploration_rate=0,
                       heading_weight=0.5, heading_min_score=1.1)
        self.assertEqual(gated["composition"], base["composition"])


class OversizeFallbackTest(unittest.TestCase):
    def test_default_hard_cap_still_returns_empty(self):
        skills = [mk("big", "research task", role="research", chars=10)]
        emb = StubEmbedder({"big": 0.9})
        r = select("research", skills, embedder=emb, exploration_rate=0,
                   budget_chars=5)
        self.assertEqual(r["composition"], [])
        self.assertNotIn("over_budget", r)

    def test_allow_oversize_single_returns_flagged_skill(self):
        skills = [mk("big", "research task", role="research", chars=10)]
        emb = StubEmbedder({"big": 0.9})
        r = select("research", skills, embedder=emb, exploration_rate=0,
                   budget_chars=5, allow_oversize_single=True)
        self.assertEqual([c["skill"] for c in r["composition"]], ["big"])
        self.assertTrue(r["over_budget"])
        self.assertIn("exceeds the context budget", r["note"])
        self.assertEqual(r["activation_chars"], 10)


if __name__ == "__main__":
    unittest.main()
