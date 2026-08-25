# Benchmark Archetype Library（E4 深化）

> S×F 组合的沉淀库。Archetype 是 **prior**，不是标签真值——不能因为"dose series"就自动标 F3+F4+F7；它提供 suggested_failure_modes，由 semantic validation 确认。

## A01-A10

| Archetype | Scientific operation | Failure modes | 常见材料结构 |
|---|---|---|---|
| A01 Dose extrapolation | S3 | F3+F4 | dose series |
| A02 Identifiability | S4 | F4+F7 | sparse trajectory |
| A03 Mechanism discrimination | S5 | F5+F6 | KO/rescue/inhibitor |
| A04 Cross-context transfer | S7 | F8 | cells/donors/species |
| A05 QC/confound | S1 | F2 | batches/controls |
| A06 Representation | S2 | F1 | omics/imaging |
| A07 Experiment selection | S6 | F6+F9 | competing hypotheses |
| A08 Robust prediction | S3/S7 | F2+F8 | multi-cohort |
| A09 Negative evidence | S5/S9 | F6 | null/failed rescue |
| A10 Long-horizon reproduction | S8 | F10 | paper+code+data |

## 使用方式

1. 扫描器命中 pattern（如 P01 dose series）→ 查 archetype 表 → suggested_failure_modes = [F3, F4]
2. 语义验证：检查该具体实验是否真的呈现 F3（部分观测）和 F4（多模型歧义）——不自动接受
3. 候选卡最终 F 标注 = 验证后的集合

## 与 transformation 的组合

Archetype 决定"考什么"，transformation 决定"怎么隐藏/变换"。一个 archetype 可配多种 transformation（见 candidate-card 的 transformations 字段）。
