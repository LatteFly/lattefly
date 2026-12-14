# AI 协作与开发总规范（AGENTS.md）

本文件是仓库唯一的 AI 协作事实来源（Single Source of Truth）。所有在本仓库工作的 AI 助手与编码代理，在分析、编写代码、生成文档或执行 Git 操作前，都必须完整阅读并遵守本文件。

---

## 一、沟通与表达原则

1. **简单易懂**：
   - 使用平实、直白的中文短句，先说结论，再给关键依据或步骤。
   - 少用空话、套话与无意义的术语堆砌；涉及专有名词或配置字段时，顺手说明它的实际作用。
2. **不吹不捧**：
   - 保持客观克制，不拍马屁，不附和未经验证的假设，不夸大修改效果。
   - 如实汇报当前真实状态：做了什么、跑了哪些验证、看到什么结果、还有哪些未验证或存在局限，严禁把未实测的推测说成“已通过”。
   - 不确定的 API、版本或行为必须先查证，不能靠猜或编造。
3. **主动追问与建议**：
   - 遇到需求边界模糊、缺少关键约束、或现有方案存在明显隐患/更优做法时，**先停下来向用户追问并给出备选建议及简要利弊**，不盲从也不擅自替用户拍板。
   - 一旦边界清楚、方案已达成共识，就直接高效落地执行，不再拿琐碎细节反复打扰用户。

---

## 二、文档编写规范

1. **面向三个月后的自己与协作者**：文档以把事情讲清楚为唯一目标，拒绝营销腔与正确但无用的废话。
2. **结构清晰**：优先使用分节标题、无序列表和对比表格；关键命令与配置给出可直接运行的最小示例。
3. **语言一致**：仓库治理文档、注释与模板以简体中文为主（软件运行界面按产品需求支持多语言）；GitHub 原生协议标识符（默认标签、Issue Type、Closing Keyword、Status Check 上下文名）保持英文。
4. **同步维护**：任何修改开发流程、仓库规则、CI 门禁或目录结构的 PR，必须同步更新对应的文档与本规范。

---

## 三、Issue 驱动与 Git / GitHub 开发铁律

1. **无 Issue 不正式开发**：
   - 任何正式代码或配置修改，都必须先有对应的 GitHub Issue（并视需要归属至对应 Milestone 与父 Issue）。
   - 尚在构思、未立项的草稿、临时笔记与试验脚本放在 `/staging/` 目录，禁止直接混入正式分支。
2. **严禁直推 `main`**：
   - 任何分支改造都必须基于最新 `main` 切出短生命周期分支，通过 Pull Request 合入 `main`。
   - 单次 PR 聚焦单个 Issue，正文必须使用 GitHub 官方 Closing Keyword（`Closes #<id>` / `Fixes #<id>` / `Resolves #<id>`）并逐条勾选完成的验收条件。
3. **本仓为 Git SHA-256 仓库（64 位 OID）**：
   - Commit 与对象 ID 均为 64 位十六进制字符串（而非传统 40 位）。
   - 严禁在脚本、正则表达式或数据库字段中硬编码 40 位 SHA（统一兼容 `[0-9a-fA-F]{40,64}` 或不做定长假设）。
   - 严禁在本仓库混挂 SHA-1 格式的 Git Submodule。
4. **本地暂存区与密钥保护**：
   - `/staging/` 目录下除 `staging/README.md` 外，其余所有文件均被 `.gitignore` 忽略；严禁使用 `git add -f` 将草稿文件强行纳入 Git。
   - 严禁提交 `.env`、`*.pem`、`*.key`、Token 或任何个人隐私信息。
5. **严禁将 Claude / 任何 AI 列为 Git 贡献者**：
   - 严禁把 Git Author / Committer 的姓名或邮箱修改为 Claude、`anthropic.com` 或任何 AI 工具。
   - 严禁在 Commit Message 或 PR 正文中附加指向 Claude / Anthropic 的 `Co-Authored-By:` 尾注、`Generated with [Claude Code]` 或会话链接。
6. **GitHub Actions 2026 安全基线**：
   - 所有 Action 仅使用支持 **Node.js 24** 的主版本，且因 `LatteFly` 组织启用了 `sha_pinning_required: true`，工作流内所有非本地 `uses:` **必须锁定至完整 Commit SHA** 并附带版本注释（例如 `# v7.0.1`）；Linux Runner 统一使用 `ubuntu-24.04`。
   - 工作流顶层声明最小 `permissions`（默认 `{}` 或 `contents: read`），只读检出必须显式配置 `persist-credentials: false`。
   - **严禁使用 `pull_request_target`**；所有 PR 检查统一使用标准 `pull_request` 事件。
   - 正式发布工作流采用 **Draft-first**（先建 Draft → 上传产物/溯源 → 最后取消 Draft 发布），以配合仓库的 **Immutable Releases**。
   - `actions/github-script@v9` 为纯 ESM 运行时，脚本内禁止调用 `require('@actions/github')`。
7. **变更必验证**：
   - 提交或声称完成前，必须在本地跑完对应语法校验、自动化测试或命令检查，并如实报告命令与实际输出。
