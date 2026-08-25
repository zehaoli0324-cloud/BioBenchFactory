from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import expansion, mining, research_map
from tests.test_research_map import SAMPLE, review_map


def test_typed_quantities_do_not_confuse_nm_or_3d():
    text = "Distances were 80 nm, 57.5 nm and 300 nm in 2D and 3D. Cells were treated with 20 nM DrugX for 8.2 s and 3 h."
    doses = research_map.extract_typed_doses(text, "SRC_01")
    times = research_map.extract_typed_timepoints(text, "SRC_01")
    assert [x["raw"] for x in doses] == ["20 nM"]
    raws = [x["raw"] for x in times]
    assert "8.2 s" in raws and "3 h" in raws
    assert "2D" not in raws and "3D" not in raws


def test_placeholder_review_cannot_pass_strict(tmp_path):
    p = tmp_path / "paper.txt"; p.write_text(SAMPLE)
    m = review_map(research_map.build_research_map([str(p)], "demo"))
    major = next(e for e in m["experiments"] if e["major_experiment"])
    major["reason_for_experiment"]["value"] = f"secondary experiment: {major['source_locations'][0] if major['source_locations'] else 'Figure'}"
    result = research_map.validate_research_map(m, strict=True)
    assert not result["complete"]
    assert any("reason_for_experiment" in x for x in result["errors"])


def test_proof_boundary_overlap_is_rejected(tmp_path):
    p = tmp_path / "paper.txt"; p.write_text(SAMPLE)
    m = review_map(research_map.build_research_map([str(p)], "demo"))
    major = next(e for e in m["experiments"] if e["major_experiment"])
    same = "Kinase K is functionally required for DrugX induced apoptosis in these cells."
    major["what_it_proves"]["value"] = same
    major["what_it_does_not_prove"]["value"] = same
    result = research_map.validate_research_map(m, strict=True)
    assert not result["complete"]
    assert any("PROOF_BOUNDARY_OVERLAP" in x for x in result["errors"])


def test_experiment_conditioned_expansion_has_full_coverage_and_valid_refs(tmp_path):
    p = tmp_path / "paper.txt"; p.write_text(SAMPLE)
    m = review_map(research_map.build_research_map([str(p)], "demo"))
    hits = [mining.asdict(h) for h in mining.scan([(p.name, p.read_text())], m)]
    checks, seeds = expansion.expand(m, hits)
    majors = [e for e in m["experiments"] if e["major_experiment"]]
    assert len(checks) == len(majors) * len(expansion.ARCHETYPES)
    assert seeds
    assert all(not expansion.validate_seed(s, m) for s in seeds)
    assert any(s["archetype_id"] == "A02" for s in seeds)
    assert any(s["archetype_id"] == "A01" for s in seeds)


def test_invalid_natural_language_pseudo_ref_is_rejected(tmp_path):
    p = tmp_path / "paper.txt"; p.write_text(SAMPLE)
    m = review_map(research_map.build_research_map([str(p)], "demo"))
    seed = {
        "source_experiment_refs": ["EXP_001 in held-out cell line"],
        "transformation": "hold_out_context",
        "failure_modes": ["F8_cross_context"],
        "scientific_replay": {"visible_experiment_refs": [], "withheld_experiment_refs": [], "scientific_decision": "x"},
        "withheld_target": {},
    }
    errs = expansion.validate_seed(seed, m)
    assert any("INVALID_EXPERIMENT_REF" in x for x in errs)


def test_validation_report_is_hash_bound(tmp_path):
    p = tmp_path / "paper.txt"; p.write_text(SAMPLE)
    m = review_map(research_map.build_research_map([str(p)], "demo"))
    mp = tmp_path / "research_map.json"; mp.write_text(json.dumps(m))
    report = research_map.validation_report(mp, strict=True)
    assert report["status"] == "PASS"
    assert report["research_map_sha256"] == research_map.sha256_bytes(mp.read_bytes())
