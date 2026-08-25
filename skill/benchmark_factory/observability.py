"""L1 Observability Gate — 能力是否从 visible input 可观察。

铁律：No observability, no blocker。
benchmark difficulty 不等于隐藏信息；difficulty 必须来自**可观察但 frontier 难以提取的信号**。

V20 对应：A5 / Decision 6 / kill condition（FC 识别 compound-disjoint AUROC 0.43-0.50
< 0.65 kill 线 → 降级为 DIAGNOSTIC_ONLY）。
"""
import numpy as np
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score
from sklearn.ensemble import RandomForestClassifier
from typing import Optional


def observability_gate(
    X_visible: np.ndarray,
    y_target: np.ndarray,
    groups: np.ndarray,
    auc_floor: float = 0.65,
    n_splits: int = 5,
) -> dict:
    """可见输入上测目标能力是否可观察。必须用泛化 split（group-disjoint）。

    Args:
        X_visible: agent-visible 特征（绝不能含 hidden outcome）
        y_target: 想测的能力标签（如 false-consensus 标识）
        groups: 泛化分组（如 compound id）——query-random CV 会高估
        auc_floor: 预注册 kill 线（V20 用 0.65）
    """
    cv = GroupKFold(n_splits=n_splits)
    scores = []

    for train, test in cv.split(X_visible, y_target, groups):
        model = RandomForestClassifier(n_estimators=300, max_depth=6, random_state=0)
        model.fit(X_visible[train], y_target[train])
        p = model.predict_proba(X_visible[test])[:, 1]
        scores.append(roc_auc_score(y_target[test], p))

    auc = float(np.mean(scores))
    return {
        "auc": auc,
        "observable": auc >= auc_floor,
        "decision": "BLOCKER" if auc >= auc_floor else "DIAGNOSTIC_ONLY",
    }


def matched_control_subset(cases, controls, match_cols, tol):
    """Matched control：FC vs TC 必须匹配 geometry/uncertainty/range/magnitude。

    否则测到的可能只是 trivial confound（A5 教训：信号来自 compound identity
    而非可泛化判断——query-random 0.63 vs compound-disjoint 0.43）。
    """
    # TODO: 实现最近邻匹配（V20 A5 用 same-mask NN on unc/range/mean_abs，173 对）
    raise NotImplementedError("matched control 实现见 V20 A5 脚本")


def run_dual_cv(X, y, groups):
    """query-random vs group-disjoint 双 CV——区分"可泛化判断"与"identity 信号"。

    V20 A5 参考值：query-random 0.63-0.64 / compound-disjoint 0.43-0.50
    → 差距大 = 信号来自 identity，不是科学判断。
    """
    # TODO: 实现双 CV 对比
    raise NotImplementedError
