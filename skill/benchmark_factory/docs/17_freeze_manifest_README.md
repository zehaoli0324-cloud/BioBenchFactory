# Freeze Manifest and Version Governance

## 介绍

Freeze Manifest 用内容哈希和状态机把“设计阶段”和“测量阶段”物理分开。第一次 frontier run 之前冻结关键工件；frontier 之后任何科学设计修改必须进入新版本。

```python
import hashlib, json
from pathlib import Path

def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def freeze(paths, version, output):
    manifest = {
        'version': version,
        'frontier_evaluated': False,
        'files': {str(p): sha256(p) for p in paths},
    }
    Path(output).write_text(json.dumps(manifest, indent=2))


def verify_freeze(manifest_path):
    m = json.loads(Path(manifest_path).read_text())
    for path, expected in m['files'].items():
        if sha256(path) != expected:
            raise RuntimeError(f'Frozen artifact changed: {path}')
```

推荐状态：

```text
DRAFT
→ OBSERVABILITY_VALIDATED
→ TRUTH_FROZEN
→ INSTANCE_FROZEN
→ METRICS_FROZEN
→ ORACLES_VALIDATED
→ NAIVES_VALIDATED
→ THRESHOLDS_PREREGISTERED
→ VERIFIER_FROZEN
→ FRONTIER_EVALUATED
```

## 使用场景

- 正式 benchmark / challenge 发布前。
- 任何需要声称“未针对 frontier 调参”的评测。
- 多人协作，防止 reviewer / author 无意改动冻结文件。
- 批量造题时自动决定哪些任务已经可以跑 frontier。

## 使用限制

- 哈希只能证明文件没变，不能证明文件设计正确。
- 冻结前必须把所有真正影响评分的依赖纳入 manifest，包括 thresholds、truth、instruction、serialization 规则。
- Bug、数据损坏、真实 leakage 可以作为 freeze 后修复例外，但必须留下 changelog，通常应 bump version 并重跑 regression。
- 不要把普通注释或文档 typo 修复与科学逻辑修改混在一起；需要定义“non-semantic change”政策。
- Frontier trajectory、结果和模型名称也应单独归档，确保后续能证明首跑发生在何种 frozen state。
