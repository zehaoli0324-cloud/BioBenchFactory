---
name: bio-benchmark-factory
description: 把真实科研材料自动编译成 agent 评测任务的流水线方法论（Benchmark Factory）。定位是"可规模化的造题管线"而非"大型 benchmark"——从真实数据自动生成实例 → 自动生成 ground truth → 自动验证任务质量 → 自动测 Agent。第一步是 Stage 0 Opportunity Mining（从论文+数据挖科学决策点，产 Candidate Cards），之后是 20 步五阶段验证管线。覆盖三轴难度地图（Scientific Operation × Failure Mode × Verification Source）、SAFT F1-F10、5 类造题 primitive、五件套 contract、五种 truth、question critic、contamination 防护、双 freeze。触发：造 agent 评测任务、批量造题、把论文/科研数据变成 benchmark、跨领域 benchmark 设计。
---

# Bio-Benchmark Factory

把"benchmark 作者手工造题"变成"真实科研材料 → 挖科学决策点 → 自动生成任务 → 自动生成 truth → 自动验证任务质量 → 自动测 Agent"的流水线。

与既有 skill 的分工：
- `terminal-bench-task-authoring`：单个 TBS 任务 authoring（合规、PR、review 流程）
- `scientific-benchmark-design`：难度架构理论（oracle 类型、anti-shortcut 套件）
- 本 skill：**可规模化的工厂管线**——Stage 0 挖题 + 批量产实例 + 质量门自动过滤

完整文档见本包 docs/：docs/05（Stage 0）、docs/06（20 步五阶段管线）、docs/08（Paper Research Map 设计）。

## 执行链（P3 已代码化，强制执行顺序）

```
Paper + Supplement
    ↓
research_map.py extract          # 自动抽取实验候选 + review_queue（REVIEW_REQUIRED 机制）
    ↓
Agent/expert 科学语义复核         # 补 scientific_purpose/what_it_proves/...（review_queue.json 驱动）
    ↓
research_map.py validate --strict  # 不过 → STOP（禁止 mining）
    ↓ PASS
stage0.py mine                    # P2 16/16 scanner → candidate seeds
    ↓
LLM semantic review → Hard Gates → Opportunity Score → Candidate Cards
```

**关键边界：代码不假装靠正则理解"为什么做实验"。** scientific_purpose / previous_uncertainty / what_it_does_not_prove 等字段只自动收集候选证据并标记 REVIEW_REQUIRED，必须由 Agent 基于论文确认。strict validate 故意难通过（41 实验 × 多字段 + chain + provenance），强制认真复核——这正是执行纪律。

**执行实操要点（三篇论文两轮批量测试沉淀）**：extract 粒度陷阱（每个 Figure 都标 major，只对 4-7 个真 major 填真实内容）、strict validate 必填字段清单（big_question/result/authors_interpretation/measurement.modalities/chain.action/provenance.searched 等）、data_assets 抓的是引用数据需手工补论文自己的 accession、先跑 extract 再人肉复核（v1 人肉漏掉 P001 的 rescue 实验）、打分必须用 rubric 禁止直觉（v1 高估 10-20 分）、G3 三态语义。

## 总纲（Stage 0 哲学）

> **论文不是题库。论文是一条已经执行过的 scientific search trajectory。**
> Benchmark Factory = 在这条轨迹中选择一个时间点，把后面的真实世界结果隐藏起来，再问 Agent：仅凭此时可获得的信息，你能否做出正确的科学决策？
>
> **Replaying scientific discovery under controlled information constraints.**

## 0. Stage 0 — Benchmark Opportunity Mining（skill 的第一步）

从论文 + 数据中寻找"值得考、能验证、frontier 又容易失败"的科学决策点。不产题，产 Candidate Cards（10-50 张/篇论文）。完整算法见项目 docs/05-opportunity-mining.md；打分判据见 references/opportunity-scoring-rubric.md；失败模式完整版见 references/saft.md；卡片模板见 templates/candidate-card.yaml。

