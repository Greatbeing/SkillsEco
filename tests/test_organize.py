"""Self-organization loop: toxicity posterior, cold layer, recall, cycle."""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from skillseco.ledger import Ledger
from skillseco.organize import (POLICY_VERSION, load_state, organize_cycle, peel_toxicity,
                                recall, regularized_beta,
                                shadow_release_gate, toxicity_posteriors)
from skillseco.registry import Skill


def votes():
    return [dict(ts=datetime.now(timezone.utc).isoformat(), policy_version=POLICY_VERSION,
                 proposal=dict(layer='L1', kind='toxicity', skill=str(i)),
                 adjudication='correct' if i < 6 else 'wrong') for i in range(10)]


def _skill(name, desc="Use when testing organize loop behavior."):
    return Skill(name=name, path=f"/nonexistent/{name}.md", description=desc,
                 trigger_description=desc, triggers=[], status="active",
                 description_source="derived", chars=500,
                 body="body " + name)


def _ev(comp, outcome, baseline=None):
    e = {"composition": comp, "outcome": outcome}
    if baseline:
        e["baseline_outcome"] = baseline
    return e



class TestOrganize(unittest.TestCase):
    def test_beta_cdf_sanity(self):
        assert regularized_beta(0.0, 2, 5) == 0.0
        assert regularized_beta(1.0, 2, 5) == 1.0
        assert abs(regularized_beta(0.5, 1, 1) - 0.5) < 1e-9
        assert regularized_beta(0.9, 2, 5) > regularized_beta(0.1, 2, 5)


    def test_toxicity_flags_repeat_regressor_not_mediocre(self):
        evs = []
        # poison: 8 solo runs, 6 regressions vs baseline
        for i in range(8):
            evs.append(_ev(["poison"], "failure", baseline="success")
                       if i < 6 else _ev(["poison"], "success"))
        # mediocre: many plain failures, no baseline -> credit only, no flag
        for i in range(10):
            evs.append(_ev(["mediocre"], "failure"))
        # good: successes across a wider population (base rate stays low)
        for i in range(60):
            evs.append(_ev([f"good{i % 12}"], "success"))
        tox = toxicity_posteriors(evs)
        assert tox["per_skill"]["poison"]["flagged"]
        assert not tox["per_skill"]["mediocre"]["flagged"]
        assert not tox["per_skill"]["good0"]["flagged"]


    def test_thin_evidence_shrinks(self):
        # one shared regression among 4 members: nobody flags on thin evidence
        evs = [_ev(["a", "b", "c", "d"], "negative_transfer")]
        evs += [_ev(["x"], "success") for _ in range(20)]
        tox = toxicity_posteriors(evs)
        assert not any(p["flagged"] for p in tox["per_skill"].values())
        assert tox["per_skill"]["a"]["runs"] == 1  # full-run rate denominator


    def test_cycle_end_to_end_cold_and_recall(self):
        tmp_path = Path(tempfile.mkdtemp())
        ledger = Ledger(tmp_path / "ledger.jsonl")
        for i in range(8):
            ledger.record(task=f"t{i}", composition=["poison"],
                          outcome="negative_transfer" if i < 6 else "success")
        for i in range(60):
            ledger.record(task=f"g{i}", composition=[f"good{i % 12}"],
                          outcome="success")
        skills = [_skill("poison"), _skill("quiet")] + [_skill(f"good{i}") for i in range(12)]
        state = tmp_path / "state.json"
        with self.assertRaisesRegex(ValueError, 'gate closed'):
            organize_cycle(skills, ledger, state_path=state, apply=True)
        assert not state.exists()
        (tmp_path / 'organize-shadow.jsonl').write_text('\n'.join(map(json.dumps, votes())), encoding='utf8')
        result = organize_cycle(skills, ledger, state_path=state,
                                capture_events=[], embedder=None, apply=True)
        assert result["newly_cold"] == ["poison"]
        assert result["tiers"]["cold"] == ["poison"]
        assert "poison" in result["hub_text"]  # cold section, still searchable
        assert load_state(state)["cold"]["poison"]["reason"] == "toxicity_posterior"
        # second cycle: state read back, no duplicate cold entry
        again = organize_cycle(skills, ledger, state_path=state,
                               capture_events=[], embedder=None, apply=True)
        assert again["newly_cold"] == [] and again["cycle"] == 2
        # recall is the reversibility contract
        out = recall(state, "poison")
        assert out["recalled"] == "poison" and out["cold_remaining"] == []
        # shadow mode writes nothing
        shadow_state = tmp_path / "shadow.json"
        organize_cycle(skills, ledger, state_path=shadow_state,
                       capture_events=[], embedder=None, apply=False)
        assert not shadow_state.exists()
        # cycle log appended beside state
        log = (tmp_path / "organize-cycles.jsonl").read_text().splitlines()
        assert len(log) == 2
        assert json.loads(log[0])["newly_cold"] == ["poison"]


    def test_realistic_sparse_ledger_does_not_flag(self):
        # failure=0, partial-heavy self-report: toxicity layer stays silent,
        # which is correct behavior, not a fault (Exp018 preregistration).
        evs = [_ev([f"s{i % 5}"], "success" if i % 3 else "partial")
               for i in range(47)]
        tox = toxicity_posteriors(evs)
        assert not any(p["flagged"] for p in tox["per_skill"].values())


    def test_peeling_unmasks_tail_toxic(self):
        # Exp019: head toxic contaminates tail toxic's rate_without;
        # single round flags only the head, peeling flags both.
        evs = [_ev(["poisonA"], "negative_transfer" if i < 48 else "success")
               for i in range(60)]
        evs += [_ev(["poisonB"], "negative_transfer" if i < 6 else "success")
                for i in range(8)]
        evs += [_ev([f"good{i % 10}"], "success") for i in range(40)]
        single = toxicity_posteriors(evs)
        assert single["per_skill"]["poisonA"]["flagged"]
        assert not single["per_skill"]["poisonB"]["flagged"]
        peeled = peel_toxicity(evs)
        assert peeled["flagged"] == ["poisonA", "poisonB"]
        assert [r["round"] for r in peeled["rounds"]] == [1, 2]

    def test_peeling_clean_population_flags_nobody(self):
        evs = [_ev([f"s{i % 8}"], "success" if i % 4 else "partial")
               for i in range(80)]
        assert peel_toxicity(evs)["flagged"] == []

    def test_shadow_logs_proposals_and_gate_needs_adjudication(self):
        tmp_path = Path(tempfile.mkdtemp())
        ledger = Ledger(tmp_path / "ledger.jsonl")
        for i in range(8):
            ledger.record(task=f"t{i}", composition=["poison"],
                          outcome="negative_transfer" if i < 6 else "success")
        for i in range(60):
            ledger.record(task=f"g{i}", composition=[f"good{i % 12}"],
                          outcome="success")
        skills = [_skill("poison")] + [_skill(f"good{i}") for i in range(12)]
        state = tmp_path / "state.json"
        result = organize_cycle(skills, ledger, state_path=state,
                                capture_events=[], embedder=None, apply=False)
        assert not state.exists()  # shadow never writes state
        shadow = Path(result["shadow_log"])
        lines = [json.loads(line) for line in shadow.read_text().splitlines()]
        assert any(line["proposal"].get("skill") == "poison" for line in lines)
        assert all(line["adjudication"] is None for line in lines)
        gate = shadow_release_gate(shadow)
        assert gate["adjudicated"] == 0
        assert gate["l1_automation_released"] is False  # silence != pass
        # adjudicate 10 proposals, 6 correct -> releases
        entries = votes()
        for invalid in [entries[:1] * 10, [dict(e, policy_version='old') for e in entries],
                        [dict(e, proposal=dict(e['proposal'], layer='L2')) for e in entries],
                        *[[dict(e, ts=t) for e in entries] for t in ('', '2001-01-01T00:00:00Z',
                          (datetime.now(timezone.utc)+timedelta(days=1)).isoformat())]]:
            shadow.write_text('\n'.join(map(json.dumps, invalid)), encoding='utf8')
            assert not shadow_release_gate(shadow)['l1_automation_released']
        shadow.write_text("\n".join(json.dumps(e) for e in entries) + "\n")
        gate = shadow_release_gate(shadow)
        assert gate["precision"] == 0.6 and gate["l1_automation_released"]


