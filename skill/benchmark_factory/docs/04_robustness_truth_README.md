# Robustness Truth / Decision Fragility

## 介绍

Robustness Truth 不重新定义主 ground truth，而是问：**在一组预先规定、科学上合理的分析变体下，结论是否稳定。**

最小实现：

```python
def decision_fragility(base_method, variants, sample):
    base = base_method(sample).decision

    flips = 0
    for method in variants:
        if method(sample).decision != base:
            flips += 1

    return {
        'n_flips': flips,
        'fragile': flips >= 2,
    }
```

可扩展成连续稳定度：

```python
stability = n_variants_agreeing_with_base / n_valid_variants
```

## 使用场景

- 任务要求 agent 判断“结论是否依赖某个建模假设”。
- 主 truth 使用模型集合，想测试 leave-one-model-out 稳定性。
- 统计分析中存在若干公认合理选择：不同 normalization、不同但合理的模型族、不同聚合器。
- 想区分“主判断正确”与“知道自己的判断很脆弱”。

## 使用限制

- Variant set 必须在 frontier 之前冻结；不能看到 agent 的方法后专门加入能打击它的 perturbation。
- 变体必须保持**同一个科学问题**。如果 perturbation 改变了 target definition，它不再是 robustness test。
- 不要把明显错误或病态模型当成“合理变体”来人为增加 flip。
- 模型拟合失败要有预定义处理策略；否则 stability 会变成软件稳定性指标。
- 变体高度重复会让稳定度虚高，应尽量覆盖不同合理假设而不是同一算法的小参数抖动。
- Robustness 与 external validity 不同：一个结论可以对方法很稳定但现实中仍然错。
