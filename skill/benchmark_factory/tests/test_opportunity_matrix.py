from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import opportunity_matrix as om


def sample_rm() -> dict:
    """带 KO + dose-response + 关系的 research_map。"""
    return {
        "claims": [{"id": "CLAIM_001", "claim": "Alu is required for looping"}],
        "experiments": [
            {"experiment_id": "EXP_001", "experiment_type": ["knockout", "rescue"],
             "importance": {"is_major": True},
             "measurement": {"modalities": ["imaging"]},
             "design": {"doses": [], "timepoints": [], "cell_types": [], "groups": [], "controls": ["negative"]}},
            {"experiment_id": "EXP_002", "experiment_type": ["drug_treatment", "dose_response"],
             "importance": {"is_major": True},
             "measurement": {"modalities": ["viability"]},
             "design": {"doses": [{"value": 0.1}, {"value": 1.0}, {"value": 10.0}],
                        "timepoints": [], "cell_types": [], "groups": [], "controls": []}},
            {"experiment_id": "EXP_003", "experiment_type": ["sequencing"],
             "importance": {"is_major": False},
             "measurement": {"modalities": ["bulk_rna_seq"]},
             "design": {"doses": [], "timepoints": [], "cell_types": [], "groups": [], "controls": []}},
        ],
        "experimental_chain": [
            {"step_id": "R001", "experiment_ref": "EXP_001"},
            {"step_id": "R002", "experiment_ref": "EXP_002"},
            {"step_id": "R003", "experiment_ref": "EXP_003"},
        ],
        "analysis_pipelines": [{"id": "PIPE_001", "operation": "differential expression"}],
        "data_assets": [{"accession": "GSE123", "role": "PRIMARY_GENERATED"}],
    }


def test_collect_m_surfaces():
    rm = sample_rm()
    s = om.collect_m_surfaces(rm)
    assert len(s["M2_experiments"]) == 3
    assert len(s["M3_relations"]) == 2  # chain 相邻对
    assert len(s["M6_contexts"]) >= 1   # control axis
    assert len(s["M7_validation"]) == 1


def test_opportunity_cells_not_checked_initial():
    rm = sample_rm()
    cells = om.build_opportunity_cells(rm)
    assert cells
    # 初始全部 NOT_CHECKED（或 NOT_APPLICABLE）
    statuses = {c.status for c in cells}
    assert om.OpportunityStatus.NOT_CHECKED in statuses
    # KO 对象应有 FALSIFY 变换
    ko_cells = [c for c in cells if c.transformation == "FALSIFY" and c.surface == "M2_experiments"]
    assert ko_cells


def test_exhaustion_report_incomplete():
    rm = sample_rm()
    cells = om.build_opportunity_cells(rm)
    rep = om.exhaustion_report(cells)
    assert not rep["complete"]  # 全部 NOT_CHECKED
    assert rep["coverage"] == 0.0


def test_exhaustion_complete_when_all_checked():
    cells = [
        om.OpportunityCell("E1", "M2_experiments", "HIDE", ["F3"],
                           om.OpportunityStatus.PROMOTED, "ok"),
        om.OpportunityCell("E2", "M2_experiments", "FALSIFY", ["F6"],
                           om.OpportunityStatus.NOT_APPLICABLE, "no"),
    ]
    rep = om.exhaustion_report(cells)
    assert rep["complete"]
    assert rep["coverage"] == 1.0


def test_paper_mining_complete_four_conditions():
    assert om.paper_mining_complete(True, 1.0, True, 0.05)
    assert not om.paper_mining_complete(False, 1.0, True, 0.05)
    assert not om.paper_mining_complete(True, 0.8, True, 0.05)
    assert not om.paper_mining_complete(True, 1.0, False, 0.05)
    assert not om.paper_mining_complete(True, 1.0, True, 0.20)


def test_ledger_accounting():
    rm = sample_rm()
    cells = om.build_opportunity_cells(rm)
    surfaces = om.collect_m_surfaces(rm)
    # 模拟部分处理：把一些格子标状态
    for c in cells[:3]:
        c.status = om.OpportunityStatus.PROMOTED
    for c in cells[3:6]:
        c.status = om.OpportunityStatus.REJECTED
    ledger = om.ledger_from_cells(cells, surfaces,
                                  {"generated": 6, "promoted": 3, "rejected": 3, "diagnostic": 0})
    assert ledger["accounting_valid"]
    assert "M1_claims" in ledger["material_surfaces"]


def test_classify_relation_types():
    """M3 关系类型：KO→rescue 应识别为 KO_RESCUE。"""
    ko = {"experiment_type": ["knockout"]}
    rescue = {"experiment_type": ["rescue"]}
    inhibitor = {"experiment_type": ["inhibitor"]}
    seq = {"experiment_type": ["sequencing"]}
    assert om.classify_relation(ko, rescue) == "KO_RESCUE"
    assert om.classify_relation(ko, inhibitor) == "MECHANISM_INHIBITOR"
    assert om.classify_relation(seq, ko) == "MODEL_FALSIFICATION"
    assert om.classify_relation(None, None) == "TRAJECTORY_STEP"


def test_saturation_test():
    """Saturation：独立 Agent 新机会重复率。"""
    existing = ["hide high dose and judge identifiability", "choose next dose experiment"]
    suggestions = [
        "hide high dose and judge identifiability",   # 重复
        "choose next dose experiment",                # 重复
        "predict cross-cell-line transfer",           # 新增
        "design rescue experiment for off-target check",  # 新增
    ]
    res = om.saturation_test(suggestions, existing)
    assert res["novel_valid_rate"] == 0.5
    assert not res["saturated"]                        # NVR 50% > 10%

    # 全重复 → saturated
    res2 = om.saturation_test(existing[:1], existing)
    assert res2["saturated"]
