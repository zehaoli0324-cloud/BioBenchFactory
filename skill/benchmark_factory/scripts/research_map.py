#!/usr/bin/env python3
"""Paper Research Map compiler for Biological AI4S benchmark authoring.

This module turns paper/supplement text into an auditable *draft* Research Map.
It deliberately separates deterministic evidence extraction from semantic scientific
judgment. Regex/heuristics may propose evidence, but they never silently certify
scientific purpose, proof logic, or causal meaning.

Workflow
--------
1. ``extract``: deterministic pre-extraction into research_map.json + review queue.
2. Agent/expert reviews REVIEW_REQUIRED fields and records source evidence.
3. ``validate --strict``: enforce Paper & Data Scientific Dissection completeness.
4. Only a strict-valid Research Map may enter opportunity mining.

No third-party dependencies are required.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Iterable

SCHEMA_VERSION = "2.0.0"
VALID_REVIEW_STATES = {"AUTO_EXTRACTED", "SEMANTICALLY_ENRICHED", "AGENT_REVIEWED", "VERIFIED"}
SEMANTIC_COMPLETE_STATES = {"AGENT_REVIEWED", "VERIFIED", "NOT_STATED"}
DATA_ASSET_ROLES = {"UNRESOLVED", "PRIMARY_GENERATED", "PRIMARY_SOURCE_DATA", "EXTERNAL_COVARIATE", "REFERENCE_DATASET", "VALIDATION_DATA"}

# ------------------------------ taxonomies ---------------------------------

EXPERIMENT_TYPES: dict[str, tuple[str, ...]] = {
    "knockout": (r"knock[- ]?out", r"\bKO\b", r"CRISPR(?:/Cas9)?[^.]{0,80}(?:delet|knock)", r"\b\w+\s*-/-\b"),
    "knockdown": (r"knock[- ]?down", r"\bsiRNA\b", r"\bshRNA\b", r"silenc(?:e|ed|ing)"),
    "overexpression": (r"overexpress", r"ectopic expression", r"transient transfection"),
    "mutation": (r"mutant", r"mutation", r"mutagenesis"),
    "drug_treatment": (r"treated with", r"drug treatment", r"compound", r"inhibitor", r"agonist", r"antagonist"),
    "dose_response": (r"dose[- ]response", r"dose[- ]dependent", r"concentration[- ]dependent", r"serial dilution"),
    "time_course": (r"time[- ]course", r"time[- ]series", r"time[- ]dependent", r"time points?"),
    "rescue": (r"rescue(?:d)?", r"re[- ]expression", r"complementation", r"reconstitut"),
    "inhibitor": (r"inhibitor", r"inhibition of"),
    "activator": (r"activator", r"activation of"),
    "environmental_perturbation": (r"hypoxi", r"starvation", r"heat shock", r"oxidative stress", r"irradiat"),
    "live_cell_imaging": (r"live[- ]cell imaging", r"time[- ]lapse imag"),
    "microscopy": (r"microscop", r"confocal", r"spinning[- ]disk", r"widefield"),
    "sequencing": (r"RNA[- ]?seq", r"ATAC[- ]?seq", r"ChIP[- ]?seq", r"sequenc"),
    "proteomics": (r"proteomic", r"mass spectrom"),
    "flow_cytometry": (r"flow cytometr", r"FACS"),
    "western_blot": (r"western blot", r"immunoblot"),
    "qpcr": (r"qPCR", r"quantitative PCR", r"RT[- ]qPCR"),
    "viability": (r"cell viability", r"viability assay", r"CellTiter", r"MTT assay"),
    "reporter_assay": (r"reporter assay", r"luciferase"),
    "binding_assay": (r"binding assay", r"SPR\b", r"surface plasmon resonance", r"ITC\b"),
}

MEASUREMENT_MODALITIES: dict[str, tuple[str, ...]] = {
    "bulk_rna_seq": (r"RNA[- ]?seq", r"transcriptom"),
    "single_cell_rna_seq": (r"single[- ]cell RNA[- ]?seq", r"scRNA[- ]?seq"),
    "perturb_seq": (r"Perturb[- ]?seq",),
    "atac_seq": (r"ATAC[- ]?seq",),
    "chip_seq": (r"ChIP[- ]?seq",),
    "proteomics": (r"proteomic", r"mass spectrom"),
    "western_blot": (r"western blot", r"immunoblot"),
    "qpcr": (r"qPCR", r"RT[- ]qPCR", r"quantitative PCR"),
    "flow_cytometry": (r"flow cytometr", r"FACS"),
    "microscopy": (r"microscop", r"confocal", r"spinning[- ]disk", r"widefield"),
    "live_cell_imaging": (r"live[- ]cell", r"time[- ]lapse"),
    "viability": (r"viability", r"CellTiter", r"MTT"),
    "reporter": (r"reporter", r"luciferase"),
    "binding": (r"binding assay", r"SPR\b", r"ITC\b"),
    "structure": (r"cryo[- ]?EM", r"X[- ]ray crystall", r"NMR", r"structure determination"),
}

PROCESSING_STEPS: dict[str, tuple[str, ...]] = {
    "quality_control": (r"quality control", r"FastQC", r"QC filtering"),
    "adapter_trimming": (r"adapter trim", r"Trim Galore", r"cutadapt", r"Trimmomatic"),
    "alignment": (r"align(?:ed|ment)", r"STAR\b", r"HISAT2", r"Bowtie2?", r"BWA\b"),
    "quantification": (r"featureCounts", r"HTSeq", r"Salmon", r"Kallisto", r"count matrix"),
    "normalization": (r"normaliz", r"TPM\b", r"FPKM\b", r"CPM\b", r"size factors?"),
    "batch_correction": (r"batch correction", r"ComBat", r"Harmony", r"integration"),
    "differential_expression": (r"differential(?:ly)? express", r"DESeq2", r"edgeR", r"limma"),
    "clustering": (r"cluster(?:ing|ed)", r"k[- ]means", r"hierarchical clustering", r"Leiden", r"Louvain"),
    "dimensionality_reduction": (r"PCA\b", r"UMAP\b", r"t[- ]SNE", r"principal component"),
    "enrichment": (r"gene set enrichment", r"GSEA\b", r"pathway enrichment", r"GO enrichment"),
    "segmentation": (r"segment(?:ation|ed)", r"Cellpose", r"StarDist"),
    "background_correction": (r"background subtract", r"background correction"),
    "drift_correction": (r"drift correction", r"stage drift"),
    "spot_detection": (r"spot detect", r"particle detect", r"locali[sz]ation"),
    "tracking": (r"track(?:ing|ed)", r"trajectory linking", r"particle tracking"),
    "distance_calculation": (r"distance (?:was|were)? ?calculated", r"inter[- ]?locus distance", r"Euclidean distance"),
    "dose_response_fitting": (r"dose[- ]response (?:fit|curve)", r"Hill equation", r"EC50", r"IC50"),
    "trajectory_inference": (r"trajectory inference", r"pseudotime", r"Monocle"),
    "classification": (r"classifier", r"classification model", r"random forest", r"support vector machine"),
    "regression": (r"regression", r"linear model", r"generalized linear model"),
}

STAT_TESTS: dict[str, tuple[str, ...]] = {
    "student_t_test": (r"Student'?s? t[- ]test", r"two[- ]tailed t[- ]test", r"unpaired t[- ]test", r"paired t[- ]test"),
    "anova": (r"ANOVA", r"analysis of variance"),
    "mann_whitney": (r"Mann[- ]Whitney", r"Wilcoxon rank[- ]sum"),
    "wilcoxon_signed_rank": (r"Wilcoxon signed[- ]rank",),
    "kruskal_wallis": (r"Kruskal[- ]Wallis",),
    "fisher_exact": (r"Fisher'?s? exact",),
    "chi_square": (r"chi[- ]square", r"χ2", r"χ\^2"),
    "pearson": (r"Pearson(?:'s)? correlation", r"Pearson r"),
    "spearman": (r"Spearman(?:'s)?",),
    "log_rank": (r"log[- ]rank",),
    "cox": (r"Cox proportional hazards", r"Cox regression"),
    "mixed_effects": (r"mixed[- ]effects? model", r"mixed model"),
}

MULTIPLE_TESTING = {
    "benjamini_hochberg": (r"Benjamini[- ]Hochberg", r"BH[- ]FDR", r"false discovery rate", r"FDR"),
    "bonferroni": (r"Bonferroni",),
}

INSTRUMENT_PATTERNS: dict[str, tuple[str, ...]] = {
    "microscope": (r"(?:confocal|spinning[- ]disk|widefield|fluorescence|super[- ]resolution) microscope", r"Olympus\s+[A-Za-z0-9-]+", r"Nikon\s+[A-Za-z0-9-]+", r"Zeiss\s+[A-Za-z0-9-]+", r"Leica\s+[A-Za-z0-9-]+"),
    "sequencer": (r"Illumina\s+(?:NovaSeq|NextSeq|HiSeq|MiSeq)[A-Za-z0-9 -]*", r"NovaSeq\s*\d*", r"NextSeq\s*\d*", r"HiSeq\s*\d*", r"MinION\b", r"PromethION\b"),
    "flow_cytometer": (r"(?:BD\s+)?(?:LSRFortessa|FACSCanto|FACSAria|Accuri)[A-Za-z0-9 -]*", r"flow cytometer", r"CyTOF\b", r"mass cytometr"),
    "mass_spectrometer": (r"Orbitrap[A-Za-z0-9 -]*", r"Q[- ]Exactive[A-Za-z0-9 -]*", r"mass spectrometer"),
    "plate_reader": (r"plate reader", r"microplate reader"),
    # P4-hardening: 单细胞/空间捕获平台（实验设计中真正决定数据形态的仪器）
    "single_cell_capture": (r"10x\s+Genomics\s+Chromium", r"Chromium\s+(?:Next|Controller)", r"Drop[- ]?seq\b", r"Smart[- ]?seq2?\b", r"inDrops\b", r"Seq[- ]?Well\b", r"10x\s+Visium", r"Slide[- ]?seq", r"MERFISH\b", r"seqFISH\b"),
    "spatial_proteomics": (r"MIBI\b", r"CODEX\b", r"CyCIF\b", r"imaging mass cytometr", r"multiplexed ion beam"),
    "microscopy_params": (r"\b(?:63x|100x|40x|20x)\s*(?:oil|water)?\s*(?:objective|immersion)\b", r"NA\s*1\.[0-9]+", r"numerical aperture", r"(?:488|561|640|405|647|555)\s*nm\s*(?:laser|excitation)", r"sCMOS\b", r"EMCCD\b", r"PMT\b"),
}

RAW_DATA_TYPES: dict[str, tuple[str, ...]] = {
    "FASTQ": (r"FASTQ", r"\.fastq(?:\.gz)?"),
    "BAM": (r"\.bam\b", r"BAM files?"),
    "count_matrix": (r"count matrix", r"gene[- ]by[- ]cell matrix", r"expression matrix"),
    "TIFF": (r"TIFF?", r"\.tif{1,2}\b"),
    "image_stack": (r"image stack", r"z[- ]stack", r"time[- ]lapse stack"),
    "FCS": (r"\.fcs\b", r"FCS files?"),
    "mzML": (r"mzML",),
    "PDB": (r"PDB file", r"\.pdb\b"),
}

REPOSITORY_PATTERNS: tuple[tuple[str, str, str], ...] = (
    ("GEO", r"\bGSE\d{3,}\b", "https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc={id}"),
    ("SRA", r"\b(?:SRP|SRX|SRS|SRR)\d{3,}\b", "https://www.ncbi.nlm.nih.gov/sra/?term={id}"),
    ("BioProject", r"\bPRJ(?:NA|EB|DB)\d{3,}\b", "https://www.ncbi.nlm.nih.gov/bioproject/{id}"),
    ("ArrayExpress", r"\bE-MTAB-\d+\b", "https://www.ebi.ac.uk/biostudies/arrayexpress/studies/{id}"),
    ("PRIDE", r"\bPXD\d{4,}\b", "https://www.ebi.ac.uk/pride/archive/projects/{id}"),
    ("PDB", r"\bPDB(?:\s+ID)?[:\s]+([0-9][A-Za-z0-9]{3})\b", "https://www.rcsb.org/structure/{id}"),
)

URL_RE = re.compile(r"https?://[^\s)\]>\"']+")
FIG_RE = re.compile(r"\b(?:Fig(?:ure)?\.?|Extended Data Fig(?:ure)?\.?)\s*(S?\d+[A-Za-z]?)", re.I)
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9])")

PURPOSE_CUES = (r"to test whether", r"to determine whether", r"to investigate whether", r"to examine whether", r"to assess whether", r"to evaluate whether", r"to address whether", r"we asked whether", r"we next asked")
HYPOTHESIS_CUES = (r"we hypothesi[sz]ed", r"we predicted", r"we reasoned that", r"we expected", r"if .*? then")
RESULT_CUES = (r"we found that", r"we observed that", r"we show that", r"we showed that", r"we demonstrate", r"we demonstrated", r"revealed that", r"resulted in")
CLAIM_CUES = (r"these results suggest", r"these data suggest", r"we conclude", r"indicat(?:e|es|ed) that", r"support(?:s|ed)? the", r"demonstrat(?:e|es|ed) that")
QUESTION_CUES = (r"we sought to", r"we aimed to", r"our goal was", r"we investigated", r"whether ")
TRANSITION_CUES = (r"we next", r"we then", r"to further", r"to test this", r"to address this", r"to determine whether", r"to validate")

# ------------------------------- helpers -----------------------------------


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def normalize_space(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def split_sentences(text: str) -> list[str]:
    text = normalize_space(text)
    if not text:
        return []
    return [s.strip() for s in SENTENCE_SPLIT_RE.split(text) if len(s.strip()) >= 20]


def evidence_obj(source: str, snippet: str, kind: str, locator: str = "") -> dict[str, Any]:
    return {
        "source": source,
        "locator": locator,
        "snippet": normalize_space(snippet)[:1200],
        "evidence_kind": kind,
    }


def sentence_hits(sentences: Iterable[str], cues: Iterable[str], max_hits: int = 12) -> list[str]:
    out: list[str] = []
    for s in sentences:
        if any(re.search(c, s, re.I) for c in cues):
            out.append(s)
            if len(out) >= max_hits:
                break
    return out


def taxonomy_hits(text: str, taxonomy: dict[str, tuple[str, ...]]) -> list[str]:
    return [name for name, pats in taxonomy.items() if any(re.search(p, text, re.I) for p in pats)]


def unique(items: Iterable[Any]) -> list[Any]:
    out: list[Any] = []
    seen: set[str] = set()
    for item in items:
        key = json.dumps(item, sort_keys=True, ensure_ascii=False) if not isinstance(item, str) else item
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


def source_locations(text: str) -> list[str]:
    figs = [f"Figure {m.group(1)}" for m in FIG_RE.finditer(text)]
    return unique(figs)


def nearby_context(text: str, start: int, end: int, radius: int = 1100) -> str:
    return normalize_space(text[max(0, start-radius):min(len(text), end+radius)])


def find_cued_sentences(text: str, cues: Iterable[str], max_hits: int = 8) -> list[str]:
    return sentence_hits(split_sentences(text), cues, max_hits=max_hits)


def make_semantic_field(candidates: list[str], source: str, field_name: str) -> dict[str, Any]:
    ev = [evidence_obj(source, s, f"candidate_{field_name}") for s in candidates[:4]]
    return {
        "value": "",
        "status": "AUTO_EXTRACTED",
        "candidate_evidence": ev,
        "source_evidence": [],
        "not_applicable": False,
    }


def extract_typed_doses(text: str, sid: str) -> list[dict[str, Any]]:
    """Extract concentration-like quantities without confusing spatial nm with nM.

    Unit case is scientifically meaningful here: `nM` is nanomolar, `nm` is nanometres.
    We therefore do not run the concentration-unit parser case-insensitively.
    """
    rx = re.compile(r"\b(?P<value>\d+(?:\.\d+)?)\s*(?P<unit>pM|nM|uM|µM|μM|mM|M|ng/mL|ug/mL|µg/mL|mg/mL)\b")
    out = []
    for m in rx.finditer(text):
        out.append({
            "raw": normalize_space(m.group(0)),
            "value": float(m.group("value")),
            "unit": m.group("unit"),
            "semantic_type": "concentration",
            "status": "AUTO_EXTRACTED",
            "source_evidence": evidence_obj(sid, nearby_context(text, m.start(), m.end(), 180), "typed_quantity:concentration"),
        })
    return unique(out)[:20]


def extract_typed_timepoints(text: str, sid: str) -> list[dict[str, Any]]:
    """Extract time quantities while rejecting 2D/3D dimensionality tokens."""
    token = re.compile(
        r"\b(?P<value>\d+(?:\.\d+)?)\s*(?P<unit>s|sec|secs|second|seconds|min|mins|minute|minutes|h|hr|hrs|hour|hours|d|day|days|week|weeks)\b"
    )
    out = []
    for m in token.finditer(text):
        raw = m.group(0)
        # Do not accept uppercase D as days; it is commonly 2D/3D dimensionality.
        if raw.endswith("D"):
            continue
        out.append({
            "raw": normalize_space(raw),
            "value": float(m.group("value")),
            "unit": m.group("unit"),
            "semantic_type": "time",
            "status": "AUTO_EXTRACTED",
            "source_evidence": evidence_obj(sid, nearby_context(text, m.start(), m.end(), 180), "typed_quantity:time"),
        })
    return unique(out)[:20]


def experiment_candidate_score(types: list[str], modalities: list[str], purpose: list[str], results: list[str], claims: list[str], transitions: list[str], fig: str) -> int:
    score = 0
    score += 2 if purpose else 0
    score += 2 if results else 0
    score += 1 if claims else 0
    score += 1 if transitions else 0
    score += 1 if modalities else 0
    score += 1 if any(t in {"knockout", "knockdown", "overexpression", "mutation", "drug_treatment", "dose_response", "time_course", "rescue", "inhibitor", "activator"} for t in types) else 0
    score += 1 if fig else 0
    return score

# --------------------------- deterministic extraction ----------------------


def load_sources(paths: list[str]) -> tuple[list[dict[str, Any]], list[tuple[str, str]]]:
    manifest: list[dict[str, Any]] = []
    texts: list[tuple[str, str]] = []
    for i, raw in enumerate(paths, 1):
        p = Path(raw)
        data = p.read_bytes()
        text = data.decode("utf-8", errors="replace")
        sid = f"SRC_{i:02d}"
        manifest.append({
            "source_id": sid,
            "name": p.name,
            "path": str(p.resolve()),
            "sha256": sha256_bytes(data),
            "kind": "supplement" if re.search(r"supp|extended", p.name, re.I) else "paper_text",
        })
        texts.append((sid, text))
    return manifest, texts


def extract_questions(texts: list[tuple[str, str]]) -> dict[str, Any]:
    big, hyp, op = [], [], []
    for sid, text in texts:
        sents = split_sentences(text)
        for s in sentence_hits(sents, QUESTION_CUES, 10):
            big.append(evidence_obj(sid, s, "question_candidate"))
        for s in sentence_hits(sents, HYPOTHESIS_CUES, 10):
            hyp.append(evidence_obj(sid, s, "hypothesis_candidate"))
        for s in sentence_hits(sents, PURPOSE_CUES, 10):
            op.append(evidence_obj(sid, s, "operational_question_candidate"))
    return {
        "big_question": {"value": "", "status": "REVIEW_REQUIRED", "candidate_evidence": unique(big)[:10]},
        "specific_hypotheses": [],
        "hypothesis_candidates": unique(hyp)[:10],
        "operational_questions": [],
        "operational_question_candidates": unique(op)[:10],
    }


def experiment_candidates(texts: list[tuple[str, str]]) -> list[dict[str, Any]]:
    cards: list[dict[str, Any]] = []
    seen_key: set[str] = set()
    idx = 0
    for sid, text in texts:
        fig_matches = list(FIG_RE.finditer(text))
        # Figure-centered cards are high precision for Results text / legends.
        for m in fig_matches:
            fig = f"Figure {m.group(1)}"
            key = f"{sid}|{fig}"
            if key in seen_key:
                continue
            seen_key.add(key)
            ctx = nearby_context(text, m.start(), m.end())
            idx += 1
            cards.append(build_experiment_card(idx, sid, fig, ctx))

        # Transition-centered experiments recover studies without explicit figure refs.
        for tm in re.finditer(r"\b(?:We next|We then|To further|To test this|To address this|To determine whether)\b", text, re.I):
            ctx = nearby_context(text, tm.start(), tm.end(), radius=850)
            locs = source_locations(ctx)
            fig = locs[0] if locs else ""
            key = f"{sid}|TRANSITION|{normalize_space(ctx)[:160]}"
            if key in seen_key:
                continue
            seen_key.add(key)
            idx += 1
            cards.append(build_experiment_card(idx, sid, fig, ctx))

    # If nothing found, create one paper-level review card rather than silently pretending no experiments exist.
    if not cards:
        for sid, text in texts[:1]:
            idx += 1
            cards.append(build_experiment_card(idx, sid, "", normalize_space(text[:3500])))
    return cards


def build_experiment_card(idx: int, sid: str, fig: str, ctx: str) -> dict[str, Any]:
    types = taxonomy_hits(ctx, EXPERIMENT_TYPES)
    modalities = taxonomy_hits(ctx, MEASUREMENT_MODALITIES)
    processing = taxonomy_hits(ctx, PROCESSING_STEPS)
    raw_types = taxonomy_hits(ctx, RAW_DATA_TYPES)
    instruments = extract_instruments(ctx, sid)
    stats = extract_statistics(ctx, sid)
    purpose = find_cued_sentences(ctx, PURPOSE_CUES, 5)
    hypotheses = find_cued_sentences(ctx, HYPOTHESIS_CUES, 5)
    results = find_cued_sentences(ctx, RESULT_CUES, 6)
    claims = find_cued_sentences(ctx, CLAIM_CUES, 6)
    transitions = find_cued_sentences(ctx, TRANSITION_CUES, 5)
    doses = extract_typed_doses(ctx, sid)
    times = extract_typed_timepoints(ctx, sid)
    # P3.1: 长度量（成像尺度）——大小写敏感：只匹配小写 nm/um，绝不匹配 nM 浓度
    lengths = [{"raw": m.group(0), "value": float(m.group(1)), "unit": m.group(2), "semantic_type": "length"}
               for m in re.finditer(r"\b(\d+(?:\.\d+)?)\s*(nm|um|µm|μm|mm|cm)\b", ctx)][:10]
    controls = unique(re.findall(r"\b(?:positive control|negative control|vehicle control|mock control|non[- ]targeting control|untreated control)\b", ctx, re.I))[:12]
    candidate_score = experiment_candidate_score(types, modalities, purpose, results, claims, transitions, fig)
    return {
        "experiment_id": f"EXP_{idx:03d}",
        "node_kind": "EXPERIMENT_CANDIDATE",
        "major_experiment": False,
        "major_candidate": candidate_score >= 4,
        "major_candidate_score": candidate_score,
        "source_locations": [x for x in [fig] if x],
        "source_evidence": [evidence_obj(sid, ctx, "experiment_context", fig)],
        "experiment_type": types,
        "experiment_type_status": "AUTO_EXTRACTED",
        "scientific_purpose": make_semantic_field(purpose, sid, "scientific_purpose"),
        "reason_for_experiment": make_semantic_field(transitions or purpose, sid, "reason_for_experiment"),
        "previous_uncertainty": make_semantic_field([], sid, "previous_uncertainty"),
        "hypothesis": make_semantic_field(hypotheses, sid, "hypothesis"),
        "design": {
            "biological_system": [],
            "perturbations": [t for t in types if t in {"knockout","knockdown","overexpression","mutation","drug_treatment","rescue","inhibitor","activator","environmental_perturbation"}],
            "groups": extract_groups(ctx, sid),
            "control_roles": classify_control_roles(ctx),
            "experimental_units": extract_experimental_units(ctx),
            "primary_comparison": extract_primary_comparison(ctx),
            "cell_types": [],
            "doses": doses,
            "timepoints": times,
            "lengths": lengths,   # P3.1: 长度（成像尺度）单独分桶，不混入 dose
            "controls": controls,
            "status": "AUTO_EXTRACTED",
        },
        "measurement": {
            "modalities": modalities,
            "variables": [],
            "status": "AUTO_EXTRACTED",
        },
        "instruments": instruments,
        "instrument_status": "AUTO_EXTRACTED" if instruments else "NOT_STATED",
        "raw_data_types": raw_types,
        "data_processing": processing,
        "analysis_methods": processing,
        "analysis_typing_status": "AUTO_EXTRACTED",
        "statistics": stats,
        "result": make_semantic_field(results, sid, "result"),
        "authors_interpretation": make_semantic_field(claims, sid, "authors_interpretation"),
        "what_it_proves": make_semantic_field([], sid, "what_it_proves"),
        "what_it_does_not_prove": make_semantic_field([], sid, "what_it_does_not_prove"),
        "next_question_created": make_semantic_field([], sid, "next_question_created"),
        "data_asset_refs": [],
        "review_status": "AUTO_EXTRACTED",
    }


# -------------------- P5: Experimental Design Reconstruction --------------------
# 目标：从"发现实验存在"升级到"重建实验怎么设计和执行"。
# 五个 extractor：Group / Control-role / Experimental-unit / Factor-context / Comparison。
CONTROL_ROLE_PATTERNS: dict[str, tuple[str, ...]] = {
    "wildtype": (r"\bWT\b", r"wild[- ]type", r"unperturbed", r"untreated control", r"untransduced"),
    "vehicle": (r"vehicle", r"DMSO control", r"solvent control", r"carrier"),
    "scrambled": (r"scrambled", r"non[- ]targeting", r"non[- ]targeting control", r"safe[- ]targeting", r"nontargeting"),
    "mock": (r"mock", r"mock[- ]transfected", r"empty vector", r"empty[- ]plasmid"),
    "rescue": (r"rescue", r"re[- ]expression", r"complementation"),
    "negative_control": (r"negative control",),
    "positive_control": (r"positive control",),
}

COMPARISON_RE = re.compile(
    r"\b([A-Z][A-Za-z0-9_-]+(?: [A-Za-z0-9_-]+){0,3})"
    r"[^.]{0,40}?"
    r"(?:vs\.?|versus|compared with|compared to|relative to|as compared with)"
    r"\s+([A-Za-z][A-Za-z0-9_-]+(?: [A-Za-z0-9_-]+){0,3})\b"
)

UNIT_RE = re.compile(r"\bn\s*=\s*(\d+)\s+([a-z][a-z]+(?:\s+[a-z]+){0,2})\b", re.I)


def extract_groups(ctx: str, sid: str) -> list[dict[str, Any]]:
    """Group extractor：谁和谁比较（numerator / denominator）。"""
    out: list[dict[str, Any]] = []
    for m in COMPARISON_RE.finditer(ctx):
        out.append({"numerator": m.group(1), "denominator": m.group(2),
                    "source_evidence": evidence_obj(sid, nearby_context(ctx, m.start(), m.end(), 200), "comparison")})
    return unique(out)[:10]


def classify_control_roles(ctx: str) -> list[dict[str, Any]]:
    """Control-role classifier：WT / vehicle / scrambled / mock / rescue 的角色。"""
    roles: list[dict[str, Any]] = []
    for role, pats in CONTROL_ROLE_PATTERNS.items():
        for p in pats:
            m = re.search(p, ctx, re.I)
            if m:
                roles.append({"role": role, "matched": normalize_space(m.group(0))})
                break
    return roles


def extract_experimental_units(ctx: str) -> list[dict[str, Any]]:
    """Experimental-unit extractor：n=500 cells 与 n=3 mice 必须分开（防伪独立）。"""
    out: list[dict[str, Any]] = []
    for m in UNIT_RE.finditer(ctx):
        unit = normalize_space(m.group(2))
        if any(k in unit for k in ("cell", "cells", "nuclei", "clusters")):
            level = "cells"
        elif any(k in unit for k in ("mice", "mouse", "animals", "rats")):
            level = "animals"
        elif any(k in unit for k in ("patients", "subjects", "donors")):
            level = "patients"
        else:
            level = "other"
        out.append({"n": int(m.group(1)), "unit": unit, "level": level})
    return unique(out)[:10]


def extract_primary_comparison(ctx: str) -> dict[str, Any]:
    """Comparison extractor：主比较（第一个 comparison 作为 primary）。"""
    m = COMPARISON_RE.search(ctx)
    if not m:
        return {"present": False}
    return {"present": True, "numerator": m.group(1), "denominator": m.group(2)}


def design_completeness(exp: dict[str, Any]) -> dict[str, Any]:
    """Experiment Design Completeness Matrix（UNKNOWN != NOT_PRESENT）。"""
    d = exp.get("design", {})
    checks: dict[str, Any] = {
        "purpose": semantic_field_complete(exp.get("scientific_purpose", {})),
        "experimental_unit": bool(d.get("experimental_units")),
        "intervention": bool(d.get("perturbations")),
        "groups": bool(d.get("groups")),
        "controls": bool(d.get("controls") or d.get("control_roles")),
        "context": bool(d.get("doses") or d.get("timepoints") or d.get("cell_types")),
        "measurement": bool(exp.get("measurement", {}).get("modalities")),
        "replication": bool(exp.get("statistics", {}).get("unit_of_analysis")),
        "statistics": bool(exp.get("statistics", {}).get("tests")),
    }
    required_keys = ("purpose", "experimental_unit", "intervention", "groups", "controls",
                     "context", "measurement", "replication", "statistics")
    missing = [k for k in required_keys if not checks[k]]
    return {"complete": not missing, "checks": checks, "missing": missing,
            "n_components": len(required_keys), "n_complete": len(required_keys) - len(missing)}


def extract_instruments(text: str, sid: str) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for kind, pats in INSTRUMENT_PATTERNS.items():
        for p in pats:
            for m in re.finditer(p, text, re.I):
                out.append({
                    "instrument_type": kind,
                    "reported_name": normalize_space(m.group(0)),
                    "source_evidence": evidence_obj(sid, nearby_context(text, m.start(), m.end(), 220), "instrument"),
                    "status": "EXTRACTED_REVIEW_REQUIRED",
                })
    return unique(out)[:20]


def extract_statistics(text: str, sid: str) -> dict[str, Any]:
    tests: list[dict[str, Any]] = []
    for name, pats in STAT_TESTS.items():
        for p in pats:
            m = re.search(p, text, re.I)
            if m:
                tests.append({"name": name, "source_evidence": evidence_obj(sid, nearby_context(text, m.start(), m.end(), 220), "statistical_test")})
                break
    mt = []
    for name, pats in MULTIPLE_TESTING.items():
        for p in pats:
            m = re.search(p, text, re.I)
            if m:
                mt.append({"method": name, "source_evidence": evidence_obj(sid, nearby_context(text, m.start(), m.end(), 220), "multiple_testing")})
                break
    n_values = unique(re.findall(r"\bn\s*=\s*\d+\b", text, re.I))[:20]
    unit_hints = [u for u in ("cells", "mice", "animals", "patients", "donors", "subjects", "independent experiments", "biological replicates") if re.search(rf"\b{re.escape(u)}\b", text, re.I)]
    uncertainty = [u for u in ("SD", "SEM", "confidence interval", "credible interval") if re.search(rf"\b{re.escape(u)}\b", text, re.I)]
    # P4-hardening: effect size + pseudoreplication 线索 + 盲法/随机化（实验设计统计质量）
    effect_size = [e for e in ("Cohen'?s? d", "log2 fold change", "fold change", "effect size", "Hedges") if re.search(rf"\b{re.escape(e)}\b", text, re.I)]
    pseudorep = [p for p in ("technical replicate", "wells", "cells from one", "single batch", "pseudoreplicat") if re.search(rf"\b{re.escape(p)}\b", text, re.I)]
    design_quality = [d for d in ("randomized", "blinded", "double[- ]blind", "matched", "balanced") if re.search(rf"\b{re.escape(d)}\b", text, re.I)]
    return {
        "unit_of_analysis": unique(unit_hints),
        "n_candidates": n_values,
        "tests": unique(tests),
        "multiple_testing": unique(mt),
        "uncertainty_reporting": uncertainty,
        "effect_size_reporting": unique(effect_size),
        "pseudoreplication_risks": unique(pseudorep),
        "design_quality": unique(design_quality),
        "effect_size_reported": bool(re.search(r"effect size|Cohen'?s d|odds ratio|hazard ratio", text, re.I)),
        "status": "REVIEW_REQUIRED",
    }


def extract_assets(texts: list[tuple[str, str]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    data: list[dict[str, Any]] = []
    code: list[dict[str, Any]] = []
    provenance_evidence: list[dict[str, Any]] = []
    counter = 0
    for sid, text in texts:
        for repo, rx, template in REPOSITORY_PATTERNS:
            for m in re.finditer(rx, text, re.I):
                raw_id = m.group(1) if m.lastindex else m.group(0)
                counter += 1
                data.append({
                    "asset_id": f"DATA_{counter:03d}",
                    "repository": repo,
                    "accession": raw_id,
                    "canonical_url": template.format(id=raw_id),
                    "data_type": "",
                    "levels": [],
                    "role": "UNRESOLVED",
                    "accessibility": "UNVERIFIED",
                    "experiment_refs": [],
                    "contains_withheld_truth": False,
                    "source_evidence": evidence_obj(sid, nearby_context(text, m.start(), m.end(), 300), "repository_accession"),
                })
        for m in URL_RE.finditer(text):
            url = m.group(0).rstrip(".,;")
            low = url.lower()
            ev = evidence_obj(sid, nearby_context(text, m.start(), m.end(), 260), "url")
            if "github.com" in low or "gitlab.com" in low:
                code.append({"repository": "GitHub" if "github.com" in low else "GitLab", "url": url, "analysis": [], "accessibility": "UNVERIFIED", "source_evidence": ev})
            elif any(x in low for x in ("zenodo", "figshare", "dryad", "osf.io", "biostudies", "ncbi.nlm.nih.gov/geo", "ebi.ac.uk/pride")):
                counter += 1
                data.append({"asset_id": f"DATA_{counter:03d}", "repository": "URL", "accession": "", "canonical_url": url, "data_type": "", "levels": [], "role": "UNRESOLVED", "accessibility": "UNVERIFIED", "experiment_refs": [], "contains_withheld_truth": False, "source_evidence": ev})
        for cue in (r"Data Availability", r"Code Availability", r"data (?:are|is) available", r"code (?:is|are) available", r"deposited (?:in|at)"):
            for m in re.finditer(cue, text, re.I):
                provenance_evidence.append(evidence_obj(sid, nearby_context(text, m.start(), m.end(), 550), "availability_statement"))
    # de-duplicate by repository/accession/url
    dedup_data, seen = [], set()
    for a in data:
        key = (a["repository"], a["accession"], a["canonical_url"])
        if key not in seen:
            seen.add(key); dedup_data.append(a)
    dedup_code, seen = [], set()
    for a in code:
        key = a["url"]
        if key not in seen:
            seen.add(key); dedup_code.append(a)
    search_state = {
        "searched": False,
        "status": "REVIEW_REQUIRED",
        "availability_statement_evidence": unique(provenance_evidence),
        "no_public_data_found": False,
        "search_notes": "",
    }
    return dedup_data, dedup_code, search_state


def extract_global_pipeline(texts: list[tuple[str, str]]) -> list[dict[str, Any]]:
    found: list[tuple[int, str, str, str]] = []
    for sid, text in texts:
        for op, pats in PROCESSING_STEPS.items():
            first = None
            matched = ""
            for p in pats:
                m = re.search(p, text, re.I)
                if m and (first is None or m.start() < first):
                    first, matched = m.start(), m.group(0)
            if first is not None:
                found.append((first, sid, op, matched))
    found.sort(key=lambda x: x[0])
    return [
        {"step": i, "operation": op, "input": "", "output": "", "status": "REVIEW_REQUIRED",
         "source_evidence": evidence_obj(sid, match, "analysis_operation")}
        for i, (_, sid, op, match) in enumerate(unique(found), 1)
    ]


def extract_claims(texts: list[tuple[str, str]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    idx = 0
    for sid, text in texts:
        for s in find_cued_sentences(text, CLAIM_CUES + RESULT_CUES, 20):
            idx += 1
            claim_type = "mechanistic" if re.search(r"mechanis|required for|mediated by|through", s, re.I) else "descriptive"
            out.append({
                "claim_id": f"CLM_{idx:03d}",
                "claim": s,
                "claim_type": claim_type,
                "experiment_refs": [],
                "validation_refs": [],
                "source_evidence": evidence_obj(sid, s, "claim"),
                "status": "REVIEW_REQUIRED",
            })
    return out


def initial_chain(experiments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return an empty chain until major experiments are semantically selected.

    Auto-linking every figure mention created a false impression that the paper trajectory
    had been understood. The reviewer must first promote/merge major experiments and then
    reconstruct the scientific dependency chain.
    """
    return []


