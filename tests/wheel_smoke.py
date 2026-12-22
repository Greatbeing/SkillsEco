"""Install only the selected wheel in a fresh venv and exercise the installed CLI."""

import json
import os
import subprocess
import sys
import tempfile
import venv
from pathlib import Path


def main(wheel):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        env.pop("PYTHONHOME", None)
        env.update(PYTHONUTF8="1", PIP_DISABLE_PIP_VERSION_CHECK="1")
        venv.create(root / "env", with_pip=True)
        bin_dir = root / "env" / ("Scripts" if os.name == "nt" else "bin")

        def run(program, *args):
            executable = bin_dir / (program + (".exe" if os.name == "nt" else ""))
            return subprocess.check_output(
                [str(executable), *args], cwd=root, env=env, encoding="utf8"
            )

        run(
            "python",
            "-m",
            "pip",
            "install",
            "--no-index",
            "--no-deps",
            str(Path(wheel).resolve()),
        )
        version = run(
            "python",
            "-c",
            "import importlib.metadata as m;print(m.version('skillseco'))",
        ).strip()
        assert run("skillseco", "--version").strip() == "skillseco " + version
        commands = (
            "scan select record report policy network breed audit hub recall organize "
            "capture capture-sync capture-report doctor trace bench hook"
        ).split()
        for command in commands:
            run("skillseco", command, "--help")
        opts = [
            "--config",
            "empty.json",
            "--ledger",
            "logs/ledger.jsonl",
            "--roots",
            "empty",
        ]
        result = json.loads(
            run("skillseco", *opts, "doctor", "--demo", "--html", "report.html")
        )
        assert result["trial"]["verdict"] == "regression"
        assert result["repair"]["follow_up"]["resolved"] == ["spaces"]
        assert (root / "report.html").is_file()
        assert json.loads(run("skillseco", *opts, "doctor"))["unique_names"] == 0
        assert json.loads(run("skillseco", *opts, "trace"))["runs"] == []
        print(version, len(commands), "commands OK; regression -> verified repair")


if __name__ == "__main__":
    main(sys.argv[1])
