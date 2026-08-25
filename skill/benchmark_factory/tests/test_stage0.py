from pathlib import Path
import json
import sys
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import research_map, stage0
from tests.test_research_map import SAMPLE, review_map


def test_mining_is_blocked_until_research_map_review(tmp_path):
    paper = tmp_path / "paper.txt"
    paper.write_text(SAMPLE)
    m = research_map.build_research_map([str(paper)], "demo")
    mp = tmp_path / "research_map.json"
    mp.write_text(json.dumps(m))
    with pytest.raises(RuntimeError):
        stage0.run_mining(mp, [str(paper)], tmp_path / "scan")


def test_mining_runs_after_strict_validation(tmp_path):
    paper = tmp_path / "paper.txt"
    paper.write_text(SAMPLE)
    m = review_map(research_map.build_research_map([str(paper)], "demo"))
    mp = tmp_path / "research_map.json"
    mp.write_text(json.dumps(m))
    manifest = stage0.run_mining(mp, [str(paper)], tmp_path / "scan")
    assert manifest["research_map_strict_valid"] is True
    assert manifest["checked_patterns"] == manifest["registered_patterns"] == 16
    assert manifest["expansion_coverage"] == 1.0
    assert manifest["experiment_conditioned_seeds"] > 0
    assert (tmp_path / "scan" / "global_scan" / "candidate_seeds.json").exists()
    assert (tmp_path / "scan" / "experiment_expansion" / "experiment_candidate_seeds.json").exists()
    assert (tmp_path / "scan" / "all_candidate_seeds.json").exists()
    assert (tmp_path / "scan" / "validation_report.json").exists()
