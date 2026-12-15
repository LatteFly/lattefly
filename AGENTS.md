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
5. **编号规范（不补零）**：全项目业务与治理编号统一采用不补零自然数（如 `M1`、`ADR-1`、`#1`，ADR 文件名为 `adr-<N>-<slug>.md`，模板为 `docs/adr/_template.md`）；仅 ISO-8601 日期（`YYYY-MM-DD`）、十六进制哈希/色值及时间戳数据库迁移脚本保留标准定长格式。
6. **`README.md` 定位（项目宣传与进度汇报）**：根目录 `README.md` 面向用户与协作者，承担**项目宣传**（产品定位、核心亮点、安装/使用与规范导航）与**阶段进度汇报**（当前活跃里程碑状态与已收官里程碑成果摘要）；冗长的内部治理细则沉淀到 `docs/governance/`，不堆砌在 `README.md`。

---

## 三、Issue 驱动与 Git / GitHub 开发铁律

1. **无 Issue 不正式开发（AI 严禁擅自建/关里程碑）**：
   - 任何正式代码或配置修改，都必须先有对应的 GitHub Issue；创建 Issue 前先检索 `gh issue list --state open` 防重复。
   - **里程碑编号与修正规则**：主 Milestone（里程碑）一律用整数（`M0`、`M1`、`M2`...）；已关闭里程碑绝不重开，补充或修正统一新建一层小数里程碑（`M0.1`、`M0.2`...）；未关闭里程碑仅允许补充达成既定目标的漏项或阻塞 Bug，非阻塞想法只进 `Backlog` 或下一里程碑。
   - **并行里程碑与跨里程碑问题纪律**：同一版本的前后端工作在同一里程碑下拆多个父 Issue 并行，不按职能拆多个里程碑；跨里程碑并行（如前置设计或旧版补丁）同时最多保持 2 个活跃里程碑；推进当前里程碑时发现另一里程碑的问题，**严禁夹带进当前 PR**，必须按目标里程碑状态与下表矩阵另建 Issue 处理。
   - **里程碑父 Issue 组织边界**：不强制每个 Milestone 建 1:1 总控空壳 Issue。**单主题/小型里程碑**（如治理、纯基建，子项 ≤ 6）允许建 1 个总控父 Issue 统筹子项；**多模块业务里程碑**直接并列建 2~4 个模块级父 `Feature`，各按四拍协同推进，跨模块联调或发版收口按需建 1 个 `[Task](release)`。
   - **里程碑收官总结与 `README.md` 同步**：关闭任何 Milestone 前，保持 1 个收官 Issue（单主题总控父 Issue 或收口 `[Task](release)`）为 Open，待其余实施 Issue 均关闭后在该收官 Issue 评论区沉淀阶段总结，再通过独立 PR 同步更新根目录 `README.md` 并以 `Closes #<收官Issue>` 自动关闭它；全部通过且经用户确认后再关闭 Milestone（已关闭 Milestone 永久留档，不删除）。
   - **变更归属与立项决策矩阵（4 档）**（AI 在代码审核、系统审计或收到修复需求时必须先按此评估）：
     - **档位 1（无里程碑直修）**：孤立小改（单个 PR 可闭环）、不改变既有里程碑交付目标、不触发发版 Tag → 建 1 个不挂 Milestone 的 `Task`/`Bug` 走 PR；
     - **档位 2（并入当前活跃里程碑）**：达成当前未关闭里程碑既定目标的必需漏项或阻塞 Bug → 挂入当前活跃里程碑及对应父 Issue；
     - **档位 3（新建一层小数修订里程碑 `M<N>.<k>`）**：针对已关闭里程碑的成组问题（≥2 个关联 Issue）、成体系规范修订或需发补丁版（如 `v0.1.1`）→ 先向用户建议，获批后创建；
     - **档位 4（新建整数主里程碑 `M<N>` 或暂存 `Backlog`）**：全新产品阶段目标，或与当前无关的非阻塞新想法 → 非阻塞想法留 `Backlog`，新主阶段须由用户拍板创建。
   - 除非用户明确指令，**AI 严禁擅自创建、修改或关闭 Milestone**；发现需拆阶段或非阻塞优化时，应先向用户建议并等待决定。
   - 必须从组织已启用的 5 种原生 Issue Type（`Feature`/`Bug`/`Task`/`Design`/`Spike`）中择一，Issue 标题遵守 `[<Type>]: <摘要>` 或 `[<Type>](<scope>): <摘要>`，并满足对应最小正文要素。
   - 切分支开始开发前，先通过 API 软检查目标 Issue 的原生 `blocked_by` 列表（确认无未关闭阻塞项再开工，不增加 CI 硬门禁），并将对应 Issue 的原生 Issue Status 更新为 `"In progress"`（不要造自定义 `status:*` 或 `type:*` 标签）。