if __name__ == '__main__':
    unittest.main()


class TestShadowDedup(unittest.TestCase):
    def test_repeat_cycle_does_not_relog_same_proposal(self):
        tmp_path = Path(tempfile.mkdtemp())
        ledger = Ledger(tmp_path / "ledger.jsonl")
        for i in range(8):
            ledger.record(task=f"t{i}", composition=["poison"],
                          outcome="negative_transfer" if i < 6 else "success")
        for i in range(60):
            ledger.record(task=f"g{i}", composition=[f"good{i % 12}"],
                          outcome="success")
        skills = [_skill("poison")] + [_skill(f"good{i}") for i in range(12)]
        state = tmp_path / "state.json"
        r1 = organize_cycle(skills, ledger, state_path=state,
                            capture_events=[], embedder=None, apply=False)
        shadow = Path(r1["shadow_log"])
        n1 = len(shadow.read_text().splitlines())
        assert r1["shadow_proposals_logged"] == n1 > 0
        r2 = organize_cycle(skills, ledger, state_path=state,
                            capture_events=[], embedder=None, apply=False)
        assert r2["shadow_proposals_logged"] == 0
        assert r2["shadow_proposals_skipped_duplicate"] == n1
        assert len(shadow.read_text().splitlines()) == n1
        gate = shadow_release_gate(shadow)
        assert gate["proposals_logged"] == n1
        assert gate["proposals_logged_raw"] == n1
