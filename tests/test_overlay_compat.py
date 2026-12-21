"""Legacy overlay compatibility: config drift must degrade, not crash.

Regression for Experiment 001: the existing user overlay declared
role `diagnose` for diagnosing-bugs and `select` failed out of the box.
"""
import tempfile
import unittest
from pathlib import Path

from skillseco.registry import scan


def _root(tmp, name="diagnosing-bugs", fm_role=None):
    d = Path(tmp) / name
    d.mkdir(parents=True)
    fm = f"---\nname: {name}\ndescription: Diagnose hard bugs.\n"
    if fm_role:
        fm += f"role: {fm_role}\n"
    fm += "---\n# Body\n"
    (d / "SKILL.md").write_text(fm, encoding="utf-8")
    return tmp


class OverlayCompat(unittest.TestCase):
    def test_legacy_diagnose_role_maps_to_analyze(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = scan([_root(tmp)],
                       overlay={"diagnosing-bugs": {"role": "diagnose"}})
            self.assertEqual(out["skills"][0].role, "analyze")
            self.assertTrue(any("diagnose" in w for w in out["warnings"]))

    def test_unknown_overlay_role_warns_and_infers(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = scan([_root(tmp)],
                       overlay={"diagnosing-bugs": {"role": "wizardry"}})
            self.assertEqual(out["skills"][0].role, "analyze")  # name hint
            self.assertTrue(any("wizardry" in w for w in out["warnings"]))

    def test_unknown_frontmatter_alias_maps(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = scan([_root(tmp, fm_role="debugging")])
            self.assertEqual(out["skills"][0].role, "analyze")

    def test_unknown_status_fails_safe_stopped(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = scan([_root(tmp)],
                       overlay={"diagnosing-bugs": {"status": "paused"}})
            self.assertEqual(out["skills"][0].status, "stopped")
            self.assertTrue(any("paused" in w for w in out["warnings"]))

    def test_valid_role_unchanged_no_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = scan([_root(tmp)],
                       overlay={"diagnosing-bugs": {"role": "verify"}})
            self.assertEqual(out["skills"][0].role, "verify")
            self.assertEqual(out["warnings"], [])


if __name__ == "__main__":
    unittest.main()
