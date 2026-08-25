"""L8 — Claim Ledger / overclaim audit。

防：trajectory 里发现 GPT 对 batch 弱 → PR 里说 benchmark 测了 batch reasoning。
scored_claims / diagnostic_only / not_measured 三分。
"""
from typing import Dict, List


def audit_claims(claims: Dict, implemented_blockers: List[str]) -> None:
    for claim, blockers in claims["scored_claims"].items():
        missing = set(blockers) - set(implemented_blockers)
        assert not missing, f"{claim} is overclaimed: missing evidence {missing}"


V20_CLAIMS = {
    "scored_claims": {
        "evidence_sufficiency": ["B1_discrimination", "B4_counter_prior"],
        "calibrated_uncertainty": ["B2_calibration", "B6_probability_quality"],
        "selective_prediction": ["B3_excess_AURC"],
        "robustness_awareness": ["B7_robustness"],
        "extrapolation_safety": ["B5_sentinel"],
        "external_validity": ["B8a_spearman", "B8b_selective_validity", "B8c_absolute_quality"],
    },
    "diagnostic_only": {
        "false_consensus_detection": "failed observability gate"
    },
    "not_measured": [
        "batch_artifact_detection",
        "experimental_unit_reconstruction",
    ],
}
