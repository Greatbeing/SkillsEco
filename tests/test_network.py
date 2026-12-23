import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from skillseco.network import (bridge_edges, build_network, complement_edges,
                               cross_ref_edges, family_of, render_html,
                               sequence_edges, substitute_edges)
from skillseco.registry import (Skill, load_overlay, load_sequences,
                                pair_similarities)
from skillseco.selector import OpenAICompatibleEmbedder, TfidfEmbedder

# Sequence links are population config (overlay), not hardcoded in network.py.
SEQUENCES = [
    ("思考", "ljg-think", "ljg-rank", "think 钻到本质根，rank 把领域砍到生成器", "medium"),
    ("思考", "ljg-rank", "ljg-structure", "rank 的生成器是 structure 找母题的原料", "medium"),
    ("思考", "ljg-structure", "ljg-mechanism", "structure 的母题因果交 mechanism 联网风洞验证", "medium"),
    ("思考", "ljg-mechanism", "ljg-writes", "mechanism 的机制+边界是 writes 的观点输入", "medium"),
    ("表达", "ljg-writes", "ljg-card", "writes 的文章交 card 铸成 PNG", "strong"),
    ("表达", "ljg-explain", "ljg-classic", "classic 明文借用 explain 的直白中文与理解标准", "strong"),
]


def skill(name, desc="", role="other", status="active"):
    return Skill(name, "x", description=desc, trigger_description=desc,
                 triggers=["t"], role=role, status=status)


POP = [
    skill("tdd", "test driven development build", role="build"),
    skill("fix_verification", "verify the fix end to end", role="verify"),
    skill("luxun-writing",
          "鲁迅杂文写作。不适用：官方时评（用 zhexuan-writing）、"
          "松弛随笔（用 sushi-writing）。", role="write"),
    skill("zhexuan-writing", "官方时评写作", role="write"),
    skill("sushi-writing", "松弛随笔写作", role="write"),
    skill("ljg-think", "追本之箭 think deeply, pairs with ljg-rank",
          role="other"),
    skill("ljg-rank", "降秩 rank ideas", role="other"),
    skill("ljg-structure", "母题结构", role="other"),
    skill("ljg-mechanism", "机制研究", role="other"),
    skill("ljg-writes", "写作引擎", role="write"),
    skill("ljg-card", "铸卡片", role="other"),
    skill("old-quant", "backtest", role="other", status="stopped"),
]

ENTRIES = [
    {"task": "a", "composition": ["tdd", "fix_verification"],
     "outcome": "success", "class": "gain"},
    {"task": "b", "composition": ["tdd", "fix_verification"],
     "outcome": "success", "class": "gain"},
    {"task": "c", "composition": ["tdd", "fix_verification"],
     "outcome": "success", "class": "gain"},
    {"task": "d", "composition": ["ljg-think", "remotion-elements"],
     "outcome": "negative_transfer", "class": "regression"},
]


