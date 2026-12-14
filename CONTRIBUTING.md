# 协作开发指南（CONTRIBUTING）

本仓库采用 **GitHub Issue 驱动开发**，所有流程均基于 **2026 年 12 月 GitHub 官方默认规范**，并使用 **Git SHA-256** 对象格式。

---

## 一、核心原则

1. **先建 Issue，再写代码**：所有正式修改都必须对应一个 Open 状态的 Issue；本地未定型的草稿放在 `/staging/` 目录（已被 `.gitignore` 忽略）。
2. **禁止直推 `main`**：所有代码与文档变更必须通过独立分支提交 Pull Request（PR），经自动化门禁检查后以 **Squash Merge** 合入 `main`。
3. **禁止 AI 贡献者署名**：严禁使用 Claude / Anthropic 署名或 `Co-Authored-By:` 尾注。`.claude/settings.json` 与 `.githooks/` 已提供本地防呆，远程 `Acceptance Gate` 会做强制拦截。

---

## 二、首次本地环境初始化

克隆本仓库（需要 Git >= 2.41 以支持 SHA-256）后，执行以下命令启用仓库内置钩子：

```bash
git config core.hooksPath .githooks
git rev-parse --show-object-format   # 应输出 sha256
```

建议同时配置提交身份与 SSH Commit 签名（如已配置个人 SSH 公钥）：

```bash
git config user.name "<你的 GitHub 用户名>"
git config user.email "<你的 GitHub 隐私邮箱>"
```

---

## 三、标准开发闭环（Issue → Milestone → Branch → PR → Release）

### 1. Issue 规范
- 使用组织原生 **Issue Types**（`Feature`、`Bug`、`Task`、`Design`、`Spike`），已通过 `.github/ISSUE_TEMPLATE/*.yml` 自动绑定，禁用空白自由 Issue；标题需遵守 `[<Type>]: <摘要>` 或 `[<Type>](<scope>): <摘要>`。
- 较大需求建立父 Issue（`Feature` 或 `Task`）后，使用 GitHub 原生 **Sub-issues** 拆解为原子子 Issue（建议控制在 2 层以内）。
- 标签仅沿用 GitHub 官方默认 10 个标签；状态流转使用 GitHub 原生 **Issue Status**（`Backlog` → `Todo` → `In progress` → `In review` → `Done`），轻重与排期使用组织原生 **Issue Fields**（`Priority`/`Effort`/`Start date`/`Target date`）。
- 完整规则（含 4 档立项决策矩阵、POC 分级与 Google Stitch + Rust/Flutter 协同）见 `docs/governance/issue-and-milestone-spec.md`。

### 2. Milestone（里程碑）规划
- 主里程碑使用整数编号（`M0`、`M1`、`M2`...），已关闭里程碑绝不重开；后续成组补充或修正统一新建一层小数里程碑（`M0.1`、`M0.2`...）或新开版本补丁里程碑。
- 孤立的零星小修走**档位 1（无里程碑单 Issue + 单 PR 直修）**；未关闭里程碑仅允许追加为完成既定目标所需的漏项或阻塞 Bug，非阻塞新想法留在 `Backlog` 或排入下一里程碑。
- **父 Issue 层级边界**：单主题/小型里程碑（子项 ≤ 6）允许建 1 个总控父 Issue；多模块业务里程碑直接并列建多个模块级父 `Feature`，发版/联调收口按需建 `[Task](release)`。
- **里程碑收官与 `README.md` 同步**：关闭 Milestone 前保持 1 个收官 Issue 为 Open，待其余实施项全部关闭后在该收官 Issue 评论区完成阶段总结，并通过 `README.md` 收官 PR 使用 `Closes #<收官Issue>` 自动关闭它；已关闭 Milestone 永久保留在 GitHub `Closed` 列表，不删除。

### 3. 创建分支、Issue Status 流转与开发
- 开工前先检查原生 Issue Dependencies（`blocked_by`）确认不存在未关闭的前置阻塞项；随后在 Issue 页面点击右侧 **Create a branch**（或命令行 `git checkout -b <issue-id>-<short-slug>`），并将 Issue Status 更新为 `In progress`。
- 遵循 `AGENTS.md` 中的工程与文档规范，本地草稿放 `/staging/` 本地工作台（`staging/<Milestone>/<issue-id>-<short-slug>/`），完成开发与本地验证。

### 4. 提交 PR 与 Auto-Merge（自动合并）放行
- PR 目标分支必须为 `main`，且 **PR 标题必须符合 Conventional Commits**（如 `feat(ui): ...`、`fix(core): ...`、`docs(governance): ...`）。
- PR 正文需使用 GitHub 官方 Closing Keyword 关联目标 Issue（例如 `Closes #12`），并逐项勾选 **验收条件** 中的任务列表（`- [x]`）。
- **Auto-Merge（自动合并，推荐日常变更）**：
  ```bash
  gh pr create --fill
  gh pr merge --auto --squash
  ```
  当 `Validate GitHub Configs & Workflows`、`Project Build & Test`、`Acceptance Gate` 全部通过且无未解决审查评论时，GitHub 原生将自动执行 Squash Merge、删除分支并自动关闭对应 Issue。
- **半自动确认流程（高风险或触及 `.github/workflows/`、`.githooks/`、`.claude/`、`AGENTS.md` 的 PR 强制走此路线）**：仅运行 `gh pr create --fill`，待门禁全绿并人工核查 `gh pr diff` 无误后，手动执行 `gh pr merge --squash --delete-branch`。

### 5. 版本发布（Release）
- 当对应 Milestone 的所有 Issue 关闭且 `main` 分支 CI 全绿后，推送语义化版本 Tag（如 `v0.1.0`）：
  ```bash
  git checkout main && git pull --ff-only
  git tag -s v0.1.0 -m "release: v0.1.0"
  git push origin v0.1.0
  ```
- `.github/workflows/release.yml` 将以 **Draft-first** 模式自动生成基于 `.github/release.yml` 分类的 Release Notes 并发布为 **Immutable Release**（自动锁定 Tag 与资产）。
