"""Skill population checkup: one read-only health report.

The caifeng-style checkup, for a skill population instead of a text:
paste nothing, point it at the registry + ledger you already have, get
a score, an issue list, and the three fixes that matter most.

Seven dimensions, each 0-100 with a published formula (no blended
black box): contract completeness, duplicates/conflicts, staleness,
credit distribution, niche coverage, toxicity suspicion, evidence
supply. Evidence supply is a dimension of its own because Exp017-019
showed it is the binding constraint: a population can look clean
only because nobody measured it, and the toxicity dimension is
capped while the detector is unarmed (thin runs / no baselines) so
"no suspects" never reads as "clean".

Read-only by construction: it reuses negative.audit (proposals only)
and organize.peel_toxicity (pure posterior math); it writes no
ledger, state, or shadow log. Every fix it suggests still goes
through the approval gate.
"""
from __future__ import annotations

import os
import statistics
import time
from collections import Counter

from .ledger import is_seed
from .negative import audit as negative_audit
from .organize import MIN_EFFECTIVE_RUNS, peel_toxicity
from .registry import ROLES, pair_similarities

# dimension -> weight (sums to 100)
WEIGHTS = {
    "contract": 15,
    "duplicates": 15,
    "staleness": 10,
    "credit": 15,
    "niche_coverage": 15,
    "toxicity": 15,
    "evidence": 15,
}
LABELS = {
    "contract": "契约完整性",
    "duplicates": "重复与冲突",
    "staleness": "过期",
    "credit": "信用分布",
    "niche_coverage": "生态位覆盖",
    "toxicity": "毒性嫌疑",
    "evidence": "证据供给",
}
WATCH_SIMILARITY = 0.30      # near-duplicate watchlist floor
OVERSIZE_CHARS = 15000       # activation-cost outlier (full SKILL.md)
LEDGER_TARGET = 200          # Exp013: credit verdict needs ~200 entries


def _clamp(x: float) -> float:
    return round(max(0.0, min(100.0, x)), 1)


def _issue(severity, dimension, title, detail, fix):
    return {"severity": severity, "dimension": dimension,
            "title": title, "detail": detail, "fix": fix}


