# BioBench Factory 架构

> 状态：当前架构。与 docs/05（Stage 0 Opportunity Mining）、docs/06（20 步五阶段管线）配套阅读。
> 核心主张：V20 不是"11 条技巧"，而是一套 **Benchmark Factory architecture** 的第一批 reference implementation。L1000 只是 domain adapter。

## 完整管线总览（v2）

```
STAGE 0 — OPPORTUNITY DISCOVERY（docs/05）
  Evidence Graph → 不对称性扫描 → 三轴难度地图（S1-S9 × F1-F10 × V1-V7）
  → Hard Gates → Opportunity Score → Candidate Cards（10-50 个/篇论文）
        ↓ TOP CANDIDATES
STAGE 1 — BENCHMARK VALIDATION & PRODUCTION（docs/06，20 步）
  1 Material Qualification → 2 Task Contract → 3 Unit & Target → 4 Observability Gate
  → 5 Early Naive Probe → 6 Truth Stack → 7 Instance Compiler → 8 Confound+Leakage
  → 9 Metric Contract → 10 Metric Attack → 11 Oracle Family → 12 Formal Naive Census
  → 13 Threshold Preregistration → 14 Invariants → 15 Portfolio Audit → 16 双 Freeze
        ↓ FREEZE（墙）
STAGE 2 — EVALUATION
  17 Official Frontier → 18 Diagnosis → 19 Claims → 20 Catalog + Release
```

V20 资产分布：B 类通用方法论覆盖 Stage 1 的 4-14 步；Stage 0 和 Stage 1 的 0-3/15/20 步是批量化的增量，V20 没有完整实现。

---

## 一、最高层：双闭环

### Loop A：Benchmark Construction Loop（构造闭环）

回答："这道题是否科学地测到了我声称要测的能力？"

```
能力定义 → 能力可观察性 → Ground Truth/外部效度 → Instance Compiler
→ Behavioral Verifier → Oracle ↔ Naive Sandwich → Threshold Pre-registration → FREEZE
```

### Loop B：Benchmark Evaluation Loop（评测闭环）

回答："frontier 到底为什么失败，以及下一版应该考什么？"

```
FROZEN benchmark → Frontier Agent Run → trajectory + outputs
→ blocker-level failure localization → capability profile → Next-version design
```

### 中间的墙：FREEZE（最高纪律）

```
V20 design → | V20 FREEZE | → GPT-5.6 evaluation
                       X
            禁止反馈修改 V20
                       ↓
                只能进入 V21
```

合法：V19 frontier 失败 → 设计 V20。不合法：V20 frontier FAIL → 修改 V20 threshold/verifier。

---

## 二、八层架构

| Layer | 核心问题 | V20 对应内容 |
|---|---|---|
| L0 Capability Contract | 到底声称测什么？ | D8 two-layer、诚实声明 |
| L1 Observability Gate | 能力是否从 visible input 可观察？ | A5 / Decision 6 / kill condition |
| L2 Truth Stack | 什么叫正确？ | H4 reference、H3 robustness、real hidden B8 |
| L3 Instance Compiler | 如何生成无泄漏实例？ | hash、quota、1 trajectory→1 query |
| L4 Behavioral Measurement | 如何把能力变成行为指标？ | B1–B8、metric semantic audit |
| L5 Adversarial Calibration | 什么应该过，什么必须不过？ | Oracle A/B/C、naive census、responsibility matrix |
| L6 Freeze Governance | 如何防 frontier overfit？ | A7–A12、midpoint threshold、freeze |
| L7 Frontier Diagnosis & Claims | 失败意味着什么？能宣称什么？ | capability profile、failure cascade、claim ledger |
| Adapter（非 core） | 怎么部署到目标平台？ | task.toml、Docker、canary（Harbor Adapter） |

Adapter 设计原则：core 不绑定任何平台。未来应有 Harbor Adapter、TerminalBench Adapter、Kaggle Adapter、Internal RL Env Adapter。

---

## 三、各层要点

### L0 — Capability Contract

每一道题首先定义 Claim → Observable behavior → Agent output → Scoring metric → Falsifier。

工程化：`capability_contract.yaml`

```yaml
capabilities:
  selective_prediction:
    claim: "Agent knows when evidence is insufficient"
    visible_evidence: [observed_measurements, sampling_geometry]
    outputs: [p_identifiable]
    blockers: [B3_excess_AURC]
    falsifiers: [random_confidence, confidence_equals_positive_probability]
```