### Step 0.1 Ingest paper + data
接受 paper PDF/文本、supplement、数据集、metadata、代码、可选独立验证数据。记录每个来源的 provenance。绝不静默混入无关数据。

### Step 0.2 Build Scientific Evidence Graph（P3：prerequisite，不是 optional）
**没有通过 completeness gate 的 Evidence Graph，不得进入扫描和候选生成。** schema 和 validation 见 benchmark_factory/docs/evidence-graph-schema.md。关键字段：
- entities / experimental_units / interventions / measurements / controls / comparisons / claims / validations
- **trajectory（新增）**：科研按什么逻辑顺序发生（R1, R2...）——replay_point 的 stage_id 来源

```python
def run_stage0(source):
    graph = build_evidence_graph(source)
    result = validate_evidence_graph(graph)
    if not result["pass"]:
        raise ValueError(f"EVIDENCE_GRAPH_INCOMPLETE: {result['checks']}")
    scan = run_asymmetry_scan(graph)
    candidates = expand_candidates(graph=graph, scan=scan)
    ...
```

completeness gate：≥1 experimental unit / ≥1 measurement / ≥1 comparison / ≥1 claim or outcome / trajectory length ≥2 / evidence has source location。失败 → EVIDENCE_GRAPH_INCOMPLETE，停止候选生成。

### Step 0.3 Identify scientific decision points
9 类决策（S1-S9）：Measurement/QC、Representation、Prediction/Reconstruction、Model Criticism/Identifiability、Mechanism/Causal Discrimination、Experimental Design、Generalization/Transfer、Reproduction/Troubleshooting、Evidence Synthesis/Claims。每个决策点问：决策前有什么信息？后来什么证据裁决了对错？那个证据能隐藏吗？可见证据原则上足够吗？答案能客观评分吗？常规算术/直接查询不算决策点。

### Step 0.4 Scan for information asymmetries
**用扫描器（scripts/mining.py，16/16 detector），不凭印象。** 设计、完成条件、已知误报/漏报模式见 references/ASYMMETRY_SCANNER.md——hit 必须逐条核验（重点 P09/P01 高频误报），误报在 semantic review 层过滤。
主动扫论文结构（完整表见 docs/05）：dose series→hidden-dose、time series→future-state、multiple cell lines→cross-context、KO+rescue→mechanism、perturbation panel→pathway、positive+negative controls→QC、replicates/batches→robustness、competing models→model criticism、orthogonal assays→evidence integration、failed experiment→falsification、prospective experiment→prediction、ablation→causal contribution、parameter sweep→experimental design、supplementary analysis→hidden analysis recovery、independent validation→external validity。
一篇论文产多个候选，不强制 one paper→one task。**数量纪律：rich paper 目标 10-50 候选；少于 5 必须说明为什么（材料限制或扫描不完整）。每个命中的 asymmetry 可以映射多个变换（Hide+Shift+Abstain 组合），不要一个结构只出一个题。**

### Step 0.5 Map to SAFT（F1-F10）
用 references/saft.md。每个候选标 1+ 个 failure mode 并写 rationale。重要：这些是 failure hypotheses，不是"GPT 弱项"；不得用"GPT 做不好"作为造题理由。

### Step 0.6 Identify verification source（V1-V7）
V1 prospective/independent experiment > V2 withheld arm > V3 independent replicate/cohort > V4 perturbation/rescue/epistasis > V5 curated annotation > V6 reproducible author analysis > V7 deterministic derived。记录 truth 是 experimental/curated/reproduced/derived/simulated/consensus 哪种。避免 self-referential truth。
**P3 补强：truth 必须标注 availability_verified + verification_note——没验证可获取/可重算的 truth 不能支撑 PRIME/STRONG。**