def checkup(skills: list, ledger, duplicates: list | None = None,
            embedder=None, now: float | None = None) -> dict:
    """Health-check the active population. Pure read; mutates nothing."""
    now = time.time() if now is None else now
    active = [s for s in skills if s.status == "active"]
    n = len(active)
    report = ledger.report()
    per_skill = report.get("per_skill", {}) or {}
    evaluations = ledger.evaluations()
    non_seed = [e for e in evaluations if not is_seed(e)]
    audit_out = negative_audit(skills, report, duplicates,
                               embedder=embedder, now=now)
    issues: list = []
    dims: dict = {}

    # ---- contract completeness -------------------------------------
    incomplete = [s.name for s in active if not s.contract_complete]
    derived = [s.name for s in active if s.description_source == "derived"]
    overlay_repaired = [s.name for s in active
                        if s.description_source in ("overlay", "overlay_append")]
    complete_rate = 1 - len(incomplete) / n if n else 0.0
    score = complete_rate * 100 - (len(derived) / n * 20 if n else 0)
    dims["contract"] = {
        "score": _clamp(score),
        "metrics": {"active": n, "complete": n - len(incomplete),
                    "incomplete": incomplete, "derived": derived,
                    "overlay_repaired": len(overlay_repaired)},
        "verdict": ("契约全完整" if not incomplete
                    else f"{len(incomplete)} 个技能契约不完整，无法按证据选择或否决"),
    }
    for name in incomplete:
        issues.append(_issue(
            "high", "contract", f"{name} 契约不完整",
            "缺触发描述或触发词，选择器看不见它、审计也否决不了它",
            "补 frontmatter 触发描述+触发词，或退役"))
    if derived:
        issues.append(_issue(
            "low", "contract", f"{len(derived)} 个技能契约靠推导",
            "、".join(derived) + " 的描述是 derived 推导而非自声明",
            "把推导描述写回 frontmatter 固化"))

    # ---- duplicates & conflicts ------------------------------------
    conflicts = [f for f in audit_out["findings"]
                 if f["kind"] == "name_conflict"]
    overlaps = [f for f in audit_out["findings"]
                if f["kind"] == "niche_duplicate"]
    watch = []
    if embedder is not None and n >= 2:
        floor = getattr(embedder, "niche_overlap", 0.45)
        watch = [p for p in pair_similarities(skills, embedder)
                 if WATCH_SIMILARITY <= p["similarity"] < floor]
    score = (100 - 30 * len(conflicts) - 20 * len(overlaps)
             - min(20, 5 * len(watch)))
    dims["duplicates"] = {
        "score": _clamp(score),
        "metrics": {"name_conflicts": conflicts, "niche_overlaps": overlaps,
                    "watch_pairs": watch},
        "verdict": (f"{len(overlaps)} 对生态位重复、{len(watch)} 对观察名单"
                    if overlaps or watch else "无重复生态位"),
    }
    for f in conflicts:
        issues.append(_issue(
            "high", "duplicates", f"{f['skill']} 名字冲突",
            "注册表静默保留第一个，另一个永远选不到",
            "改名或删除一份"))
    for f in overlaps:
        issues.append(_issue(
            "medium", "duplicates",
            f"{f['a']} × {f['b']} 生态位重复（相似度 {f['similarity']}）",
            "两个技能抢同一触发面，选择器只能靠运气分",
            "合并，或把触发描述差异化到不同场景"))
    for p in watch:
        issues.append(_issue(
            "low", "duplicates",
            f"{p['a']} × {p['b']} 接近重复（相似度 {p['similarity']}）",
            "未过重复线，但触发面已明显重叠",
            "差异化触发描述，或确认是家族内的有意分工"))

    # ---- staleness --------------------------------------------------
    stale = [f for f in audit_out["findings"]
             if f["kind"] == "stale_no_evidence"]
    ages = []
    for s in active:
        try:
            ages.append((now - os.path.getmtime(s.path)) / 86400)
        except OSError:
            pass
    never_run = [s.name for s in active
                 if (per_skill.get(s.name) or {}).get("runs", 0) == 0]
    score = 100 - (len(stale) / n * 100 if n else 0)
    dims["staleness"] = {
        "score": _clamp(score),
        "metrics": {"stale_no_evidence": [f["skill"] for f in stale],
                    "age_days_median": round(statistics.median(ages)) if ages else None,
                    "age_days_max": round(max(ages)) if ages else None,
                    "never_run": len(never_run)},
        "verdict": (f"{len(stale)} 个过期且无证据" if stale
                    else "无过期技能（种群还年轻，或维护勤）"),
    }
    for f in stale:
        issues.append(_issue(
            "medium", "staleness", f"{f['skill']} 过期无证据",
            f"{f['age_days']} 天未改动、账本零运行",
            "退役候选：走审批门确认后 retire"))

    # ---- credit distribution ---------------------------------------
    credits = {name: ev.get("credit", 0.0)
               for name, ev in per_skill.items()
               if name in {s.name for s in active}}
    positive = sorted((c for c in credits.values() if c > 0), reverse=True)
    top3_share = (sum(positive[:3]) / sum(positive)) if positive else 0.0
    negative = sorted(name for name, c in credits.items() if c < 0)
    gain_rate = report.get("gain_rate") or 0.0
    regression_rate = report.get("regression_rate") or 0.0
    score = 50 + 50 * (gain_rate - regression_rate)
    if top3_share > 0.5:
        score -= (top3_share - 0.5) * 40
    score -= min(15, 5 * len(negative))
    top_credit = sorted(credits.items(), key=lambda kv: -kv[1])[:5]
    dims["credit"] = {
        "score": _clamp(score),
        "metrics": {"gain_rate": gain_rate,
                    "regression_rate": regression_rate,
                    "top3_positive_share": round(top3_share, 3),
                    "negative_credit": negative,
                    "top": [{"skill": k, "credit": round(v, 2)}
                            for k, v in top_credit]},
        "verdict": (f"增益率 {gain_rate:.0%}、回归率 {regression_rate:.0%}；"
                    f"正信用前三占 {top3_share:.0%}"
                    + ("，信用高度集中（多半是证据稀疏而非真差距）"
                       if top3_share > 0.5 else "")),
    }
    for name in negative:
        issues.append(_issue(
            "medium", "credit", f"{name} 信用为负（{credits[name]:.2f}）",
            "账本里净负贡献；样本小，先看是不是毒性而非平庸",
            "查它的 regression 记录；确认有害走冷层/退役审批"))
    if top3_share > 0.6 and positive:
        issues.append(_issue(
            "low", "credit", "信用过度集中",
            f"前三技能占正信用 {top3_share:.0%}，其余技能证据太薄分不到信用",
            "不是砍头部，是给长尾补运行证据（见证据供给）"))

    # ---- niche coverage --------------------------------------------
    families = Counter(s.family for s in active)
    roles = Counter(s.role for s in active)
    expected_roles = [r for r in ROLES if r != "other"]
    thin_roles = [r for r in expected_roles if roles.get(r, 0) <= 2]
    missing_roles = [r for r in expected_roles if roles.get(r, 0) == 0]
    other_share = roles.get("other", 0) / n if n else 0.0
    top_family_share = (max(families.values()) / n) if families and n else 0.0
    score = 100 - other_share * 30 - 5 * len(thin_roles) \
        - 10 * len(missing_roles)
    if top_family_share > 0.4:
        score -= (top_family_share - 0.4) * 50
    oversize = sorted(({"skill": s.name, "chars": s.chars}
                       for s in active if s.chars > OVERSIZE_CHARS),
                      key=lambda d: -d["chars"])
    dims["niche_coverage"] = {
        "score": _clamp(score),
        "metrics": {"families": dict(families.most_common()),
                    "roles": dict(roles.most_common()),
                    "thin_roles": thin_roles,
                    "missing_roles": missing_roles,
                    "other_share": round(other_share, 3),
                    "oversize_activation": oversize,
                    "metadata_chars_total": sum(s.metadata_cost for s in active)},
        "verdict": ("家族 " + "、".join(f"{k} {v}" for k, v in
                                        families.most_common(3))
                    + f"；薄弱角色 {'、'.join(thin_roles) or '无'}"
                    + f"；未分类(other) {other_share:.0%}"),
    }
    if missing_roles:
        issues.append(_issue(
            "medium", "niche_coverage",
            f"角色缺位：{'、'.join(missing_roles)}",
            "流水线 frame→research→analyze→build/write→visual→verify→gate 有断点",
            "补技能或把现有技能的 role 标注纠正过来"))
    if other_share > 0.2:
        issues.append(_issue(
            "low", "niche_coverage", f"{other_share:.0%} 技能未分类（role=other）",
            "生态位图上是灰区，覆盖判断失真",
            "给 other 技能补 role/family 标注"))
    for o in oversize:
        issues.append(_issue(
            "low", "niche_coverage",
            f"{o['skill']} 激活成本过大（{o['chars']} 字符）",
            "一激活就吃掉大块上下文，预算内挤掉组合伙伴",
            "拆分 SKILL.md 或把参考材料移到按需加载文件"))

    # ---- toxicity suspicion ----------------------------------------
    peel = peel_toxicity(evaluations)
    flagged = peel["flagged"]
    suspects = sorted(
        ({"skill": name, "p_toxic": p["p_toxic"], "runs": p["runs"]}
         for name, p in peel["per_skill"].items()
         if p["p_toxic"] > 0.5 and name not in flagged),
        key=lambda d: -d["p_toxic"])
    with_baseline = [e for e in non_seed
                     if e.get("baseline_outcome") or e.get("baseline_run_id")]
    baseline_coverage = (len(with_baseline) / len(non_seed)
                         if non_seed else 0.0)
    runs_list = sorted(ev.get("runs", 0) for ev in per_skill.values()
                       if ev.get("runs", 0) > 0)
    median_runs = statistics.median(runs_list) if runs_list else 0
    armed = median_runs >= MIN_EFFECTIVE_RUNS and baseline_coverage >= 0.2
    score = 100 - 40 * len(flagged) - min(30, 10 * len(suspects))
    if not armed:
        score = min(score, 60)
    dims["toxicity"] = {
        "score": _clamp(score),
        "metrics": {"flagged": flagged, "suspects": suspects,
                    "base_regression_rate": peel["base_rate"],
                    "detector_armed": armed,
                    "median_runs": median_runs,
                    "baseline_coverage": round(baseline_coverage, 3)},
        "verdict": (f"检出毒性 {len(flagged)} 个" if flagged else
                    "无毒性嫌疑" + ("" if armed else
                                    "，但检测器未武装（中位运行 "
                                    f"{median_runs}、baseline 覆盖 "
                                    f"{baseline_coverage:.0%}）：无嫌疑≠干净")),
    }
    for name in flagged:
        issues.append(_issue(
            "high", "toxicity", f"{name} 毒性检出",
            "含它的运行 regression 率显著高于不含它（留一对比后验过线）",
            "organize 冷层降级（可召回）；L2 删除走审批门"))
    for s_ in suspects:
        issues.append(_issue(
            "medium", "toxicity",
            f"{s_['skill']} 毒性嫌疑（p={s_['p_toxic']}，{s_['runs']} 次运行）",
            "后验过半未过线，证据不足以定罪",
            "给它补带 baseline 的运行，别急着动它"))
    if not armed:
        issues.append(_issue(
            "high", "toxicity", "毒性检测器未武装",
            f"中位运行 {median_runs} 次（需 ≥{MIN_EFFECTIVE_RUNS}）、"
            f"baseline 覆盖 {baseline_coverage:.0%}（需 ≥20%）；"
            "Exp018/019 召回仅 ~9% 正是证据量瓶颈",
            "记账默认带 baseline；账本向 200 条攒"))

    # ---- evidence supply -------------------------------------------
    with_runs = [s.name for s in active
                 if (per_skill.get(s.name) or {}).get("runs", 0) >= 1]
    with_3 = [s.name for s in active
              if (per_skill.get(s.name) or {}).get("runs", 0) >= 3]
    share_runs = len(with_runs) / n if n else 0.0
    share_3 = len(with_3) / n if n else 0.0
    score = 40 * share_runs + 30 * share_3 + 30 * baseline_coverage
    dims["evidence"] = {
        "score": _clamp(score),
        "metrics": {"ledger_entries": len(evaluations),
                    "non_seed": len(non_seed),
                    "ledger_target": LEDGER_TARGET,
                    "skills_with_runs": len(with_runs),
                    "skills_with_3plus_runs": len(with_3),
                    "never_run": len(never_run),
                    "baseline_coverage": round(baseline_coverage, 3)},
        "verdict": (f"账本 {len(evaluations)}/{LEDGER_TARGET} 条；"
                    f"{len(with_runs)}/{n} 个技能有运行证据，"
                    f"{len(with_3)} 个 ≥3 次；baseline 覆盖 "
                    f"{baseline_coverage:.0%}"),
    }
    if share_runs < 0.5:
        issues.append(_issue(
            "high", "evidence",
            f"{len(never_run)}/{n} 个技能从未被记账运行",
            "没证据的技能信用为零、毒性测不出、自组织对它沉默",
            "capture 自动记账覆盖真实使用；别为凑数造假运行"))
    if len(evaluations) < LEDGER_TARGET:
        issues.append(_issue(
            "medium", "evidence",
            f"账本 {len(evaluations)}/{LEDGER_TARGET} 条",
            "Exp013 判据：≥200 条信用开/关差仍 ≤0 则回路命题降级",
            "持续记账，2027-01-05 两周检查看完整率"))

    overall = sum(dims[d]["score"] * WEIGHTS[d] for d in WEIGHTS) / 100
    grade = ("A" if overall >= 85 else "B" if overall >= 70
             else "C" if overall >= 55 else "D")
    sev_rank = {"high": 0, "medium": 1, "low": 2}
    issues.sort(key=lambda i: (sev_rank[i["severity"]],
                               -WEIGHTS[i["dimension"]]))
    for d in dims:
        dims[d]["weight"] = WEIGHTS[d]
        dims[d]["label"] = LABELS[d]
    return {
        "population": {"total": len(skills), "active": n,
                       "stopped": sum(s.status == "stopped" for s in skills),
                       "meta": sum(s.status == "meta" for s in skills)},
        "overall_score": round(overall, 1),
        "grade": grade,
        "dimensions": dims,
        "issues": issues,
        "top_actions": issues[:3],
        "approval_gate": "checkup is read-only; every fix is a proposal "
                         "behind the approval gate",
    }


