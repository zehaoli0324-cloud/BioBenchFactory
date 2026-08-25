# Harbor / Terminal-Bench Adapter

## 介绍

Harbor Adapter 把领域无关的 Benchmark Factory 产物包装成可运行的 task：`task.toml`、Docker environment、agent-visible inputs、hidden tests、canary、solution 和 verifier entrypoint。它属于部署层，不应该承载科学 truth 或难度逻辑。

推荐结构：

```text
adapters/harbor/
├── task.toml
├── environment/
│   ├── Dockerfile
│   └── input/
├── instruction.md
├── solution/
├── tests/
└── packaging.py
```

Adapter 的职责应尽量局限于：

```text
factory instance → Harbor filesystem
factory verifier → test entrypoint
factory instruction → task instruction
factory metadata → task.toml
```

## 使用场景

- 把已经冻结的科学 benchmark 发布到 Harbor / Terminal-Bench。
- 在本地和官方 runner 之间保持一致的输入、输出、依赖环境。
- 物理隔离 agent-visible 和 verifier-only files。

## 使用限制

- 不要把 threshold、truth 计算、instance selection 藏在 adapter 里；否则科学逻辑无法独立审计。
- `solution/`、authoring evidence、hidden truth 必须确保 agent runtime 无法访问。
- Docker 层的包版本会影响数值实现，必要时要 pin dependency。
- Canary / anti-cheat 是生态合规，不替代科学 leakage audit。
- Adapter 修改如果只涉及运行兼容性，可以是工程 patch；若改变输入内容、输出语义或评分行为，就是 benchmark semantic version change。
