import os
import time

from skillseco.negative import audit
from skillseco.registry import Skill


def mk(tmp_path, name, desc="does a thing", triggers=("thing",), age_days=0):
    p = tmp_path / f"{name}.md"
    p.write_text("x", encoding="utf-8")
    old = time.time() - age_days * 86400
    os.utime(p, (old, old))
    return Skill(name=name, path=str(p), description=desc,
                 trigger_description=desc, triggers=list(triggers))


def test_name_conflict_and_incomplete_and_stale(tmp_path):
    fresh = mk(tmp_path, "fresh")
    stale = mk(tmp_path, "stale", age_days=200)
    bare = mk(tmp_path, "bare", desc="", triggers=())
    out = audit([fresh, stale, bare], {"per_skill": {}},
                duplicates=[{"name": "fresh", "kept": "a", "ignored": "b"}])
    kinds = {(f["kind"], f.get("skill")) for f in out["findings"]}
    assert ("name_conflict", "fresh") in kinds
    assert ("stale_no_evidence", "stale") in kinds
    assert ("incomplete_contract", "bare") in kinds
    assert ("stale_no_evidence", "fresh") not in kinds


def test_stale_with_ledger_evidence_is_not_flagged(tmp_path):
    stale = mk(tmp_path, "used", age_days=200)
    out = audit([stale], {"per_skill": {"used": {"evidence": {"runs": 3}}}})
    assert out["findings"] == []


def test_audit_never_mutates_and_gates(tmp_path):
    s = mk(tmp_path, "x", age_days=999)
    out = audit([s], None)
    assert "proposals" in out["approval_gate"]
    assert s.status == "active"