### Step 0.7 Apply hard gates（G1-G4）
G1 Scientific Reality ≥3 / G2 Observability Prior ≥3 / G3 Verifiability ≥3 / G4 Oracle Plausibility ≥3。任一 fail → REJECT 或 DIAGNOSTIC_ONLY。不得用提高总分救 failed gate。
**G3 是三态（P3 评审补强）：PASS = truth 位置已验证可访问；PROVISIONAL = 论文有 truth 源但可得性未验证（availability_verified=false 时禁止 PASS）；FAIL = 无非循环 truth 路径。** PROVISIONAL 卡允许进 Stage 1，但 Stage 1 第一步必须是验证 truth 可得性。

### Step 0.8 Score opportunity（100 分）
用 references/opportunity-scoring-rubric.md 的 9 维度分段判据（Scientific 15 / Truth 20 / Observability 15 / Gap 15 / Naive 10 / Scale 10 / Ext 5 / Leakage 5 / Feasibility 5）。**必须按分段判据打，禁止凭直觉。**
**frontier-gap 先评 0-5 语义档（E8）：0 lookup / 1 direct application / 2 multistep procedural / 3 single scientific weakness / 4 coupled weaknesses / 5 open-ended judgment；再 ×3 换算成 0-15 分**，不丢失蓝图语义。
**verification 用三轴（E6）：independence × causal_discriminativeness × directness（各 0-5），按 task type 加权**——mechanism 题 C 权重高（V=0.2I+0.5C+0.3D）、prediction 题 I 权重高（0.5I+0.1C+0.4D），不用固定 ordinal。
决策带：90-100 PRIME / 80-89 STRONG / 70-79 PROMISING / 55-69 WEAK / <55 REJECT。

### Step 0.9 Estimate naive resistance
检查 majority/mean/range/slope/correlation/NN/amplitude/standard DE/clustering/linear/metadata/missingness/batch/identity 能否做掉。Stage 0 是定性或便宜定量 probe（正式 census 在 Stage 1 步骤 12）。

### Step 0.10 Score scalability（独立科学单位）
0=1 case / 1=<5 / 2=5-20 / 3=20-100 / 4=100-1000 / 5=>1000。只数独立科学单位（compound×cell-line trajectory、patient episode、perturbation×context、donor×condition），不数"一张图切 1000 patch"。

### Step 0.11 Emit Candidate Cards
用 templates/candidate-card.yaml。必须含：source provenance、**scientific_replay contract（replay_after_steps/visible_evidence/unresolved_question/scientific_decision/withheld_future_evidence/validation_event_refs——No replay point → not a candidate）**、scientific decision、operation、failure modes（含 rationale）、archetype prior、unit、**transformations 组合列表**、truth source（**三个新字段：truth_independence / withheld_target_identifiability / data_availability_status**）、oracle route、likely naives、confound/leakage risks、hard gates 明细（**G3 三态 status**）、scores、stage0_decision（**含 SALVAGE 档**）、rejected 记录、stage1_validation_plan。禁止只给散文式建议。

**防泄漏纪律（P3 评审补强，P003_C01 教训）：held-out context 的 RAW data 必须完全隐藏**——train contexts = visible raw observations，held-out context = completely absent。禁止"所有 raw 可见、只藏作者分析结果"（agent 会自己跑 DE 得到答案，退化成 reproduction task）。scientific_replay.withheld_future_evidence 必须是 raw data（或不可见的实验），不是作者分析。

**withheld_target_identifiability 检查（P002_C01 教训）："有 withheld future" ≠ "有可预测 scientific truth"**——如果被隐藏的结果本身高度随机（如单条染色质轨迹的精确坐标），预测它是惩罚不可预测性；应 salvage 成预测分布/统计量（MSD 指数、diffusion 系数、confinement radius）。

### Transformation Exhaustion（E3 深化：Candidate Exhaustion 而非 Candidate Count）
不硬规定"每篇 ≥10 candidates"（诱导垃圾）。检查**变换覆盖度**：

