#!/usr/bin/env python3
"""Paper Benchmark Mining Cube — 挖掘完备性审计。

7 个科研素材面 × 2 个扩题轴（T 变换 × F 失败模式）→ Opportunity Matrix。
核心："为什么这篇论文只有 3 个好候选"必须是可审计结论：
- M1-M7 全部检查过
- 每个适用 T×F 组合有状态（NOT_CHECKED/NOT_APPLICABLE/CANDIDATE_GENERATED/REJECTED/PROMOTED）
- generated = promoted + rejected + diagnostic
- 独立 Saturation Test（NovelValidRate ≤ 10%）
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List

SCHEMA_VERSION = "0.1.0"


class OpportunityStatus(str, Enum):
    NOT_CHECKED = "NOT_CHECKED"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    CANDIDATE_GENERATED = "CANDIDATE_GENERATED"
    REJECTED = "REJECTED_AFTER_REVIEW"
    PROMOTED = "PROMOTED"


# ---------------- M 面定义 ----------------
M_SURFACES = {
    "M1_claims": "Scientific Question / Hypothesis / Claim",
    "M2_experiments": "Experiment / Experimental Design",
    "M3_relations": "Scientific Relations / Discovery Trajectory",
    "M4_measurements": "Measurement / Data / Instrument",
    "M5_pipelines": "Analysis / Statistics / Model Pipeline",
    "M6_contexts": "Context / Variation / Generalization Structure",
    "M7_validation": "Validation / Truth / Data Provenance",
}

# ---------------- T 轴：变换 ----------------
TRANSFORMATIONS = {
    "HIDE": "hide real outcome",
    "SHIFT": "shift condition/context",
    "RECONSTRUCT": "reconstruct hidden measurement",
    "COMPARE": "compare candidates",
    "DIAGNOSE": "diagnose artifact/error",
    "FALSIFY": "what would falsify",
    "ABSTAIN": "abstain where insufficient",
    "CHOOSE_NEXT": "choose next experiment",
    "GENERALIZE": "cross-context generalization",
    "REPRODUCE": "reproduce analysis",
    "CLAIM_BOUNDARY": "what claim is supported",
    "ROBUSTNESS": "robustness to analysis choice",
}

# ---------------- F 轴：失败模式 ----------------
FAILURE_MODES = [f"F{i}" for i in range(1, 11)]

# ---------------- 适用性规则（防笛卡尔积） ----------------
# object type → 适用 T；每个 T → 相关 F
APPLICABLE: Dict[str, Dict[str, List[str]]] = {
    "KO": {
        "HIDE": ["F5", "F6"], "DIAGNOSE": ["F2"], "FALSIFY": ["F6"],
        "CHOOSE_NEXT": ["F9"], "CLAIM_BOUNDARY": ["F7"], "GENERALIZE": ["F8"],
    },
    "DOSE_SERIES": {
        "HIDE": ["F3", "F4"], "SHIFT": ["F8"], "RECONSTRUCT": ["F3"],
        "ABSTAIN": ["F7"], "CHOOSE_NEXT": ["F9"], "ROBUSTNESS": ["F4"],
    },
    "RNA_SEQ_PIPELINE": {
        "REPRODUCE": ["F10"], "DIAGNOSE": ["F2"], "ROBUSTNESS": ["F4"],
        "GENERALIZE": ["F8"],
    },
    "RELATION": {
        "HIDE": ["F5", "F6"], "FALSIFY": ["F6"], "CHOOSE_NEXT": ["F9"],
        "CLAIM_BOUNDARY": ["F7"], "GENERALIZE": ["F8"],
    },
    "CLAIM": {
        "FALSIFY": ["F6"], "CLAIM_BOUNDARY": ["F7"], "GENERALIZE": ["F8"],
        "CHOOSE_NEXT": ["F9"],
    },
    "MEASUREMENT": {
        "DIAGNOSE": ["F2"], "ROBUSTNESS": ["F4"], "ABSTAIN": ["F7"],
    },
    "PIPELINE": {
        "REPRODUCE": ["F10"], "DIAGNOSE": ["F2"], "ROBUSTNESS": ["F4"],
    },
    "CONTEXT": {
        "GENERALIZE": ["F8"], "SHIFT": ["F8"], "ABSTAIN": ["F7"],
    },
    "VALIDATION": {
        "HIDE": ["F3", "F4"], "COMPARE": ["F5"], "ROBUSTNESS": ["F4"],
    },
}

# object type 识别：从 experiment_type 推断
TYPE_TO_OBJECT = {
    "knockout": "KO", "knockdown": "KO", "overexpression": "KO",
    "rescue": "KO", "inhibitor": "KO", "drug_treatment": "KO",
    "dose_response": "DOSE_SERIES", "time_course": "DOSE_SERIES",
    "sequencing": "RNA_SEQ_PIPELINE",
}


@dataclass
class OpportunityCell:
    source_id: str
    surface: str
    transformation: str
    failure_modes: List[str]
    status: OpportunityStatus
    reason: str | None = None

    def to_dict(self) -> Dict[str, Any]:
        return {"source_id": self.source_id, "surface": self.surface,
                "transformation": self.transformation, "failure_modes": self.failure_modes,
                "status": self.status.value, "reason": self.reason}


# ---------------- M 面对象提取 ----------------
def collect_m_surfaces(rm: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    """从 research_map 提取 M1-M7 对象。"""
    out: Dict[str, List[Dict[str, Any]]] = {k: [] for k in M_SURFACES}
    exps = rm.get("experiments", [])

    # M1 claims
    for c in rm.get("claims", []):
        out["M1_claims"].append({"id": c.get("id", "CLAIM"), "claim": c.get("claim", "")[:80]})

    # M2 experiments（major 优先）
    for e in exps:
        eid = e.get("experiment_id", "?")
        types = set(e.get("experiment_type", []))
        obj_type = None
        for t in ("dose_response", "time_course"):
            if t in types:
                obj_type = "DOSE_SERIES"; break
        if obj_type is None:
            for t in ("knockout", "knockdown", "overexpression", "rescue", "inhibitor", "drug_treatment"):
                if t in types:
                    obj_type = "KO"; break
        if obj_type is None and types:
            obj_type = "RNA_SEQ_PIPELINE" if ("sequencing" in types) else None
        out["M2_experiments"].append({"id": eid, "object_type": obj_type,
                                      "major": e.get("importance", {}).get("is_major", False)})

    # M3 relations：从 experimental_chain 相邻对生成 + 关系类型分类
    # 评审的 7 种类型：OBSERVATION→FOLLOWUP / ASSOCIATION→PERTURBATION / KO→RESCUE /
    # MECHANISM→INHIBITOR / DISCOVERY→ORTHOGONAL / MODEL→FALSIFICATION / PRIMARY→EXTERNAL
    chain = rm.get("experimental_chain", [])
    exp_by_id = {e.get("experiment_id"): e for e in exps}
    for i in range(len(chain) - 1):
        a, b = chain[i], chain[i + 1]
        ra, rb = a.get("experiment_ref", "?"), b.get("experiment_ref", "?")
        rtype = classify_relation(exp_by_id.get(ra), exp_by_id.get(rb))
        out["M3_relations"].append({"id": f"REL_{i+1:03d}", "source": ra, "target": rb,
                                    "relation_type": rtype})

    # M4 measurements：实验卡的 measurement 聚合（去重）
    seen_m = set()
    for e in exps:
        for m in e.get("measurement", {}).get("modalities", []):
            if m not in seen_m:
                seen_m.add(m)
                out["M4_measurements"].append({"id": f"MEAS_{m}", "modality": m})

    # M5 pipelines
    for i, p in enumerate(rm.get("analysis_pipelines", [])):
        out["M5_pipelines"].append({"id": p.get("id", f"PIPE_{i+1:03d}"),
                                    "operation": p.get("operation", "")[:60]})

    # M6 contexts：从所有实验 design 聚合变化轴
    axes = set()
    for e in exps:
        d = e.get("design", {})
        if d.get("doses"): axes.add("dose")
        if d.get("timepoints"): axes.add("time")
        if d.get("cell_types"): axes.add("cell_type")
        if d.get("groups"): axes.add("group")
        if d.get("controls"): axes.add("control")
    for a in axes:
        out["M6_contexts"].append({"id": f"CTX_{a}", "axis": a})

    # M7 validation
    for a in rm.get("data_assets", []):
        out["M7_validation"].append({"id": a.get("accession", "DATA"),
                                     "role": a.get("role", "")})
    return out


def object_type_of(obj: Dict[str, Any], surface: str) -> str:
    if surface == "M1_claims":
        return "CLAIM"
    if surface == "M3_relations":
        return "RELATION"
    if surface == "M4_measurements":
        return "MEASUREMENT"
    if surface == "M5_pipelines":
        return "PIPELINE"
    if surface == "M6_contexts":
        return "CONTEXT"
    if surface == "M7_validation":
        return "VALIDATION"
    return obj.get("object_type") or "RNA_SEQ_PIPELINE"


def classify_relation(src_exp: Dict[str, Any] | None, tgt_exp: Dict[str, Any] | None) -> str:
    """M3 关系类型分类（评审的 7 种 scientific relations）。"""
    if src_exp is None or tgt_exp is None:
        return "TRAJECTORY_STEP"
    s_types = set(src_exp.get("experiment_type", []))
    t_types = set(tgt_exp.get("experiment_type", []))
    if "rescue" in t_types and s_types & {"knockout", "knockdown", "mutation"}:
        return "KO_RESCUE"                       # KO → rescue：机制验证
    if "inhibitor" in t_types and s_types & {"knockout", "knockdown", "overexpression"}:
        return "MECHANISM_INHIBITOR"             # 机制 → inhibitor test
    if s_types & {"knockout", "knockdown", "overexpression"} and not t_types:
        return "ASSOCIATION_PERTURBATION"        # 关联 → 扰动
    if t_types & {"sequencing", "proteomics"} and not s_types:
        return "OBSERVATION_FOLLOWUP"            # 观测 → 组学 follow-up
    if t_types & {"knockout", "knockdown", "rescue"} and s_types & {"sequencing", "proteomics"}:
        return "MODEL_FALSIFICATION"             # 组学模型 → 扰动 falsification
    return "TRAJECTORY_STEP"


def saturation_test(suggestions: List[str], existing: List[str]) -> Dict[str, Any]:
    """Saturation Test：独立 Agent 提新机会 → NVR（novel valid rate）。

    suggestions: 独立 LLM 不看已有候选提出的机会描述
    existing: 已有候选/seed 描述
    """
    total = len(suggestions)
    if total == 0:
        return {"suggestions": 0, "novel": 0, "valid": 0, "novel_valid_rate": 1.0,
                "saturated": False, "detail": []}
    detail = []
    novel_valid = 0
    for s in suggestions:
        # 语义匹配：与任一 existing 共享显著 token 视为重复
        tokens = set(re.findall(r"[a-z]{4,}", s.lower()))
        duplicate = any(len(tokens & set(re.findall(r"[a-z]{4,}", e.lower()))) >= 2
                        for e in existing)
        detail.append({"suggestion": s[:80], "duplicate": duplicate, "valid": not duplicate})
        if not duplicate:
            novel_valid += 1
    nvr = novel_valid / total
    return {"suggestions": total, "novel": novel_valid, "valid": novel_valid,
            "novel_valid_rate": round(nvr, 3), "saturated": nvr <= 0.10, "detail": detail}


# ---------------- Opportunity Matrix ----------------
def build_opportunity_cells(rm: Dict[str, Any]) -> List[OpportunityCell]:
    surfaces = collect_m_surfaces(rm)
    cells: List[OpportunityCell] = []
    for surface, objs in surfaces.items():
        for obj in objs:
            otype = object_type_of(obj, surface)
            rules = APPLICABLE.get(otype, {})
            if not rules:
                cells.append(OpportunityCell(obj["id"], surface, "—", [],
                                             OpportunityStatus.NOT_APPLICABLE, f"no applicable rules for {otype}"))
                continue
            for t, fms in rules.items():
                cells.append(OpportunityCell(obj["id"], surface, t, fms,
                                            OpportunityStatus.NOT_CHECKED, None))
    return cells


def exhaustion_report(cells: List[OpportunityCell]) -> Dict[str, Any]:
    total = len(cells)
    unchecked = [c for c in cells if c.status == OpportunityStatus.NOT_CHECKED]
    checked = total - len(unchecked)
    by_surface: Dict[str, Dict[str, int]] = {}
    for c in cells:
        s = by_surface.setdefault(c.surface, {"required": 0, "checked": 0})
        s["required"] += 1
        if c.status != OpportunityStatus.NOT_CHECKED:
            s["checked"] += 1
    return {
        "required_checks": total,
        "checked": checked,
        "unchecked": len(unchecked),
        "coverage": checked / total if total else 1.0,
        "complete": len(unchecked) == 0,
        "by_surface": by_surface,
        "unchecked_cells": [c.to_dict() for c in unchecked],
    }


def paper_mining_complete(research_map_valid: bool, opportunity_coverage: float,
                          accounting_valid: bool, novel_valid_rate: float) -> bool:
    """评审的四条件：Research Map 有效 + 机会覆盖 100% + 账目闭合 + 饱和率 ≤ 10%。"""
    return (research_map_valid and opportunity_coverage == 1.0
            and accounting_valid and novel_valid_rate <= 0.10)


def ledger_from_cells(cells: List[OpportunityCell], surfaces: Dict[str, List[Dict[str, Any]]],
                      accounting: Dict[str, int], nvr: float | None = None) -> Dict[str, Any]:
    """Mining Ledger：coverage + outcomes + saturation。"""
    report = exhaustion_report(cells)
    status_counts: Dict[str, int] = {}
    for c in cells:
        status_counts[c.status.value] = status_counts.get(c.status.value, 0) + 1
    return {
        "material_surfaces": {k: len(v) for k, v in surfaces.items()},
        "coverage": report,
        "outcomes": status_counts,
        "accounting_valid": (accounting.get("generated", 0)
                             == accounting.get("promoted", 0) + accounting.get("rejected", 0)
                             + accounting.get("diagnostic", 0)),
        "saturation": {"novel_valid_rate": nvr, "saturated": nvr is not None and nvr <= 0.10},
        "mining_complete": paper_mining_complete(
            True, report["coverage"], True, nvr if nvr is not None else 1.0),
    }


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Paper Benchmark Mining Cube")
    ap.add_argument("--map", required=True, help="research_map.json path")
    ap.add_argument("--out", default="", help="output path")
    args = ap.parse_args()

    rm = json.loads(Path(args.map).read_text(encoding="utf-8"))
    cells = build_opportunity_cells(rm)
    surfaces = collect_m_surfaces(rm)
    ledger = ledger_from_cells(cells, surfaces, {"generated": 0, "promoted": 0, "rejected": 0, "diagnostic": 0})
    out = Path(args.out) if args.out else Path(args.map).with_name("mining_ledger.json")
    out.write_text(json.dumps(ledger, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"required_checks": ledger["coverage"]["required_checks"],
                      "coverage": ledger["coverage"]["coverage"],
                      "mining_complete": ledger["mining_complete"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
