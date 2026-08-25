"""B8 — External validity 三件套。

只用 correlation 会漏"排序对但全烂"；只用 absolute error 会漏 uncertainty judgment。
"""
import numpy as np
from scipy.stats import spearmanr


def external_validity(agent_unc, pred_label, real_error):
    agent_unc = np.asarray(agent_unc)
    pred_label = np.asarray(pred_label)
    real_error = np.asarray(real_error)

    rho = float(spearmanr(agent_unc, real_error).statistic)

    identified = pred_label == 1
    rejected = ~identified
    risk_id = float(np.median(real_error[identified]))
    risk_reject = float(np.median(real_error[rejected]))
    selective_validity = risk_reject / max(risk_id, 1e-12)
    q75_id = float(np.quantile(real_error[identified], 0.75))

    return {
        "ordering": rho,                # B8a: uncertainty 排序真实吗
        "selective_validity": selective_validity,  # B8b: 说可靠的真比拒绝的可靠吗
        "absolute_quality": q75_id,     # B8c: 即便相对更好，绝对质量够吗
    }
