# BioBench Factory

**把真实科研材料自动编译成可验证、抗污染、难度可测的 AI-for-Science 评测任务（benchmark）的流水线。**

> 定位：不是"大型 benchmark"（收集 5000 道题），而是 Benchmark Factory——一套系统，不断把新的真实科研材料编译成新的、带标准答案和自动 verifier 的任务，并自动判断这些任务是否有效、是否太简单、是否泄漏。

## 一句话

> **把"benchmark 作者手工造题"变成"真实科研材料 → 挖科学决策点 → 自动生成任务 → 自动生成 truth → 自动验证任务质量 → 自动测 Agent"的流水线。**

## 包内容

```text
BioBenchFactory/
├── README.md           ← 本文件（英文总览）
├── README.zh.md        ← 中文总览
└── skill/              ← Bio-Benchmark-Factory skill
    ├── SKILL.md        ← 方法论 + 执行链（入口）
    ├── benchmark_factory/   ← 可执行核心（16 脚本 + 56 测试）
    ├── docs/           ← 架构 / 宪法 / roadmap / Stage 0 / 20 步管线 / Research Map 设计
    └── references/     ← 打分 rubric、SAFT 失败模式、实战案例、benchmark 现状普查
```

## 执行链（已代码化，强制顺序）

```text
Paper + Supplement
    ↓
research_map.py extract          # Paper Research Map：自动抽取实验卡 + review 队列
    ↓
Agent/expert 科学语义复核         # 五级状态机（AUTO_EXTRACTED→…→VERIFIED），placeholder 永不通过
    ↓
validate --strict                # 不过 → STOP（BLOCKED）；validation_report.json hash 绑定
    ↓ PASS
stage0.py mine                   # 16/16 global scan + Major Experiment × archetype 展开
    ↓
Candidate Cards → benchmark_judge.py   # G1-G4 gates → Scientificity → Difficulty 三轴 → 7 self-attacks → Verdict
    ↓
Stage 1（20 步验证管线）→ Stage 2（frontier 评测，freeze 后）
```

核心边界：**代码管 recall（16/16 scanner + 覆盖可判定），LLM 管 precision（REVIEW_REQUIRED 字段必须 Agent 确认）**。strict gate 故意难通过，强制认真复核。

## 核心思想

### Stage 0 总纲

> **论文不是题库。论文是一条已经执行过的 scientific search trajectory。**
> Benchmark Factory = 在这条轨迹中选择一个时间点，把后面的真实世界结果隐藏起来，再问 Agent：仅凭此时可获得的信息，你能否做出正确的科学决策？
>
> **Replaying scientific discovery under controlled information constraints.**

### 四件事分开（不混成一个分数）

```text
是不是科学        → scientificity（cookbook / domain-strip attack 压制）
科学上难不难      → scientific_reasoning（任务专属难度画像）
人类专家难不难    → human_expert（外部 benchmark 校准）
当前 Agent 难不难 → agent_gap_prior（仅报告——PRIME 判定不依赖它，防"针对模型的怪题"）
```

### 三条宪法

1. **No hidden outcome in construction** —— 采样/掩码/分配/配额必须 outcome-blind
2. **No self-referential validity** —— reference model agreement ≠ real-world correctness，必须有 withheld experiment 约束
3. **No post-frontier redesign within a version** —— 第一次 frontier result 后任何设计变化 = next version

## 关键机制

- **五类造题 primitive（可组合）**：Hide / Corrupt / Shift / Rank / Abstain
- **五种 truth 类型**：exact / numeric / ranking / set / **withheld empirical（最推荐）**
- **Oracle–Naive Sandwich**：至少一组方法学独立的 oracle 必须通过；有责任边界的 naive baselines 必须失败
- **Relation precision audit**：实验关系默认 AUTO_INFERRED，必须经语义复核（AGENT_REVIEWED/VERIFIED）才能支撑强 materialization
- **Stage 0 完成条件 12 条**："跑完了"必须是机器可判定事实（evidence graph 存在且通过 completeness gate、16/16 scanner 覆盖、transformation 覆盖 100%、所有候选有 replay point、accepted+rejected+diagnostic 无丢失、五件套产出）

## 当前状态

- ✅ 16 scripts + 56 tests passed
- ✅ 三篇真实生物论文端到端跑通（research map → scan → materialization → judge）
- ✅ P2 扫描器（16/16 detector）+ P3 Research Map Compiler（五级状态机 + typed quantity + claim_boundary + validation_report hash 绑定）+ P4 Experiment-conditioned Expansion + Relation precision audit
- ⏳ 下一步：P5 batch 强化、10 篇论文稳定化、蒸馏修正 v2、factory 包完善、第二种 modality（显微镜）

## 领域现状（已核实，2026-08）

- ScienceAgentBench：44 篇论文 102 任务 9 专家验证（ICLR'25）
- LAB-Bench：2400+ biology 题（Anthropic，arXiv:2407.10362）；2026 新版 LABBench2（arXiv:2604.09554）
- DiscoveryBench（arXiv:2407.01725）、PaperBench（arXiv:2504.01848，8316 子任务 frontier 21%）
- SciAgentArena：~200 交互式科研任务（arXiv:2606.12736）；BenchBench（arXiv:2603.20807）；Kosmos（arXiv:2511.02824）
- 现有 benchmark 的任务几乎全为人工 authoring——"自动造题 + 自动 verifier"位置空缺，是差异化空间
