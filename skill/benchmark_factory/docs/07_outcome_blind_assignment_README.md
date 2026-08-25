# Outcome-Blind Deterministic Assignment

## 介绍

该模块负责把科学单元分配到 mask、condition 或题型，同时保证分配过程不访问 hidden outcome、truth、oracle performance 或 frontier result。推荐使用稳定 hash，使构造可复现且不依赖输入顺序。

```python
import hashlib

def deterministic_rank(unit_id, seed):
    raw = f'{unit_id}|{seed}'.encode()
    return hashlib.sha256(raw).hexdigest()


def assign_outcome_blind(units, conditions, seed):
    units = sorted(units, key=lambda x: deterministic_rank(x['id'], seed))
    return {
        unit['id']: conditions[i % len(conditions)]
        for i, unit in enumerate(units)
    }
```

## 使用场景

- 给 trajectory 随机但可复现地分配 observation mask。
- 将样本分配到不同难度几何族，但不希望 difficulty 本身参与挑选。
- 批量生成多个 benchmark instance，需要 seed 驱动且可重现。
- 希望审计“实例是在 truth 之前冻结的”。

## 使用限制

- Hash assignment 只保证确定性和近似随机顺序，**不自动保证 class / cell / source 平衡**；需要 quota layer。
- `unit_id` 不应包含 outcome-derived 信息。
- seed 一旦冻结，修改 seed 就是新 instance / 新版本。
- 不要先计算 hidden error，再从 hash 排序中筛“最合适”的样本；这仍是 outcome-conditioned construction。
- 如果实体 ID 本身带语义或排序泄漏，hash 能隐藏顺序但不能消除上游 metadata 泄漏。
