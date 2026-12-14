# 命令行日常开发与发布速查（CLI Workflow）

本手册面向单人单账户（`janssenkm`）+ AI 协作模式，覆盖从立项到发版全流程的命令行操作，最大限度减少网页端手工点击。

---

## 一、环境检查（一次性）

```bash
# 1. 确认当前目录为 SHA-256 仓库，且已启用防呆钩子
git rev-parse --show-object-format          # 输出: sha256
git config core.hooksPath .githooks         # 启用本地防误推/防 Claude 署名钩子

# 2. 确认 GitHub CLI 登录态
gh auth status
```

> 提示：若本机 `gh` 版本低于 `v2.94.0`（例如 Debian 源 `v2.46.0`），原生 `--type` / `--parent` 与 `gh actions-lock` 扩展需要升级 `gh` 至新版；在未升级前，下文已提供标准 `gh api` 等效命令，可 100% 替代网页操作。

---

## 二、Issue 与 Milestone 管理

### 1. 创建 Milestone
```bash
gh api --method POST /repos/LatteFly/lattefly/milestones \
  -f title="v0.1.0" \
  -f due_on="2027-01-15T00:00:00Z" \
  -f description="目标与验收标准（DoD）"
```

### 2. 创建带原生 Issue Type 的 Issue
```bash
# 创建 Feature / Bug / Task / Design / Spike（标题需匹配 [<Type>](<scope>): <摘要>）
gh api --method POST /repos/LatteFly/lattefly/issues \
  -f title="[Feature](ui): 支持多语言界面切换" \
  -f type="Feature" \
  -F milestone=2 \
  -f "assignees[]=janssenkm" \
  -f "labels[]=enhancement" \
  -f body="## 背景\n...\n\n## 验收标准\n- [ ] 验收项 1"
```

### 3. 挂载原生 Sub-issue（父子拆解）
> 注意：`sub_issue_id` 必须是子 Issue 的**全局数据库整数 `.id`**（用大写 `-F` 传整数），不是仓库编号 `.number`。

```bash
SUB_DB_ID=$(gh api /repos/LatteFly/lattefly/issues/12 --jq '.id')
gh api --method POST /repos/LatteFly/lattefly/issues/10/sub_issues \
  -F sub_issue_id="$SUB_DB_ID"
```

---

## 三、分支开发与零手动 Approve 自动验收放行

### 1. 基于最新 `main` 切分支并推进原生状态
```bash
# 切分支开工前将原生 Issue Status 更新为 In progress
gh api --method PATCH -H "Accept: application/vnd.github+json" -H "X-GitHub-Api-Version: 2026-03-10" \
  /repos/LatteFly/lattefly/issues/12 -f status="In progress" --jq '{number, status}'

git checkout main && git pull --ff-only
git checkout -b 12-short-slug
```

### 2. 开发、本地验证与提交
- AI 工具遵守 `AGENTS.md`，草稿与 L1 POC 放 `staging/<Milestone>/12-short-slug/`（被 `.gitignore` 忽略）。
- 本地校验通过后正常提交并推送：
  ```bash
  git add <files>
  git commit -m "feat(ui): 实现 XXX 功能"
  git push -u origin 12-short-slug
  ```

### 3. 提 PR 路线 A：全自动放行（推荐日常变更）
> PR 标题必须符合 Conventional Commits（如 `feat(ui): ...`、`fix(core): ...`、`docs(governance): ...`）。

```bash
gh pr create --base main --head 12-short-slug --fill
gh pr merge --auto --squash
```
- **运行机制**：当 `Validate GitHub Configs & Workflows`、`Project Build & Test`、`Acceptance Gate` 全部绿灯，且不存在未解决的审查评论时，GitHub 原生自动执行 **Squash Merge** 到 `main`、删除远端分支并自动关闭 `#12`。
- 若连续执行多个任务，务必轮询等待前一个 PR 合并后再切下一分支：
  ```bash
  gh pr view --json state,mergedAt
  ```

### 4. 提 PR 路线 B：验收通过推荐合入（高风险变更）
```bash
gh pr create --base main --head 12-short-slug --fill
gh pr checks --watch
# 查看 Acceptance Gate Job Summary 与差异后决定合入：
gh pr diff
gh pr merge --squash --delete-branch
```

---

## 四、版本发布（Immutable Releases）

当 Milestone 下所有 Issue 关闭且 `main` 全绿后：

```bash
git checkout main && git pull --ff-only
git tag -s v0.1.0 -m "release: v0.1.0"
git push origin v0.1.0
```

推送符合严格 SemVer 的 `v*.*.*` Tag 后，`.github/workflows/release.yml` 自动执行 **Draft-first** 发布并锁定为 **Immutable Release**（`semver-tag-protection` 禁止删除或覆盖已发布 Tag）。

---

## 五、Workflow Action 依赖更新与 `actions.lock`

1. `LatteFly` 组织启用了 `sha_pinning_required: true`，新增或修改工作流时必须锁定完整 Commit SHA 并附 `# vX.Y.Z` 注释；
2. Dependabot 每周自动巡检 `.github/workflows/*.yml` 中的 Action 提交哈希；
3. 当本地 `gh` 升级至新版后，可进一步安装 `gh actions-lock` 生成 `.github/workflows/actions.lock`（`ci.yml` 已预留 `--verify` 钩子位）：
   ```bash
   gh extension install github/gh-actions-lock
   gh actions-lock
   ```
