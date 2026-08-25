# Invalid Baseline Responsibility Matrix

## 介绍

Responsibility Matrix 给每个 naive / shortcut baseline 指定它**应该攻击哪个 verifier 漏洞**。核心原则：一个 invalid baseline 不需要在所有指标上失败；但它必须在负责拦截它的 blocker 上失败。

```python
RESPONSIBILITY = {
    'random': {'discrimination', 'calibration'},
    'always_positive': {'discrimination', 'sentinel_fpr'},
    'always_negative': {'discrimination', 'sentinel_tpr'},
    'geometry_only': {'within_geometry_discrimination'},
    'good_probability_random_stability': {'robustness_awareness'},
    'good_reference_bad_prediction': {'external_validity'},
}
```

## 使用场景

- 构建 anti-naive census。
- 判断某个 blocker 是否真正有独立作用。
- threshold preregistration 时决定每个 blocker 的 intended-invalid 集合。
- reviewer 质疑“为什么这个 baseline 某项指标能过”时。

## 使用限制

- Responsibility 必须在看 frontier 结果前确定。
- baseline 应代表**真实可能的 shortcut 或错误策略**，而不是刻意构造的荒谬输出。
- 不要要求每个 blocker 拦截所有 invalid baselines；这会导致 threshold 过严和指标职责混乱。
- 如果一个 baseline 在其责任 blocker 上通过，说明 blocker 或 baseline 定义有问题，应先修设计而不是直接收紧阈值。
- 同一 baseline 可以攻击多个漏洞，但责任集合应保持最小、可解释。
