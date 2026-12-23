import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from skillseco.hub import (hub_description, render_hub, direct_by_credit,
                           hub_description_nonuniform, is_opaque)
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

def test_nonuniform_folds_suffix_family_and_glosses_opaque():
    skills = ([Skill(name=f"ljg-{w}", path="/x", description="认知技能")
               for w in ["paper", "book", "blind", "map"]]
              + [Skill(name=f"{w}-writing", path="/x", description="文风引擎")
                 for w in ["luxun", "yuhua", "mao", "sushi"]]
              + [Skill(name="cangjie", path="/x", description="仓颉 · 风格蒸馏。拆作者"),
                 Skill(name="code-review", path="/x", description="Review changes")])
    desc, info = hub_description_nonuniform(skills)
    assert len(desc.encode()) <= 1024
    assert "ljg-*(4):paper/book/blind/map" in desc
    assert "*-writing(4):luxun/yuhua/mao/sushi" in desc
    assert "cangjie:" in desc and "风格蒸馏" in desc
    assert is_opaque("cangjie") and not is_opaque("code-review")

def test_nonuniform_budget_at_scale():
    skills = [Skill(name=f"longfamily-skill-{i}", path="/x", description="d")
              for i in range(92)]
    desc, info = hub_description_nonuniform(skills)
    assert len(desc.encode()) <= 1024

def test_tier_label_human():
    skills = [Skill(name=f"longfamily-skill-{i}", path="/x", description="d") for i in range(92)]
    out = render_hub(skills)
    assert "family-folded names only" in out and "-2 chars" not in out
    assert "non-uniform" in render_hub(mk(5), nonuniform=True)
