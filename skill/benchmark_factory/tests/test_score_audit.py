from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import score_audit


def base_spec() -> dict:
    return {
        "scientific_importance": {"proposed": 13, "consequence": "mechanism_claim", "downstream_refs": ["EXP_021"]},
        "truth_quality": {"proposed": 18, "truth_type": "experimental", "truth_independence": "high", "provenance_ok": True, "circularity_risk": False},
        "observability": {"proposed": 12, "info_available": "all"},
        "frontier_gap_prior": {"proposed": 12, "cookbook_reducible": False, "required_failure_modes": ["F3", "F4"]},
        "naive_resistance": {"proposed": 7, "best_naive": 0.52},
        "instance_scalability": {"proposed": 8, "raw_units": 2040, "independent_units": 58},
        "external_validity_potential": {"proposed": 4, "has_validation_asset": True, "independent_of_reference": True},
        "leakage_confound_resistance": {"proposed": 4, "shortcut_auc": 0.45, "group_disjoint_feasible": True},
        "engineering_feasibility": {"proposed": 4, "probe": {"data_accessible": True, "formats_parseable": True, "metadata_sufficient": True, "code_runs": True, "manual_mapping_needed": False}},
    }


def test_audit_all_passes_clean_case():
    r = score_audit.audit_all(base_spec())
    assert r["_total"]["audited"] <= r["_total"]["proposed"]
    # 独立单位收缩（2040→58）应扣 scalability
    assert r["instance_scalability"]["audited"] < r["instance_scalability"]["proposed"]


def test_circular_truth_capped():
    """P5: truth 与目标同规则（author-derived heuristic）→ cap=8。"""
    spec = base_spec()
    spec["truth_quality"] = {"proposed": 18, "truth_type": "reproduced", "truth_independence": "low",
                             "provenance_ok": False, "circularity_risk": True}
    r = score_audit.audit_all(spec)
    assert r["truth_quality"]["audited"] == 8


def test_importance_consequence_cap():
    """P5: 无下游依赖的中间分析 → cap=7。"""
    spec = base_spec()
    spec["scientific_importance"] = {"proposed": 13, "consequence": "intermediate_analysis_only", "downstream_refs": []}
    r = score_audit.audit_all(spec)
    assert r["scientific_importance"]["audited"] == 7


def test_frontier_gap_cookbook_cap():
    """P5: 可规约成固定 cookbook → cap=6。"""
    spec = base_spec()
    spec["frontier_gap_prior"] = {"proposed": 13, "cookbook_reducible": True, "required_failure_modes": []}
    r = score_audit.audit_all(spec)
    assert r["frontier_gap_prior"]["audited"] == 6


def test_naive_resistance_cap():
    """P5: best naive 0.88 → cap=2（简单 baseline 打穿）。"""
    spec = base_spec()
    spec["naive_resistance"] = {"proposed": 9, "best_naive": 0.88}
    r = score_audit.audit_all(spec)
    assert r["naive_resistance"]["audited"] == 2


def test_naive_not_run_cap():
    """P5: 没跑 naive probe → cap=6。"""
    spec = base_spec()
    spec["naive_resistance"] = {"proposed": 9, "best_naive": None}
    r = score_audit.audit_all(spec)
    assert r["naive_resistance"]["audited"] == 6


def test_leakage_shortcut_cap():
    """P5: metadata-only AUC 0.83 → leakage cap=2。"""
    spec = base_spec()
    spec["leakage_confound_resistance"] = {"proposed": 5, "shortcut_auc": 0.83, "group_disjoint_feasible": True}
    r = score_audit.audit_all(spec)
    assert r["leakage_confound_resistance"]["audited"] == 2


def test_observability_missing_info_zero():
    """P5: 必要信息不可见 → audited=0（G2 级失败）。"""
    spec = base_spec()
    spec["observability"] = {"proposed": 12, "info_available": "missing"}
    r = score_audit.audit_all(spec)
    assert r["observability"]["audited"] == 0
