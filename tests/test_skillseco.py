import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from skillseco.cli import load_config, resolve_settings
from skillseco.ledger import Ledger, classify
from skillseco.policy import evaluate
from skillseco.registry import Skill, nearest_niche_pairs, niche_overlaps, scan
from skillseco.selector import TfidfEmbedder, select


def make_skill(root, name, text):
    d = Path(root) / name
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(text, encoding="utf-8")
    return d


class RegistryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = self.tmp.name
        make_skill(root, "alpha", "---\nname: alpha\ndescription: >-\n  Deep research\n  on complex topics\n---\n# Alpha\n")
        make_skill(root, "beta", "# Beta\n\nReviews code changes carefully and thoroughly for defects.\n")
        make_skill(root, "alpha-copy", "---\nname: alpha\ndescription: duplicate\n---\n# dup\n")
        make_skill(root, "old-quant", "---\nname: old-quant\ndescription: backtest strategy\n---\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_scan_parses_folded_derived_duplicate_stopped(self):
        reg = scan([self.tmp.name], stopped={"old-quant"})
        by_name = {s.name: s for s in reg["skills"]}
        self.assertEqual(by_name["alpha"].description, "Deep research on complex topics")
        self.assertEqual(by_name["alpha"].description_source, "frontmatter")
        self.assertEqual(by_name["beta"].description_source, "derived")
        self.assertEqual(by_name["old-quant"].status, "stopped")
        self.assertEqual(len(reg["duplicates"]), 1)
        self.assertEqual(reg["summary"]["total"], 3)

    def test_overlay_repairs_contract(self):
        overlay = {"beta": {"trigger_description": "Code review 代码审查",
                            "triggers": ["code review", "代码审查"], "role": "verify"}}
        reg = scan([self.tmp.name], overlay=overlay)
        beta = next(s for s in reg["skills"] if s.name == "beta")
        self.assertEqual(beta.description_source, "overlay")
        self.assertTrue(beta.contract_complete)
        self.assertEqual(beta.role, "verify")

    def test_overlay_append_and_meta_status(self):
        overlay = {"alpha": {"trigger_description_append": "深度调研 论文解读",
                             "triggers": ["论文"]},
                   "beta": {"status": "meta"}}
        reg = scan([self.tmp.name], overlay=overlay)
        by_name = {s.name: s for s in reg["skills"]}
        self.assertIn("Deep research", by_name["alpha"].trigger_description)
        self.assertIn("论文解读", by_name["alpha"].trigger_description)
        self.assertEqual(by_name["alpha"].description_source, "overlay_append")
        self.assertIn("论文", by_name["alpha"].triggers)
        self.assertEqual(by_name["beta"].status, "meta")
        self.assertEqual(reg["summary"]["meta"], 1)

    def test_niche_overlap_detection(self):
        skills = [Skill("a", "x", trigger_description="deep research report synthesis"),
                  Skill("b", "y", trigger_description="deep research report synthesis"),
                  Skill("c", "z", trigger_description="compose music for video")]
        overlaps = niche_overlaps(skills, TfidfEmbedder(), threshold=0.5)
        self.assertEqual([(o["a"], o["b"]) for o in overlaps], [("a", "b")])

    def test_writing_layer_roles_inferred(self):
        # 2026-12-18: 17 style engines + cangjie all landed in "other",
        # so decompose-then-write could not compose analyze+write.
        # v0.2: generic name heuristics handle style engines; a library
        # specific role (cangjie -> analyze) is declared in the overlay.
        with tempfile.TemporaryDirectory() as tmp:
            make_skill(tmp, "luxun-writing",
                       "---\nname: luxun-writing\ndescription: 杂文写作\n---\n")
            make_skill(tmp, "cangjie",
                       "---\nname: cangjie\ndescription: 风格蒸馏拆作者\n---\n")
            make_skill(tmp, "ljg-writes",
                       "---\nname: ljg-writes\ndescription: 写作引擎\n---\n")
            by_name = {s.name: s for s in scan([tmp])["skills"]}
            self.assertEqual(by_name["luxun-writing"].role, "write")
            self.assertEqual(by_name["ljg-writes"].role, "write")
            self.assertEqual(by_name["cangjie"].role, "other")  # no personal hardcode
            overlay = {"cangjie": {"role": "analyze"}}
            by_name = {s.name: s for s in scan([tmp], overlay=overlay)["skills"]}
            self.assertEqual(by_name["cangjie"].role, "analyze")
            self.assertEqual(by_name["cangjie"].family, "core")
            self.assertEqual(by_name["luxun-writing"].family, "writing-engines")

    def test_template_boilerplate_not_niche_overlap(self):
        # Same writing-engine template, different niches: similarity must
        # measure the niche, not the scaffolding (luxun x zhangailing was
        # 0.56 before stripping, 0.39 after, threshold 0.45).
        template = ("核心是 10 个原子操作 + 组合规则 + 风格指纹。 三个用法："
                    "①写作 ②改写诊断缺了哪几个原子 ③拆解一篇文章用了哪些手法 "
                    "不适用：官方时评（用 zhexuan-writing）、人物特稿（用 feature-writing）。")
        skills = [Skill("luxun-writing", "x", role="write",
                        trigger_description="鲁迅体：杂文与散文，社会现象批评短评。" + template),
                  Skill("zhangailing-writing", "y", role="write",
                        trigger_description="张爱玲体：都市散文与短篇小说，人情小品。" + template)]
        self.assertEqual(niche_overlaps(skills, TfidfEmbedder()), [])

    def test_nearest_pairs_reported_below_threshold(self):
        skills = [Skill("a", "x", trigger_description="deep research report"),
                  Skill("b", "y", trigger_description="research synthesis planning"),
                  Skill("c", "z", trigger_description="compose music for video",
                        status="stopped")]
        nearest = nearest_niche_pairs(skills, TfidfEmbedder(), top_n=1)
        self.assertEqual([(p["a"], p["b"]) for p in nearest], [("a", "b")])
        self.assertLess(nearest[0]["similarity"], 0.45)


class ConfigTest(unittest.TestCase):
    def test_config_persists_stopped_and_flags_only_add(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            cfg_path.write_text(json.dumps({
                "roots": ["/skills"], "overlay": "/overlay.json",
                "stopped": ["old-quant"], "ledger": "/ledger.jsonl"}))
            config = load_config(str(cfg_path))

            class Args:
                roots = overlay = stopped = ledger = None
            settings = resolve_settings(Args(), config)
            self.assertEqual(settings["stopped"], {"old-quant"})
            self.assertEqual(settings["roots"], ["/skills"])

            Args.stopped = "another-stopped"
            settings = resolve_settings(Args(), config)
            # a flag can stop more, never silently un-stop a configured skill
            self.assertEqual(settings["stopped"],
                             {"old-quant", "another-stopped"})

    def test_missing_config_is_empty(self):
        self.assertEqual(load_config("/nonexistent/skillseco-config.json"), {})


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ledger = Ledger(Path(self.tmp.name) / "ledger.jsonl")

    def tearDown(self):
        self.tmp.cleanup()

    def test_gain_regression_dual_report_and_credit(self):
        self.ledger.record("t1", ["a", "b"], "success", review_burden=2)
        self.ledger.record("t2", ["a"], "negative_transfer", review_burden=4)
        self.ledger.record("t3", ["a", "b"], "partial", baseline_outcome="failure")
        self.ledger.record("t4", ["b"], "failure", baseline_outcome="success")
        r = self.ledger.report()
        self.assertEqual((r["gains"], r["regressions"], r["net"]), (2, 2, 0))
        self.assertEqual(r["per_skill"]["a"]["runs"], 3)
        self.assertAlmostEqual(r["per_skill"]["a"]["credit"], 0.5 - 1.0 + 0.15)
        self.assertEqual(r["per_skill"]["a"]["avg_review_burden"], 3.0)

    def test_validation(self):
        with self.assertRaises(ValueError):
            self.ledger.record("t", ["a"], "great")
        with self.assertRaises(ValueError):
            self.ledger.record("t", ["a"], "success", review_burden=9)
        with self.assertRaises(ValueError):
            self.ledger.record("", ["a"], "success")

    def test_classify_without_baseline(self):
        self.assertEqual(classify({"outcome": "success"}), "gain")
        self.assertEqual(classify({"outcome": "negative_transfer"}), "regression")
        self.assertEqual(classify({"outcome": "partial"}), "neutral")


class FakeEmbedder:
    """Deterministic semantic stand-in: maps texts to fixed concept vectors."""
    name = "fake-semantic"
    CONCEPTS = {"research": 0, "code": 1, "music": 2, "review": 3}

    def embed(self, texts):
        return [self.embed_query(t) for t in texts]

    def embed_query(self, text):
        vec = [0.0] * 4
        for word, idx in self.CONCEPTS.items():
            if word in text.lower():
                vec[idx] = 1.0
        return vec

    @staticmethod
    def cosine(a, b):
        import math
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a)) or 1.0
        nb = math.sqrt(sum(y * y for y in b)) or 1.0
        return dot / (na * nb)