def build_research_map(source_paths: list[str], paper_id: str = "") -> dict[str, Any]:
    manifest, texts = load_sources(source_paths)
    experiments = experiment_candidates(texts)
    data_assets, code_assets, provenance = extract_assets(texts)
    m = {
        "schema_version": SCHEMA_VERSION,
        "paper_id": paper_id or Path(source_paths[0]).stem,
        "status": "DRAFT_REVIEW_REQUIRED",
        "sources": manifest,
        "scientific_questions": extract_questions(texts),
        "experiments": experiments,
        "analysis_pipelines": extract_global_pipeline(texts),
        "statistics_summary": aggregate_statistics(experiments),
        "data_assets": data_assets,
        "code_assets": code_assets,
        "data_provenance_search": provenance,
        "claims": extract_claims(texts),
        "experimental_chain": initial_chain(experiments),
        "review_metadata": {
            "reviewed_by": "",
            "reviewed_at": "",
            "notes": "",
        },
    }
    m["completeness"] = validate_research_map(m, strict=False)
    m["completeness"]["artifact_state"] = "DRAFT_ONLY_DO_NOT_USE_AS_STRICT_VALIDATION"
    return m


def aggregate_statistics(experiments: list[dict[str, Any]]) -> dict[str, Any]:
    tests, units, mt, ns = [], [], [], []
    for e in experiments:
        s = e.get("statistics", {})
        tests.extend(x.get("name") for x in s.get("tests", []) if x.get("name"))
        units.extend(s.get("unit_of_analysis", []))
        mt.extend(x.get("method") for x in s.get("multiple_testing", []) if x.get("method"))
        ns.extend(s.get("n_candidates", []))
    return {"tests": unique(tests), "units_of_analysis": unique(units), "multiple_testing": unique(mt), "n_candidates": unique(ns), "status": "REVIEW_REQUIRED"}

