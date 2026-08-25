# Scanner Precision Ledger（P3 评审补强）

> 长期统计每个 detector 的 precision/recall，跑 50 篇后识别"真正贡献 seeds 的 detector"vs"噪声制造器"。
> 原则：**不要为让 detector 看起来准确而疯狂收窄 regex**——代码管 recall（16/16 必跑），LLM semantic review 管 precision。第一次运行的误报是正常开发数据。

## 记录表（每篇论文运行后追加）

| Detector | hits | true scientific | precision | 误报模式 |
|---|---|---|---|---|
| P01 dose_series | 3 (P001/P002/P003) | 0 | 0% | "ChIP-seq"字样、选择浓度"2 mg/mL"被当剂量系列 |
| P02 time_series | 3 | 1 | 33% | "EPRI map construction"等 general 时间词 |
| P03 multiple_cell_lines | 3 | 3 | 100% | 无 |
| P04 donors/cohorts | 3 | 1 | 33% |  plasmid 插入等 |
| P05 KO+rescue | 1 (P001) | 1 | 100% | 无（P003 有 KO 无 rescue，未误报 ✅） |
| P06 perturbation_panel | 1 (P003) | 1 | 100% | 无 |
| P07 controls | 0 | — | — | **漏报**：P003 有 NT/ST 对照但 non-targeting/safe-targeting 未匹配 |
| P08 replicates/batches | 3 | 2 | 67% | 部分 general |
| P09 competing_models | 3 (P001/P002/P003) | 0 | 0% | "Model-based"、"Fiji/ThunderStorm"、"Model-based dimensionality reduction" |
| P10 orthogonal_assays | 1 (P002) | 0 | 0% | general |
| P11 failed/null | 3 | 1 | 33% | "failed to maintain" 等 |
| P12 prospective | 0 | — | — | 待观察 |
| P13 ablation | 2 | 1 | 50% | 部分 |
| P14 parameter_sweep | 0 | — | — | 待观察 |
| P15 supplementary | 3 | 0 | 0% | "Supplementary"字样 |
| P16 independent_validation | 0 | — | — | 待观察 |

## 第一批统计（3 篇，2026-08-24）

- 高价值 detector（≥50% precision 且真命中）：P03（cell lines 100%）、P05（KO+rescue 100%）、P06（perturbation panel 100%）
- 噪声制造器（0% precision）：P01（dose series 被 seq/mg 触发）、P09（competing models 被 model 字样触发）、P10、P15
- 需加同义词：P07（non-targeting/safe-targeting/negative control 等）

## 更新规则

每跑一批论文，追加本表。目标：50 篇后知道哪些 detector 值得保留、哪些要重写 regex、哪些降级为提示（不参与 seeds 生成）。
