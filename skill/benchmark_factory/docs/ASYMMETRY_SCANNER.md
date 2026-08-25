# Stage-0 Asymmetry Scanner

## Purpose

`mining.py` converts the Stage-0 asymmetry table from a reading guide into an auditable enumeration step.

It is deliberately **recall-first**. Its job is to guarantee that every registered asymmetry family is checked and that evidence for each hit is preserved. It does **not** decide that a hit is scientifically valid or difficult enough to become a benchmark.

## Three-layer design

1. **Evidence extraction** — ingest paper/supplement text and, when available, an LLM-extracted Evidence Graph JSON.
2. **Pattern detection** — run all 16 registered detectors, including semantic synonyms, numeric-series heuristics, co-occurrence tests, and graph signals.
3. **Transformation expansion** — expand each hit into candidate transformation seeds such as `hide_high_dose`, `hide_rescue_outcome`, or `hold_out_cell_line`.

The LLM/expert enters only after this deterministic enumeration and must review every generated seed.

## Required outputs

- `pattern_hits.json`: hit/miss plus evidence spans for every detector.
- `coverage_ledger.json`: must report `checked_patterns == registered_patterns` and `coverage_complete == true`.
- `candidate_seeds.json`: transformation seeds requiring semantic review.
- `scan_summary.md`: compact human-readable ledger.

## Coverage invariant

A Stage-0 scan is incomplete unless every registered detector ran. A paper with zero hits still has a valid scan if all 16 patterns were explicitly checked.

This solves the recall problem that arises when an agent reads a paper and simply forgets to consider parameter sweeps, ablations, orthogonal assays, supplementary analyses, or other less salient structures.

## What the scanner may use

The scanner may use:

- explicit terminology;
- synonym families;
- concentration and time units;
- repeated numeric values;
- local co-occurrence windows;
- a structured Evidence Graph extracted separately;
- source provenance.

## What the scanner must not do

It must not:

- assign benchmark truth;
- claim a task is observable;
- choose final thresholds;
- use frontier scores;
- treat every lexical hit as a valid scientific decision;
- manufacture independent units by splitting one experiment into many near-duplicates.

## Why not pure regex

Many scientific structures are semantic: knockout can be expressed as `KO`, `loss-of-function`, `CRISPR deletion`, or genotype notation; dose series can be stated as a concentration range or dilution series. The implementation therefore combines several weak signals and optionally structured graph evidence. Regex is only one signal source.

## Recommended command

```bash
python scripts/mining.py \
  --text paper.txt supplement.txt \
  --evidence-graph evidence_graph.json \
  --out stage0_scan/
```

## Semantic review contract

Every seed should be reviewed against five questions:

1. Is the detected pattern a real scientific decision in this study?
2. Which experimental unit can be hidden without destroying observability?
3. What later/independent evidence can serve as truth?
4. What trivial or metadata shortcut could solve it?
5. Is it genuinely distinct from other seeds from the same scientific unit?

Only after this review should seeds become Candidate Cards and enter hard-gate scoring.