class SelectorTest(unittest.TestCase):
    def setUp(self):
        self.skills = [
            Skill("researcher", "x", trigger_description="research topics deeply",
                  triggers=["research"], role="research"),
            Skill("coder", "y", trigger_description="write code features",
                  triggers=["code"], role="build"),
            Skill("reviewer", "z", trigger_description="review code changes",
                  triggers=["review", "code"], role="verify"),
            Skill("musician", "w", trigger_description="compose music",
                  triggers=["music"], role="build"),
            Skill("stopped-one", "v", trigger_description="research code music review",
                  triggers=["research"], role="research", status="stopped"),
        ]
        self.emb = FakeEmbedder()

    def test_simple_task_single_skill(self):
        r = select("research this topic", self.skills, embedder=self.emb,
                   exploration_rate=0)
        self.assertEqual(r["complexity"], "simple")
        self.assertEqual([c["skill"] for c in r["composition"]], ["researcher"])

    def test_complex_task_composition_ordered_by_role(self):
        r = select("research then code then review", self.skills, embedder=self.emb,
                   exploration_rate=0)
        self.assertEqual(r["complexity"], "complex")
        names = [c["skill"] for c in r["composition"]]
        self.assertEqual(names, ["researcher", "coder", "reviewer"])

    def test_no_match_and_stopped_excluded(self):
        r = select("cook dinner tonight", self.skills, embedder=self.emb,
                   exploration_rate=0)
        self.assertEqual(r["composition"], [])
        r2 = select("research code music review", self.skills, embedder=self.emb,
                    exploration_rate=0)
        self.assertNotIn("stopped-one", [c["skill"] for c in r2["composition"]])

    def test_budget_drops_members(self):
        r = select("research code review", self.skills, embedder=self.emb,
                   exploration_rate=0, budget_chars=40)
        self.assertEqual(len(r["composition"]), 1)

    def test_exploration_deterministic_and_marked(self):
        # near is under-sampled, relevant enough to explore (0.45 >= gate
        # 0.4) but below the strong-member bar (0.5 * top); far is
        # irrelevant and never explored.
        class Stub:
            name = "stub"
            SCORES = {"main": 1.0, "near": 0.45, "far": 0.0}
            def embed(self, texts):
                return [self.embed_query(t) for t in texts]
            def embed_query(self, text):
                return text
            @staticmethod
            def cosine(query, text):
                for name, score in Stub.SCORES.items():
                    if text.startswith(name + " "):
                        return score
                return 0.0
        skills = [Skill("main", "x", trigger_description="research",
                        triggers=["research"], role="research"),
                  Skill("near", "y", trigger_description="research review",
                        triggers=["research"], role="verify"),
                  Skill("far", "z", trigger_description="music",
                        triggers=["music"], role="build")]
        r = select("research", skills, embedder=Stub(),
                   exploration_rate=1.0, seed=7)
        explorers = [c for c in r["composition"] if c["exploration"]]
        self.assertEqual([c["skill"] for c in explorers], ["near"])
        r_again = select("research", skills, embedder=Stub(),
                         exploration_rate=1.0, seed=7)
        self.assertEqual(r["composition"], r_again["composition"])

    def test_exploration_relevance_gate_blocks_noise(self):
        # 2026-12-18 ljg test: ungated exploration injected unrelated
        # skills into CI-fix/teaching tasks. No relevant under-sampled
        # skill -> no exploration member, however high the rate.
        for seed in range(20):
            r = select("research this topic", self.skills, embedder=self.emb,
                       exploration_rate=1.0, seed=seed)
            self.assertEqual(
                [c for c in r["composition"] if c["exploration"]], [])

    def test_degraded_floor_and_credit_cannot_create_relevance(self):
        # 2026-12-18: quant task spuriously selected gongwen-writing at
        # raw 0.097 under TF-IDF after population expansion. The degraded
        # floor (0.10) blocks it, and ledger credit cannot lift a raw
        # sub-floor score into selection — nor sink a relevant one.
        class Stub:
            name = "stub-degraded"
            relevance_floor = 0.10
            SCORES = {"noise": 0.097, "real": 0.144}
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
        noise = [Skill("noise", "x", trigger_description="公文",
                       triggers=["公文"], role="write")]
        stats = {"noise": {"runs": 5, "credit": 5.0}}
        r = select("量化选股", noise, embedder=Stub(), ledger_stats=stats,
                   exploration_rate=0)
        self.assertEqual(r["composition"], [])
        real = [Skill("real", "x", trigger_description="公文通知",
                      triggers=["公文"], role="write")]
        stats = {"real": {"runs": 1, "credit": -1.0}}
        r = select("写公文通知", real, embedder=Stub(), ledger_stats=stats,
                   exploration_rate=0)
        self.assertEqual([c["skill"] for c in r["composition"]], ["real"])

    def test_analyze_write_composition_one_voice(self):
        # cangjie (analyze) + best style engine (write); rival engines are
        # substitutes for one voice and must not pile into the composition.
        class Stub:
            name = "stub"
            SCORES = {"cangjie": 0.20, "wangzengqi-writing": 0.18,
                      "zhangailing-writing": 0.17, "lijuan-writing": 0.16}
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
        skills = [Skill("cangjie", "x", trigger_description="拆作者",
                        triggers=["拆作者"], role="analyze"),
                  Skill("wangzengqi-writing", "y", trigger_description="吃食散文",
                        triggers=["散文"], role="write"),
                  Skill("zhangailing-writing", "z", trigger_description="都市散文",
                        triggers=["散文"], role="write"),
                  Skill("lijuan-writing", "w", trigger_description="自然散文",
                        triggers=["散文"], role="write")]
        r = select("拆解文风再写散文", skills, embedder=Stub(),
                   exploration_rate=0)
        self.assertEqual(r["complexity"], "complex")
        self.assertEqual([c["skill"] for c in r["composition"]],
                         ["cangjie", "wangzengqi-writing"])

    def test_meta_skill_never_selected(self):
        skills = self.skills + [Skill(
            "sync-skills", "m", trigger_description="research code review music",
            triggers=["research"], role="gate", status="meta")]
        r = select("research code review music", skills, embedder=self.emb,
                   exploration_rate=1.0, seed=3)
        self.assertNotIn("sync-skills", [c["skill"] for c in r["composition"]])


