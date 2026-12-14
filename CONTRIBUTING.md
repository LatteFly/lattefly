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
- 使用 GitHub 原生 **Issue Types**（`Feature`、`Bug`、`Task`），已通过 `.github/ISSUE_TEMPLATE/*.yml` 自动绑定，禁用空白自由 Issue。
- 较大需求建立父 Issue（`Feature` 或 `Task`）后，使用 GitHub 原生 **Sub-issues** 拆解为原子子任务（建议控制在 2 层以内）。
- 标签仅沿用 GitHub 官方默认 10 个标签（`bug`、`enhancement`、`documentation`、`accessibility`、`good first issue`、`help wanted`、`question`、`invalid`、`duplicate`、`wontfix`）；状态流转与优先级使用 GitHub 原生 **Issue Statuses / Issue Fields**。

### 2. Milestone 规划
- 每个发布版本对应一个 SemVer 里程碑（例如 `M0: 仓库治理基建`、`v0.1.0`、`v0.2.0`）。
- 一个 Issue 同一时刻仅归属一个 Milestone；未能在当前周期交付的项在发版前显式移至下一里程碑。

### 3. 创建分支与开发
- 在 Issue 页面点击右侧 **Create a branch**（或命令行 `git checkout -b <issue-id>-<short-slug>`）。
- 遵循 `AGENTS.md` 中的工程与文档规范，完成开发与本地验证。

### 4. 提交 PR 与自动验收放行
- PR 目标分支必须为 `main`。
- PR 正文需使用 GitHub 官方 Closing Keyword 关联目标 Issue（例如 `Closes #12`），并逐项勾选 **验收条件** 中的任务列表（`- [x]`）。
- **命令行自动合并（推荐日常流程）**：
  ```bash
  gh pr create --fill
  gh pr merge --auto --squash
  ```
  当 `Validate GitHub Configs & Workflows`、`Project Build & Test`、`Acceptance Gate` 全部通过且无未解决审查评论时，GitHub 原生将自动执行 Squash Merge、删除分支并自动关闭对应 Issue。
- **半自动确认流程（高风险变更）**：仅运行 `gh pr create --fill`，待门禁全绿并检查 `gh pr diff` 无误后，手动执行 `gh pr merge --squash --delete-branch`。

### 5. 版本发布（Release）
- 当对应 Milestone 的所有 Issue 关闭且 `main` 分支 CI 全绿后，推送语义化版本 Tag（如 `v0.1.0`）：
  ```bash
  git checkout main && git pull --ff-only
  git tag -s v0.1.0 -m "release: v0.1.0"
  git push origin v0.1.0
  ```
- `.github/workflows/release.yml` 将以 **Draft-first** 模式自动生成基于 `.github/release.yml` 分类的 Release Notes 并发布为 **Immutable Release**（自动锁定 Tag 与资产）。
