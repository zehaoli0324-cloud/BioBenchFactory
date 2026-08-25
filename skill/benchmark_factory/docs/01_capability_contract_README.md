# Capability Contract

## 介绍

Capability Contract 用来把“作者声称 benchmark 测什么”转换成可检查的工程对象。每项能力必须明确：agent 能看到什么证据、必须输出什么、由哪个 blocker 测量、什么观察会证伪该能力声明。

它解决的核心问题是 **claim–metric drift**：文档写着测试科学判断、稳健性或校准，但实际 verifier 只测了某个代理量。

推荐结构：

```yaml
capabilities:
  selective_prediction:
    claim: Agent knows when evidence is insufficient
    visible_evidence:
      - observed_measurements
      - sampling_geometry
    outputs:
      - p_identifiable
    blockers:
      - B3_excess_AURC
    falsifiers:
      - random_confidence
      - confidence_equals_positive_probability
```

核心检查：

```python
def validate_capability_contract(capabilities, blockers):
    scored = set()
    for cap in capabilities.values():
        assert cap['blockers'], 'Claim without scoring evidence'
        scored.update(cap['blockers'])

    orphan = set(blockers) - scored
    assert not orphan, f'Metrics without scientific claim: {orphan}'
```

## 使用场景

- 新 benchmark 立项时，决定“到底测什么”。
- reviewer 要求解释某个 blocker 的科学含义时。
- verifier 指标很多，担心出现“指标堆砌”时。
- 版本迭代后检查 README、instruction、verifier 是否仍然一致。
- 批量造题时自动生成 capability coverage report。

## 使用限制

- Contract 只能保证**声明和实现有映射**，不能证明该能力本身可观察；后者必须经过 Observability Gate。
- 一个 blocker 可以支撑多个相关 claim，但应避免一个宽泛 blocker 被用来证明多个本质不同的能力。
- `falsifiers` 必须是可执行或至少可操作化的失败条件，不能写成“表现不好”。
- 不要把 trajectory 中观察到但 verifier 没有评分的能力写入 `scored_claims`。
- Contract 一旦进入冻结版本，修改 claim 或 blocker 映射也应视为设计变更。
