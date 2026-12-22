# Experiment 015 preregistration — hub two-level disclosure

Date: 2026-12-22. Written before running.

Question: does Magpie-style directory compression (hub skill, 1024-byte
description budget, 80/40/20/name tiers) preserve gold-skill exposure on
the Exp012 holdout set while cutting resident catalogue cost vs native
flat listing — without a selection algorithm?

Arms (same 40 holdout tasks, real 92-skill population):
- NATIVE-FLAT: resident cost = sum of all name+description chars.
  Exposure proxy = gold present in catalogue (1.0 by construction;
  client truncation not modeled — stated limitation).
- HUB: resident cost = hub description bytes. Exposure proxy = gold name
  present in hub description AND gold summary retains >=1 trigger term
  overlapping the task (tier-dependent). Trigger-failure = gold absent
  or zero overlap.
- SELECTOR: Exp012 TUNED numbers (exposure 0.775) as reference only.

Criteria (fixed now):
- H1: hub resident bytes <= 1024 and <= 10% of native flat chars.
- H2: hub exposure proxy >= 0.85 (same bar Exp012 tuning failed).
- If H2 fails, hub ships as opt-in only and the failure mode (which tier,
  which tasks) is reported, not tuned away on this set.
