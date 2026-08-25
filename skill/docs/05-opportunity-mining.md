# Stage 0 — Benchmark Opportunity Mining

> 2026-08-24。skill 的第一步：从论文 + 数据中寻找"值得考、能验证、frontier 又容易失败"的科学决策点。
> 这一阶段不产题，产 **Candidate Cards**。

## 总纲

> **论文不是题库。论文是一条已经执行过的 scientific search trajectory。**
> 作者已经帮你完成了：提出问题 → 做实验 A → 得到结果 → 排除解释 → 做实验 B → 验证 → 得出结论。
>
> Benchmark Factory 做的事情是：**在这条科学轨迹中选择一个时间点，把后面的真实世界结果隐藏起来，再问 Agent：仅凭此时可获得的信息，你能否做出正确的科学决策？**
>
> 统一概念：**Replaying scientific discovery under controlled information constraints.**

这也统一了 V20 的 withheld experiment / external validity / observability / freeze——它们不再是 L1000 里偶然的技巧，而是这个概念的具体实现。

## 为什么不是"读论文 → 生成 QA"

传统自动造题：Document → Question。
本 skill：Scientific Evidence → Scientific Decision → Capability Bottleneck → Verifiable Task。

关键在中间两步。论文里的"事实问答"（Figure 3 里 Gene X 上调了吗？）验证成本低但科学判断深度低，不能造 agent benchmark；只有"论文中某个时间点的科学决策"才是素材。

## 与 Material Qualification 的关系（澄清）

paste 蓝图（docs/06 步骤 0-1）叫 **Material Qualification**（被动检查：这份材料合不合格）；本蓝图把它升级为 **Opportunity Mining**（主动扫描：论文里哪里有值得造题的机会）。两者是同一阶段的演进关系：

```
Qualification（被动）: has_raw_observations? has_recoverable_target? ...
   ↓ 升级
Opportunity Mining（主动）: Evidence Graph → 不对称扫描 → 三轴标注 → 打分 → Candidate Card
```

Qualification 的六项检查是 Mining 的子步骤（Step 0.1 建图前先确认材料基本盘）；Mining 才是完整的 Stage 0。

## 三轴 Scientific Difficulty Map

拿这三轴扫描论文：

### 轴 1：Scientific Operation（S1-S9）——科学家在做什么

| ID | Operation | 科学家实际在做什么 |
|---|---|---|
| S1 | Measurement / QC | 判断数据、实验、样本是否可信 |
| S2 | Representation | 从高维原始数据提取科学信号 |
| S3 | Prediction / Reconstruction | 从部分观测恢复未知结果 |
| S4 | Model Criticism / Identifiability | 判断证据是否足够支持结论 |
| S5 | Mechanism / Causal Discrimination | 区分竞争机制和因果解释 |
| S6 | Experimental Design | 决定下一步做什么实验最有信息 |
| S7 | Generalization / Transfer | 跨剂量、时间、细胞、物种、实验体系 |
| S8 | Reproduction / Troubleshooting | 复现实验、代码、protocol，诊断失败 |
| S9 | Evidence Synthesis / Claims | 综合多证据，决定什么能说、什么不能说 |

### 轴 2：Failure Mode（F1-F10）——AI Scientist 最容易在哪里失败（SAFT）

> 重要：这些是 **scientific reasoning failure hypotheses**，不是"GPT-5.6 十大弱项"。具体 frontier 是否真的弱，必须 empirical probe。否则会过拟合今天的模型。

