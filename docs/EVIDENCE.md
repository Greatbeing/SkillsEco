# Reproduce a skill change / 技能变更验收

Run from a checkout with `python -m pip install .` or install the preview wheel.
All examples work without an embedding service. On Windows use a fresh output filename each time.

## 1 · Inventory / 盘点

```bash
skillseco doctor --demo --html review.html
skillseco --roots ./global --roots ./project doctor --paths
```

The demo runs three synthetic versions, preserves the original baseline and reruns every case. No persistent events. The second command compares each same-name copy to the first scanned copy. Categories: same directory and file (`alias`), generated forwarding stubs (`redirect`), generated skill-router indexes (`router`), identical covered files, CRLF-only, manifest differences, resource-only differences, unreadable. `redirect` and `router` entries are layout pointers rather than competing copies and do not count toward `review`. The version digest covers `SKILL.md`, `scripts/`, `assets/`, `references/` excluding Python caches. Other files, dependencies and external services are outside the digest. Linked resources are unsupported. Inspect unknowns and warnings manually.

`observed_by_manifest` counts host observations matching name and manifest bytes; copies with equal manifests share these counts. `observed_by_bundle` requires a matching full digest. Neither proves which path the host resolved. `--paths` exposes local paths. Names and relative resource filenames can also be sensitive.

## 2 · Observe / 追踪

Optional Claude Code command hook example. Merge into the existing `hooks` object after review. The CLI must be on the host PATH. Opt in in the host process with `SKILLSECO_CAPTURE=on`; unset it to stop. This adapter has synthetic event tests; validate the event shape against your host before relying on it.

```json
{"PostToolUse":[{"matcher":"Skill|Read","hooks":[{"type":"command","command":"skillseco hook"}]}]}
```

`skillseco hook` accepts one PostToolUse JSON event on stdin. A successful `Read` of an absolute SKILL.md path records a read and the manifest digest at hook time (possibly a partial read). `Skill` records a tool invocation by name. The adapter deliberately leaves the invocation version unknown when the host omits it. Each tool call has its own hashed ID; read and invocation are not joined by timing. No automatic judgment of completion. No prompts, raw paths, arguments or tool results are retained by this adapter. It rejects duplicates through a verified `.ids` sidecar index; the JSONL log remains the source of truth and rebuilds the sidecar if missing or corrupt. Rotate large logs offline. Treat events as local assertions, not authenticated attestations. The same command also accepts a normalized host event (`event_type`, `run_id`, optional `source`/`skill`/`task`/`task_type`/`host`/`payload`) from non-Claude adapters, with the same opt-in and redaction rules.

```bash
skillseco trace
skillseco trace --run-id RUN_ID
skillseco capture --event outcome_reported --run-id RUN_ID --source reported --outcome partial
```

Use the same ledger directory for related commands. Trace distinguishes observed calls from self-reports and applies corrections to the displayed outcome. Only runs linked to an actual selection can enter the selection ledger via `capture-sync`. Keep unrelated projects in separate directories.

## 3 · Paired checks / 同题对照

Prepare two trusted skill folders with the same `name` in SKILL.md frontmatter and a self-contained `scripts/run.py` reading UTF-8 stdin and writing UTF-8 stdout. Example case file `cases.json`:

```json
[{"id":"spaces","input":"  tea  ","expected":"tea\n"},
 {"id":"case","input":"Tea","expected":"tea\n"},
 {"id":"unicode","input":"Straße","expected":"strasse\n"}]
```

```bash
skillseco bench old candidate cases.json --trust-scripts --record --save trial.json --html trial.html
skillseco trace --bench
skillseco bench old fixed cases.json --trust-scripts --previous trial.json --save repair.json --html repair.html
```

**Only run code you trust.** Separate temporary working directories and Python isolated mode are not a sandbox. Scripts retain the user's file and network privileges. Do not run untrusted PR code on a privileged runner. The per-case timeout applies to the direct child. Use small, bounded output. Cases run once per version with alternating order. Exit 0 and exact output (CRLF normalized) are required. Timings include interpreter startup. The test checks executable behavior; it does not measure prompt quality, routing or model performance.

`bench` exit **0**: all candidate cases pass with usable controls; **1**: regression, remaining failure or inconclusive result; **2**: usage, input or I/O error. Capture exit 1 for diagnostics while preserving a failing CI check. A gain never cancels a regression. `--previous` verifies a local saved report's baseline, suite, Python version, platform and timeout. Baseline outcome drift blocks repair claims. Pin external dependencies and environment separately. Saved reports are trusted local inputs and include case IDs and digests. Use opaque case IDs. `--record` writes only to `bench-events.jsonl`, separate from live captures; explicit `SKILLSECO_CAPTURE=off` wins. No task text or stdout is persisted by the runner.

## 4 · Decision boundaries / 证据边界

Legacy reports retain their historical scoring. `breed` now requires distinct tasks with linked non-seed controls, matching model and harness, and a control missing at least one member. This screens candidates for review; proving synergy still requires individual ablations. Shadow proposals use a separate gate described in [ORGANIZE.md](ORGANIZE.md).

中文速查：先用 `doctor` 核对同名副本，再用 `trace` 检查读取、调用和结果来源。宿主未给出版本时保留未知。`bench` 只适用于可信、自包含的 Python 技能脚本，执行环境没有安全沙箱。用 `--save` 保存首轮结果，修复后沿用原基线和同一批用例，用 `--previous` 复测。若基线表现漂移，则暂停认定修复。退出码 0 表示这批候选用例全部通过，1 表示退化、仍失败或证据不充分，2 表示参数、文件或输入错误。宿主调用与离线样例分开保存，离线成绩不进入生产账本。
