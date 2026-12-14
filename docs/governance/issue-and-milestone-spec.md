# Issue、里程碑与协同研发总规范

本规范基于 `LatteFly` 组织原生配置与 **2026-12 GitHub 最新默认特性**制定，适用于人工维护者与所有 AI 编码代理。

---

## 零、治理术语表（全仓唯一口径）

| 标准术语 | 含义与唯一写法 |
| :--- | :--- |
| **Milestone（里程碑）** | 交付阶段：`M<N>: <主题>`（发版期可写 `M<N> (vX.Y.Z): <主题>`）；已关闭里程碑的修订用 `M<N>.<k>: <主题>`；`vX.Y.Z` 专指 Git Tag / Release |
| **父 Issue / 子 Issue（Sub-issue）** | 通过 GitHub 原生 Sub-issues 关联的层级工作项 |
| **Issue Type** | 互斥工作类型：`Feature`、`Bug`、`Task`、`Design`、`Spike` |
| **Issue Status** | 原生 7 阶段生命周期：`Backlog`、`Todo`、`In progress`、`In review`、`Done`、`Not planned`、`Duplicate` |
| **验收条件** | Issue 与 PR 中统一使用的完成判定清单（英文简称 DoD） |
| **Auto-Merge（自动合并）** | GitHub 原生在所有门禁通过后自动 Squash 合并至 `main` 的机制（`gh pr merge --auto --squash`） |
| **`LatteFly Automation`** | 组织级私有 GitHub App（Bot 身份 `lattefly-automation[bot]`，环境 `automation`，变量 `LATTEFLY_APP_CLIENT_ID`） |
| **`/staging/` 本地工作台** | 本地未入库草稿目录，按 `staging/<Milestone>/<issue-id>-<short-slug>/` 与 `staging/_inbox/` 组织 |

---

## 一、里程碑（Milestone）管理规范

### 1. 编号规则（整数主线 + 一层小数修正）
- **主 Milestone（里程碑）一律使用整数**：`M0`、`M1`、`M2`...（进入软件发版期后可附版本映射，如 `M1 (v0.1.0): 核心骨架`）。
- **已关闭里程碑的补充或修正一律使用一层小数**：`M0.1`、`M0.2`、`M1.1`...（禁止套娃出现 `M0.1.1`）。
- **AI 权限边界**：除非用户明确指令，**AI 严禁擅自创建、修改或关闭任何 Milestone**；若判断需拆分新阶段，应先向用户提出建议等待拍板。

### 2. 并行里程碑与跨里程碑问题处理
- **同一版本不按职能拆里程碑**：如某版本的“前端主题设计”与“后端算法实现”同时交付，应归属在**同一个里程碑**下，拆为多个独立父 Issue 并行推进。
- **跨里程碑并行上限**：仅在前置设计与旧版补丁场景允许跨里程碑并行，单人节奏下同时处于 `open` 状态的里程碑建议不超过 **2 个**；每个 PR 严格只归属 1 个里程碑下的 1 个 Issue。
- **发现另一个里程碑的问题（严禁夹带进当前 PR）**：

| 目标里程碑状态 | 问题体量 | 标准处理 |
| :--- | :--- | :--- |
| **已关闭** | **单点小修**（1 个 PR 可解决，无需发新 Tag） | **不重开旧里程碑，也不开新里程碑**；建 1 个无里程碑的 `Bug`/`Task`（注明 `Follow-up to M<N> / #<id>`）走独立 PR |
| **已关闭** | **成组问题 / 需发补丁版**（≥2 个关联 Issue 或需打 Tag） | **不重开旧里程碑**；向用户建议新建一层小数修订里程碑（如 `M0.2` / `v0.1.1`） |
| **正在开启** | 达成该里程碑既定目标的漏项或阻塞 Bug | 建 Issue 直接挂入**那个正在开启的里程碑**，单独切分支修复 |
| **正在开启** | 非阻塞新想法 | 建 Issue 留空里程碑，放入 `Backlog` |

### 3. 4 档立项与修复决策矩阵（AI 审核与立项必依）

