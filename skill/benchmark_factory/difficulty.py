"""L7 — Difficulty Priority / Capability Inversion：下一批 benchmark 测什么。

核心思想：不是"找 frontier 最弱的地方"，而是同时考虑
科学价值 × 可观察性 × frontier 弱点 × 可验证性（乘法）。

任何关键维度接近 0 → 题目优先级显著降低（false-consensus 案例：
frontier weakness 高但 observability=0 → priority=0）。

文档：benchmark_factory/docs/20_difficulty_priority_README.md
"""


def difficulty_priority(scientific_value, observability, frontier_weakness, verifiability):
    """选题优先级（用于 proposal triage，不用于 verifier 评分）。

    注意：frontier_weakness 必须来自冻结版本上的行为证据，不是作者印象；
    observability 应来自独立 observability study，不是"感觉输入里应该有信号"。
    """
    return scientific_value * observability * frontier_weakness * verifiability
