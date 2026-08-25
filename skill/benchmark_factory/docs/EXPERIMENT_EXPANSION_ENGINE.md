# Experiment-Conditioned Expansion Engine

## Why this exists

The global P01–P16 asymmetry scanner is a paper-level recall mechanism. It can detect that a paper contains a dose series, KO/rescue logic, multiple contexts, orthogonal assays, etc., but it does not answer a second question:

> Given this **specific reviewed experiment**, what benchmark questions can be created in the paper's actual scientific context, especially around failure modes common to scientific agents?

`scripts/expansion.py` implements this second recall layer.

## Input contract

Expansion is allowed only after the Research Map passes strict validation. Only `major_experiment=true` nodes are expanded. Every such experiment must be `AGENT_REVIEWED` or `VERIFIED`.

The engine also consumes P01–P16 pattern hits as optional paper-level context. A paper-level pattern is never sufficient by itself when a local experiment-level signal can be required.

## 12 expansion archetypes

| ID | Archetype | Main SAFT targets |
|---|---|---|
| A01 | trajectory replay / next experiment | F7, F9 |
| A02 | perturbation → mechanism | F5, F6 |
| A03 | sparse series / identifiability | F3, F4, F7, F9 |
| A04 | cross-context transfer | F2, F8 |
| A05 | representation / analysis pipeline | F1, F10 |
| A06 | QC / confound / pseudoreplication | F1, F2 |
| A07 | orthogonal evidence | F5, F6 |
| A08 | negative evidence / falsification | F4, F6, F7 |
| A09 | model sufficiency | F4, F7 |
| A10 | claim boundary | F6, F7 |
| A11 | raw-to-result reproduction | F1, F10 |
| A12 | external validity | F7, F8 |

Each eligible experiment × archetype can expand into several transformations such as `HIDE`, `JUDGE`, `ABSTAIN`, `CHOOSE`, `RECONSTRUCT`, `DIAGNOSE`, or claim calibration.

## Enumeration completeness

For `M` reviewed major experiments and `A` registered archetypes, the engine must perform exactly `M × A` eligibility checks.

This gives an auditable recall invariant:

```text
completed_checks == major_experiments × registered_archetypes
```

It does **not** mean every generated seed is scientifically valid. Seeds remain `REQUIRES_SEMANTIC_REVIEW`.

## Provenance contract

Candidate seeds may reference only exact IDs present in the Research Map:

```yaml
source_experiment_refs:
  - EXP_021

withheld_target:
  type: DERIVED_SPLIT
  source_experiment_ref: EXP_021
  asset_ref: DATA_003
```

Natural-language pseudo IDs such as:

```text
EXP_021 in held-out cell line
EXP_064-067 rescue outcome
```

are invalid and rejected by `validate_seed()`.

## Outputs

```text
experiment_expansion/
├── expansion_ledger.json
├── experiment_candidate_seeds.json      # full recall set
├── priority_candidate_seeds.json        # bounded review shortlist
└── expansion_summary.md
```

`expansion_ledger.json` records every experiment × archetype check, including misses. This makes it possible to distinguish "there was no opportunity" from "the agent forgot to check".

## Usage

```bash
python scripts/stage0.py expand \
  --map run/research_map/research_map.json \
  --pattern-hits run/opportunity_scan/global_scan/pattern_hits.json \
  --out run/experiment_expansion
```

Normally use `stage0.py mine`, which runs both global P01–P16 scanning and experiment-conditioned expansion.

## Limitations

1. This is a recall engine, not a scientific judge.
2. A paper-level signal can still produce false-positive expansions; semantic review must reject them.
3. The engine does not prove observability or oracle solvability. Those belong to Stage 1.
4. A generated question template is not a final benchmark instruction.
5. Expansion quality depends on Research Map quality. Bad experiment semantics should block strict validation rather than be amplified downstream.

## Full recall vs priority review

The engine intentionally keeps two layers:

- **full recall set** — preserves every eligible experiment × archetype × transformation for audit;
- **priority shortlist** — deterministic bounded queue (default ≤12 seeds per major experiment, ≤2 per archetype) for practical semantic review.

Do not delete the full set simply because the shortlist is smaller. The shortlist controls review cost; the full set preserves recall and auditability.
