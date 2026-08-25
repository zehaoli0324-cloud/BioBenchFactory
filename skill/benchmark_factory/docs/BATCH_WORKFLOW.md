# Minimal Batch Workflow

Batching is intentionally downstream of the single-paper Research Map contract. The orchestrator scales the **same structured output**, not free-form reading.

```bash
python scripts/batch.py dissect --manifest corpus.json --out runs/corpus_001
python scripts/batch.py validate --root runs/corpus_001
# After semantic review fixes strict-invalid maps:
python scripts/batch.py mine --root runs/corpus_001 --manifest corpus.json
```

Each paper is isolated under `papers/<paper_id>/`. A failure in one paper does not stop the corpus run. `corpus_manifest.json`, `corpus_validation.json`, and `corpus_mining.json` provide the control plane for completion and retry.

This is a minimal scale layer. Cross-paper semantic deduplication and portfolio optimization are intentionally not claimed here.
