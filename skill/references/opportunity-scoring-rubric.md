# Benchmark Opportunity Scoring Rubric

> 来源：参考 skill（biological_ai4s_benchmark_skill_fixed.zip）吸收，与本项目 docs/05 配套。
> 用途：**Scientific Benchmark Judge 的输入参考**（benchmark_judge.py）——提供 scientificity 6 组件和 reasoning 6 维的分段判据。
> 注意：**不再产生单一 Opportunity Score/总分**。四件事（是不是科学 / 科学上难不难 / 人类专家难不难 / 当前 Agent 难不难）分开评估，verdict 由 benchmark_judge.py 的 audited score + gates 决定。

## 1. Scientific Importance — 15
0–3: low-value or routine operation
4–7: useful analysis step
8–11: meaningful scientific judgment
12–15: central decision with real scientific consequence

引导问题：这个决策错了科学家会在意吗？影响解释/机制/实验设计/泛化吗？

## 2. Truth Quality — 20
0–4: subjective or weak heuristic
5–8: derived truth with fragile assumptions
9–12: reproducible analysis target
13–16: withheld real observation
17–20: independent/prospective experimental validation

惩罚 self-referential truth（作者自定 heuristic 再让 agent 猜）。

## 3. Observability — 15
0–3: answer depends on hidden information
4–6: weak signal
7–10: plausible evidence
11–13: strong visible signal
14–15: strong signal with clear generalization structure

这是 prior；Stage 1 必须实测 observability（compound/context-disjoint）。

## 4. Frontier-Gap Prior — 15
0–3: lookup, arithmetic, standard cookbook
4–6: one-step application
7–9: requires one nontrivial scientific judgment
10–12: couples multiple failure modes
13–15: integrated scientific judgment not reducible to a fixed standard pipeline

不要把"实现繁琐"当高分。

## 5. Naive Resistance — 10
0–2: trivial baseline likely solves it
3–4: simple baseline competitive
5–6: naive shortcuts partially work
7–8: multiple shortcuts must be defeated
9–10: strong evidence simple statistics/metadata cannot solve it

检查清单：majority / mean / range / slope / correlation / NN / single-feature amplitude / standard DE / basic clustering / linear regression / sample count / metadata / missingness / batch / entity identity。

## 6. Instance Scalability — 10
0: one case
2: <5 independent units
4: 5–20
6: 20–100
8: 100–1000
10: >1000

只数独立科学单位（compound×cell-line 轨迹 / patient episode / perturbation×context / donor×condition），不数"一张图切 1000 patch"。

## 7. External-Validity Potential — 5
0: none
1: indirect
2: weak external comparator
3: withheld real outcome
4: independent context/cohort
5: prospective or orthogonal experimental validation

## 8. Leakage / Confound Resistance — 5
0: severe unavoidable shortcut
1: strong leakage risk
2: meaningful confounds but manageable
3: group-disjoint construction feasible
4: strong isolation strategy
5: naturally clean plus auditable

## 9. Engineering Feasibility — 5
0: inaccessible/unusable material
1: heavy manual reconstruction
2: difficult but possible
3: moderate engineering
4: straightforward
5: clean structured data and reproducible pipeline

---

# Decision bands
90–100: PRIME
80–89: STRONG
70–79: PROMISING
55–69: WEAK
<55: REJECT

Hard-gate failure 覆盖总分（REJECT / DIAGNOSTIC_ONLY）。

# G3 三态（P3 评审补强：修复 verifiability 与 availability 语义打架）
hard gate G3 不再是二元 PASS/FAIL，而是：

- **PASS**：raw/independent truth 位置已验证可访问（GSE 可下载、replicate 可拆分、movie 文件存在）
- **PROVISIONAL**：论文明确含可用 truth 源，但数据可得性/重建尚未验证 → Stage 1 第一步验证（availability_verified=false 时不得 PASS）
- **FAIL**：无非循环 truth 路径

规则：`availability_verified: false` 的卡片 G3 一律 PROVISIONAL，禁止 PASS。

# 三个新字段的评分语义（P3 评审补强）

- **truth_independence**（high/medium/low/unresolved）：truth 是否独立于作者算法/输入。low → 必须找独立 downstream validation（eQTL/MPRA/KO/ASE）否则标 SALVAGE。防"输入作者算法输入→复现作者算法输出→拿作者输出当 truth"循环（P001_C03 案例）。
- **withheld_target_identifiability**（realization/distribution_only/unresolved）：被隐藏结果本身可识别，还是只有分布/统计量可预测。distribution_only 任务应 salvage 成预测统计量（MSD 指数/diffusion 系数/confinement radius）而非精确值（P002_C01 案例：染色质运动随机，"有 withheld future" ≠ "有可预测 truth"）。
- **data_availability_status**（A/B/C/unresolved）：A=原始可得 B=仅 processed C=不可得。C 类直接降级；A 类是 truth_quality 高分的前提。
