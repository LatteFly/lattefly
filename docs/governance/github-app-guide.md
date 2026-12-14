# LatteFly 组织级私有 GitHub App 注册与安全接入指南

本指南说明 `LatteFly` 组织已注册的私有 GitHub App **`LatteFly Automation`**（Bot 身份 `lattefly-automation[bot]`，Client ID：`Iv23liNd4DiBIRladdo8`，安装 ID：`192761820`）的权限边界与调用规范。

---

## 一、什么时候需要它？（与内置 `GITHUB_TOKEN` 的分工）

| 场景 | 推荐令牌 | 原因 |
| :--- | :--- | :--- |
| 普通 PR 检查（CI、Acceptance Gate） | 内置 `GITHUB_TOKEN` | 自动签发销毁、零私钥维护、最小权限 |
| 受控自动化流程**创建 PR 或推送 Tag 并触发下游 CI/Release** | 组织级 GitHub App | `GITHUB_TOKEN` 默认不触发下游工作流，App 令牌可正常触发 |
| `LatteFly` 组织跨仓库模板同步与统一治理 | 组织级 GitHub App | `GITHUB_TOKEN` 仅限当前仓库；App 可按需跨仓复用且替代 Classic PAT |
| 区分机器操作与个人账号 `janssenkm` 的审计记录 | 组织级 GitHub App | 明确归属为 `lattefly-automation[bot]` |

---

## 二、四条不可逾越的安全红线

1. **绝不加入 Rulesets 的 `bypass_actors`**：该 App 发出的 PR 必须和人类一样通过全部 CI 与 Acceptance Gate 检查；禁止“既能 Bypass Ruleset 又能写 PR”的权限串联。
2. **绝不做“伪自动 Approve”**：不要用 App 给维护者自己的 PR 点批准去凑人数；单人阶段保持 `required_approving_review_count: 0` + 强自动化门禁即可。
3. **安装范围与凭据双隔离**：
   - 安装时仅选 **Only select repositories（`LatteFly/lattefly`）**，按需逐仓扩展，禁止选 All repositories；
   - `CLIENT_ID` 与 `PRIVATE_KEY` **严禁放入普通 Repository Secrets**（避免 `pull_request` 工作流接触），只存入受保护的 **GitHub Environment**（例如 `automation`，Deployment Policy 仅放行 `refs/heads/main` 与 `refs/tags/v*.*.*`）。
4. **调用期二次降权**：每次使用 `actions/create-github-app-token` 时，显式传入当前 Job 所需的最小 `repositories` 与 `permissions` 子集（令牌最长有效 1 小时并自动过期）。

---

## 三、2 分钟网页端注册清单

> 因 GitHub 安全限制，创建私有 GitHub App 需在组织网页完成一次登记（后续全靠 CLI/Actions 使用）。

1. 登录拥有 `LatteFly` Owner 权限的账号，打开：**`LatteFly` 组织 → Settings → Developer settings → GitHub Apps → New GitHub App**。
2. **基本信息**：
   - `GitHub App name`：`lattefly-automation`（若被占用可加组织/年份后缀）
   - `Homepage URL`：`https://github.com/LatteFly/lattefly`
   - **Webhook**：取消勾选 `Active`（仅用于 Actions 动态签发令牌，无需公网接收事件）
3. **2026 合规选项**：保持勾选 **Expire user authorization tokens**；**Where can this GitHub App be installed?** 选择 **Only on this account**。
4. **Repository permissions（严格最小化）**：
   - `Metadata`：`Read-only`
   - `Contents`：`Read and write`
   - `Issues`：`Read and write`
   - `Pull requests`：`Read and write`
   - 其余全部保持 `No access`。
5. 点击 **Create GitHub App** → 记录页面上的 **Client ID**（或 App ID）→ 进入 Credentials 生成 Private Key 并下载 `.pem` 私钥。
6. 左侧 **Install App** → 选择安装到 **`LatteFly`** → **Only select repositories** → 仅勾选 `lattefly`。
7. 在仓库或组织创建受保护 Environment **`automation`**（Deployment branches and tags policy 选 `Selected branches and tags`，仅放行 `main` 与 `v*.*.*`）：
   - 添加 Environment variable：`LATTEFLY_APP_CLIENT_ID`（推荐，替代已废弃的 `app-id` 输入）
   - 添加 Environment secret：`LATTEFLY_APP_PRIVATE_KEY`（粘贴 `.pem` 内容）
   - 确认完成后立即删除本地下载的 `.pem` 文件。

---

## 四、工作流标准调用模板（2026-12-14 SHA 锁定合规）

```yaml
jobs:
  automated-maintenance:
    runs-on: ubuntu-24.04
    environment: automation
    permissions:
      contents: read
    steps:
      - name: Generate scoped installation token
        id: app-token
        uses: actions/create-github-app-token@f418cff399f7aef4c2f0ad47e25ca7a6abbdd6fc # v3.4.0
        with:
          client-id: ${{ vars.LATTEFLY_APP_CLIENT_ID }}
          private-key: ${{ secrets.LATTEFLY_APP_PRIVATE_KEY }}
          owner: ${{ github.repository_owner }}
          repositories: ${{ github.event.repository.name }}
          # 按需最小二次降权示例：
          permission-contents: write
          permission-pull-requests: write

      - name: Checkout with scoped app token
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          token: ${{ steps.app-token.outputs.token }}
          persist-credentials: false
```
