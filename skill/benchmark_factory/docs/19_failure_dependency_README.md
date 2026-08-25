# Failure Dependency Graph / Root-Cause Diagnosis

## 介绍

Blocker 往往存在依赖关系。Calibration、selective prediction 和 probability quality 都可能依赖底层 discrimination；若 B1 崩溃，B2/B3/B6 同时失败并不代表三个独立能力缺陷。Failure Dependency Graph 用来把“失败数量”转换成“根因层级”。

```python
DEPENDENCIES = {
    'calibration': ['discrimination'],
    'selective_prediction': ['discrimination'],
    'probability_quality': ['discrimination'],
    'external_selectivity': ['hidden_prediction', 'uncertainty_ordering'],
    'robustness_awareness': ['model_sensitivity_estimation'],
}


def root_causes(failed, dependencies):
    roots = []
    for metric in failed:
        parents = dependencies.get(metric, [])
        if not any(parent in failed for parent in parents):
            roots.append(metric)
    return roots
```

## 使用场景

- frontier 一次失败多个 blockers 时。
- 想回答“真正需要改进的是 representation、decision 还是 calibration”。
- 生成 trial analysis report。
- 下一版 benchmark 设计时避免继续叠加下游指标。

## 使用限制

- Dependency graph 是领域/任务假设，不是自动发现的因果图。
- “parent failed”不意味着 child failure 完全由 parent 导致，仍应做条件诊断。
- 不能为了减少失败数量随意声明依赖；每条边应有明确统计或算法语义。
- 对某些任务，calibration 可以在低 discrimination 下仍有独立信息，因此需要结合具体 metric 定义。
- 最好同时报告 raw blocker scores 和 root-cause interpretation，不要只给压缩结论。
