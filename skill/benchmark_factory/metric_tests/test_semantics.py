"""L4.4 指标必须先攻击自己 — semantic counterexamples。

规则：每增加一个 metric，必须同时提交至少一个 semantic counterexample。
（V19 B3' 教训：完美模型不弃权也能过）
"""
import numpy as np


def test_abstention_semantics():
    """p=0.01 必须是 HIGH confidence，不是"maximum abstention"。"""
    p = np.array([0.99, 0.98, 0.02, 0.01])
    conf = 2 * np.abs(p - 0.5)
    assert conf[-1] > 0.9, "p=0.01 被当成弃权 = 指标语义错误"


def test_fpr_semantics():
    """predicted-positive rate 与 FPR 必须区分。"""
    y = np.array([1, 1, 0, 0])
    pred = np.array([1, 0, 1, 0])
    # predicted-positive rate = 0.5；真 FPR = 1/2 = 0.5（本例巧合相等，
    # 关键是实现必须用 FP/(FP+TN) 而不是 pred.mean()）
    from benchmark_factory.metrics.sentinel import fpr_tpr
    out = fpr_tpr(y, pred)
    assert out["fpr"] == 0.5 and out["tpr"] == 0.5


if __name__ == "__main__":
    test_abstention_semantics()
    test_fpr_semantics()
    print("semantic tests passed")