| 档位 | 修复路线 | 适用条件 |
| :--- | :--- | :--- |
| **档位 1** | **无里程碑直修（单 Issue + 单 PR）** | 孤立小改（单个 PR 可闭环）、不改变既有里程碑交付目标、不触发发版 Tag |
| **档位 2** | **并入当前活跃里程碑** | 达成当前未关闭里程碑既定目标的必需漏项或阻塞 Bug |
| **档位 3** | **新建一层小数修订里程碑（`M<N>.<k>`）** | 针对已关闭里程碑的成组问题（≥2 个关联 Issue）、成体系规范修订或需发补丁版（须先获用户批准） |
| **档位 4** | **新建整数主里程碑（`M<N>`）或暂存 `Backlog`** | 全新产品阶段目标（须用户拍板）或非阻塞新想法（留 `Backlog`） |

### 4. 未关闭里程碑的追加边界（防范围失控）
当里程碑仍处于 `open` 状态时，往其中新增 Issue 前必须先过一道判断：**“如果不做这一项，当前里程碑的既定目标还算不算完成？”**

| 情况 | 是否允许放进当前未关闭里程碑 | 标准处理 |
| :--- | :--- | :--- |
| 实现过程中发现的必需拆解 / 遗漏项 | ✅ 允许 | 新建对应类型 Issue 纳入当前里程碑与父 Issue |
| 当前阶段测试/联调暴露的阻塞性 Bug | ✅ 允许 | 新建 `Bug` 纳入当前里程碑，修完后再关闭里程碑 |
| 非阻塞的新想法、锦上添花优化 | ❌ 禁止加塞 | 照常新建 Issue 记录，但不挂当前里程碑（留在 `Backlog` 或排入下一里程碑） |

### 5. 里程碑父 Issue 组织边界（不强制 1:1 总控壳子）
不强制每个 Milestone 都建 1 个总控父 Issue，按里程碑体量与耦合度分层处理：

| 里程碑类型 | 适用范围 | 父 Issue 组织方式 | 收口方式 |
| :--- | :--- | :--- | :--- |
| **单主题 / 小型里程碑** | 治理、纯基建或强耦合单阶段（子项 ≤ 6，如 `M0`、`M0.1`、`M1`） | 允许建 **1 个总控父 Issue**（`Task` / `Feature`）下挂全部 Sub-issues，便于看板追踪全局清单 | 总控父 Issue 随最后收官任务关闭 |
| **多模块业务里程碑** | 包含多个独立并行能力模块（如 `M2`–`M14`） | **不建里程碑总控空壳 Issue**；直接在 Milestone 下并列建 **2~4 个模块级父 `Feature`**，各自走第五节「四拍协同」；Milestone `description` 负责写清阶段目标与整体 DoD | 需要跨模块联调、阶段总检或发版打 Tag 时，按需建 1 个收口 `[Task](release)` |

### 6. 里程碑收官总结与 `README.md` 更新规范
根目录 `README.md` 定位为**项目宣传与阶段进度汇报**（产品定位、核心亮点、安装/使用说明、规范入口、当前活跃里程碑进度与已收官里程碑成果摘要）；内部细则留存 `docs/governance/`，不在 `README.md` 堆砌流程条文。

关闭任何 Milestone 前，必须依次完成以下 5 步收官动作（**解决收官 PR 与 `Acceptance Gate` 的 Open Issue 门禁衔接**）：
1. **核对实施项清零（保留 1 个收官 Issue 为 Open）**：确认当前 Milestone 下**除最终收官 Issue（单主题里程碑的总控父 Issue 如 `#21`，或多模块里程碑的收口 `[Task](release)`）外**，其余必需实施 Issue 均已关闭，非阻塞后续想法已移入 `Backlog` 或下一里程碑；
2. **沉淀阶段总结**：在仍处于 Open 的收官 Issue 评论区写出阶段总结，涵盖核心交付清单、关键验证/基准结论、已知局限与转 `Backlog` 项；
3. **同步更新 `README.md` 并关闭收官 Issue**：提交收官 PR 更新根目录 `README.md`（刷新项目宣传描述、沉淀刚收官里程碑的成果摘要、更新当前活跃里程碑状态），正文显式使用 **`Closes #<收官Issue编号>`**（满足 `Acceptance Gate` 须关联本仓 Open Issue 的规则），等待 `main` 分支 CI 全绿并合入后自动关闭收官 Issue；
4. **发版打 Tag（若对应正式版本 `vX.Y.Z`）**：按 `docs/governance/cli-workflow.md` 推送签名 Tag 触发 Draft-first Release；
5. **确认关闭与永久留档**：经用户确认后将 Milestone 状态置为 `closed`。**已关闭 Milestone 永久留档在 GitHub `Closed` 列表中用于历史追溯，严禁删除。**

