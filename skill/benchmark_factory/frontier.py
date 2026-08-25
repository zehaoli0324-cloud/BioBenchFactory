"""L7 — Frontier Diagnosis：trajectory capture + capability profile。

Frontier 的作用不是"给 benchmark 打难度分"，而是生成能力画像。
难度 = Scientific Value × Observability × Frontier Weakness × Verifiability（乘法）。
"""
from typing import List


def difficulty_priority(scientific_value, observability, frontier_weakness, verifiability):
    """frontier weakness 高但 observability=0 → priority=0（false-consensus 案例）。"""
    return scientific_value * observability * frontier_weakness * verifiability


def capability_profile(trajectory, failed_blockers: List[str]) -> dict:
    """从 trajectory + blocker 失败定位能力画像。TODO: 与 diagnosis.root_causes 联动。"""
    # TODO: 实现 trajectory 解析 + 失败定位（V20 用 agent_codex.txt + verifier_test-stdout.txt）
    raise NotImplementedError("V20 分析见 gpt56_trial/gpt56_trial_analysis_report.md")
