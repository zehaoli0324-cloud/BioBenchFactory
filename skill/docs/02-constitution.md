# 三条宪法（Constitution）

> Benchmark Factory 不可违反的不变量。违反任何一条 = 该版本作废，不修补，进下一版本。

## Constitution 1 — No hidden outcome in construction

```
sampling
masking
condition assignment
quota allocation
```

必须 outcome-blind（分配时看不到 y、difficulty、hidden outcome、oracle score、frontier result）。

否则 benchmark 会偷偷变成 difficulty-selected dataset，测的不是能力而是作者的选择偏差。

V20 落地：outcome-blind 确定性 hash（MASK_SEED="20260822"），sampler API 不接收 truth 参数；1 trajectory → 1 query 防泄漏；L1-L7 泄漏审计。

## Constitution 2 — No self-referential validity

reference model agreement ≠ real-world correctness。

任何科学 benchmark 最终都应该尽可能有 external observation / withheld experiment / independent measurement / future outcome 约束它。

这就是 B8 的本质：agent 的 uncertainty 必须与真实 withheld 结果对照（Spearman + selective validity + 绝对质量），而不是"作者定义的 self-consistent"。

V20 落地：H4 只是 reference proxy；real hidden-dose NRMSE 是 external reality。

## Constitution 3 — No post-frontier redesign within a version

```
oracle → naive census → threshold → verifier → FREEZE → frontier
```

顺序不可逆。第一次 frontier result 之后，任何设计变化 = next version。

这是防止 benchmark 过拟合 frontier 的核心。合法：V19 frontier 失败 → 设计 V20。不合法：V20 frontier FAIL → 修改 V20 threshold/verifier。

V20 落地：A7-A12 Gates 序列；freeze 后只允许 verifier bug / data corruption / true leakage 例外。

---

## 推论

- Constitution 1 保证 benchmark 是"编译"出来的，不是"挑选"出来的
- Constitution 2 保证 benchmark 测的是现实对应物，不是自洽幻觉
- Constitution 3 保证 benchmark 的难度是测量出来的，不是针对某个模型调出来的
