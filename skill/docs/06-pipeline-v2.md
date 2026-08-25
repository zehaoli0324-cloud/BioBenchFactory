# Pipeline v2 — 20 步五阶段管线

> 2026-08-24。批量造题版完整管线。与 Stage 0（docs/05）配套：Stage 0 是上游挖题，本管线是挖到题之后的验证与生产。
> 与 V20 的关系：**V20 验证过的主干（Observability → Truth → Metric semantics → Oracle/Naive sandwich → Preregister → Freeze → Frontier）完全保留不动**；五个结构变化是批量化的增量。

## 完整管线

```
0  Material Discovery
↓
1  Material Qualification
↓
2  Scientific Task Contract
↓
3  Scientific Unit & Target
↓
4  Observability Gate
↓
5  Early Solvability / Naive Probe
↓
6  Truth Stack
↓
7  Instance Compiler
↓
8  Confound & Leakage Audit
↓
9  Metric Contract
↓
10 Metric Attack
↓
11 Oracle Family
↓
12 Formal Naive Census
↓
13 Threshold Preregistration
↓
14 Regression / Invariant Tests
↓
15 Cross-Task Portfolio Audit
↓
16 Task + Portfolio Freeze
════════════════════════════
17 Official Frontier Evaluation
↓
18 Failure Diagnosis
↓
19 Claim Audit
↓
20 Catalog + Release
```

## 五阶段划分

| Phase | 步骤 | 回答 |
|---|---|---|
| Phase I Scientific Material Mining | 0-1 | 这份材料值得造题吗？ |
| Phase II Scientific Task Discovery | 2-5 | 科学问题是什么？能否看到？是否太简单？ |
| Phase III Scientific Grounding | 6-8 | 什么叫正确？如何无泄漏编译实例？ |
| Phase IV Measurement Engineering | 9-14 | 指标是否真测了声称的能力？verifier 能否分 sandwich？ |
| Phase V Batch Portfolio QA | 15-16 | 单题都合法，整套 collection 合法吗？ |
| （Freeze 后）Evaluation | 17-20 | frontier 失败意味着什么？能宣称什么？ |

## 与原来相比的五个结构变化

| 原来 | AI4S 批量版 |
|---|---|
| Capability 开始 | **Material 开始**（先问"材料蕴含哪些可验证科学决策"，不先定能力） |
| Capability 单层 | **Task Contract + Unit + Capability 三层**（先定义 agent 模拟什么科学工作，再定统计单位，最后才是能力） |
| Naive 只在后期 | **Early Probe + Formal Census 两次**（early probe 淘汰明显垃圾，formal census 确定 verifier 挡住哪些 shortcut） |
| Leakage | **Confound + Leakage**（生物数据最大问题常是 batch/donor/plate/compound identity 等 shortcut） |
| Freeze 前没有 collection QA | **新增 Cross-Task Portfolio Audit** |

## 各步骤要点

### 0-1 Material Discovery / Qualification

输入：paper / dataset / experimental result / dose-response matrix / CRISPR screen / Perturb-seq / protein structure / microscopy trajectory / single-cell atlas / clinical cohort / validated simulation。

检查六项（qualify_material）：

```python
def qualify_material(material):
    return {
        "has_raw_observations": ...,      # 是否有可靠原始数据？
        "has_recoverable_target": ...,    # 是否存在可隐藏部分？
        "has_independent_validation": ...,# 是否存在独立验证结果？
        "has_atomic_units": ...,          # 是否存在明确实验单位？
        "has_sufficient_variation": ...,  # 是否包含足够 variation？
        "provenance_clear": ...,          # 数据来源是否清晰？
    }
```

生物领域尤其：大量论文只能"问事实/问解释/问作者结论"，不能造 agent benchmark（"Figure 3 Gene X 上调了吗"可验证但深度低）。
注意：Qualification 是 Stage 0 Opportunity Mining（docs/05）的子步骤——被动检查材料，而 Mining 主动扫描机会。

### 2 Scientific Task Contract

先定义"Agent 在模拟哪个真实科学工作"，不是先定义 metric：

```yaml
scientific_task:
  role: "computational biologist"
  decision: "Is the observed partial dose-response sufficient to infer the withheld response?"
  input: "partial experimental measurements"
  output: [prediction, confidence]
  consequence_of_error: "unsupported biological extrapolation"
```

### 3 Scientific Unit & Target

生物 benchmark 最常见的错误：科学问题说得好，统计单位错了。L1000 的 compound / compound×cell / compound×cell×time / trajectory / replicate 不是同一个 unit。先定 unit + observed/hidden/target，才有 1 unit → 1 query，否则 leakage 检查无法定义。

### 4 Observability Gate

一级 kill gate。No observability, no blocker（V20 A5 教训：visible features → target compound-disjoint AUROC 0.48 → 不能做 scoring blocker）。

### 5 Early Solvability / Naive Probe（批量必加）

300 候选不能全做到 oracle 才发现太简单。三个问题：
- Q1 Oracle 有没有可能（可行信息路径）？
- Q2 极简单 naive 能不能做（majority/mean/NN/correlation/amplitude/range/linear/metadata shortcut）？
- Q3 frontier-like shortcut 明显吗（标签能否从 sample size 猜、target 是否等价于 input range、class 是否由 batch 决定）？

```python
def early_probe(task):
    naive = run_cheap_baselines(task)
    if max(naive.values()) > EASY_CEILING: return "KILL_TOO_EASY"
    if not plausible_solution_path(task): return "KILL_UNSOLVABLE"
    return "CONTINUE"
```

300 → 30。与第 12 步 Formal Naive Census 不重复：early probe 是淘汰，census 是正式确定 verifier 能力。

### 6 Truth Stack + Truth provenance

