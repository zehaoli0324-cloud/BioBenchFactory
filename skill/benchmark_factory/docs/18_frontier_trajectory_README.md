# Frontier Trajectory Capture

## 介绍

Frontier Evaluation 不只保存 reward，还要保存 agent 的完整可审计行为轨迹：读取了什么、尝试了什么表示、调用了什么工具、在哪一步形成错误假设、是否出现自我修正。其目标是形成 **capability profile**，而不是简单给任务贴“难/易”标签。

推荐最小记录：

```json
{
  "run_id": "...",
  "benchmark_version": "V20",
  "freeze_manifest_sha256": "...",
  "agent": "...",
  "model": "...",
  "messages": [],
  "tool_calls": [],
  "final_output": {},
  "blocker_scores": {},
  "reward": 0
}
```

## 使用场景

- 第一次 frozen frontier run。
- agent 失败后做根因分析。
- 下一版 benchmark 的能力画像反向设计。
- 比较不同模型“同样失败，但失败机制不同”的情况。

## 使用限制

- 不能把 V20 frontier trajectory 用来修改 V20 后再重新宣称“首跑”；任何设计反馈应进入 V21。
- 轨迹解释存在主观性，能力画像应区分“直接观察”与“推断”。
- Agent 可能使用未显式 verbalize 的内部推理，因此轨迹只能观察行为证据，不能声称完整读取其思维过程。
- 工具错误、依赖缺失、环境故障必须和科学能力失败分开标注。
- 不应只审计 final answer；很多 shortcut、误解和自纠正只在轨迹中可见。
