# Observability Gate

## 介绍

Observability Gate 判断一个“想考的能力”是否真的存在于 agent 可见输入中。它不是在问 frontier 会不会，而是在问：**是否存在一个合理、无泄漏的预测器，能从 visible evidence 泛化地恢复目标信号。**

典型实现使用 group-disjoint cross-validation：

```python
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score
from sklearn.ensemble import RandomForestClassifier
import numpy as np

def observability_gate(X_visible, y_target, groups,
                       auc_floor=0.65, n_splits=5):
    cv = GroupKFold(n_splits=n_splits)
    scores = []

    for tr, te in cv.split(X_visible, y_target, groups):
        model = RandomForestClassifier(
            n_estimators=300,
            max_depth=6,
            random_state=0,
        )
        model.fit(X_visible[tr], y_target[tr])
        p = model.predict_proba(X_visible[te])[:, 1]
        scores.append(roc_auc_score(y_target[te], p))

    auc = float(np.mean(scores))
    return {
        'auc': auc,
        'observable': auc >= auc_floor,
        'decision': 'BLOCKER' if auc >= auc_floor else 'DIAGNOSTIC_ONLY',
    }
```

## 使用场景

- 想把“识别 false consensus”“检测 batch artifact”“判断样本是否可恢复”等概念升级成 blocker 前。
- 目标标签来源于 hidden outcome，但你需要证明 visible input 中确实存在预测信号时。
- 随机 CV 看起来很高，但担心 compound / patient / specimen identity 泄漏时。
- 想区分“frontier 弱”与“任务本身不可观察”时。

## 使用限制

- **绝不能把 hidden outcome、truth-derived features 或 verifier-only metadata 放进 `X_visible`。**
- `groups` 必须对应真正的泄漏单元。药物任务可能是 compound；临床任务可能是 patient/site；图像任务可能是 specimen/source slide。
- 随机 split 的高 AUROC 不足以证明可观察性，尤其当同一科学实体跨 fold 重复出现时。
- 预注册的 `auc_floor` 应在 frontier 测试之前确定；不能看 GPT 结果后修改。
- 单一 RF 失败不等于理论不可观察。建议使用至少一个线性模型和一个非线性模型作 sanity check，但不要无限搜索模型直到“找到能过的”。
- 类别不平衡时 AUROC 之外应同时查看 AUPRC、每类样本量和置信区间。
- 如果做 matched FC/TC 之类比较，matching 只能使用 agent-visible 或预先允许的匹配变量，且不能把目标本身匹配掉。