# ------------------------------- validation --------------------------------


def semantic_field_complete(field: Any) -> bool:
    if not isinstance(field, dict):
        return False
    if field.get("not_applicable"):
        return True
    status = field.get("status")
    if status == "NOT_STATED":
        return True
    value = str(field.get("value", "")).strip()
    if not value or status not in {"AGENT_REVIEWED", "VERIFIED"}:
        return False
    # Reject obvious placeholders that merely restate bookkeeping text.
    if re.search(r"^(secondary experiment|reviewed .* for EXP_|placeholder|tbd|todo)\b", value, re.I):
        return False
    return bool(field.get("source_evidence") or field.get("candidate_evidence"))


def _semantic_tokens(text: str) -> set[str]:
    stop = {"the","a","an","is","are","was","were","to","of","and","or","that","this","it","for","in","on","with","by","not","does","do","did","prove","proves","support","supports"}
    toks = re.findall(r"[A-Za-z0-9_-]+", text.lower())
    return {t for t in toks if len(t) > 2 and t not in stop}


def proof_boundary_overlap(proves: Any, does_not: Any) -> float:
    if not isinstance(proves, dict) or not isinstance(does_not, dict):
        return 0.0
    a = _semantic_tokens(str(proves.get("value", "")))
    b = _semantic_tokens(str(does_not.get("value", "")))
    if not a or not b:
        return 0.0
    return len(a & b) / max(1, len(a | b))


