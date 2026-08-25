#!/usr/bin/env python3
"""Minimal batch orchestrator for Paper Research Map compilation.

Manifest format:
{
  "papers": [
    {"paper_id": "P001", "texts": ["/path/paper.txt", "/path/supp.txt"]},
    ...
  ]
}

The batch layer isolates failures and creates one directory per paper. It does not
pretend semantic review can be automated: draft maps remain blocked from P2 until
strict validation passes.
"""
from __future__ import annotations
import argparse
import json
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts import research_map, stage0  # noqa: E402


def load_manifest(path: Path) -> list[dict]:
    obj = json.loads(path.read_text(encoding="utf-8"))
    papers = obj.get("papers")
    if not isinstance(papers, list):
        raise ValueError("Manifest must contain a top-level `papers` array")
    for p in papers:
        if not p.get("paper_id") or not p.get("texts"):
            raise ValueError("Each paper needs paper_id and texts")
    return papers


def dissect_batch(manifest: Path, outdir: Path) -> dict:
    papers = load_manifest(manifest)
    outdir.mkdir(parents=True, exist_ok=True)
    results = []
    for p in papers:
        pid = str(p["paper_id"])
        pdir = outdir / "papers" / pid / "research_map"
        try:
            rm = research_map.build_research_map([str(x) for x in p["texts"]], pid)
            research_map.write_outputs(pdir, rm)
            results.append({
                "paper_id": pid,
                "status": "DRAFT_REVIEW_REQUIRED",
                "research_map": str(pdir / "research_map.json"),
                "experiments": len(rm.get("experiments", [])),
                "data_assets": len(rm.get("data_assets", [])),
                "review_items": len(research_map.build_review_queue(rm)),
                "error": "",
            })
        except Exception as e:  # isolate paper-level failures
            results.append({
                "paper_id": pid,
                "status": "FAILED_DISSECTION",
                "research_map": "",
                "experiments": 0,
                "data_assets": 0,
                "review_items": 0,
                "error": f"{type(e).__name__}: {e}",
            })
    summary = {
        "papers_total": len(papers),
        "drafts_created": sum(r["status"] == "DRAFT_REVIEW_REQUIRED" for r in results),
        "failed": sum(r["status"].startswith("FAILED") for r in results),
        "results": results,
    }
    (outdir / "corpus_manifest.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


def validate_batch(root: Path) -> dict:
    manifest_path = root / "corpus_manifest.json"
    summary = json.loads(manifest_path.read_text(encoding="utf-8"))
    rows = []
    for r in summary.get("results", []):
        mp = r.get("research_map")
        if not mp or not Path(mp).exists():
            rows.append({"paper_id": r["paper_id"], "strict_valid": False, "errors": ["NO_RESEARCH_MAP"]})
            continue
        report = research_map.validation_report(Path(mp), strict=True)
        report_dir = Path(mp).parent / "validation_reports"
        report_dir.mkdir(parents=True, exist_ok=True)
        report_path = report_dir / f"validation_{report['research_map_sha256'][:12]}.json"
        if not report_path.exists():
            report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        rows.append({
            "paper_id": r["paper_id"],
            "strict_valid": report["status"] == "PASS",
            "research_map_sha256": report["research_map_sha256"],
            "validation_report": str(report_path),
            "errors": report["errors"],
            "warnings": report["warnings"],
        })
    out = {"papers_total": len(rows), "strict_valid": sum(x["strict_valid"] for x in rows), "results": rows}
    (root / "corpus_validation.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    return out


def mine_batch(root: Path, source_manifest: Path) -> dict:
    papers = {str(x["paper_id"]): x for x in load_manifest(source_manifest)}
    c = json.loads((root / "corpus_manifest.json").read_text(encoding="utf-8"))
    rows = []
    for r in c.get("results", []):
        pid = r["paper_id"]
        mp = r.get("research_map")
        if not mp or pid not in papers:
            rows.append({"paper_id": pid, "status": "SKIPPED_NO_MAP"})
            continue
        out = root / "papers" / pid / "opportunity_scan"
        try:
            m = stage0.run_mining(Path(mp), [str(x) for x in papers[pid]["texts"]], out)
            rows.append({
                "paper_id": pid,
                "status": "MINED",
                "global_pattern_seeds": m["global_pattern_seeds"],
                "experiment_conditioned_seeds": m["experiment_conditioned_seeds"],
                "candidate_seeds_total": m["candidate_seeds_total"],
            })
        except Exception as e:
            rows.append({"paper_id": pid, "status": "BLOCKED_OR_FAILED", "error": f"{type(e).__name__}: {e}"})
    out = {"papers_total": len(rows), "mined": sum(x["status"] == "MINED" for x in rows), "results": rows}
    (root / "corpus_mining.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Batch Paper Research Map runner")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dissect")
    d.add_argument("--manifest", required=True)
    d.add_argument("--out", required=True)
    v = sub.add_parser("validate")
    v.add_argument("--root", required=True)
    m = sub.add_parser("mine")
    m.add_argument("--root", required=True)
    m.add_argument("--manifest", required=True)
    args = ap.parse_args()

    if args.cmd == "dissect":
        result = dissect_batch(Path(args.manifest), Path(args.out))
    elif args.cmd == "validate":
        result = validate_batch(Path(args.root))
    else:
        result = mine_batch(Path(args.root), Path(args.manifest))
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
