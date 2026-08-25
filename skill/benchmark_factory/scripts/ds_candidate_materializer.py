#!/usr/bin/env python3
"""DS Candidate Materializer — 把 Data Science seeds 编译成 truth-bound candidates。

DS track 完成"挖掘"后还缺"造题"：D 系列 seed 需要 replay/withheld/truth contract。
第一批实现 D01/D06/D09/D11（外部评审建议优先：这些最容易得到真实 truth）。

truth 类型（DS 专属）：
- ANALYSIS_ARTIFACT（raw → hidden processed artifact）
- HELD_OUT_MEASUREMENT（训练 context → hidden context）
- REPRODUCED_RESULT（raw + methods → published result）
- CONTROLLED_CORRUPTION（inject corruption → diagnostic target）
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional


def ds_candidate_base(seed: Dict[str, Any]) -> Dict[str, Any]:
    return {"candidate_seed_id": seed.get("candidate_seed_id", "?"),
            "archetype_id": seed.get("archetype_id", "?"),
            "archetype_name": seed.get("archetype_name", ""),
            "transformation": seed.get("transformation", ""),
            "scientific_operations": seed.get("scientific_operations", []),
            "failure_modes": seed.get("failure_modes", []),
            "source_pipeline_step": seed.get("source_pipeline_step", ""),
            "status": "MATERIALIZED"}


def materialize_d01(seed: Dict[str, Any], rm: Dict[str, Any]) -> Dict[str, Any]:
    """RAW_TO_PROCESSED：隐藏 processed artifact，truth = 真实 artifact。"""
    return {**ds_candidate_base(seed),
            "scientific_replay": {"replay_after_experiment_ref": seed.get("source_pipeline_step", ""),
                                  "visible_evidence": ["raw data + method description"],
                                  "withheld_experiment_refs": [],
                                  "unresolved_question": "Reconstruct the processed artifact",
                                  "scientific_decision": seed.get("scientific_decision", "")},
            "withheld_target": {"type": "ANALYSIS_ARTIFACT", "pipeline_step": seed.get("source_pipeline_step", ""),
                                "description": "processed artifact from raw inputs"},
            "truth_binding": {"truth_type": "ANALYSIS_ARTIFACT", "artifact_ref": seed.get("source_pipeline_step", ""),
                              "independent_of_visible_evidence": True,
                              "construction_uses_hidden_outcome": False},
            "oracle_skeleton": {"operations": ["reproduce artifact from raw inputs"],
                                "prohibited_inputs": ["reference processed artifact"]}}


def materialize_d06(seed: Dict[str, Any], rm: Dict[str, Any]) -> Dict[str, Any]:
    """MODEL_SELECTION：可见 regime 拟合竞争模型，truth = held-out measurement。"""
    return {**ds_candidate_base(seed),
            "scientific_replay": {"replay_after_experiment_ref": seed.get("source_pipeline_step", ""),
                                  "visible_evidence": ["observed regime + competing model families"],
                                  "withheld_experiment_refs": [],
                                  "unresolved_question": "Is the current model adequate for the hidden regime?",
                                  "scientific_decision": seed.get("scientific_decision", "")},
            "withheld_target": {"type": "HELD_OUT_MEASUREMENT",
                                "description": "held-out regime measurement",
                                "selection": {"outcome_blind": True}},
            "truth_binding": {"truth_type": "HELD_OUT_MEASUREMENT",
                              "independent_of_visible_evidence": True,
                              "construction_uses_hidden_outcome": False},
            "oracle_skeleton": {"operations": ["fit model families", "compute disagreement"],
                                "prohibited_inputs": ["held-out measurement"]}}


def materialize_d09(seed: Dict[str, Any], rm: Dict[str, Any]) -> Dict[str, Any]:
    """ROBUSTNESS：分析选择扰动 → robustness target → external validity truth。"""
    return {**ds_candidate_base(seed),
            "scientific_replay": {"replay_after_experiment_ref": seed.get("source_pipeline_step", ""),
                                  "visible_evidence": ["analysis choices + result"],
                                  "withheld_experiment_refs": [],
                                  "unresolved_question": "Is the scientific result stable under reasonable choices?",
                                  "scientific_decision": seed.get("scientific_decision", "")},
            "withheld_target": {"type": "CONTROLLED_CORRUPTION",
                                "description": "analysis-choice perturbation",
                                "selection": {"outcome_blind": True}},
            "truth_binding": {"truth_type": "CONTROLLED_CORRUPTION",
                              "independent_of_visible_evidence": True,
                              "construction_uses_hidden_outcome": False},
            "oracle_skeleton": {"operations": ["perturb analysis choice", "measure downstream stability"],
                                "prohibited_inputs": ["reference stability result"]}}


def materialize_d11(seed: Dict[str, Any], rm: Dict[str, Any]) -> Dict[str, Any]:
    """REPRODUCTION：raw + methods → hidden published result → reproduction truth。"""
    return {**ds_candidate_base(seed),
            "scientific_replay": {"replay_after_experiment_ref": seed.get("source_pipeline_step", ""),
                                  "visible_evidence": ["raw/public dataset + methods"],
                                  "withheld_experiment_refs": [],
                                  "unresolved_question": "Reproduce the published numerical result",
                                  "scientific_decision": seed.get("scientific_decision", "")},
            "withheld_target": {"type": "REPRODUCED_RESULT",
                                "description": "published numerical result (figure/table)"},
            "truth_binding": {"truth_type": "REPRODUCED_RESULT",
                              "independent_of_visible_evidence": True,
                              "construction_uses_hidden_outcome": False},
            "oracle_skeleton": {"operations": ["run analysis pipeline", "compare to published result"],
                                "prohibited_inputs": ["published result"]}}


DS_MATERIALIZERS = {
    "D01": materialize_d01,
    "D06": materialize_d06,
    "D09": materialize_d09,
    "D11": materialize_d11,
}


def materialize_ds_seed(seed: Dict[str, Any], rm: Dict[str, Any]) -> Dict[str, Any]:
    """主入口：DS seed → materialized candidate（未实现 → 原样返回 + NOT_MATERIALIZED 标记）。"""
    arch = seed.get("archetype_id", "?")
    fn = DS_MATERIALIZERS.get(arch)
    if fn is None:
        return {**seed, "materialization_status": "NOT_MATERIALIZED",
                "reason": f"ds materializer for {arch} not implemented"}
    cand = fn(seed, rm)
    cand["materialization_status"] = "MATERIALIZED"
    return cand


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(description="DS Candidate Materializer")
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--map", required=True)
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    seeds = json.loads(Path(args.seeds).read_text(encoding="utf-8"))
    rm = json.loads(Path(args.map).read_text(encoding="utf-8"))
    out = [materialize_ds_seed(s, rm) for s in seeds]
    from collections import Counter
    c = Counter(x.get("materialization_status") for x in out)
    out_path = Path(args.out) if args.out else Path(args.seeds).with_name("ds_materialized.json")
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"total": len(out), "by_status": dict(c)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
