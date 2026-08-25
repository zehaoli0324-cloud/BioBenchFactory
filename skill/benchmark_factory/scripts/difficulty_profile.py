#!/usr/bin/env python3
"""Task-Profiled Difficulty — 修复 fixed-axis rubric 的维度偏置。

校准实验暴露：V20（GPT 1/11 的 hard 任务）在固定六轴 rubric 下只有 ~60，
因为 mechanism 权重 20 对 identifiability 类任务是人工天花板。

修复原则：N/A ≠ low ability。
- 8 个难度轴：R(representation) S(sparse) I(identifiability) M(mechanism)
  U(uncertainty) E(experiment design) G(generalization) H(long-horizon)
- 每个轴三态：REQUIRED / OPTIONAL / NOT_APPLICABLE（N/A 不进分母）
- 5 个任务画像：IDENTIFIABILITY / MECHANISM_CAUSAL / EXPERIMENT_DESIGN / DATA_ANALYSIS / HYBRID
- breadth/coupling guard：单轴难不能 PRIME；多轴同时工作或 cascading 才行
"""
from __future__ import annotations

from typing import Any, Dict

AXES = {
    "R": "representation_measurement",
    "S": "sparse_incomplete_evidence",
    "I": "model_adequacy_identifiability",
    "M": "mechanism_causal_discrimination",
    "U": "uncertainty_abstention",
    "E": "experimental_design_falsification",
    "G": "generalization_domain_shift",
    "H": "long_horizon_cascading",
}

# 5 个任务画像：required（进分母）> optional（有分才进）> na（排除）
PROFILES: Dict[str, Dict[str, Any]] = {
    "IDENTIFIABILITY": {
        "required": {"S": 0.30, "I": 0.35, "U": 0.25, "H": 0.10},
        "optional": {"R": 0.5, "G": 0.5},
        "na": {"M", "E"},
    },
    "MECHANISM_CAUSAL": {
        "required": {"M": 0.40, "E": 0.25, "S": 0.20, "U": 0.15},
        "optional": {"I": 0.5, "G": 0.5},
        "na": {"R", "H"},
    },
    "EXPERIMENT_DESIGN": {
        "required": {"E": 0.50, "U": 0.30, "S": 0.20},
        "optional": {"M": 0.5, "G": 0.5},
        "na": {"R", "I", "H"},
    },
    "DATA_ANALYSIS": {
        "required": {"R": 0.30, "S": 0.20, "I": 0.20, "U": 0.15, "H": 0.15},
        "optional": {"G": 0.5, "M": 0.5},
        "na": {"E"},
    },
    "HYBRID": {
        "required": {"R": 0.15, "S": 0.15, "I": 0.15, "M": 0.15, "U": 0.15,
                     "E": 0.10, "G": 0.10, "H": 0.05},
        "optional": {},
        "na": set(),
    },
}

# archetype → profile 自动推断
ARCHETYPE_PROFILE = {
    "A01": "EXPERIMENT_DESIGN",
    "A02": "MECHANISM_CAUSAL",
    "A03": "IDENTIFIABILITY",
    "A04": "HYBRID",
    "A05": "DATA_ANALYSIS",
    "A06": "DATA_ANALYSIS",
    "A07": "MECHANISM_CAUSAL",
    "A08": "MECHANISM_CAUSAL",
    "A09": "IDENTIFIABILITY",
    "A10": "HYBRID",
    "A11": "DATA_ANALYSIS",
    "A12": "HYBRID",
}
for d in ("D01", "D02", "D03", "D04", "D05", "D06", "D07", "D08", "D09", "D10", "D11", "D12"):
    ARCHETYPE_PROFILE[d] = "DATA_ANALYSIS"


def profile_difficulty(profile: str, scores: Dict[str, float]) -> float:
    """按画像加权：N/A 不进分母；OPTIONAL 有分才计入（×0.5）。scores 每轴 0-100。"""
    p = PROFILES.get(profile, PROFILES["HYBRID"])
    num = den = 0.0
    for axis, w in p["required"].items():
        num += min(scores.get(axis, 0), 100) * w
        den += w
    for axis, w in p["optional"].items():
        if axis in scores and scores.get(axis, 0) > 0:
            num += min(scores[axis], 100) * w * 0.5
            den += w * 0.5
    return num / den if den else 0.0


def applicable_axes(profile: str, scores: Dict[str, float]) -> set:
    """该 profile 的适用轴：required 全算 + optional 有分才算（N/A 不参与 breadth）。"""
    p = PROFILES.get(profile, PROFILES["HYBRID"])
    axes = set(p["required"])
    axes |= {axis for axis in p["optional"] if scores.get(axis, 0) > 0}
    return axes


def breadth_cap(profile: str, raw: float, scores: Dict[str, float], coupled: bool = False) -> float:
    """breadth/coupling guard：只统计适用轴（N/A 轴不计入 high_axes，修复 N/A 泄漏）。"""
    axes = applicable_axes(profile, scores)
    high_axes = sum(1 for a in axes if scores.get(a, 0) >= 70)
    if high_axes <= 1:
        cap = 65
    elif high_axes == 2:
        cap = 82
    elif not coupled:
        cap = 90
    else:
        cap = 100
    return min(raw, cap)


def axis_scores_from_reasoning(reasoning: Dict[str, Any]) -> Dict[str, float]:
    """把 6 维 reasoning（0-20）映射到 8 轴（0-100）。缺失轴 = 0（不假装存在，OPTIONAL 不计入）。"""
    r = {k: min(v, 20) / 20 * 100 for k, v in reasoning.items()}
    return {
        "R": r.get("representation_choice", 0),
        "S": r.get("sparse_incomplete_evidence", 0),
        "I": r.get("model_criticism_identifiability", 0),
        "M": r.get("mechanistic_alternatives", 0),
        "U": r.get("uncertainty_claim_boundary", 0),
        "E": r.get("experimental_causal_reasoning", 0),
        "G": r.get("cross_context", 0),   # 无映射 = 0（OPTIONAL 不计入）
        "H": r.get("long_horizon", 0),    # 无映射 = 0
    }


def compute_difficulty(profile: str, reasoning: Dict[str, Any], coupled: bool = False) -> float:
    """完整流程：6 维 reasoning → 8 轴 → 画像加权 → breadth cap。"""
    axes = axis_scores_from_reasoning(reasoning)
    raw = profile_difficulty(profile, axes)
    return breadth_cap(profile, raw, axes, coupled)


def infer_profile(archetype: str) -> str:
    return ARCHETYPE_PROFILE.get(archetype, "HYBRID")


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Task-Profiled Difficulty")
    ap.add_argument("--profile", default="IDENTIFIABILITY")
    ap.add_argument("--reasoning", default='{"sparse_incomplete_evidence":17,"model_criticism_identifiability":18,"uncertainty_claim_boundary":17}')
    ap.add_argument("--coupled", action="store_true")
    args = ap.parse_args()
    import json
    r = json.loads(args.reasoning)
    d = compute_difficulty(args.profile, r, args.coupled)
    print(f"profile={args.profile} difficulty={d:.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