def validate_research_map(m: dict[str, Any], strict: bool = True) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    checks: dict[str, Any] = {}

    sources = m.get("sources", [])
    checks["sources_present"] = bool(sources)
    if not sources:
        errors.append("NO_SOURCES")

    q = m.get("scientific_questions", {})
    q_big = q.get("big_question", {})
    checks["scientific_question_present"] = bool(q_big.get("value") or q_big.get("candidate_evidence"))
    if not checks["scientific_question_present"]:
        errors.append("NO_SCIENTIFIC_QUESTION_EVIDENCE")
    if strict and not (str(q_big.get("value", "")).strip() and q_big.get("status") in {"AGENT_REVIEWED", "VERIFIED"}):
        errors.append("BIG_QUESTION_NOT_REVIEWED")

    exps = m.get("experiments", [])
    checks["experiments_present"] = bool(exps)
    if not exps:
        errors.append("NO_EXPERIMENTS")

    major = [e for e in exps if e.get("major_experiment") is True]
    checks["major_experiments_selected"] = len(major)
    if strict and not major:
        errors.append("NO_MAJOR_EXPERIMENTS_SELECTED")
    missing_semantic: list[str] = []
    for e in major:
        eid = e.get("experiment_id", "UNKNOWN")
        if not e.get("source_evidence"):
            errors.append(f"{eid}:NO_SOURCE_EVIDENCE")
        if strict:
            for key in ("scientific_purpose", "reason_for_experiment", "previous_uncertainty", "hypothesis", "result", "authors_interpretation", "what_it_proves", "what_it_does_not_prove", "next_question_created"):
                if not semantic_field_complete(e.get(key)):
                    missing_semantic.append(f"{eid}:{key}")
            if not e.get("experiment_type"):
                warnings.append(f"{eid}:EXPERIMENT_TYPE_EMPTY")
            meas = e.get("measurement", {})
            if not meas.get("modalities") and not meas.get("variables"):
                errors.append(f"{eid}:MEASUREMENT_UNRESOLVED")
            if e.get("experiment_type_status") not in {"AGENT_REVIEWED", "VERIFIED", "NOT_STATED"}:
                errors.append(f"{eid}:EXPERIMENT_TYPE_NOT_REVIEWED")
            if e.get("design", {}).get("status") not in {"AGENT_REVIEWED", "VERIFIED", "NOT_STATED"}:
                errors.append(f"{eid}:DESIGN_NOT_REVIEWED")
            if meas.get("status") not in {"AGENT_REVIEWED", "VERIFIED", "NOT_STATED"}:
                errors.append(f"{eid}:MEASUREMENT_TYPING_NOT_REVIEWED")
            if e.get("statistics", {}).get("status") not in {"AGENT_REVIEWED", "VERIFIED", "NOT_STATED"}:
                errors.append(f"{eid}:STATISTICS_NOT_REVIEWED")
            if e.get("analysis_typing_status") not in {"AGENT_REVIEWED", "VERIFIED", "NOT_STATED"}:
                errors.append(f"{eid}:ANALYSIS_TYPING_NOT_REVIEWED")
            if e.get("instrument_status") not in {"AGENT_REVIEWED", "VERIFIED", "NOT_STATED"}:
                errors.append(f"{eid}:INSTRUMENT_TYPING_NOT_REVIEWED")
            if e.get("review_status") not in {"AGENT_REVIEWED", "VERIFIED"}:
                errors.append(f"{eid}:EXPERIMENT_NOT_REVIEWED")
            if e.get("review_status") == "VERIFIED":
                for key in ("scientific_purpose", "reason_for_experiment", "previous_uncertainty", "hypothesis", "result", "authors_interpretation", "what_it_proves", "what_it_does_not_prove", "next_question_created"):
                    field = e.get(key, {})
                    if isinstance(field, dict) and not field.get("not_applicable") and field.get("status") not in {"VERIFIED", "NOT_STATED"}:
                        errors.append(f"{eid}:VERIFIED_EXPERIMENT_HAS_UNVERIFIED_FIELD:{key}")
            overlap = proof_boundary_overlap(e.get("what_it_proves"), e.get("what_it_does_not_prove"))
            if overlap >= 0.55:
                errors.append(f"{eid}:PROOF_BOUNDARY_OVERLAP:{overlap:.2f}")
            for qname in ("doses", "timepoints"):
                for q in e.get("design", {}).get(qname, []):
                    if not isinstance(q, dict) or q.get("semantic_type") not in {"concentration", "time"}:
                        errors.append(f"{eid}:UNTYPED_QUANTITY:{qname}")
    if strict and missing_semantic:
        errors.extend(f"SEMANTIC_FIELD_UNRESOLVED:{x}" for x in missing_semantic)
    checks["major_experiment_semantics_complete"] = (not missing_semantic) if strict else None

    chain = m.get("experimental_chain", [])
    checks["trajectory_present"] = bool(chain)
    if strict and major and len(chain) < 1:
        errors.append("EXPERIMENTAL_CHAIN_MISSING")
    if strict:
        major_ids = {e.get("experiment_id") for e in major}
        chain_unreviewed = [x.get("step_id", "?") for x in chain if x.get("status") not in {"AGENT_REVIEWED", "VERIFIED"}]
        if chain_unreviewed:
            errors.append("EXPERIMENTAL_CHAIN_UNREVIEWED:" + ",".join(chain_unreviewed))
        for x in chain:
            if not x.get("experiment_ref") or not x.get("action"):
                errors.append(f"{x.get('step_id','?')}:CHAIN_ACTION_MISSING")
            elif x.get("experiment_ref") not in major_ids:
                errors.append(f"{x.get('step_id','?')}:CHAIN_REF_NOT_MAJOR:{x.get('experiment_ref')}")
    checks["trajectory_reviewed"] = not any("CHAIN" in e or "EXPERIMENTAL_CHAIN_UNREVIEWED" in e for e in errors)
    # P4-hardening #2: trajectory 压缩检查——evidence nodes ≠ scientific states
    # 1) placeholder action（"step R00X" 等）不算真 trajectory
    for x in chain:
        action = str(x.get("action", "")).strip()
        if action.startswith("step ") and re.match(r"^step R?0?\d+$", action, re.I):
            errors.append(f"{x.get('step_id','?')}:CHAIN_ACTION_PLACEHOLDER")
            break
    # 2) 超过 15 个 step 警告（evidence node 链未压缩成 scientific states）
    if len(chain) > 15:
        warnings.append(f"TRAJECTORY_OVEREXPANDED:{len(chain)} steps > 15 — compress to scientific decision states")
    checks["trajectory_compressed"] = len(chain) <= 15

    prov = m.get("data_provenance_search", {})
    checks["data_provenance_search_recorded"] = bool(prov)
    if strict:
        if not prov.get("searched"):
            errors.append("DATA_PROVENANCE_SEARCH_NOT_PERFORMED")
        if not m.get("data_assets") and not prov.get("no_public_data_found"):
            errors.append("DATA_PROVENANCE_UNRESOLVED")
        valid_exp_ids = {e.get("experiment_id") for e in exps}
        for a in m.get("data_assets", []):
            if a.get("role", "UNRESOLVED") not in DATA_ASSET_ROLES or a.get("role", "UNRESOLVED") == "UNRESOLVED":
                errors.append(f"{a.get('asset_id','DATA_UNKNOWN')}:DATA_ASSET_ROLE_UNRESOLVED")
            for ref in a.get("experiment_refs", []):
                if ref not in valid_exp_ids:
                    errors.append(f"{a.get('asset_id','DATA_UNKNOWN')}:INVALID_EXPERIMENT_REF:{ref}")
    else:
        if not prov.get("searched"):
            warnings.append("DATA_PROVENANCE_SEARCH_REQUIRED_BEFORE_MINING")

    # Analysis/statistics can genuinely be absent, but absence must be explicitly resolved.
    if strict:
        if not m.get("analysis_pipelines") and not m.get("analysis_pipeline_not_recoverable", False):
            errors.append("ANALYSIS_PIPELINE_UNRESOLVED")
        if not m.get("statistics_summary"):
            errors.append("STATISTICS_NOT_ASSESSED")

    checks["source_provenance_complete"] = all(s.get("sha256") and s.get("name") for s in sources)
    if not checks["source_provenance_complete"]:
        errors.append("SOURCE_PROVENANCE_INCOMPLETE")

    complete = not errors
    return {
        "strict": strict,
        "complete": complete,
        "errors": unique(errors),
        "warnings": unique(warnings),
        "checks": checks,
    }


