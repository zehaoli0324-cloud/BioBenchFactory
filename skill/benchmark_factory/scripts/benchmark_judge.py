#!/usr/bin/env python3
"""Scientific Benchmark Judge — 评价 Stage 0 挖出的 benchmark 出发点。

四层判定：
LEVEL 1 Eligibility（G1-G7 hard gates）→ PASS/REJECT
LEVEL 2 Scientificity（0-100：真科学 vs 套皮数据处理）
LEVEL 3 Difficulty（Human Expert / Scientific Reasoning / Agent Gap Prior）
LEVEL 4 Self-Attack（7 attacks：cookbook/domain_strip/lookup/volume/hidden/naive/consequence）
→ Verdict Card（PRIME / PROMISING / REJECT_*）

核心原则：
- Scientificity > Difficulty > Agent Gap Prior
- Agent Gap Prior ≠ Observed Frontier Difficulty（前者造题阶段估计，后者 freeze 后实测）
- 参照 TB-Science CONTRIBUTING：科学术语本身不构成科学性；难度必须是 substantive，不能靠堆步骤/针对当前模型
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List


class TaskType(str, Enum):
    DATA_ANALYSIS = "AI_FOR_DATA_ANALYSIS"
    RESEARCH = "AI_FOR_RESEARCH"
    HYBRID = "HYBRID_AI_SCIENTIST"
    GENERIC = "GENERIC_REJECT"


@dataclass
class GateResult:
    passed: bool
    reason: str


@dataclass
class Score:
    proposed: float
    audited: float
    cap: float = 100.0
    evidence: List[str] = field(default_factory=list)
    attacks: Dict[str, str] = field(default_factory=dict)


@dataclass
class CandidateEvaluation:
    candidate_id: str
    gates: Dict[str, GateResult]
    task_type: TaskType
    scientificity: Score
    human_difficulty: Score
    scientific_difficulty: Score
    agent_gap_prior: Score
    decision: str
    required_capabilities: List[str] = field(default_factory=list)


# ---------------- LEVEL 1: G1-G7 hard gates ----------------
def evaluate_gates(c: Dict[str, Any]) -> Dict[str, GateResult]:
    return {
        "G1_real_workflow": GateResult(
            bool(c.get("source_experiment_refs")),
            "must trace to real experiments (EXP refs)"),
        "G2_observable": GateResult(
            c.get("observability", {}).get("all_required_information_visible", False),
            "required solution information must exist before replay point"),
        "G3_verifiable": GateResult(
            c.get("truth", {}).get("machine_verifiable", False),
            "truth must be objectively checkable"),
        "G4_solvable": GateResult(
            bool(c.get("oracle_skeleton", {}).get("operations")),
            "at least one honest solution path (oracle skeleton)"),
        "G5_outcome_verified": GateResult(
            c.get("verification", {}).get("grades_outcome", False),
            "verifier must grade scientific outcome, not algorithm reproduction"),
        "G6_domain_necessary": GateResult(
            c.get("scientificity", {}).get("domain_knowledge_required", False),
            "scientific dressing alone is insufficient; domain knowledge must be required"),
        "G7_noncontrived": GateResult(
            not c.get("difficulty", {}).get("contrived", False),
            "difficulty must arise naturally (method choice/uncertainty/domain), not from volume/format traps"),
    }


def gates_pass(gates: Dict[str, GateResult]) -> bool:
    return all(g.passed for g in gates.values())


# ---------------- Task classification（加权） ----------------
RESEARCH_WEIGHTS = {
    "model_criticism": 3, "identifiability": 3, "mechanism_discrimination": 3,
    "falsification": 3, "experimental_design": 3, "claim_boundary": 2,
    "evidence_synthesis": 2, "generalization": 2, "transfer": 2,
}
ANALYSIS_WEIGHTS = {
    "data_processing": 3, "representation": 3, "qc": 2, "prediction": 2,
    "reconstruction": 3, "model_fitting": 2, "reproduction": 2,
}


def classify_candidate(operations: List[str]) -> TaskType:
    research = sum(RESEARCH_WEIGHTS.get(op, 0) for op in operations)
    analysis = sum(ANALYSIS_WEIGHTS.get(op, 0) for op in operations)
    if research >= 5 and analysis >= 5:
        return TaskType.HYBRID
    if research > analysis:
        return TaskType.RESEARCH
    if analysis > 0:
        return TaskType.DATA_ANALYSIS
    return TaskType.GENERIC


# ---------------- LEVEL 2: Scientificity（0-100） ----------------
def score_scientificity(c: Dict[str, Any]) -> float:
    s = c.get("scores", {})
    return sum([
        s.get("real_research_decision", 0),        # 0-20
        s.get("domain_knowledge", 0),              # 0-20
        s.get("evidence_claim_reasoning", 0),      # 0-20
        s.get("model_measurement_awareness", 0),   # 0-15
        s.get("scientific_consequence", 0),        # 0-15
        s.get("research_authenticity", 0),         # 0-10
    ])


# ---------------- LEVEL 3: Scientific Reasoning Difficulty（6 维） ----------------
REASONING_WEIGHTS = {
    "representation_choice": 15,
    "sparse_incomplete_evidence": 15,
    "model_criticism_identifiability": 20,
    "mechanistic_alternatives": 20,
    "uncertainty_claim_boundary": 15,
    "experimental_causal_reasoning": 15,
}


def score_scientific_reasoning(c: Dict[str, Any]) -> float:
    """6 维加权和（0-100）。每维 score 0-20 → 归一化后乘权重。"""
    d = c.get("reasoning", {})
    total_weight = sum(REASONING_WEIGHTS.values())
    # 每维满分 20（与 6 维 × 20 = 120 的 scale 对齐后映射到 100）
    normalized = sum(min(d.get(k, 0), 20) / 20.0 * w for k, w in REASONING_WEIGHTS.items())
    return normalized / total_weight * 100


# ---------------- LEVEL 4: Self-attacks ----------------
def self_audit_scientificity(candidate: Dict[str, Any], proposed: float) -> Score:
    cap = 100.0
    attacks: Dict[str, str] = {}
    a = candidate.get("attacks", {})
    if a.get("cookbook_solvable"):
        cap = min(cap, 60); attacks["cookbook"] = "FAIL"
    else:
        attacks["cookbook"] = "PASS"
    if a.get("domain_strip_preserves_task"):
        cap = min(cap, 60); attacks["domain_strip"] = "FAIL"
    else:
        attacks["domain_strip"] = "PASS"
    if not a.get("wrong_answer_changes_science", False):
        cap = min(cap, 50); attacks["scientific_consequence"] = "FAIL"
    else:
        attacks["scientific_consequence"] = "PASS"
    return Score(proposed=proposed, audited=min(proposed, cap), cap=cap, attacks=attacks)


def self_audit_difficulty(candidate: Dict[str, Any], proposed: float) -> Score:
    cap = 100.0
    attacks: Dict[str, str] = {}
    a = candidate.get("attacks", {})
    if a.get("lookup_solvable"):
        cap = min(cap, 30); attacks["lookup"] = "FAIL"
    else:
        attacks["lookup"] = "PASS"
    if a.get("difficulty_is_volume_only"):
        cap = min(cap, 50); attacks["volume"] = "FAIL"
    else:
        attacks["volume"] = "PASS"
    if a.get("cookbook_solvable"):
        cap = min(cap, 55); attacks["cookbook_difficulty"] = "FAIL"
    else:
        attacks["cookbook_difficulty"] = "PASS"
    naive = candidate.get("naive_probe", {}).get("best_normalized_score")
    if naive is not None:
        if naive >= 0.85:
            cap = min(cap, 35)
        elif naive >= 0.70:
            cap = min(cap, 50)
        elif naive >= 0.55:
            cap = min(cap, 70)
        attacks["naive_baseline"] = f"best={naive:.2f}"
    return Score(proposed=proposed, audited=min(proposed, cap), cap=cap, attacks=attacks)


# ---------------- Final verdict ----------------
def final_verdict(e: CandidateEvaluation) -> str:
    if not gates_pass(e.gates):
        return "REJECT"
    if e.scientificity.audited < 65:
        return "REJECT_GENERIC"
    if e.scientific_difficulty.audited < 60:
        return "TOO_EASY"
    if (e.scientificity.audited >= 80 and e.scientific_difficulty.audited >= 75
            and e.human_difficulty.audited >= 60):
        return "PRIME"
    return "PROMISING"


def evaluate_candidate(c: Dict[str, Any]) -> CandidateEvaluation:
    """完整评估一个 candidate spec。

    c 期望结构：gates 输入（source_experiment_refs/observability/truth/oracle_skeleton/
    verification/scientificity/difficulty）、scientific_operation、scores、reasoning、
    attacks、naive_probe、required_capabilities。
    DS 任务（AI for Data Analysis / Hybrid）可提供 ds_reasoning（8 维 Data Science profile），
    用 Data Science Difficulty 而非 mechanism-heavy 的 6 维 reasoning——根治 judge bias。
    """
    gates = evaluate_gates(c)
    task_type = classify_candidate(c.get("scientific_operation", []))
    sci = self_audit_scientificity(c, score_scientificity(c))
    human = Score(proposed=c.get("difficulty", {}).get("human_expert", 0),
                  audited=c.get("difficulty", {}).get("human_expert", 0))
    # type-specific difficulty: task-profiled（N/A 不进分母，修复 mechanism 偏置）
    try:
        from scripts.difficulty_profile import compute_difficulty, infer_profile
        profile = c.get("difficulty_profile") or infer_profile(c.get("archetype", ""))
        sdiff_proposed = compute_difficulty(profile, c.get("reasoning", {}),
                                            coupled=c.get("coupled_difficulty", False))
    except Exception:
        sdiff_proposed = score_scientific_reasoning(c)
    sdiff = self_audit_difficulty(c, sdiff_proposed)
    gap = self_audit_difficulty(c, c.get("difficulty", {}).get("agent_gap_prior", 0))
    e = CandidateEvaluation(
        candidate_id=c.get("candidate_id", "?"),
        gates=gates, task_type=task_type, scientificity=sci,
        human_difficulty=human, scientific_difficulty=sdiff, agent_gap_prior=gap,
        decision="PENDING",
        required_capabilities=c.get("required_capabilities", []),
    )
    e.decision = final_verdict(e)
    return e


def verdict_to_yaml(e: CandidateEvaluation) -> str:
    return f"""candidate_id: {e.candidate_id}
