# Evidence Graph Schema（P3 强制化）

> 2026-08-24。Evidence Graph 从"建议"升级为 Stage 0 **prerequisite**——没有有效的 Evidence Graph，不得进入扫描和候选生成。
> 依赖顺序：Paper/Supplement/Data → Evidence Graph → VALIDATE → Asymmetry Scanner → Candidates。

## Schema（JSON）

```json
{
  "paper_id": "xxx",

  "entities": {
    "genes": [],
    "proteins": [],
    "compounds": [],
    "cell_lines": [],
    "organisms": []
  },

  "experimental_units": [],

  "interventions": [
    {"id": "", "type": "", "target": "", "context": ""}
  ],

  "measurements": [
    {"id": "", "modality": "", "context": "", "time": "", "dose": "", "source_location": ""}
  ],

  "controls": [],

  "comparisons": [],

  "claims": [
    {"id": "", "claim": "", "evidence_ids": []}
  ],

  "validations": [
    {"id": "", "type": "", "validates_claim": "", "source_location": ""}
  ],

  "trajectory": [
    {"step_id": "R1", "action": "", "evidence_generated": "", "enabled_next_step": ""}
  ]
}
```

## 关键：trajectory 字段（新增）

Evidence Graph 不仅要回答"有哪些实体和实验"，还要回答"科研按什么逻辑顺序发生"——这支撑 replay_point（E1）。trajectory 的 step_id（R1, R2...）就是 replay contract 的 stage_id 来源。

## Completeness Gate（validation）

```python
def validate_evidence_graph(graph) -> dict:
    checks = {
        "has_experimental_unit": len(graph.get("experimental_units", [])) >= 1,
        "has_measurement": len(graph.get("measurements", [])) >= 1,
        "has_comparison": len(graph.get("comparisons", [])) >= 1,
        "has_claim_or_outcome": len(graph.get("claims", [])) >= 1,
        "trajectory_length": len(graph.get("trajectory", [])) >= 2,
        "evidence_has_source": all(
            m.get("source_location") for m in graph.get("measurements", [])
        ),
    }
    return {"pass": all(checks.values()), "checks": checks}


def run_stage0(source):
    graph = build_evidence_graph(source)      # LLM 结构化抽取
    result = validate_evidence_graph(graph)
    if not result["pass"]:
        raise ValueError(f"EVIDENCE_GRAPH_INCOMPLETE: {result['checks']}")
    scan = run_asymmetry_scan(graph)          # mining.py 消费 graph
    candidates = expand_candidates(graph=graph, scan=scan)
    ...
```

EVIDENCE_GRAPH_INCOMPLETE 时**停止候选生成**，不降级为"继续但标记警告"。

## 执行纪律

- 禁止"evidence_graph 存在才用，不存在就跳过"——它是 prerequisite 不是 optional
- graph 由 LLM 结构化抽取（prompt 输出固定 JSON），但 completeness gate 是机器检查
- 扫描器（mining.py）同时消费原始文本 + graph（graph_signal 提升置信度），但 graph 缺失时扫描器仍可跑 16/16——graph 的价值是提升科学判断质量，不是扫描的开关
