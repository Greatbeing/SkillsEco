import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch

from skillseco import bench, evidence, review
from skillseco.capture import CaptureLog
from skillseco.cli import main


class ReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.a, self.b = self.root / "first", self.root / "second"
        for folder in (self.a, self.b):
            (folder / "scripts").mkdir(parents=True)
            (folder / "SKILL.md").write_bytes(b"---\nname: sample\n---\n")
            (folder / "scripts/run.py").write_text(
                "print(input().strip())", encoding="utf8"
            )
        self.log = CaptureLog(self.root / "capture-events.jsonl", enabled=True)
        self.case = {
            "id": "<check>",
            "input": " private-body ",
            "expected": "private-body\n",
        }

    def cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(
                [
                    "--config",
                    str(self.root / "empty.json"),
                    "--ledger",
                    str(self.root / "ledger.jsonl"),
                    *map(str, args),
                ]
            )
        return code, out.getvalue(), err.getvalue()

    def test_doctor_distinguishes_versions_and_redacts_paths(self):
        def inspect():
            result = evidence.doctor([self.a, self.b], [])
            self.assertNotIn(str(self.root), str(result))
            return result["details"][0]

        self.assertEqual(inspect()["kind"], "identical")
        (self.b / "SKILL.md").write_bytes(b"---\r\nname: sample\r\n---\r\n")
        self.assertEqual(inspect()["kind"], "line_endings")
        (self.b / "SKILL.md").write_bytes((self.a / "SKILL.md").read_bytes())
        (self.b / "scripts/run.py").write_bytes(b"print(1)")
        row = inspect()
        self.assertEqual(row["kind"], "resources")
        self.assertEqual(len(set(row["bundle_versions"])), 2)
        self.assertEqual(row["runtime_path"], "unknown")
        self.assertEqual(evidence.doctor([self.a, self.a], [])["counts"], {"alias": 1})

    def test_doctor_classifies_redirect_stubs(self):
        stub = (
            "---\nname: sample\n---\n\n"
            f"The real instructions are in `{self.a / 'SKILL.md'}`: read it now.\n"
        )
        (self.b / "SKILL.md").write_text(stub, encoding="utf8")
        result = evidence.doctor([self.a, self.b], [])
        self.assertEqual(result["details"][0]["kind"], "redirect")
        self.assertEqual(result["counts"], {"redirect": 1})
        self.assertEqual(result["review"], 0)

        other = self.root / "other" / "SKILL.md"
        other.parent.mkdir()
        other.write_text("---\nname: other\n---\nsomewhere else\n", encoding="utf8")
        (self.b / "SKILL.md").write_text(
            f"---\nname: sample\n---\n\nRead `{other}` instead.\n", encoding="utf8"
        )
        result = evidence.doctor([self.a, self.b], [])
        self.assertEqual(result["details"][0]["kind"], "manifest")
        self.assertEqual(result["review"], 1)

    def test_doctor_classifies_router_indexes(self):
        roots = [self.root / "r1", self.root / "r2"]
        for root in roots:
            router = root / "router"
            children = router / ".skills"
            children.mkdir(parents=True)
            lines = ["---", "name: router", "description: route skills", "---", "", "# Catalog"]
            for name in ("alpha", "beta", "gamma"):
                child = children / name
                child.mkdir()
                (child / "SKILL.md").write_text(
                    f"---\nname: {name}\ndescription: {name} demo\n---\nbody {name}\n",
                    encoding="utf8",
                )
                lines += ["", f"## {name}", "", f"SKILL.md: `{child / 'SKILL.md'}`"]
            (router / "SKILL.md").write_text("\n".join(lines) + "\n", encoding="utf8")
        result = evidence.doctor(roots, [])
        rows = [r for r in result["details"] if r["name"] == "router"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["kind"], "router")
        self.assertEqual(result["counts"].get("router"), 1)
        self.assertEqual(result["review"], 0)

    def test_hook_read_not_execution_and_opt_in(self):
        event = dict(
            hook_event_name="PostToolUse",
            tool_name="Read",
            session_id="private-session",
            tool_use_id="call",
            tool_input={"file_path": str(self.a / "SKILL.md")},
            tool_response="private-response",
        )
        with patch.dict(os.environ, {"SKILLSECO_CAPTURE": "off"}):
            self.assertEqual(self.cli("hook")[0], 0)
        self.assertFalse(self.log.path.exists())
        with (
            patch.dict(os.environ, {"SKILLSECO_CAPTURE": "on"}),
            patch("sys.stdin", io.StringIO(json.dumps(event))),
        ):
            self.assertEqual(self.cli("hook")[0], 0)
        self.assertTrue(evidence.post_tool_use(self.log, event)["duplicate"])
        event.update(
            tool_name="Skill",
            tool_use_id="call2",
            tool_input={"skill": "sample", "args": "private-args"},
        )
        evidence.post_tool_use(self.log, event)
        rows = evidence.trace(self.log.events())["runs"]
        self.assertEqual(rows[0]["observed_invocations"], [])
        self.assertEqual(rows[1]["observed_invocations"], ["sample"])
        self.assertIsNone(rows[1]["outcome"])
        self.assertNotIn("private-", self.log.path.read_text(encoding="utf8"))

    def test_reported_invocation_and_correction(self):
        self.log.record("skill_invoked", "x", "reported", skill={"name": "sample"})
        self.log.record(
            "outcome_reported", "x", "reported", payload={"outcome": "success"}
        )
        self.log.record("correction", "x", "reported", payload={"outcome": "failure"})
        row = evidence.trace(self.log.events(), "x")["runs"][0]
        self.assertEqual(row["observed_invocations"], [])
        self.assertEqual(row["outcome"], "failure")
        self.assertEqual(row["contribution"], "unknown")
        self.assertEqual(self.cli("trace", "--run-id", "missing")[0], 2)

    def test_demo_gain_cannot_cancel_regression(self):
        result = bench.demo()
        self.assertEqual(
            result["trial"]["counts"], {"gain": 1, "regression": 1, "stable_pass": 1}
        )
        self.assertEqual(result["trial"]["retest"], ["spaces"])
        self.assertEqual(result["repair"]["verdict"], "all_pass")
        self.assertEqual(result["repair"]["follow_up"]["resolved"], ["spaces"])
        self.assertEqual(result["trial"]["suite"], result["repair"]["suite"])
        self.assertEqual(result["inventory"]["counts"], {"resources": 1})
        self.assertEqual(result["trace"]["runs"][0]["outcome"], "failure")

    def test_gate_and_private_traces(self):
        (self.b / "scripts/run.py").write_bytes(b"print(1)")
        suite = self.root / "cases.json"
        suite.write_text(json.dumps([self.case]), encoding="utf8")
        args = ["bench", self.a, self.b, suite, "--trust-scripts", "--record"]
        with patch.dict(os.environ, {"SKILLSECO_CAPTURE": "on"}):
            code, text, _ = self.cli(*args)
        self.assertEqual(code, 1)
        result = json.loads(text)
        self.assertEqual(result["verdict"], "regression")
        self.assertIn("&lt;check&gt;", review.report(result))
        self.assertNotIn("<check>", review.report(result))
        self.assertFalse(self.log.path.exists())
        code, traces, _ = self.cli("trace", "--bench")
        self.assertEqual(len(json.loads(traces)["runs"]), 2)
        self.assertNotIn("private-body", traces + text)
        self.assertNotIn(
            "private-body",
            (self.root / "bench-events.jsonl").read_text(encoding="utf8"),
        )
        with patch.dict(os.environ, {"SKILLSECO_CAPTURE": "off"}):
            self.assertFalse(json.loads(self.cli(*args)[1])["recorded"])

    def test_baseline_error_cannot_be_a_gain(self):
        (self.a / "scripts/run.py").write_bytes(b"raise RuntimeError()")
        result = bench.compare(self.a, self.b, [self.case])
        self.assertEqual(result["verdict"], "inconclusive")
        self.assertNotIn("gain", result["counts"])

    def test_recheck_rejects_suite_or_baseline_changes(self):
        saved = bench.compare(self.a, self.b, [self.case])
        with self.assertRaisesRegex(ValueError, "suite"):
            bench.compare(
                self.a, self.b, [dict(self.case, input="other")], previous=saved
            )
        saved["cases"][0]["before"]["status"] = "mismatch"
        result = bench.compare(self.a, self.b, [self.case], previous=saved)
        self.assertEqual(result["verdict"], "inconclusive")
        self.assertEqual(result["follow_up"]["baseline_drift"], ["<check>"])
        (self.a / "scripts/run.py").write_bytes(b"print(2)")
        with self.assertRaisesRegex(ValueError, "baseline"):
            bench.compare(self.a, self.b, [self.case], previous=saved)

    def test_invalid_cases_never_launch(self):
        with patch("subprocess.Popen") as spawn:
            for cases in ([], [self.case, self.case], [{}]):
                with self.assertRaises(ValueError):
                    bench.compare(self.a, self.b, cases)
            spawn.assert_not_called()

    def test_existing_html_preserved(self):
        path = self.root / "report.html"
        path.write_bytes(b"original")
        with patch("skillseco.bench.demo", return_value={}):
            self.assertEqual(self.cli("doctor", "--demo", "--html", path)[0], 2)
        self.assertEqual(path.read_bytes(), b"original")