---

## 二、5 类原生 Issue Types 全规范

`LatteFly` 组织已原生启用以下 5 种互斥 Issue Type，仓库 [Issue 模板配置](../../.github/ISSUE_TEMPLATE/config.yml) 已全部对齐（禁止自建 `type:*` 标签）。

| Issue Type | 适用场景 | 层级定位 | 默认标签 | 标题格式要求 | 完成与关闭方式 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`Feature`** | 新功能、能力演进、跨端特性 | **推荐作父 Issue**，下挂 `Design`/`Spike`/`Task` | `enhancement` | `[Feature]` 或 `[Feature](<scope>)`: 摘要 | 所有必需子 Issue（Sub-issues）完成后关闭（小需求可由 PR `Closes #N` 直关） |
| **`Bug`** | 缺陷、回归、异常行为 | 独立 Issue 或父 `Feature` 下的子 Issue | `bug` | `[Bug]` 或 `[Bug](<scope>)`: 摘要 | 修复 PR（含回归验证）`Fixes #N` 关闭；无效/重复标 `Not planned` / `Duplicate` |
| **`Task`** | 原子开发任务、重构、CI/CD、文档、发版准备 | **主力原子执行单元**（Sub-issue） | 按需：`documentation` / `accessibility` 等 | `[Task]` 或 `[Task](<scope>)`: 摘要 | 对应 PR 使用 `Closes #N` 自动关闭 |
| **`Design`** | UI 视觉设计（Google Stitch）、桌面交互与前后端契约定稿 | 独立或作为 `Feature` 前置子 Issue | 按需：`documentation` | `[Design]` 或 `[Design](<scope>)`: 摘要 | 设计文档/契约 PR 合入后自动关闭；或评审 Pin 定稿后手动标 `Done` |
| **`Spike`** | 限时技术调研、可行性验证、POC 实验 | 独立或作为 `Feature` 前置子 Issue | 可选：`question` | `[Spike]` 或 `[Spike](<scope>)`: 摘要 | 输出结论到 Issue 评论 / `docs/spikes/` / `docs/adr/` 后**直接标 `Done` 关闭**（不强制代码 PR） |

### 标题与元数据三分法
1. **Issue 标题规范**：`^\[(Feature|Bug|Task|Design|Spike)\](\([a-z0-9][a-z0-9._/-]*\))?: [^\s].{1,120}$`，且标题 `[<Type>]` 必须与原生 Issue Type 一致。
2. **PR 标题规范（Conventional Commits）**：因主干采用 `PR_TITLE` + `BLANK` Squash 格式，PR 标题强制匹配：
   `^(feat|fix|docs|ci|chore|refactor|test|perf|style|build|revert)(\([a-z0-9][a-z0-9._/-]*\))?!?: [^\s].{1,100}$`
3. **排期与标签职责分离**：
   - **状态** → 只用 GitHub 原生 **Issue Status**（禁止造 `status:*` 标签）；
   - **轻重与排期** → 只用组织原生 **Issue Fields**（`Priority`：`Urgent`/`High`/`Medium`/`Low`；`Effort`：`High`/`Medium`/`Low`；`Start date`；`Target date`）；
   - **标签** → 严格保留 GitHub 官方默认 10 标签。