def build_review_queue(m: dict[str, Any]) -> list[dict[str, Any]]:
    q: list[dict[str, Any]] = []
    bq = m.get("scientific_questions", {}).get("big_question", {})
    if not semantic_field_complete(bq):
        q.append({"object": "scientific_questions.big_question", "task": "State the paper's big scientific question, add source evidence, and set status=AGENT_REVIEWED."})

    q.append({
        "object": "experiments.major_selection",
        "task": "Review experiment candidates. Merge duplicates/panels where needed, promote only true major experiments with major_experiment=true, and leave mere evidence nodes unpromoted. Reconstruct the experimental chain using promoted EXP ids only.",
        "suggested_major_candidates": [e["experiment_id"] for e in m.get("experiments", []) if e.get("major_candidate")],
    })

    for e in m.get("experiments", []):
        eid = e.get("experiment_id")
        if not e.get("major_candidate") and not e.get("major_experiment"):
            continue
        for key in ("scientific_purpose", "reason_for_experiment", "previous_uncertainty", "hypothesis", "result", "authors_interpretation", "what_it_proves", "what_it_does_not_prove", "next_question_created"):
            f = e.get(key, {})
            if not semantic_field_complete(f):
                q.append({
                    "object": f"{eid}.{key}",
                    "task": f"Review {key.replace('_',' ')} for {eid}; fill source-grounded value, add source_evidence, and set status=AGENT_REVIEWED/NOT_STATED.",
                    "candidate_evidence": f.get("candidate_evidence", []),
                })
        q.append({"object": f"{eid}.scientific_typing", "task": "Confirm experiment type, design, measured variables/modalities, typed dose/time quantities, instruments, statistics/unit of analysis, data-processing/analysis steps, and whether this node is a major experiment or should be merged/demoted. Set experiment_type_status, design.status, measurement.status, instrument_status, statistics.status, and analysis_typing_status to AGENT_REVIEWED/VERIFIED/NOT_STATED as appropriate."})

    if not m.get("experimental_chain"):
        q.append({"object": "experimental_chain", "task": "Build the ordered scientific dependency chain from promoted major experiments only; record uncertainty before/after each step and set status=AGENT_REVIEWED."})
    else:
        for x in m.get("experimental_chain", []):
            q.append({"object": f"experimental_chain.{x.get('step_id')}", "task": "Verify before-state, action, evidence generated, uncertainty resolved/created, and set status=AGENT_REVIEWED."})

    if not m.get("data_provenance_search", {}).get("searched"):
        q.append({"object": "data_provenance_search", "task": "Inspect Data/Code Availability, supplements, repository accessions and linked databases. Mark searched=true and classify every DATA asset role."})
    for a in m.get("data_assets", []):
        if a.get("role", "UNRESOLVED") == "UNRESOLVED":
            q.append({"object": a.get("asset_id"), "task": "Classify data asset role as PRIMARY_GENERATED, PRIMARY_SOURCE_DATA, EXTERNAL_COVARIATE, REFERENCE_DATASET, or VALIDATION_DATA."})
    return q


