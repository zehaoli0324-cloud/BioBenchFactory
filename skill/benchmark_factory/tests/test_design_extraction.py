from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import research_map

CTX = (
    "FOXG1 knockout mice (n = 3 per group) were compared with wild-type controls. "
    "Cells were treated with 0.1 nM and 10 nM DrugX versus vehicle control for 24 h. "
    "scrambled non-targeting gRNA served as negative control. "
    "Re-expression of FOXG1 rescued the phenotype. n = 500 cells were analyzed per condition. "
    "Three mice per genotype (n = 3) were used for RNA extraction. "
    "RNA was pooled from n = 3 mice per group."
)


def test_extract_groups():
    groups = research_map.extract_groups(CTX, "S1")
    assert groups
    assert any("FOXG1" in g["numerator"] and "wild-type" in g["denominator"] for g in groups)


def test_classify_control_roles():
    roles = {r["role"] for r in research_map.classify_control_roles(CTX)}
    assert "wildtype" in roles
    assert "vehicle" in roles
    assert "scrambled" in roles
    assert "rescue" in roles


def test_extract_experimental_units():
    units = research_map.extract_experimental_units(CTX)
    levels = {u["level"] for u in units}
    assert "animals" in levels  # n=3 mice
    assert "cells" in levels    # n=500 cells


def test_extract_primary_comparison():
    pc = research_map.extract_primary_comparison(CTX)
    assert pc["present"]
    assert "FOXG1" in pc["numerator"]


def test_design_completeness_matrix():
    exp = {
        "scientific_purpose": {"value": "Test FOXG1 KO effect", "status": "AGENT_REVIEWED",
                               "candidate_evidence": [{"source": "S1", "snippet": "Test whether..."}]},
        "design": {"experimental_units": [{"n": 3, "unit": "mice", "level": "animals"}],
                   "perturbations": ["knockout"], "groups": [{"numerator": "FOXG1", "denominator": "WT"}],
                   "controls": ["wildtype"], "control_roles": [{"role": "wildtype"}],
                   "doses": [{"value": 0.1}], "timepoints": [], "cell_types": []},
        "measurement": {"modalities": ["sequencing"]},
        "statistics": {"unit_of_analysis": ["mice"], "tests": [{"name": "student_t_test"}]},
    }
    cm = research_map.design_completeness(exp)
    assert cm["complete"]
    assert cm["n_complete"] == 9

    # 缺 statistics → incomplete
    exp2 = {**exp, "statistics": {"unit_of_analysis": [], "tests": []}}
    cm2 = research_map.design_completeness(exp2)
    assert not cm2["complete"]
    assert "statistics" in cm2["missing"]


def test_design_fields_in_built_card(tmp_path):
    """build_experiment_card 的 design 应包含 P5 新字段。"""
    p = tmp_path / "paper.txt"
    p.write_text(CTX)
    m = research_map.build_research_map([str(p)], "demo")
    d = m["experiments"][0]["design"]
    assert "groups" in d and "control_roles" in d and "experimental_units" in d and "primary_comparison" in d
