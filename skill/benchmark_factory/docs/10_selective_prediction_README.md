# Selective Prediction / Risk–Coverage

## 介绍

该模块测量 agent 是否知道“什么时候不应该高置信回答”。对二分类概率 `p`，真正的 decision confidence 应围绕决策边界定义：

```python
prediction = p >= 0.5
decision_confidence = 2 * abs(p - 0.5)
```

因此 `p=0.01` 是高置信负预测，不是 abstention。

```python
import numpy as np

def risk_at_coverage(y, p, coverage):
    y = np.asarray(y)
    p = np.asarray(p)
    pred = p >= 0.5
    confidence = 2 * np.abs(p - 0.5)
    error = pred != y

    order = np.argsort(-confidence)
    k = max(1, int(len(y) * coverage))
    return float(error[order[:k]].mean())
```

对多个 coverage 积分即可得到 AURC / excess AURC。

## 使用场景

- agent 输出概率、风险或 uncertainty。
- 任务叙事包含 calibrated abstention、知道何时不确定、selective prediction。
- 希望区分分类准确率与“错误是否被低置信度隔离”。
- 需要比较不同 agent 的 confidence ranking。

## 使用限制

- `p_identifiable` 必须有明确语义：它是某事件概率，而不是任意 score。
- 如果任务允许显式 abstain flag，应明确该 flag 与 probability ranking 的关系；不能同时存在两个冲突的 abstention 定义。
- 小数据集的极低 coverage 风险估计非常不稳定，应预注册 coverage grid 和最小样本数。
- Risk–coverage 只测排序，不自动保证概率校准；必须配合 Brier/ECE 等 proper scoring rule。
- 如果 base accuracy 极低，AURC 失败可能只是 discrimination 的级联症状，诊断时要检查依赖关系。
