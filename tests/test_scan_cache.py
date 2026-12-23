"""Persistent scan snapshot cache: exact reuse, invalidation and fallback."""
import sys
import tempfile
import unittest
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from skillseco.registry import scan


def make_skill(root, name, text):
    d = Path(root) / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(text, encoding="utf-8")
    return d


def snapshot(reg):
    return {
        "skills": [asdict(s) for s in reg["skills"]],
        "duplicates": reg["duplicates"],
        "summary": reg["summary"],
        "warnings": reg["warnings"],
        "encoding_errors": reg["encoding_errors"],
    }


class ScanCacheTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "root"
        self.cache = Path(self.tmp.name) / "cache"
        self.root.mkdir()
        make_skill(self.root, "alpha",
                   "---\nname: alpha\ndescription: alpha skill\n---\n# A\n")

    def test_cache_hit_matches_fresh_scan_and_reflects_options(self):
        first = scan([str(self.root)], cache_dir=self.cache)
        self.assertTrue(list(self.cache.glob("scan-*.json")))
        second = scan([str(self.root)], cache_dir=self.cache)
        self.assertEqual(snapshot(first), snapshot(second))
        # Parsed-file cache is independent of overlay/meta/clip/host options.
        with_overlay = scan(
            [str(self.root)], cache_dir=self.cache,
            overlay={"alpha": {"trigger_description": "overridden",
                               "role": "verify", "status": "meta"}},
            prompt_clip=10, host_names={"other"})
        by_name = {s.name: s for s in with_overlay["skills"]}
        self.assertEqual(by_name["alpha"].trigger_description[:10],
                         "overridden")
        self.assertEqual(by_name["alpha"].status, "meta")
        self.assertFalse(by_name["alpha"].loader_visible)
        # No cache_dir means no snapshot written.
        other_cache = Path(self.tmp.name) / "none"
        scan([str(self.root)])
        self.assertFalse(other_cache.exists())

    def test_cache_invalidates_on_content_change_and_add_delete(self):
        first = scan([str(self.root)], cache_dir=self.cache)
        self.assertEqual(first["summary"]["total"], 1)
        # Content change (different size/stat identity).
        (self.root / "alpha" / "SKILL.md").write_text(
            "---\nname: alpha\ndescription: alpha changed substantially\n---\n",
            encoding="utf-8")
        changed = scan([str(self.root)], cache_dir=self.cache)
        self.assertNotEqual(changed["skills"][0].sha256,
                            first["skills"][0].sha256)
        self.assertIn("substantially", changed["skills"][0].description)
        # New skill in a new nested directory changes parent directory mtime.
        make_skill(self.root / "nested", "beta",
                   "---\nname: beta\ndescription: beta skill\n---\n")
        added = scan([str(self.root)], cache_dir=self.cache)
        self.assertEqual({s.name for s in added["skills"]}, {"alpha", "beta"})
        # Delete a skill: directory entry removal invalidates the snapshot.
        (self.root / "nested" / "beta" / "SKILL.md").unlink()
        deleted = scan([str(self.root)], cache_dir=self.cache)
        self.assertEqual({s.name for s in deleted["skills"]}, {"alpha"})

    def test_missing_root_appearing_invalidates_cache(self):
        missing = Path(self.tmp.name) / "later"
        first = scan([str(self.root), str(missing)], cache_dir=self.cache)
        self.assertEqual(first["summary"]["total"], 1)
        make_skill(missing, "gamma",
                   "---\nname: gamma\ndescription: gamma skill\n---\n")
        second = scan([str(self.root), str(missing)], cache_dir=self.cache)
        self.assertEqual({s.name for s in second["skills"]},
                         {"alpha", "gamma"})

    def test_corrupt_cache_falls_back_to_full_scan(self):
        expected = snapshot(scan([str(self.root)], cache_dir=self.cache))
        cache_file = next(self.cache.glob("scan-*.json"))
        cache_file.write_text("{corrupt", encoding="utf-8")
        actual = scan([str(self.root)], cache_dir=self.cache)
        self.assertEqual(snapshot(actual), expected)


if __name__ == "__main__":
    unittest.main()