def write_outputs(outdir: Path, m: dict[str, Any]) -> None:
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "research_map.json").write_text(json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")
    review = build_review_queue(m)
    (outdir / "review_queue.json").write_text(json.dumps(review, indent=2, ensure_ascii=False), encoding="utf-8")
    (outdir / "dissection_manifest.json").write_text(json.dumps(m["completeness"], indent=2, ensure_ascii=False), encoding="utf-8")

    lines = [
        "# Paper Research Map — Draft", "",
        f"- Paper ID: **{m['paper_id']}**",
        f"- Sources: **{len(m['sources'])}**",
        f"- Evidence / experiment candidates: **{len(m['experiments'])}**",
        f"- Suggested major candidates: **{sum(bool(e.get('major_candidate')) for e in m['experiments'])}**",
        f"- Confirmed major experiments: **{sum(bool(e.get('major_experiment')) for e in m['experiments'])}**",
        f"- Data assets detected: **{len(m['data_assets'])}**",
        f"- Code assets detected: **{len(m['code_assets'])}**",
        f"- Review items: **{len(review)}**", "",
        "## Important", "",
        "This is a deterministic **draft**, not a certified scientific interpretation. Auto-extracted figure/panel mentions are evidence nodes, not major experiments. Promote/merge major experiments, resolve semantic review items, then pass strict validation before opportunity mining.", "",
        "## Experiment inventory", "",
        "| Node | Major? | Suggested? | Score | Source | Types | Modalities | Review |",
        "|---|---:|---:|---:|---|---|---|---|",
    ]
    for e in m["experiments"]:
        lines.append(f"| {e['experiment_id']} | {str(bool(e.get('major_experiment')))} | {str(bool(e.get('major_candidate')))} | {e.get('major_candidate_score',0)} | {', '.join(e['source_locations']) or 'text'} | {', '.join(e['experiment_type']) or 'unresolved'} | {', '.join(e['measurement']['modalities']) or 'unresolved'} | {e['review_status']} |")
    lines += ["", "## Data provenance", "", f"Search performed: **{m['data_provenance_search']['searched']}**", ""]
    for a in m["data_assets"]:
        lines.append(f"- {a['asset_id']}: {a['repository']} {a['accession'] or a['canonical_url']}")
    (outdir / "research_map_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    prompt = """# Research Map Semantic Review Prompt\n\nReview `research_map.json` against the source paper and supplement. Do not invent missing facts. For each major experiment, resolve the scientific purpose, why it was necessary, the uncertainty before it, hypothesis, result, authors' interpretation, what it proves, what it does not prove, and what question it creates next. Reconstruct the experimental chain. Record source evidence for every substantive statement. Search/inspect Data Availability and Code Availability and record repository accessions or explicitly mark that no public data were found. Set reviewed fields to `CONFIRMED`, `NOT_STATED`, or `not_applicable: true` as appropriate. Then run strict validation.\n"""
    (outdir / "semantic_review_prompt.md").write_text(prompt, encoding="utf-8")



def validation_report(map_path: Path, strict: bool = True) -> dict[str, Any]:
    raw = map_path.read_bytes()
    m = json.loads(raw.decode("utf-8"))
    result = validate_research_map(m, strict=strict)
    import datetime as _dt
    return {
        "report_version": "1.0.0",
        "validator_schema_version": SCHEMA_VERSION,
        "validated_at_utc": _dt.datetime.now(_dt.timezone.utc).isoformat(),
        "input_path": str(map_path),
        "research_map_sha256": sha256_bytes(raw),
        "strict": strict,
        "status": "PASS" if result["complete"] else "FAIL",
        "errors": result["errors"],
        "warnings": result["warnings"],
        "checks": result["checks"],
    }

def main() -> int:
    ap = argparse.ArgumentParser(description="Compile and validate an auditable Paper Research Map")
    sub = ap.add_subparsers(dest="cmd", required=True)

    ex = sub.add_parser("extract", help="Deterministic pre-extraction from paper/supplement text")
    ex.add_argument("--text", nargs="+", required=True)
    ex.add_argument("--paper-id", default="")
    ex.add_argument("--out", required=True)

    va = sub.add_parser("validate", help="Validate a Research Map")
    va.add_argument("--map", required=True)
    va.add_argument("--strict", action="store_true")
    va.add_argument("--out", default="")

    args = ap.parse_args()
    if args.cmd == "extract":
        m = build_research_map(args.text, args.paper_id)
        write_outputs(Path(args.out), m)
        return 0

    report = validation_report(Path(args.map), strict=args.strict)
    if args.out:
        target = Path(args.out)
    else:
        target = Path(args.map).with_name(f"validation_report_{report['research_map_sha256'][:12]}.json")
    if target.exists():
        existing = json.loads(target.read_text(encoding="utf-8"))
        if existing.get("research_map_sha256") != report["research_map_sha256"] or existing.get("strict") != report["strict"]:
            raise SystemExit(f"Refusing to overwrite immutable validation report: {target}")
        # Preserve the original report/timestamp for the same immutable input.
        report = existing
    else:
        target.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
