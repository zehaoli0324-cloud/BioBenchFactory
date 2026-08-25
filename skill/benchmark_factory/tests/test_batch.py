from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import batch
from tests.test_research_map import SAMPLE


def test_batch_isolates_and_records_papers(tmp_path):
    p1 = tmp_path / "p1.txt"; p1.write_text(SAMPLE)
    p2 = tmp_path / "p2.txt"; p2.write_text("A descriptive paper with Figure 1 and microscopy.")
    mf = tmp_path / "corpus.json"
    mf.write_text(json.dumps({"papers": [
        {"paper_id": "P1", "texts": [str(p1)]},
        {"paper_id": "P2", "texts": [str(p2)]}
    ]}))
    out = tmp_path / "run"
    result = batch.dissect_batch(mf, out)
    assert result["papers_total"] == 2
    assert result["drafts_created"] == 2
    assert (out / "corpus_manifest.json").exists()
    assert (out / "papers" / "P1" / "research_map" / "research_map.json").exists()
