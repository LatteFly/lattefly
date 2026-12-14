# 架构决策记录（Architecture Decision Records, ADR）

本目录用于沉淀关键技术选型、前后端契约基线与不可逆架构决策，防止 AI 或人类协作者在后续迭代中遗忘历史约束并反复推翻已定方案。

## 使用规则

1. **何时需要写 ADR**：涉及语言/框架选型、Git/仓库格式、Rust ↔ Flutter FFI 契约模型、数据存储格式、安全与发布机制等重要决策时，先通过 `Design` 或 `Spike` 调研，再新建一篇编号递增的 ADR（全项目编号不补零，使用 `ADR-1`、`ADR-2`，文件命名为 `adr-1-rust-flutter-ffi-bridge.md`）。
2. **AI 必读要求**：在开始新模块架构设计前，AI 必须先检索本目录已有的 ADR；不得在未说明理由的情况下推翻已定案的 `Accepted` 决策。
3. **状态流转**：`Proposed` → `Accepted` →（如未来变更）`Superseded by ADR-<M>`（不直接删改历史文件）。

## 目录索引

> 本索引表按数字顺序维护，作为目录排序的唯一权威入口（文件不补零）。

| 编号 | 标题 | 状态 | 关联 Issue |
| :--- | :--- | :--- | :--- |
| 模板 | [ADR 标准模板](_template.md) | 模板 | - |
| ADR-1 | [Rust Core + Flutter 极薄 UI 零拷贝通道与 `ltf-*` 五层 Crate 分层红线](adr-1-ffi-zero-copy-and-crate-layers.md) | Accepted | #23 |
| ADR-2 | [3 层零知识密钥体系与零读取 `~/.ssh` 独立凭据库策略](adr-2-zero-knowledge-keys-and-credential-vault.md) | Accepted | #23 |
| ADR-3 | [跨平台商店沙箱能力抽象、鸿蒙预留红线与 Server 分仓策略](adr-3-store-sandbox-and-harmonyos-boundary.md) | Accepted | #23 |
| ADR-4 | [独立隧道管理中心、多跳隧道链与节点级主备高可用模型](adr-4-tunnel-chain-and-node-failover.md) | Accepted | #23 |
| ADR-5 | [多分类与空间数据库（GIS）体系及纯 Rust 主打自研驱动架构](adr-5-database-taxonomy-spatial-and-pure-rust-drivers.md) | Accepted | #23 |
| ADR-6 | [换肤不换布局主题契约、三类字体、终端配色同步与 UI/主题三层落位](adr-6-theme-layout-decoupling-and-ui-structure.md) | Accepted | #23 |
| ADR-7 | [核心架构验证顺序与里程碑编号映射](adr-7-delivery-sequence.md) | Accepted | #37 |
