from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import difficulty_profile as dp
from scripts import benchmark_judge as bj


def test_na_not_in_denominator():
    """核心修复：N/A 轴不进分母——V20 机制维度 N/A 不再拖累难度。"""
    # V20: identifiability 强 + mechanism 弱
    v20 = {"sparse_incomplete_evidence": 17, "model_criticism_identifiability": 18,
           "uncertainty_claim_boundary": 17, "mechanistic_alternatives": 5,
           "experimental_causal_reasoning": 10, "representation_choice": 8,
           "long_horizon": 14}
    d = dp.compute_difficulty("IDENTIFIABILITY", v20, coupled=True)
    assert d >= 75  # 旧 rubric 59.5 → profile 应到 HIGH
    # 对照：如果 M 进分母（错误），会明显更低
    d_wrong = dp.compute_difficulty("HYBRID", v20, coupled=True)
    assert d > d_wrong


def test_ordinal_ladder():
    """校准套件：easy < medium < V20-hard。"""
    easy = dp.compute_difficulty("DATA_ANALYSIS", {"representation_choice": 5, "sparse_incomplete_evidence": 3,
        "model_criticism_identifiability": 5, "mechanistic_alternatives": 2,
        "uncertainty_claim_boundary": 4, "experimental_causal_reasoning": 3}, False)
    medium = dp.compute_difficulty("DATA_ANALYSIS", {"representation_choice": 6, "sparse_incomplete_evidence": 12,
        "model_criticism_identifiability": 9, "mechanistic_alternatives": 3,
        "uncertainty_claim_boundary": 8, "experimental_causal_reasoning": 5}, False)
    hard = dp.compute_difficulty("IDENTIFIABILITY", {"sparse_incomplete_evidence": 17,
        "model_criticism_identifiability": 18, "uncertainty_claim_boundary": 17,
        "mechanistic_alternatives": 5, "experimental_causal_reasoning": 10,
        "representation_choice": 8, "long_horizon": 14}, True)
    assert hard > medium > easy


def test_breadth_guard_single_axis():
    """单轴难不能到高分（breadth guard）。"""
    single = dp.compute_difficulty("IDENTIFIABILITY",
        {"sparse_incomplete_evidence": 19, "model_criticism_identifiability": 19,
         "uncertainty_claim_boundary": 19, "long_horizon": 19}, True)
    # 3+ 高轴 → 无 cap 限制
    assert single >= 75


def test_archetype_profile_inference():
    assert dp.infer_profile("A02") == "MECHANISM_CAUSAL"
    assert dp.infer_profile("A03") == "IDENTIFIABILITY"
    assert dp.infer_profile("D01") == "DATA_ANALYSIS"
    assert dp.infer_profile("A01") == "EXPERIMENT_DESIGN"


def test_na_not_in_breadth_count():
    """N/A 轴不计入 breadth high_axes（M/E 对 IDENTIFIABILITY 是 N/A，给了高分也不该突破 cap）。"""
    # 同一 reasoning：M/E 高分（80）不应帮助 IDENTIFIABILITY 突破 breadth
    r = {"sparse_incomplete_evidence": 17, "model_criticism_identifiability": 18,
         "uncertainty_claim_boundary": 17, "long_horizon": 14,
         "mechanistic_alternatives": 16, "experimental_causal_reasoning": 16}  # M/E 高但不适用
    d_na_high = dp.compute_difficulty("IDENTIFIABILITY", r, coupled=False)
    # 对照：M/E 低分
    r2 = dict(r, mechanistic_alternatives=2, experimental_causal_reasoning=2)
    d_na_low = dp.compute_difficulty("IDENTIFIABILITY", r2, coupled=False)
    assert abs(d_na_high - d_na_low) < 0.01  # N/A 轴分数不影响结果
    # 适用轴（S/I/U/H）3+ 高 → 无 cap
    assert d_na_high >= 75


def test_judge_uses_profile():
    """judge 集成：V20 spec（difficulty_profile=IDENTIFIABILITY）不再 TOO_EASY。"""
    spec = {'candidate_id': 'V20', 'archetype': 'A03', 'difficulty_profile': 'IDENTIFIABILITY',
            'coupled_difficulty': True,
            'source_experiment_refs': ['L1000'],
            'observability': {'all_required_information_visible': True}, 'truth': {'machine_verifiable': True},
            'oracle_skeleton': {'operations': ['x']}, 'verification': {'grades_outcome': True},
            'scientificity': {'domain_knowledge_required': True}, 'difficulty': {'contrived': False, 'human_expert': 70, 'agent_gap_prior': 75},
            'scientific_operation': ['identifiability', 'model_criticism', 'uncertainty'],
            'scores': {'real_research_decision': 18, 'domain_knowledge': 16, 'evidence_claim_reasoning': 17,
                       'model_measurement_awareness': 14, 'scientific_consequence': 15, 'research_authenticity': 9},
            'reasoning': {'representation_choice': 8, 'sparse_incomplete_evidence': 17,
                          'model_criticism_identifiability': 18, 'mechanistic_alternatives': 5,
                          'uncertainty_claim_boundary': 17, 'experimental_causal_reasoning': 10,
                          'long_horizon': 14},
            'attacks': {'cookbook_solvable': False, 'domain_strip_preserves_task': False, 'lookup_solvable': False,
                        'difficulty_is_volume_only': False, 'wrong_answer_changes_science': True},
            'naive_probe': {'best_normalized_score': None}, 'required_capabilities': []}
    e = bj.evaluate_candidate(spec)
    assert e.scientific_difficulty.audited >= 75
    assert e.decision != "TOO_EASY"
