# Issue、里程碑与协同研发总规范

本规范基于 `LatteFly` 组织原生配置与 **2026-12 GitHub 最新默认特性**制定，适用于人工维护者与所有 AI 编码代理。

---

## 一、里程碑（Milestone）管理规范

### 1. 编号规则（整数主线 + 一层小数修正）
- **主里程碑一律使用整数**：`M0`、`M1`、`M2`...（进入软件发版期后可附版本映射，如 `M1 (v0.1.0): 核心骨架`）。
- **已关闭里程碑的补充或修正一律使用一层小数**：`M0.1`、`M0.2`、`M1.1`...（禁止套娃出现 `M0.1.1`）。
- **AI 权限边界**：除非用户明确指令，**AI 严禁擅自创建、修改或关闭任何 Milestone**；若判断需拆分新阶段，应先向用户提出建议等待拍板。

### 2. 已关闭里程碑的修正原则（不可变历史快照）
- **原则上不重开已关闭的里程碑**（尤其已配合 Immutable Releases 发布的版本里程碑）。
- **后续发现缺陷或漏项时**：
  - 正式发版里程碑（如 `v0.1.0`）发现紧急缺陷 → 新建补丁里程碑 `v0.1.1`（非紧急缺陷排入 `v0.2.0`）；
  - 治理/阶段里程碑（如 `M0`）发现补充或修订项 → 新建小数修订里程碑（如 `M0.1`）；
  - **Issue 处理**：不重开旧的已关闭 Issue，而是新建独立 Issue 并引用原编号（`Follow-up to #N`），走标准分支与 PR 闭环。

### 3. 未关闭里程碑的追加边界（防范围失控）
当里程碑仍处于 `open` 状态时，往其中新增 Issue 前必须先过一道判断：**“如果不做这一项，当前里程碑的既定目标还算不算完成？”**

| 情况 | 是否允许放进当前未关闭里程碑 | 标准处理 |
| :--- | :--- | :--- |
| 实现过程中发现的必需拆解 / 遗漏项 | ✅ 允许 | 新建对应类型 Issue 纳入当前里程碑与父 Issue |
| 当前阶段测试/联调暴露的阻塞性 Bug | ✅ 允许 | 新建 `Bug` 纳入当前里程碑，修完后再关闭里程碑 |
| 非阻塞的新想法、锦上添花优化 | ❌ 禁止加塞 | 照常新建 Issue 记录，但不挂当前里程碑（留在 `Backlog` 或排入下一里程碑） |

---

## 二、5 类原生 Issue Types 全规范

