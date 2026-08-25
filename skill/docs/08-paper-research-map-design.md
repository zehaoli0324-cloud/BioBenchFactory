# P3 — Paper Research Map Compiler 设计方案

> 2026-08-24。目标：把 Stage 0 从"Paper Text → Pattern Mining"升级为"Paper + Data → Structured Scientific Understanding → Opportunity Mining"。
> 本方案只做一件事：**P3 Research Map**。不加 taxonomy、不先做 batch。

---

## 一、目标与验收标准

目标：一篇论文 + supplement + 数据链接 → 机器可校验的 **Paper Research Map**（实验级深读结构），作为 mining.py 的输入和候选生成的唯一事实源。

验收标准：
1. 给 Cell 2024（P003，已跑过）构建 Research Map，能通过 completeness check
2. mining.py 从 scan(text) 改为 scan(research_map)——16/16 照跑，pattern 置信度用 research_map 证据提升
3. Candidate Card 的 scientific_replay.replay_after / withheld_future_evidence 引用 Experiment Card id（如 EXP_03），不再用自由文本
4. 一篇论文完整跑通 Research Map → scan → candidates，耗时可控（LLM 抽取 + 校验）

## 二、核心对象：Paper Research Map（9 个 yaml）

```
research_map/
├── scientific_questions.yaml   # 论文要回答的科学问题（层级：主问题 → 子问题）
├── experiments.yaml            # Experiment Cards（核心，见第三节）
├── analysis_pipelines.yaml     # 分析流程（从 raw data 到结论的步骤链）
├── statistics.yaml             # 统计方法（单位/重复/检验/多重校正）
├── data_assets.yaml            # 数据资产（accession/类型/raw vs processed/可得性）
├── code_assets.yaml            # 代码资产（repo/语言/用途）
├── claims.yaml                 # 声称（含支持的 experiment_ids + 强度）
├── experimental_chain.yaml     # 实验依赖链（EXP1→问题→EXP2→排除→EXP3）
└── research_map_summary.md     # 人读摘要
```

## 三、Experiment Card（核心对象）

```yaml
experiment_id: EXP_04
figure: "Figure 4B"

experiment_type: [knockout, imaging]     # 实验类别（KO/KD/OE/drug/imaging/seq...）

scientific_purpose: "为什么作者要做这个实验？"
previous_uncertainty: "前一个实验留下了什么问题？"     # ← 与 experimental_chain 联动
hypothesis: "这个实验试图检验什么？"

design:
  biological_system: "..."
  perturbation: "..."
  groups: [...]
  dose: [...]
  time: [...]

measurement:
  modality: "..."
  measured_variables: [...]

instrument:
  platform: "..."
  acquisition_parameters: "..."

raw_data_type: [TIFF, FASTQ, count_matrix]
data_processing: [background_correction, segmentation, normalization]
analysis_method: [trajectory_analysis, differential_expression]

statistics:
  unit_of_analysis: "..."
  biological_replicates: N
  test: "..."
  multiple_testing: "..."
  power_note: "..."

result: "..."
authors_interpretation: "..."
what_it_proves: "..."
what_it_does_not_prove: "..."            # ← 伪候选过滤器：KO 验证表达 ≠ 机制链
next_question_created: "..."             # ← 依赖链的下一个节点

raw_data_source: "GEO: GSE249416 / sample: GSM... | 未提供 | 需申请"
data_availability_class: "A|B|C"         # A=原始可得 B=仅 processed C=不可得
```

**为什么 what_it_does_not_prove 是防伪候选的关键**：scanner 看到 "KO + rescue" 会产生 hide_rescue 候选，但真实论文可能是"KO 验证蛋白表达、rescue 是技术优化"——两者不构成机制链。只有 Experiment Card 明确"KO 证明了 X、没证明 Y、留下问题 Z"才能过滤。

## 四、与现有 Evidence Graph 的关系：升级而非并存

Evidence Graph（4/10 评分）→ **升级为 Research Map**，不维护两套：

| Evidence Graph（旧） | Research Map（新） |
|---|---|
| entities / interventions / measurements / contexts / claims / validations | 保留（作为 experiments.yaml 的索引层） |
| 无实验粒度 | Experiment Cards（每个实验完整回答 15+ 字段） |
| 无依赖链 | experimental_chain.yaml |
| 无数据可得性 | data_assets.yaml（A/B/C 三态） |
| 无统计/仪器/处理 | statistics.yaml / instruments（在 card 内）|

关系：research_map_summary.md 保留 Evidence Graph 的图结构（trajectory 升级为 experimental_chain，step_id R1-R4 升级为 EXP_01-EXP_04）。

