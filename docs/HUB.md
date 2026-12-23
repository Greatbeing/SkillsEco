# Hub skill — directory compression

Design borrowed from Magpie's skill router (researched 2026-12-22; design
only, Magpie not installed/depended on). Magpie's insight: routing need
not be a matching algorithm — compress the catalogue into one hub skill
(1024-byte description budget, 80/40/20/name tiers), let the model
choose. It sells directory survival, not selection accuracy.

SkillsEco implementation (`skillseco hub`, `src/skillseco/hub.py`):
- Tiered description degradation under a hard byte budget.
- **Family folding** (Exp015 addition): at 92 skills, names alone are
  1578 bytes > budget. Prefix families (>=3) fold to `ljg-*(26)`;
  members remain listed in the hub body. Result: 980 bytes resident vs
  20,498 native flat chars (4.8%).
- **Direct pinning by credit**: highest global-credit skills stay
  resident; long tail lives in the hub. Credit deciding residency is
  the selection loop's self-organization action.
- **Capture observation point**: hub load -> target skill load is a
  selection->fulfillment chain. Recording both as capture events
  (same run_id) gives harder completeness than opt-in self-report.
  Magpie does not do this accounting; it is SkillsEco's differentiation.

Exp015 results (`experiments/EXPERIMENT_015_RESULTS.md`): H1 passes
(980B, 4.8%). H2 exposure proxy is invalid cross-language (Chinese
tasks vs English names, zero term overlap by construction) — exposure
needs a live-model test, not claimed here. Hub ships opt-in.

- **Non-uniform budget** (`skillseco hub --nonuniform`, Exp016):
  uniform tiers waste bytes on descriptive names and starve opaque
  ones. Fold prefix/suffix families, restore family member tokens
  (identity the fold removed), gloss opaque individual names from
  their descriptions; descriptive names stay names-only.

Exp016 live-model trigger test (`experiments/EXPERIMENT_016_RESULTS.md`,
40 holdout tasks, gemini-2.5-flash, segment 1 only): uniform
pick==gold 0.425 @980B, non-uniform **0.700 @1024B**, native-flat
0.925 @33,013B. Pre-registered H1/H2 both pass. Uniform compression
loses precision mainly by folding away identity; the same bytes
spent non-uniformly close ~55% of the gap to native. Single model,
single run — bounds in the results file.

- **Tree hub** (`skillseco hub --tree-dir DIR`): for populations where
  even folded family labels exceed 1024 bytes, write `SKILL.md` with a
  bounded description listing as many shard labels as fit plus
  `shards/*.md` files. Every indexed skill appears in exactly one shard;
  direct-pinned skills appear only in the root. The local 254-active
  population produces 45 shards and a 632/1024-byte root description;
  tested up to 2,000 synthetic skills with the same bound. Trigger
  quality of the tree variant is not yet live-model tested, so the flat
  uniform/non-uniform hubs remain the defaults.
