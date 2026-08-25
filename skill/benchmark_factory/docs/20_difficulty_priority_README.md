# Difficulty Priority / Capability Inversion

## 介绍

Difficulty Priority 用于决定下一批 benchmark 应优先测试哪些能力。核心思想不是“找 frontier 最弱的地方”，而是同时考虑科学价值、可观察性、frontier 弱点和可验证性。

```python
def difficulty_priority(scientific_value,
                        observability,
                        frontier_weakness,
                        verifiability):
    return (scientific_value
            * observability
            * frontier_weakness
            * verifiability)
```

使用乘法的原因：任何关键维度接近 0，都应该显著降低题目优先级。

## 使用场景

- 从多个候选能力中选择下一道 benchmark。
- frontier trajectory 已有能力画像，准备设计 V+1。
- 批量造题时做 proposal triage。
- 防止团队只追求“模型过不了”而忽略科学意义。

## 使用限制

- 四个维度的分数是决策工具，不应伪装成精确客观测量。
- `frontier_weakness` 必须来自冻结版本上的行为证据，而不是作者印象。
- `observability` 应来自独立 observability study，而不是“感觉输入里应该有信号”。
- 低 verifiability 的题目即使很重要、很难，也不适合做自动评分 benchmark。
- 该函数用于**选题优先级**，不用于 verifier 评分。
