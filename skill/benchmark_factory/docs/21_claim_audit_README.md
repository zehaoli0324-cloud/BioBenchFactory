# Claim Ledger and Overclaim Audit

## 介绍

Claim Ledger 记录 benchmark **实际测了什么、只做了诊断什么、完全没测什么**。它是 capability contract 在发布阶段的镜像，用来防止 README、proposal 和论文描述超过 verifier 证据。

```json
{
  "scored_claims": {
    "evidence_sufficiency": ["B1", "B4"],
    "calibrated_uncertainty": ["B2", "B6"],
    "selective_prediction": ["B3"],
    "robustness_awareness": ["B7"],
    "external_validity": ["B8a", "B8b", "B8c"]
  },
  "diagnostic_only": {
    "false_consensus_detection": "failed observability gate"
  },
  "not_measured": [
    "batch_artifact_detection",
    "experimental_unit_reconstruction"
  ]
}
```

```python
def audit_claims(claims, implemented_blockers):
    implemented = set(implemented_blockers)
    for claim, blockers in claims['scored_claims'].items():
        missing = set(blockers) - implemented
        assert not missing, f'{claim} overclaimed: missing {missing}'
```

## 使用场景

- 写 task README、PR description、benchmark paper、release note 时。
- 设计过程中某项能力被 observability gate 降级后。
- reviewer 要求明确 scope / limitation。
- 批量 benchmark release 需要自动生成 capability matrix。

## 使用限制

- 有 blocker 不代表 claim 自动成立；还要求 metric 语义正确、oracle/naive validation 通过。
- `diagnostic_only` 不应在摘要里被写成 benchmark capability。
- 轨迹里看到 frontier 某个弱点，不等于 benchmark 测了该弱点。
- Claim Ledger 必须跟冻结版本绑定；版本升级后需要重新审计。
- “not_measured” 不是缺点清单，而是边界声明，应尽量具体。