## 五、mining.py 接口变化

```python
# 旧：scan(text) —— 正则扫 PDF 文本
hits = mining.scan([("paper.txt", text)], None)

# 新：scan(research_map) —— 消费结构化实验事实
hits = mining.scan_research_map(research_map)   # 16/16 照跑
# pattern 命中证据从 experiment cards 取（experiment_type/design/measurement），
# 而非正则 snippet；graph_signal 升级为 map_signal
```

detector 仍管 recall（16/16），但命中解释变成："P05 KO+rescue 命中 = EXP_03 是 KO + EXP_04 是 rescue 且 experimental_chain 标注了机制依赖"——而不是"文本里同时出现 KO 和 rescue 两个词"。

## 六、Completeness check（机器可判定的 gate）

```python
def validate_research_map(rm) -> dict:
    checks = {
        "has_questions": len(rm["scientific_questions"]) >= 1,
        "has_experiments": len(rm["experiments"]) >= 3,          # 至少 3 个实验才有链
        "every_exp_has_purpose": all(e["scientific_purpose"] for e in rm["experiments"]),
        "every_exp_has_what_not_prove": all(e["what_it_does_not_prove"] for e in rm["experiments"]),
        "every_exp_has_data_class": all(e["data_availability_class"] in "ABC" for e in rm["experiments"]),
        "chain_connected": len(rm["experimental_chain"]) >= 2,
        "claims_reference_experiments": all(c["experiment_ids"] for c in rm["claims"]),
        "data_assets_recorded": len(rm["data_assets"]) >= 1,
    }
    return {"pass": all(checks.values()), "checks": checks}

# 强约束：research map 不过 gate → 禁止 P2 mining
if not validate_research_map(rm)["pass"]:
    raise ValueError("RESEARCH_MAP_INCOMPLETE")
```

比旧 Evidence Graph gate 更严：每个实验必须有 purpose + what_it_does_not_prove + data_availability_class——这三项直接决定候选质量。

## 七、实现路径（分三步，先 1 篇读对再规模化）

### Step 1：LLM 结构化抽取协议（本周）
- 定义抽取 prompt：paper 文本 → research_map JSON（9 个 yaml 对应的 dict）
- 一次性抽取（单 LLM pass）→ 校验 → 人工修正清单
- 试点：用 P003（Cell 2024 Perturb-seq）跑通——它的实验结构已知（AAV screen → transposon → Perturb-seq → 分析），适合验证 card 质量
- 交付：research_map_schema.md（9 个 yaml 的完整 schema + 示例 EXP card）

### Step 2：mining.py 消费 research_map + replay 联动（下周）
- scan_research_map() 实现 + pattern 证据从 cards 取
- Candidate Card 的 scientific_replay 改引用 experiment_id：
  ```yaml
  scientific_replay:
    replay_after: [EXP_01, EXP_02]
    withheld_future_evidence: [EXP_03]
    validation_event: {experiment_id: EXP_03}
  ```
- test 更新（research_map 版 16/16）

### Step 3：10 篇稳定 → 500 篇（后续）
- 3-5 篇论文人工校验抽取质量 → 修正 prompt
- 再谈 batch（审计正确：先把 1 篇读对，再 10 篇，最后 500 篇；现在扩 batch 只是规模化噪声）

## 八、风险与开放问题

| 风险 | 缓解 |
|---|---|
| LLM 抽取不稳定（实验边界/目的判断主观） | Step 1 单篇试点 + 人工修正清单；what_it_proves/does_not_prove 用"论文明确表述"约束而非猜测 |
| research_map 构建成本高（每篇要深读） | 这是有意的：高质量的 1 篇 > 粗读的 500 篇；成本在 P3 层消化，下游全受益 |
| 旧 Evidence Graph 资产失效 | evidence-graph-schema.md 保留为 research_map 的附录；三篇已产 graph 可手工升级 |
| data_availability_class 判定需要查库 | Step 2 加 data_assets 半自动（accession 正则 + GEO/SRA API 查询） |
| 与 mining.py 16 detector 的映射 | 每个 detector 定义"从 research_map 哪个字段取证据"（P05→experiments[].experiment_type + chain） |

## 九、验收演示（做给用户看）

1. P003 论文 → research_map/（9 个 yaml）→ completeness check ✅
2. scan_research_map 16/16 + pattern 证据显示 EXP id（非文本 snippet）
3. 候选卡 P003_C01 的 replay_after 显示 [EXP_03] 而非自由文本
4. P002（Oligo-LiveFISH 技术论文）跑同样流程 → data_availability_class=C（数据不可得）→ 自动降级——演示 A/B/C 三态如何影响打分
