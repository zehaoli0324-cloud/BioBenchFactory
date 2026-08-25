# Outcome-Blind Quota Balancing

## 介绍

Quota Balancing 在不读取 outcome 的前提下，让不同 mask、geometry、cell、source 或类别获得足够样本量，避免某个 blocker 因样本稀少无法估计。

Largest-remainder 分配：

```python
import numpy as np

def proportional_quota(total, group_sizes):
    denom = sum(group_sizes.values())
    raw = {g: total * n / denom for g, n in group_sizes.items()}
    alloc = {g: int(np.floor(v)) for g, v in raw.items()}

    remaining = total - sum(alloc.values())
    order = sorted(raw, key=lambda g: raw[g] - alloc[g], reverse=True)
    for g in order[:remaining]:
        alloc[g] += 1
    return alloc
```

## 使用场景

- 每个 mask 都需要足够样本做 per-mask AUROC。
- 某些 sentinel geometry 本来很少，需要预先增加采样权重。
- 希望每个 mask 在 cell / site / source 上具有代表性。
- 多领域 benchmark 需要固定各子任务占比。

## 使用限制

- Quota 设计依据必须来自**几何、实验设计、统计功效或覆盖需求**，不能来自 hidden difficulty。
- 过度 quota balancing 会改变自然数据分布；如果最终评分声称代表自然 prevalence，需要重新加权。
- 高维 joint quota 容易产生不可满足约束，需要明确优先级和 fallback。
- 小群组强行配额可能导致重复利用或选择偏差；应允许某些 cell × mask 为 0，而不是复制样本。
- Quota 只能解决覆盖率，不能证明该组的 truth 分布足够丰富；后续仍需 census。