### 验收清单职责统一口径与跨入口最低正文要求
1. **验收清单职责分离（不重复双份维护）**：
   - **Issue**：保存原始需求、范围边界与验收标准（无需在关闭后机械回填正文的 `- [ ]` 勾选项）；
   - **PR**：保存逐项完成勾选（`- [x]`）与实际运行的命令/测试验证记录；
   - **`Spike` / 无 PR `Design`**：在评论区（及 `docs/spikes/` / `docs/design/`）沉淀最终结论与定稿引用；
   - **收官父 Issue**：在评论区沉淀阶段总结与转 `Backlog` 项。
2. **网页表单 / CLI / API 建单最低正文要素**：

| Issue Type | 最低正文要求 |
| :--- | :--- |
| **`Feature`** | 目标、范围边界、验收条件 |
| **`Task`** | 任务目标、交付物、验收条件 |
| **`Bug`** | 运行环境、复现步骤、实际结果与预期结果 |
| **`Design`** | 设计范围、定稿产物路径、契约冻结条件 |
| **`Spike`** | 待验证问题、时间盒、L1/L2 实验方式、结论去向 |

---

## 三、GitHub 原生 Issue 状态流转与原生阻塞依赖

本仓直接使用 GitHub 2026 原生 **Issue Statuses** 与原生 **Issue Dependencies（`blocked_by` / `blocking`）**，配合仓库看板（Repository Boards）视图管理进度：

```text
Backlog ──(分配负责人/排期)──▶ Todo ──(切分支开工)──▶ In progress ──(开 Ready PR)──▶ In review ──(合并/验收)──▶ Done
   │                            │
   └──────────(不予实施 / 重复)──┴──────────────────────────────────────────────▶ Not planned / Duplicate
```

- **`Backlog`**：已登记待评估（未分配负责人）。
- **`Todo`**：已分配负责人、边界清楚、纳入排期。
- **`In progress`**：开工开发（关联 Draft PR 时原生触发；单人直接切分支开发时由 CLI/AI 执行 `PATCH status="In progress"`；父 `Feature` 下首个子项开工时联动置为 `In progress`；若开发任务暂缓搁置，回退至 `Todo` 并备注原因）。
- **`In review`**：PR 已提交且为 Ready for review，等待门禁与审查。
- **`Done`** / **`Not planned`** / **`Duplicate`**：已关闭终态（PR 合并通过 `Closes #N` 自动设为 `Done`）。

### 原生 Issue Dependencies（`blocked_by`）轻量使用细则
1. **与 Sub-issues 严格正交**：`Sub-issues` 表达层级归属（父包含子），`blocked_by` 仅表达**实质性的前后置执行阻塞**（如未冻结契约无法开工编码），**禁止过度连线**（同父下无强依赖的子项保持无阻塞，支持多 AI 并行）。
2. **外部阻塞不造状态标签**：等待第三方授权、苹果/微软商店审核或硬件到货等外部阻塞，一律保持原生 Status（如 `Todo` / `In progress`）并在评论区留痕，严禁自建 `status:blocked` 标签。
3. **开工前软检查**：切分支开工前通过 API 检查当前 Issue 的 `blocked_by` 列表；若存在未关闭阻塞项，须先确认阻塞是否已解决或调整开工顺序（作为研发软提醒，不增加 CI 硬门禁）。
4. **`M1` 原生 `blocked_by` 实测配置**：已在 `M1` 真实配置并 API 回读验证——`#24`、`#25` 均仅 `blocked_by #23`（可并行推进）；`#26` 配置 `blocked_by #23, #24, #32`（需待工程骨架与工作台 Design 契约冻结后再编码）。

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

1. **第 1 拍：需求与技术排雷**：立项父 `Feature`；按[模块前置调研规范](research-spec.md)复核已有资料，未知 FFI、性能、平台或其他关键问题先开 `Spike`。在父 Issue 记录可实施边界，仅把实质阻塞项设为对应工作的 `blocked_by`。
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
| `gh pr merge --auto --squash` Auto-Merge（自动合并） | GitHub 原生自动关闭并置完成 | `Done`（`id: 5`, `category: completed`, `state: closed`） |