| ID | Failure Mode | 描述 | 适合素材 |
|---|---|---|---|
| F1 | Signal Extraction | 高维数据里抓错科学信号（RMS 替代 DE structure、平均亮度替代空间组织） | omics / imaging / spatial / proteomics / electrophysiology |
| F2 | Shortcut / Confound | 找到预测信号但不是科学信号（batch/plate/donor/sample count/compound identity/missingness） | 多 batch / 多 donor / 多 cell line 的数据 |
| F3 | Sparse Evidence / Missingness | 部分观测下不知道什么可以推出 | dose/time/condition 部分观测（L1000 所在类） |
| F4 | Model Sufficiency | 会拟合但不会怀疑模型（linear? Hill? spline? 观测区一样好但 hidden region 完全不同） | 多模型可比数据 |
| F5 | Correlation → Mechanism | 会发现 association 但不会区分机制 | KO / rescue / epistasis / inhibitor / orthogonal perturbation |
| F6 | Falsification / Negative Evidence | 解释证据而不主动找反证 | negative result / negative control / failed rescue / unexpected null |
| F7 | Uncertainty / Abstention | 会给答案但不知道什么时候不可靠 | calibrated abstention（V20 已成熟） |
| F8 | Cross-context Generalization | 一个 context 会，换 context 错 | same experiment in multiple contexts（自动进候选池） |
| F9 | Experimental Design / Value of Information | 会分析已有数据但不会选择最有价值的下一步实验 | 两个竞争 hypothesis + 可选实验集 |
| F10 | Long-horizon Coherence | 单步都会但几十步后研究逻辑漂移 | paper reproduction / multi-dataset / iterative hypothesis |

### 轴 3：Verification Source（V1-V7）——答案从哪里来

| 级别 | Source | 质量 |
|---|---|---|
| V1 | Prospective / independent experimental outcome | 最高 |
| V2 | Withheld experimental arm / condition | 高 |
| V3 | Independent replicate / cohort / context | 高 |
| V4 | Perturbation / rescue / epistasis outcome | 中高 |
| V5 | Curated expert annotation | 中 |
| V6 | Reproduction target / author analysis | 中低 |
| V7 | Deterministic derived truth | 最低（警惕"作者自定 heuristic 再让 agent 猜"） |

示例：给 dose 1-4 答 dose 5-6 = V2；给 control+KO 答 rescue = V4；给 raw data 答 author 分析 = V6。

## Stage 0 算法

```
输入: paper.pdf + supplement + dataset/ + metadata + code/（+ 可选外部数据）

Step 0.1  建立 Scientific Evidence Graph（实体/干预/context/测量/结果/对照/声称/验证）
Step 0.2  扫描"论文不对称性"（information asymmetry → 造题切入点）
Step 0.3  对每个切入点套三轴难度地图（S × F × V）
Step 0.4  Hard Gates（G1-G4，任一不过 → REJECT 或 DIAGNOSTIC ONLY）
Step 0.5  Opportunity Score（100 分制）
Step 0.6  输出 Candidate Cards（10-50 个/篇论文）
```

### Step 0.1 — Scientific Evidence Graph

把论文解析成实体关系图：

```
Entities: genes / proteins / compounds / cells / samples / conditions
Interventions: KO / KD / OE / drug / mutation
Contexts: dose / time / cell / species / disease
Measurements: RNA / protein / image / phenotype
Outcomes: growth / expression / localization / survival
Controls: positive / negative / rescue
Claims: causal / associative / predictive
Validation: independent experiment / replicate / orthogonal assay
```

最终形成链：perturbation → measurement → analysis → claim → validation

### Step 0.2 — 不对称性扫描（heuristic library）

好题几乎都来自 information asymmetry。这张表是 skill 最重要的 heuristic：

| 论文结构 | 自动想到的造题 |
|---|---|
| dose series | hidden-dose reconstruction / identifiability |
| time series | future-state prediction |
| multiple cell lines | cross-context generalization |
| train/validation cohort | OOD prediction |
| KO + rescue | mechanism discrimination |
| inhibitor panel | pathway identification |
| positive/negative controls | artifact/QC |
| replicates / batches | robustness |
| competing models | model criticism |
| orthogonal assays | evidence integration |
| failed/null experiment | falsification |
| prospective experiment | prediction |
| ablation | causal contribution |
| parameter sweep | experimental design |
| supplementary analysis | hidden analysis recovery |
| independent validation | external validity |

### Step 0.4 — Hard Gates（先于打分，任一 fail → REJECT）

