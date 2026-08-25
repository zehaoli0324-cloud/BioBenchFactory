# Leakage Audit

## 介绍

Leakage Audit 是实例冻结前的独立 QA 层，检查 agent 是否能通过重复样本、metadata、排序、兄弟 query、近重复向量或构建产物获得隐藏答案。建议把 leakage audit 视为 blocker 之前的 **Gate 0**：任何真正泄漏都优先于难度问题处理。

推荐审计维度：

```text
L1 atomic-unit uniqueness
L2 exact signature duplication
L3 near-duplicate similarity
L4 observed/hidden overlap
L5 metadata / order leakage
L6 condition × context balance
L7 entity diversity inside key subsets
```

示例：

```python
def audit_atomic_uniqueness(df, unit_cols):
    n_query = df['query_id'].nunique()
    n_unit = df[unit_cols].drop_duplicates().shape[0]
    return {'pass': n_query == n_unit,
            'n_query': n_query,
            'n_unit': n_unit}
```

## 使用场景

- benchmark instance 第一次生成后、truth 计算前。
- 改变 sampler、mask 分配或 serialization 后。
- reviewer 怀疑 query 间信息泄漏时。
- agent 异常高分，怀疑 shortcut / metadata leakage 时。

## 使用限制

- “没找到泄漏”不等于证明不存在泄漏。Audit 应结合领域知识持续扩展。
- 近重复检测阈值必须与数据类型匹配；例如 cosine 0.99999 对某些标准化组学合理，对图像 embedding 未必合理。
- 不要把 agent 的异常策略自动归因于泄漏；先复现实证。
- metadata leakage 不只来自显式列，也可能来自文件路径、query 顺序、缺失模式、浮点格式和 serialization。
- Leakage audit 一旦发现真泄漏，可以在 freeze 后作为允许修复的例外，但修复后应重新生成版本/哈希并完整回归。
