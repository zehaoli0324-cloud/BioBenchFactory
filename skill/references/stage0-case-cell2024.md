# Stage 0 实战案例：Cell 2024 in vivo Perturb-seq（2026-08-24）

第一次完整执行 Stage 0（Opportunity Mining）的案例。论文：Zheng et al., "Massively parallel in vivo Perturb-seq reveals cell-type-specific transcriptional networks in cortical development", Cell 187, 3236–3248, 2024（DOI 10.1016/j.cell.2024.04.050）。

## 材料结构（Evidence Graph 摘要）

- 平台：AAV 快速起效（86 载体筛选 → AAV-SCH9）+ hypPB 转座子（Figure 1-3）
- 数据：GSE249416；50,075 细胞（QC 后，5 replicates），11,471 高质量单扰动细胞，14 细胞类型
- 筛选：Foxg1/Nr2f1/Tbr1/Tcf4 × 3 gRNA + 4 对照（NT/ST）；E14.5 注射 → P7 分析
- 发现：Foxg1 LOF → L6-CT 亚群 3 增加 1.8-24.4 倍、L6-IT 减少 9.9 倍、杂交细胞状态（L6-CT-c3 表达 Tcerg1l/Lhx2/Nkd1）
- 天然隐藏结构：细胞类型 / gRNA / replicate / 基因 四层都可 hide

## Qualification 结果：6/6 通过（但非顶级素材）

has_raw_observations ✅ / has_recoverable_target ✅ / has_independent_validation ⚠️ 部分（多 gRNA 互证 + 已知文献，无独立队列）/ has_atomic_units ✅ / has_sufficient_variation ✅ / provenance_clear ✅

## 不对称扫描产出 6 个候选

**⚠️ 2026-08-24 重打分修正：引入 opportunity-scoring-rubric.md 后，原直觉打分系统性高估。下面分数是 v1（直觉）→ v2（rubric 判据）对比。**

1. gRNA 一致性外推（给 2 个 gRNA 结果预测第 3 个）：80 STRONG → **61 WEAK**
   rubric 扣分点：truth 未验证可得性（16→12，论文表格只能算 reproducible target 上沿，升 V3 需重算且未验证）；frontier-gap 高估（12→8，其实只有一个 nontrivial judgment）；scalability 高估（9→6，独立单位是 gene×cell type 组合不是 gRNA 组合）；observability 高估（12→9，gRNA 变异性使信号偏弱）
2. 细胞类型特异效应预测（L6-CT → L5-IT/L6-IT，5 reps 可 hidden）：81 STRONG → **67 PROMISING**
   rubric 扣分点：truth 14 封顶（withheld replicate 重算可行但未验证可得性）；feasibility 低（2-3，GEO 下载+聚类+注释+replicate 拆分工程量大）；observability 是 prior 不确定（10）
3. DEG 细胞类型特异性（L6-CT DEG 是否在 L5-IT 复现）→ 76 → **63 WEAK**（truth 只到 V6 author analysis，9-12 分段）
4. 杂交亚群识别（找表达混合 marker 的异常亚群）→ 71 → **65 WEAK**（V5 curated 9-12；naive 聚类+marker 5-6；feasibility 2）
5. 炎症混杂 vs 效应（hypPB 表达增强 vs GFAP/IBA1 胶质增生）→ 62 WEAK（不变，truth 弱）
6. AAV 表达时间外推（24h/48h → 7d/21d）→ 64 → **55 REJECT**（scientific importance 8 封顶：平台验证）

**修正后结论：这篇论文没有 STRONG 候选，最强 67 PROMISING。原"STRONG 级素材"判定是直觉高估。**

教训：直觉打分系统性高估 10-20 分。rubric 分段判据强制暴露：truth 可得性未验证、独立单位高估、frontier-gap 高估。工厂要挑剔，不产垃圾。

## 关键教训

1. **V 轴 truth 可得性决定打分上限**：论文报告的表格只能到 V6（author analysis）；想升 V3（withheld replicate 重算）必须能下载 GSE249416 并分 replicate 重算细胞类型比例。这篇论文最强候选只有 STRONG（80-81）没有 PRIME（90+），瓶颈就是 truth 质量。Stage 0 输出的下一步永远是"truth 数据可得性验证"。
2. **平台开发类内容造题价值低**：Figure 1-3（AAV 筛选、转座子验证）全部低价值——barcode 丰度比较、表达倍数 naive 就能做；价值集中在 Figure 4（Perturb-seq 生物发现）。不对称扫描要聚焦"科学决策点"而非"技术验证点"。
3. **多 gRNA/多 replicate 结构是天然 hide 素材**：gRNA 变异性是论文明确讨论的真实问题（同基因不同 gRNA 趋势相似显著性不同）——"给部分 gRNA 预测其余"直接命中 F4（model sufficiency：单 gRNA 能否代表基因效应）。
4. **对照比例结构要利用**：NT/ST 对照（3,316 细胞）提供负基线，可造"对照 vs 扰动判别"或 QC 类题。

## 对比 L1000 V20

V20 是 PRIME 级素材（真实 6 剂量全轨迹可 hidden，V2 天然成立）；这篇是 STRONG 级。差异核心在"隐藏-验证"结构的直接性——L1000 的 withheld dose 是论文实验设计的一部分，Perturb-seq 需要自己设计 withhold（replicate/gRNA 拆分）且依赖重算。
