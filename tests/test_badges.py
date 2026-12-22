import importlib.util
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "update_badges", ROOT / "scripts" / "update_badges.py"
)
assert SPEC is not None and SPEC.loader is not None
update_badges = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(update_badges)


class BadgeTests(unittest.TestCase):
    def test_render_badge_is_valid_svg(self):
        svg = update_badges.render_badge("pypi", "v0.3.0", "#ef532d", value_fg="#0f2119")
        root = ET.fromstring(svg)
        self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")
        self.assertEqual(root.attrib["height"], "24")
        self.assertIn("pypi: v0.3.0", svg)
        self.assertIn('width="103"', svg)

    def test_render_badge_escapes_text(self):
        svg = update_badges.render_badge("a&b", "<1>", "#000000")
        root = ET.fromstring(svg)
        title = root.find("{http://www.w3.org/2000/svg}title")
        self.assertIsNotNone(title)
        self.assertEqual(title.text, "a&b: <1>")

    def test_width_grows_with_main_text(self):
        short = ET.fromstring(update_badges.render_badge("tests", "ok", "#000000"))
        long = ET.fromstring(update_badges.render_badge("tests", "failing", "#000000"))
        self.assertGreater(int(long.attrib["width"]), int(short.attrib["width"]))

    def test_tests_badge_state(self):
        self.assertEqual(update_badges.tests_badge_state("success")[0], "passing")
        self.assertEqual(update_badges.tests_badge_state("failure")[0], "failing")
        self.assertEqual(update_badges.tests_badge_state(None)[0], "unknown")

    def test_format_count(self):
        self.assertEqual(update_badges.format_count(323), "323")
        self.assertEqual(update_badges.format_count(1234), "1,234")

    def test_write_badges_only_rewrites_changed_files(self):
        badges = {
            "a.svg": update_badges.render_badge("a", "1", "#000000"),
            "b.svg": update_badges.render_badge("b", "2", "#000000"),
        }
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "badges"
            first = update_badges.write_badges(badges, directory)
            self.assertEqual(len(first), 2)
            second = update_badges.write_badges(badges, directory)
            self.assertEqual(second, [])
            changed = update_badges.write_badges(
                {"a.svg": update_badges.render_badge("a", "9", "#000000")}, directory
            )
            self.assertEqual([path.name for path in changed], ["a.svg"])

    def test_committed_badges_parse(self):
        badge_dir = ROOT / ".github" / "badges"
        for name in ("tests", "pypi", "downloads", "python", "license"):
            path = badge_dir / f"{name}.svg"
            self.assertTrue(path.exists(), f"missing badge: {path}")
            root = ET.fromstring(path.read_text(encoding="utf-8"))
            self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")


if __name__ == "__main__":
    unittest.main()
