# BioBench Factory

**An executable pipeline for turning real scientific papers and data workflows into auditable AI-for-Science benchmark candidates.**

> **Core idea:** a paper is not a question bank. It is a completed scientific discovery trajectory that can be replayed under controlled information constraints.

```text
Paper + Supplement + Data / Code
        ↓
Paper Research Map
        ↓
Research Track + Data-Science Track
        ↓
Raw task hypotheses
        ↓
Seed → Candidate Materialization
        ↓
Truth / Observability / Difficulty Audit
        ↓
Stage-1 empirical validation
        ↓
Freeze
        ↓
Frontier evaluation
```

BioBench Factory replaces hand-authoring with a repeatable factory: what was extracted, what was searched, what could be compiled into a task, why other opportunities were blocked, what truth supports each candidate, and which conclusions remain provisional — all auditable.

---

## Why this project exists

One practical question motivated it: **which parts of a successful scientific benchmark design are reusable beyond a single task, and how can those principles be turned into a batch authoring pipeline?**

The pipeline enforces a set of transferable constraints:

1. **Observability before difficulty** — do not define a hard task until the allowed evidence plausibly contains signal for the requested decision.
2. **Independent, non-circular truth** — the heuristic used to solve a task cannot also be the evidence that defines its correctness.
3. **Oracle–naive separation** — there should be an honest expert solution route while simple shortcuts remain insufficient.
4. **Behavioral verification** — scientific tasks may require calibration, abstention, robustness, selective validity, or external validity in addition to raw accuracy.
5. **Outcome-blind construction** — masking, splitting, quotas, and assignment must not depend on the hidden outcome.
6. **Freeze before frontier evaluation** — frontier failures diagnose a frozen task; they should not be used to silently retune the same benchmark version.

---

## The pipeline

### Stage 0 — Opportunity mining (this package's first step)

The system separates four problems that are easy to conflate:

1. **Did we understand the research?** A Paper Research Map reconstructs questions, hypotheses, claims, experiments, measurements, raw data, analyses, context axes (dose, time, cell type, donor, platform), validation evidence, and relations between experiments and claims.

2. **Did we search enough of the paper?** Two parallel mining tracks generate raw task hypotheses — not finished benchmarks:
   - **AI for Research:** mechanism, falsification, identifiability, uncertainty, experimental design, generalization, claim boundaries.
   - **AI for Data Analysis:** reconstruction, representation, QC, statistics, model adequacy, missing data, robustness, reproduction, multi-stage workflows.

3. **Can a hypothesis be compiled into a real task?** A candidate must bind:

   ```text
   replay point
   + visible evidence
   + scientific decision
   + withheld target
   + independent truth
   + honest oracle route
   ```

   A raw seed that lacks one of these receives an explicit readiness state (e.g. `NEEDS_RELATION_BINDING`, `NEEDS_DATA_BINDING`) rather than being silently rejected.

4. **Is the resulting task scientifically difficult for a real reason?** Scientificity and difficulty are audited separately, with task-specific difficulty profiles so a mechanism task is not judged by the same capability mix as an identifiability or data-analysis task.

> **A score cannot outrun its evidence.**

### Stage 1 — Validation & production (20 steps)

Material qualification → task contract → unit & target → observability gate → early naive probe → truth stack → instance compiler → confound + leakage → metric contract → metric attack → oracle family → formal naive census → threshold preregistration → invariants → portfolio audit → double freeze.

### Stage 2 — Evaluation

Official frontier run → diagnosis → claims → catalog + release.

---

## Key contracts

- **Three constitutions:** (1) no hidden outcome in construction; (2) no self-referential validity; (3) no post-frontier redesign within a version.
- **Scientific invariants:** no weak `EXPERIMENT_INTERPRETATION` fallback when real truth is missing; no cross-experiment asset stealing; derived splits are outcome-blind; `AUTO_INFERRED` relation ≠ reviewed relation; `READY_FOR_GATE` ≠ `GATE_PASS`; every generated seed has an explicit disposition; no post-frontier redesign within a frozen version.
- **Candidate self-attacks:** cookbook reduction, domain-strip, lookup, volume, hidden-information, naive-baseline, and scientific-consequence attacks are applied to high-scoring candidates rather than trusting them automatically.
- **Five authoring primitives** (composable): Hide, Corrupt, Shift, Rank, Abstain.
- **Five truth types:** exact, numeric, ranking, set, and withheld empirical (most recommended).
- **Relation precision audit:** experiment relations are `AUTO_INFERRED` until semantically reviewed (`AGENT_REVIEWED`/`VERIFIED`); strong materializers only consume reviewed relations.

---

## Quick start

```bash
# 1. Build a draft Research Map
python3 skill/benchmark_factory/scripts/research_map.py extract \
  --text paper.txt supplement.txt \
  --paper-id paper_001 \
  --out run/rm

# 2. Resolve semantic-review fields against source evidence

# 3. Strict validation (a failed strict map blocks downstream mining by design)
python3 skill/benchmark_factory/scripts/research_map.py validate \
  --map run/rm/research_map.json \
  --strict

# 4. Run the Stage-0 dual-track pipeline
python3 skill/benchmark_factory/scripts/stage0.py mine \
  --map run/rm/research_map.json \
  --text paper.txt supplement.txt \
  --out run/stage0
```

---

## Current implementation

- Executable core: `skill/benchmark_factory/` — **16 scripts** covering research-map extraction and strict validation, provenance/typed-quantity parsing, global opportunity mining, experiment-conditioned expansion, Evidence Relation Graph construction with review states, research candidate materialization, data-science mining and materialization, opportunity accounting/readiness audits, task-specific difficulty profiles, scientific benchmark judging with score self-audit, calibration utilities, and batch Stage-0 orchestration.
- Regression suite: **56 tests passed**.
- End-to-end validated on three real biological papers (research map → scan → materialization → judge).
- The factory is a **Stage-0 authoring and auditing system**: it produces candidates with explicit readiness states, not validated benchmarks. Materialized candidates become validated benchmarks only after truth verification, empirical observability, naive baselines, leakage/confound attacks, oracle execution, verifier validation, freeze, and frontier evaluation.

---

## Repository map

```text
BioBenchFactory/
├── README.md                    # this file (English)
├── README.zh.md                 # Chinese overview
└── skill/
    ├── SKILL.md                 # authoring contracts & workflow (entry point)
    ├── benchmark_factory/       # executable source of truth
    │   ├── scripts/             # 16 scripts
    │   ├── schemas/
    │   ├── metrics/
    │   ├── metric_tests/
    │   ├── tests/               # 56 passed
    │   └── docs/                # module-level design READMEs
    ├── docs/                    # architecture, constitution, roadmap, Stage 0, pipeline, Research Map design
    └── references/              # rubric, SAFT failure modes, case studies, benchmark census
```

---

## Positioning

BioBench Factory is best understood as:

> **an executable pipeline for scientific benchmark opportunity mining, candidate compilation, and authoring audit**

rather than a finished autonomous task generator.

The broader research question is:

> **Can scientific benchmark authoring itself become a reproducible workflow whose search coverage, scientific assumptions, truth provenance, failure modes, and decisions are auditable?**
