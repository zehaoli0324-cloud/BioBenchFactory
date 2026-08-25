#!/usr/bin/env python3
"""P5 — Score Self-Audit Layer.

原则：Score cannot outrun its evidence.
流程：Proposed Score → Self-Audit/Attack → Audited Score（audited = min(proposed, cap)）。

每个维度定义 cap 规则；candidate 必须先被尝试推翻，推不翻才保留原分。
"""
from __future__ import annotations

from typing import Any

SCHEMA_VERSION = "0.1.0"

# ---------------- 1. Scientific Importance — 15 ----------------
# Decision Consequence Test：判断错了会改变什么？
CONSEQUENCE_CAPS = {
    "none": 3,                          # 不影响任何后续决策
    "intermediate_analysis_only": 7,    # 只影响一个中间分析结果
    "interpretation": 11,               # 改变 biological interpretation
    "mechanism_claim": 15,              # 改变 mechanism / causal claim
    "experimental_design": 15,          # 改变 experiment selection
    "generalization_decision": 15,      # 改变泛化结论
}


def audit_scientific_importance(proposed: float, consequence: str, downstream_refs: list[str]) -> dict[str, Any]:
    cap = CONSEQUENCE_CAPS.get(consequence, 3)
    if not downstream_refs:
        cap = min(cap, 7)  # Remove-it test：无下游依赖 → 上限 7
    return {"proposed": proposed, "cap": cap, "audited": min(proposed, cap),
            "checks": {"consequence": consequence, "has_downstream_refs": bool(downstream_refs)},
            "reason": f"consequence={consequence}; cap={cap}"}


# ---------------- 2. Truth Quality — 20 ----------------
def audit_truth_quality(proposed: float, truth_type: str, truth_independence: str,
                        provenance_ok: bool, circularity_risk: bool) -> dict[str, Any]:
    cap = 20
    checks = {}
    # Truth Independence Attack：truth 与目标同规则 → 循环
    if circularity_risk or truth_independence == "low":
        cap = min(cap, 8)
        checks["circularity"] = "FAIL"
    else:
        checks["circularity"] = "PASS"
    # provenance 链：truth → EXP → DATA → location
    if not provenance_ok:
        cap = min(cap, 12)
        checks["provenance"] = "FAIL"
    else:
        checks["provenance"] = "PASS"
    # author interpretation 不能拿 17-20
    if truth_type in ("curated", "reproduced", "consensus"):
        cap = min(cap, 16)
        checks["type_cap"] = truth_type
    return {"proposed": proposed, "cap": cap, "audited": min(proposed, cap),
            "checks": checks, "reason": f"independence={truth_independence}; provenance={provenance_ok}"}


# ---------------- 3. Observability — 15 ----------------
def audit_observability(proposed: float, info_available: str) -> dict[str, Any]:
    """info_available: all / partial / missing。必要信息缺失 → G2 级失败（不是降分）。"""
    if info_available == "missing":
        return {"proposed": proposed, "cap": 0, "audited": 0,
                "checks": {"information_availability": "MISSING"}, "reason": "required info not visible"}
    cap = 10 if info_available == "partial" else 15
    return {"proposed": proposed, "cap": cap, "audited": min(proposed, cap),
            "checks": {"information_availability": info_available}, "reason": f"info={info_available}"}


# ---------------- 4. Frontier-Gap Prior — 15 ----------------
def audit_frontier_gap(proposed: float, cookbook_reducible: bool, required_failure_modes: list[str]) -> dict[str, Any]:
    cap = 15
    checks = {}
    # Reduction Test：能规约成固定 cookbook → ≤6
    if cookbook_reducible:
        cap = min(cap, 6)
        checks["cookbook_reduction"] = "FAIL_TO_REDUCE" if False else "REDUCIBLE"
    else:
        checks["cookbook_reduction"] = "NOT_REDUCIBLE"
    # Capability-composition：没有明确 failure mode 支撑 → ≤9
    if not required_failure_modes:
        cap = min(cap, 9)
        checks["required_failure_modes"] = "NONE"
    return {"proposed": proposed, "cap": cap, "audited": min(proposed, cap),
            "checks": checks, "reason": f"cookbook={cookbook_reducible}; fms={required_failure_modes}"}


