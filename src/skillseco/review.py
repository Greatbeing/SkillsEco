"""Portable, script-free review reports. No task bodies or process output."""

from html import escape


def report(data):
    is_demo = data.get("synthetic", False)
    runs = [data["trial"], data["repair"]] if is_demo else [data]
    parts = [
        """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SkillsEco · 版本验收</title><style>
*{box-sizing:border-box}body{margin:0;background:#f6f6ef;color:#172e2b;font:16px/1.65 system-ui,sans-serif}
main{max-width:970px;margin:auto;padding:4vw 5vw}header,section{border-top:2px solid;padding:20px 0}
header,footer,small,code{font:13px/1.7 monospace;overflow-wrap:anywhere}header{letter-spacing:.08em}
h1{font:600 clamp(32px,5vw,60px)/1.2 system-ui;margin:35px 0 15px;overflow-wrap:anywhere}
h2{margin:5px 0;font-size:23px}section{margin-top:30px;background:#fff;padding:24px;border-radius:2px}
table{border-collapse:collapse;width:100%;font-size:14px}th,td{border-bottom:1px solid #dce4df;text-align:left;padding:12px 4px;overflow-wrap:anywhere}th{color:#60726c}
.regression,.inconclusive,.stable_failure{color:#aa3418;font-weight:650}.gain,.stable_pass{color:#006e57}
footer{margin-top:30px}p{max-width:680px}details{margin-top:14px}summary{cursor:pointer}
@media(max-width:550px){section{padding:12px}table{font-size:12px;table-layout:fixed}}
</style><main><header>SKILLSECO &nbsp; / &nbsp; PAIRED CHECKS &nbsp; · &nbsp; OFFLINE</header>"""
    ]
    if is_demo:
        parts.append(
            "<h1>描述没变，脚本变了。</h1><p>合成示例 · 两份 normalize 的 SKILL.md 完全相同。"
            "新版修好了德语大小写转换，却保留了本该去掉的首尾空格。用原基线复测修复版，检查两个要求能否同时满足。</p>"
        )
    else:
        parts.append(
            f"<h1>{escape(data['skill'])}</h1><p>本地脚本验收 · 每个用例在两个独立临时目录中分别运行。</p>"
        )
    labels = {
        "regression": "退化",
        "gain": "改善",
        "stable_failure": "仍失败",
        "stable_pass": "保持通过",
        "inconclusive": "证据不足",
    }
    for i, run in enumerate(runs):
        versions = run["versions"]
        heading = ("候选版本", "修复后复测")[i] if is_demo else "版本对照"
        parts.append(
            f"<section><small>0{i + 1} / {escape(run['verdict'].upper())}</small><h2>{heading}</h2>"
            f"<code>{versions['before']['bundle'][:12]} → {versions['after']['bundle'][:12]}</code>"
            "<table><tr><th>用例</th><th>原版</th><th>新版</th><th>变化</th></tr>"
        )
        for row in run["cases"]:
            parts.append(
                f"<tr><td>{escape(row['id'])}</td><td>{row['before']['status']}</td>"
                f"<td>{row['after']['status']}</td><td class='{row['change']}'>{labels[row['change']]}</td></tr>"
            )
        action = (
            "复核并重跑：" + escape(", ".join(run["retest"]))
            if run["retest"]
            else "本组用例全部通过。"
        )
        follow = run.get("follow_up")
        if follow:
            if follow["baseline_drift"]:
                action = "基线结果发生变化，暂停判定：" + escape(
                    ", ".join(follow["baseline_drift"])
                )
            elif follow["resolved"]:
                action += " 已修复：" + escape(", ".join(follow["resolved"]))
        parts.append(
            f"</table><p>{action}</p><details><summary>查看执行依据</summary><code>Python {run['python']} / {run['platform']}<br>suite {run['suite']}<br>"
        )
        for row in run["cases"]:
            for side in ("before", "after"):
                record = row[side]
                parts.append(
                    f"{escape(row['id'])} · {record['run_id']} · {record['ms']} ms<br>"
                )
        parts.append("</code></details></section>")
    parts.append(
        "<footer>判据：退出码为 0，标准输出与预期逐字节一致（统一 CRLF）。结果只适用于本组脚本用例。未测量模型调用或实际用户收益。</footer></main></html>"
    )
    return "".join(parts)
