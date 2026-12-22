import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from skillseco.hub import hub_description, render_hub, direct_by_credit
from skillseco.registry import Skill

def mk(n, desc="does a thing with triggers"):
    return [Skill(name=f"skill-{i}", path=f"/x/{i}", description=desc) for i in range(n)]

def test_budget_and_tiers():
    desc, tier = hub_description(mk(5))
    assert len(desc.encode()) <= 1024 and tier == 80

def test_family_folding_at_scale():
    skills = [Skill(name=f"longfamily-skill-{i}", path="/x", description="d") for i in range(92)]
    desc, tier = hub_description(skills)
    assert len(desc.encode()) <= 1024 and tier == -2 and "longfamily-*(92)" in desc

def test_render_and_direct():
    skills = mk(10)
    out = render_hub(skills, direct=["skill-1"])
    assert "skillseco-hub" in out and "Direct-pinned" in out
    assert direct_by_credit(skills, {"skill-2": 3.0, "skill-1": 1.0})[0] == "skill-2"
