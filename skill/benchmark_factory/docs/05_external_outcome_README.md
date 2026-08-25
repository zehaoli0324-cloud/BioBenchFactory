# External Outcome / Real Withheld Error

## 介绍

External Outcome 层用真实 withheld measurement、未来结果或独立实验来检验 benchmark 内部的不确定性是否对应现实误差。它是防止 benchmark 变成“作者定义的模型自洽游戏”的关键层。

典型误差：

```python
import numpy as np

def external_error(pred, real, observed_scale, floor=1e-6):
    scale = max(float(observed_scale), floor)
    return np.sqrt(np.mean((np.asarray(pred) - np.asarray(real))**2)) / scale
```

## 使用场景

- 隐藏剂量 / 时间点 /空间区域在原始数据里实际上有真实测量。
- 可以用未来时间窗、独立实验批次或额外 assay 作为 external outcome。
- benchmark 的核心输出包含 uncertainty、abstention 或 reliability claim。
- 想区分“epistemic self-consistency”和“empirical validity”。

## 使用限制

- External outcome **不能参与实例分配、mask 选择或主 truth threshold 调优**，否则就不再是独立验证。
- withheld outcome 必须与 agent-visible 输入严格隔离，尤其是派生统计、文件名、排序和 metadata。
- 误差 normalization 需要固定；不同样本尺度差异大时，裸 RMSE 通常不可比较。
- observed scale 接近 0 时必须使用预注册 floor，并检查 floor 是否主导结果。
- 外部数据如果来自不同 assay / batch，需要说明 domain shift；此时误差同时包含可识别性和测量差异。
- External outcome 不能自动成为“真实标签”。它更适合作为外部效度指标，除非任务本身就是直接预测该 outcome。