def render_markdown(result: dict, date: str = "") -> str:
    """Human report: score first, then dimensions, issues, top 3 fixes."""
    pop = result["population"]
    lines = [f"# 技能体检报告{(' · ' + date) if date else ''}", "",
             f"**总分 {result['overall_score']}（{result['grade']}）** · "
             f"种群 {pop['total']} 个（active {pop['active']}、"
             f"stopped {pop['stopped']}、meta {pop['meta']}）", "",
             "## 七维评分", "",
             "| 维度 | 分数 | 权重 | 判断 |", "|---|---|---|---|"]
    for key, dim in result["dimensions"].items():
        lines.append(f"| {dim['label']} | {dim['score']} | {dim['weight']} "
                     f"| {dim['verdict']} |")
    lines += ["", "## 缺的 3 个动作", ""]
    for i, a in enumerate(result["top_actions"], 1):
        lines.append(f"{i}. **{a['title']}**——{a['detail']}。"
                     f"修复：{a['fix']}。")
    lines += ["", f"## 问题清单（{len(result['issues'])} 条）", ""]
    sev = {"high": "🔴", "medium": "🟡", "low": "⚪"}
    for i in result["issues"]:
        lines.append(f"- {sev[i['severity']]} [{LABELS[i['dimension']]}] "
                     f"**{i['title']}**：{i['detail']}。修复：{i['fix']}。")
    lines += ["", "---",
              "体检只读：不写账本、不动种群；所有修复走审批门。"
              "评分公式见 `src/skillseco/checkup.py`，无黑箱合成。"]
    return "\n".join(lines) + "\n"
