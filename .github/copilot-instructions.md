# GitHub Copilot 协作核心规范

完整规范请见仓库根目录 `AGENTS.md`。核心铁律如下：

- **语言与风格**：仓库文档、PR 说明与注释以简洁平实的简体中文为主；客观真实、不吹不捧、不确定先查证。
- **Issue 驱动**：正式变更先建 Issue 并通过独立分支 + PR 合入 `main`，严禁直推 `main`；PR 正文包含 `Closes #<id>` 与真实勾选的验收清单。
- **暂存与禁区**：本地草稿放 `/staging/`（禁止 `git add -f` 入库）；严禁提交任何密钥或凭据。
- **禁 AI 署名**：严禁将 Claude / AI 写入 Git Author/Committer，严禁在提交信息或 PR 正文中添加 Claude/Anthropic 共同作者尾注或会话链接。
- **SHA-256 仓库**：本仓使用 64 位 SHA-256 对象 ID，禁止硬编码 40 位 Commit SHA，禁止混入 SHA-1 Submodule。
- **Actions 安全基线**：仅使用 Node 24 原生 Action 主版本与 Ubuntu 24.04 系列 Runner（AMD64 使用 `ubuntu-24.04`，ARM64 使用 `ubuntu-24.04-arm`），最小 `permissions`，禁用 `pull_request_target`，只读 `actions/checkout@v7` 设 `persist-credentials: false`。