| Gate | 问题 | 刻度 | 要求 |
|---|---|---|---|
| G1 Scientific Reality | 是不是真实科研决策？ | 0=人工谜题 1=与科学有关 2=数据分析步骤 3=真实 scientist decision | ≥3 |
| G2 Observable | 答案信息是否原则上存在于 visible input？ | 0=不可能 … 4=强 | ≥3 |
| G3 Verifiable | 有没有可靠答案？ | 0=没有 1=作者观点 2=heuristic 3=curated/reproduction 4=withheld observation 5=independent experimental validation | ≥3 |
| G4 Oracle Plausibility | 是否存在 honest solution path？ | 0=专家也无法 … 4=存在明确科学路径 | ≥3 |

### Step 0.5 — Opportunity Score（100 分）

**打分判据见 skill/references/opportunity-scoring-rubric.md（9 维度全部分段判据 + 引导问题）。禁止凭直觉打分——每个维度先看分段再落分。**

| 项目 | 权重 |
|---|---|
| Scientific importance | 15 |
| Truth quality | 20 |
| Observability | 15 |
| Frontier-gap prior | 15 |
| Naive resistance | 10 |
| Instance scalability | 10 |
| External validity potential | 5 |
| Leakage/confound resistance | 5 |
| Engineering feasibility | 5 |

**Frontier-gap prior 打分**（基于 F1-F10，不基于模型名）：
0 = lookup/arithmetic/standard pipeline；1 = single-step application；2 = two-step reasoning；
3 = 需要 1 个已知弱点（如 cross-context）；4 = 多个耦合弱点（model criticism + uncertainty）；
5 = 耦合科学判断且无法还原成固定 cookbook。L1000 V20 属于 4-5 档。

**Naive resistance 论文阶段预估计**：一个本科生 20 行 sklearn/scipy 能否做掉（majority/mean/correlation/NN/amplitude/linear/standard DE/standard clustering/metadata/sample count）？明显可以 → 0-1 分直接降级。

**Scalability**（独立科学单位数，不是切 patch 凑数）：0=1 case；1=<5；2=5-20；3=20-100；4=100-1000；5=>1000。

**决策档位**：90-100 PRIME（立即 prototype）/ 80-89 STRONG / 70-79 PROMISING（需 observability/naive probe）/ 55-69 WEAK（重新设计后考虑）/ <55 REJECT。任何 Hard Gate fail → REJECT（无论总分）。

### Step 0.6 — Candidate Card（输出物）

```yaml
candidate_id: paper23_c07
source: {paper: xxx, figure: Figure 4B, dataset: dose_response.csv}
scientific_decision: "Can the unobserved high-dose response be inferred reliably from low-dose measurements?"
scientific_operation: [prediction, identifiability]
failure_modes: [F3_sparse_evidence, F4_model_criticism, F7_uncertainty]
visible_evidence: [low_dose_response, replicate_variance]
hidden_target: [high_dose_response]
truth_source: {type: withheld_experiment, strength: 5}
candidate_transformation: {hide: [dose_5, dose_6]}
possible_oracle: "cross-model disagreement calibrated against historical withheld trajectories"
likely_naives: [linear_extrapolation, observed_range, slope, nearest_neighbor]
scores: {scientific_value: 5, observability: 4, truth_quality: 5, frontier_gap: 4,
         naive_resistance: 4, scalability: 5, external_validity: 5,
         leakage_resistance: 4, feasibility: 5}
opportunity_score: 91
decision: PRIME
```

后面的 Observability / Truth / Instance / Metrics 全部消费这张卡。

### 完整示例：一篇论文 → 4 个候选的判别过程

假想论文：Drug X，3 个细胞系，6 个剂量，RNA-seq + viability，KO target A，rescue target A，24h/48h。

**Candidate 1**：Observed dose 1-4 / Hidden dose 5-6 / 判断外推是否 justified
→ S3 Prediction + S4 Identifiability；F3/F4/F7；truth = withheld experiment（V2）→ 非常强

**Candidate 2**：Observed cell line A/B / Hidden cell line C / 预测 C 的响应
→ S7 Generalization；F8 Cross-context；truth = real C measurements（V2）→ 很强

**Candidate 3**：Observed Drug X phenotype + KO A phenotype + expression / Hidden rescue experiment / 选机制
→ S5 Mechanism Discrimination；F5 + F6；truth = rescue（V4）→ 非常强

**Candidate 4**：Observed RNA-seq / 找 differential genes
→ S2 Representation；但 naive DE pipeline 就做完了 → difficulty prior = low → **直接淘汰**

