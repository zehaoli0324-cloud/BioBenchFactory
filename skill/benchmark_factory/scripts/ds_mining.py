#!/usr/bin/env python3
"""Data-Science Mining Track — D01-D12 archetypes + Data Science Difficulty rubric。

解决 judge bias 的根治方案：数据分析类任务不再用 mechanism-heavy 的 reasoning rubric，
改用独立的 Data Science Difficulty（8 维）。

D 系列（AI for Data Analysis）与 A 系列（AI for Research）平行：
  Research Map → Research Objects → A01-A12
              → Data Objects  → D01-D12
"""
from __future__ import annotations

import re
from typing import Any, Dict, List

D_ARCHETYPES = {
    "D01": "RAW_TO_PROCESSED",
    "D02": "PIPELINE_REPAIR",
    "D03": "REPRESENTATION_CHOICE",
    "D04": "QC_ARTIFACT_DETECTION",
    "D05": "STATISTICAL_DESIGN",
    "D06": "MODEL_SELECTION",
    "D07": "MISSING_DATA_RECONSTRUCTION",
    "D08": "CROSS_CONTEXT_PREDICTION",
    "D09": "ROBUSTNESS",
    "D10": "MULTISTAGE_PIPELINE",
    "D11": "REPRODUCTION",
    "D12": "DATA_TO_DECISION",
}

# ---------------- Data Science Difficulty（8 维，0-100）----------------
DS_DIFFICULTY_WEIGHTS = {
    "representation_preprocessing": 15,
    "measurement_data_complexity": 10,
    "statistical_structure": 15,
    "confounding_batch_hierarchy": 15,
    "model_selection_adequacy": 15,
    "missingness_sparse_evidence": 10,
    "robustness_uncertainty": 10,
    "pipeline_horizon_cascading": 10,
}


def ds_difficulty(profile: Dict[str, Any]) -> float:
    """按 8 维 profile（每维 0-20）加权计算 Data Science Difficulty（0-100）。"""
    total_weight = sum(DS_DIFFICULTY_WEIGHTS.values())
    normalized = sum(min(profile.get(k, 0), 20) / 20.0 * w for k, w in DS_DIFFICULTY_WEIGHTS.items())
    return normalized / total_weight * 100


# ---------------- pipeline step 检查（6 个问题）----------------
STEP_OPERATIONS = {
    "ALIGNMENT": {"alternatives": ["STAR", "HISAT2", "Bowtie2"], "artifacts": ["count_matrix"]},
    "QUANTIFICATION": {"alternatives": ["featureCounts", "HTSeq", "Salmon"], "artifacts": ["count_matrix"]},
    "NORMALIZATION": {"alternatives": ["DESeq2_size", "TPM", "CPM", "quantile"], "artifacts": ["normalized_matrix"]},
    "DIFFERENTIAL_TEST": {"alternatives": ["DESeq2", "edgeR", "limma", "MAST"], "artifacts": ["de_table"]},
    "CLUSTERING": {"alternatives": ["Leiden", "Louvain", "kmeans", "hierarchical"], "artifacts": ["cluster_assignments"]},
    "REPRESENTATION": {"alternatives": ["PCA", "UMAP", "raw", "log_norm"], "artifacts": ["embedding"]},
    "QC": {"alternatives": ["threshold", "model-based"], "artifacts": ["qc_flags"]},
    "MODEL_FITTING": {"alternatives": ["linear", "Hill", "spline", "mechanistic"], "artifacts": ["fitted_params"]},
}