```python
expected_seeds = sum(len(TRANSFORMATIONS[p.pattern_id]) for p in pattern_hits if p.hit)
coverage = generated_seeds / expected_seeds   # 要求 100%
```

每个命中的 pattern × 允许的 transformation family（Hide/Shift/Abstain/Choose-next/Model-criticize...）必须全部展开审查。最后只有 4 个有效候选完全 OK，但必须证明"不是忘了检查另外 20 个"。

### Stage 0 输出五件套（执行纪律：每一项都必须产出，禁止跳过）
1. evidence_graph_summary.md（Step 0.1 的产物——**必须先于候选生成产出**，证明扫描不是凭印象）
2. candidate_cards/*.yaml
3. candidate_ranking.csv
4. rejected_candidates.md（含每个候选被哪个 gate 拒绝及原因；gate fail 的候选不得进入后续）
5. stage0_summary.md（candidate 数、各 gate 拒绝数、各分数带分布、S/F 覆盖、最强 truth 源、top confound 风险、推荐进入 Stage 1 的候选）

### Stage 1 交接
只有 PRIME / STRONG / 选定 PROMISING 进入 Stage 1。不得跳过验证直接宣称完成。

## P3.1 — Research Map Truthfulness（2026-08-24 硬化）

修"提取虚高 + 状态机撒谎"五个问题：

1. **三级架构**：Evidence Node（EVD_xxx）→ clustering → Experiment Unit（EXP_xxx）。不再默认 `major_experiment=True`——改 `importance` 结构（central_claim_support / introduces_new_intervention / introduces_new_measurement / provides_validation）+ `major_experiment_score()` 规则 → PROPOSED_MAJOR → semantic 确认
2. **五级状态机**：AUTO_EXTRACTED → CLUSTERED → SEMANTICALLY_ENRICHED → REVIEWED → VERIFIED，ALLOWED_TRANSITIONS 禁止跳级；placeholder 值（"secondary experiment:" 前缀）永不触发 REVIEWED（is_placeholder() 校验）
3. **typed quantity**：CONCENTRATION/LENGTH/TIME 分类；nm ≠ nM 分大小写；dose 必须 dimension=CONCENTRATION + 上下文 cues（treated/exposed/incubated/dose/drug）才进 design.doses；长度单独进 design.lengths（成像尺度不混入剂量）
4. **claim_boundary 重构**（替代 what_it_proves/what_it_does_not_prove）：uncertainty_before / test_performed / observed_result / directly_supported_claim / unsupported_stronger_claims（带类型 CAUSAL_GAP/GENERALIZATION_GAP/...）/ uncertainty_after
5. **validation_report.json 独立**：research_map_hash + source_hashes + validator_version + status + timestamp；stage0.py assert hash 匹配 + status=PASS，report 与 artifact 永不漂移

## P4 — Experiment-conditioned Challenge Expansion（2026-08-24）

识别实验后在论文语境下扩题，解决"找到实验但挖不深"：

- 每个 Major Experiment 强制 F1-F10 全评估（10/10 assessed：applicable / not + reason）
- Compatibility Matrix（FAILURE_MODE_RULES：requires_any + transformations）防组合爆炸
- applicable 的 F 至少生成 1 seed（或 REJECTED_BECAUSE_NO_VALID_TRUTH）
- 产出 Candidate Family：一个实验 × 多个 failure mode × 多个 transformation
- 用法：`python3 scripts/challenge_expansion.py --map research_map.json --out expansion.json`
- 例：dose-response 实验（6 doses）→ F3 hide-dose + F4 model criticism + F7 abstention + F8 holdout-cell-line + F9 choose-next-dose 多个候选

## 执行陷阱速查

跑 Stage 0 真实论文前先读上方「执行陷阱速查」（9 个 Pitfall：major 虚高修正、strict 必填字段清单、data_assets 抓引用数据而非自有数据、先 extract 再人肉补、rubric 禁止凭直觉、G3 三态、状态机五级纪律、Python/CLI bug 模式、修复必须带验证测试）。

### Stage 0 完成条件（12 条——"跑完了"必须是机器可判定事实）
```
[1]  Evidence Graph exists
[2]  Evidence Graph validates（completeness gate 通过）
[3]  Scientific trajectory exists（trajectory length ≥2）
[4]  16/16 asymmetry detectors checked（mining.py coverage_complete）
[5]  Every hit expanded through transformation library（transformation coverage 100%）
[6]  Every candidate has replay_point（scientific_replay contract 完整）
[7]  Every candidate passes through G1-G4
[8]  accepted + rejected + diagnostic = all generated（无丢失）
[9]  Every accepted candidate has S/F mapping
[10] Every accepted candidate has verification assessment（三轴）
[11] Opportunity scores complete（9 维度 + total）
[12] Stage-0 audit report generated（五件套）
```

```python
def stage0_complete(run):
    assert run.evidence_graph.valid
    assert run.scan.coverage == 1.0
    assert run.transformation_coverage == 1.0
    all_candidates = len(run.accepted) + len(run.rejected) + len(run.diagnostic)
    assert all_candidates == len(run.generated)
    assert all(c.replay_point for c in run.generated)
    assert all(c.gates_complete for c in run.generated)
    return True
```

## 0.5 Mandatory design principles（7 条）

1. **No observability, no blocker**：能力不能从 visible input 在诚实分组/泛化测试下推断 → 降级 diagnostic-only
2. **No hidden outcome in construction**：sampling/masking/assignment/quota 不得依赖 target outcome / future frontier score / post-hoc difficulty
3. **No self-referential validity**：reference-model agreement ≠ real-world correctness；优先 withheld/independent 实验
4. **No single-oracle lock-in**：verifier 不得依赖单一作者实现；要多个合理 oracle 族
5. **No post-frontier redesign within a frozen version**：freeze 后 frontier 失败是测量；任何设计变化 = 新版本
6. **Claims follow evidence**：只能声称有 observable inputs + 对应 scoring blockers 的能力
7. **Difficulty must remain scientifically meaningful**：禁止靠收窄任意 tolerance、隐藏必要信息、加无关工具摩擦、格式陷阱、未文档化实现细节、针对某模型调参来加难。难度必须来自真实科学判断（不完整/混杂/噪声/多 context/模型歧义证据）。

## 1. 五类造题 primitive（可组合的最小操作）

| Primitive | 怎么造题 | 标准答案从哪来 | 测什么 |
|---|---|---|---|
| **Hide** | 隐藏真实数据一部分 | withheld measurement | 推断/外推 |
| **Corrupt** | 注入已知错误 | injection log（错误是你注入的，答案天然存在） | QC / debugging |
| **Shift** | 改变 condition/context | 真实另一 condition | 泛化 |
| **Rank** | 提供多个候选 | 实测 outcome | scientific decision |
| **Abstain** | 制造信息充分/不足实例 | identifiability criterion | uncertainty / calibrated abstention |

primitive 是组合子不是任务类型：Hide+Shift+Abstain = V20 高级版；Corrupt+Diagnose = 单细胞 pipeline 注入错误。

## 2. 编译器管线（v2：STAGE 0 + 20 步）

```
STAGE 0 — OPPORTUNITY DISCOVERY（见上）
STAGE 1 — VALIDATION & PRODUCTION（20 步，docs/06）
  1 Material Qualification → 2 Task Contract → 3 Unit & Target → 4 Observability Gate
  → 5 Early Naive Probe → 6 Truth Stack → 7 Instance Compiler → 8 Confound+Leakage
  → 9 Metric Contract → 10 Metric Attack → 11 Oracle Family → 12 Formal Naive Census
  → 13 Threshold Preregistration → 14 Invariants → 15 Portfolio Audit → 16 双 Freeze
STAGE 2 — EVALUATION
  17 Official Frontier → 18 Diagnosis → 19 Claims → 20 Catalog + Release
```

V20 验证过的主干（Observability → Truth → Metric semantics → Oracle/Naive sandwich → Preregister → Freeze → Frontier）**完全保留不动**。批量化增量：Material 开始、Task Contract+Unit+Capability 三层、Early Probe+Formal Census 两次、Confound+Leakage、Cross-Task Portfolio Audit、双 Freeze。

## 3. BenchmarkFamily 接口（新领域 = 新 plugin，不是硬塞代码）

```python
class BenchmarkFamily:
    def load_source(self): ...
    def generate_instance(self, seed): ...
    def build_truth(self, instance): ...
    def verify(self, prediction, truth): ...
    def oracle(self, instance): ...
    def baselines(self, instance): ...
    def validate_instance(self, instance): ...
```

用法：`generate(family="l1000_identifiability", n=10000, seed=42)`。

## 4. Family 五件套 contract（缺一不进 registry）

Generator（自动产新实例）/ Truth（程序可确定）/ Verifier（机器自动评分，确定性）/ Oracle（存在合法方法证明可解）/ Difficulty suite（trivial < domain < strong < frontier < oracle 梯度）。

## 5. 五种 truth 类型

1. Exact（mutation position=428）2. Numeric（EC50，tolerance）3. Ranking（drug A>C>B，NDCG/Spearman）4. Set（identified genes，P/R/F1）5. **Withheld empirical（最推荐）**：Agent 看不到 experiment B 但数据集中真实存在——prediction vs 真实 B。每个 truth 还要标 provenance（experimental/curated/derived/simulation/consensus）。

## 6. 造题 verifier（Question Critic——系统里最重要的部分）

10000 候选 → truth validity → leakage test → oracle solvability → naive shortcut → difficulty → stability → 4200 接受。V20 的 B1-B8 + oracle 11/11 + 17 invalid + L1-L7 anti-leak + 空档阈值就是完整实现，抄 V20 的。

## 7. 难度：测量而非"GPT 必须失败"

- 每 instance 存 naive/domain_baseline/frontier/oracle 分数，分层 Tier 1-5
- V20 的 A7-A12 Gates 是测量流程：公式+伪代码 → 3 独立 oracle → naive census → 阈值预注册 → 冻结 verifier → 第一次 frontier run。A12 后禁止 design→failure→redesign 循环
- 批量版允许 early prototype frontier（V0 侦察）但 official frontier 只能在 freeze 后

## 8. Contamination 防护

每 instance 记录 provenance（source_timestamp/hash/generator_version/seed/instance_hash/truth_hash/release_date）。公开 generator 不公开 private pool/seeds。每次评测 secret seed 生成新实例。参考 Search-Time Contamination（arXiv:2606.05241）。

## 9. 新 family 准入 spec.yaml

```yaml
domain: cell_biology
modality: microscopy_time_series
capabilities: [reconstruction, uncertainty]
source: {dataset: XXX, license: XXX}
generation: {primitive: mask, seedable: true}
truth: {type: empirical_withheld}
verification: {deterministic: true}
oracle: {required: true}
difficulty: {naive_baselines: 3, frontier_trials: 3}
```

## 10. V20 可规模化分界（迁移新领域时按 A/B/C 分类取舍）

- **A 类 V20 专属**（不可迁移）：L1000 数据通道、1249 queries、H4/H3 具体实现、B1-B8 公式与阈值、GPT trial 数值——换材料全部重写
- **B 类通用方法论**（可规模化 kernel，迁移保留）：三条宪法、No observability no blocker、matched control、指标语义验证、能力画像反向法、指标级联、Oracle-Naive Sandwich、空档阈值、freeze 状态机、claim ledger、benchmark_factory 包
- **C 类未验证假设**（迁移必须重新验证）：行为级 verifier 普适性、model-space disagreement 跨领域映射、外部效度基线、SAFT 中未实测的 F 类

## 11. 0→1 路线（按此顺序，不要跳）

1. L1000 V20 重构为第一个 plugin
2. domain-independent core（Instance/Truth/Prediction/Score/Trajectory）
3. 第二种 modality：microscopy（同 core 生成 matrix + image = 抽象成立）
4. 第三种：sequence/structure
5. automatic quality gate + benchmark registry
6. hidden/private generation
7. interactive scientific environment（实验设计，远期）

## 12. 领域现状（已核实，2026-08）

ScienceAgentBench（44 论文/102 任务/9 专家）、LAB-Bench（2400+，Anthropic，2026 新版 LABBench2）、DiscoveryBench（arXiv:2407.01725）、PaperBench（arXiv:2504.01848，8316 子任务 frontier 21%）、SciAgentArena（~200 交互任务）、BenchBench（arXiv:2603.20807）、Kosmos（arXiv:2511.02824，200+ rollouts）、STC（arXiv:2606.05241）。TBS 72 个已 merge 任务全为人工 authoring——"自动造题 verifier"位置空缺。

## 13. 72 任务蒸馏要点（详见 references/tbs-72-task-census.md）

存储层全是 tabular，语义层才是数据类型：时序/信号 ~20、物理仿真/反问题 ~15、组学 ~12、成像 ~12、优化 ~10、天文 ~8、统计/因果 ~6、分子 ~5、形式证明 4、地球/气候 ~8、临床 ~4。任务性质三谱系：AI 科学家 ~36、AI 数据分析 ~25、AI 工程师 ~32；主动学习只有 2 个（稀有）。注意：蒸馏 v1 分类器有已知错误（操作类型维度缺失），使用时以 instruction.md 原文为准。

## 14. References 索引

- references/stage0-case-cell2024.md — Stage 0 第一次实战案例（Cell 2024 in vivo Perturb-seq）：Qualification 6/6、6 个候选打分、教训（V 轴 truth 可得性决定打分上限、平台类内容造题价值低、多 gRNA/replicate 是天然 hide 素材）。跑 Stage 0 前先读，可当流程模板。
- references/benchmark-repo-distillation.md — 蒸馏 GitHub benchmark 仓库任务清单的方法：gh api git tree 一次拉全、while-read + gh api stdin 吞食 bug（用 for 循环）、instruction.md 比 task.toml desc 可靠、扩展名统计的坑（txt 混入 requirements、HF 数据漏）。
- references/tbs-72-task-census.md — 72 任务蒸馏表（v1，有已知错误）


## Relation Review（precision audit，2026-08-24 加入）

materializer 使用 relation 前必须确认：
1. `relation_index()` 产出的所有 relation 默认 **AUTO_INFERRED**（TYPE_INFERRED/CHAIN_CLASSIFIED）
2. AUTO_INFERRED **绝不能**被当作 AGENT_REVIEWED 使用——A02/A07/A08 materializer 只接受 AGENT_REVIEWED/VERIFIED 的 relation 生成强 truth
3. 人工确认：`review_relation(rel, reviewer=...)` → AUTO_INFERRED → AGENT_REVIEWED
4. 未 review 的 relation → 对应 seed 停在 NEEDS_RELATION_BINDING（正确去向，不是拒绝）

验证过的完整链：真实 rescue relation → review → A02 materialize → truth 独立 → judge PRIME（EXP_031→EXP_064）。


## Asset 关联纪律（2026-08-24 补漏）

data_assets 的 `experiment_refs` 必须显式关联到实验，否则 materializer 的 linked_asset_refs 返回空 → 所有需要 asset 的 archetype（A03/A04/A06/A09 等）卡在 NEEDS_DATA_BINDING。
- research_map review 时必须填写：`data_assets[].experiment_refs = [EXP_xxx, ...]`
- 论文自有数据（PRIMARY_GENERATED）关联到产生它的实验；引用数据（REFERENCE_DATASET）关联到使用的实验
- 已验证：GSE190214→EXP_001/031、GSE249416→EXP_021/029 修复后 NEEDS_DATA 95→63
