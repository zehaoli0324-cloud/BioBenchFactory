# Paper Research Map Compiler

## Purpose

The Research Map is the mandatory scientific-dissection artifact that sits between a paper and opportunity mining.

**Do not mine benchmark questions directly from paper text.** First reconstruct the paper as a scientific project: questions, experiment purposes, designs, measurements, data processing, statistics, claims, data/code provenance, and the dependency chain between experiments.

## Why deterministic extraction is not enough

Fields such as `scientific_purpose`, `previous_uncertainty`, `what_it_proves`, and `what_it_does_not_prove` are semantic scientific judgments. `scripts/research_map.py` therefore extracts candidate evidence but leaves these fields `REVIEW_REQUIRED`. An agent or expert must resolve them against the source before strict validation.

The code is designed to prevent two failure modes:

1. skipping scientific dissection entirely;
2. treating a regex/keyword hit as certified scientific meaning.

## Required sequence

```text
paper/supplement text
        ↓
research_map.py extract
        ↓
research_map.json + review_queue.json
        ↓
agent/expert semantic review
        ↓
research_map.py validate --strict
        ↓
PASS
        ↓
stage0.py mine / mining.py
```

`stage0.py mine` refuses to run on a Research Map that fails strict validation.

## Core Research Map objects

- Scientific question: big question, specific hypotheses, operational questions.
- Experiment Cards: experiment category, purpose, why necessary, previous uncertainty, hypothesis, design, measurements, instruments, raw data types, processing, analysis, statistics, result, interpretation, proof limits, next question.
- Analysis Pipeline: raw input → processing → intermediate scientific quantity → analysis → conclusion.
- Statistics: unit of analysis, biological/technical replication, tests, multiple testing, uncertainty reporting, effect sizes.
- Data/Code Assets: accession, repository, raw/processed level, accessibility status.
- Claims: claim text/type and evidence/validation links.
- Experimental Chain: ordered scientific states and how one experiment motivates the next.

## Completion rule

A draft is **not** sufficient for opportunity mining. Strict validation requires scientific-purpose/proof-limit fields to be reviewed, the experiment chain to be reconstructed, and data provenance search to be explicitly completed (including a documented `no_public_data_found` outcome when appropriate).

## Limitations

- PDF-to-text extraction is outside this script. Feed parsed text/Markdown; the surrounding agent can read PDFs and create text evidence.
- Repository accession detection is high-precision but not exhaustive. If a paper does not print an accession in machine-readable text, the agent must search Data Availability/Code Availability and external links.
- Instrument/model extraction is heuristic. It records evidence for review; it is not a hardware ontology.
- The compiler does not infer causal validity. It creates an auditable scaffold for scientific review.


---

# 已知限制（P4 hardening #1）：双栏 PDF evidence anchoring

**问题**：pdftotext 对双栏论文会按行拼接左右栏，导致一个 experiment card 的 source snippet 混入两个不同科学实验的文本（实测：P001 EXP_046 的 snippet 同时含 Alu KO/3C-qPCR 和 variant-to-function mapping）。这会污染实验类型/measurement 判断，进而让 P4 从 contaminated node 扩题。

**影响链**：双栏混叠 → experiment_type/measurement 错 → archetype applicability 错 → seed 生成错。

**缓解建议（按优先级）**：
1. 用 pdftotext `-layout` + 检测列边界（每行两栏起始 x 坐标稳定则拆列）——PDF 层解决
2. evidence 窗口收窄：nearby_context 半径 1100 → 400-600 字符 + 句子边界裁剪
3. 实验卡构建时做"同一 snippet 内多实验主题检测"（如同时命中 3+ 个不相关 intervention type → 标 SPLIT_REQUIRED）

**当前状态**：已知未修。生成 seeds 前应对 major 卡的 source snippet 做人工抽查（v3 实测 EXP_046 已被污染）。
