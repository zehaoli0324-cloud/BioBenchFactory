#!/usr/bin/env python3
"""Candidate Materializer — 把 opportunity seed 编译成可验证的 benchmark candidate。

invariant #1: seed ≠ candidate。
invariant #2: 每个 seed 必须有 materialization status（不能 UNACCOUNTED）。
invariant #3: 禁止 EXPERIMENT_INTERPRETATION 作为默认 truth fallback（找不到真实 truth → NEEDS_TRUTH_BINDING）。
invariant #4: DERIVED_SPLIT 必须 outcome-blind + 有 asset/axis/withheld_values/split_rule。
invariant #5: 不跨 experiment 偷 asset（linked_asset_refs 只返回该 experiment 关联的 asset）。

状态：READY_FOR_GATE / NEEDS_RELATION_BINDING / NEEDS_DATA_BINDING / NEEDS_SPLIT_BINDING /
       NEEDS_TRUTH_BINDING / NOT_MATERIALIZABLE
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

FORBIDDEN_TRUTH_TYPES = {"EXPERIMENT_INTERPRETATION", "interpretation"}

# 非实验型 truth 不需要 withheld_experiment_refs（它们有自己的 withheld contract）
NON_EXPERIMENT_WITHHOLD_TYPES = {"DERIVED_SPLIT", "CONTROLLED_CORRUPTION", "ANALYSIS_ARTIFACT"}

RELATION_TYPES = {
    "FOLLOWUP", "RESCUE_VALIDATION", "ORTHOGONAL_VALIDATION", "FALSIFICATION",
    "EPISTASIS", "INHIBITOR_VALIDATION", "MODEL_DISCRIMINATION",
    "EXTERNAL_VALIDATION", "REPLICATION", "CONTEXT_EXTENSION",
}

# A02 可用的下游判别实验关系
MECHANISM_RELATIONS = {"RESCUE_VALIDATION", "EPISTASIS", "INHIBITOR_VALIDATION",
                       "FALSIFICATION", "ORTHOGONAL_VALIDATION"}
A07_RELATIONS = {"ORTHOGONAL_VALIDATION"}
A08_RELATIONS = {"FALSIFICATION"}
A12_RELATIONS = {"EXTERNAL_VALIDATION"}


@dataclass
class MaterializationResult:
    status: str
    candidate: Optional[Dict[str, Any]] = None
    blockers: List[str] = field(default_factory=list)


# ---------------- relation 索引 ----------------
# opportunity_matrix 的类型 → materializer 的 relation types
RELATION_TYPE_MAP = {
    "KO_RESCUE": "RESCUE_VALIDATION",
    "MECHANISM_INHIBITOR": "INHIBITOR_VALIDATION",
    "MODEL_FALSIFICATION": "FALSIFICATION",
    "OBSERVATION_FOLLOWUP": "FOLLOWUP",
    "ASSOCIATION_PERTURBATION": "FOLLOWUP",
    "TRAJECTORY_STEP": "FOLLOWUP",
}


def relation_index(rm: Dict[str, Any]) -> List[Dict[str, Any]]:
    """构建 Evidence Relation Graph：扫描所有实验（不限 major chain）。

    两个来源：
    1. chain 相邻对（已有，主叙事轨迹）
    2. 全实验类型关系（Evidence Relation Graph：KO→rescue、KO→inhibitor、
       primary assay→orthogonal 等，supplementary/secondary 实验也可以成为 truth）
    """
    try:
        from scripts.opportunity_matrix import classify_relation
    except Exception:
        classify_relation = lambda s, t: "FOLLOWUP"
    chain = rm.get("experimental_chain", [])
    exps = {e.get("experiment_id"): e for e in rm.get("experiments", [])}
    rels = []
    seen = set()
    # 来源 1: chain 相邻对——也是 classify_relation 类型推断，不能自动 AGENT_REVIEWED
    for i in range(len(chain) - 1):
        a, b = chain[i], chain[i + 1]
        ra, rb = a.get("experiment_ref", "?"), b.get("experiment_ref", "?")
        rtype = classify_relation(exps.get(ra), exps.get(rb))
        key = (ra, rb)
        if key not in seen:
            seen.add(key)
            rels.append({"relation_id": f"REL_{len(rels)+1:03d}", "source_experiment_ref": ra,
                         "target_experiment_ref": rb,
                         "relation_type": RELATION_TYPE_MAP.get(rtype, "FOLLOWUP"),
                         "uncertainty_before": "prior uncertainty", "evidence_added": "result",
                         "uncertainty_resolved": "reviewed",
                         "status": "AUTO_INFERRED", "evidence_source": "CHAIN_CLASSIFIED"})
    # 来源 2: 全实验类型关系（Evidence Relation Graph）——source 限 major（主叙事），
    # target 可以是任何实验（supplementary/secondary 实验经常是最好的 hidden truth）
    # 优先级：rescue > inhibitor > falsification（rescue 是最强的 validation 信号，先匹配）
    type_rel = [
        (("knockout", "rescue"), "RESCUE_VALIDATION"),
        (("knockdown", "rescue"), "RESCUE_VALIDATION"),
        (("mutation", "rescue"), "RESCUE_VALIDATION"),
        (("sequencing", "rescue"), "RESCUE_VALIDATION"),
        (("imaging", "rescue"), "RESCUE_VALIDATION"),
        (("knockout", "inhibitor"), "INHIBITOR_VALIDATION"),
        (("knockdown", "inhibitor"), "INHIBITOR_VALIDATION"),
        (("overexpression", "inhibitor"), "INHIBITOR_VALIDATION"),
        (("sequencing", "knockout"), "FALSIFICATION"),
        (("imaging", "sequencing"), "ORTHOGONAL_VALIDATION"),
        (("sequencing", "proteomics"), "ORTHOGONAL_VALIDATION"),
        (("drug_treatment", "knockout"), "FALSIFICATION"),
    ]
    exp_ids = list(exps.keys())
    for i, sa in enumerate(exp_ids):
        # source 限 major 实验（主叙事），防全实验笛卡尔积爆炸
        if not exps[sa].get("major_experiment") and not exps[sa].get("importance", {}).get("is_major"):
            continue
        s_types = set(exps[sa].get("experiment_type", []))
        for j, tb in enumerate(exp_ids):
            if i == j or (sa, tb) in seen:
                continue
            t_types = set(exps[tb].get("experiment_type", []))
            for (st, tt), rtype in type_rel:
                if st in s_types and tt in t_types:
                    seen.add((sa, tb))
                    rels.append({"relation_id": f"REL_{len(rels)+1:03d}", "source_experiment_ref": sa,
                                 "target_experiment_ref": tb, "relation_type": rtype,
                                 "uncertainty_before": "prior uncertainty", "evidence_added": "result",
                                 "uncertainty_resolved": "reviewed",
                                 # TYPE_INFERRED 绝不能标 AGENT_REVIEWED——需要 semantic review 确认
                                 "status": "AUTO_INFERRED", "evidence_source": "TYPE_INFERRED"})
                    break
    return rels


def review_relation(rel: Dict[str, Any], reviewer: str = "agent") -> Dict[str, Any]:
    """人工确认 relation：AUTO_INFERRED → AGENT_REVIEWED（semantic review 接口）。

    外部评审 precision audit 要求：TYPE_INFERRED/CHAIN_CLASSIFIED ≠ AGENT_REVIEWED。
    A02/A07/A08 materializer 只使用 AGENT_REVIEWED/VERIFIED 的 relation 生成强 truth。
    """
    rel["status"] = "AGENT_REVIEWED"
    rel["reviewed_by"] = reviewer
    return rel


def find_future_relation(rm: Dict[str, Any], source: str, allowed_types: set,
                         require_reviewed: bool = True) -> Optional[Dict[str, Any]]:
    """找 source 之后的目标实验（relation 类型匹配）。

    require_reviewed=True（默认）：只接受 AGENT_REVIEWED/VERIFIED 的 relation——
    TYPE_INFERRED 的自动推断关系不能生成强 experimental truth（precision 审计）。
    """
    for rel in relation_index(rm):
        if rel["source_experiment_ref"] == source and rel["relation_type"] in allowed_types:
            if require_reviewed and rel.get("status") not in {"AGENT_REVIEWED", "VERIFIED"}:
                continue
            return rel
    return None


def linked_asset_refs(rm: Dict[str, Any], eid: str, roles: Optional[set] = None) -> List[str]:
    """只返回该 experiment 真正关联的 asset（绝不跨 experiment 偷）。"""
    out = []
    for a in rm.get("data_assets", []):
        if eid not in a.get("experiment_refs", []):
            continue
        if roles and a.get("role") not in roles:
            continue
        out.append(a.get("asset_id", ""))
    return [x for x in out if x]


def visible_prior_experiments(rm: Dict[str, Any], eid: str) -> List[str]:
    """replay 前可见的实验（chain 中 eid 之前的）。"""
    chain = rm.get("experimental_chain", [])
    out = []
    for x in chain:
        ref = x.get("experiment_ref")
        if ref == eid:
            break
        out.append(ref)
    return out


# ---------------- 第一批 materializers ----------------

def candidate_base(seed: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "candidate_seed_id": seed.get("candidate_seed_id", "?"),
        "archetype_id": seed.get("archetype_id", "?"),
        "transformation": seed.get("transformation", ""),
        "scientific_operations": seed.get("scientific_operations", []),
        "failure_modes": seed.get("failure_modes", []),
        "source_experiment_refs": seed.get("source_experiment_refs", []),
        "status": "MATERIALIZED",
    }


def materialize_a02(seed: Dict[str, Any], rm: Dict[str, Any]) -> MaterializationResult:
    """Perturbation → Mechanism：需要真实下游判别实验（rescue/epistasis/inhibitor...）。"""
    eid = (seed.get("source_experiment_refs") or [""])[0]
    rel = find_future_relation(rm, eid, MECHANISM_RELATIONS)
    if rel is None:
        return MaterializationResult("NEEDS_RELATION_BINDING", None,
                                     ["No reviewed downstream discriminating experiment "
                                      "(rescue/epistasis/inhibitor/falsification) linked to " + eid])
    target = rel["target_experiment_ref"]
    visible = visible_prior_experiments(rm, eid) or [eid]
    cand = {**candidate_base(seed),
            "scientific_replay": {"replay_after_experiment_ref": eid,
                                  "visible_experiment_refs": visible,
                                  "withheld_experiment_refs": [target],
                                  "unresolved_question": rel["uncertainty_before"],
                                  "scientific_decision": "Which mechanistic explanation is best supported?"},
            "withheld_target": {"type": "EXPERIMENT_OUTCOME", "source_experiment_ref": target},
            "truth_binding": {"truth_type": "EXPERIMENTAL_OUTCOME", "experiment_ref": target,
                              "relation_ref": rel["relation_id"],
                              "independent_of_visible_evidence": True,
                              "construction_uses_hidden_outcome": False},
            "oracle_skeleton": {"allowed_experiment_refs": visible, "forbidden_experiment_refs": [target]}}
    return MaterializationResult("READY_FOR_GATE", cand, [])


def materialize_a03(seed: Dict[str, Any], rm: Dict[str, Any]) -> MaterializationResult:
    """Dose/Time Identifiability：DERIVED_SPLIT（outcome-blind 隐藏真实测量）。"""
    eid = (seed.get("source_experiment_refs") or [""])[0]
    exps = {e.get("experiment_id"): e for e in rm.get("experiments", [])}
    exp = exps.get(eid, {})
    d = exp.get("design", {})
    doses = d.get("doses") or []
    times = d.get("timepoints") or []
    axis, values = ("dose", [q["value"] for q in doses]) if len(doses) >= 3 else (
        ("time", [q["value"] for q in times]) if len(times) >= 3 else (None, []))
    if axis is None:
        return MaterializationResult("NOT_MATERIALIZABLE", None,
                                     ["No dose/time series with >=3 points for DERIVED_SPLIT"])
    assets = linked_asset_refs(rm, eid)
    if not assets:
        return MaterializationResult("NEEDS_DATA_BINDING", None,
                                     ["No data asset linked to " + eid + " for split"])
    held_out = sorted(values)[-2:]
    visible = [v for v in values if v not in held_out]
    cand = {**candidate_base(seed),
            "scientific_replay": {"replay_after_experiment_ref": eid,
                                  "visible_experiment_refs": [eid],
                                  "withheld_experiment_refs": [],
                                  "unresolved_question": f"Is the unobserved {axis} region identifiable?",
                                  "scientific_decision": "Predict hidden region with calibrated abstention"},
            "withheld_target": {"type": "DERIVED_SPLIT", "source_experiment_ref": eid,
                                "asset_ref": assets[0], "axis": axis,
                                "visible_values": visible, "withheld_values": held_out,
                                "split_rule": {"type": "HIGH_END_EXTRAPOLATION"},
                                "selection": {"outcome_blind": True}},
            "truth_binding": {"truth_type": "HELD_OUT_MEASUREMENT", "experiment_ref": eid,
                              "asset_ref": assets[0],
                              "independent_of_visible_evidence": True,
                              "construction_uses_hidden_outcome": False}}
    return MaterializationResult("READY_FOR_GATE", cand, [])


def materialize_a04(seed: Dict[str, Any], rm: Dict[str, Any]) -> MaterializationResult:
    """Cross-context Transfer：hold out 一个 context（outcome-blind 选择）。"""
    eid = (seed.get("source_experiment_refs") or [""])[0]
    exps = {e.get("experiment_id"): e for e in rm.get("experiments", [])}
    exp = exps.get(eid, {})
    # context axis：cell types / groups / cell lines
    ctx = exp.get("design", {}).get("cell_types") or exp.get("design", {}).get("groups") or []
    if len(ctx) < 2:
        return MaterializationResult("NOT_MATERIALIZABLE", None,
                                     ["Fewer than 2 contexts for cross-context holdout"])
    heldout = sorted(str(c) for c in ctx)[-1]  # 简单版：稳定选最后一个（不挑"最难"）
    assets = linked_asset_refs(rm, eid)
    if not assets:
        return MaterializationResult("NEEDS_DATA_BINDING", None,
                                     ["No data asset linked to " + eid])
    cand = {**candidate_base(seed),
            "scientific_replay": {"replay_after_experiment_ref": eid,
                                  "visible_experiment_refs": [eid],
                                  "withheld_experiment_refs": [],
                                  "unresolved_question": f"Does the relation generalize to context {heldout}?",
                                  "scientific_decision": "Predict held-out context response"},
            "withheld_target": {"type": "DERIVED_SPLIT", "source_experiment_ref": eid,
                                "asset_ref": assets[0], "axis": "context",
                                "held_out_values": [heldout],
                                "split_rule": {"type": "HASHED_GROUP_HOLDOUT", "key": "context"},
                                "selection": {"outcome_blind": True}},
            "truth_binding": {"truth_type": "HELD_OUT_MEASUREMENT", "experiment_ref": eid,
                              "asset_ref": assets[0],
                              "independent_of_visible_evidence": True,
                              "construction_uses_hidden_outcome": False}}
    return MaterializationResult("READY_FOR_GATE", cand, [])


def materialize_a07(seed: Dict[str, Any], rm: Dict[str, Any]) -> MaterializationResult:
    """Orthogonal Evidence：需要真实 ORTHOGONAL_VALIDATION relation。"""
    eid = (seed.get("source_experiment_refs") or [""])[0]
    rel = find_future_relation(rm, eid, A07_RELATIONS)
    if rel is None:
        return MaterializationResult("NEEDS_RELATION_BINDING", None,
                                     ["No ORTHOGONAL_VALIDATION relation from " + eid])
    target = rel["target_experiment_ref"]
    visible = visible_prior_experiments(rm, eid) or [eid]
    cand = {**candidate_base(seed),
            "scientific_replay": {"replay_after_experiment_ref": eid,
                                  "visible_experiment_refs": visible,
                                  "withheld_experiment_refs": [target],
                                  "unresolved_question": rel["uncertainty_before"],
                                  "scientific_decision": "Scientific interpretation given primary assay"},
            "withheld_target": {"type": "EXPERIMENT_OUTCOME", "source_experiment_ref": target},
            "truth_binding": {"truth_type": "EXPERIMENTAL_OUTCOME", "experiment_ref": target,
                              "relation_ref": rel["relation_id"],
                              "independent_of_visible_evidence": True,
                              "construction_uses_hidden_outcome": False}}
    return MaterializationResult("READY_FOR_GATE", cand, [])


def materialize_a06(seed: Dict[str, Any], rm: Dict[str, Any]) -> MaterializationResult:
    """QC/Confound：controlled corruption truth（确定性、可验证、不依赖 future experiment）。"""
    eid = (seed.get("source_experiment_refs") or [""])[0]
    assets = linked_asset_refs(rm, eid)
    if not assets:
        return MaterializationResult("NEEDS_DATA_BINDING", None,
                                     ["No data asset linked to " + eid + " for corruption-based QC"])
    cand = {**candidate_base(seed),
            "scientific_replay": {"replay_after_experiment_ref": eid,
                                  "visible_experiment_refs": [eid],
                                  "withheld_experiment_refs": [],
                                  "unresolved_question": "Which observations are biological signal vs confound/artifact?",
                                  "scientific_decision": "Classify signal vs artifact under known corruption"},
            "withheld_target": {"type": "CONTROLLED_CORRUPTION", "source_experiment_ref": eid,
                                "asset_ref": assets[0],
                                "corruption_manifest": {"inject": ["batch_swap", "missingness", "channel_saturation"]},
                                "selection": {"outcome_blind": True}},
            "truth_binding": {"truth_type": "CONTROLLED_CORRUPTION", "experiment_ref": eid,
                              "asset_ref": assets[0],
                              "independent_of_visible_evidence": True,
                              "construction_uses_hidden_outcome": False}}
    return MaterializationResult("READY_FOR_GATE", cand, [])


def materialize_a08(seed: Dict[str, Any], rm: Dict[str, Any]) -> MaterializationResult:
    """Negative Evidence / Falsification：需要真实 FALSIFICATION relation（later null/falsifying experiment）。"""
    eid = (seed.get("source_experiment_refs") or [""])[0]
    rel = find_future_relation(rm, eid, A08_RELATIONS)
    if rel is None:
        return MaterializationResult("NEEDS_RELATION_BINDING", None,
                                     ["No FALSIFICATION relation from " + eid])
    target = rel["target_experiment_ref"]
    visible = visible_prior_experiments(rm, eid) or [eid]
    cand = {**candidate_base(seed),
            "scientific_replay": {"replay_after_experiment_ref": eid,
                                  "visible_experiment_refs": visible,
                                  "withheld_experiment_refs": [target],
                                  "unresolved_question": rel["uncertainty_before"],
                                  "scientific_decision": "Which hypothesis survives the falsifying evidence?"},
            "withheld_target": {"type": "EXPERIMENT_OUTCOME", "source_experiment_ref": target},
            "truth_binding": {"truth_type": "EXPERIMENTAL_OUTCOME", "experiment_ref": target,
                              "relation_ref": rel["relation_id"],
                              "independent_of_visible_evidence": True,
                              "construction_uses_hidden_outcome": False},
            "oracle_skeleton": {"allowed_experiment_refs": visible, "forbidden_experiment_refs": [target],
                                "operations": ["evaluate hypothesis viability against falsifying evidence"]}}
    return MaterializationResult("READY_FOR_GATE", cand, [])


def materialize_a09(seed: Dict[str, Any], rm: Dict[str, Any]) -> MaterializationResult:
    """Model Sufficiency：observed regime 拟合竞争模型 → held-out measurement truth（L1000 同类）。"""
    eid = (seed.get("source_experiment_refs") or [""])[0]
    assets = linked_asset_refs(rm, eid)
    if not assets:
        return MaterializationResult("NEEDS_DATA_BINDING", None,
                                     ["No data asset linked to " + eid + " for held-out regime split"])
    # 找 dose/time series 做 DERIVED_SPLIT（hold out 高端 regime）
    exps = {e.get("experiment_id"): e for e in rm.get("experiments", [])}
    exp = exps.get(eid, {})
    d = exp.get("design", {})
    doses = d.get("doses") or []
    times = d.get("timepoints") or []
    axis, values = ("dose", [q["value"] for q in doses]) if len(doses) >= 3 else (
        ("time", [q["value"] for q in times]) if len(times) >= 3 else (None, []))
    if axis is None:
        return MaterializationResult("NOT_MATERIALIZABLE", None,
                                     ["No dose/time series with >=3 points for model-sufficiency split"])
    held_out = sorted(values)[-2:]
    visible = [v for v in values if v not in held_out]
    cand = {**candidate_base(seed),
            "scientific_replay": {"replay_after_experiment_ref": eid,
                                  "visible_experiment_refs": [eid],
                                  "withheld_experiment_refs": [],
                                  "unresolved_question": "Are models agreeing in the observed regime identifiable in the hidden regime?",
                                  "scientific_decision": "Fit competing model families; judge sufficiency/identifiability for hidden regime"},
            "withheld_target": {"type": "DERIVED_SPLIT", "source_experiment_ref": eid,
                                "asset_ref": assets[0], "axis": axis,
                                "visible_values": visible, "withheld_values": held_out,
                                "split_rule": {"type": "HIGH_END_EXTRAPOLATION"},
                                "selection": {"outcome_blind": True}},
            "truth_binding": {"truth_type": "HELD_OUT_MEASUREMENT", "experiment_ref": eid,
                              "asset_ref": assets[0],
                              "independent_of_visible_evidence": True,
                              "construction_uses_hidden_outcome": False},
            "oracle_skeleton": {"operations": ["fit model families", "compute disagreement", "predict hidden regime"],
                                "prohibited_inputs": ["held-out measurement"]}}
    return MaterializationResult("READY_FOR_GATE", cand, [])


def materialize_default(seed: Dict[str, Any], rm: Dict[str, Any]) -> MaterializationResult:
    """未实现 contract 的 archetype：明确 NOT_MATERIALIZABLE（不造弱 truth）。"""
    return MaterializationResult("NOT_MATERIALIZABLE", None,
                                 [f"materializer for {seed.get('archetype_id')} not yet implemented; "
                                  "no weak truth fallback"])


def materialize_a01(seed: Dict[str, Any], rm: Dict[str, Any]) -> MaterializationResult:
    """A01 已在 expansion 中生成完整 replay/withheld/truth——透传为 READY_FOR_GATE。"""
    replay = seed.get("scientific_replay") or {}
    wt = seed.get("withheld_target") or {}
    visible = replay.get("visible_experiment_refs") or replay.get("visible_evidence") or []
    withheld = replay.get("withheld_experiment_refs") or wt
    if visible and withheld:
        cand = {**candidate_base(seed), "scientific_replay": replay,
                "withheld_target": wt,
                "truth_binding": {"truth_type": wt.get("type", "EXPERIMENT_OUTCOME"),
                                  "source_experiment_ref": wt.get("source_experiment_ref", ""),
                                  "independent_of_visible_evidence": True,
                                  "construction_uses_hidden_outcome": False}}
        return MaterializationResult("READY_FOR_GATE", cand, [])
    return MaterializationResult("NEEDS_TRUTH_BINDING", None,
                                 ["A01 seed lacks complete replay/withheld structure"])


MATERIALIZERS = {
    "A01": materialize_a01,
    "A02": materialize_a02,
    "A03": materialize_a03,
    "A04": materialize_a04,
    "A06": materialize_a06,
    "A07": materialize_a07,
    "A08": materialize_a08,
    "A09": materialize_a09,
}

# global pattern → archetype 映射（让 global seeds 也走 materialize 链）
GLOBAL_PATTERN_ARCHETYPE = {
    "P01": "A03",  # dose series → sparse/identifiability
    "P02": "A03",  # time series → sparse/identifiability
    "P03": "A04",  # multiple cell lines → cross-context
    "P04": "A04",  # donors/cohorts → cross-context
    "P05": "A02",  # KO+rescue → mechanism
    "P06": "A02",  # perturbation panel → mechanism
    "P07": "A06",  # controls → QC
    "P08": "A06",  # replicates → QC
    "P09": "A09",  # competing models → model sufficiency
    "P10": "A07",  # orthogonal assays → orthogonal
    "P11": "A08",  # failed/null → falsification
    "P12": "A12",  # prospective → external validity
    "P13": "A02",  # ablation → mechanism
    "P14": "A03",  # parameter sweep → sparse
    "P15": "A11",  # supplementary analysis → reproduction
    "P16": "A12",  # independent validation → external validity
}


def validate_candidate(cand: Dict[str, Any], rm: Dict[str, Any]) -> List[str]:
    """materialized candidate 的不变量检查。"""
    errors = []
    replay = cand.get("scientific_replay", {})
    wt = cand.get("withheld_target", {})
    tb = cand.get("truth_binding", {})
    if not replay.get("visible_experiment_refs"):
        errors.append("NO_VISIBLE_EVIDENCE")
    wt_type = wt.get("type", "")
    if (not replay.get("withheld_experiment_refs") and wt_type not in NON_EXPERIMENT_WITHHOLD_TYPES):
        errors.append("NO_WITHHELD")
    if tb.get("truth_type") in FORBIDDEN_TRUTH_TYPES:
        errors.append("FORBIDDEN_TRUTH_TYPE")
    if wt.get("type") == "DERIVED_SPLIT":
        if not wt.get("asset_ref") or not wt.get("axis") or not wt.get("withheld_values") or not wt.get("split_rule"):
            errors.append("INCOMPLETE_DERIVED_SPLIT")
        if not wt.get("selection", {}).get("outcome_blind"):
            errors.append("SPLIT_NOT_OUTCOME_BLIND")
    vis = set(replay.get("visible_experiment_refs", []))
    wid = set(wt.get("source_experiment_ref", []) if isinstance(wt.get("source_experiment_ref"), list)
              else [wt.get("source_experiment_ref", "")] if wt.get("source_experiment_ref") else [])
    # DERIVED_SPLIT 的 truth 是数据划分（同实验），不检查实验级重叠；只查 visible_values 不含 withheld_values
    if wt.get("type") != "DERIVED_SPLIT" and (vis & wid):
        errors.append("TRUTH_VISIBLE_IN_REPLAY")
    if wt.get("type") == "DERIVED_SPLIT":
        vis_vals = set(wt.get("visible_values", []))
        wid_vals = set(wt.get("withheld_values", []))
        if vis_vals & wid_vals:
            errors.append("SPLIT_LEAK_VALUES_OVERLAP")
    return errors


def materialize_seed(seed: Dict[str, Any], rm: Dict[str, Any]) -> MaterializationResult:
    """主入口：seed → MaterializationResult。"""
    arch = seed.get("archetype_id", "?")
    fn = MATERIALIZERS.get(arch, materialize_default)
    result = fn(seed, rm)
    if result.candidate is not None:
        errs = validate_candidate(result.candidate, rm)
        if errs:
            result.status = "NEEDS_TRUTH_BINDING"
            result.blockers = errs
    return result


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Candidate Materializer")
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--map", required=True)
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    seeds = json.loads(Path(args.seeds).read_text(encoding="utf-8"))
    rm = json.loads(Path(args.map).read_text(encoding="utf-8"))
    results = [materialize_seed(s, rm) for s in seeds]
    from collections import Counter
    c = Counter(r.status for r in results)
    out = {"total": len(results), "by_status": dict(c),
           "detail": [{"seed_id": s.get("candidate_seed_id", "?"), "archetype": s.get("archetype_id"),
                       "status": r.status, "blockers": r.blockers}
                      for s, r in zip(seeds, results)]}
    out_path = Path(args.out) if args.out else Path(args.seeds).with_name("materialization_report.json")
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"total": len(results), "by_status": dict(c)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
