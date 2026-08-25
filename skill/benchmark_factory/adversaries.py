"""L5 — Oracle–Naive Sandwich 的 invalid side：adversaries + responsibility matrix。

意义：baseline 不需要每项都失败，只需要在它负责攻击的漏洞上失败。
这比"invalid baseline 最终总分 < 0.5"科学得多。
"""
RESPONSIBILITY = {
    "random": {"discrimination", "calibration"},
    "always_positive": {"discrimination", "sentinel_fpr"},
    "always_negative": {"discrimination", "sentinel_tpr"},
    "geometry_only": {"within_geometry_discrimination"},
    "good_probability_random_stability": {"robustness_awareness"},
    "good_reference_bad_prediction": {"external_validity"},
}


def check_responsibility(baseline_name: str, failed_axes: set) -> bool:
    """该 baseline 是否在它负责的漏洞上失败了？"""
    responsible = RESPONSIBILITY[baseline_name]
    return bool(failed_axes & responsible)
