# Benchmark Factory Core — README Collection

这组文档把一次 benchmark 的经验性设计，抽象成可重复使用的生产架构。目标不是复刻某个 L1000 task，而是把“定义能力 → 验证可观察性 → 构造真值 → 编译实例 → 设计 verifier → Oracle/Naive 校准 → 冻结 → Frontier 诊断 → 声明边界”固化成可以跨领域迁移的模块。

## 核心原则

1. **No observability, no blocker**：如果目标能力不能从 agent 可见输入中被可靠提取，就不能把它升级成评分 blocker。
2. **No hidden outcome in construction**：实例分配、mask、quota、采样不得访问隐藏结果、oracle 分数或 frontier 结果。
3. **No self-referential validity**：参考模型只定义 benchmark 内部语义；真实 withheld outcome 才能验证外部效度。
4. **Oracle–Naive Sandwich**：至少一组方法学独立的有效 oracle 必须通过；有责任边界的 naive/shortcut baselines 必须失败。
5. **Freeze before frontier**：第一次 frontier run 之前冻结实例、truth、metrics、thresholds、verifier 和 instruction。此后设计修改必须进入新版本。
6. **Claim must be scored**：每个公开能力声明必须映射到实际 blocker；没有 blocker 的内容只能写成 diagnostic / future work。

## 推荐目录映射

| Factory 层 | README | 建议实现模块 |
|---|---|---|
| L0 Capability Contract | `01_capability_contract_README.md` | `capability.py` |
| L1 Observability | `02_observability_gate_README.md` | `observability.py` |
| L2 Truth | `03_reference_truth_README.md` | `truth.py` |
| L2 Truth robustness | `04_robustness_truth_README.md` | `truth.py` |
| L2 External reality | `05_external_outcome_README.md` | `truth.py` |
| L3 Instance | `06_atomic_unit_README.md` | `instance.py` |
| L3 Instance | `07_outcome_blind_assignment_README.md` | `instance.py` |
| L3 Instance | `08_quota_balancing_README.md` | `instance.py` |
| L3 Instance QA | `09_leakage_audit_README.md` | `leakage.py` |
| L4 Measurement | `10_selective_prediction_README.md` | `metrics/selective_prediction.py` |
| L4 Measurement | `11_sentinel_metrics_README.md` | `metrics/sentinel.py` |
| L4 Measurement | `12_external_validity_metrics_README.md` | `metrics/external_validity.py` |
| L4 Metric QA | `13_metric_semantic_tests_README.md` | `metric_tests/` |
| L5 Calibration | `14_oracle_family_README.md` | `oracle.py` |
| L5 Calibration | `15_responsibility_matrix_README.md` | `adversaries.py` |
| L5 Calibration | `16_threshold_preregistration_README.md` | `thresholds.py` |
| L6 Governance | `17_freeze_manifest_README.md` | `freeze.py` |
| L7 Evaluation | `18_frontier_trajectory_README.md` | `frontier.py` |
| L7 Diagnosis | `19_failure_dependency_README.md` | `diagnosis.py` |
| L7 Task selection | `20_difficulty_priority_README.md` | `difficulty.py` |
| L8 Claims | `21_claim_audit_README.md` | `claims.py` |
| Adapter | `22_harbor_adapter_README.md` | `adapters/harbor/` |

## 使用方式

新 benchmark 不应复制整套领域实现。推荐只实现 domain adapter：

```text
domain/
├── load_material.py
├── atomic_unit.py
├── observation.py
├── response.py
├── reference_models.py
├── robustness_variants.py
└── external_outcome.py
```

其余 factory kernel 尽量保持不变。若一个新领域迫使你修改 factory kernel，应先判断这是“通用层缺陷”还是“领域特例”；领域特例优先留在 adapter，而不是污染 core。