class PolicyTest(unittest.TestCase):
    def _report(self, entries):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(Path(tmp) / "l.jsonl")
            for task, comp, outcome in entries:
                ledger.record(task, comp, outcome)
            return ledger.report()

    def test_promote_demote_retire_and_cold_start(self):
        entries = ([(f"p{i}", ["a", "b"], "success") for i in range(3)]
                   + [(f"d{i}", ["c"], "failure") for i in range(3)]
                   + [(f"r{i}", ["d"], "negative_transfer") for i in range(2)]
                   + [("x1", ["e"], "failure")])
        skills = [Skill(n, "x", trigger_description=n, triggers=[n])
                  for n in ("a", "b", "c", "d", "e", "f")]
        result = evaluate(skills, self._report(entries))
        actions = {(a["action"], a.get("skill")) for a in result["actions"]}
        self.assertIn(("promote_to_workflow", None), actions)
        self.assertIn(("demote_or_fix_contract", "c"), actions)
        self.assertIn(("retire_candidate", "d"), actions)
        # cold-start protection: e (1 run) and f (0 runs) are exploration, never retired
        self.assertIn("e", result["exploration_candidates"])
        self.assertIn("f", result["exploration_candidates"])
        self.assertNotIn(("retire_candidate", "e"), actions)


if __name__ == "__main__":
    unittest.main()


class ContextualCreditTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ledger = Ledger(Path(self.tmp.name) / "ledger.jsonl")

    def tearDown(self):
        self.tmp.cleanup()

    def test_context_shrinkage_and_unknown_discount(self):
        self.ledger.record("r", ["a"], "success", task_type="research")
        self.ledger.record("v", ["a"], "success", task_type="visual")
        self.ledger.record("u", ["a"], "success")  # unknown context
        same = self.ledger.contextual_credit("research")["a"]["credit"]
        # research full 1.0 + visual unrelated 0 + unknown 0.25
        self.assertAlmostEqual(same, 1.25)
        adj = self.ledger.contextual_credit("review")["a"]["credit"]
        # research adjacent to review 0.5 + visual unrelated 0 + unknown 0.25
        self.assertAlmostEqual(adj, 0.75)

    def test_seed_discount_and_expiry_on_regression(self):
        self.ledger.record("s", ["a"], "success", task_type="research", seed=True)
        self.assertAlmostEqual(
            self.ledger.contextual_credit("research")["a"]["credit"], 0.5)
        self.ledger.record("bad", ["b"], "negative_transfer", task_type="research")
        # first regression expires seed weight to tie-break level 0.1
        self.assertAlmostEqual(
            self.ledger.contextual_credit("research")["a"]["credit"], 0.1)
        r = self.ledger.report()
        self.assertEqual(r["evidence_progress"]["seed_runs"], 1)
        self.assertEqual(r["evidence_progress"]["seed_weight"], 0.1)
        self.assertTrue(r["evidence_progress"]["has_regression"])

    def test_objective_vector_fields(self):
        self.ledger.record("t", ["a"], "success", review_burden=2,
                           elapsed_min=30, context_chars=4000,
                           risk_note="stale memory activated",
                           task_type="build", host_model="m1")
        e = self.ledger.entries()[0]
        self.assertEqual((e["task_type"], e["host_model"], e["elapsed_min"]),
                         ("build", "m1", 30))
        ov = self.ledger.report()["objective_vector"]
        self.assertEqual(ov["T_elapsed_min"]["total"], 30)
        self.assertEqual(ov["C_context_chars"]["mean"], 4000)
        self.assertEqual(ov["L_review_burden"]["mean"], 2)
        self.assertEqual(ov["R_risk"]["risk_notes"], 1)
        with self.assertRaises(ValueError):
            self.ledger.record("t", ["a"], "success", elapsed_min=-1)

    def test_task_type_annotation_overlay(self):
        import json as _json
        e = self.ledger.record("old", ["a"], "success")  # unlabeled
        ann = Path(self.tmp.name) / "ledger-annotations.json"
        ann.write_text(_json.dumps({e["id"]: {"task_type": "review",
                                              "reason": "backfill 2026-12-19"}}))
        rows = self.ledger.entries()
        self.assertEqual(rows[0]["task_type"], "review")
        self.assertIsNone(rows[0]["task_type_original"])
        self.assertAlmostEqual(
            self.ledger.contextual_credit("review")["a"]["credit"], 1.0)
        with self.assertRaises(ValueError):
            self.ledger.record("x", ["a"], "success", task_type="bogus")

    def test_host_model_mismatch_shrinks(self):
        self.ledger.record("t", ["a"], "success", task_type="build",
                           host_model="m1")
        self.assertAlmostEqual(
            self.ledger.contextual_credit("build", "m1")["a"]["credit"], 1.0)
        self.assertAlmostEqual(
            self.ledger.contextual_credit("build", "m2")["a"]["credit"], 0.5)
