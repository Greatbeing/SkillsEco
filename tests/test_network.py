import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from skillseco.network import (bridge_edges, build_network, complement_edges,
                               cross_ref_edges, family_of, render_html,
                               substitute_edges)
from skillseco.registry import Skill
from skillseco.selector import TfidfEmbedder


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
    def test_family_of(self):
        self.assertEqual(family_of("ljg-think"), "ljg")
        self.assertEqual(family_of("remotion-create"), "remotion")
        self.assertEqual(family_of("luxun-writing"), "writing-engines")
        self.assertEqual(family_of("cangjie"), "writing-engines")
        self.assertEqual(family_of("tdd"), "core")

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
        # 3 write engines -> 3 substitute pairs, medium evidence
        self.assertEqual(len([e for e in edges
                              if e["detail"]["role"] == "write"]), 3)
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

    def test_render_html_self_contained(self):
        net = build_network(POP, ENTRIES, TfidfEmbedder())
        html = render_html(net)
        self.assertIn("luxun-writing", html)
        self.assertNotIn("http://", html)
        self.assertNotIn("https://cdn", html)
        # embedded data round-trips
        self.assertIn(json.dumps("complement"), html)


if __name__ == "__main__":
    unittest.main()
