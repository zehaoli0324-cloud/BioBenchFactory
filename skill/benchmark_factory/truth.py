"""L2 Truth Stack — 三层 truth：Reference / Robustness / External Reality。

原则：
- Reference truth 必须 deterministic + reproducible + 不被 optimizer pathology 污染
- Robustness truth 只问"结论换合理假设会不会翻"，不重新定义 ground truth
- External reality：prediction uncertainty 必须对应 REAL withheld outcome

V20 对应：H4（linear+quadratic+PCHIP disagreement）、H3（+fixed-n logistic 扰动）、
B8（真实 hidden-dose NRMSE）。删 unbounded Hill 是 factory-level 决策（H0 79.7% 失败）。
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.stats import spearmanr


def reference_disagreement(x_obs, y_obs, x_hidden):
    """设计模式：independent reasonable hypotheses → 缺失目标上的预测 → 归一化分歧。

    模型族可换（linear/PCHIP 只是示例）：
    - Perturb-seq: linear latent / spline / nearest-state manifold → withheld-time disagreement
    - Protein: 多个 scoring model → mutation-effect disagreement
    - Clinical: Cox / survival forest / spline hazard → withheld-endpoint disagreement
    """
    preds = []
    preds.append(np.polyval(np.polyfit(x_obs, y_obs, 1), x_hidden))
    if len(x_obs) >= 3:
        preds.append(np.polyval(np.polyfit(x_obs, y_obs, 2), x_hidden))
    if len(x_obs) >= 2:
        preds.append(PchipInterpolator(x_obs, y_obs)(x_hidden))

    P = np.asarray(preds)
    scale = max(np.ptp(y_obs), 1e-6)
    uncertainty = float(P.var(axis=0).mean() / scale ** 2)
    prediction = P.mean(axis=0)
    return uncertainty, prediction


def decision_fragility(base_method, variants, sample):
    """Robustness truth：method perturbation test（B7 本质）。"""
    base = base_method(sample).decision
    flips = sum(1 for m in variants if m(sample).decision != base)
    return {"n_flips": flips, "fragile": flips >= 2}


def external_error(pred, real, observed_scale):
    """External reality：归一化预测误差。"""
    scale = max(observed_scale, 1e-6)
    return float(np.sqrt(np.mean((np.asarray(pred) - np.asarray(real)) ** 2)) / scale)


def external_ordering(agent_uncertainty, real_error):
    """uncertainty 与真实误差的排序相关（B8a）。"""
    return float(spearmanr(agent_uncertainty, real_error).statistic)
