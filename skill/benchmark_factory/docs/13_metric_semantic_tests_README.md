# Metric Semantic Tests

## 介绍

Metric Semantic Tests 是 verifier 的单元测试，但测试对象不是代码语法，而是**指标的语义**。原则是：每个指标都必须构造至少一个最小 counterexample，证明它确实测量名字声称的东西。

例：高置信负预测不能被当成 abstention。

```python
import numpy as np

def test_decision_confidence_semantics():
    p = np.array([0.99, 0.98, 0.02, 0.01])
    conf = 2 * np.abs(p - 0.5)
    assert conf[-1] > 0.9
    assert conf[0] > 0.9
```

例：FPR 不等于 predicted-positive rate。

```python
def test_fpr_not_positive_rate():
    y = np.array([1, 1, 1, 0])
    pred = np.array([1, 1, 1, 1])
    positive_rate = pred.mean()   # 1.0
    fpr = 1.0                    # here equal by accident

    y2 = np.array([1, 1, 0, 0])
    pred2 = np.array([1, 0, 0, 0])
    assert pred2.mean() == 0.25
    assert 0.0 == ((pred2[y2 == 0] == 1).mean())
```

## 使用场景

- 新增任何 blocker / metric 时。
- 重构 verifier 时防止“公式看起来合理但语义错位”。
- reviewer 提出 metric 名称与实现不一致时。
- 对概率、abstention、FPR、calibration、risk 等容易混淆概念尤其重要。

## 使用限制

- 语义单测只能验证**局部定义**，不能证明 metric 对真实 benchmark 有足够统计功效。
- Counterexample 应尽量小而确定，不要依赖随机模拟。
- 不能只测试“oracle 能过”；oracle pass 不是 metric semantic proof。
- 测试应覆盖退化情况：全正、全负、空 subset、常数概率、完美模型、完全反向模型。
- 修改 metric 公式必须同步修改 semantic tests；否则旧测试可能产生虚假安全感。