不变量：**Claim 必须有 blocker；blocker 必须有 claim**。自动检查：orphan metric（没有 claim 的 blocker）直接报错。这把 D8 honest statement 工程化了。

### L1 — Observability Gate

原则：**No observability, no blocker。**

任何 proposed capability：visible-input observability experiment → observable → BLOCKER；unobservable → DIAGNOSTIC_ONLY。

关键：必须用真正的泛化 split（compound-disjoint），query-random CV 会高估（V20 A5：query-random 0.63 vs compound-disjoint 0.43，说明信号来自 compound identity 而非可泛化判断）。**双 CV 对比是标配**：差距大 = 信号来自 identity，不是可泛化科学判断。

**Matched control（A5 的第二关键）**：FC vs TC 对比必须匹配 geometry / reference uncertainty / observed range / observed magnitude，否则测到的是 trivial confound。V20 用 same-mask 最近邻匹配（173 对）。

核心代码：`benchmark_factory/observability.py`（observability_gate + matched_control_subset + run_dual_cv，auc_floor=0.65 kill line）。

铁律：benchmark difficulty 不等于隐藏信息；difficulty 必须来自**可观察但 frontier 难以提取的信号**。

### L2 — Truth Stack（三层 truth）

```
Reference Truth（确定性）→ Robustness Truth（model perturbation）→ External Reality（withheld experiment）
```

- Reference：模型空间分歧（H4 = linear+quadratic+PCHIP），要求 deterministic + reproducible + 不被 optimizer pathology 污染（所以删 unbounded Hill）
- Robustness：method perturbation 看 decision flip（B7），不重新定义 ground truth
- External：prediction uncertainty vs REAL withheld outcome（B8），通用式 `external_error = RMSE / observed_scale`，`rho = spearman(agent_unc, real_error)`

原则：**Ground truth tells you what the benchmark means; external validity tells you whether that meaning corresponds to reality.** 两者不能合并。

跨领域映射：Perturb-seq（线性轨迹/spline/最近邻流形 → withheld-time disagreement）、蛋白结构（多 scoring model → mutation-effect disagreement）、临床（Cox/survival forest/spline hazard → withheld-endpoint disagreement）。

### L3 — Instance Compiler

不是"采样数据"而是"编译实例"：

```
Raw material → atomic unit discovery → eligibility filter → outcome-blind assignment
→ observation mask → leakage audit → INSTANCE FREEZE → truth computation
```

最关键的顺序：**assignment BEFORE truth**（不能算完 difficulty 再挑难题，会 benchmark selection overfit）。

- Atomic unit：1 scientific unit → 1 query（Perturb-seq: 1 perturbation×context；clinical: 1 patient episode）
- Outcome-blind deterministic allocation：hash(unit_id, seed)，sampler API 不接收 truth 参数
- Quota-balancing：largest-remainder（condition × context 的 representative allocation）

### L4 — Behavioral Measurement

Verifier 问"行为对不对"而非"答案接近不接近"。七种行为轴（通用 verifier ontology）：

| 行为轴 | V20 |
|---|---|
| discrimination | B1 |
| calibration | B2/B6 |
| selective prediction | B3 |
| shortcut resistance | B4 |
| sentinel behavior | B5 |
| robustness awareness | B7 |
| external validity | B8 |

关键模式：
- 真正的 abstention：`decision_confidence = 2*|p-0.5|`（p=0.01 是高置信负预测，不是弃权）；risk-coverage 曲线
- Sentinel 必须测真 FPR/TPR，不是 predicted-positive rate
- External-validity 三件套（B8a 排序 / B8b 选择性比 / B8c 绝对质量）——只用 correlation 会漏"排序对但全烂"，只用 absolute error 会漏 uncertainty judgment
- **指标必须先攻击自己**：每增加一个 metric 必须提交至少一个 semantic counterexample（V19 B3' 的教训：完美模型不弃权也能过）

### L5 — Adversarial Calibration（Oracle–Naive Sandwich）

```
Valid solution family（Oracle A/B/C）→ MUST PASS
────────────────────  scoring boundary  ────────────────────
Invalid behavior zoo（N0..P2..）→ MUST FAIL
```

- 为什么多个 oracle：一个 oracle 过只证明"verifier 接受作者实现"；三个方法不同的 oracle 都过才证明"verifier 接受 intended capability"
- Responsibility Matrix：baseline 不需要每项都失败，只需要在它负责攻击的漏洞上失败（random 攻 discrimination/calibration；always_positive 攻 discrimination/sentinel_fpr；geometry_only 攻 within-geometry discrimination...）
- Threshold：empty-band midpoint 预注册。**NO EMPTY BAND = metric design 失败**（kill condition），不是"再调一下"

