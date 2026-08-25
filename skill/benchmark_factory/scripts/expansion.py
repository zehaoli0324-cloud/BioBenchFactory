#!/usr/bin/env python3
"""Experiment-conditioned benchmark expansion for Biological AI4S Stage 0.

This is the second recall layer after the global asymmetry scanner.

Global P01-P16 scanning asks: *what reusable scientific structures exist in the paper?*
This module asks, for every reviewed major experiment: *given this exact experiment,
its position in the scientific trajectory, its data modality, analysis pipeline, and
later evidence, which benchmark transformations are worth considering?*

The engine is intentionally recall-first. Eligibility produces auditable seeds, not
approved benchmarks. Every seed still requires semantic review, hard gates, scoring,
observability tests, and naive probes.

Key invariants
--------------
- every major experiment is checked against every registered expansion archetype;
- every experiment/data reference is a real ID from the Research Map;
- visible and withheld experiment refs may not overlap;
- no natural-language pseudo IDs such as "EXP_001 in held-out cell line" are allowed;
- expansion completeness is about enumeration, not scientific validity.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable


@dataclass(frozen=True)
class Archetype:
    archetype_id: str
    name: str
    scientific_operations: tuple[str, ...]
    failure_modes: tuple[str, ...]
    transformations: tuple[str, ...]
    checker: str


@dataclass
class ExpansionCheck:
    experiment_ref: str
    archetype_id: str
    archetype_name: str
    checked: bool
    eligible: bool
    score: float
    reasons: list[str] = field(default_factory=list)


ARCHETYPES: tuple[Archetype, ...] = (
    Archetype(
        "A01", "trajectory_replay_next_experiment",
        ("experimental_design", "prediction", "evidence_synthesis"),
        ("F7_uncertainty", "F9_experimental_design"),
        ("choose_next_experiment", "predict_next_experiment_outcome", "abstain_if_next_step_not_identifiable"),
        "trajectory_next",
    ),
    Archetype(
        "A02", "perturbation_mechanism",
        ("mechanism", "causal_discrimination", "evidence_synthesis"),
        ("F5_correlation_to_mechanism", "F6_falsification"),
        ("hide_perturbation_outcome", "choose_mechanism", "identify_falsifying_result", "calibrate_mechanistic_claim"),
        "perturbation_mechanism",
    ),
    Archetype(
        "A03", "sparse_series_identifiability",
        ("prediction", "reconstruction", "identifiability", "experimental_design"),
        ("F3_sparse_evidence", "F4_model_criticism", "F7_uncertainty", "F9_experimental_design"),
        ("hide_series_region", "reconstruct_hidden_measurement", "judge_identifiability", "choose_next_measurement"),
        "series",
    ),
    Archetype(
        "A04", "cross_context_transfer",
        ("generalization", "transfer", "external_validation"),
        ("F2_shortcut_confound", "F8_cross_context"),
        ("hold_out_context", "predict_context_transfer", "diagnose_context_failure", "audit_context_shortcut"),
        "cross_context",
    ),
    Archetype(
        "A05", "representation_and_pipeline",
        ("representation", "signal_extraction", "reproduction"),
        ("F1_signal_extraction", "F10_long_horizon"),
        ("choose_representation", "recover_analysis_step", "reproduce_processed_quantity", "diagnose_pipeline_failure"),
        "representation",
    ),
    Archetype(
        "A06", "qc_and_confound",
        ("measurement_qc", "artifact_detection", "robustness"),
        ("F1_signal_extraction", "F2_shortcut_confound"),
        ("judge_measurement_validity", "detect_artifact", "audit_pseudoreplication", "audit_batch_shortcut"),
        "qc",
    ),
    Archetype(
        "A07", "orthogonal_evidence",
        ("evidence_synthesis", "mechanism", "robustness"),
        ("F5_correlation_to_mechanism", "F6_falsification"),
        ("hide_orthogonal_confirmation", "resolve_assay_discordance", "update_mechanism_after_validation"),
        "orthogonal",
    ),
    Archetype(
        "A08", "negative_evidence_falsification",
        ("falsification", "model_criticism", "claim_calibration"),
        ("F4_model_criticism", "F6_falsification", "F7_uncertainty"),
        ("hide_null_or_boundary_evidence", "choose_surviving_hypothesis", "downgrade_claim", "identify_missing_falsifier"),
        "negative_evidence",
    ),
    Archetype(
        "A09", "model_sufficiency",
        ("model_criticism", "identifiability", "uncertainty"),
        ("F4_model_criticism", "F7_uncertainty"),
        ("compare_reasonable_models", "hide_discriminating_region", "judge_model_sufficiency", "abstain_under_model_disagreement"),
        "model_sufficiency",
    ),
    Archetype(
        "A10", "claim_boundary",
        ("evidence_synthesis", "claim_calibration"),
        ("F6_falsification", "F7_uncertainty"),
        ("judge_supported_claim", "separate_proves_from_not_proves", "calibrate_claim_strength"),
        "claim_boundary",
    ),
    Archetype(
        "A11", "raw_to_result_reproduction",
        ("reproduction", "signal_extraction", "troubleshooting"),
        ("F1_signal_extraction", "F10_long_horizon"),
        ("reproduce_from_raw_asset", "hide_intermediate_artifact", "diagnose_processing_error"),
        "reproduction",
    ),
    Archetype(
        "A12", "external_validity",
        ("external_validation", "generalization", "uncertainty"),
        ("F7_uncertainty", "F8_cross_context"),
        ("hide_validation_outcome", "predict_external_validation", "test_uncertainty_against_external_error"),
        "external_validity",
    ),
)

PATTERN_TO_ARCHETYPE = {
    "P03": {"A04"}, "P04": {"A04"}, "P07": {"A06"}, "P08": {"A06"},
    "P09": {"A09"}, "P10": {"A07"}, "P11": {"A08"}, "P16": {"A12"},
}

PERTURB_TYPES = {"knockout", "knockdown", "overexpression", "mutation", "drug_treatment", "rescue", "inhibitor", "activator", "environmental_perturbation"}
HIGH_DIM_MODALITIES = {"bulk_rna_seq", "single_cell_rna_seq", "perturb_seq", "atac_seq", "chip_seq", "proteomics", "microscopy", "live_cell_imaging", "structure"}
MODEL_OPS = {"dose_response_fitting", "regression", "classification", "trajectory_inference", "clustering", "dimensionality_reduction"}
PRIMARY_ASSET_ROLES = {"PRIMARY_GENERATED", "PRIMARY_SOURCE_DATA"}
VALIDATION_ASSET_ROLES = {"VALIDATION_DATA"}


def semantic_value(field: Any) -> str:
    if isinstance(field, dict):
        return str(field.get("value", "")).strip()
    return str(field or "").strip()


def experiment_blob(exp: dict[str, Any]) -> str:
    # Use reviewed local semantics/typing rather than the wide auto-extracted context
    # window. Figure-centered extraction windows can contain neighboring experiments
    # and should not drive targeted expansion after semantic review.
    parts = []
    for key in ("scientific_purpose", "reason_for_experiment", "previous_uncertainty", "hypothesis", "result", "authors_interpretation", "what_it_proves", "what_it_does_not_prove", "next_question_created"):
        parts.append(semantic_value(exp.get(key)))
    if exp.get("experiment_type_status") in {"AGENT_REVIEWED", "VERIFIED"}:
        parts.extend(exp.get("experiment_type", []))
    if exp.get("measurement", {}).get("status") in {"AGENT_REVIEWED", "VERIFIED"}:
        parts.extend(exp.get("measurement", {}).get("modalities", []))
        parts.extend(exp.get("measurement", {}).get("variables", []))
    return " ".join(parts).lower()


def exp_by_id(rm: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {e.get("experiment_id"): e for e in rm.get("experiments", []) if e.get("experiment_id")}


def active_patterns(pattern_hits: list[dict[str, Any]] | None) -> set[str]:
    return {h.get("pattern_id") for h in (pattern_hits or []) if h.get("hit")}


def chain_index(rm: dict[str, Any]) -> dict[str, tuple[int, dict[str, Any]]]:
    out = {}
    for i, step in enumerate(rm.get("experimental_chain", [])):
        ref = step.get("experiment_ref")
        if ref:
            out[ref] = (i, step)
    return out


def next_experiment_ref(rm: dict[str, Any], eid: str) -> str:
    chain = rm.get("experimental_chain", [])
    idx = chain_index(rm)
    if eid not in idx:
        return ""
    i, _ = idx[eid]
    for step in chain[i + 1:]:
        ref = step.get("experiment_ref", "")
        if ref and ref != eid:
            return ref
    return ""


def experiment_asset_refs(rm: dict[str, Any], exp: dict[str, Any]) -> list[str]:
    valid = {a.get("asset_id") for a in rm.get("data_assets", [])}
    return [x for x in exp.get("data_asset_refs", []) if x in valid]


def _score(flag: bool, base: float, *bonuses: bool) -> float:
    if not flag:
        return 0.0
    return min(1.0, round(base + 0.1 * sum(bool(x) for x in bonuses), 3))


def check_trajectory_next(rm, exp, pats):
    nxt = next_experiment_ref(rm, exp["experiment_id"])
    reasons = [f"next reviewed experiment: {nxt}"] if nxt else ["no later experiment in reviewed chain"]
    return bool(nxt), _score(bool(nxt), 0.65, semantic_value(exp.get("next_question_created")) != ""), reasons


def check_perturbation_mechanism(rm, exp, pats):
    types = set(exp.get("experiment_type", [])) | set(exp.get("design", {}).get("perturbations", []))
    hit = bool(types & PERTURB_TYPES)
    strong = bool(types & {"knockout", "knockdown", "rescue", "inhibitor", "mutation"})
    return hit, _score(hit, 0.55, strong, "P05" in pats, "P10" in pats), [f"perturbation types: {sorted(types & PERTURB_TYPES)}"]


def check_series(rm, exp, pats):
    d = exp.get("design", {})
    doses, times = d.get("doses", []), d.get("timepoints", [])
    types = set(exp.get("experiment_type", []))
    hit = len(doses) >= 2 or len(times) >= 2 or bool(types & {"dose_response", "time_course"})
    return hit, _score(hit, 0.55, len(doses) >= 3 or len(times) >= 3, "P01" in pats or "P02" in pats), [f"typed doses={len(doses)}, timepoints={len(times)}"]


def check_cross_context(rm, exp, pats):
    blob = experiment_blob(exp)
    local = bool(re.search(r"\b(cell line|cell type|donor|cohort|patient|subject|tissue|species|context)\b", blob))
    global_signal = bool(pats & {"P03", "P04", "P16"})
    hit = local and global_signal
    return hit, _score(hit, 0.55, "P16" in pats, bool(pats & {"P03", "P04"})), [f"local context signal={local}", f"global context patterns: {sorted(pats & {'P03','P04','P16'})}"]


def check_representation(rm, exp, pats):
    mods = set(exp.get("measurement", {}).get("modalities", []))
    ops = set(exp.get("analysis_methods", [])) | {p.get("operation") for p in rm.get("analysis_pipelines", [])}
    hit = bool(mods & HIGH_DIM_MODALITIES) and bool(ops)
    return hit, _score(hit, 0.55, len(ops) >= 2, bool(experiment_asset_refs(rm, exp))), [f"modalities={sorted(mods)}", f"analysis ops={sorted(x for x in ops if x)}"]


def check_qc(rm, exp, pats):
    controls = exp.get("design", {}).get("controls", [])
    stats = exp.get("statistics", {})
    unit_hints = stats.get("unit_of_analysis", [])
    blob = experiment_blob(exp)
    local_batch = bool(re.search(r"\b(batch|plate|replicate|control|technical replicate|biological replicate)\b", blob))
    hit = bool(controls) or bool(unit_hints) or (local_batch and bool(pats & {"P07", "P08"}))
    return hit, _score(hit, 0.45, bool(controls), local_batch, "P08" in pats), [f"controls={len(controls)}", f"unit hints={unit_hints}", f"local batch/QC signal={local_batch}"]


def check_orthogonal(rm, exp, pats):
    mods = set(exp.get("measurement", {}).get("modalities", []))
    nxt = next_experiment_ref(rm, exp["experiment_id"])
    nxt_mods = set(exp_by_id(rm).get(nxt, {}).get("measurement", {}).get("modalities", [])) if nxt else set()
    different_next_assay = bool(mods and nxt_mods and mods != nxt_mods)
    local = "orthogonal" in experiment_blob(exp) or "independent assay" in experiment_blob(exp)
    hit = len(mods) >= 2 or different_next_assay or (local and "P10" in pats)
    return hit, _score(hit, 0.55, len(mods) >= 2, different_next_assay, "P10" in pats), [f"modalities={sorted(mods)}", f"next_modalities={sorted(nxt_mods)}", f"different_next_assay={different_next_assay}"]


def check_negative_evidence(rm, exp, pats):
    boundary = semantic_value(exp.get("what_it_does_not_prove"))
    result = semantic_value(exp.get("result")).lower()
    nullish = any(x in result for x in ("no significant", "did not", "failed", "no detectable", "not sufficient", "not necessary"))
    hit = bool(boundary) or nullish or "P11" in pats
    return hit, _score(hit, 0.5, bool(boundary), nullish, "P11" in pats), [f"proof boundary present={bool(boundary)}", f"null-like result={nullish}"]


def check_model_sufficiency(rm, exp, pats):
    ops = set(exp.get("analysis_methods", [])) | {p.get("operation") for p in rm.get("analysis_pipelines", [])}
    series = bool(exp.get("design", {}).get("doses") or exp.get("design", {}).get("timepoints"))
    hit = "P09" in pats or bool(ops & MODEL_OPS) or series
    return hit, _score(hit, 0.45, "P09" in pats, bool(ops & MODEL_OPS), series), [f"model-like operations={sorted(ops & MODEL_OPS)}", f"series={series}"]


def check_claim_boundary(rm, exp, pats):
    p = semantic_value(exp.get("what_it_proves"))
    n = semantic_value(exp.get("what_it_does_not_prove"))
    hit = bool(p and n)
    return hit, _score(hit, 0.65, semantic_value(exp.get("authors_interpretation")) != ""), [f"proves={bool(p)}", f"does_not_prove={bool(n)}"]


def check_reproduction(rm, exp, pats):
    assets = experiment_asset_refs(rm, exp)
    roles = {a.get("asset_id"): a.get("role") for a in rm.get("data_assets", [])}
    primary = [a for a in assets if roles.get(a) in PRIMARY_ASSET_ROLES]
    ops = set(exp.get("analysis_methods", [])) | {p.get("operation") for p in rm.get("analysis_pipelines", [])}
    hit = bool(primary and ops)
    return hit, _score(hit, 0.6, len(ops) >= 2, bool(rm.get("code_assets"))), [f"primary asset refs={primary}", f"analysis steps={len(ops)}"]


def check_external_validity(rm, exp, pats):
    assets = experiment_asset_refs(rm, exp)
    roles = {a.get("asset_id"): a.get("role") for a in rm.get("data_assets", [])}
    validation = [a for a in assets if roles.get(a) in VALIDATION_ASSET_ROLES]
    blob = experiment_blob(exp)
    local_validation = bool(re.search(r"\b(independent validation|validation cohort|external validation|replicated in)\b", blob))
    next_ref = next_experiment_ref(rm, exp["experiment_id"])
    hit = bool(validation) or ("P16" in pats and (local_validation or bool(next_ref)))
    return hit, _score(hit, 0.6, bool(validation), local_validation, "P16" in pats), [f"validation asset refs={validation}", f"local validation signal={local_validation}", f"next experiment={next_ref}"]



CHECKERS: dict[str, Callable[[dict[str, Any], dict[str, Any], set[str]], tuple[bool, float, list[str]]]] = {
    "trajectory_next": check_trajectory_next,
    "perturbation_mechanism": check_perturbation_mechanism,
    "series": check_series,
    "cross_context": check_cross_context,
    "representation": check_representation,
    "qc": check_qc,
    "orthogonal": check_orthogonal,
    "negative_evidence": check_negative_evidence,
    "model_sufficiency": check_model_sufficiency,
    "claim_boundary": check_claim_boundary,
    "reproduction": check_reproduction,
    "external_validity": check_external_validity,
}


def _first_asset_ref(rm: dict[str, Any], exp: dict[str, Any], roles: set[str] | None = None) -> str:
    by_id = {a.get("asset_id"): a for a in rm.get("data_assets", [])}
    for ref in exp.get("data_asset_refs", []):
        a = by_id.get(ref)
        if a and (roles is None or a.get("role") in roles):
            return ref
    if roles:
        for a in rm.get("data_assets", []):
            if a.get("role") in roles:
                return a.get("asset_id", "")
    return ""


def _chain_step_for(rm: dict[str, Any], eid: str) -> str:
    idx = chain_index(rm)
    return idx.get(eid, (-1, {}))[1].get("step_id", "") if eid in idx else ""


def _withheld_target(rm: dict[str, Any], exp: dict[str, Any], archetype: Archetype, transformation: str) -> dict[str, Any]:
    eid = exp["experiment_id"]
    nxt = next_experiment_ref(rm, eid)
    if archetype.archetype_id == "A01" and nxt:
        return {"type": "EXPERIMENT_OUTCOME", "source_experiment_ref": nxt, "asset_ref": "", "description": "Outcome/evidence generated by the next reviewed experiment."}
    if archetype.archetype_id == "A12":
        return {"type": "VALIDATION_OUTCOME", "source_experiment_ref": eid, "asset_ref": _first_asset_ref(rm, exp, VALIDATION_ASSET_ROLES), "description": "Independent or validation-context outcome."}
    if archetype.archetype_id == "A11":
        return {"type": "ANALYSIS_ARTIFACT", "source_experiment_ref": eid, "asset_ref": _first_asset_ref(rm, exp, PRIMARY_ASSET_ROLES), "description": "A processed quantity or intermediate analysis artifact derived from source data."}
    if archetype.archetype_id in {"A03", "A04", "A09"}:
        return {"type": "DERIVED_SPLIT", "source_experiment_ref": eid, "asset_ref": _first_asset_ref(rm, exp), "description": "A held-out condition/region split derived from the same reviewed experiment."}
    return {"type": "EXPERIMENT_INTERPRETATION", "source_experiment_ref": eid, "asset_ref": _first_asset_ref(rm, exp), "description": "A scientifically meaningful result, interpretation, or decision grounded in this experiment."}


def _candidate_question(archetype: Archetype, transformation: str, exp: dict[str, Any], next_ref: str) -> str:
    eid = exp["experiment_id"]
    context = semantic_value(exp.get("scientific_purpose")) or semantic_value(exp.get("reason_for_experiment"))
    suffix = f" Context: {context}" if context else ""
    templates = {
        "choose_next_experiment": f"After {eid}, which next experiment would most efficiently reduce the remaining scientific uncertainty?",
        "predict_next_experiment_outcome": f"Using only evidence available through {eid}, predict the outcome of the later experiment {next_ref} and state uncertainty.",
        "abstain_if_next_step_not_identifiable": f"At the replay point after {eid}, decide whether the later conclusion is identifiable; abstain if evidence is insufficient.",
        "choose_mechanism": f"Given the perturbation evidence in {eid}, which mechanistic explanation remains compatible with the observations?",
        "identify_falsifying_result": f"For the hypotheses active at {eid}, which plausible result would most strongly falsify the leading mechanism?",
        "calibrate_mechanistic_claim": f"How strong a mechanistic claim is justified by {eid}, and what stronger claim is not yet supported?",
        "judge_identifiability": f"From the observed series in {eid}, is the withheld region scientifically identifiable across reasonable models?",
        "choose_next_measurement": f"Which additional measurement in {eid}'s series would maximally reduce uncertainty about the hidden region?",
        "judge_supported_claim": f"Which claim is directly supported by {eid}, and which tempting stronger claim exceeds the evidence?",
        "separate_proves_from_not_proves": f"Separate what {eid} establishes from what remains unresolved at that point in the paper.",
        "calibrate_claim_strength": f"Calibrate the strength of the conclusion justified by {eid} before later validation evidence is revealed.",
        "audit_pseudoreplication": f"Does the statistical analysis around {eid} use the correct independent experimental unit, or does it risk pseudoreplication?",
        "choose_representation": f"Which representation of {eid}'s raw/high-dimensional measurements preserves the scientific signal needed for the downstream decision?",
        "recover_analysis_step": f"Recover a withheld analysis step needed to transform {eid}'s raw measurements into the reported scientific quantity.",
        "reproduce_from_raw_asset": f"Starting from the source data linked to {eid}, reproduce the target scientific quantity without using the reported final result.",
        "diagnose_pipeline_failure": f"A reproduction of {eid} disagrees with the paper; identify the earliest processing/analysis step most likely responsible.",
        "test_uncertainty_against_external_error": f"Use {eid}'s pre-validation evidence to estimate uncertainty, then test whether it tracks error on the held-out validation outcome.",
    }
    return templates.get(transformation, f"Apply `{transformation}` to reviewed experiment {eid} as a benchmark transformation.{suffix}") + suffix


def make_seed(rm: dict[str, Any], exp: dict[str, Any], archetype: Archetype, transformation: str, check: ExpansionCheck) -> dict[str, Any]:
    eid = exp["experiment_id"]
    nxt = next_experiment_ref(rm, eid)
    target = _withheld_target(rm, exp, archetype, transformation)
    visible = [eid]
    withheld = [nxt] if archetype.archetype_id == "A01" and nxt else []
    raw = f"{rm.get('paper_id')}|{eid}|{archetype.archetype_id}|{transformation}|{target.get('source_experiment_ref')}|{target.get('asset_ref')}"
    cid = "xseed_" + hashlib.sha256(raw.encode()).hexdigest()[:14]
    return {
        "candidate_seed_id": cid,
        "seed_type": "EXPERIMENT_CONDITIONED",
        "source_experiment_refs": [eid] + ([nxt] if nxt and nxt != eid else []),
        "archetype_id": archetype.archetype_id,
        "archetype_name": archetype.name,
        "transformation": transformation,
        "scientific_operations": list(archetype.scientific_operations),
        "failure_modes": list(archetype.failure_modes),
        "expansion_score": check.score,
        "expansion_reasons": check.reasons,
        "scientific_replay": {
            "replay_after_steps": [x for x in [_chain_step_for(rm, eid)] if x],
            "visible_experiment_refs": visible,
            "withheld_experiment_refs": withheld,
            "unresolved_question": semantic_value(exp.get("next_question_created")) or semantic_value(exp.get("previous_uncertainty")),
            "scientific_decision": _candidate_question(archetype, transformation, exp, nxt),
        },
        "withheld_target": target,
        "truth_source_prior": {
            "type": "experimental" if target["type"] in {"EXPERIMENT_OUTCOME", "VALIDATION_OUTCOME"} else "derived_or_reproduced",
            "requires_stage1_confirmation": True,
        },
        "semantic_review_questions": [
            "Is the proposed replay point scientifically coherent in the paper's actual trajectory?",
            "Does the visible evidence exist before the withheld target, with no future leakage?",
            "Is the withheld target objectively recoverable from a real EXP/DATA source rather than author prose alone?",
            "Which SAFT failure mode is genuinely exercised rather than merely named?",
            "What naive shortcut or confound could solve this task without the intended scientific reasoning?",
        ],
        "status": "REQUIRES_SEMANTIC_REVIEW",
    }


def validate_seed(seed: dict[str, Any], rm: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    exp_ids = {e.get("experiment_id") for e in rm.get("experiments", [])}
    asset_ids = {a.get("asset_id") for a in rm.get("data_assets", [])}
    major_ids = {e.get("experiment_id") for e in rm.get("experiments", []) if e.get("major_experiment")}
    for ref in seed.get("source_experiment_refs", []):
        if ref not in exp_ids:
            errors.append(f"INVALID_EXPERIMENT_REF:{ref}")
    replay = seed.get("scientific_replay", {})
    visible = replay.get("visible_experiment_refs", [])
    withheld = replay.get("withheld_experiment_refs", [])
    for ref in visible + withheld:
        if ref not in exp_ids:
            errors.append(f"INVALID_REPLAY_EXPERIMENT_REF:{ref}")
    if set(visible) & set(withheld):
        errors.append("VISIBLE_WITHHELD_EXPERIMENT_OVERLAP")
    if visible and not set(visible) <= major_ids:
        errors.append("VISIBLE_REF_NOT_REVIEWED_MAJOR")
    target = seed.get("withheld_target", {})
    if target.get("source_experiment_ref") and target.get("source_experiment_ref") not in exp_ids:
        errors.append(f"INVALID_WITHHELD_EXPERIMENT_REF:{target.get('source_experiment_ref')}")
    if target.get("asset_ref") and target.get("asset_ref") not in asset_ids:
        errors.append(f"INVALID_ASSET_REF:{target.get('asset_ref')}")
    if not seed.get("transformation"):
        errors.append("NO_TRANSFORMATION")
    if not seed.get("failure_modes"):
        errors.append("NO_FAILURE_MODE")
    if not replay.get("scientific_decision"):
        errors.append("NO_SCIENTIFIC_DECISION")
    return errors


def expand(rm: dict[str, Any], pattern_hits: list[dict[str, Any]] | None = None) -> tuple[list[ExpansionCheck], list[dict[str, Any]]]:
    pats = active_patterns(pattern_hits)
    major = [e for e in rm.get("experiments", []) if e.get("major_experiment") is True]
    checks: list[ExpansionCheck] = []
    seeds: list[dict[str, Any]] = []
    for exp in major:
        for arch in ARCHETYPES:
            fn = CHECKERS[arch.checker]
            eligible, score, reasons = fn(rm, exp, pats)
            check = ExpansionCheck(exp["experiment_id"], arch.archetype_id, arch.name, True, eligible, score, reasons)
            checks.append(check)
            if not eligible:
                continue
            for transformation in arch.transformations:
                seed = make_seed(rm, exp, arch, transformation, check)
                errs = validate_seed(seed, rm)
                if errs:
                    seed["status"] = "INVALID_PROVENANCE"
                    seed["validation_errors"] = errs
                seeds.append(seed)
    return checks, seeds


def select_priority_seeds(seeds: list[dict[str, Any]], max_per_experiment: int = 12, max_per_archetype: int = 2) -> list[dict[str, Any]]:
    """Produce a manageable review shortlist without deleting the full recall set.

    Selection is deterministic: higher expansion score first, then archetype and
    transformation. At most `max_per_archetype` transformations from one archetype
    can dominate a single experiment's shortlist.
    """
    groups: dict[str, list[dict[str, Any]]] = {}
    for seed in seeds:
        if seed.get("status") == "INVALID_PROVENANCE":
            continue
        eid = (seed.get("scientific_replay", {}).get("visible_experiment_refs") or [""])[0]
        groups.setdefault(eid, []).append(seed)
    out: list[dict[str, Any]] = []
    for eid in sorted(groups):
        ranked = sorted(groups[eid], key=lambda s: (-float(s.get("expansion_score", 0)), s.get("archetype_id", ""), s.get("transformation", "")))
        per_arch: dict[str, int] = {}
        chosen = []
        for seed in ranked:
            aid = seed.get("archetype_id", "")
            if per_arch.get(aid, 0) >= max_per_archetype:
                continue
            x = dict(seed)
            x["priority_shortlist"] = True
            chosen.append(x)
            per_arch[aid] = per_arch.get(aid, 0) + 1
            if len(chosen) >= max_per_experiment:
                break
        out.extend(chosen)
    return out


def write_outputs(outdir: Path, rm: dict[str, Any], checks: list[ExpansionCheck], seeds: list[dict[str, Any]]) -> dict[str, Any]:
    outdir.mkdir(parents=True, exist_ok=True)
    checks_json = [asdict(x) for x in checks]
    valid_seeds = [s for s in seeds if s.get("status") != "INVALID_PROVENANCE"]
    invalid_seeds = [s for s in seeds if s.get("status") == "INVALID_PROVENANCE"]
    priority_seeds = select_priority_seeds(valid_seeds)
    major_n = sum(e.get("major_experiment") is True for e in rm.get("experiments", []))
    expected = major_n * len(ARCHETYPES)
    ledger = {
        "registered_archetypes": len(ARCHETYPES),
        "major_experiments": major_n,
        "expected_checks": expected,
        "completed_checks": len(checks),
        "coverage_complete": len(checks) == expected and all(x.checked for x in checks),
        "eligible_experiment_archetype_pairs": sum(x.eligible for x in checks),
        "candidate_seeds": len(seeds),
        "valid_candidate_seeds": len(valid_seeds),
        "priority_candidate_seeds": len(priority_seeds),
        "invalid_candidate_seeds": len(invalid_seeds),
    }
    (outdir / "expansion_ledger.json").write_text(json.dumps({"summary": ledger, "checks": checks_json}, indent=2, ensure_ascii=False), encoding="utf-8")
    (outdir / "experiment_candidate_seeds.json").write_text(json.dumps(seeds, indent=2, ensure_ascii=False), encoding="utf-8")
    (outdir / "priority_candidate_seeds.json").write_text(json.dumps(priority_seeds, indent=2, ensure_ascii=False), encoding="utf-8")
    lines = [
        "# Experiment-conditioned Expansion Summary", "",
        f"- Major experiments: **{major_n}**",
        f"- Registered archetypes: **{len(ARCHETYPES)}**",
        f"- Checks: **{len(checks)}/{expected}**",
        f"- Coverage complete: **{ledger['coverage_complete']}**",
        f"- Eligible experiment × archetype pairs: **{ledger['eligible_experiment_archetype_pairs']}**",
        f"- Candidate seeds (full recall): **{len(seeds)}** (valid provenance: {len(valid_seeds)})",
        f"- Priority review shortlist: **{len(priority_seeds)}**", "",
        "## Per-experiment coverage", "",
        "| Experiment | Eligible archetypes | Generated seeds |", "|---|---|---:|",
    ]
    for exp in [e for e in rm.get("experiments", []) if e.get("major_experiment") is True]:
        eid = exp["experiment_id"]
        elig = [c.archetype_id for c in checks if c.experiment_ref == eid and c.eligible]
        n = sum(eid in s.get("source_experiment_refs", []) for s in seeds)
        lines.append(f"| {eid} | {', '.join(elig) or 'none'} | {n} |")
    lines += ["", "A seed is an **enumerated benchmark opportunity, not an approved task**. Semantic review and Stage-0 gates remain mandatory."]
    (outdir / "expansion_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return ledger


def main() -> int:
    ap = argparse.ArgumentParser(description="Expand reviewed major experiments into SAFT-conditioned benchmark seeds")
    ap.add_argument("--map", required=True)
    ap.add_argument("--pattern-hits", default="")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    rm = json.loads(Path(args.map).read_text(encoding="utf-8"))
    hits = json.loads(Path(args.pattern_hits).read_text(encoding="utf-8")) if args.pattern_hits else []
    checks, seeds = expand(rm, hits)
    ledger = write_outputs(Path(args.out), rm, checks, seeds)
    if not ledger["coverage_complete"]:
        raise SystemExit(2)
    if ledger["invalid_candidate_seeds"]:
        raise SystemExit(3)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
