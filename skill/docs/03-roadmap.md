# Roadmap：0→1 路线

> 原则：每步都有可验证的验收标准，不做"大而全"。

## 已完成

- 架构文档 + 三条宪法 + Stage 0（docs/05）+ 20 步管线（docs/06）+ Paper Research Map 设计（docs/08）
- skill 本体（bio-benchmark-factory）：Stage 0 挖题 + 批量产实例 + 质量门自动过滤
- **P2 扫描器代码化**：benchmark_factory/scripts/mining.py（16/16 detector，coverage 可判定）+ tests/test_mining.py
- **P3 Paper Research Map Compiler**：research_map.py（自动抽取实验卡 + review 队列 + REVIEW_REQUIRED 机制）+ stage0.py（strict 不过禁止 mining）+ data_provenance.py + batch.py + schemas/research_map.schema.json + 端到端 smoke（strict PASS → 16/16 → seeds）
- **执行硬化 P3/P4**：Evidence Graph 强制化（evidence-graph-schema.md + completeness gate）、Replay Contract（candidate-card 模板）、Verification 三轴、frontier-gap 0-5、transformation composition、Stage 0 完成条件 12 条
- **Relation precision audit**：AUTO_INFERRED → review → AGENT_REVIEWED 状态机，materializer 只消费已审核 relation
- 三篇真实论文端到端 Stage-0 完整链检测（research map → 扫描 → materialization → judge）

## 下一步

- [ ] **P5 Batch Orchestrator 强化**：batch.py 已有最小入口（单篇失败隔离），待补跨论文 dedup + 批次覆盖审计 + all_candidates.parquet
- [ ] **10 篇稳定化**：3-5 篇论文人工校验 research_map 抽取质量 → 修正 prompt → 10 篇稳定（先把 1 篇读对再规模化）
- [ ] **蒸馏修正 v2**：重拉 72 个 instruction.md，按首段补任务操作类型维度（代码修复/数据分析/模型校准/反问题/设计/文献复现/形式证明），补 truth 类型 + verifier 机制
- [ ] **factory 包完善**：capability.py（claim↔blocker 校验）、observability.py（GroupKFold + kill condition）、truth.py（reference_disagreement）、instance.py（atomic/hash/quota）、thresholds.py（empty-band）、freeze.py（manifest + state machine），用 V20 作为测试夹具跑通 L0-L6
- [ ] **第二种 modality（显微镜）**：数据通道（smFISH VSI / 线粒体 timelapse）→ microscopy family（cell tracking hidden-frame，Hide primitive）→ 与 L1000 跑同一 core，验证 abstraction 成立
- [ ] **第三种 modality（sequence/structure）** + benchmark registry（instance provenance / version / seed / difficulty / oracle / agent results）

## 验收标准

- 给一篇真实论文 + 数据集，Opportunity Miner 能产出 10+ 张 Candidate Card（含打分和 PRIME/KILL 决策），且 stage0_complete() 12 条全部可判定
- `pytest benchmark_factory/` 全绿
- 同一 core 生成 L1000 matrix 任务和 microscopy image 任务 = abstraction 成立
