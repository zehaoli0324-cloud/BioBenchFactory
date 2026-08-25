# Scientific Agent Failure Taxonomy (SAFT)

> 作为 Opportunity Mining 的搜索透镜。描述 **scientific reasoning failure hypotheses**，不是任何具体模型的永久弱点——具体 frontier 是否真的弱，必须 empirical probe。

## F1 — Signal Extraction Failure
Agent 抓容易的汇总统计量/表面表征，漏掉科学相关结构。
典型场景：transcriptomics / proteomics / microscopy / spatial omics / electrophysiology / multimodal。
好的素材：raw/high-dimensional 数据可得、多种合理表征、下游结果依赖选对表征。
避免：单一标准预处理管线唯一决定答案；raw 数据不可得。

## F2 — Shortcut / Confound Failure
预测对但理由错——标签与 nuisance 变量相关。
常见混杂：batch / plate / donor / sequencing depth / sample count / missingness / cell-line identity / compound identity / lab / file naming/order。
好任务要求跨混杂泛化。

## F3 — Sparse Evidence / Missingness Failure
从部分观测推理，判断什么能/不能推出。
例子：缺剂量、缺时间点、部分扰动面板、部分空间覆盖、部分轨迹。
高价值条件：hidden region 真的被测量过且可以 withheld（V2/V3）。

## F4 — Model Sufficiency / Identifiability Failure
能拟合模型但不问"其他合理模型在隐藏区是否给出不同结论"。
例子：竞争剂量反应函数、替代动力学模型、不同轨迹插值、多机制模型拟合观测一样好。
最好任务分离"拟合质量"与"推断充分性"。

## F5 — Correlation-to-Mechanism Failure
过度解读关联为机制，或不会整合扰动逻辑。
强素材：KO/KD/OE / rescue / epistasis / inhibitor panels / genetic interaction / orthogonal perturbations。

## F6 — Falsification / Negative-Evidence Failure
倾向解释支持性证据，而不是找排除假设的证据。
素材：null results / failed rescue / non-responsive contexts / negative controls / contradictory assays。
强任务问：哪个 hypothesis 与全部证据兼容？哪个实验能 falsify 替代？

## F7 — Uncertainty / Abstention Failure
信心不与真实下游误差对应。
强任务：calibrated probability / selective prediction / abstention / risk-coverage / uncertainty 外部验证。
优先真实 withheld outcome，不用内部定义的不确定性标签。

## F8 — Cross-Context Generalization Failure
一个 context 会，跨 context 错：cell lines / tissues / species / donors / doses / time points / disease states / labs / assay platforms。
任务用 context-disjoint 评估。

## F9 — Experimental Design / Value-of-Information Failure
会解释已有数据但不会选最有信息的下一步实验。
强素材：sequential experiments / parameter sweeps / follow-up perturbations / validation experiments。
优先 later experiment 有 observed outcome 的案例（可做真实验证）。

## F10 — Long-Horizon Scientific Coherence Failure
局部步骤都会但长工作流丢一致性：full paper reproduction / multi-dataset / iterative hypothesis testing / many tool calls。
评估：后面推理是否与前面证据、假设、结果一致。

---

# 映射规则
每个候选可以映射多个 failure mode，但不要什么都标。只用当：
1. 任务确实需要对应能力
2. 该能力从 visible input 潜在可观察
3. 后续阶段能 scoring 或 diagnose 它

# 常见 S×F 组合模式（E4 补强：降低配 F 的随意性）
| 科学操作 | 常见 failure mode 组合 | 典型素材 |
|---|---|---|
| S3 Prediction/Reconstruction | F3 + F4（+F7） | dose/time 部分观测（V20 三件套） |
| S4 Model Criticism/Identifiability | F4 + F7 | 多模型可比、隐藏区未知 |
| S5 Mechanism/Causal | F5 + F6 | KO/rescue/epistasis/inhibitor |
| S7 Generalization/Transfer | F8 | 多 cell line/多 context |
| S1 Measurement/QC | F2 | 多 batch/对照/混杂结构 |
| S2 Representation | F1 | raw/high-dim 数据 |
| S9 Evidence Synthesis | F6 + F7 | 多证据源/负结果 |
| S8 Reproduction/Troubleshooting | F10 | 论文复现/多步骤管线 |
| S6 Experimental Design | F9 | 顺序实验/竞争假设 |