V20 三层保留：Reference（任务定义）+ Robustness（换合理假设是否翻转）+ External（与真实 withheld 对齐）。

新增：每个 truth 标明来源（experimental / curated / derived / simulation / consensus）：

```yaml
truth:
  reference: {source: derived, method: cross-model disagreement}
  external: {source: experimental, field: withheld_dose_response}
  robustness: {source: analytical perturbation}
```

### 7 Scientific Instance Compiler

不叫 instance generator——不是随机出题，而是 scientific unit + observation transformation + hidden target + query rendering 编译成 agent task。

```python
class BiologicalTaskAdapter:
    def discover_units(self, material): ...
    def eligibility(self, unit): ...
    def make_observation(self, unit, condition): ...
    def compute_truth(self, unit, condition): ...
    def render_query(self, observation): ...
```

### 8 Confound & Leakage Audit（四类）

- L1 direct leakage：truth/hidden 值出现在 input
- L2 identity leakage：same biological entity 跨 query
- L3 metadata shortcut：label 被 batch/sample-count/file-order 编码
- L4 biological confounding：真正的 target 与 nuisance covariate 共线

生物 benchmark 比普通 benchmark 更需要这层（batch/donor/plate/compound identity/cell line/lab/sequencing depth/sample count/file naming/dose count/missingness pattern）。

### 9-14 Measurement Engineering

- Metric Contract：每个指标写 Capability → Observable behavior → Metric → Counterexample
- Metric Attack：自动生成 synthetic predictions（perfect/inverse/constant/random/overconfident/underconfident/label-flipped/class-imbalanced），每个 metric 必须先打自己
- Oracle Family：Oracle ≠ 一个 gold script。至少 Oracle A/B/C 具有不同 reasonable scientific assumptions——否则测的是"是否猜中作者 pipeline"而非"是否解决科学问题"
- Formal Naive Census：正式确定 verifier 能挡住哪些 shortcut
- Threshold Preregistration：Oracle + Invalid baselines → empty band → threshold（不是 frontier）
- Regression / Invariant Tests：oracle must pass / responsible naive must fail / truth deterministic / instance count fixed / no duplicate unit / no hidden columns / metric semantic tests pass / freeze hashes stable

### 15 Cross-Task Portfolio Audit（批量必加，V20 没有）

单题全合法 ≠ collection 合法。检查：
- A. Near-duplicate tasks（同一 paper 的 hide dose 4/5/6 是三题还是一个 template？）
- B. Shared biological units（Task A 的 reference 含 Task B 的 hidden answer → 跨题 leakage）
- C. Task-family imbalance（500 题 65% interpolation → 不能声称测 general reasoning）
- D. Source dominance（400/500 来自 L1000 → 其实是 transcriptomics benchmark）
- E. Capability coverage matrix（Task × extrapolation/QC/mechanism/uncertainty/experiment-design）
- F. Biological hierarchy coverage（molecule/protein/pathway/cell/population/tissue/organism/clinical——catalog 必须知道自己在哪）

### 16 双 Freeze

- Task Freeze：冻结单题
- Portfolio Freeze：冻结哪些任务进 release、task weights、category distribution、aggregate scoring

否则 frontier 跑完后"删掉 GPT 会做的题只留不会的"一样是 benchmark overfitting。

### 17 Frontier

保持 Freeze 之后。但 **early prototype frontier ≠ official frontier**：批量造题阶段允许 V0 candidate → frontier capability reconnaissance → 设计正式 V1；V1 FREEZE 后第一次 official frontier trial 只能是测量（与 V19→V20 逻辑一致）。

### 18 Diagnosis

固定输出 taxonomy：Scientific misunderstanding / Representation failure / Model-selection failure / Calibration failure / Selective-decision failure / External-validity failure / Tool-use failure / Protocol-following failure / Implementation failure。配 root cause vs downstream symptom。

### 19 Claims

一定最后生成。不能在设计阶段写死"This benchmark evaluates causal reasoning"然后发现没对应 blocker。由 scoring graph 反向生成：

```python
claims = derive_supported_claims(
    capability_contract,      # 每个 claim → blockers 映射（capability.py）
    passed_observability,     # 通过 L1 可观察性门的能力
    implemented_metrics,      # 实际实现的 blockers（claims.py audit）
)

def derive_supported_claims(capability_contract, passed_observability, implemented_metrics):
    supported = {}
    for claim, cap in capability_contract.items():
        blockers = cap["blockers"]
        if claim not in passed_observability:
            continue                       # 未过可观察性门 → diagnostic only
        missing = set(blockers) - set(implemented_metrics)
        if missing:
            continue                       # 有 blocker 未实现 → 不能宣称
        supported[claim] = blockers
    return supported
```

原则：**先有证据，后有声称**。没实现 blocker 的 claim 自动不进入 scored_claims。

### 20 Catalog / Release

每道题生成 machine-readable task card：

```yaml
task_id: l1000_identifiability_v20
domain: {level: cell, modality: transcriptomics}
scientific_operation: [extrapolation, uncertainty_estimation]
material: {source_type: experimental_dataset}
truth: {reference: derived, external_validation: experimental}
difficulty: {naive_ceiling: 0.42, oracle_floor: 0.91}
capabilities: {scored: [evidence_sufficiency, calibrated_uncertainty, selective_prediction],
               diagnostic: [false_consensus_detection]}
frontier: {evaluated_after_freeze: true}
```

500 个 task card 形成 AI4S benchmark 数据库。

## 最终定位

本 skill 不是"教 AI 怎么写 Terminal-Bench task"，而是：

```
Scientific Material → Verifiable Scientific Decision → Agent Benchmark
```

的**编译器**。Harbor/Terminal-Bench 只是最后一个 deployment adapter。