class NetworkTest(unittest.TestCase):
    def test_dense_pair_similarity_is_centered(self):
        class DensePairStub:
            name = "dense-pair-stub"
            center_embeddings = True
            VECTORS = {"a": [1.0, 0.5], "b": [1.0, -0.5]}

            def embed(self, texts):
                return [list(self.VECTORS[t]) for t in texts]

            @staticmethod
            def cosine(x, y):
                import math
                dot = sum(i * j for i, j in zip(x, y))
                nx = math.sqrt(sum(i * i for i in x)) or 1.0
                ny = math.sqrt(sum(j * j for j in y)) or 1.0
                return dot / (nx * ny)

        skills = [skill("a", "a"), skill("b", "b")]
        pairs = pair_similarities(skills, DensePairStub())
        # Raw cosine is 0.6; centered vectors are opposite -> -1.0.
        self.assertAlmostEqual(pairs[0]["similarity"], -1.0)

    def test_dense_fast_path_uses_precomputed_norms(self):
        class FastDenseStub:
            name = "fast-dense-stub"
            dense_vectors = True
            center_embeddings = True
            VECTORS = {"a": [1.0, 0.5], "b": [1.0, -0.5]}

            def embed(self, texts):
                return [list(self.VECTORS[t]) for t in texts]

            @staticmethod
            def cosine(x, y):
                raise AssertionError("dense_vectors path must not call cosine per pair")

        pairs = pair_similarities([skill("a", "a"), skill("b", "b")], FastDenseStub())
        self.assertAlmostEqual(pairs[0]["similarity"], -1.0)

    def test_dense_pair_cache_reuses_and_invalidates(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            def make_embedder():
                return OpenAICompatibleEmbedder(
                    base_url="https://example.invalid/v1", api_key="",
                    model="embed-1", cache_dir=tmp)
            emb = make_embedder()
            calls = []
            def fake_request(texts):
                calls.append(list(texts))
                return {"data": [{"index": i, "embedding": [float(i + 1), 1.0]}
                                 for i in range(len(texts))]}
            emb._request = fake_request
            skills = [skill("a", "alpha text"), skill("b", "beta text")]
            first = pair_similarities(skills, emb)
            self.assertEqual(len(calls), 1)
            self.assertTrue(list(Path(tmp).glob("pairs-*.json")))

            # Fresh process: pair cache answers without embedding at all.
            emb2 = make_embedder()
            emb2._request = lambda texts: (_ for _ in ()).throw(
                AssertionError("pair cache miss"))
            self.assertEqual(pair_similarities(skills, emb2), first)

            # Any active description change invalidates the derived cache.
            changed = [skill("a", "alpha changed"), skill("b", "beta text")]
            emb3 = make_embedder()
            calls3 = []
            emb3._request = lambda texts: (
                calls3.append(list(texts)) or
                {"data": [{"index": i, "embedding": [float(i + 2), 1.0]}
                          for i in range(len(texts))]})
            second = pair_similarities(changed, emb3)
            self.assertTrue(calls3)
            self.assertEqual(len(list(Path(tmp).glob("pairs-*.json"))), 2)
            self.assertNotEqual(second, first)

    def test_dense_network_uses_calibrated_thresholds(self):
        class DenseStub:
            name = "dense-network-stub"
            center_embeddings = True
            niche_adjacent = 0.40
            niche_overlap = 0.60
            substitute_min = 0.25
            VECTORS = {"a": [1.0, 0.0, 0.0], "b": [0.9, 0.435, 0.0],
                       "c": [0.0, 1.0, 0.0]}

            def embed(self, texts):
                return [list(self.VECTORS[t]) for t in texts]

            @staticmethod
            def cosine(x, y):
                import math
                dot = sum(i * j for i, j in zip(x, y))
                nx = math.sqrt(sum(i * i for i in x)) or 1.0
                ny = math.sqrt(sum(j * j for j in y)) or 1.0
                return dot / (nx * ny)

        net = build_network([skill("a", "a"), skill("b", "b"),
                             skill("c", "c")], [], DenseStub())
        self.assertEqual(net["summary"]["min_similarity"], 0.40)
        niche = [e for e in net["edges"] if e["type"] == "niche"]
        self.assertEqual(len(niche), 1)
        self.assertTrue(niche[0]["detail"]["overlap"])

    def test_family_of(self):
        # Generic naming-convention heuristic; library-specific families
        # (e.g. a lone `cangjie` -> writing-engines) come from the overlay.
        self.assertEqual(family_of("ljg-think"), "ljg")
        self.assertEqual(family_of("remotion-create"), "remotion")
        self.assertEqual(family_of("luxun-writing"), "writing-engines")
        self.assertEqual(family_of("cangjie"), "core")
        self.assertEqual(family_of("tdd"), "core")
        # overlay-declared family (Skill.family) overrides the heuristic
        pop = [Skill("cangjie", "x", trigger_description="拆作者", triggers=["拆作者"],
                     role="analyze", family="writing-engines"),
               skill("other", "d")]
        net = build_network(pop, [], TfidfEmbedder())
        node = next(n for n in net["nodes"] if n["name"] == "cangjie")
        self.assertEqual(node["family"], "writing-engines")

    def test_complement_evidence_grades(self):
        edges = complement_edges(POP, ENTRIES)
        strong = next(e for e in edges if e["source"] == "fix_verification")
        self.assertEqual(strong["evidence"], "strong")  # 3 real gains
        self.assertEqual(strong["detail"]["gains"], 3)
        # composition member outside the population is dropped, not crashed
        self.assertTrue(all("remotion-elements" not in
                            (e["source"], e["target"]) for e in edges))

    def test_cross_ref_redirect_and_mention(self):
        edges = cross_ref_edges(POP)
        redir = {(e["source"], e["target"]) for e in edges
                 if e["detail"]["kind"] == "redirect"}
        self.assertIn(("luxun-writing", "zhexuan-writing"), redir)
        self.assertIn(("luxun-writing", "sushi-writing"), redir)
        mention = {(e["source"], e["target"]) for e in edges
                   if e["detail"]["kind"] == "mention"}
        self.assertIn(("ljg-think", "ljg-rank"), mention)
        self.assertTrue(all(e["directed"] for e in edges))

    def test_substitute_write_layer_all_pairs(self):
        edges = substitute_edges(POP, {})
        pairs = {(e["source"], e["target"]) for e in edges}
        # 4 write skills (3 engines + ljg-writes) -> 6 pairs, medium evidence
        self.assertEqual(len([e for e in edges
                              if e["detail"]["role"] == "write"]), 6)
        self.assertIn(("luxun-writing", "sushi-writing"), pairs)
        # non-write same-role without similarity: no noise edges
        self.assertFalse(any(e["detail"]["role"] == "other" for e in edges))

    def test_bridge_crosses_family_and_role_only(self):
        base = complement_edges(POP, ENTRIES) + cross_ref_edges(POP)
        bridges = bridge_edges(POP, base)
        pairs = {(e["source"], e["target"]) for e in bridges}
        # tdd(build,core) x fix_verification(verify,core): same family, no
        self.assertNotIn(("fix_verification", "tdd"), pairs)
        # luxun->zhexuan: same family and role, no
        self.assertNotIn(("luxun-writing", "zhexuan-writing"), pairs)
        self.assertTrue(all(e["evidence"] != "strong" for e in bridges))

    def test_build_network_summary_and_metrics(self):
        net = build_network(POP, ENTRIES, TfidfEmbedder())
        s = net["summary"]
        self.assertEqual(s["nodes"], len(POP))
        self.assertEqual(s["stopped"], 1)
        self.assertEqual(sum(s["edges_by_type"].values()), s["edges"])
        self.assertIn("old-quant", s["isolated"])
        node = next(n for n in net["nodes"] if n["name"] == "luxun-writing")
        self.assertGreaterEqual(node["degree"], 2)
        self.assertIn("community", node)
        self.assertTrue(net["caveats"])

    def test_sequence_ljg_chain_directed(self):
        # Without a declaration there is no hardcoded sequence layer.
        self.assertEqual(sequence_edges(POP), [])
        edges = sequence_edges(POP, SEQUENCES)
        pairs = {(e["source"], e["target"]) for e in edges}
        # thinking chain order think -> rank -> structure -> mechanism -> writes
        self.assertIn(("ljg-think", "ljg-rank"), pairs)
        self.assertIn(("ljg-rank", "ljg-structure"), pairs)
        self.assertIn(("ljg-structure", "ljg-mechanism"), pairs)
        self.assertIn(("ljg-mechanism", "ljg-writes"), pairs)
        self.assertIn(("ljg-writes", "ljg-card"), pairs)
        # directed, no reverse, absent skills dropped
        self.assertNotIn(("ljg-rank", "ljg-think"), pairs)
        self.assertNotIn(("ljg-explain", "ljg-classic"), pairs)  # not in POP
        self.assertTrue(all(e["directed"] for e in edges))
        net = build_network(POP, ENTRIES, TfidfEmbedder(), sequences=SEQUENCES)
        self.assertGreaterEqual(net["summary"]["edges_by_type"]["sequence"], 5)
        self.assertIn("思考", net["summary"]["sequence_chains"])
        # chain membership connects previously isolated ljg nodes
        node = next(n for n in net["nodes"] if n["name"] == "ljg-mechanism")
        self.assertGreaterEqual(node["degree"], 2)

    def test_example_overlay_declares_sequences(self):
        root = Path(__file__).resolve().parent.parent / "examples" / "trigger-overlay.json"
        seqs = load_sequences(root)
        self.assertGreaterEqual(len(seqs), 20)
        pairs = {(s["from"], s["to"]) for s in seqs}
        self.assertIn(("ljg-think", "ljg-rank"), pairs)
        self.assertIn(("ljg-writes", "ljg-card"), pairs)
        # sequences are config, not a fake skill entry
        overlay = load_overlay(root)
        self.assertNotIn("sequences", overlay)
        self.assertEqual(overlay["diagnosing-bugs"]["role"], "analyze")
        self.assertEqual(overlay["cangjie"]["family"], "writing-engines")

    def test_render_html_self_contained(self):
        net = build_network(POP, ENTRIES, TfidfEmbedder(), sequences=SEQUENCES)
        html = render_html(net)
        self.assertIn("luxun-writing", html)
        self.assertNotIn("http://", html)
        self.assertNotIn("https://cdn", html)
        # embedded data round-trips
        self.assertIn(json.dumps("complement"), html)
        # Barnes-Hut quadtree replaces the per-frame O(n^2) repulsion loop
        self.assertIn("function qtBuild", html)
        self.assertIn("qtForce(root,n,acc)", html)
        self.assertNotIn("for(let i=0;i<nodes.length;i++)for(let j=i+1", html)

    def test_render_html_escapes_script_injection_and_title(self):
        evil_task = "</script><script>alert('xss')</script>"
        evil_skill = skill("evil</script><script>alert(2)</script>",
                           "desc </script> <!-- comment", role="build")
        pop = POP + [evil_skill]
        entries = ENTRIES + [{"task": evil_task,
                              "composition": ["tdd", evil_skill.name],
                              "outcome": "negative_transfer", "class": "regression"}]
        net = build_network(pop, entries, TfidfEmbedder(), sequences=SEQUENCES)
        page = render_html(net, title="<img src=x onerror=alert(3)>")
        self.assertNotIn("<script>alert", page)
        self.assertNotIn("</script><script>", page)
        self.assertNotIn("<img src=x", page)
        self.assertIn("&lt;img src=x onerror=alert(3)&gt;", page)
        # only the page's own closing script tag remains
        self.assertEqual(page.count("</script>"), 1)
        self.assertIn("\\u003c/script\\u003e", page)
        # front end never assigns innerHTML for dynamic data
        self.assertNotIn("innerHTML", page)
        self.assertIn("textContent", page)

    def test_edge_caps_and_truncation_reported(self):
        net = build_network(POP, ENTRIES, TfidfEmbedder(), sequences=SEQUENCES,
                            max_edges=1)
        s = net["summary"]
        for t, n in s["edges_by_type"].items():
            self.assertLessEqual(n, 1, t)
        self.assertEqual(s["edges"], sum(s["edges_by_type"].values()))
        self.assertTrue(s["edges_truncated"])
        self.assertTrue(any("截断" in c for c in net["caveats"]))
        with self.assertRaises(ValueError):
            build_network(POP, ENTRIES, TfidfEmbedder(), max_edges={"niche": -1})


if __name__ == "__main__":
    unittest.main()
