# Benchmark 仓库任务蒸馏方法（TBS 72 任务实战，2026-08-23）

从 GitHub benchmark 仓库（如 harbor-framework/terminal-bench-science）蒸馏已 merge 任务清单、数据类型、任务性质的可复用方法。

## 步骤

1. **全量文件树**（1 次调用）：
   `gh api "repos/<org>/<repo>/git/trees/main?recursive=1" --jq '.tree[].path' > /tmp/all_files.txt`
   一次拿到全部文件路径（TBS main 有 6685 文件），保存到本地再过滤。
2. **任务清单**：`grep -E '^tasks/.*/task\.toml$'` → 72 个任务路径（任务 = task.toml 的父目录）。
3. **批量拉 task.toml 元数据**（domain/field/subfield/tags/description）：
   contents API 返回 base64，`--jq '.content' | base64 -d`。
   ⚠️ **while-read 陷阱**：`while read p; do gh api ...; done < list` 会提前终止——gh api 在无参数时会吞 stdin，while read 提前收到 EOF。解决：用 `for p in $(cat list)` 循环，或 `gh api ... < /dev/null`。
4. **拉 instruction.md**（关键）：每个任务的 instruction.md 比 task.toml 的 description 可靠得多——元数据是作者自述，instruction 才是任务真相。第一轮蒸馏用 desc 做关键词分类，抽查 instruction 后发现错误率 30%+。
5. **扩展名统计不可靠**（仅作参考）：
   - txt 混入 requirements.txt / conda-lock.txt 等非数据文件（leaky-bloch-meep 显示 txt:1 实为 pytest-json-ctrf.requirements.txt）
   - .gz 未解压看不出内容（barcodes.tsv.gz 是单细胞数据）
   - >100MB 数据放 HuggingFace 的任务 environment/ 下无数据文件（如 highdim-mediation-debiasing）
   - 结论：存储层全是 tabular（csv/json/npz baked into Docker），真正的数据类型在语义层

## 分类器教训

- 关键词启发式分类必须有抽样验证（抽查 instruction.md 原文），否则错误率 30%+ 不自知
- TBS 任务存在"代码工程型"大维度（repair/finish/complete/speed up 一个坏的/不完整的代码）——第一轮完全漏了，把 masked-spherical-remap（修 remapper.py）归成"AI 数据分析"
- 主动学习/多轮任务（protein-active-learning 的 three rounds 结构）关键词难匹配，容易漏
- 元数据噪声：部分 task.toml 缺 domain 字段（作者没填，如 finite-free-stam）；domain 名称有变体（"life sciences" vs "life-sciences"）

## 结果形态

72 任务 × 语义数据类型 × 任务性质 × 数据扩展名全表（见 references/tbs-72-task-census.md）。
蒸馏出的关键结论：TBS 已 merge 任务全为人工 authoring（每任务一个 PR 一轮轮 review），"自动造题 verifier"位置空缺——这是 Benchmark Factory 的差异化空间。
