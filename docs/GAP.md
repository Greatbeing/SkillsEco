# Gap discovery / 技能缺口发现

`skillseco gap` is a **read-only** diagnosis: it reports capabilities that the
population's own evidence points at but cannot currently supply. It never
searches, installs, generates, edits or activates a skill. Every item carries
evidence, a severity and an actionable suggestion (`query` + `acceptance`);
acquisition stays behind the approval gate.

## Evidence sources

| kind | evidence | severity |
|---|---|---|
| `missing_reference` | an active skill's boundary text explicitly points at a skill name (`用 X` / `use X` / `→ /X` / `(X)`) that is absent from the registry | high |
| `inactive_reference` | the referenced skill exists but is stopped/retired/meta | medium |
| `missing_sequence_step` | an overlay `sequences` link references a skill absent from the active population | high |
| `inactive_sequence_step` | a sequence link references a non-active skill | medium |
| `missing_lineage_parent` / `inactive_lineage_parent` | an active skill declares a parent that is absent/non-active | low |
| `used_skill_absent` / `used_skill_inactive` | host usage JSON (`--usage`) reports active-state usage ≥ `--min-uses` of a skill that is absent or non-active here | high at ≥10 uses, else medium |
| `unmet_demand` | the ledger has selection events with an empty composition (the selector's own "no skill fits" signal), grouped by task | medium at ≥2 empty selections, else low |

Deliberately **not** reported: topology-only holes without demand evidence
(e.g. a sparse family or an isolated node), archived/stale host usage, and
ordinary hyphenated prose words. Precision is preferred over recall: a fake
gap costs more trust than a missed suggestion.

## Usage

```bash
# static analysis (broken references, sequence/lineage gaps, ledger demand)
skillseco gap

# include host usage evidence (e.g. Hermes)
skillseco gap --usage ~/AppData/Local/hermes/skills/.usage.json --min-uses 2

# markdown report to a file; summary JSON on stdout
skillseco gap --format md --out gap.md
```

Schema: `skillseco.gap/1`. Top-level `summary` has counts by kind/severity,
`gaps` is sorted high→low, and `approval_gate` states that nothing is applied
automatically. Task excerpts from ledger `unmet_demand` entries are local
report content (truncated to 160 chars, plus a task hash); review before
sharing a report.

## How it closes the loop

- Empty `select` results are already persisted as selection events; they show
  up as `unmet_demand` on the next `gap` run without any extra runtime hook.
- Suggested queries can be taken to a trusted skill source or authoring flow;
  candidates should enter through quarantine + evaluation rather than being
  activated directly (see `docs/ORGANIZE.md`, `docs/SELECTION_LOOP.md`).
- The command is intentionally deterministic and offline except for reading
  the optional usage JSON / ledger / overlay; no embedding calls are made.