eligibility: {"PASS" if gates_pass(e.gates) else "REJECT"}
  gates:
""" + "\n".join(f"    {k}: {'PASS' if g.passed else 'FAIL'} ({g.reason})" for k, g in e.gates.items()) + f"""
classification: {e.task_type.value}
scientificity:
  proposed: {e.scientificity.proposed:.0f}
  audited: {e.scientificity.audited:.0f}
human_expert_difficulty:
  proposed: {e.human_difficulty.proposed:.0f}
scientific_reasoning_difficulty:
  proposed: {e.scientific_difficulty.proposed:.0f}
  audited: {e.scientific_difficulty.audited:.0f}
agent_gap_prior:
  audited: {e.agent_gap_prior.audited:.0f}
  note: "报告量，不影响 verdict——真正难的科学任务即使当前模型碰巧会做也是好任务"
self_attacks:
""" + "\n".join(f"  {k}: {v}" for k, v in e.scientificity.attacks.items()) + f"""
required_capabilities: {e.required_capabilities}
recommendation: {e.decision}
# freeze 后记录（永不回改本版本）：Observed Frontier Difficulty
observed_frontier_difficulty: null
"""


def main() -> int:
    import argparse
    import json
    from pathlib import Path
    ap = argparse.ArgumentParser(description="Scientific Benchmark Judge")
    ap.add_argument("--candidate", required=True, help="candidate spec JSON")
    ap.add_argument("--out", default="", help="output path")
    args = ap.parse_args()
    c = json.loads(Path(args.candidate).read_text(encoding="utf-8"))
    e = evaluate_candidate(c)
    out = Path(args.out) if args.out else Path(args.candidate).with_name("verdict.yaml")
    out.write_text(verdict_to_yaml(e), encoding="utf-8")
    print(verdict_to_yaml(e))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
