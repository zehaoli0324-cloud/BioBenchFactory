#!/usr/bin/env python3
"""Stage-0 gatekeeper: Research Map first, opportunity mining second.

Default behavior is strict: P2 mining is refused until the Research Map passes the
scientific-dissection completeness contract.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import expansion, mining, research_map  # noqa: E402


def run_mining(map_path: Path, text_paths: list[str], outdir: Path) -> dict:
    rm = json.loads(map_path.read_text(encoding="utf-8"))
    validation = research_map.validate_research_map(rm, strict=True)
    if not validation["complete"]:
        raise RuntimeError(
            "Research Map is not strict-valid. Opportunity mining is blocked. "
            + "Errors: " + "; ".join(validation["errors"][:20])
        )

    texts = [(Path(p).name, Path(p).read_text(encoding="utf-8", errors="replace")) for p in text_paths]
    # Persist a fresh validation report for this exact Research Map. Stage 0 never
    # trusts the embedded draft completeness state.
    outdir.mkdir(parents=True, exist_ok=True)
    vreport = research_map.validation_report(map_path, strict=True)
    vpath = outdir / "validation_report.json"
    vpath.write_text(json.dumps(vreport, indent=2, ensure_ascii=False), encoding="utf-8")

    hits = mining.scan(texts, rm)
    if len(hits) != len(mining.PATTERNS) or not all(h.checked for h in hits):
        raise RuntimeError("P2 coverage invariant violated")
    pattern_seeds = mining.candidate_seeds(hits)
    mining.write_outputs(outdir / "global_scan", hits, pattern_seeds, [s for s, _ in texts])

    hit_dicts = [mining.asdict(h) for h in hits]
    exp_checks, exp_seeds = expansion.expand(rm, hit_dicts)
    exp_ledger = expansion.write_outputs(outdir / "experiment_expansion", rm, exp_checks, exp_seeds)
    if not exp_ledger["coverage_complete"]:
        raise RuntimeError("Experiment-conditioned expansion coverage invariant violated")
    if exp_ledger["invalid_candidate_seeds"]:
        raise RuntimeError("Experiment-conditioned expansion produced invalid provenance references")

    all_seeds = []
    for seed in pattern_seeds:
        x = dict(seed)
        x.setdefault("seed_type", "GLOBAL_PATTERN")
        all_seeds.append(x)
    all_seeds.extend(exp_seeds)
    (outdir / "all_candidate_seeds.json").write_text(
        json.dumps(all_seeds, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    priority_exp_seeds = expansion.select_priority_seeds(exp_seeds)
    priority_all = [dict(x, seed_type=x.get("seed_type", "GLOBAL_PATTERN")) for x in pattern_seeds] + priority_exp_seeds
    (outdir / "priority_candidate_seeds.json").write_text(
        json.dumps(priority_all, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # P4-hardening: Mining Cube——自动产出 opportunity matrix + exhaustion ledger
    from scripts import opportunity_matrix as om
    m_cells = om.build_opportunity_cells(rm)
    m_surfaces = om.collect_m_surfaces(rm)
    m_accounting = {
        "generated": len(exp_seeds) + len(pattern_seeds),
        "promoted": 0, "rejected": 0, "diagnostic": 0,
    }
    m_ledger = om.ledger_from_cells(m_cells, m_surfaces, m_accounting)
    m_ledger["accounting_note"] = "promoted/rejected 由语义 review 阶段填充；初始全为 NOT_CHECKED"
    (outdir / "mining_ledger.json").write_text(
        json.dumps(m_ledger, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (outdir / "opportunity_cells.json").write_text(
        json.dumps([c.to_dict() for c in m_cells], indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # V5: 双 track materialization——seed → truth-bound candidate（single-command 闭环）
    from scripts import candidate_materializer as cm
    from scripts import ds_mining as dsm
    from scripts import ds_candidate_materializer as dcm
    # research track
    mat_results = [cm.materialize_seed(s, rm) for s in exp_seeds]
    ready_candidates = [r.candidate for r in mat_results if r.status == "READY_FOR_GATE" and r.candidate]
    (outdir / "materialization_report.json").write_text(
        json.dumps([{"seed_id": s.get("candidate_seed_id", "?"), "archetype": s.get("archetype_id"),
                     "status": r.status, "blockers": r.blockers[:3]}
                    for s, r in zip(exp_seeds, mat_results)], indent=2, ensure_ascii=False), encoding="utf-8"
    )
    # data-science track
    ds_seeds = dsm.scan_analysis_graph(rm)
    ds_materialized = [dcm.materialize_ds_seed(s, rm) for s in ds_seeds]
    (outdir / "ds_seeds.json").write_text(json.dumps(ds_seeds, indent=2, ensure_ascii=False), encoding="utf-8")
    (outdir / "ds_materialized.json").write_text(json.dumps(ds_materialized, indent=2, ensure_ascii=False), encoding="utf-8")
    n_ds_ready = sum(1 for c in ds_materialized if c.get("materialization_status") == "MATERIALIZED")

    manifest = {
        "research_map": str(map_path),
        "research_map_sha256": vreport["research_map_sha256"],
        "validation_report": str(vpath),
        "validation_status": vreport["status"],
        "research_map_strict_valid": True,
        "registered_patterns": len(mining.PATTERNS),
        "checked_patterns": len(hits),
        "pattern_coverage": 1.0,
        "global_pattern_seeds": len(pattern_seeds),
        "registered_expansion_archetypes": exp_ledger["registered_archetypes"],
        "expansion_checks": exp_ledger["completed_checks"],
        "expansion_coverage": 1.0 if exp_ledger["coverage_complete"] else 0.0,
        "experiment_conditioned_seeds": len(exp_seeds),
        "experiment_conditioned_priority_seeds": len(priority_exp_seeds),
        "candidate_seeds_total": len(all_seeds),
        "priority_candidate_seeds_total": len(priority_all),
        "status": "STAGE0_ENUMERATION_COMPLETE_REQUIRES_SEMANTIC_REVIEW",
    }
    (outdir / "stage0_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser(description="Strict Stage-0 orchestrator")
    sub = ap.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("dissect", help="Create a draft Research Map")
    d.add_argument("--text", nargs="+", required=True)
    d.add_argument("--paper-id", default="")
    d.add_argument("--out", required=True)

    m = sub.add_parser("mine", help="Run global P2 + experiment-conditioned expansion after strict Research Map validation")
    m.add_argument("--map", required=True)
    m.add_argument("--text", nargs="+", required=True)
    m.add_argument("--out", required=True)

    e = sub.add_parser("expand", help="Run experiment-conditioned expansion on a strict-valid Research Map")
    e.add_argument("--map", required=True)
    e.add_argument("--pattern-hits", default="")
    e.add_argument("--out", required=True)

    args = ap.parse_args()
    if args.cmd == "dissect":
        rm = research_map.build_research_map(args.text, args.paper_id)
        research_map.write_outputs(Path(args.out), rm)
        print(f"Draft Research Map written to {args.out}. Resolve review_queue.json before mining.")
        return 0

    if args.cmd == "expand":
        rm = json.loads(Path(args.map).read_text(encoding="utf-8"))
        validation = research_map.validate_research_map(rm, strict=True)
        if not validation["complete"]:
            print("BLOCKED: Research Map is not strict-valid", file=sys.stderr)
            return 2
        hits = json.loads(Path(args.pattern_hits).read_text(encoding="utf-8")) if args.pattern_hits else []
        checks, seeds = expansion.expand(rm, hits)
        ledger = expansion.write_outputs(Path(args.out), rm, checks, seeds)
        print(json.dumps(ledger, indent=2))
        return 0 if ledger["coverage_complete"] and not ledger["invalid_candidate_seeds"] else 3

    try:
        manifest = run_mining(Path(args.map), args.text, Path(args.out))
    except RuntimeError as e:
        print(f"BLOCKED: {e}", file=sys.stderr)
        return 2
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