# ---------------- 5. Naive Resistance — 10 ----------------
# Cheap Baseline Attack：best naive 表现决定 cap
NAIVE_CAPS = [
    (0.85, 2),   # naive >= 0.85 → 0-2
    (0.70, 4),   # >= 0.70 → 3-4
    (0.55, 6),   # >= 0.55 → 5-6
    (0.45, 8),   # >= 0.45 → 7-8
    (0.0, 10),   # < 0.45 → 9-10
]


def audit_naive_resistance(proposed: float, best_naive: float | None) -> dict[str, Any]:
    if best_naive is None:
        return {"proposed": proposed, "cap": 6, "audited": min(proposed, 6),
                "checks": {"naive_probe": "NOT_RUN"}, "reason": "no naive probe run; cap=6"}
    cap = 10
    for threshold, c in NAIVE_CAPS:
        if best_naive >= threshold:
            cap = c
            break
    return {"proposed": proposed, "cap": cap, "audited": min(proposed, cap),
            "checks": {"best_naive": best_naive}, "reason": f"best_naive={best_naive:.2f}; cap={cap}"}


# ---------------- 6. Instance Scalability — 10 ----------------
def audit_scalability(proposed: float, raw_units: int, independent_units: int) -> dict[str, Any]:
    """Independence Audit：评分按独立单位，不按 rows/raw units。"""
    if independent_units < raw_units:
        shrink = independent_units / max(raw_units, 1)
        cap = min(proposed, round(10 * min(shrink * 2, 1), 1))  # 每 50% 收缩扣一半
        cap = max(cap, 1)
    else:
        cap = proposed
    return {"proposed": proposed, "cap": cap, "audited": min(proposed, cap),
            "checks": {"raw_units": raw_units, "independent_units": independent_units},
            "reason": f"independent={independent_units} vs raw={raw_units}"}


# ---------------- 7. External Validity Potential — 5 ----------------
def audit_external_validity(proposed: float, has_validation_asset: bool,
                            independent_of_reference: bool) -> dict[str, Any]:
    cap = 5
    checks = {}
    if not has_validation_asset:
        cap = min(cap, 2)
        checks["validation_asset"] = "MISSING"
    else:
        checks["validation_asset"] = "PRESENT"
    if not independent_of_reference:
        cap = min(cap, 3)
        checks["independent_of_reference"] = "FAIL"
    else:
        checks["independent_of_reference"] = "PASS"
    return {"proposed": proposed, "cap": cap, "audited": min(proposed, cap),
            "checks": checks, "reason": f"asset={has_validation_asset}; independent={independent_of_reference}"}


# ---------------- 8. Leakage / Confound Resistance — 5 ----------------
def audit_leakage(proposed: float, shortcut_auc: float | None, group_disjoint_feasible: bool) -> dict[str, Any]:
    cap = 5
    checks = {}
    if shortcut_auc is not None:
        if shortcut_auc >= 0.85:
            cap = 1
        elif shortcut_auc >= 0.70:
            cap = 2
        elif shortcut_auc >= 0.55:
            cap = 3
        checks["shortcut_auc"] = shortcut_auc
    else:
        cap = min(cap, 3)
        checks["shortcut_probe"] = "NOT_RUN"
    if not group_disjoint_feasible:
        cap = min(cap, 2)
        checks["group_disjoint"] = "NOT_FEASIBLE"
    else:
        checks["group_disjoint"] = "FEASIBLE"
    return {"proposed": proposed, "cap": cap, "audited": min(proposed, cap),
            "checks": checks, "reason": f"shortcut_auc={shortcut_auc}; disjoint={group_disjoint_feasible}"}


