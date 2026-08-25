from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import mining


def test_all_patterns_checked():
    text = """
    Cells were treated with 0.1 nM, 1 nM, 10 nM and 100 nM drug for 1 h, 6 h and 24 h.
    CRISPR knockout of GENE1 reduced the phenotype, while re-expression rescued it.
    Experiments used biological replicates and positive control and negative control conditions.
    An independent validation cohort was subsequently tested.
    """
    hits = mining.scan([("paper.txt", text)], None)
    assert len(hits) == 16
    assert all(h.checked for h in hits)
    assert next(h for h in hits if h.pattern_id == "P01").hit
    assert next(h for h in hits if h.pattern_id == "P02").hit
    assert next(h for h in hits if h.pattern_id == "P05").hit
    assert next(h for h in hits if h.pattern_id == "P16").hit


def test_zero_hit_still_complete():
    hits = mining.scan([("paper.txt", "A short descriptive note without experiments.")], None)
    assert len(hits) == 16
    assert all(h.checked for h in hits)
