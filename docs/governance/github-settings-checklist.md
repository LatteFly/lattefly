# GitHub 平台设置与治理核对清单

本清单记录 `LatteFly/lattefly` 仓库的平台级配置状态。其中核心项已通过 `gh api` 自动化落地，仅少数与个人/组织视图相关的可选功能按需在网页端调整。

---

## 一、已通过 API 自动生效的设置

| 配置项 | 生效值 | 说明 / 验证命令 |
| :--- | :--- | :--- |
| **Git 对象格式** | `sha256`（64 位 OID） | `gh api /repos/LatteFly/lattefly/commits/main --jq '.sha \| length'` → `64` |
| **仓库可见性** | `Public` | 支持 Free 组织完整 Rulesets、Immutable Releases 与公开 CI |
| **PR 合并策略** | 仅允许 `Squash Merge`，开启 `allow_auto_merge`、`allow_update_branch` 与 `delete_branch_on_merge` | `squash_merge_commit_title: "PR_TITLE"`，`squash_merge_commit_message: "BLANK"`（防止脏提交污染主干） |
| **Immutable Releases** | 已开启 | `PUT /repos/LatteFly/lattefly/immutable-releases`（配合 `release.yml` Draft-first） |
| **Actions 默认权限** | `read` + 禁止 Actions Approve PR | `gh api /repos/LatteFly/lattefly/actions/permissions/workflow` |
| **Actions 安全策略** | `allowed_actions: "selected"` + **`sha_pinning_required: true`** | 组织级安全基线：所有非本地 Action 必须锁定完整 Commit SHA |
| **分支 Ruleset (`main-protection`)** | `active` | 禁删分支、禁强推、强制线性历史、强制走 PR（`required_approving_review_count: 0`、`allowed_merge_methods: ["squash"]`、必须解决所有 Review 对话）、3 个 Required Status Checks（`integration_id: 15368`，`strict: true`） |
| **标签 Ruleset (`semver-tag-protection`)** | `active` | 保护 `refs/tags/v*.*.*`，禁止更新与删除（`target: "tag"`） |
| **组织 Issue Types** | 已开启 | `Feature`、`Bug`、`Task`、`Design`、`Spike`（与 5 套表单完全对齐） |
| **安全扫描与防泄露** | 已开启 | `secret_scanning`、`secret_scanning_push_protection`、`dependabot_security_updates` 均为 `enabled` |
| **PR 与 Issue 标题校验** | 已开启 | `Acceptance Gate` 校验 PR Conventional Commits 标题；`issue-governance.yml` 校验 Issue `[<Type>]` 标题与类型一致性 |
| **受保护环境 (`automation`)** | 已开启 | 仅放行 `main` 分支与 `v*.*.*` 标签；存储 `LATTEFLY_APP_CLIENT_ID` 与 `LATTEFLY_APP_PRIVATE_KEY` |

---

## 二、按需在网页端确认的可选项

1. **个人账号 SSH Signing Key（推荐补充）**：
   - 本机已配置 `gpg.format=ssh` 对本地提交进行签名；如需让分支上的原始提交在 GitHub 页面同样显示 `Verified`，需在 **Personal Settings → SSH and GPG keys → New SSH key** 将 `~/.ssh/id_ed25519.pub` 以 **Key type: `Signing Key`** 额外添加一次（仅添加过 Authentication Key 时 GitHub 会标 `Unverified`）。
2. **GitHub Copilot Code Review（如账户已订阅 Copilot）**：
   - 路径：仓库 **Settings → Rules → Rulesets**（可新建独立规则或编辑规则），勾选 **Automatically request Copilot code review**（按需开启 `Review on each push`）。
   - 与 `required_review_thread_resolution: true` 配合，Copilot 提出的审阅建议会被强制要求处理完毕后才允许 Auto-Merge（自动合并）。
3. **GitHub Projects & Issue Status 同步**：
   - 在 `LatteFly` 组织新建 Project 看板后，开启 **Issue Status ↔ Project Status** 同步（`Backlog` / `Todo` / `In progress` / `In review` / `Done`）。
4. **Actions 数据保留天数检查**：
   - 路径：仓库/组织 **Settings → Actions → General → Artifact and log retention**（自 2026-10-01 起同步管辖 Checks、Workflow Runs 与 Statuses，默认 90 天）。
5. **本地 `gh` CLI 升级建议**：
   - 若希望在本机使用 `gh issue create --type/--parent` 或 `gh attestation verify`，建议后续从 GitHub CLI 官方 APT 源升级 `gh` 至最新版本（当前 Debian 默认源版本为 `v2.46.0`）。