2. **严禁直推 `main` 与高危治理 PR 人工复核铁律**：
   - 任何分支改造都必须基于最新 `main` 切出短生命周期分支，通过 Pull Request 合入 `main`。
   - 单次 PR 聚焦单个 Issue，PR 标题遵守 Conventional Commits（`feat`/`fix`/`docs`/`ci`/`chore`/`refactor`/`test`/`perf`/`style`/`build`/`revert` + 可选 `(scope)` + `: 摘要`），正文必须使用 GitHub 官方 Closing Keyword（`Closes #<id>` / `Fixes #<id>` / `Resolves #<id>`）并逐条勾选完成的验收条件。
   - **高危治理文件保护**：凡触及 `.github/workflows/`、`.githooks/`、`.claude/`、`AGENTS.md` 的 PR，AI **严禁自动执行 `gh pr merge --auto`**，必须走半自动确认路线，由用户审阅 Diff 无误后再合并。
3. **本仓为 Git SHA-256 仓库（64 位 OID）**：
   - Commit 与对象 ID 均为 64 位十六进制字符串（而非传统 40 位）。
   - 严禁在脚本、正则表达式或数据库字段中硬编码 40 位 SHA（统一兼容 `[0-9a-fA-F]{40,64}` 或不做定长假设）。
   - 严禁在本仓库混挂 SHA-1 格式的 Git Submodule；因 Cargo 当前版本（如 `1.99.1`）初始化 `.cargo/git/db/` 默认采用 SHA-1，即使开启 `net.git-fetch-with-cli = true` 仍无法直接拉取 SHA-256 Git 远端（`mismatched algorithms`），跨仓共享 Rust Crate 统一采用版本化包发布（私有/公开 Cargo Registry）或本地 `git -c init.defaultObjectFormat=sha256 clone` + `path` 依赖。
4. **本地暂存区、POC 与密钥保护**：
   - 本地草稿、调研与 L1 POC 实验按 `staging/<Milestone>/<issue-id>-<short-slug>/`（未立项放 `staging/_inbox/`）组织；`/staging/` 下除 `staging/README.md` 外全部忽略，严禁 `git add -f` 入库。
   - 新模块开工与契约冻结前按 [模块前置调研规范](docs/governance/research-spec.md) 核对已有证据。关键未知项先派发限时 `Spike`，在父 Issue 记录可实施范围、阻塞项与复核条件。沿用已验证方案的小改可直接引用原结论。
   - 技术调研与实验统一立项为 `Spike` Issue（L1 本地 `/staging/` 验证；需远端 CI 验证的 L2 实验推入临时分支 `poc/<id>-<slug>`，**严禁将实验分支合入 `main`**），结论沉淀至 Issue 评论、`docs/spikes/` 或 `docs/adr/`。
   - 严禁提交任何明文 `.env`、`*.pem`、`*.key`、API Key（含 Google Stitch API Key）或 Token 至任何 Git 仓库（私有密钥仓仅存强加密密文与无明文台账；CI 凭据存 GitHub Environment Secrets；本机密钥存密码管理器）。
5. **架构记忆与 UI 协同（Roadmap + ADR + Google Stitch + Rust/Flutter）**：
   - 进行需求拆解、里程碑推进、Crate 组织或模块设计前，必须先查阅 `docs/roadmap.md` 与 `docs/adr/`，不得擅自偏离已定产品边界、`ltf-*` 五层 Crate 依赖红线或推翻 `Accepted` 决策。
   - UI 设计（Google Stitch）与 Rust + Flutter 桌面端开发遵守 `docs/governance/issue-and-milestone-spec.md` 四拍协同：先通过 `Design` Issue 定稿与冻结 Rust↔Flutter 契约，再前后端并行；通过 Stitch MCP/导出生成 Flutter 代码时，**必须映射项目统一 `ThemeData` / Design Tokens 与 `.arb` 多语言资源（中文主界面 + 英文展示）**，严禁硬编码样式与文本。
6. **严禁将 Claude / 任何 AI 列为 Git 贡献者**：
   - 严禁把 Git Author / Committer 的姓名或邮箱修改为 Claude、`anthropic.com` 或任何 AI 工具。
   - 严禁在 Commit Message 或 PR 正文中附加指向 Claude / Anthropic 的 `Co-Authored-By:` 尾注、`Generated with [Claude Code]` 或会话链接。
7. **GitHub Actions 2026 安全基线**：
   - 所有 Action 仅使用支持 **Node.js 24** 的主版本，且因 `LatteFly` 组织启用了 `sha_pinning_required: true`，工作流内所有非本地 `uses:` **必须锁定至完整 Commit SHA** 并附带版本注释（例如 `# v7.0.1`）；Linux Runner 统一使用 Ubuntu 24.04 系列（AMD64 使用 `ubuntu-24.04`，ARM64 使用 `ubuntu-24.04-arm`）。
   - 工作流顶层声明最小 `permissions`（默认 `{}` 或 `contents: read`），只读检出必须显式配置 `persist-credentials: false`。
   - **严禁使用 `pull_request_target`**；所有 PR 检查统一使用标准 `pull_request` 事件。
   - 正式发布工作流采用 **Draft-first**（先建 Draft → 上传产物/溯源 → 最后取消 Draft 发布），以配合仓库的 **Immutable Releases**。
   - `actions/github-script@v9` 为纯 ESM 运行时，脚本内禁止调用 `require('@actions/github')`。
8. **变更必验证**：
   - 提交或声称完成前，必须在本地跑完对应语法校验、自动化测试或命令检查，并如实报告命令与实际输出。
