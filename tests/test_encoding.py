"""UTF-8 I/O tests: every text file read/written names UTF-8 explicitly,
so Windows' legacy ANSI code page (cp936/cp1252) cannot corrupt data.

On this host the default `open()` encoding is cp936, which is exactly what
these tests would fail on if any code path forgot `encoding="utf-8"`.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from skillseco.cli import load_config  # noqa: E402
from skillseco.io_utils import read_text, write_text  # noqa: E402
from skillseco.ledger import Ledger  # noqa: E402
from skillseco.registry import load_overlay, load_sequences, scan  # noqa: E402


class EncodingTest(unittest.TestCase):
    def test_read_write_utf8_lf_and_bom(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "nested" / "中文.txt"
            write_text(p, "第一行\n第二行\n")
            raw = p.read_bytes()
            self.assertEqual(raw, "第一行\n第二行\n".encode("utf-8"))
            self.assertNotIn(b"\r\n", raw)
            self.assertEqual(read_text(p), "第一行\n第二行\n")
            bom = Path(td) / "bom.txt"
            bom.write_bytes(b"\xef\xbb\xbf" + "带BOM中文".encode("utf-8"))
            self.assertEqual(read_text(bom), "带BOM中文")

    def test_ledger_roundtrip_chinese_is_utf8(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "账本" / "ledger.jsonl"
            ledger = Ledger(path)
            ledger.record("中文任务：深度调研社交媒体痛点", ["深度技能", "另一个技能"],
                          "success", note="中文备注", task_type="research")
            raw = path.read_bytes()
            self.assertIn("深度调研".encode("utf-8"), raw)
            self.assertNotIn(b"\r\n", raw)  # append-only LF even on Windows
            lines = raw.decode("utf-8").splitlines()
            self.assertEqual(len(lines), 1)
            row = json.loads(lines[0])
            self.assertEqual(row["task"], "中文任务：深度调研社交媒体痛点")
            self.assertEqual(row["note"], "中文备注")
            self.assertEqual(Ledger(path).report()["per_skill"]["深度技能"]["runs"], 1)

    def test_config_overlay_sequences_read_explicit_utf8(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cfg = root / "配置" / "config.json"
            write_text(cfg, json.dumps({
                "roots": [str(root / "技能")],
                "overlay": str(root / "overlay.json"),
                "stopped": ["旧技能"], "meta": ["同步技能"],
                "ledger": str(root / "账本.jsonl"),
            }, ensure_ascii=False))
            overlay_path = root / "overlay.json"
            write_text(overlay_path, json.dumps({
                "深度调研": {"role": "research", "family": "研究家族",
                             "trigger_description_append": "中文触发补充",
                             "triggers": ["中文触发"]},
                "sequences": [{"chain": "流程", "from": "深度调研", "to": "写作",
                               "basis": "产出即输入", "evidence": "medium"}],
            }, ensure_ascii=False))
            config = load_config(str(cfg))
            self.assertEqual(config["stopped"], ["旧技能"])
            self.assertIn("技能", config["roots"][0])

            overlay = load_overlay(overlay_path)
            self.assertIn("深度调研", overlay)
            self.assertNotIn("sequences", overlay)
            seqs = load_sequences(overlay_path)
            self.assertEqual(seqs[0]["chain"], "流程")

            skill_dir = root / "技能" / "deep"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "---\nname: 深度调研\ndescription: 中文描述\n---\n# 深度调研\n正文\n",
                encoding="utf-8")
            reg = scan(config["roots"], overlay=overlay,
                       stopped=config["stopped"], meta=config["meta"])
            names = {s.name: s for s in reg["skills"]}
            self.assertIn("深度调研", names)
            s = names["深度调研"]
            self.assertIn("中文触发补充", s.trigger_description)
            self.assertIn("中文触发", s.triggers)
            self.assertEqual(s.family, "研究家族")
            self.assertEqual(reg["summary"]["meta"], 0)

    def test_scan_bom_and_invalid_utf8_reported_not_crashing(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            good = root / "bom-skill"
            good.mkdir()
            (good / "SKILL.md").write_bytes(
                b"\xef\xbb\xbf" + "---\nname: bom-skill\ndescription: 中文描述\n---\n正文\n".encode("utf-8"))
            bad = root / "bad-skill"
            bad.mkdir()
            (bad / "SKILL.md").write_bytes(
                b"---\nname: bad-skill\ndescription: \xff\xfe broken\n---\n\xff\n")
            reg = scan([str(root)])
            by_name = {s.name: s for s in reg["skills"]}
            self.assertIn("bom-skill", by_name)
            self.assertIn("中文描述", by_name["bom-skill"].trigger_description)
            self.assertIn("bad-skill", by_name)
            self.assertEqual(len(reg["encoding_errors"]), 1)
            self.assertTrue(reg["encoding_errors"][0].endswith("bad-skill\\SKILL.md")
                            or reg["encoding_errors"][0].endswith("bad-skill/SKILL.md"))

    def test_repo_examples_load_under_host_default_codepage(self):
        # These failed on Windows cp936 in v0.1 (UnicodeDecodeError / mojibake).
        seed = ROOT / "examples" / "seed-ledger.jsonl"
        rep = Ledger(seed).report()
        self.assertEqual(rep["runs"], 5)
        self.assertEqual(rep["evidence_progress"]["seed_runs"], 5)
        self.assertEqual(rep["per_skill"]["deep-research"]["runs"], 4)

        overlay_path = ROOT / "examples" / "trigger-overlay.json"
        overlay = load_overlay(overlay_path)
        self.assertEqual(len(overlay), 18)
        self.assertIn("深度调研", overlay["deep-research"]["trigger_description"])
        self.assertEqual(overlay["diagnosing-bugs"]["role"], "analyze")
        self.assertEqual(len(load_sequences(overlay_path)), 25)


if __name__ == "__main__":
    unittest.main()
