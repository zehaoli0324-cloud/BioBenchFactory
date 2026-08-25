"""B3 — 真正的 abstention / selective prediction。

V19 教训：把 p=0.01 当 abstention 是错的——p=0.01 是高置信负预测。
decision_confidence = 2*|p-0.5|；p 越接近 0.5 越像弃权。
"""
import numpy as np


def risk_coverage(y, p, coverage: float) -> float:
    y = np.asarray(y)
    p = np.asarray(p)
    pred = p >= 0.5
    confidence = 2 * np.abs(p - 0.5)
    error = pred != y
    order = np.argsort(-confidence)
    k = max(1, int(len(y) * coverage))
    return float(error[order[:k]].mean())
