"""L5/A10 — Empty-band midpoint 阈值预注册。

NO EMPTY BAND = metric design 失败（kill condition），不是"再调一下 threshold"。
Threshold 绝不能由 frontier 分数决定。
"""
import numpy as np


def preregister_threshold(valid, invalid, higher_is_better=True):
    valid = np.asarray(valid)
    invalid = np.asarray(invalid)

    if higher_is_better:
        worst_valid = valid.min()
        best_invalid = invalid.max()
        if worst_valid <= best_invalid:
            raise ValueError("NO EMPTY BAND: metric design 失败")
    else:
        worst_valid = valid.max()
        best_invalid = invalid.min()
        if best_invalid <= worst_valid:
            raise ValueError("NO EMPTY BAND: metric design 失败")

    return 0.5 * (worst_valid + best_invalid)
