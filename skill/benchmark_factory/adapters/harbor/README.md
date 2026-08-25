# Harbor Adapter

V20 的部署形态：tasks/life-sciences/biology/l1000-identifiability/。

关键文件：
- task.toml：metadata + verifier 配置（separate mode、no-network）+ agent 资源
- environment/Dockerfile：agent 容器（数据 baked in、public 网络）
- tests/Dockerfile：verifier 容器（独立、no-network、只读 agent 产物）
- solution/：oracle 参考实现
- canary GUID：防训练污染标记
- CTRF 报告：CI 可读的测试结果

注意：Harbor 只是第一个 adapter。factory core 不应 import 任何 harbor 相关代码。
