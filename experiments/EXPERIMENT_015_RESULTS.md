# Experiment 015 results — hub two-level disclosure

Population 92 active skills, Exp012 holdout 40 tasks.

- Native flat resident: 20,498 chars.
- Hub resident: 980 bytes (4.8%), family-folded tier. **H1 passes.**
- Names alone: 1,578 bytes — Magpie's 1024 budget does not fit this
  population without family folding (new tier, population property,
  not tuned on tasks).
- **H2 not measurable with the preregistered proxy**: trigger-term
  overlap is zero for Chinese tasks against English skill names by
  construction (exposure proxy 0.0 is a proxy artifact, not a hub
  failure). Real exposure = does the model load the hub and pick gold;
  needs live-model test. Not claimed.
- Selector reference (Exp012): exposure 0.775 at ~3.2k activation chars.

Verdict: hub ships opt-in (`skillseco hub`). Directory survival proven;
trigger quality unproven — next test is live-model hub-load rate.
