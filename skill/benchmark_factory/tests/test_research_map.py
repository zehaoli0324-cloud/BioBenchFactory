from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import research_map

SAMPLE = """
We aimed to determine whether kinase K is required for drug-induced apoptosis.
Cells were treated with 0.1 nM, 1 nM, 10 nM and 100 nM DrugX for 1 h, 6 h and 24 h.
Figure 1A shows RNA-seq measurements. Reads were aligned with STAR and normalized before differential expression analysis with DESeq2.
Experiments were performed in three biological replicates and compared using an unpaired Student's t-test with Benjamini-Hochberg FDR correction.
Images were acquired on a Zeiss LSM 980 confocal microscope.
We found that K knockout reduced apoptosis (Figure 2B). We next asked whether this phenotype was specific to loss of K.
Re-expression of K rescued the phenotype in Figure 3C. These results suggest that K is required for DrugX-induced apoptosis.
RNA-seq data were deposited in GEO under accession GSE123456. Code is available at https://github.com/example/paper-code.
"""


def write_sample(tmp_path: Path) -> Path:
    p = tmp_path / "paper.txt"
    p.write_text(SAMPLE)
    return p


def _set_semantic(field: dict, value: str):
    field["value"] = value
    field["status"] = "AGENT_REVIEWED"
    field["source_evidence"] = field.get("candidate_evidence") or [{"source": "SRC_01", "snippet": value, "evidence_kind": "review"}]


def review_map(m: dict) -> dict:
    q = m["scientific_questions"]["big_question"]
    q["value"] = "Is kinase K required for DrugX-induced apoptosis?"
    q["status"] = "AGENT_REVIEWED"
    q["source_evidence"] = q.get("candidate_evidence") or [{"source":"SRC_01","snippet":"We aimed to determine whether kinase K is required for drug-induced apoptosis.","evidence_kind":"review"}]

    # Promote only a small number of true major experiments, never every figure/evidence node.
    majors = m["experiments"][: min(3, len(m["experiments"]))]
    for e in m["experiments"]:
        e["major_experiment"] = e in majors
        if not e["major_experiment"]:
            continue
        purpose = "Test a defined step in the kinase K / DrugX apoptosis mechanism."
        values = {
            "scientific_purpose": purpose,
            "reason_for_experiment": "Resolve an uncertainty left by the preceding evidence.",
            "previous_uncertainty": "Whether the observed association reflects a necessary role for kinase K.",
            "hypothesis": "Perturbing kinase K changes DrugX-induced apoptosis.",
            "result": "The experiment produced a measurable phenotype relevant to kinase K and apoptosis.",
            "authors_interpretation": "The result supports a role for kinase K in the DrugX response.",
            "what_it_proves": "The tested perturbation is associated with a reproducible change in the measured apoptosis phenotype in this experimental context.",
            "what_it_does_not_prove": "The experiment alone does not establish that kinase K is the only causal mediator across all cell types or treatment conditions.",
            "next_question_created": "Whether the conclusion survives an orthogonal or rescue test.",
        }
        for key, value in values.items():
            _set_semantic(e[key], value)
        e["review_status"] = "AGENT_REVIEWED"
        e["experiment_type_status"] = "AGENT_REVIEWED"
        e["design"]["status"] = "AGENT_REVIEWED"
        e["measurement"]["status"] = "AGENT_REVIEWED"
        e["statistics"]["status"] = "AGENT_REVIEWED"
        e["analysis_typing_status"] = "AGENT_REVIEWED"
        e["instrument_status"] = "AGENT_REVIEWED" if e.get("instruments") else "NOT_STATED"
        if not e["measurement"]["modalities"]:
            e["measurement"]["variables"] = ["apoptosis phenotype"]

    m["experimental_chain"] = []
    for i, e in enumerate(majors, 1):
        m["experimental_chain"].append({
            "step_id": f"R{i}",
            "experiment_ref": e["experiment_id"],
            "scientific_state_before": "Prior evidence left an unresolved mechanistic question.",
            "action": f"Perform reviewed experiment {e['experiment_id']}",
            "evidence_generated": ["reviewed experiment result"],
            "uncertainty_resolved": "One component of the mechanism was tested.",
            "uncertainty_created": "A stronger causal or generalization claim remained unresolved.",
            "status": "AGENT_REVIEWED",
        })

    m["data_provenance_search"]["searched"] = True
    m["data_provenance_search"]["status"] = "AGENT_REVIEWED"
    for a in m["data_assets"]:
        a["role"] = "PRIMARY_GENERATED"
        a["experiment_refs"] = [majors[0]["experiment_id"]] if majors else []
        if majors:
            majors[0]["data_asset_refs"] = [a["asset_id"]]
    return m


def test_extracts_research_map(tmp_path):
    p = write_sample(tmp_path)
    m = research_map.build_research_map([str(p)], "demo")
    assert m["experiments"]
    assert all(e["major_experiment"] is False for e in m["experiments"])
    assert all(e["review_status"] == "AUTO_EXTRACTED" for e in m["experiments"])
    assert any(a["repository"] == "GEO" and a["accession"] == "GSE123456" for a in m["data_assets"])
    assert any(a["url"].startswith("https://github.com/") for a in m["code_assets"])
    assert "alignment" in [x["operation"] for x in m["analysis_pipelines"]]
    assert any("student_t_test" in [t["name"] for t in e["statistics"]["tests"]] for e in m["experiments"])
    assert not research_map.validate_research_map(m, strict=True)["complete"]


def test_strict_validation_after_review(tmp_path):
    p = write_sample(tmp_path)
    m = review_map(research_map.build_research_map([str(p)], "demo"))
    result = research_map.validate_research_map(m, strict=True)
    assert result["complete"], result
