# End-to-End Production Order

推荐的严格执行顺序：

```text
1. Capability Contract
2. Observability Gate
3. Reference Truth definition
4. Robustness variant definition
5. Atomic Unit definition
6. Outcome-blind assignment
7. Quota balancing
8. Leakage audit
9. Freeze instance
10. Compute truth + external outcomes
11. Implement behavioral metrics
12. Metric semantic tests
13. Build independent oracle family
14. Build invalid baseline zoo + responsibility matrix
15. Census valid/invalid scores
16. Pre-register thresholds from empty bands
17. Full verifier regression
18. Freeze manifest
19. First frontier run
20. Trajectory + blocker dependency diagnosis
21. Claim audit
22. All redesigns go to next version
```

## 三个必须触发 STOP 的条件

### STOP-1: Observability failure

目标能力在 group-disjoint visible-input test 中低于预注册 floor。

**动作：**降级为 diagnostic / explanation layer，不进入 blocker。

### STOP-2: No empty band

Valid oracle 与 intended-invalid baseline 在某个 blocker 上无法分开。

**动作：**重做 metric 或移除 blocker；禁止硬调 threshold。

### STOP-3: Post-freeze design temptation

第一次 frontier run 后发现“只要把阈值改一点模型就过/不过”。

**动作：**保持当前版本不变，把修改写入下一版本 proposal。
