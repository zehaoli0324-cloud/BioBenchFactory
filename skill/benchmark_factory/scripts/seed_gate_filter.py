#!/usr/bin/env python3
"""Seed Hard-Gate Filter — 对所有 seeds 自动过 G1-G4，堵住"手工挑 8 个"的筛选缺口。

修复：546 seeds → 8 cards（1.5% 转化率，98.5% 无评估记录）——种子应被 gate 拒绝或通过，
而不是被忽略。本脚本让每个 seed 有状态（PASS/REJECT + 原因），gate-pass 进 semantic review。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

REQUIRED_REPLAY_FIELDS = ("replay_point", "visible_evidence", "withheld_evidence")
REQUIRED_TRUTH_FIELDS = ("type", "source_experiment_ref")


def gate_seed(seed: Dict[str, Any]) -> Dict[str, Any]:
    """对单个 seed 自动判 G1-G4（结构性 gate，不判科学性——那是 judge 的事）。"""
    g = {}
    # G1 real_workflow：能回指真实实验/证据
    refs = seed.get("source_experiment_refs") or []
    evidence = seed.get("evidence") or []
    g["G1_real_workflow"] = bool(refs or evidence)
    # G2 observable：有 replay 结构（可见 vs 隐藏明确划分）——字段名以 P4 expansion 实际输出为准
    replay = seed.get("scientific_replay") or {}
    visible = replay.get("visible_experiment_refs") or replay.get("visible_evidence") or []
    withheld = (replay.get("withheld_experiment_refs") or replay.get("withheld_evidence")
                or seed.get("withheld_target") or replay.get("withheld_target"))
    g["G2_observable"] = bool(visible) and bool(withheld)
    # G3 verifiable：truth 来源存在
    truth = seed.get("truth_source_prior") or {}
    wt = seed.get("withheld_target") or {}
    g["G3_verifiable"] = bool(truth.get("type") or truth.get("source_experiment_ref")
                              or wt.get("type") or truth.get("strength"))
    # G4 solvable：存在 oracle 线索（transformation 有明确输出或 semantic review 问题可执行）
    g["G4_solvable"] = bool(seed.get("semantic_review_questions") or seed.get("transformation"))

    failed = [k for k, v in g.items() if not v]
    return {"candidate_seed_id": seed.get("candidate_seed_id", "?"),
            "seed_type": seed.get("seed_type", "?"),
            "archetype": seed.get("archetype_id") or seed.get("pattern_name", "?"),
            "transformation": seed.get("transformation", "?"),
            "gates": g,
            "decision": "PASS" if not failed else "REJECT",
            "failed_gates": failed}


def filter_seeds(seeds: List[Dict[str, Any]]) -> Dict[str, Any]:
    passed, rejected = [], []
    for s in seeds:
        r = gate_seed(s)
        (passed if r["decision"] == "PASS" else rejected).append(r)
    return {"total": len(seeds), "passed": passed, "rejected": rejected,
            "n_passed": len(passed), "n_rejected": len(rejected),
            "pass_rate": len(passed) / len(seeds) if seeds else 0.0}


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Seed Hard-Gate Filter")
    ap.add_argument("--seeds", required=True, help="candidate seeds JSON path")
    ap.add_argument("--out", default="", help="output path")
    args = ap.parse_args()
    seeds = json.loads(Path(args.seeds).read_text(encoding="utf-8"))
    res = filter_seeds(seeds)
    out = Path(args.out) if args.out else Path(args.seeds).with_name("seed_gate_filter.json")
    out.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"total={res['total']} passed={res['n_passed']} rejected={res['n_rejected']} pass_rate={res['pass_rate']:.2f}")
    # 打印拒绝原因分布
    from collections import Counter
    c = Counter()
    for r in res["rejected"]:
        c[tuple(r["failed_gates"])] += 1
    for k, v in c.most_common():
        print(f"  reject 原因 {k}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
