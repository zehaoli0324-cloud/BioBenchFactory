"""L6 — Freeze Governance：状态机 + manifest。

进入 FRONTIER_EVALUATED 后，修改任何 truth/instance/metric/threshold/verifier
必须 version += 1（Constitution 3）。

V20 对应：A7-A12 Gates、MASK_SEED、"frozen" 标记、V19→V20 版本递增。
"""
import hashlib
import json
from pathlib import Path

STATES = [
    "DRAFT", "OBSERVABILITY_VALIDATED", "TRUTH_FROZEN", "INSTANCE_FROZEN",
    "METRICS_FROZEN", "ORACLES_VALIDATED", "NAIVES_VALIDATED",
    "THRESHOLDS_PREREGISTERED", "VERIFIER_FROZEN", "FRONTIER_EVALUATED",
]

FREEZE_LIST = [
    "instance_ids", "visible_inputs", "hidden_truth", "metric_implementation",
    "thresholds", "instruction", "task_configuration",
]


def sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def freeze(files, version: str, output: str) -> None:
    manifest = {
        "version": version,
        "frontier_evaluated": False,
        "files": {str(f): sha256(f) for f in files},
    }
    Path(output).write_text(json.dumps(manifest, indent=2))


def verify_freeze(manifest_path: str) -> None:
    m = json.loads(Path(manifest_path).read_text())
    for path, expected in m["files"].items():
        if sha256(path) != expected:
            raise RuntimeError(f"Frozen artifact changed: {path}")


def mark_frontier_evaluated(manifest_path: str) -> None:
    m = json.loads(Path(manifest_path).read_text())
    m["frontier_evaluated"] = True
    Path(manifest_path).write_text(json.dumps(m, indent=2))
