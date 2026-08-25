"""L3 QA — Leakage Audit：实例冻结前的独立 QA 层（Gate 0）。

任何真正泄漏都优先于难度问题处理。审计维度（V20 的 L1-L7 通用化）：
L1 atomic-unit uniqueness / L2 exact signature duplication / L3 near-duplicate similarity
L4 observed/hidden overlap / L5 metadata & order leakage / L6 condition × context balance
L7 entity diversity inside key subsets

V20 对应：anti-leak L1-L7 审计（v20_design_decisions.md Decision 7，全部 PASS）。
文档：benchmark_factory/docs/09_leakage_audit_README.md
"""
import pandas as pd


def audit_atomic_uniqueness(df: pd.DataFrame, unit_cols) -> dict:
    """L1: 1 科学单位 → 1 query。"""
    n_query = df['query_id'].nunique()
    n_unit = df[unit_cols].drop_duplicates().shape[0]
    return {'pass': n_query == n_unit, 'n_query': n_query, 'n_unit': n_unit}


def audit_exact_duplication(df: pd.DataFrame, signature_cols) -> dict:
    """L2: 无精确重复行。"""
    dup = df.duplicated(subset=signature_cols).sum()
    return {'pass': dup == 0, 'n_duplicates': int(dup)}


def audit_near_duplicate(df: pd.DataFrame, signature_cols, threshold: float = 0.99999) -> dict:
    """L3: 近重复检测（抽样）。阈值必须与数据类型匹配——
    cosine 0.99999 对标准化组学可能合理，对图像 embedding 未必。"""
    # TODO: 从 V20 抽样实现（1500 对 cross-query corr>0.99999 检查）
    raise NotImplementedError("从 V20 L3 审计移植（抽样近重复检测）")


def audit_metadata_order(df: pd.DataFrame, label_col, order_col) -> dict:
    """L5: metadata/order 泄漏——按顺序切半比较标签分布。
    V20 参考：ident first-half 0.354 vs second-half 0.366（平衡）。"""
    half = len(df) // 2
    p1 = df[label_col].iloc[:half].mean()
    p2 = df[label_col].iloc[half:].mean()
    return {'pass': abs(p1 - p2) < 0.1, 'first_half': float(p1), 'second_half': float(p2)}


# 注意：metadata leakage 不只来自显式列，也可能来自文件路径、query 顺序、
# 缺失模式、浮点格式和 serialization。审计需结合领域知识持续扩展。