# ---------------- 9. Engineering Feasibility — 5 ----------------
def audit_feasibility(proposed: float, probe: dict[str, Any]) -> dict[str, Any]:
    """Reproduction Cost Probe：data_accessible / formats_parseable / code_runs / manual_mapping。"""
    ok = sum([
        probe.get("data_accessible", False),
        probe.get("formats_parseable", False),
        probe.get("metadata_sufficient", False),
        probe.get("code_runs", False),
        not probe.get("manual_mapping_needed", True),
    ])
    cap = max(1, ok)  # 0-5 项 → cap 1-5
    return {"proposed": proposed, "cap": cap, "audited": min(proposed, cap),
            "checks": {"probe_score": ok}, "reason": f"probe={ok}/5; cap={cap}"}


# ---------------- 汇总 ----------------
def audit_all(scores: dict[str, Any]) -> dict[str, Any]:
    """对 candidate 的 scores 执行全部 audit，返回 audited scores + 明细。

    scores 期望结构：
    {
      "scientific_importance": {"proposed": 13, "consequence": "mechanism_claim", "downstream_refs": [...]},
      "truth_quality": {"proposed": 18, "truth_type": "experimental", "truth_independence": "high",
                         "provenance_ok": true, "circularity_risk": false},
      "observability": {"proposed": 12, "info_available": "all"},
      "frontier_gap_prior": {"proposed": 12, "cookbook_reducible": false, "required_failure_modes": ["F3","F4"]},
      "naive_resistance": {"proposed": 7, "best_naive": 0.52},
      "instance_scalability": {"proposed": 8, "raw_units": 2040, "independent_units": 58},
      "external_validity_potential": {"proposed": 4, "has_validation_asset": true, "independent_of_reference": true},
      "leakage_confound_resistance": {"proposed": 4, "shortcut_auc": 0.45, "group_disjoint_feasible": true},
      "engineering_feasibility": {"proposed": 4, "probe": {"data_accessible": true, ...}},
    }
    """
    AUDITORS = {
        "scientific_importance": ("scientific_importance", audit_scientific_importance,
                                  ("consequence", "downstream_refs")),
        "truth_quality": ("truth_quality", audit_truth_quality,
                          ("truth_type", "truth_independence", "provenance_ok", "circularity_risk")),
        "observability": ("observability", audit_observability, ("info_available",)),
        "frontier_gap_prior": ("frontier_gap_prior", audit_frontier_gap,
                               ("cookbook_reducible", "required_failure_modes")),
        "naive_resistance": ("naive_resistance", audit_naive_resistance, ("best_naive",)),
        "instance_scalability": ("instance_scalability", audit_scalability, ("raw_units", "independent_units")),
        "external_validity_potential": ("external_validity_potential", audit_external_validity,
                                        ("has_validation_asset", "independent_of_reference")),
        "leakage_confound_resistance": ("leakage_confound_resistance", audit_leakage,
                                        ("shortcut_auc", "group_disjoint_feasible")),
        "engineering_feasibility": ("engineering_feasibility", audit_feasibility, ("probe",)),
    }
    audited: dict[str, Any] = {}
    total_proposed = total_audited = 0.0
    for key, (name, fn, argnames) in AUDITORS.items():
        spec = scores.get(key, {})
        proposed = spec.get("proposed", 0)
        args = tuple(spec.get(a) for a in argnames)
        res = fn(proposed, *args)
        audited[key] = res
        total_proposed += proposed
        total_audited += res["audited"]
    audited["_total"] = {"proposed": total_proposed, "audited": total_audited,
                         "delta": total_proposed - total_audited}
    return audited


def main() -> int:
    import argparse
    import json
    from pathlib import Path
    ap = argparse.ArgumentParser(description="P5 Score Self-Audit")
    ap.add_argument("--scores", required=True, help="scores spec JSON path")
    ap.add_argument("--out", default="", help="output path")
    args = ap.parse_args()
    spec = json.loads(Path(args.scores).read_text(encoding="utf-8"))
    result = audit_all(spec)
    out = Path(args.out) if args.out else Path(args.scores).with_name("score_audit.json")
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result["_total"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
