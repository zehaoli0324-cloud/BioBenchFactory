# Sentinel Metrics: True FPR / TPR Arms

## 介绍

Sentinel blocker 用一组科学上明确的极端或高价值子集检查 agent 是否同时避免两类错误：对明显不可识别样本过度自信，以及漏掉明显可识别样本。

```python
import numpy as np

def fpr_tpr(y, pred):
    y = np.asarray(y)
    pred = np.asarray(pred)

    tp = ((y == 1) & (pred == 1)).sum()
    tn = ((y == 0) & (pred == 0)).sum()
    fp = ((y == 0) & (pred == 1)).sum()
    fn = ((y == 1) & (pred == 0)).sum()

    return {
        'fpr': fp / max(fp + tn, 1),
        'tpr': tp / max(tp + fn, 1),
    }
```

## 使用场景

- 某个 geometry / null / safety-critical subset 有明确科学意义。
- 总 AUROC 可能掩盖关键方向错误时。
- 需要防止 always-positive 或 always-negative baseline。
- 希望 verifier 有“硬锚”，确保 agent 至少掌握最基本的双向判断。

## 使用限制

- **Predicted-positive rate 不是 FPR。** FPR 的分母必须是真实 negatives。
- Sentinel membership 必须预先定义，不能看 agent 错在哪里再挑子集。
- 子集样本量太小时，FPR/TPR 方差很大；必须检查正负例分母。
- Sentinel 不应替代整体 discrimination；一个模型可以在 sentinel 很好但其他区域很差。
- 如果 sentinel truth 本身不可靠，硬 gate 会放大标注误差，因此 sentinel 应优先使用最稳定、最可解释的区域。
