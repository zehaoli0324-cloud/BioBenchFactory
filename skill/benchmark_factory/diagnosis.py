"""L7 — Blocker dependency graph / root-cause。

V20 教训：B1/B2/B6 不是三个独立问题——calibration 是 discrimination 的下游症状
（根因：RMS scalarization 丢失 DE signal）。
"""
DEPENDENCIES = {
    "calibration": ["discrimination"],
    "selective_prediction": ["discrimination"],
    "probability_quality": ["discrimination"],
    "external_selectivity": ["hidden_prediction", "uncertainty_ordering"],
    "robustness_awareness": ["model_sensitivity_estimation"],
}


def root_causes(failed, dependencies=None):
    dependencies = dependencies or DEPENDENCIES
    roots = []
    for metric in failed:
        parents = dependencies.get(metric, [])
        if not any(p in failed for p in parents):
            roots.append(metric)
    return roots
