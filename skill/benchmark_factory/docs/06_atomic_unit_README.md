# Atomic Scientific Unit

## 介绍

Atomic Unit 规定“一个独立科学实体只能生成一个 query，除非明确证明多 query 不会产生信息泄漏”。它解决最常见的 benchmark 泄漏之一：同一 trajectory、patient、specimen、compound 或实验对象被拆成多个 query，导致 agent 可从兄弟样本恢复隐藏信息。

```python
def enforce_atomic_units(records, unit_key):
    units = [unit_key(r) for r in records]
    assert len(units) == len(set(units)), \
        'Same scientific unit appears in multiple queries'
```

## 使用场景

- 一条完整 trajectory 被不同 mask 切成多个题目时。
- 同一 patient 有多个 visit / endpoint。
- 同一组织切片有多个区域。
- 同一 compound/context 有多个 condition，可以互相暴露答案结构。
- benchmark 支持批量输入，agent 能跨 query 比较信息时。

## 使用限制

- `unit_key` 必须反映**真正的信息共享边界**，不能只用 query_id。
- “1 unit → 1 query”是安全默认，不是绝对规则。若业务目标本来就是跨 query joint inference，可以放宽，但必须重新设计 leakage model。
- 有些数据存在更高层共享结构，例如多个 compounds 来自同一 plate；atomic-unit 唯一性并不能覆盖这些 batch 泄漏。
- 不能仅检查最终 query_id 唯一；要检查原始 provenance key 唯一。
- 去重也应覆盖 exact / near-duplicate signatures，而不只是 entity id。