`LatteFly` 组织已原生启用以下 5 种互斥 Issue Type，仓库 [.github/ISSUE_TEMPLATE/](file:///../../.github/ISSUE_TEMPLATE/config.yml) 已全部对齐（禁止自建 `type:*` 标签）。

| Issue Type | 适用场景 | 层级定位 | 默认标签 | 标题格式要求 | 完成与关闭方式 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`Feature`** | 新功能、能力演进、跨端特性 | **推荐作父 Issue**，下挂 `Design`/`Spike`/`Task` | `enhancement` | `[Feature]` 或 `[Feature](<scope>)`: 摘要 | 所有必需 Sub-issues 完成后关闭（小需求可由 PR `Closes #N` 直关） |
| **`Bug`** | 缺陷、回归、异常行为 | 独立 Issue 或父 `Feature` 下子项 | `bug` | `[Bug]` 或 `[Bug](<scope>)`: 摘要 | 修复 PR（含回归验证）`Fixes #N` 关闭；无效/重复标 `Not planned` / `Duplicate` |
| **`Task`** | 原子开发任务、重构、CI/CD、文档、发版准备 | **主力原子执行单元**（Sub-issue） | 按需：`documentation` / `accessibility` 等 | `[Task]` 或 `[Task](<scope>)`: 摘要 | 对应 PR 使用 `Closes #N` 自动关闭 |
| **`Design`** | UI 视觉设计（Google Stitch）、桌面交互与前后端契约定稿 | 独立或作为 `Feature` 前置子项 | 按需：`documentation` | `[Design]` 或 `[Design](<scope>)`: 摘要 | 设计文档/契约 PR 合入后自动关闭；或评审 Pin 定稿后手动标 `Done` |
| **`Spike`** | 限时技术调研、可行性验证、POC 实验 | 独立或作为 `Feature` 前置子项 | 可选：`question` | `[Spike]` 或 `[Spike](<scope>)`: 摘要 | 输出结论到 Issue 评论 / `docs/spikes/` / `docs/adr/` 后**直接标 `Done` 关闭**（不强制代码 PR） |

### 标题与元数据三分法
1. **Issue 标题规范**：`^\[(Feature|Bug|Task|Design|Spike)\](\([a-z0-9][a-z0-9._/-]*\))?: [^\s].{1,120}$`，且标题 `[<Type>]` 必须与原生 Issue Type 一致。
2. **PR 标题规范（Conventional Commits）**：因主干采用 `PR_TITLE` + `BLANK` Squash 格式，PR 标题强制匹配：
   `^(feat|fix|docs|ci|chore|refactor|test|perf|style|build|revert)(\([a-z0-9][a-z0-9._/-]*\))?!?: [^\s].{1,100}$`
3. **排期与标签职责分离**：
   - **状态** → 只用 GitHub 原生 **Issue Status**（禁止造 `status:*` 标签）；
   - **轻重与排期** → 只用组织原生 **Issue Fields**（`Priority`：`Urgent`/`High`/`Medium`/`Low`；`Effort`：`High`/`Medium`/`Low`；`Start date`；`Target date`）；
   - **标签** → 严格保留 GitHub 官方默认 10 标签。

---

## 三、GitHub 原生 Issue 状态流转（7 状态机）

本仓直接使用 GitHub 2026 原生 **Issue Statuses**，配合仓库看板（Repository Boards）视图管理进度：

```text
Backlog ──(分配负责人/排期)──▶ Todo ──(切分支开工)──▶ In progress ──(开 Ready PR)──▶ In review ──(合并/验收)──▶ Done
   │                            │
   └──────────(不予实施 / 重复)──┴──────────────────────────────────────────────▶ Not planned / Duplicate
```

- **`Backlog`**：已登记待评估（未分配负责人）。
- **`Todo`**：已分配负责人、边界清楚、纳入排期。
- **`In progress`**：开工开发（关联 Draft PR 时原生触发；单人直接切分支开发时由 CLI/AI 执行 `PATCH status="In progress"`）。
- **`In review`**：PR 已提交且为 Ready for review，等待门禁与审查。
- **`Done`** / **`Not planned`** / **`Duplicate`**：已关闭终态（PR 合并通过 `Closes #N` 自动设为 `Done`）。

---

## 四、POC 与实验性工作分级治理

禁止把未收敛的实验代码直接推入 `main`，统一以 **`Spike`** Issue 承载，分两级隔离：

1. **L1 本地快速 POC（默认推荐）**：
   - 实验代码写在 `staging/<Milestone>/<issue-id>-<short-slug>/poc/`；
   - 到时间盒即停止，将测试数据与选型结论写入 Issue 评论或沉淀至 `docs/spikes/` / `docs/adr/`，然后直接关闭 `Spike`（`Done`）。
2. **L2 需远端 CI 验证的 POC**（如跨平台 Rust + Flutter 编译、FFI 打包验证）：
   - 推入独立临时分支 **`poc/<issue-id>-<short-slug>`** 触发远端 Actions 验证；
   - **严禁将 `poc/*` 分支合入 `main`**；验证完毕留存 Run 链接至 `Spike` 与 ADR，直接关闭试验 PR 并删除 `poc/*` 分支；正式工程代码另开 `Feature`/`Task` 从零规范实现。

---

## 五、Google Stitch（UI）+ Rust & Flutter 桌面端四拍协同规范

针对桌面端 **Rust（后端/核心引擎）+ Flutter（UI，中文为主 + 英文多语言）** 与 **Google Stitch** 设计画布，在每个业务里程碑（`M1`、`M2`...）内采用「四拍契约驱动」协同：

1. **第 1 拍：需求与技术排雷**：立项父 `Feature`；未知 FFI/性能/平台问题先开 `Spike` 出结论。
2. **第 2 拍：UI 定稿 + 契约冻结（核心握手点）**：
   - 子 `Design` Issue 在 Google Stitch 完成多屏设计，核查桌面窗口尺寸、键鼠/快捷键交互、中文主界面与英文长度溢出，完成 **Pin 定稿** 并归档 `docs/design/<feature>.md`；
   - 同步冻结 **Rust ↔ Flutter 接口契约**（命令、事件、数据结构、错误码与 `l10n` Key 清单），作为独立 PR 合入 `main`。
3. **第 3 拍：前后端双轨并行**：
   - Rust 侧按契约实现 Core 逻辑与单元测试；
   - Flutter 侧可借助 **Google Stitch MCP** 或导出结构生成 UI 骨架，**但必须映射到项目统一 `ThemeData` / Design Tokens 与 `.arb` 多语言资源，严禁硬编码颜色、间距或文本**，并先基于契约 Mock 验证桌面交互。
4. **第 4 拍：FFI 联调与验收封版**：接入真实 Rust Core 完成桌面端端到端联调与回归测试，关闭所有子项及父 `Feature`。

---

## 六、密钥与敏感凭据分级管理

1. **CI/CD 运行时密钥**（如 `LATTEFLY_APP_PRIVATE_KEY`、发布签名证书）→ 仅存于受保护的 **GitHub Environment Secrets**。
2. **本机开发与 MCP 密钥**（如 Google Stitch API Key、模型 CLI Key）→ 主备份放 **密码管理器**，本机放 `chmod 600` 用户目录配置；**严禁提交到任何仓库或放进 `/staging/`**。
3. **私有密钥仓库（如 `LatteFly/lattefly-secrets-backup`）**：只允许存放强加密密文（如 `SOPS + age` 加密文件）及不含明文值的密钥台账，**严禁存入明文私钥或 API Key**。

---

## 七、原生 Issue Statuses 全链路实测记录（`M0.1` 验证）

在 `M0.1` 实际执行过程中（Issue `#13`、`#14`，使用 Header `X-GitHub-Api-Version: 2026-03-10`），已通过真实 API 采样证实以下状态跃迁无需自建 Actions 脚本，**GitHub 原生自动流转即可完整覆盖**：

| 阶段动作 | 触发方式 | 实测 `status` 返回值 |
| :--- | :--- | :--- |
| 无 `assignee` 创建 Issue `#13` | GitHub 原生默认 | `Backlog`（`id: 2`, `category: backlog`） |
| `PATCH` 分配负责人 `janssenkm` | GitHub 原生自动流转 | `Todo`（`id: 3`, `category: planned`） |
| 切分支开工前更新状态 | CLI/AI 执行 `PATCH status="In progress"` | `In progress`（`id: 4`, `category: started`） |
| 创建非 Draft PR 关联 `Closes #13` / `#14` | GitHub 原生自动流转（6 秒后回读） | `In review`（`id: 8`, `category: started`） |
| `gh pr merge --auto --squash` 自动合入 | GitHub 原生自动关闭并置完成 | `Done`（`id: 5`, `category: completed`, `state: closed`） |
