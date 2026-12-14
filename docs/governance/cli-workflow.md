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

> 提示：若本机 `gh` 版本低于 `v2.94.0`（例如 Debian 源 `v2.46.0`），原生 `--type` / `--parent` 与 `gh attestation` 需要升级 `gh` 至新版；在未升级前，下文已提供标准 `gh api` 等效命令，可 100% 替代网页操作。

---

## 二、Issue 与 Milestone（里程碑）管理

### 1. 创建 Milestone（整数主里程碑 / 一层小数修订）
```bash
gh api --method POST /repos/LatteFly/lattefly/milestones \
  -f title="M1: 核心骨架" \
  -f due_on="2027-01-15T00:00:00Z" \
  -f description="目标与验收条件（DoD）"
```

### 2. 创建带原生 Issue Type 的 Issue
> 注意：Bash 中双引号内的 `\n` 不会被自动转义为换行；多行 Markdown 正文请使用 `$'...'`（ANSI-C quoting）或 Here Document（`<<'EOF'`）。

```bash
# 创建 Feature / Bug / Task / Design / Spike（零星小修可省略 milestone 字段）
BODY=$(cat <<'EOF'
## 目标
...

## 验收条件
- [ ] 验收项 1
EOF
)

gh api --method POST /repos/LatteFly/lattefly/issues \
  -f title="[Feature](ui): 支持多语言界面切换" \
  -f type="Feature" \
  -F milestone=3 \
  -f "assignees[]=janssenkm" \
  -f "labels[]=enhancement" \
  -f body="$BODY"
```

### 3. 挂载原生子 Issue（Sub-issue）
> 注意：`sub_issue_id` 必须是子 Issue 的**全局数据库整数 `.id`**（用大写 `-F` 传整数），不是仓库编号 `.number`。

```bash
SUB_DB_ID=$(gh api /repos/LatteFly/lattefly/issues/12 --jq '.id')
gh api --method POST /repos/LatteFly/lattefly/issues/10/sub_issues \
  -F sub_issue_id="$SUB_DB_ID"
```

### 4. 挂载、查询与移除原生 Issue Dependencies（`blocked_by`）
> 注意：挂载/移除时传入的 `issue_id` 同样必须是阻塞方 Issue 的**全局数据库整数 `.id`**（用 `-F` 传整数）。

```bash
# 1. 查询某 Issue 的阻塞项（若返回非空且含 open 项，开工前须先核对）
gh api -H "Accept: application/vnd.github+json" -H "X-GitHub-Api-Version: 2026-03-10" \
  /repos/LatteFly/lattefly/issues/26/dependencies/blocked_by --jq '.[] | {number, state, title}'

# 2. 为 #26 添加被 #32 阻塞关系
BLOCKER_DB_ID=$(gh api /repos/LatteFly/lattefly/issues/32 --jq '.id')
gh api --method POST -H "Accept: application/vnd.github+json" -H "X-GitHub-Api-Version: 2026-03-10" \
  /repos/LatteFly/lattefly/issues/26/dependencies/blocked_by -F issue_id="$BLOCKER_DB_ID"

# 3. 解除阻塞关系
gh api --method DELETE -H "Accept: application/vnd.github+json" -H "X-GitHub-Api-Version: 2026-03-10" \
  "/repos/LatteFly/lattefly/issues/26/dependencies/blocked_by/${BLOCKER_DB_ID}"
```

---

## 三、分支开发与 Auto-Merge（自动合并）放行

### 1. 检查阻塞依赖、切分支并推进 Issue Status
```bash
# 开工前软检查当前 Issue 是否仍有未关闭的 blocked_by 阻塞项
gh api -H "Accept: application/vnd.github+json" -H "X-GitHub-Api-Version: 2026-03-10" \
  /repos/LatteFly/lattefly/issues/12/dependencies/blocked_by --jq '.[] | select(.state == "open") | {number, title}'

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

### 3. 提 PR 路线 A：Auto-Merge（自动合并，推荐日常变更）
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

### 4. 提 PR 路线 B：半自动人工确认合入（高风险或触及治理关键路径时强制）
```bash
gh pr create --base main --head 12-short-slug --fill
gh pr checks --watch
# 查看 Acceptance Gate Job Summary 与差异后决定合入：
gh pr diff
gh pr merge --squash --delete-branch
```

---

## 四、里程碑收官与版本发布（Immutable Releases）

当 Milestone 下**除最终收官 Issue 外**所有必需实施 Issue 关闭且 `main` 全绿后，按以下顺序收官：

1. **沉淀阶段总结**：在仍处于 Open 的收官 Issue（单主题总控父 Issue 如 `#21`，或收口 `[Task](release)`）评论区写出交付清单、关键验证结论与转 `Backlog` 项。
2. **同步更新 `README.md` 并关闭收官 Issue**：提交收官 PR 更新根目录 `README.md` 的项目宣传与阶段进度汇报，正文显式写 `Closes #<收官Issue>`，合并至 `main` 后自动关闭收官 Issue。
3. **发版打 Tag（仅发版里程碑）**：推送符合严格 SemVer 的签名 Tag（`v*.*.*`），由 `.github/workflows/release.yml` 自动执行 **Draft-first** 发布并锁定为 **Immutable Release**（`semver-tag-protection` 禁止删除或覆盖已发布 Tag）：

```bash
git checkout main && git pull --ff-only
git tag -s v0.1.0 -m "release: v0.1.0"
git push origin v0.1.0
```

4. **关闭 Milestone（永久留档，严禁删除）**：经维护者批准后关闭对应里程碑（历史记录永久留存在 GitHub `Closed` 列表）：

```bash
gh api --method PATCH /repos/LatteFly/lattefly/milestones/<number> -f state="closed" --jq '{number, title, state}'
```

---

## 五、Workflow Action 依赖更新与 SHA 锁定

1. `LatteFly` 组织启用了 `sha_pinning_required: true`，新增或修改工作流时所有非本地 `uses:` 必须锁定完整 Commit SHA 并附 `# vX.Y.Z` 注释（`ci.yml` 会在 PR 阶段强检）；
2. Dependabot 每周自动巡检 `.github/workflows/*.yml` 中的 Action 提交哈希并按 `chore(deps)` 前缀提交更新 PR。
