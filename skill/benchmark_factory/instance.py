"""L3 Instance Compiler — 编译实例而非采样数据。

最关键的顺序：assignment BEFORE truth（不能算完 difficulty 再挑难题 → selection overfit）。
Constitution 1：sampling/masking/assignment/quota 必须 outcome-blind。

V20 对应：v20_instance_gen.py（scripts/）、MASK_SEED="20260822"、1 trajectory→1 query、
quota-balanced masks、L1-L7 泄漏审计。
"""
import hashlib
from typing import Callable, Dict, List


def enforce_atomic_units(records, unit_key: Callable) -> None:
    """1 科学单位 → 1 query（防同单位多 query 泄漏）。

    Perturb-seq: 1 perturbation×context；drug combo: 1 drug-pair；
    clinical: 1 patient episode；spatial: 1 tissue region。
    """
    units = [unit_key(r) for r in records]
    assert len(units) == len(set(units)), "Same scientific unit appears in multiple queries"


def deterministic_rank(unit_id: str, seed: str) -> str:
    raw = f"{unit_id}|{seed}".encode()
    return hashlib.sha256(raw).hexdigest()


def assign_outcome_blind(units: List[dict], conditions: List, seed: str) -> Dict:
    """Outcome-blind 确定性分配。关键：assignment function 不能访问 y/difficulty/
    hidden outcome/oracle score/frontier result——sampler API 只收 visible metadata + seed。"""
    ordered = sorted(units, key=lambda x: deterministic_rank(x["id"], seed))
    return {u["id"]: conditions[i % len(conditions)] for i, u in enumerate(ordered)}


def assign_condition(visible_metadata, seed):
    """推荐的受限 sampler API：根本不给 truth 参数。"""
    raise NotImplementedError("实现见 V20 v20_instance_gen.py")


def proportional_quota(total: int, group_sizes: Dict[str, int]) -> Dict[str, int]:
    """largest-remainder 配额分配（condition × context / class / source 的 representative allocation）。"""
    denom = sum(group_sizes.values())
    raw = {g: total * n / denom for g, n in group_sizes.items()}
    alloc = {g: int(np.floor(v)) for g, v in raw.items()}
    remaining = total - sum(alloc.values())
    order = sorted(raw, key=lambda g: raw[g] - alloc[g], reverse=True)
    for g in order[:remaining]:
        alloc[g] += 1
    return alloc


import numpy as np  # noqa: E402
