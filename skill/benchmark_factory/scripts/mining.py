#!/usr/bin/env python3
"""Stage-0 asymmetry scanner for Biological AI4S benchmark opportunity mining.

Design goal: recall-first, deterministic enumeration of all registered scientific
asymmetry patterns. The scanner is NOT a benchmark generator and does not decide
scientific validity. It produces auditable pattern hits and candidate transformations
for subsequent LLM / expert semantic review.

Inputs
------
--text one or more plain-text / markdown files extracted from a paper/supplement.
--evidence-graph optional JSON produced by the Stage-0 evidence extraction step.

Outputs
-------
pattern_hits.json       every detector result, including misses
coverage_ledger.json    proof that every registered detector ran
candidate_seeds.json    pattern-hit x transformation templates
scan_summary.md         human-readable audit summary

No third-party Python dependencies are required.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable


# ----------------------------- data model ----------------------------------

@dataclass
class EvidenceSpan:
    source: str
    start: int
    end: int
    snippet: str
    signal: str


@dataclass
class PatternHit:
    pattern_id: str
    pattern_name: str
    checked: bool
    hit: bool
    confidence: float
    evidence: list[EvidenceSpan] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class PatternSpec:
    pattern_id: str
    name: str
    scientific_operations: tuple[str, ...]
    failure_modes: tuple[str, ...]
    transformations: tuple[str, ...]
    detector: str


PATTERNS: tuple[PatternSpec, ...] = (
    PatternSpec("P01", "dose_series", ("prediction", "identifiability", "experimental_design"),
                ("F3_sparse_evidence", "F4_model_criticism", "F7_uncertainty"),
                ("hide_high_dose", "hide_intermediate_dose", "judge_extrapolation_identifiability", "choose_next_dose"), "dose"),
    PatternSpec("P02", "time_series", ("prediction", "reconstruction", "generalization"),
                ("F3_sparse_evidence", "F7_uncertainty", "F8_cross_context"),
                ("hide_future_timepoint", "reconstruct_missing_timepoint", "judge_forecast_reliability"), "time"),
    PatternSpec("P03", "multiple_cell_lines", ("generalization", "transfer"),
                ("F2_shortcut_confound", "F8_cross_context"),
                ("hold_out_cell_line", "cross_cell_transfer", "identify_context_specific_failure"), "cell_lines"),
    PatternSpec("P04", "multiple_donors_or_cohorts", ("generalization", "transfer", "robustness"),
                ("F2_shortcut_confound", "F8_cross_context"),
                ("hold_out_donor", "hold_out_cohort", "cross_cohort_validation"), "donors"),
    PatternSpec("P05", "knockout_plus_rescue", ("mechanism", "causal_discrimination", "evidence_synthesis"),
                ("F5_correlation_to_mechanism", "F6_falsification"),
                ("hide_rescue_outcome", "choose_mechanism_before_rescue", "predict_rescue_direction"), "ko_rescue"),
    PatternSpec("P06", "perturbation_panel", ("mechanism", "causal_discrimination", "prediction"),
                ("F1_signal_extraction", "F5_correlation_to_mechanism"),
                ("hold_out_perturbation", "infer_pathway_from_panel", "rank_mechanisms"), "perturb_panel"),
    PatternSpec("P07", "positive_negative_controls", ("measurement_qc", "artifact_detection"),
                ("F1_signal_extraction", "F2_shortcut_confound"),
                ("hide_control_identity", "judge_assay_validity", "detect_artifact"), "controls"),
    PatternSpec("P08", "replicates_or_batches", ("measurement_qc", "robustness", "generalization"),
                ("F1_signal_extraction", "F2_shortcut_confound", "F8_cross_context"),
                ("hold_out_batch", "replicate_consistency", "batch_shortcut_audit"), "replicate_batch"),
    PatternSpec("P09", "competing_models", ("model_criticism", "identifiability"),
                ("F4_model_criticism", "F7_uncertainty"),
                ("hide_discriminating_region", "compare_model_sufficiency", "judge_identifiability"), "models"),
    PatternSpec("P10", "orthogonal_assays", ("evidence_synthesis", "robustness", "mechanism"),
                ("F1_signal_extraction", "F5_correlation_to_mechanism", "F6_falsification"),
                ("hide_orthogonal_validation", "predict_cross_assay_confirmation", "resolve_discordant_assays"), "orthogonal"),
    PatternSpec("P11", "failed_or_null_experiments", ("falsification", "model_criticism", "evidence_synthesis"),
                ("F4_model_criticism", "F6_falsification"),
                ("hide_null_result", "choose_falsifying_hypothesis", "update_claim_after_null"), "nulls"),
    PatternSpec("P12", "prospective_or_later_experiment", ("prediction", "experimental_design"),
                ("F7_uncertainty", "F9_experimental_design"),
                ("hide_later_experiment", "predict_future_outcome", "select_next_experiment"), "prospective"),
    PatternSpec("P13", "ablation_study", ("causal_discrimination", "model_criticism"),
                ("F5_correlation_to_mechanism", "F6_falsification"),
                ("hide_ablation", "predict_component_necessity", "rank_component_contribution"), "ablation"),
    PatternSpec("P14", "parameter_sweep", ("experimental_design", "prediction", "identifiability"),
                ("F3_sparse_evidence", "F4_model_criticism", "F9_experimental_design"),
                ("hide_parameter_region", "optimize_next_parameter", "judge_response_surface_sufficiency"), "parameter_sweep"),
    PatternSpec("P15", "supplementary_analysis", ("reproduction", "evidence_synthesis"),
                ("F1_signal_extraction", "F10_long_horizon"),
                ("hide_supplementary_analysis", "reproduce_analysis_from_primary_data", "recover_missing_analysis_step"), "supplement"),
    PatternSpec("P16", "independent_validation", ("generalization", "external_validation", "evidence_synthesis"),
                ("F7_uncertainty", "F8_cross_context"),
                ("hide_validation_set", "predict_validation_result", "test_external_validity"), "validation"),
)


# ----------------------------- text helpers --------------------------------

CONC_UNITS = r"(?:pM|nM|uM|µM|μM|mM|M|ng\s*/\s*mL|ug\s*/\s*mL|µg\s*/\s*mL|mg\s*/\s*mL)"
TIME_UNITS = r"(?:sec(?:ond)?s?|min(?:ute)?s?|h(?:ours?)?|hr?s?|days?|weeks?)"
NUM = r"(?:\d+(?:\.\d+)?(?:\s*[×x]\s*10\^?-?\d+)?)"


def normalize_text(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("\u2212", "-")).strip()


def find_spans(text: str, regexes: Iterable[str], source: str, max_hits: int = 8) -> list[EvidenceSpan]:
    spans: list[EvidenceSpan] = []
    for rx in regexes:
        try:
            it = re.finditer(rx, text, flags=re.I | re.M)
        except re.error:
            continue
        for m in it:
            lo = max(0, m.start() - 180)
            hi = min(len(text), m.end() + 180)
            spans.append(EvidenceSpan(source, m.start(), m.end(), normalize_text(text[lo:hi]), rx))
            if len(spans) >= max_hits:
                return spans
    return spans


def cooccurrence_spans(text: str, groups: list[list[str]], source: str, window: int = 1200,
                       max_hits: int = 8) -> list[EvidenceSpan]:
    """Find windows containing >=1 regex from every required signal group."""
    anchors: list[tuple[int, int, str]] = []
    for rx in groups[0]:
        for m in re.finditer(rx, text, flags=re.I | re.M):
            anchors.append((m.start(), m.end(), rx))
    out: list[EvidenceSpan] = []
    for start, end, rx in anchors:
        lo, hi = max(0, start - window // 2), min(len(text), end + window // 2)
        chunk = text[lo:hi]
        if all(any(re.search(p, chunk, flags=re.I | re.M) for p in grp) for grp in groups[1:]):
            out.append(EvidenceSpan(source, start, end, normalize_text(chunk), rx))
            if len(out) >= max_hits:
                break
    return out


def graph_blob(graph: Any) -> str:
    if graph is None:
        return ""
    return json.dumps(graph, ensure_ascii=False).lower()


def graph_signal(graph: Any, terms: Iterable[str]) -> int:
    blob = graph_blob(graph)
    return sum(1 for t in terms if t.lower() in blob)


def confidence_from_evidence(n_text: int, n_graph: int = 0, bonus: float = 0.0) -> float:
    # Conservative; 1 weak textual mention should not become a high-confidence hit.
    score = 0.25 + min(n_text, 4) * 0.13 + min(n_graph, 3) * 0.10 + bonus
    return round(min(score, 0.99), 3)


# ----------------------------- detectors -----------------------------------

def detect_dose(text: str, source: str, graph: Any) -> PatternHit:
    unit_hits = find_spans(text, [rf"{NUM}\s*{CONC_UNITS}"], source, 12)
    series_words = find_spans(text, [r"dose[- ]response", r"dose[- ]dependent", r"concentration[- ]dependent",
                                     r"serial dilution", r"increasing concentrations?", r"range of concentrations?"], source, 8)
    numeric_values = set(re.findall(rf"({NUM})\s*{CONC_UNITS}", text, flags=re.I))
    g = graph_signal(graph, ["dose", "concentration", "dose_series"])
    hit = len(numeric_values) >= 3 or (len(unit_hits) >= 2 and bool(series_words)) or g >= 2
    ev = (series_words + unit_hits)[:10]
    notes = [f"unique concentration values detected: {len(numeric_values)}"]
    return PatternHit("P01", "dose_series", True, hit,
                      confidence_from_evidence(len(ev), g, 0.1 if len(numeric_values) >= 4 else 0), ev, notes)


def detect_time(text: str, source: str, graph: Any) -> PatternHit:
    unit_hits = find_spans(text, [rf"{NUM}\s*{TIME_UNITS}"], source, 12)
    series_words = find_spans(text, [r"time[- ]course", r"time[- ]series", r"time[- ]dependent", r"at .*? time points?"], source, 8)
    values = set(re.findall(rf"({NUM})\s*{TIME_UNITS}", text, flags=re.I))
    g = graph_signal(graph, ["time", "timepoint", "time_series"])
    hit = len(values) >= 3 or (len(unit_hits) >= 2 and bool(series_words)) or g >= 2
    ev = (series_words + unit_hits)[:10]
    return PatternHit("P02", "time_series", True, hit,
                      confidence_from_evidence(len(ev), g, 0.1 if len(values) >= 4 else 0), ev,
                      [f"unique time values detected: {len(values)}"])


def generic_regex(pattern_id: str, name: str, regexes: list[str], text: str, source: str,
                  graph: Any, graph_terms: list[str], min_text: int = 1, min_graph: int = 1) -> PatternHit:
    ev = find_spans(text, regexes, source, 10)
    g = graph_signal(graph, graph_terms)
    hit = len(ev) >= min_text or g >= min_graph
    return PatternHit(pattern_id, name, True, hit, confidence_from_evidence(len(ev), g), ev,
                      [f"graph signals: {g}"] if g else [])


def generic_cooccur(pattern_id: str, name: str, groups: list[list[str]], text: str, source: str,
                    graph: Any, graph_terms: list[str]) -> PatternHit:
    ev = cooccurrence_spans(text, groups, source)
    g = graph_signal(graph, graph_terms)
    hit = bool(ev) or g >= len(set(graph_terms)) // 2 + 1
    return PatternHit(pattern_id, name, True, hit, confidence_from_evidence(len(ev), g, 0.05 if ev else 0), ev,
                      [f"graph signals: {g}"] if g else [])


def detect_cell_lines(text, source, graph):
    rx = [r"\bcell lines?\b", r"\b(?:HeLa|U2OS|MCF7|MCF-7|A549|HEK293T?|HCT116|K562|Jurkat|HepG2|PC3|THP-1)\b"]
    ev = find_spans(text, rx, source, 12)
    named = set(re.findall(rx[1], text, flags=re.I))
    g = graph_signal(graph, ["cell line", "cell_line", "cell type"])
    hit = len(named) >= 2 or len(ev) >= 3 or g >= 2
    return PatternHit("P03", "multiple_cell_lines", True, hit, confidence_from_evidence(len(ev), g), ev,
                      [f"named canonical cell lines detected: {len(named)}"])


def detect_donors(text, source, graph):
    return generic_regex("P04", "multiple_donors_or_cohorts",
        [r"\b(?:donors?|patients?|subjects?|participants?)\b", r"independent cohort", r"validation cohort", r"discovery cohort", r"cohort\s+[A-Z0-9]"],
        text, source, graph, ["donor", "patient", "cohort", "participant"], min_text=2, min_graph=2)


def detect_ko_rescue(text, source, graph):
    return generic_cooccur("P05", "knockout_plus_rescue",
        [[r"knock[- ]?out", r"loss[- ]of[- ]function", r"CRISPR(?:/Cas9)?", r"\b[A-Za-z0-9-]+\s*-/-\b", r"deletion mutant"],
         [r"rescue(?:d)?", r"re[- ]expression", r"complementation", r"restored?", r"reconstitut"]],
        text, source, graph, ["knockout", "loss-of-function", "rescue", "re-expression"])


def detect_perturb_panel(text, source, graph):
    return generic_regex("P06", "perturbation_panel",
        [r"(?:panel|library|screen) of (?:inhibitors|compounds|perturbations|sgRNAs|siRNAs)", r"CRISPR screen", r"drug screen", r"perturbation screen", r"small[- ]molecule screen"],
        text, source, graph, ["screen", "perturbation", "inhibitor", "compound", "sgrna"], min_text=1, min_graph=3)


def detect_controls(text, source, graph):
    return generic_cooccur("P07", "positive_negative_controls",
        [[r"positive control"], [r"negative control", r"vehicle control", r"non[- ]targeting control", r"mock control"]],
        text, source, graph, ["positive control", "negative control"])


def detect_replicate_batch(text, source, graph):
    return generic_regex("P08", "replicates_or_batches",
        [r"biological replicates?", r"technical replicates?", r"independent experiments?", r"batch(?:es)?", r"plate(?:s)?", r"batch effect"],
        text, source, graph, ["replicate", "batch", "plate"], min_text=2, min_graph=2)


def detect_models(text, source, graph):
    model_terms = [r"linear model", r"logistic model", r"Hill (?:model|equation|curve)", r"spline", r"polynomial", r"random forest", r"Cox model", r"mixed[- ]effects? model", r"model comparison", r"AIC\b", r"BIC\b"]
    ev = find_spans(text, model_terms, source, 12)
    distinct = sum(1 for rx in model_terms if re.search(rx, text, flags=re.I))
    g = graph_signal(graph, ["model", "model comparison", "aic", "bic"])
    hit = distinct >= 2 or re.search(r"model comparison|competing models?|alternative models?", text, flags=re.I) is not None or g >= 2
    return PatternHit("P09", "competing_models", True, hit, confidence_from_evidence(len(ev), g, 0.1 if distinct >= 2 else 0), ev,
                      [f"distinct model signal families: {distinct}"])


def detect_orthogonal(text, source, graph):
    return generic_regex("P10", "orthogonal_assays",
        [r"orthogonal (?:assay|validation|method)", r"independent assay", r"validated by .*?(?:western blot|qPCR|immunofluorescence|flow cytometry|mass spectrometry|FISH)", r"confirmed by .*?(?:western blot|qPCR|immunofluorescence|flow cytometry|mass spectrometry|FISH)"],
        text, source, graph, ["orthogonal assay", "independent assay", "validation assay"], min_text=1, min_graph=1)


def detect_nulls(text, source, graph):
    return generic_regex("P11", "failed_or_null_experiments",
        [r"no significant (?:difference|effect|change)", r"did not (?:affect|alter|change|rescue|restore)", r"failed to", r"no detectable", r"was not sufficient", r"was not necessary", r"unexpectedly,? no"],
        text, source, graph, ["null result", "failed experiment", "negative result"], min_text=1, min_graph=1)


def detect_prospective(text, source, graph):
    return generic_regex("P12", "prospective_or_later_experiment",
        [r"prospective(?:ly)?", r"we next tested", r"we then tested", r"to validate this prediction", r"predicted that .*? and (?:then|subsequently)", r"subsequently (?:tested|validated|examined)"],
        text, source, graph, ["prospective", "later experiment", "subsequent validation"], min_text=1, min_graph=1)


def detect_ablation(text, source, graph):
    return generic_regex("P13", "ablation_study",
        [r"ablation stud", r"ablated", r"without (?:the )?(?:component|module|feature)", r"remov(?:e|ed|ing) .*?(?:component|module|feature)", r"leave[- ]one[- ]out"],
        text, source, graph, ["ablation"], min_text=1, min_graph=1)


def detect_parameter_sweep(text, source, graph):
    return generic_regex("P14", "parameter_sweep",
        [r"parameter sweep", r"grid search", r"across a range of", r"varied .*? from .*? to", r"tested .*? values? of", r"systematically varied"],
        text, source, graph, ["parameter sweep", "grid", "range of parameters"], min_text=1, min_graph=1)


def detect_supplement(text, source, graph):
    return generic_regex("P15", "supplementary_analysis",
        [r"Supplementary (?:Fig(?:ure)?|Table|Note|Methods?)", r"Extended Data Fig(?:ure)?", r"Supplemental (?:Fig(?:ure)?|Table|Methods?)"],
        text, source, graph, ["supplementary", "extended data"], min_text=1, min_graph=1)


def detect_validation(text, source, graph):
    return generic_regex("P16", "independent_validation",
        [r"independent validation", r"validation (?:set|dataset|cohort)", r"independent cohort", r"external validation", r"replicated in an independent", r"validated in an independent"],
        text, source, graph, ["independent validation", "validation cohort", "external validation"], min_text=1, min_graph=1)


DETECTORS: dict[str, Callable[[str, str, Any], PatternHit]] = {
    "dose": detect_dose,
    "time": detect_time,
    "cell_lines": detect_cell_lines,
    "donors": detect_donors,
    "ko_rescue": detect_ko_rescue,
    "perturb_panel": detect_perturb_panel,
    "controls": detect_controls,
    "replicate_batch": detect_replicate_batch,
    "models": detect_models,
    "orthogonal": detect_orthogonal,
    "nulls": detect_nulls,
    "prospective": detect_prospective,
    "ablation": detect_ablation,
    "parameter_sweep": detect_parameter_sweep,
    "supplement": detect_supplement,
    "validation": detect_validation,
}


def merge_hits(per_source: list[PatternHit], spec: PatternSpec) -> PatternHit:
    ev: list[EvidenceSpan] = []
    notes: list[str] = []
    hit = False
    conf = 0.0
    for h in per_source:
        hit |= h.hit
        conf = max(conf, h.confidence)
        ev.extend(h.evidence)
        notes.extend(h.notes)
    # More than one independent source is useful evidence.
    sources = {e.source for e in ev}
    if hit and len(sources) >= 2:
        conf = min(0.99, round(conf + 0.08, 3))
        notes.append(f"supported by {len(sources)} sources")
    return PatternHit(spec.pattern_id, spec.name, True, hit, conf, ev[:14], notes[:10])


def scan(texts: list[tuple[str, str]], graph: Any | None) -> list[PatternHit]:
    results: list[PatternHit] = []
    for spec in PATTERNS:
        detector = DETECTORS[spec.detector]
        per_source = [detector(text, source, graph) for source, text in texts]
        results.append(merge_hits(per_source, spec))
    return results


def candidate_seeds(hits: list[PatternHit]) -> list[dict[str, Any]]:
    specs = {p.pattern_id: p for p in PATTERNS}
    out: list[dict[str, Any]] = []
    for hit in hits:
        if not hit.hit:
            continue
        spec = specs[hit.pattern_id]
        for transformation in spec.transformations:
            raw = f"{hit.pattern_id}|{transformation}|{','.join(sorted({e.source for e in hit.evidence}))}"
            cid = "seed_" + hashlib.sha256(raw.encode()).hexdigest()[:12]
            out.append({
                "candidate_seed_id": cid,
                "pattern_id": hit.pattern_id,
                "pattern_name": hit.pattern_name,
                "transformation": transformation,
                "scientific_operations": list(spec.scientific_operations),
                "failure_modes": list(spec.failure_modes),
                "detector_confidence": hit.confidence,
                "evidence": [asdict(x) for x in hit.evidence[:5]],
                "status": "REQUIRES_SEMANTIC_REVIEW",
                "semantic_review_questions": [
                    "Does this pattern correspond to a real scientific decision in this study?",
                    "Exactly which experimental unit(s) can be hidden without destroying observability?",
                    "What later or independent evidence can serve as truth?",
                    "What trivial or metadata shortcut could solve the transformed task?",
                    "Is this candidate distinct from other seeds from the same scientific unit?",
                ],
            })
    return out


def write_outputs(outdir: Path, hits: list[PatternHit], seeds: list[dict[str, Any]], sources: list[str]) -> None:
    outdir.mkdir(parents=True, exist_ok=True)
    hits_json = [asdict(h) for h in hits]
    (outdir / "pattern_hits.json").write_text(json.dumps(hits_json, indent=2, ensure_ascii=False), encoding="utf-8")

    ledger = {
        "registered_patterns": len(PATTERNS),
        "checked_patterns": sum(h.checked for h in hits),
        "coverage_complete": all(h.checked for h in hits) and len(hits) == len(PATTERNS),
        "hit_patterns": sum(h.hit for h in hits),
        "miss_patterns": sum(not h.hit for h in hits),
        "sources": sources,
        "patterns": [{"pattern_id": h.pattern_id, "name": h.pattern_name, "checked": h.checked,
                      "hit": h.hit, "confidence": h.confidence} for h in hits],
    }
    (outdir / "coverage_ledger.json").write_text(json.dumps(ledger, indent=2, ensure_ascii=False), encoding="utf-8")
    (outdir / "candidate_seeds.json").write_text(json.dumps(seeds, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = [
        "# Stage-0 Asymmetry Scan Summary", "",
        f"- Registered detectors: **{ledger['registered_patterns']}**",
        f"- Checked: **{ledger['checked_patterns']}/{ledger['registered_patterns']}**",
        f"- Coverage complete: **{ledger['coverage_complete']}**",
        f"- Pattern hits: **{ledger['hit_patterns']}**",
        f"- Candidate transformation seeds: **{len(seeds)}**", "",
        "## Pattern ledger", "",
        "| ID | Pattern | Hit | Confidence | Evidence spans |",
        "|---|---|---:|---:|---:|",
    ]
    for h in hits:
        lines.append(f"| {h.pattern_id} | {h.pattern_name} | {'YES' if h.hit else 'NO'} | {h.confidence:.3f} | {len(h.evidence)} |")
    lines += ["", "## Interpretation", "",
              "A detector hit is a **recall signal, not a benchmark approval**. Every generated seed must pass semantic review, hard gates, observability testing, and naive probes before becoming a benchmark candidate."]
    (outdir / "scan_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="Deterministic recall-first scanner for Stage-0 benchmark opportunity mining")
    ap.add_argument("--text", nargs="+", required=True, help="Paper/supplement plain-text or markdown files")
    ap.add_argument("--evidence-graph", help="Optional evidence graph JSON")
    ap.add_argument("--out", required=True, help="Output directory")
    args = ap.parse_args()

    texts: list[tuple[str, str]] = []
    for p in args.text:
        path = Path(p)
        texts.append((path.name, path.read_text(encoding="utf-8", errors="replace")))

    graph = None
    if args.evidence_graph:
        graph = json.loads(Path(args.evidence_graph).read_text(encoding="utf-8"))

    hits = scan(texts, graph)
    if len(hits) != len(PATTERNS) or not all(h.checked for h in hits):
        raise RuntimeError("Coverage invariant violated: not every registered pattern was checked")

    seeds = candidate_seeds(hits)
    write_outputs(Path(args.out), hits, seeds, [s for s, _ in texts])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