教学点：
- 同一篇论文产出多个**独立**候选，不是一篇一题
- Candidate 4 淘汰不是因为它"不科学"，而是因为它不满足乘法公式（科学价值 × frontier 弱点 ≈ 0）——naive 20 行代码能做掉
- Candidate 1/2/3 的 truth 分别来自 V2/V2/V4，质量不同，反映在 truth_quality 分上

## 漏斗（批量规模）

```
50 papers × 平均 20 candidate opportunities = 1000 candidate concepts
  → Stage 0 过滤 → 100 PRIME
  → observability + early naive probe → 30 real benchmark candidates
  → 完整管线 → 10-20 frozen tasks
```

## Stage 0 批量流程（E5 补强：单论文流程之外的调度）

单论文流程产 Candidate Cards 后，批量运行还需要：

1. **批次组织**：一次跑 N 篇论文（50），每篇独立目录 `stage0/<paper_id>/` 存五件套
2. **跨论文候选去重**：同一数据集/同一生物材料被多篇论文使用时，候选可能重复——用 source 的 dataset 字段建索引
3. **批次覆盖审计**：跑完一批后检查 S1-S9 和 F1-F10 的覆盖矩阵（哪篇论文贡献了哪些操作/失败模式），发现覆盖空洞 → 定向补论文
4. **批次级 summary**：汇总所有论文的 stage0_summary → 批次推荐清单（哪些候选进 Stage 1）
5. **与 20 步管线的 Stage 1 交接**：批次推荐清单 + 每张卡的 stage1_validation_plan 一起交给 Stage 1（docs/06）

## 输出五件套（每篇论文）

1. evidence_graph_summary.md
2. candidate_cards/*.yaml（templates/candidate-card.yaml）
3. candidate_ranking.csv
4. rejected_candidates.md（含各 gate 拒绝原因）
5. stage0_summary.md（candidate 数 / 各 gate 拒绝数 / 分数带分布 / S 与 F 覆盖 / 最强 truth 源 / top confound 风险 / 推荐进 Stage 1 的候选）

## Mandatory design principles（7 条，宪法扩展）

1. No observability, no blocker
2. No hidden outcome in construction
3. No self-referential validity
4. **No single-oracle lock-in**（verifier 不得依赖单一作者实现）
5. No post-frontier redesign within a frozen version
6. Claims follow evidence
7. **Difficulty must remain scientifically meaningful**（禁止靠收窄 tolerance / 隐藏必要信息 / 工具摩擦 / 格式陷阱 / 未文档化实现细节 / 针对某模型调参来加难——难度必须来自真实科学判断）

## Truth 可得性纪律（P3 补强）

Candidate Card 的 truth_source 必须含 availability_verified + verification_note。未验证可获取/可重算的 truth **不能支撑 PRIME/STRONG 判定**。Stage 0 输出的下一步动作永远是"truth 数据可得性验证"（实战教训：Cell 2024 案例最强候选只有 STRONG，瓶颈就是 truth 需下载 GSE249416 重算才能升 V3）。

## 与 V20 的关系

- V20 的 F3/F4/F7 已被实测（属未验证假设的 C 类，迁移时必须重新验证）
- V20 的 B1-B8 属于 Stage 1+（Opportunity Mining 之后的验证管线）
- V20 的经验证明 Stage 0 可行：L1000 材料本身蕴含的 asymmetry（6 剂量只给 3 个）就是 Step 0.2 扫描表的直接产物

## 相关引用（已核实）

- ScienceAgentBench（ICLR'25）：44 篇论文 102 任务 9 专家——"从论文反向挖任务"路线成立的证明
- DiscoveryBench（arXiv:2407.01725）：从论文真实发现工作流构造任务
- PaperBench（arXiv:2504.01848，OpenAI）：论文复现变成长程 agent 任务（8316 子任务，frontier 最好 21%）
- Kosmos（arXiv:2511.02824）：结构化 world model 维持 200+ rollouts 一致性——F10 的实证
- LAB-Bench（arXiv:2407.10362）：科研能力含文献/数据库/图表/protocol/序列，不只是知识问答
