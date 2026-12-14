# 架构决策记录（Architecture Decision Records, ADR）

本目录用于沉淀关键技术选型、前后端契约基线与不可逆架构决策，防止 AI 或人类协作者在后续迭代中遗忘历史约束并反复推翻已定方案。

## 使用规则

1. **何时需要写 ADR**：涉及语言/框架选型、Git/仓库格式、Rust ↔ Flutter FFI 契约模型、数据存储格式、安全与发布机制等重要决策时，先通过 `Design` 或 `Spike` 调研，再新建一篇编号递增的 ADR（例如 `0001-rust-flutter-ffi-bridge.md`）。
2. **AI 必读要求**：在开始新模块架构设计前，AI 必须先检索本目录已有的 ADR；不得在未说明理由的情况下推翻已定案的 `Accepted` 决策。
3. **状态流转**：`Proposed` → `Accepted` →（如未来变更）`Superseded by ADR-XXXX`（不直接删改历史文件）。

## 目录索引

| 编号 | 标题 | 状态 | 关联 Issue |
| :--- | :--- | :--- | :--- |
| [0000](0000-template.md) | ADR 标准模板 | 模板 | - |