def scan_pipeline(pipe: Dict[str, Any], rm: Dict[str, Any]) -> List[Dict[str, Any]]:
    """对 analysis pipeline 的每个 step 检查 6 个问题 → 生成 DS seeds。"""
    steps = pipe.get("steps") or []
    seeds: List[Dict[str, Any]] = []
    for step in steps:
        op = step.get("operation", "").upper()
        spec = STEP_OPERATIONS.get(op)
        if not spec:
            continue
        sid = f"{pipe.get('pipeline_id', 'PIPE')}_{step.get('step_id', 'STEP')}"
        # 1. 有 raw + reference output → D01 / D11
        if step.get("outputs"):
            seeds.append(ds_seed("D01", sid, step, "RECONSTRUCT",
                                 "Reconstruct the processed artifact from raw inputs"))
            seeds.append(ds_seed("D11", sid, step, "REPRODUCE",
                                 "Reproduce the published numerical result"))
        # 2. 有合理 alternatives → D03 / D06 / D09
        if len(spec["alternatives"]) >= 2:
            seeds.append(ds_seed("D03", sid, step, "CHOOSE_REPRESENTATION",
                                 "Which representation preserves the task-relevant scientific structure?"))
            seeds.append(ds_seed("D06", sid, step, "MODEL_SELECTION",
                                 "Is the current model adequate for the hidden regime?"))
            seeds.append(ds_seed("D09", sid, step, "ROBUSTNESS",
                                 "Is the scientific result stable under reasonable analysis choices?"))
        # 3. QC 结构 → D04
        if op == "QC" or any(k in str(step.get("inputs", "")).lower() for k in ("qc", "quality")):
            seeds.append(ds_seed("D04", sid, step, "DETECT_ARTIFACT",
                                 "Which observations should be excluded from scientific analysis?"))
        # 4. 统计结构（n/unit/replicate）→ D05
        if any(k in str(step.get("method", "")).lower() for k in ("test", "anova", "regression", "mixed")):
            seeds.append(ds_seed("D05", sid, step, "STATISTICAL_DESIGN",
                                 "What is the correct statistical unit / design?"))
        # 5. 多步 → D10
        if len(steps) >= 3:
            seeds.append(ds_seed("D10", pipe.get("pipeline_id", "PIPE"), step, "MULTISTAGE",
                                 "Complete the multi-stage pipeline; earlier errors cascade"))
        # 6. 有 missingness 轴 → D07
        if step.get("missingness") or re.search(r"missing|dropout|sparse", str(step), re.I):
            seeds.append(ds_seed("D07", sid, step, "RECONSTRUCT_MISSING",
                                 "Reconstruct or abstain on missing values"))
    return dedupe(seeds)


def ds_seed(d_arch: str, sid: str, step: Dict[str, Any], transformation: str, question: str) -> Dict[str, Any]:
    return {"candidate_seed_id": f"dseed_{sid}_{d_arch}", "seed_type": "DATA_SCIENCE",
            "archetype_id": d_arch, "archetype_name": D_ARCHETYPES.get(d_arch, "?"),
            "transformation": transformation, "source_pipeline_step": sid,
            "scientific_operations": ["data_processing", "representation"],
            "failure_modes": ["F1_signal_extraction", "F2_shortcut_confound"],
            "scientific_decision": question, "status": "RAW_SEED"}


def dedupe(seeds: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen, out = set(), []
    for s in seeds:
        k = (s["archetype_id"], s["source_pipeline_step"])
        if k not in seen:
            seen.add(k)
            out.append(s)
    return out


def scan_analysis_graph(rm: Dict[str, Any]) -> List[Dict[str, Any]]:
    """对整个 research_map 的 pipelines 跑 scan_pipeline。

    兼容两种结构：
    - analysis_pipelines = [{"pipeline_id": ..., "steps": [...]}]  (完整 graph)
    - analysis_pipelines = [{"step": 1, "operation": "alignment", ...}]  (扁平 step 列表，extract 实际输出)
    """
    seeds: List[Dict[str, Any]] = []
    pipes = rm.get("analysis_pipelines", []) or []
    if pipes and isinstance(pipes[0], dict) and "operation" in pipes[0] and "steps" not in pipes[0]:
        # 扁平列表 → 单条 pseudo pipeline
        steps = [{"step_id": f"STEP_{p.get('step', i+1):03d}", "operation": str(p.get("operation", "")).upper(),
                  "inputs": [], "outputs": [p.get("operation", "")], "method": str(p.get("operation", ""))}
                 for i, p in enumerate(pipes)]
        seeds.extend(scan_pipeline({"pipeline_id": "PIPE_ALL", "steps": steps}, rm))
    else:
        for pipe in pipes:
            if isinstance(pipe, dict) and not pipe.get("steps"):
                ops = pipe.get("operations") or []
                steps = [{"step_id": f"STEP_{i+1:03d}", "operation": o.upper(),
                          "inputs": [], "outputs": [o], "method": o}
                         for i, o in enumerate(ops[:5])]
                pipe = {"pipeline_id": pipe.get("id", "PIPE"), "steps": steps}
            seeds.extend(scan_pipeline(pipe, rm))
    return seeds


def main() -> int:
    import argparse
    import json
    from pathlib import Path
    ap = argparse.ArgumentParser(description="Data-Science Mining Track")
    ap.add_argument("--map", required=True)
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    rm = json.loads(Path(args.map).read_text(encoding="utf-8"))
    seeds = scan_analysis_graph(rm)
    out = Path(args.out) if args.out else Path(args.map).with_name("ds_seeds.json")
    out.write_text(json.dumps(seeds, ensure_ascii=False, indent=2), encoding="utf-8")
    from collections import Counter
    c = Counter(s["archetype_id"] for s in seeds)
    print(json.dumps({"total": len(seeds), "by_archetype": dict(c)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
