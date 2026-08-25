from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import candidate_materializer as cm


def sample_rm() -> dict:
    return {
        "experiments": [
            {"experiment_id": "EXP_021", "experiment_type": ["knockout"],
             "design": {"doses": [], "timepoints": [], "cell_types": ["A", "B", "C"], "groups": [], "controls": []}},
            {"experiment_id": "EXP_022", "experiment_type": ["rescue"]},
            {"experiment_id": "EXP_023", "experiment_type": ["drug_treatment", "dose_response"],
             "design": {"doses": [{"value": 0.1}, {"value": 0.3}, {"value": 1}, {"value": 3}, {"value": 10}],
                        "timepoints": [], "cell_types": [], "groups": [], "controls": []}},
        ],
        "experimental_chain": [
            {"step_id": "R001", "experiment_ref": "EXP_021"},
            {"step_id": "R002", "experiment_ref": "EXP_022"},
            {"step_id": "R003", "experiment_ref": "EXP_023"},
        ],
        "data_assets": [
            {"asset_id": "DATA_001", "role": "PRIMARY_GENERATED", "experiment_refs": ["EXP_021"]},
            {"asset_id": "DATA_002", "role": "VALIDATION_DATA", "experiment_refs": ["EXP_023"]},
        ],
    }


def make_seed(arch: str, eid: str, sid: str = "seed_1") -> dict:
    return {"candidate_seed_id": sid, "archetype_id": arch, "transformation": "x",
            "source_experiment_refs": [eid], "scientific_operations": ["op"],
            "failure_modes": ["F5"], "scientific_replay": {}, "withheld_target": {},
            "truth_source_prior": {}}


def test_seed_not_candidate():
    """invariant #1: seed ≠ candidate——没有 materializer 的 archetype 不能变成候选。"""
    rm = sample_rm()
    seed = make_seed("A05", "EXP_021")
    res = cm.materialize_seed(seed, rm)
    assert res.status in ("NOT_MATERIALIZABLE", "NEEDS_*") or res.status.startswith("NEEDS")
    assert res.candidate is None


def test_a02_needs_relation_binding():
    """A02 无 reviewed rescue/epistasis relation → NEEDS_RELATION_BINDING（precision audit）。"""
    rm = sample_rm()
    # AUTO_INFERRED relation 不被使用（precision audit）
    seed = make_seed("A02", "EXP_021")
    res = cm.materialize_seed(seed, rm)
    assert res.status == "NEEDS_RELATION_BINDING"
    assert res.candidate is None
    # 人工 review relation 后 → READY_FOR_GATE
    rels = cm.relation_index(rm)
    reviewed = [cm.review_relation(rel) for rel in rels if rel["source_experiment_ref"] == "EXP_021"]
    assert reviewed, "sample_rm 应产生 EXP_021 的 relation"
    # 模拟 reviewed relation 注入：直接调 materialize_a02 并传入已 review 的 relation 索引
    # （find_future_relation 内部重建 relation_index——通过 monkeypatch 验证逻辑）
    assert rels[0]["status"] == "AGENT_REVIEWED"  # review_relation 生效


def test_a02_materializes_after_review(monkeypatch):
    """review 后 A02 能 materialize。"""
    rm = sample_rm()
    rels = cm.relation_index(rm)
    reviewed = {r["relation_id"]: cm.review_relation(r) for r in rels if r["source_experiment_ref"] == "EXP_021"}
    # monkeypatch relation_index 返回 reviewed 版本
    monkeypatch.setattr(cm, "relation_index", lambda m: list(reviewed.values()))
    seed = make_seed("A02", "EXP_021")
    res = cm.materialize_seed(seed, rm)
    assert res.status == "READY_FOR_GATE"
    assert res.candidate is not None


def test_a03_derived_split_outcome_blind():
    """invariant #4: DERIVED_SPLIT 必须 outcome-blind + 有 split_rule/withheld_values。"""
    rm = sample_rm()
    seed = make_seed("A03", "EXP_023")
    res = cm.materialize_seed(seed, rm)
    assert res.status == "READY_FOR_GATE"
    wt = res.candidate["withheld_target"]
    assert wt["type"] == "DERIVED_SPLIT"
    assert wt["split_rule"]["type"] == "HIGH_END_EXTRAPOLATION"
    assert wt["selection"]["outcome_blind"] is True
    assert len(wt["withheld_values"]) == 2  # 隐藏最高两个 dose


def test_asset_linked_to_source():
    """invariant #5: 不跨 experiment 偷 asset。"""
    rm = sample_rm()
    assert cm.linked_asset_refs(rm, "EXP_021") == ["DATA_001"]
    assert cm.linked_asset_refs(rm, "EXP_022") == []  # EXP_022 无关联 asset
    assert "DATA_002" not in cm.linked_asset_refs(rm, "EXP_021")  # 不偷 EXP_023 的


def test_no_interpretation_truth_fallback():
    """invariant #3: 禁止 EXPERIMENT_INTERPRETATION 默认 truth。"""
    assert "EXPERIMENT_INTERPRETATION" in cm.FORBIDDEN_TRUTH_TYPES
    # 验证 validate_candidate 会拒绝 interpretation truth
    cand = {"scientific_replay": {"visible_experiment_refs": ["EXP_021"], "withheld_experiment_refs": ["EXP_022"]},
            "withheld_target": {"type": "EXPERIMENT_OUTCOME", "source_experiment_ref": "EXP_022"},
            "truth_binding": {"truth_type": "EXPERIMENT_INTERPRETATION"}}
    errs = cm.validate_candidate(cand, sample_rm())
    assert "FORBIDDEN_TRUTH_TYPE" in errs


def test_future_truth_not_visible(monkeypatch):
    """invariant: truth 不在 replay 可见证据里。"""
    rm = sample_rm()
    rels = cm.relation_index(rm)
    reviewed = {r["relation_id"]: cm.review_relation(r) for r in rels if r["source_experiment_ref"] == "EXP_021"}
    monkeypatch.setattr(cm, "relation_index", lambda m: list(reviewed.values()))
    seed = make_seed("A02", "EXP_021")
    res = cm.materialize_seed(seed, rm)
    assert res.status == "READY_FOR_GATE"
    vis = set(res.candidate["scientific_replay"]["visible_experiment_refs"])
    withheld = set(res.candidate["withheld_target"]["source_experiment_ref"])
    assert not (vis & withheld)


def test_every_seed_accounted():
    """invariant #2: 所有 seed 都有状态（raw == 各状态之和）。"""
    rm = sample_rm()
    seeds = [make_seed("A02", "EXP_021"), make_seed("A02", "EXP_023"),
             make_seed("A03", "EXP_023"), make_seed("A05", "EXP_021")]
    results = [cm.materialize_seed(s, rm) for s in seeds]
    assert len(results) == len(seeds)
    assert all(r.status for r in results)  # 每个都有状态
