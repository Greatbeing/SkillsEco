# Population checkup (`skillseco checkup`)

One read-only health report for a skill population: a score, an issue
list, and the three fixes that matter most. The style-checkup idea,
applied to skills instead of text.

```bash
skillseco checkup                # JSON
skillseco checkup --format md    # human report
skillseco checkup --format md --out checkup.md
```

## Seven dimensions

Each dimension scores 0–100 by a published formula in
`src/skillseco/checkup.py` — no blended black box. Weights sum to 100.

| Dimension | Weight | What it measures |
|---|---|---|
| Contract completeness | 15 | trigger description + terms present; derived contracts discounted |
| Duplicates & conflicts | 15 | name conflicts, niche duplicates, near-duplicate watchlist |
| Staleness | 10 | untouched + zero ledger evidence (audit rule, 180d) |
| Credit distribution | 15 | gain/regression rates, top-3 concentration, negative credit |
| Niche coverage | 15 | family/role coverage, thin or missing roles, unclassified share, oversize activation cost |
| Toxicity suspicion | 15 | peel-toxicity flagged/suspects; **capped at 60 while the detector is unarmed** |
| Evidence supply | 15 | skills with runs / ≥3 runs, baseline coverage |

Evidence supply is its own dimension because Exp017–019 showed it is
the binding constraint: a population can look clean only because
nobody measured it. The toxicity cap makes that explicit — "no
suspects" with median runs < 5 or baseline coverage < 20% reports as
*detector unarmed*, never as clean.

## Guarantees

- Read-only: writes no ledger, organize state, or shadow log.
- Every suggested fix is a proposal behind the approval gate;
  checkup applies nothing.
- Reuses `negative.audit` and `organize.peel_toxicity`; it adds
  scoring and reporting, not a second detector.
