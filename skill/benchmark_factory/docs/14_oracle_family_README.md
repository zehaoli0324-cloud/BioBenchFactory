# Independent Oracle Family

## 介绍

Oracle Family 用多个**方法学独立但科学上都合理**的实现证明 verifier 接受的是目标能力，而不是作者唯一代码路径。一个 oracle 通过只能证明“参考实现能通过”；多个不同 oracle 通过，才更接近证明 verifier 的有效解空间不是单点。

建议至少三种差异来源：

```text
Oracle A: variance + mean aggregation
Oracle B: robust dispersion + median aggregation
Oracle C: trimmed response + IQR aggregation
```

通用接口：

```python
class Oracle:
    name: str

    def predict(self, visible_input):
        return {
            'decision': ...,
            'probability': ...,
            'uncertainty': ...,
            'stability': ...,
            'hidden_prediction': ...,
        }
```

## 使用场景

- verifier 冻结前验证 valid solution space。
- 指标较多，担心某个合法方法因实现细节被误杀。
- benchmark 披露的是任务语义而非参考算法时。
- 需要为 threshold preregistration 提供 valid score envelope。

## 使用限制

- “三个 oracle”不能只是同一函数换 random seed；必须有实质方法差异。
- Oracle 只能使用 agent 可见输入，除非某个内部 oracle 专门用于 truth sanity check，且不得参与 agent-output threshold calibration。
- 不应要求所有 oracle 每个连续指标数值相同；目标是行为合法并通过 intended blockers。
- Oracle 过强到直接访问 hidden truth 会破坏意义。
- 如果不同合理 oracle 无法同时通过，优先怀疑 verifier 过窄，而不是调每个 oracle 贴合实现。
