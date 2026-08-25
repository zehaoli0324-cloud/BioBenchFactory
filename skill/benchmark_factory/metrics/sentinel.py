"""B5 — Sentinel 必须测真正的统计量。

V19 教训：predicted-positive rate（pred.mean()）冒充 FPR 是错的。
指标名称必须和统计定义完全一致。
"""
import numpy as np


def fpr_tpr(y, pred):
    y = np.asarray(y)
    pred = np.asarray(pred)
    tp = ((y == 1) & (pred == 1)).sum()
    tn = ((y == 0) & (pred == 0)).sum()
    fp = ((y == 0) & (pred == 1)).sum()
    fn = ((y == 1) & (pred == 0)).sum()
    return {
        "fpr": float(fp / max(fp + tn, 1)),
        "tpr": float(tp / max(tp + fn, 1)),
    }