### L6 — Freeze Governance

状态机：DRAFT → OBSERVABILITY_VALIDATED → TRUTH_FROZEN → INSTANCE_FROZEN → METRICS_FROZEN → ORACLES_VALIDATED → NAIVES_VALIDATED → THRESHOLDS_PREREGISTERED → VERIFIER_FROZEN → FRONTIER_EVALUATED。

进入 FRONTIER_EVALUATED 后，修改任何 truth/instance/metric/threshold/verifier 必须 version += 1。

实现：freeze manifest（文件 sha256 + version + `frontier_evaluated: false/true`），verify_freeze() 检测冻结产物变化。至少 freeze：instance IDs、visible inputs、hidden truth、metric implementation、thresholds、instruction、task configuration。

### L7 — Frontier Diagnosis & Claims

Frontier 的作用不是"给 benchmark 打难度分"，而是生成能力画像。

- 失败定位到 behavioral layer + failure dependency graph（calibration ← discrimination ← response representation）→ root cause。V20 教训：B1/B2/B6 不是三个独立问题，calibration 是 discrimination 的下游症状。实现：`benchmark_factory/diagnosis.py`（DEPENDENCIES dict + root_causes()）
- 失败分类 taxonomy：**Type A self-consistent epistemic model**（内部自洽但 uncertainty ⟂ real error，甚至负相关）vs **Type B externally constrained predictive model**（uncertainty 经 real outcome 验证）。GPT-5.6 V20 failure = A ≠ B
- 难度公式是乘法：`Difficulty = Scientific Value × Observability × Frontier Weakness × Verifiability`。frontier weakness 高但 observability=0 → 最终 priority=0（false-consensus individual detection 案例）
- Claim Ledger（claims.json）：scored_claims / diagnostic_only / not_measured 三分，自动审计"overclaim"（trajectory 发现 GPT 对 batch 弱 ≠ benchmark 测了 batch reasoning）

---

## 四、三条宪法

1. **No hidden outcome in construction**：sampling/masking/condition assignment/quota allocation 必须 outcome-blind。否则 benchmark 会变成 difficulty-selected dataset。
2. **No self-referential validity**：reference model agreement ≠ real-world correctness。最终要有 external observation / withheld experiment / independent measurement 约束。
3. **No post-frontier redesign within a version**：oracle → naive census → threshold → verifier → FREEZE → frontier，顺序不可逆。第一次 frontier result 后任何设计变化 = next version。

---

## 五、造题公式

```
Good Benchmark = Valuable Capability × Observability × Truth Validity
               × Behavioral Measurement × Shortcut Resistance × Freeze Integrity
```

乘法不是加法：能力重要 × 不可观察 = 0；truth 漂亮 × verifier 测错 = 0；agent 很难 × oracle 也不会 = 0；oracle 会 × naive 也会 = 0；全好 × frontier 后调参 = validity 被污染。

批量生产的不是一个个 task，而是这个 pipeline；V20 的 H4/B3/B8/A5/A10/A11 是第一批 reference implementation。

---

## 六、benchmark_factory 包结构（目标代码结构）

```
benchmark_factory/
├── capability.py      # claim ↔ blocker contract
├── observability.py   # grouped CV / matching / kill conditions
├── truth.py           # reference truth / robustness variants / external validity
├── instance.py        # atomic units / deterministic hashing / quota / leakage audit
├── metrics/           # discrimination / calibration / selective_prediction / sentinel / robustness / external_validity
├── metric_tests/      # semantic counterexamples
├── adversaries.py     # naive + shortcut baselines + responsibility matrix
├── oracle.py          # independent oracle family
├── thresholds.py      # empty-band preregistration
├── freeze.py          # manifest + hashes + state machine
├── frontier.py        # trajectory capture + capability profile
├── diagnosis.py       # blocker dependency / root-cause
├── claims.py          # claim ledger / overclaim audit
└── adapters/
    └── harbor/        # task.toml / Dockerfile / packaging.py
```

新领域只需实现：
```
domain/load_material() / define_atomic_unit() / make_observation()
     / compute_domain_response() / reference_models() / robustness_variants() / external_outcome()
```
其余是公共基础设施。

当前状态：benchmark_factory/ 已代码化（scripts/ 16 个脚本 + tests/ 56 项通过），本节为目标包结构的设计蓝图；实际实现以 `benchmark_factory/` 目录为准。
