"""Field-report fixes: content hash/drift, YAML strictness, prompt clip,
ignore globs, platform visibility, host-loader snapshot and usage seed import."""
import hashlib
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from skillseco.cli import main
from skillseco.ledger import Ledger
from skillseco.registry import _host_platform, load_host_snapshot, scan


def make_skill(root, name, text):
    d = Path(root) / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(text, encoding="utf-8")
    return d


class ScanFieldFixesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_sha256_and_mtime_recorded(self):
        make_skill(self.root, "alpha",
                   "---\nname: alpha\ndescription: deep research\n---\n# A\n")
        skill = scan([str(self.root)])["skills"][0]
        raw = (self.root / "alpha" / "SKILL.md").read_bytes()
        self.assertEqual(skill.sha256, hashlib.sha256(raw).hexdigest())
        self.assertTrue(skill.mtime)

    def test_content_drift_between_roots_is_flagged(self):
        main_root, shared_root = self.root / "main", self.root / "shared"
        make_skill(main_root, "alpha",
                   "---\nname: alpha\ndescription: main version\n---\n")
        make_skill(shared_root, "alpha",
                   "---\nname: alpha\ndescription: older shared version\n---\n")
        make_skill(shared_root, "beta", "---\nname: beta\ndescription: beta\n---\n")
        reg = scan([str(main_root), str(shared_root)])
        dup = next(d for d in reg["duplicates"] if d["name"] == "alpha")
        self.assertFalse(dup["same_content"])
        self.assertNotEqual(dup["kept_sha256"], dup["ignored_sha256"])
        self.assertEqual(reg["summary"]["content_drift"], ["alpha"])

        copy_root = self.root / "copy"
        make_skill(copy_root, "beta", "---\nname: beta\ndescription: beta\n---\n")
        reg2 = scan([str(main_root), str(shared_root), str(copy_root)])
        beta_dup = next(d for d in reg2["duplicates"] if d["name"] == "beta")
        self.assertTrue(beta_dup["same_content"])
        self.assertNotIn("beta", reg2["summary"]["content_drift"])

    def test_yaml_escape_suspect_flags_double_quoted_windows_path(self):
        make_skill(self.root, "broken",
                   '---\nname: broken\ndescription: "run on D:\\Hermes\\tools"\n---\n')
        make_skill(self.root, "fine",
                   "---\nname: fine\ndescription: 'run on D:\\Hermes\\tools'\n---\n")
        reg = scan([str(self.root)])
        by_name = {s.name: s for s in reg["skills"]}
        self.assertFalse(by_name["broken"].yaml_ok)
        self.assertTrue(by_name["fine"].yaml_ok)
        self.assertEqual(reg["summary"]["yaml_suspect"], ["broken"])

    def test_ignore_glob_skips_archive_segments(self):
        make_skill(self.root, "alpha",
                   "---\nname: alpha\ndescription: alpha desc\n---\n")
        make_skill(self.root / ".archive", "old",
                   "---\nname: old\ndescription: old desc\n---\n")
        reg = scan([str(self.root)], ignore=[".archive"])
        self.assertEqual([s.name for s in reg["skills"]], ["alpha"])
        self.assertEqual(reg["summary"]["ignored_skills"], 1)
        self.assertEqual({s.name for s in scan([str(self.root)])["skills"]},
                         {"alpha", "old"})

    def test_prompt_clip_truncates_description_used_for_scoring(self):
        desc = "x" * 100 + " tail-marker"
        make_skill(self.root, "alpha",
                   f"---\nname: alpha\ndescription: {desc}\n---\n")
        reg = scan([str(self.root)], prompt_clip=60)
        self.assertEqual(len(reg["skills"][0].trigger_description), 60)
        self.assertEqual(reg["summary"]["prompt_clip"], 60)
        self.assertGreater(len(scan([str(self.root)])["skills"][0].trigger_description), 60)

    def test_platforms_are_marked_not_silently_dropped(self):
        make_skill(self.root, "linux-only",
                   "---\nname: linux-only\ndescription: linux tool\n"
                   "platforms: [linux, macos]\n---\n")
        make_skill(self.root, "anywhere",
                   "---\nname: anywhere\ndescription: anywhere tool\n---\n")
        reg = scan([str(self.root)])
        by_name = {s.name: s for s in reg["skills"]}
        self.assertEqual(by_name["linux-only"].platforms, ["linux", "macos"])
        expected = _host_platform() in {"linux", "macos"}
        self.assertEqual(by_name["linux-only"].loadable_on_host, expected)
        self.assertIsNone(by_name["anywhere"].loadable_on_host)
        self.assertEqual(reg["summary"]["total"], 2)
        self.assertEqual(reg["summary"]["unloadable_on_host"],
                         [] if expected else ["linux-only"])

    def test_host_snapshot_sets_loader_visibility(self):
        make_skill(self.root, "alpha", "---\nname: alpha\ndescription: alpha\n---\n")
        make_skill(self.root, "beta", "---\nname: beta\ndescription: beta\n---\n")
        snap = self.root / "snapshot.json"
        snap.write_text(json.dumps({"skills": [
            {"skill_name": "alpha", "frontmatter_name": "alpha"}]}), encoding="utf-8")
        names = load_host_snapshot(snap)
        self.assertIn("alpha", names)
        reg = scan([str(self.root)], host_names=names)
        by_name = {s.name: s for s in reg["skills"]}
        self.assertTrue(by_name["alpha"].loader_visible)
        self.assertFalse(by_name["beta"].loader_visible)
        self.assertEqual(reg["summary"]["loader_hidden"], ["beta"])
        reg_none = scan([str(self.root)])
        self.assertIsNone(reg_none["skills"][0].loader_visible)
        self.assertIsNone(reg_none["summary"]["loader_hidden"])

    def test_load_host_snapshot_accepts_list_and_text(self):
        p = self.root / "list.json"
        p.write_text(json.dumps(["a", "b"]), encoding="utf-8")
        self.assertEqual(load_host_snapshot(p), {"a", "b"})
        t = self.root / "names.txt"
        t.write_text("x\n y \n\n", encoding="utf-8")
        self.assertEqual(load_host_snapshot(t), {"x", "y"})


class UsageImportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.ledger_path = self.root / "ledger.jsonl"
        self.usage = self.root / "usage.json"
        self.usage.write_text(json.dumps({
            "alpha": {"use_count": 5, "view_count": 5, "state": "active",
                      "last_used_at": "2026-12-20T00:00:00+00:00"},
            "beta": {"use_count": 0, "view_count": 3, "state": "active"},
            "gamma": {"use_count": 2, "view_count": 2, "state": "archived"},
        }), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["--ledger", str(self.ledger_path), *argv])
        return code, out.getvalue(), err.getvalue()

    def test_import_usage_writes_seed_records(self):
        code, out, err = self.run_cli("import-usage", str(self.usage))
        self.assertEqual(code, 0, err)
        payload = json.loads(out)
        self.assertEqual(payload["candidates"], 2)
        self.assertEqual(payload["imported"], 2)
        entries = Ledger(self.ledger_path).evaluations()
        self.assertEqual({e["composition"][0] for e in entries}, {"alpha", "gamma"})
        for e in entries:
            self.assertTrue(e["seed"])
            self.assertEqual(e["evaluation_source"], "usage-import")
            self.assertEqual(e["outcome"], "success")
            self.assertIn("usage", e)
        alpha = next(e for e in entries if e["composition"] == ["alpha"])
        self.assertEqual(alpha["usage"]["use_count"], 5)

    def test_import_usage_is_idempotent(self):
        self.run_cli("import-usage", str(self.usage))
        code, out, _ = self.run_cli("import-usage", str(self.usage))
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["imported"], 0)
        self.assertEqual(payload["skipped_existing"], 2)
        self.assertEqual(len(Ledger(self.ledger_path).evaluations()), 2)

    def test_import_usage_min_uses_and_dry_run(self):
        code, out, _ = self.run_cli("import-usage", str(self.usage),
                                    "--min-uses", "3", "--dry-run")
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["candidates"], 1)
        self.assertEqual(payload["imported"], 0)
        self.assertEqual(payload["would_import"], 1)
        self.assertFalse(self.ledger_path.exists())

    def test_imported_usage_is_seed_only_evidence(self):
        self.run_cli("import-usage", str(self.usage))
        rep = Ledger(self.ledger_path).report()
        self.assertEqual(rep["evidence_progress"]["seed_runs"], 2)
        self.assertEqual(rep["evidence_progress"]["real_runs"], 0)
        self.assertEqual(rep["per_skill"]["alpha"]["evidence"]["runs"], 0)
        self.assertEqual(rep["per_skill"]["alpha"]["runs"], 1)


if __name__ == "__main__":
    unittest.main()
