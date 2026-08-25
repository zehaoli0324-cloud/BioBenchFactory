from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import benchmark_judge as bj


def strong_research_candidate() -> dict:
    """P001_C04 风格：KO→rescue 遗传互补（机制题）。"""
    return {
        "candidate_id": "P001_C04",
        "archetype": "A02",  # → MECHANISM_CAUSAL profile
        "source_experiment_refs": ["EXP_039", "EXP_064"],
        "observability": {"all_required_information_visible": True},
        "truth": {"machine_verifiable": True, "type": "experimental"},
        "oracle_skeleton": {"operations": ["fit complementarity model", "predict rescue"]},
        "verification": {"grades_outcome": True},
        "scientificity": {"domain_knowledge_required": True},
        "difficulty": {"contrived": False, "human_expert": 72, "agent_gap_prior": 86},
        "scientific_operation": ["mechanism_discrimination", "falsification", "claim_boundary", "experimental_design"],
        "scores": {"real_research_decision": 18, "domain_knowledge": 17, "evidence_claim_reasoning": 18,
                   "model_measurement_awareness": 12, "scientific_consequence": 14, "research_authenticity": 9},
        "reasoning": {"representation_choice": 11, "sparse_incomplete_evidence": 13, "model_criticism_identifiability": 18,
                      "mechanistic_alternatives": 19, "uncertainty_claim_boundary": 14, "experimental_causal_reasoning": 17},
        "attacks": {"cookbook_solvable": False, "domain_strip_preserves_task": False,
                    "lookup_solvable": False, "difficulty_is_volume_only": False,
                    "wrong_answer_changes_science": True},
        "naive_probe": {"best_normalized_score": 0.35},
        "required_capabilities": ["model_criticism", "causal_discrimination", "uncertainty", "experimental_design"],
    }


def generic_data_task() -> dict:
    """去掉生物名词就是普通 ETL/ML——应判 REJECT_GENERIC 或低 scientificity。"""
    c = strong_research_candidate()
    c["candidate_id"] = "GENERIC_01"
    c["scientific_operation"] = ["data_processing", "model_fitting"]
    c["scores"] = {"real_research_decision": 3, "domain_knowledge": 2, "evidence_claim_reasoning": 2,
                   "model_measurement_awareness": 3, "scientific_consequence": 2, "research_authenticity": 3}
    c["attacks"]["cookbook_solvable"] = True
    c["attacks"]["domain_strip_preserves_task"] = True
    return c


def test_classification():
    assert bj.classify_candidate(["mechanism_discrimination", "falsification", "experimental_design"]) == bj.TaskType.RESEARCH
    assert bj.classify_candidate(["data_processing", "model_fitting"]) == bj.TaskType.DATA_ANALYSIS
    # HYBRID 需要 research>=5 且 analysis>=5
    assert bj.classify_candidate(["mechanism_discrimination", "falsification", "prediction", "representation"]) == bj.TaskType.HYBRID


def test_strong_candidate_primes():
    e = bj.evaluate_candidate(strong_research_candidate())
    assert bj.gates_pass(e.gates)
    assert e.task_type == bj.TaskType.HYBRID or e.task_type == bj.TaskType.RESEARCH
    assert e.scientificity.audited >= 80
    assert e.decision in ("PRIME", "PROMISING")


def test_generic_rejected():
    e = bj.evaluate_candidate(generic_data_task())
    # cookbook + domain-strip attack 必须 FAIL（即使 proposed 低，攻击记录仍应存在）
    assert e.scientificity.attacks["cookbook"] == "FAIL"
    assert e.scientificity.attacks["domain_strip"] == "FAIL"
    assert e.scientificity.audited < 65
    assert e.decision == "REJECT_GENERIC"


def test_gates_reject_missing_truth():
    c = strong_research_candidate()
    c["truth"] = {"machine_verifiable": False}
    e = bj.evaluate_candidate(c)
    assert not e.gates["G3_verifiable"].passed
    assert e.decision == "REJECT"


def test_naive_cap():
    c = strong_research_candidate()
    c["naive_probe"] = {"best_normalized_score": 0.90}
    e = bj.evaluate_candidate(c)
    assert e.scientific_difficulty.audited <= 35


def test_gap_prior_does_not_block_prime():
    """评审关键设计：PRIME 不要求 agent_gap_prior 高——真正难的科学任务即使当前模型碰巧会做也是好任务；
    只因为某代模型奇怪 weakness 失败的题不是好 benchmark。"""
    c = strong_research_candidate()
    c["difficulty"]["agent_gap_prior"] = 10   # 极低 gap（当前模型可能已经会做）
    e = bj.evaluate_candidate(c)
    assert e.decision == "PRIME"  # gap 不影响 verdict
    assert e.agent_gap_prior.audited <= 10    # gap 只作为报告量


def test_low_scientificity_rejects_even_high_gap():
    """反向：gap 高但 scientificity 低 → 仍 REJECT_GENERIC（防'针对模型弱点的怪题'）。"""
    c = generic_data_task()
    c["difficulty"]["agent_gap_prior"] = 95   # 高 gap
    e = bj.evaluate_candidate(c)
    assert e.decision == "REJECT_GENERIC"
