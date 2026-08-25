# Threshold Pre-registration via Empty Bands

## 介绍

Threshold Pre-registration 用 valid oracle 与 intended-invalid baseline 的分数区间确定 blocker threshold，而不是用 frontier 分数反向调参。若存在空档，使用中点规则；若没有空档，应把它视为 metric design failure。

```python
import numpy as np

def preregister_threshold(valid, invalid, higher_is_better=True):
    valid = np.asarray(valid)
    invalid = np.asarray(invalid)

    if higher_is_better:
        worst_valid = valid.min()
        best_invalid = invalid.max()
        if worst_valid <= best_invalid:
            raise ValueError('NO EMPTY BAND')
    else:
        worst_valid = valid.max()
        best_invalid = invalid.min()
        if best_invalid <= worst_valid:
            raise ValueError('NO EMPTY BAND')

    return 0.5 * (worst_valid + best_invalid)
```

## 使用场景

- Oracle/naive census 已完成，准备冻结 verifier。
- 需要为多个 blockers 选择可审计 threshold。
- 想明确证明 threshold 并非为打压某个 frontier 模型而调。

## 使用限制

- `invalid` 必须按 Responsibility Matrix 选择；不能把与该 blocker 无关的 baseline 混进来。
- Oracle 数量过少时，`worst_valid` 对合法方法空间覆盖有限，因此中点不是统计置信区间。
- **NO EMPTY BAND 时不要硬调阈值。** 优先改 metric、增加可区分行为或承认该 blocker 不成立。
- Threshold 一旦 preregister 并冻结，frontier 首跑后不得在同版本修改。
- 多指标组合时要防止每个阈值单独合理但联合通过率极低；需要 regression suite 检查整套 gates。
