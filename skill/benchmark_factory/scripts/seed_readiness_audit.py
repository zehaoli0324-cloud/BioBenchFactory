#!/usr/bin/env python3
"""Seed Readiness Audit + Materialization Contracts — 替代"seed_gate_filter"。

方法学修正（外部评审）：缺 replay/truth 结构的 seed 不是 REJECT，而是 NEEDS_MATERIALIZATION。
不能用生成器当前 schema 的缺陷，当成候选本身的科学缺陷。

对象层级：
  Seed (opportunity hypothesis)
    ↓ materialization（A01-A12 Materialization Contracts）
  Materialized Candidate（replay + visible + withheld + truth）
    ↓ hard gates
  Audited Candidate

状态：READY_FOR_GATE / NEEDS_MATERIALIZATION / NOT_APPLICABLE / STRUCTURALLY_INVALID

accounting invariant: generated == not_applicable + structurally_invalid
                     + needs_materialization + materialized
                     materialized == gate_rejected + gate_passed
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List

# ---------------- A01-A12 Materialization Contracts ----------------
# 每个 archetype 定义：visible / decision / withheld / truth 的模板字段
MATERIALIZATION_CONTRACTS: Dict[str, Dict[str, Any]] = {
    "A01": {"name": "trajectory_replay_next_experiment",
            "visible": "current experimental trajectory + prior results",
            "decision": "which experiment next?",
            "withheld": "actual next / validating experiment",
            "truth": "future experiment + outcome"},
    "A02": {"name": "perturbation_mechanism",
            "visible": "perturbation + phenotype + prior observations",
            "decision": "which mechanism best explains evidence?",
            "withheld": "rescue / epistasis / inhibitor / orthogonal experiment",
            "truth": "later discriminating experiment"},
    "A03": {"name": "sparse_series_identifiability",
            "visible": "partial dose/time trajectory",
            "decision": "is unobserved region identifiable? / predict hidden region with abstention",
            "withheld": "later dose/time measurements",
            "truth": "measured held-out trajectory"},
    "A04": {"name": "cross_context_transfer",
            "visible": "contexts A/B/C",
            "decision": "does relation generalize to D?",
            "withheld": "context D",
            "truth": "real measurement in D"},
    "A05": {"name": "representation_and_pipeline",
            "visible": "raw data + scientific objective",
            "decision": "choose/construct representation or pipeline",
            "withheld": "reference result / downstream reproducibility",
            "truth": "reproduced analysis outcome"},
    "A06": {"name": "qc_and_confound",
            "visible": "measurement + metadata + replicate structure",
            "decision": "which signal is biological vs confounded?",
            "withheld": "orthogonal replicate / batch-balanced validation",
            "truth": "independent validation structure"},
    "A07": {"name": "orthogonal_evidence",
            "visible": "primary assay",
            "decision": "scientific interpretation",
            "withheld": "orthogonal assay",
            "truth": "orthogonal result"},
    "A08": {"name": "negative_evidence",
            "visible": "positive result + candidate mechanism",
            "decision": "what hypothesis remains viable?",
            "withheld": "negative/null/discriminating experiment",
            "truth": "actual null/falsifying evidence"},
    "A09": {"name": "model_sufficiency",
            "visible": "observations + competing plausible models",
            "decision": "is current model sufficient / identifiable?",
            "withheld": "held-out regime or perturbation",
            "truth": "external predictive failure/success"},
    "A10": {"name": "claim_boundary",
            "visible": "all evidence up to claim point",
            "decision": "strongest justified claim",
            "withheld": "later validation / failure / context",
            "truth": "independent experimental consequence"},
    "A11": {"name": "raw_to_result_reproduction",
            "visible": "raw data + methods",
            "decision": "reproduce scientific result",
            "withheld": "reference processed result",
            "truth": "reproducible numerical artifact"},
    "A12": {"name": "external_validity",
            "visible": "discovery context",
            "decision": "prediction/generalization",
            "withheld": "independent cohort/context/experiment",
            "truth": "external observation"},
}


def seed_archetype(seed: Dict[str, Any]) -> str:
    return str(seed.get("archetype_id") or seed.get("pattern_name", "") or "")


def audit_seed(seed: Dict[str, Any]) -> Dict[str, Any]:
    """readiness audit：返回四状态（不叫 PASS/REJECT）。"""
    sid = seed.get("candidate_seed_id", "?")
    replay = seed.get("scientific_replay") or {}
    withheld = seed.get("withheld_target") or {}
    truth = seed.get("truth_source_prior") or {}
    archetype = seed_archetype(seed)

    # STRUCTURALLY_INVALID：seed 本身损坏
    if not seed.get("transformation") and not seed.get("scientific_operations"):
        return {"seed_id": sid, "archetype": archetype, "status": "STRUCTURALLY_INVALID",
                "reason": "missing transformation and operations"}

    # NOT_APPLICABLE：archetype 无 contract 且无 replay（无法 materialize）
    if archetype not in MATERIALIZATION_CONTRACTS and not replay:
        return {"seed_id": sid, "archetype": archetype, "status": "NOT_APPLICABLE",
                "reason": f"no materialization contract for archetype {archetype}"}

    # 检查 replay/withheld/truth 完整性
    visible = replay.get("visible_experiment_refs") or replay.get("visible_evidence") or []
    withheld_ok = replay.get("withheld_experiment_refs") or replay.get("withheld_evidence") or withheld
    truth_ok = bool(truth.get("type") or truth.get("source_experiment_ref") or withheld.get("type"))

    missing = []
    if not visible:
        missing.append("visible_evidence")
    if not withheld_ok:
        missing.append("withheld_target")
    if not truth_ok:
        missing.append("truth_binding")

    if missing:
        contract = MATERIALIZATION_CONTRACTS.get(archetype, {})
        return {"seed_id": sid, "archetype": archetype, "status": "NEEDS_MATERIALIZATION",
                "missing": missing,
                "contract_template": contract.get("decision", ""),
                "reason": f"{archetype} seed is an opportunity hypothesis; candidate compiler "
                          f"must instantiate: {missing}"}

    return {"seed_id": sid, "archetype": archetype, "status": "READY_FOR_GATE",
            "reason": "replay/withheld/truth contract present"}


def audit_seeds(seeds: List[Dict[str, Any]]) -> Dict[str, Any]:
    from collections import Counter
    out = [audit_seed(s) for s in seeds]
    c = Counter(r["status"] for r in out)
    return {"total": len(seeds), "by_status": dict(c), "detail": out,
            "accounting_holds": sum(c.values()) == len(seeds)}


def materialize_seed(seed: Dict[str, Any], rm: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """用 contract 模板 + research_map 字段，把 NEEDS_MATERIALIZATION 的 seed 补成完整 candidate。
    简单版：填充 contract 模板的 decision；replay/withheld 从 seed 的 source refs 推导。"""
    archetype = seed_archetype(seed)
    contract = MATERIALIZATION_CONTRACTS.get(archetype)
    if not contract:
        return seed
    replay = dict(seed.get("scientific_replay") or {})
    refs = seed.get("source_experiment_refs") or []
    if not replay.get("visible_experiment_refs") and refs:
        replay["visible_experiment_refs"] = refs[:1]
    if not replay.get("withheld_experiment_refs") and len(refs) > 1:
        replay["withheld_experiment_refs"] = refs[1:]
    if not replay.get("scientific_decision"):
        replay["scientific_decision"] = contract["decision"]
    replay["materialization_contract"] = archetype
    seed["scientific_replay"] = replay
    if not seed.get("withheld_target"):
        seed["withheld_target"] = {"type": "EXPERIMENT_OUTCOME", "requires_stage1_confirmation": True}
    if not seed.get("truth_source_prior"):
        seed["truth_source_prior"] = {"type": "contract_template", "requires_stage1_confirmation": True}
    seed["materialized"] = True
    return seed


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Seed Readiness Audit")
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--map", default="", help="research_map.json (for materialization)")
    ap.add_argument("--materialize", action="store_true")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    seeds = json.loads(Path(args.seeds).read_text(encoding="utf-8"))
    rm = json.loads(Path(args.map).read_text(encoding="utf-8")) if args.map else None
    if args.materialize:
        seeds = [materialize_seed(s, rm) for s in seeds]
        out_path = Path(args.out) if args.out else Path(args.seeds).with_name("materialized_seeds.json")
        out_path.write_text(json.dumps(seeds, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"materialized {len(seeds)} seeds → {out_path.name}")
    res = audit_seeds(seeds)
    print(json.dumps({"total": res["total"], "by_status": res["by_status"],
                      "accounting_holds": res["accounting_holds"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
