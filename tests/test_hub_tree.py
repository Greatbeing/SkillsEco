"""Two-level hub tree: bounded root description, lossless sharding."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from skillseco.hub import render_hub_tree
from skillseco.registry import Skill


class HubTreeTest(unittest.TestCase):
    def test_tree_bounds_root_and_preserves_every_skill(self):
        # realistic mix: prefix families, suffix families and scattered singles
        skills = [Skill(name=f"family-a-{i}", path="/x", description="A skill " * 4)
                  for i in range(40)]
        skills += [Skill(name=f"{w}-writing", path="/x", description="writing style")
                   for w in ("luxun", "yuhua", "mao", "sushi", "laoshe")]
        skills += [Skill(name=f"single-{i}", path="/x", description="single desc")
                   for i in range(80)]
        skills += [Skill(name=f"独立技能-{i}", path="/x", description="中文技能")
                   for i in range(10)]
        files, info = render_hub_tree(skills, direct=["family-a-0"])
        root = files["SKILL.md"]
        desc = next(line for line in root.splitlines()
                    if line.startswith("description: "))
        self.assertLessEqual(len(desc[len("description: "):].encode("utf-8")), 1024)
        self.assertLessEqual(info["description_bytes"], 1024)
        self.assertGreaterEqual(info["shards"], 3)
        shard_names = []
        for path, text in files.items():
            if not path.startswith("shards/"):
                continue
            self.assertIn(path, root)
            shard_names += [line.split("**")[1] for line in text.splitlines()
                            if line.startswith("- **")]
        expected = {s.name for s in skills} - {"family-a-0"}
        self.assertEqual(set(shard_names), expected)
        self.assertEqual(len(shard_names), len(expected))  # exactly once
        self.assertIn("Direct-pinned", root)
        self.assertIn("family-a-0", root)

    def test_tree_scales_without_growing_root_description(self):
        skills = [Skill(name=f"grp{i % 20}-skill-{i}", path="/x", description="desc")
                  for i in range(2000)]
        files, info = render_hub_tree(skills)
        desc = next(line for line in files["SKILL.md"].splitlines()
                    if line.startswith("description: "))
        self.assertLessEqual(len(desc[len("description: "):].encode("utf-8")), 1024)
        self.assertLessEqual(info["description_bytes"], 1024)
        self.assertEqual(info["skills"], 2000)
        self.assertEqual(len(files), info["shards"] + 1)


if __name__ == "__main__":
    unittest.main()
