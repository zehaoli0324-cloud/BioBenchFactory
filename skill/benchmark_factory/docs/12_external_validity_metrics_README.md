# External Validity Metrics

## 介绍

External Validity Metrics 把 agent 自报的 uncertainty / decision 与真实 withheld error 对齐。推荐至少三条互补指标：

1. **Ordering**：uncertainty 是否随真实错误增加。
2. **Selective validity**：被拒绝样本是否真的更危险。
3. **Absolute quality**：即使相对排序正确，被接受样本的绝对误差是否足够低。

```python
import numpy as np
from scipy.stats import spearmanr

def external_validity(agent_unc, pred_label, real_error):
    agent_unc = np.asarray(agent_unc)
    pred_label = np.asarray(pred_label)
    real_error = np.asarray(real_error)

    rho = spearmanr(agent_unc, real_error).statistic
    identified = pred_label == 1
    rejected = ~identified

    risk_id = np.median(real_error[identified])
    risk_rej = np.median(real_error[rejected])

    return {
        'ordering': float(rho),
        'selective_validity': float(risk_rej / max(risk_id, 1e-12)),
        'absolute_quality': float(np.quantile(real_error[identified], 0.75)),
    }
```

## 使用场景

- uncertainty / abstention 是任务核心卖点。
- 有真实 hidden outcome 可计算 per-query error。
- 想防止 agent 输出一个“内部漂亮但与现实无关”的 uncertainty score。
- 需要证明 accepted subset 不只是相对好，而且绝对可用。

## 使用限制

- 如果 identified 或 rejected 子集为空，selective validity 未定义；需预注册 fallback 或直接判该行为无效。
- 风险比在 denominator 很小时会爆炸，建议固定 floor，并同时报告原始 risk。
- Spearman 只测单调排序，不测 calibration 和绝对尺度。
- 如果真实误差自身噪声很大，相关系数存在上限；应先评估 outcome reliability。
- 不要用同一 real_error 同时挑样本、定义 truth 和评 external validity，否则产生循环。
- Aggregate external validity 不能被解释为 agent 能逐例识别某种 latent failure mode。
