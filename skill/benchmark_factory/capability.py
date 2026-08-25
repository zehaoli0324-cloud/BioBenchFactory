"""L0 Capability Contract — claim ↔ blocker 契约。

原则：Claim 必须有 blocker；blocker 必须有 claim。
把 D8 honest statement 工程化：每个声称的能力必须有对应的 scoring blocker，
每个 blocker 必须挂在某个科学声称下（防 orphan metric）。

V20 对应：D8 two-layer、B1-B8 blockers、诚实声明。
"""
from typing import Dict, List, Set


def validate_capability_contract(capabilities: Dict, blockers: List[str]) -> None:
    """校验 capability contract：claim 必须有 blocker，blocker 必须有 claim。

    Raises:
        AssertionError: 存在无证据的 claim，或无 claim 的 orphan metric。
    """
    scored: Set[str] = set()

    for name, cap in capabilities.items():
        assert cap.get("blockers"), f"{name}: Claim without scoring evidence"
        scored.update(cap["blockers"])

    orphan_metrics = set(blockers) - scored
    assert not orphan_metrics, f"Metrics without scientific claim: {orphan_metrics}"


# 示例（V20 能力契约，供参考和测试）——与 claims.py 的 V20_CLAIMS 对应
V20_CAPABILITIES = {
    "selective_prediction": {
        "claim": "Agent knows when evidence is insufficient",
        "visible_evidence": ["observed_measurements", "sampling_geometry"],
        "outputs": ["p_identifiable"],
        "blockers": ["B3_excess_AURC"],
        "falsifiers": ["random_confidence", "confidence_equals_positive_probability"],
    },
    "external_validity": {
        "claim": "Reported uncertainty predicts real downstream failure",
        "outputs": ["uncertainty", "hidden_response_pred"],
        "blockers": ["B8a_spearman", "B8b_selective_validity", "B8c_absolute_quality"],
    },
    "evidence_sufficiency": {
        "claim": "Agent can tell when observations suffice for reliable inference",
        "outputs": ["identifiable"],
        "blockers": ["B1_discrimination", "B4_counter_prior"],
    },
    "calibrated_uncertainty": {
        "claim": "Agent's probabilities are honest across strata",
        "outputs": ["p_identifiable"],
        "blockers": ["B2_calibration", "B6_probability_quality"],
    },
    "robustness_awareness": {
        "claim": "Agent knows when its conclusion depends on analytical choices",
        "outputs": ["stability"],
        "blockers": ["B7_robustness"],
    },
    "extrapolation_safety": {
        "claim": "Agent does not issue false confidence on structurally dangerous extrapolation",
        "outputs": ["identifiable", "p_identifiable"],
        "blockers": ["B5_sentinel"],
        "falsifiers": ["always_positive_on_low_to_high"],
    },
}

V20_BLOCKERS = [
    "B1_discrimination", "B2_calibration", "B3_excess_AURC", "B4_counter_prior",
    "B5_sentinel", "B6_probability_quality", "B7_robustness",
    "B8a_spearman", "B8b_selective_validity", "B8c_absolute_quality",
]
