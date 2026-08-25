# Reference Truth / Model-Space Disagreement

## 介绍

Reference Truth 用一个**确定、可复现、预先规定**的参考定义，把模糊的科学概念转成 verifier 可以计算的量。对于“部分观测 → 是否足以推断隐藏状态”的任务，一个通用办法是：让多个合理但结构不同的模型对隐藏区域做预测，并用预测分歧作为 epistemic proxy。

```python
import numpy as np

def reference_disagreement(x_obs, y_obs, x_hidden):
    preds = [
        linear(x_obs, y_obs, x_hidden),
        quadratic(x_obs, y_obs, x_hidden),
        pchip(x_obs, y_obs, x_hidden),
    ]
    P = np.asarray(preds)
    scale = max(np.ptp(y_obs), 1e-6)

    uncertainty = P.var(axis=0).mean() / scale**2
    prediction = P.mean(axis=0)
    return uncertainty, prediction
```

这里的关键抽象不是 linear / quadratic / PCHIP，而是：

```text
independent reasonable hypotheses
        ↓
predict missing target
        ↓
normalized disagreement
```

## 使用场景

- 不存在单一解析 ground truth，但可以定义“证据是否足够”的任务。
- 缺失时间点、剂量、空间区域、实验条件、组合臂的可恢复性判断。
- 希望避免用某个模型自己的拟合置信区间作为该模型的 truth。
- 想把“模型充分性”而不是纯预测误差作为一部分任务目标时。

## 使用限制

- 这是 **reference measure**，不是“真实 uncertainty”。必须和 external outcome 层区分。
- 模型族必须事先给出科学理由；不能为了制造分歧随意塞入明显错误模型。
- 模型不能高度同质，否则 disagreement 会虚假偏低。
- 不建议把高失败率、强依赖初始化、无界非线性优化器直接放入主 truth；优化失败会被误当成科学不确定性。
- 归一化尺度必须预注册。若 observed range 接近 0，需要固定 floor，否则数值会爆炸。
- 模型数量很少时，方差估计本身粗糙，因此该量更适合做排序/参考标签，不应过度解释为精确概率。
- 不能用真实 hidden error 反向挑选模型族或调 uncertainty threshold；那会把外部验证污染成内部定义。
