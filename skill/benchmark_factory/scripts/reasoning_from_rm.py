#!/usr/bin/env python3
"""Reasoning-from-Research-Map — 从实验结构自动推导 6 维 reasoning 分。

解决"模板保守 → 全 TOO_EASY"的根因：reasoning 分不再用统一中性模板，
而是从 materialized candidate 的实验结构证据推导（有 KO+rescue → mechanism 高；
有 dose/time split → sparse 高；有 claim 判断 → uncertainty 高）。

分数有证据支撑（derived），不是 LLM 猜测。
"""
from __future__ import annotations

from typing import Any, Dict

# 证据 → 分数映射（保守但非中性：有结构证据就给对应维度高分）

def _has_relation(rm: Dict[str, Any], source_ref: str, types: set) -> bool:
    """检查 candidate 的源实验是否有指定类型的下游 relation。"""
    try:
        from scripts.candidate_materializer import relation_index, RELATION_TYPE_MAP
        for rel in relation_index(rm):
            if rel["source_experiment_ref"] == source_ref and rel["relation_type"] in types:
                return True
    except Exception:
        pass
    return False


def _experiment_types(rm: Dict[str, Any], ref: str) -> set:
    for e in rm.get("experiments", []):
        if e.get("experiment_id") == ref:
            return set(e.get("experiment_type", []))
    return set()


def _has_series(rm: Dict[str, Any], ref: str) -> tuple:
    """返回 (has_dose_series, has_time_series, n_points)。"""
    for e in rm.get("experiments", []):
        if e.get("experiment_id") == ref:
            d = e.get("design", {})
            n_dose = len(d.get("doses") or [])
            n_time = len(d.get("timepoints") or [])
            return (n_dose >= 3, n_time >= 3, max(n_dose, n_time))
    return (False, False, 0)


def derive_reasoning(candidate: Dict[str, Any], rm: Dict[str, Any]) -> Dict[str, int]:
    """从 candidate + research_map 推导 6 维 reasoning（每维 0-20）。"""
    arch = candidate.get("archetype_id", "?")
    wt = candidate.get("withheld_target", {})
    wt_type = wt.get("type", "")
    refs = candidate.get("source_experiment_refs") or []
    src = refs[0] if refs else ""
    transformation = str(candidate.get("transformation", ""))
    rtypes = _experiment_types(rm, src)
    has_dose, has_time, n_pts = _has_series(rm, src)

    # 1. mechanistic_alternatives（20）
    mech_rels = {"RESCUE_VALIDATION", "EPISTASIS", "INHIBITOR_VALIDATION", "FALSIFICATION", "ORTHOGONAL_VALIDATION"}
    has_mech_rel = _has_relation(rm, src, mech_rels)
    if arch in ("A02", "A07", "A08") and (has_mech_rel or rtypes & {"knockout", "knockdown", "rescue", "inhibitor"}):
        mech = 16 + (2 if has_mech_rel else 0)  # 16-18：有机制竞争证据
    elif rtypes & {"knockout", "rescue", "inhibitor"}:
        mech = 12  # 有扰动但无判别关系
    else:
        mech = 6

    # 2. sparse_incomplete_evidence（15）
    if wt_type == "DERIVED_SPLIT":
        sparse = 16 + min(n_pts, 20) // 10  # 16-18：有 split 就有稀疏推理
    elif has_dose or has_time:
        sparse = 12 + min(n_pts - 3, 5)  # 12-17
    else:
        sparse = 7

    # 3. model_criticism_identifiability（20）
    # A02/A07/A08 机制判别本质是模型批判（哪个机制与证据兼容）——必须高
    if arch in ("A02", "A07", "A08"):
        modelcrit = 14 + (2 if has_mech_rel else 0)  # 14-16
    elif wt_type == "DERIVED_SPLIT" or arch in ("A03", "A09"):
        modelcrit = 14 + min(n_pts // 3, 4)  # 14-18
    elif "model" in transformation or arch == "A05":
        modelcrit = 12
    else:
        modelcrit = 9

    # 4. uncertainty_claim_boundary（15）
    if any(k in transformation for k in ("calibrat", "abstain", "claim")):
        unc = 15 + (2 if "claim" in transformation else 0)  # 15-17
    elif arch in ("A02", "A07", "A08"):
        unc = 12  # 机制判别总有 claim 不确定性
    elif wt_type == "DERIVED_SPLIT":
        unc = 13
    else:
        unc = 9

    # 5. representation_choice（15）
    if candidate.get("archetype_id", "").startswith("D") or arch in ("A05", "A06"):
        rep = 13  # DS/representation 类：representation 是核心
    elif rtypes & {"sequencing", "imaging"}:
        rep = 9
    else:
        rep = 6

    # 6. experimental_causal_reasoning（15）
    if arch in ("A02", "A07", "A08"):
        causal = 15 + (2 if has_mech_rel else 0)  # 15-17
    elif arch == "A01":
        causal = 11  # next-experiment 决策
    else:
        causal = 8

    # 机制题的不完整证据常态：A02/A07/A08 sparse 微调
    if arch in ("A02", "A07", "A08") and not (has_dose or has_time):
        sparse = max(sparse, 10)

    return {"representation_choice": rep, "sparse_incomplete_evidence": sparse,
            "model_criticism_identifiability": modelcrit, "mechanistic_alternatives": mech,
            "uncertainty_claim_boundary": unc, "experimental_causal_reasoning": causal}


def derive_scores(candidate: Dict[str, Any], rm: Dict[str, Any]) -> Dict[str, int]:
    """scientificity 6 组件也从结构推导（避免统一中性模板）。"""
    arch = candidate.get("archetype_id", "?")
    wt = candidate.get("withheld_target", {})
    transformation = str(candidate.get("transformation", ""))
    # 基础分（结构决定的科学决策价值）
    base = {"real_research_decision": 14, "domain_knowledge": 13, "evidence_claim_reasoning": 13,
            "model_measurement_awareness": 11, "scientific_consequence": 13, "research_authenticity": 8}
    if arch in ("A02", "A07", "A08"):
        base["real_research_decision"] = 17
        base["evidence_claim_reasoning"] = 16
        base["scientific_consequence"] = 15
    elif wt.get("type") == "DERIVED_SPLIT":
        base["real_research_decision"] = 15
        base["evidence_claim_reasoning"] = 14
    if "claim" in transformation:
        base["evidence_claim_reasoning"] = max(base["evidence_claim_reasoning"], 16)
    return base
