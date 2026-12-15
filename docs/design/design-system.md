# LatteFly 桌面工作台设计契约（v2）

> **状态：既有 15 屏基线已定稿（2026-12-15 `#32`）；本次新增现代 macOS 原生明/暗 6 屏（`#42`）待维护者 Pin 确认。**
>
> - **Stitch 项目**：`LatteFly`（Project ID `6557644958635803078`；主会话 `1888279204185666945`，macOS 扩展会话 `13507350510797508861` / `13161491914451951326` / `2699031529456987397`）
> - **v2 母版矩阵（7 套主题 × 3 个核心页面 = 21 屏，`1440 × 900` 客户区）**：
>   - **Material 深色三版（#32 已定稿）**：工作态 `node_10054462412070205933` · M1 启动壳 `node_16529493060652031603` · ER 模型图 `node_5173202715425902987`
>   - **Material 浅色三版（#32 已定稿）**：工作态 `node_10081698698260020908` · M1 启动壳 `node_6650335585289035593` · ER 模型图 `node_18367884044805001561`
>   - **Windows Classic 三版（#32 已定稿）**：工作态 `node_15625468062415578910` · M1 启动壳 `node_14009372957718235342` · ER 模型图 `node_8380985335570390086`
>   - **Inspinia 经典三版（#32 已定稿）**：工作态 `node_15561428107097728266` · M1 启动壳 `node_7974548149737198014` · ER 模型图 `node_1720693164488139648`
>   - **Classic Mac 三版（#32 已定稿）**：工作态 `node_13235699047729514410` · M1 启动壳 `node_9339698768100495880` · ER 模型图 `node_17687128575950944361`
>   - **macOS 原生浅色三版（#42 待确认）**：工作态 `node_2907162105014479643` · M1 启动壳 `node_9514712841330266913` · ER 模型图 `node_11936179794209398750`
>   - **macOS 原生深色三版（#42 待确认）**：工作态 `node_4021050184690786776` · M1 启动壳 `node_7091414294577051465` · ER 模型图 `node_8713937336618215972`
> - **v1 清理状态**：旧版 v1 草稿（`node_15213839214771512758`）及本地旧暂存已彻底移除。
> - **本地过程归档**：`staging/M1/32-workbench-design/v2-screens/` 与 `staging/M1/42-macos-modern-design/screens/`（全部 21 屏 HTML 归档于本地忽略目录，不入库）
>
> 原有 15 屏与 `LayoutMetrics`、五区 IDE 骨架、三类字体、主题 TOML Schema、Rust↔Flutter 控制面契约及 `.arb` Key 清单已于 2026-12-15 定稿冻结，作为 `#26` 及后续里程碑实施依据；本次 `#42` 补充的现代 macOS 原生明/暗 6 屏待维护者在 Stitch 复核确认。

---

## 1. 契约边界、重构结论与骨架差异

### 1.1 遵循的上位事实来源

本文严格服从以下已采纳文档，不越界新增产品功能，不修改 `ltf-*` 五层单向依赖红线：

- `docs/roadmap.md`：安全第一 > 性能第二 > 美工第三；Rust Core + 极薄 Flutter UI Shell；支撑 `M1–M36` 全业务域演进（资产/凭据/隧道、远程 SSH/终端/串口/GUI、双面板 VFS、多分类数据库与 GIS、模型图、笔记大文本、零知识同步、强门禁 AI）。
- `docs/adr/adr-1-ffi-zero-copy-and-crate-layers.md`：FRB v2 控制面 + 零拷贝 Handle 视口切片；私钥不经 Dart 堆；L3 域间零横向耦合。
- `docs/adr/adr-6-theme-layout-decoupling-and-ui-structure.md`：不可变 `LayoutMetrics` + `LtfThemeExtension` + `ChromePainter` 换肤不换布局；UI / 代码 / 表格三类字体独立；终端「主题调和色板 + 严格纯色模式」；设计文档 / TOML 数据 / Flutter 绘制三层分离。
- `docs/governance/issue-and-milestone-spec.md`：四拍协同第二拍，Pin 后冻结交互、布局度量、Rust↔Flutter 控制面契约与 `.arb` Key 清单。

### 1.2 v2 冻结建议基线总表

| 项目 | v2 冻结建议值 | 说明 |
| :--- | :--- | :--- |
| 窗口标题栏 | 系统原生标题栏 | 不自绘窗口控制按钮，消除三端与 Linux WM 兼容风险并省出应用垂直空间 |
| 最小客户区 | `1024 × 640` | Flutter 客户区逻辑像素（不含 OS 标题栏） |
| 参考母版尺寸 | `1440 × 900` | 双母版、`LayoutMetrics` 与 Golden 回归统一基准 |
| 功能导航轨（Activity Rail） | 宽 `48` | 最左固定垂直导航轨，顶部 6 个一等业务域 + 底部 2 个全局入口 |
| 上下文侧栏（Context Sidebar） | 展开 `264`，折叠 `0` | 折叠态彻底收起，不与 48dp 导航轨重叠留边；顶部 40dp 标题行与右侧顶栏齐平 |
| 单行工作区顶栏（Top Bar） | 高 `40` | 从侧栏右缘向右铺满；整合多标签页 + 命令搜索 + 分屏 + Vault 锁态 + 抽屉开关 |
| 窗格标题条（Pane Header） | 高 `28` | 分屏或独立业务窗格内部极简信息条（连接/数据库/配色/执行操作） |
| 右侧按需抽屉（Detail / AI Drawer） | 宽 `320` | 默认收起；窄窗强制覆盖，宽窗满足主区 `>= 560` 时可内联 |
| 底部状态栏（Status Bar） | 高 `24` | 贯穿整个窗口底部，承载 Vault 锁态、隧道主备延迟、当前对象、任务与主题/语言状态 |
| 基础栅格 | `8dp`（微密控件支持 `4dp` 步进） | 仅 1dp 用于分割线与内缩边框；外接盒尺寸严格固定 |
| 行高阶梯 | 树/表格/窗格条 `28`，紧凑控件 `28`/`32`，主操作 `36` | 满足高密度桌面运维信息效率，禁止松散 Web 卡片留白 |
| 内边距与间距 | 面板内边距 `16`，紧凑间距 `8`，默认间距 `16` | 替代旧骨架 `24` / `12` |
| 视觉气质 | 专业克制 Google Material 3 工程风 | 默认深色主母版（低亮度中性灰阶 + 1px 清晰边界 + 4–6dp 小圆角），同步约束浅色与复古皮肤 |

### 1.3 当前代码骨架与 v2 契约的迁移差异

当前 `ui/lib/theme/layout_metrics.dart` 与 `ui/lib/theme/ltf_theme_extension.dart` 仅包含 `#24` 初期骨架字段：

- `LayoutMetrics` 当前仅有 `toolbarHeight = 48.0`、`pagePadding = 24.0`、`sectionSpacing = 12.0`、`cardBorderWidth = 1.0`。在 `#26` 实施时**必须**将 `pagePadding` 迁移至 `16.0`、将 `sectionSpacing` 拆分为 `sectionGapCompact = 8.0` 与 `sectionGapDefault = 16.0`、将顶栏高度收敛为 `topBarHeight = 40.0`，并补齐第 3.2 节全部字段。
- `LtfThemeExtension` 当前 `surfaceBorderRadius = 8.0`，`#26` 实施时需按 Material 工程风收敛为 `surfaceBorderRadius = 6.0`、`controlBorderRadius = 4.0`（Win98/Win3.1 等复古皮肤取 `0.0`，且均不改变外接盒矩形尺寸）。
- 本文档仅冻结设计契约，不在此阶段直接修改 `ui/` 下的 Dart 源码。

---

## 2. 信息架构、五区骨架与双母版分工

### 2.1 五区 IDE 级专业桌面骨架

应用窗口采用固定五区结构（加上可选右侧按需抽屉），**全窗口顶部仅保留一行 `40dp` 工作区顶栏**，彻底消除 Web SaaS 风格的账号头像、双层叠栏、常驻主机大卡片头与右上角悬浮伪命令面板：

```text
╔══════════════════════════════ OS 原生标题栏（系统托管） ══════════════════════════════╗
║ 48dp │ 264dp（可折叠为 0）          │ 弹性工作区（与顶栏左缘齐平）       │ [320dp]  ║
║ 功   ├─────────────────────────────┼───────────────────────────────────┼──────────╢
║ 能   │ 40dp 侧栏标题 + 新建/折叠    │ 40dp 单行顶栏：                   │ 按需展开 ║
║ 导   ├─────────────────────────────┤ [标签1][标签2][+] | [Ctrl+K][分屏] │ 右侧抽屉 ║
║ 航   │ 32dp 过滤搜索框              │   [Vault 锁态徽标][抽屉开关]       │（默认收起║
║ 轨   ├─────────────────────────────┼───────────────────────────────────┤ ，窄窗改 ║
║      │ 28dp 紧凑上下文树 / 列表     │ 主工作区（单窗格 / 左右 / 上下分屏）│ 为覆盖层 ║
║ 6+2  │ （资产 / 凭据 / 隧道 / DB 等）│ 内部可含 28dp 极简窗格条           │ ，承载详 ║
║ 槽位 │                             │                                   │ 情与 AI）║
║      ├─────────────────────────────┤                                   │          ║
║      │ 24dp 安全底栏（禁止 ~/.ssh） │                                   │          ║
╟──────┴─────────────────────────────┴───────────────────────────────────┴──────────╢
║ 24dp 贯穿状态栏：[Vault 硬件绑定状态 | 隧道主备延迟 | 当前对象]  [任务 | 调和 | 主题 | 语言] ║
╚═══════════════════════════════════════════════════════════════════════════════════╝
```

### 2.2 区域职责与约束表

| 区域 | 职责边界 | 固定/弹性尺寸 | 默认状态 | 严禁行为 |
| :--- | :--- | :--- | :--- | :--- |
| **功能导航轨 (Activity Rail)** | 在资产、凭据、隧道、文件、数据库、笔记及审计/设置间切换上下文侧栏 | 宽 `48`（40×40 热区） | 选中「资产」 | 禁止动态改变宽度；禁止挤入二级文本标签 |
| **上下文侧栏 (Context Sidebar)** | 随导航轨切换展示当前域树/列表与快速过滤 | 展开 `264`，折叠 `0` | `>=1152` 展开；`<1152` 折叠 | 禁止内容长名称反向撑宽侧栏；禁止跨水平滚动 |
| **单行工作区顶栏 (Workspace Top Bar)** | 会话标签管理、命令面板入口、分屏控制、Vault 锁态徽标、抽屉开关 | 高 `40` | 始终可见 | 禁止换行变双行；禁止放 Web 账号头像或菜单；禁止主题阴影撑高 |
| **主工作区 (Main Workspace)** | 承载多标签、分屏窗格（SSH 终端 / SQL 与表格 / VFS 双面板 / ER 图 / 笔记 / M1 启动壳） | 宽高唯一弹性 | 填满剩余区域 | 禁止把整表/整日志一次性序列化入 Dart 堆；禁止常驻遮挡主区的浮层 |
| **右侧抽屉 (Detail / AI Drawer)** | 展示当前选中资产安全元数据、审计摘要及未来 `M31–M32` 强门禁 AI 运维面板 | 宽 `320` | **默认收起** | 禁止在 `1024–1151` 宽度强制内联挤压主区；禁止展示明文凭据 |
| **底部状态栏 (Status Bar)** | 展示 Vault 状态、活跃隧道与延迟、当前焦点对象、后台任务、终端配色、主题与语言 | 高 `24` | 始终可见 | 禁止折行；禁止输出多行错误堆栈（详细诊断进日志/弹窗） |
| **模态命令面板 (Command Palette)** | `Ctrl+K` 触发的全工作区居中模态命令与快速跳转面板 | 宽 `560`（最大 `视口 - 32`） | 关闭 | 禁止以常驻卡片形式占屏；禁止缓存明文口令/私钥 |

### 2.3 功能导航轨 8 槽位契约

为完整承接 `docs/roadmap.md` 全部领域并在 `M1` 保持清晰预期，导航轨固定为「顶部 6 业务域 + 底部 2 全局项」：

| 槽位 | 名称 | 对应 `ltf-*` 域与里程碑 | `M1` 启动壳表现 |
| :--- | :--- | :--- | :--- |
| 上 1 | **资产** | `ltf-asset`（`M3`） | 默认选中；侧栏展示「暂无已导入资产」+ `严禁读取 ~/.ssh` 提示 |
| 上 2 | **凭据** | `ltf-vault` / `ltf-keyring`（`M2`） | 可点击切换侧栏占位提示「独立凭据中心将在 M2 交付」 |
| 上 3 | **隧道** | `ltf-tunnel`（`M5`） | 可点击切换侧栏占位提示「多跳隧道与节点主备将在 M5 交付」 |
| 上 4 | **文件** | `ltf-vfs-*`（`M6` / `M24–M25`） | 可点击切换侧栏占位提示「双面板 VFS 将在 M6 起交付」 |
| 上 5 | **数据库** | `ltf-db-*` / `ltf-graph-*`（`M7–M23`） | 可点击切换侧栏占位提示「纯 Rust 数据库与模型图将在 M7 起交付」 |
| 上 6 | **笔记** | `ltf-notes` / `ltf-text-engine`（`M26–M27`） | 可点击切换侧栏占位提示「块笔记与大文本引擎将在 M26 起交付」 |
| 下 1 | **审计与同步** | `ltf-audit` / `ltf-sync-*`（`M3` / `M28`） | 展示脱敏审计与零知识同步能力占位入口 |
| 下 2 | **设置** | `ltf-theme-spec` / `ui/`（`M1`） | **M1 真实可用**：打开外观、主题、三类字体、严格纯色模式与语言设置 |

- **交互规则**：点击当前已激活的顶部业务图标，切换上下文侧栏的展开/折叠（等价于 `Ctrl+B`）；点击未激活图标，若侧栏处于折叠态则自动展开并切换到该域上下文。

### 2.4 v2 二十一屏设计矩阵与对照职责

为全面验证「换肤不换布局」与跨业务域复用能力，Stitch 画布保留 **7 套主题 × 3 个核心页面 = 21 张 v2 屏**（全部共享 `48 / 264(0) / 40 / 28 / 24` 五区外框与 `1440 × 900` 客户区基准）：

| 主题皮肤 | 高密度工作态（SSH + SQL/表格分屏） | M1 启动壳（真实空态 + 字体/探针） | ER 模型图工作态（分组 + 锁定 + 正交路由） |
| :--- | :--- | :--- | :--- |
| **Material 深色（主基线）** | [`node_10054462412070205933`](https://stitch.google.com/projects/6557644958635803078?node-id=node_10054462412070205933) | [`node_16529493060652031603`](https://stitch.google.com/projects/6557644958635803078?node-id=node_16529493060652031603) | [`node_5173202715425902987`](https://stitch.google.com/projects/6557644958635803078?node-id=node_5173202715425902987) |
| **Material 浅色** | [`node_10081698698260020908`](https://stitch.google.com/projects/6557644958635803078?node-id=node_10081698698260020908) | [`node_6650335585289035593`](https://stitch.google.com/projects/6557644958635803078?node-id=node_6650335585289035593) | [`node_18367884044805001561`](https://stitch.google.com/projects/6557644958635803078?node-id=node_18367884044805001561) |
| **Windows Classic（零位移复古验证）** | [`node_15625468062415578910`](https://stitch.google.com/projects/6557644958635803078?node-id=node_15625468062415578910) | [`node_14009372957718235342`](https://stitch.google.com/projects/6557644958635803078?node-id=node_14009372957718235342) | [`node_8380985335570390086`](https://stitch.google.com/projects/6557644958635803078?node-id=node_8380985335570390086) |
| **Inspinia 经典（色调映射参考）** | [`node_15561428107097728266`](https://stitch.google.com/projects/6557644958635803078?node-id=node_15561428107097728266) | [`node_7974548149737198014`](https://stitch.google.com/projects/6557644958635803078?node-id=node_7974548149737198014) | [`node_1720693164488139648`](https://stitch.google.com/projects/6557644958635803078?node-id=node_1720693164488139648) |
| **Classic Mac（早期 Platinum）** | [`node_13235699047729514410`](https://stitch.google.com/projects/6557644958635803078?node-id=node_13235699047729514410) | [`node_9339698768100495880`](https://stitch.google.com/projects/6557644958635803078?node-id=node_9339698768100495880) | [`node_17687128575950944361`](https://stitch.google.com/projects/6557644958635803078?node-id=node_17687128575950944361) |
| **macOS 原生浅色（#42 待确认）** | [`node_2907162105014479643`](https://stitch.google.com/projects/6557644958635803078?node-id=node_2907162105014479643) | [`node_9514712841330266913`](https://stitch.google.com/projects/6557644958635803078?node-id=node_9514712841330266913) | [`node_11936179794209398750`](https://stitch.google.com/projects/6557644958635803078?node-id=node_11936179794209398750) |
| **macOS 原生深色（#42 待确认）** | [`node_4021050184690786776`](https://stitch.google.com/projects/6557644958635803078?node-id=node_4021050184690786776) | [`node_7091414294577051465`](https://stitch.google.com/projects/6557644958635803078?node-id=node_7091414294577051465) | [`node_8713937336618215972`](https://stitch.google.com/projects/6557644958635803078?node-id=node_8713937336618215972) |

三类页面的设计分工：

1. **高密度工作态**：验证 SSH 终端调和色板与 PostgreSQL SQL / `28dp` 百万行表格在 50/50 分屏下的信息密度与字体对齐。
2. **M1 启动壳**：1:1 指导 `#26` 的 M1 桌面壳实施与验收（真实空状态、`Vault 未初始化（M2 交付）`、安全基线摘要、快捷入口与三类字体/探针预览）。
3. **ER 模型图工作态**：验证导航轨切至「数据库」时，侧栏切换为「数据库与模型」上下文树，主工作区承接图形画布的契约边界（供 `M21–M23` 模型图交付沿用）。

### 2.5 ER 模型图工作区契约边界

- **顶部 `28dp` 模型图工具条**：固定高度沿用 `paneHeaderHeight = 28`，承载模型路径、当前布局算法（分层 Sugiyama / 力导向 / 正交网格 / 放射）、「重排（保留锁定节点）」、导出 DDL 与右侧 `LOD` / `R-Tree 视口裁剪` 状态，不另起大型悬浮面板。
- **分组、锁定节点与正交路由**：分组框使用 `1dp` 虚线边框与固定内边距；手动锁定节点右上角固定展示图钉锁定徽标，重排时 Rust `ltf-graph-layout` 保持锁定节点坐标不动并重新路由其余节点与正交避障折线（`1:N` / `1:1`）。
- **视口渲染与小地图**：Rust 侧通过 R-Tree 裁剪仅向 Flutter `LeafRenderObjectWidget` 发送视口相交图元（`Float32List`）；画布右下角保留 `140 × 84dp` 缩略小地图与单行性能统计条，不遮挡主表连线。

---

## 3. 尺寸与不可变 `LayoutMetrics` 冻结表

### 3.1 盒模型与换肤不变量原则

- 所有尺寸单位均为 Flutter 逻辑像素（dp）。
- **边框内缩绘制**：所有 `1dp` 分割线、选中态边框、Win98 3D 凹凸双线边框、焦点环（`1–2dp`）必须绘制在组件固定外接矩形内部，严禁改变布局宽高、外边距或触发重排。
- **单一布局事实来源**：全部布局数值仅存在于 `ui/lib/theme/layout_metrics.dart`；`assets/themes/*.toml` 与 `ChromePainter` 严禁包含任何尺寸、间距、字号或行高字段。

### 3.2 `LayoutMetrics` 完整令牌数值表

| 令牌名 | 数值（dp） | 适用区域与约束 |
| :--- | :--- | :--- |
| `windowMinWidth` | `1024` | 最小客户区宽度 |
| `windowMinHeight` | `640` | 最小客户区高度 |
| `windowReferenceWidth` | `1440` | 参考母版宽度 |
| `windowReferenceHeight` | `900` | 参考母版高度 |
| `gridUnit` | `8` | 主栅格步进（高密度行内允许 4dp 微调） |
| `activityRailWidth` | `48` | 最左功能导航轨固定宽度 |
| `activityRailButtonSize` | `40` | 导航轨按钮热区 `40 × 40` |
| `contextSidebarWidthExpanded` | `264` | 上下文侧栏展开宽度 |
| `contextSidebarWidthCollapsed` | `0` | 上下文侧栏折叠宽度（完全收起） |
| `sidebarHeaderHeight` | `40` | 侧栏标题行高度（与 `topBarHeight` 对齐） |
| `sidebarSearchHeight` | `32` | 侧栏搜索输入框高度 |
| `topBarHeight` | `40` | 单行工作区顶栏固定高度 |
| `tabMinWidth` | `108` | 标签页最小宽度 |
| `tabMaxWidth` | `220` | 标签页最大宽度（超出单行省略） |
| `paneHeaderHeight` | `28` | 分屏/单窗格顶部极简信息条高度 |
| `detailDrawerWidth` | `320` | 右侧详情/AI 抽屉宽度 |
| `statusBarHeight` | `24` | 底部贯穿状态栏固定高度 |
| `treeRowHeight` | `28` | 侧栏目录树、凭据、隧道等列表行高 |
| `treeIndentStep` | `16` | 目录树每级缩进 |
| `tableHeaderHeight` | `28` | 高密度结果集/文件表格表头高度 |
| `tableRowHeight` | `28` | 高密度表格数据行高 |
| `controlHeightCompact` | `28` | 窗格条按钮、标签内关闭/工具紧凑控件 |
| `controlHeightDefault` | `32` | 搜索框、常规表单控件、菜单项 |
| `controlHeightPrimary` | `36` | 对话框主操作按钮、表单主提交按钮 |
| `pagePadding` | `16` | 启动壳/设置/表单页统一内边距 |
| `sectionGapCompact` | `8` | 紧密相关控件/区块间距 |
| `sectionGapDefault` | `16` | 默认区块间距 |
| `dividerThickness` | `1` | 区域分割线宽度（内缩或固定占 1px 线槽，不随皮肤变粗） |
| `panelBorderInset` | `1` | 皮肤边框内缩基准 |
| `commandPaletteWidth` | `560` | 模态命令面板标准宽度（上限 `视口宽 - 32`） |
| `commandPaletteRowHeight` | `36` | 命令面板结果行高（最多显示 8 行，超出内部滚动） |
| `dialogMaxWidth` | `480` | 通用模态确认/设置对话框建议上限 |
| `scrollbarThickness` | `8` | 滚动条视觉宽度（交互热区 `16`，不得遮挡相邻按钮） |
| `tooltipWaitMs` | `500` | 悬停提示延迟（毫秒） |

### 3.3 字号与固定行高契约

字号与行高属于 `LayoutMetrics` 布局常量，**不随主题或字体族变化**。所有固定高度的单行控件必须传入对应 `StrutStyle(fontSize: ..., height: ..., forceStrutHeight: true)` 锁死基线与行框高度：

| 文本角色 | 字号（dp） | 固定行高（dp） | 绑定字体令牌 | 典型场景 |
| :--- | :--- | :--- | :--- | :--- |
| `uiCaption` | `11` | `14` | `ui_font` | 状态栏、底部安全提示、角标、微标签 |
| `uiBodySmall` | `12` | `16` | `ui_font` | 侧栏搜索输入、树节点文本、按钮与菜单项、启动页正文 |
| `uiLabel` | `12` | `16` | `ui_font` | 标签页标题、表单标签、操作按钮 |
| `uiTitle` | `13` | `18` | `ui_font` | 侧栏标题、分区小标题、对话框副标题 |
| `uiHeadline` | `16` | `22` | `ui_font` | 启动壳/设置页主标题 |
| `codeBody` | `12` | `18` | `code_font` | SSH 终端、SQL 编辑器、代码行号与日志视图 |
| `codeCompact` | `11` | `15` | `code_font` | 窗格路径条、快捷键 `<kbd>` 徽标、主机指纹、端口标识 |
| `tableCell` | `12` | `16` | `table_font` | 数据库百万行结果集、文件列表大小/时间列、审计数值列 |

---

## 4. 响应式断点与退化规则

### 4.1 客户区宽度断点

假设功能导航轨恒占 `48dp`，其余宽度分配如下：

| 客户区宽度 | 导航轨 | 上下文侧栏默认态 | 右侧抽屉（320dp） | 主工作区行为与最小保障 |
| :--- | :--- | :--- | :--- | :--- |
| `< 1024` | `48` | 不可用 | 不可用 | 窗口层限制最小 `1024 × 640`；异常缩小时居中提示 `minimumWindowMessage`，不压缩固定栏 |
| `1024 – 1151` | `48` | **初始折叠 (`0`)** | **强制覆盖层** | 侧栏折叠时主区宽 `976–1103`；若用户手动展开侧栏（`264`），主区仍保留 `712–839`；抽屉始终从右覆盖主区 |
| `1152 – 1279` | `48` | **初始展开 (`264`)** | **强制覆盖层** | 展开侧栏后主区宽 `840–967`；若抽屉内联会低于 `560` 阈值，故强制覆盖主区 |
| `1280 – 1439` | `48` | **初始展开 (`264`)** | **条件内联** | 展开侧栏 + 内联抽屉后，主区宽 `648–807`（满足 `>= 560`）；若开启左右分屏导致单窗格过窄，可自动或手动切换覆盖层 |
| `>= 1440` | `48` | **初始展开 (`264`)** | **默认收起，支持内联** | `1440` 参考态展开侧栏后主区宽 `1128`；展开 320 抽屉后主区仍余 `808` |

- **状态保留原则**：仅首次进入会话按上表决定默认折叠态；一旦用户手动折叠/展开侧栏或切换皮肤/语言，当前会话保留其显式状态。

### 4.2 高度与溢出退化

- 在最小高度 `640dp` 下，顶部顶栏（`40`）+ 底部状态栏（`24`）仅占 `64dp`，**主工作区净高高达 `576dp`**（比旧方案多出 `52dp` 有效工作高度）。
- 多标签超出顶栏可用宽度时，标签容器内部横向滚动（保留右侧命令搜索/Vault/抽屉功能区固定不缩水），禁止标签折行或撑高 `40dp` 顶栏。
- 左右分屏（`Split`）默认 50/50；当单窗格可用宽 `< 360dp` 时自动退化为上下分屏或单窗格聚焦，不挤压终端最小列数。

### 4.3 英文长文本与中英混排退化

- 中文为主界面，英文作为第二展示语言（普遍长 30%–50%）。切换语言时**任何面板宽度与控件高度均不得变化**。
- 固定高度控件与树行/标签页统一 `maxLines: 1` + `TextOverflow.ellipsis`，完整名称通过 Tooltip 或右侧详情抽屉查看。
- `Vault 已解锁` / `Vault 未初始化` 等顶栏徽标在极窄宽度下优先压缩内部间距或保留图标 + 短词，不挤压命令入口与抽屉按钮。

---

## 5. 键鼠交互、快捷键与命令面板

### 5.1 全局快捷键契约

macOS 上默认以 `Cmd` 映射 `Ctrl`（`M1` 实施后三端实测微调）。活动终端或编辑器优先消费其专属控制键（如 `Ctrl+C`、`Ctrl+D`、`Ctrl+R`），窗口级工作台快捷键保留如下：

| 快捷键 | 命令 ID | 动作 |
| :--- | :--- | :--- |
| `Ctrl+K` / `Ctrl+Shift+P` | `workbench.commandPalette.open` | 打开模态命令面板，自动聚焦并全选当前查询 |
| `Ctrl+B` | `workbench.sidebar.toggle` | 折叠或展开左侧上下文侧栏（`264 <-> 0`） |
| `Ctrl+1` .. `Ctrl+6` | `workbench.rail.switchDomain` | 切换导航轨前 6 个业务域（资产/凭据/隧道/文件/数据库/笔记） |
| `Ctrl+,` | `appearance.settings.open` | 打开外观、字体与语言设置 |
| `Ctrl+Shift+D` | `workbench.detailDrawer.toggle` | 展开或收起右侧详情/AI 抽屉 |
| `Ctrl+\` | `workbench.split.toggle` | 开启/关闭或切换主工作区分屏 |
| `Ctrl+Tab` / `Ctrl+Shift+Tab` | `workbench.tab.next` / `workbench.tab.previous` | 切换上一个/下一个工作区标签 |
| `Ctrl+W` | `workbench.tab.close` | 关闭当前激活标签（有未保存状态先弹确认） |
| `Esc` | 上下文关闭 | 关闭模态命令面板、右键菜单或覆盖式抽屉并归还焦点 |

### 5.2 模态命令面板交互规则

1. `Ctrl+K` 居中弹出模态命令面板（宽 `560`，距顶部约 `72dp`，不作为常驻侧块占用工作区）。
2. 打开/关闭必须完整保留当前终端光标、选区、SQL 草稿与滚动条位置。
3. 键盘 `↑` / `↓` 循环移动高亮，鼠标悬停仅更新 hover 态而不覆盖键盘选区；`Enter` 执行；`Esc` 关闭并精确恢复原焦点组件。
4. 高风险命令（L1/L2）在预览区明确标注风险提示并经二次确认，不在搜索阶段自动执行；最近使用记录仅保存 `command_id` 与时间戳，严禁记录主机密码、私钥或敏感参数。

---

## 6. 三类字体、截断与终端网格度量

### 6.1 三类字体令牌职责与优先级

| 字体令牌 | 适用控件与数据 | 硬性要求 |
| :--- | :--- | :--- |
| `ui_font` | 导航、侧栏、标签、按钮、状态栏、设置、启动页 | 中英混排基线协调，高 DPI 清晰 |
| `code_font` | SSH 终端、SQL 编辑器、行号、大文本引擎、主机指纹、快捷键徽标 | 严格等宽；清晰区分 `0/O`、`1/l/I` |
| `table_font` | 数据库查询结果表格、VFS 文件大小与时间戳列、审计计数 | 支持等宽数字（`tabular-nums`），高速滚动不左右抖动 |

- **解析优先级**：`用户显式字体覆盖` > `当前主题默认字体栈` > `平台系统回退链（Fallback Chain）`。切换主题不得清空用户的显式字体覆盖。

### 6.2 终端等宽单元格网格

- Rust `ltf-term-vt`（L3）维护虚拟终端网格状态机并输出差异单元格与色板索引；Flutter 仅按可见行/列增量绘制。
- ASCII 字符占 1 格，CJK 全角占 2 格；组合字符附着前格。回退字形若超出单元格外接框，在单元格内部裁剪或缩放绘制，严禁撑歪列对齐或引发整行抖动。

---

## 7. 主题 TOML 契约与 Rust↔Flutter 控制面

> 本节冻结跨端主题数据结构与接口方向；`assets/themes/*.toml` 实体文件与 `ltf-theme-spec` 解析逻辑在 `#26` 落地。

### 7.1 三层物理边界

| 层级 | 仓库位置 | 职责 |
| :--- | :--- | :--- |
| 设计规范层 | `docs/design/` | 架构、度量、配色对比度与交互契约（过程草图放 `staging/`） |
| 令牌数据层 | `assets/themes/*.toml` + `crates/app/ltf-theme-spec/`（L4） | TOML 解析校验、对比度检验、向 `ltf-runtime`/`ltf-ffi` 暴露快照，并向 L3（`ltf-term-vt`/`ltf-graph-layout`）通过抽象色板索引注入颜色（**L3 严禁依赖 L4**） |
| UI 渲染层 | `ui/lib/theme/`、`ui/lib/design_system/`、`ui/l10n/` | 映射到 `ThemeData` / `LtfThemeExtension` / `ChromePainter` 与 `.arb` 文案，业务页面零硬编码 |

### 7.2 主题包 TOML Schema（`schema_version = 1`）

- 必需字段：`schema_version`、`id`、`family`（`material | macos_modern | inspinia | win31 | win98 | winxp | win10 | classic_mac`）、`mode`（`light | dark`）、`ui_font`、`code_font`、`table_font`、`ansi_0`–`ansi_15`、`[colors]` 语义色、`[metadata]`（`contrast_reference`、`min_normal_contrast`）。
- 禁止字段：任何窗口宽高、面板尺寸、内边距、圆角以外的布局偏移量、字号或行高。
- `[colors]` 必须完整包含 13 个语义色：`background`（主内容底色，如深色示例 `#111318`）、`surface`（侧栏/顶栏/状态栏面板色，如 `#171A21`）、`surface_variant`（控件与高亮表面，如 `#1D212B`）、`foreground`（主文字 `#E6E8EE`）、`foreground_muted`（次级文字 `#9AA3B2`）、`border`（1px 分割线 `#2B313E`）、`accent`（强调蓝 `#8AB4F8`）、`on_accent`、`danger`、`warning`、`success`、`selection`、`cursor`。
- 对比度基线：普通文本 >= `4.5:1`，大文本与关键控件边界/焦点框 >= `3.0:1`，复古皮肤同样适用。

### 7.3 TOML 结构示例（v2 深色中性灰阶参考结构，待 `#26` 实测对比度定稿）

```toml
schema_version = 1
id = "example-material-dark-v2"
family = "material"
mode = "dark"

ui_font = ["system-ui", "Noto Sans CJK SC", "Microsoft YaHei UI"]
code_font = ["JetBrains Mono", "Cascadia Mono", "Noto Sans Mono CJK SC", "monospace"]
table_font = ["JetBrains Mono", "Noto Sans Mono CJK SC", "monospace"]

# 终端调和 ANSI 16 色示例（注意：深色下 ansi_0 已提升亮度以保障可见对比度）
ansi_0 = "#7D8794"
ansi_1 = "#E06C75"
ansi_2 = "#7FD89A"
ansi_3 = "#E5C07B"
ansi_4 = "#8AB4F8"
ansi_5 = "#C58AF9"
ansi_6 = "#67D4E8"
ansi_7 = "#D8DEE9"
ansi_8 = "#9AA3B2"
ansi_9 = "#F28B82"
ansi_10 = "#9BE4B0"
ansi_11 = "#F4D08F"
ansi_12 = "#A8C7FA"
ansi_13 = "#D7AEFB"
ansi_14 = "#8CE0F0"
ansi_15 = "#FFFFFF"

[colors]
background = "#111318"
surface = "#171A21"
surface_variant = "#1D212B"
foreground = "#E6E8EE"
foreground_muted = "#9AA3B2"
border = "#2B313E"
accent = "#8AB4F8"
on_accent = "#0F141D"
danger = "#E06C75"
warning = "#E5C07B"
success = "#7FD89A"
selection = "#243B59"
cursor = "#8AB4F8"

[metadata]
contrast_reference = "example-only; verify contrast ratios in #26"
min_normal_contrast = 4.5
```

### 7.4 Rust↔Flutter 控制面接口契约

| 方向 | 名称 | 载荷 | 说明 |
| :--- | :--- | :--- | :--- |
| Flutter → Rust | `ThemeCommand::SetTheme` | `request_id`、`theme_id` | 校验并广播 `ThemeChanged`；失败保持旧主题 |
| Flutter → Rust | `ThemeCommand::SetFontOverride` | `request_id`、`font_role`、`family \| follow_theme` | 按 `ui` / `code` / `table` 独立覆盖 |
| Flutter → Rust | `ThemeCommand::SetMonochrome` | `request_id`、`enabled` | 切换终端严格纯色模式并持久化偏好 |
| Flutter → Rust | `LocaleCommand::SetLocale` | `request_id`、`locale`（`zh` / `en`） | 更新语言偏好，界面词条由 Flutter `.arb` 渲染 |
| Flutter → Rust | `ShellCommand::Execute` | `request_id`、`command_id`、类型化参数 | M1 对未交付域命令返回 `NOT_READY`，不伪造成功 |
| Rust → Flutter | `ThemeChanged` | 不可变主题快照（色板、解析后字体、ANSI 16 色、纯色状态） | Flutter 原子更新，不销毁工作区状态与滚动位置 |
| Rust → Flutter | `CommandFinished` | `request_id`、`success`、稳定错误码、非敏感摘要 | 文案由 Flutter 按错误码映射 `.arb` 展示 |
| Rust → L3 域 | `PaletteIndices` | ANSI 0–15 逻辑索引与主主题语义索引 | 避免 L3 依赖 L4 |

稳定错误码集合：`INVALID_ARGUMENT`、`UNSUPPORTED_COMMAND`、`NOT_READY`、`THEME_NOT_FOUND`、`THEME_INVALID`、`FONT_UNAVAILABLE`、`CANCELLED`、`INTERNAL`。严禁在错误消息中回显私钥、口令、Token 或完整敏感主机串。

### 7.5 七套皮肤色调与零位移绘制规范

七套皮肤均使用同一套 `LayoutMetrics` 坐标与组件树，仅替换颜色令牌与 `ChromePainter` 盒内绘制：

| 皮肤 | 核心色调与表面层次 | 边框与圆角绘制 | 终端背景约定 |
| :--- | :--- | :--- | :--- |
| **Material 深色** | 底 `#111318`，面板 `#171A21`，控件 `#1D212B`，强调 `#8AB4F8` | `1dp` 细边 `#2B313E`，表面 `6dp` / 控件 `4dp` | 深底 `#111318` + 调和 ANSI 16 色 |
| **Material 浅色** | 底 `#FFFFFF`，面板 `#F4F6F9`，控件 `#EAEEF4`，强调 `#1A5FD0` | `1dp` 细边 `#D2D8E2`，表面 `6dp` / 控件 `4dp` | 白底 `#FFFFFF` + 高对比浅色调和 ANSI（禁留黑底） |
| **Windows Classic** | 系统灰 `#C0C0C0`，数据/画布 `#FFFFFF`，激活藏青 `#000080` + 白字 | **严格 `0dp` 直角**；盒内绘制 3D 凸起/凹陷双线（`#FFFFFF`/`#808080`/`#000000`） | 白底 `#FFFFFF` + 高对比经典深色语义 ANSI |
| **Inspinia 经典** | 导航轨 `#23303D`，侧栏 `#2F4050`，顶栏/状态栏 `#FFFFFF`，工作区 `#F3F3F4`，强调 `#1AB394` | `1dp` 淡边框 `#E7EAEC`（侧栏 `#3B4D5E`），`4dp` 小圆角，激活左条 `2dp` `#1AB394` | 白底 `#FFFFFF` + 高对比调和 ANSI（禁留黑底） |
| **Classic Mac（早期 Platinum）** | Platinum 银灰 `#DDDDDD`/`#E5E5E5`，数据/画布 `#FFFFFF`，钴蓝强调 `#2B4EA2`，选区 `#B5D5FF` | `1dp` 炭黑轮廓 `#111111` + 盒内白高光/深灰阴影 + 顶栏/窗格条水平 pinstripe 横纹；`3dp` 微圆角 | 白底 `#FFFFFF` + 高对比经典深色语义 ANSI（禁留黑底） |
| **macOS 原生浅色** | 导航轨 `#ECECF1`，侧栏 `#F2F2F7`，顶栏/状态栏 `#F8F8FA`，工作区 `#FFFFFF`，强调 `#007AFF`，选区 `#DCEBFF` | `1dp` 发丝细边 `#DFDFE4`，macOS 柔和 `6dp` 圆角与分段控件微浮质感（严禁自绘交通灯按钮） | 白底 `#FFFFFF` + 高对比 Apple 浅色语义 ANSI（禁留黑底） |
| **macOS 原生深色** | 导航轨 `#202023`，侧栏 `#252528`，顶栏/状态栏 `#26262A`，工作区 `#1C1C1E`，强调 `#0A84FF`，选区 `rgba(10,132,255,0.22)` | `1dp` 发丝细边 `#38383D`，macOS 柔和 `6dp` 圆角与深色分段控件微浮质感（严禁自绘交通灯按钮） | 深炭灰底 `#1C1C1E` + 高对比 Apple 深色语义 ANSI |

> **合规边界**：Inspinia 经典风格仅提取颜色层次与高对比语义色作为 LatteFly 原生 `assets/themes/*.toml` 与 `ChromePainter` 皮肤实现参考；**严禁**将外部商业 HTML/CSS/JS 模板原文件、Mega Menu 或 Web 账号菜单引入仓库。

---

## 8. 中英多语言 `.arb` Key 清单

保留 `#24` 已落地的 6 个词条 Key（`appTitle`、`shellHeadline`、`shellSubtitle`、`switchLanguageTooltip`、`localeZhLabel`、`localeEnLabel`）且不改名；按 v2 架构移除旧 Web 用户菜单词条，补齐导航轨、Vault 锁态、分屏、M1 启动壳与三类字体预览词条：

### 8.1 导航轨、工作台骨架与状态栏

| Key | 简体中文 | English | 使用位置 |
| :--- | :--- | :--- | :--- |
| `appTitle` | LatteFly 运维工作台 | LatteFly Ops Workbench | 原生窗口标题 |
| `shellHeadline` | LatteFly 桌面工作台骨架已就绪 | LatteFly Thin Desktop Shell Ready | M1 启动壳标题 |
| `shellSubtitle` | 安全第一 · 性能第二 · 美工第三 | Security First · Performance Second · Craft Third | M1 启动壳副标题 |
| `railAssets` | 资产 | Assets | 导航轨槽位 1 |
| `railCredentials` | 凭据 | Credentials | 导航轨槽位 2 |
| `railTunnels` | 隧道 | Tunnels | 导航轨槽位 3 |
| `railFiles` | 文件 | Files | 导航轨槽位 4 |
| `railDatabases` | 数据库 | Databases | 导航轨槽位 5 |
| `railNotes` | 笔记 | Notes | 导航轨槽位 6 |
| `railAuditSync` | 审计与同步 | Audit & Sync | 导航轨底部 1 |
| `railSettings` | 设置 | Settings | 导航轨底部 2 |
| `sidebarAssetsTitle` | 资产目录 | Asset Directory | 上下文侧栏标题 |
| `sidebarSearchPlaceholder` | 过滤资产、凭据或隧道... | Filter assets, credentials, or tunnels... | 侧栏搜索框 |
| `sidebarCollapseTooltip` | 折叠侧栏 | Collapse sidebar | 侧栏折叠按钮 |
| `sidebarExpandTooltip` | 展开侧栏 | Expand sidebar | 侧栏展开入口 |
| `sidebarEmptyAssets` | 暂无已导入资产 | No imported assets | M1 启动壳侧栏 |
| `sidebarSecurityNotice` | 独立凭据库 · 禁止读取 ~/.ssh | Isolated vault · Never reads ~/.ssh | 侧栏底部安全条 |
| `newAssetDeferred` | 新建资产（M3 开放） | New asset (opens in M3) | M1 禁用按钮 |
| `welcomeTabTitle` | 欢迎 · 工作台 | Welcome · Workbench | M1 默认标签 |
| `newTabTooltip` | 新建标签 | New tab | 顶栏 `+` 按钮 |
| `closeTabTooltip` | 关闭标签 | Close tab | 标签关闭按钮 |
| `toggleSplitTooltip` | 分屏切换 | Toggle split panes | 顶栏分屏按钮 |
| `toggleDetailDrawerTooltip` | 展开或收起右侧抽屉 | Toggle detail drawer | 顶栏抽屉按钮 |
| `detailDrawerTitle` | 详情与上下文 | Details & Context | 右侧抽屉标题 |
| `detailDrawerEmpty` | 选择一个对象以查看详情 | Select an item to view details | 抽屉空态 |
| `vaultStatusUnlocked` | Vault 已解锁 | Vault Unlocked | 顶栏安全徽标（M2+） |
| `vaultStatusLocked` | Vault 已锁定 | Vault Locked | 顶栏安全徽标（M2+） |
| `vaultStatusUninitialized` | Vault 未初始化（M2 交付） | Vault Uninitialized (M2) | M1 顶栏安全徽标 |
| `statusVaultBound` | Vault 已解锁 · 硬件绑定 | Vault unlocked · Hardware-bound | 状态栏（M2+） |
| `statusM1Shell` | M1 基础骨架 · Vault 待初始化（M2） | M1 Shell · Vault pending (M2) | M1 状态栏 |
| `statusActiveSessions` | {count} 活动会话 | {count} active sessions | 状态栏（ICU 复数） |
| `statusBackgroundTasks` | {count} 后台任务 | {count} background tasks | 状态栏（ICU 复数） |

### 8.2 M1 启动壳、命令面板、外观与语言

| Key | 简体中文 | English | 使用位置 |
| :--- | :--- | :--- | :--- |
| `m1ContractStrip` | 零知识加密 Vault（M2）· 严禁读取 ~/.ssh · Pure Rust Core + Flutter Shell | Zero-knowledge Vault (M2) · Never reads ~/.ssh · Pure Rust Core + Flutter Shell | M1 安全摘要条 |
| `quickActionsTitle` | 快捷操作 | Quick Actions | M1 左区块 |
| `themeAndFontPreviewTitle` | M1 主题与三类字体实时预览 | M1 Theme & Three-Font Live Preview | M1 右区块 |
| `fontRoleUi` | 界面字体 (ui_font) | UI Font (ui_font) | 字体预览与设置 |
| `fontRoleCode` | 代码字体 (code_font) | Code Font (code_font) | 字体预览与设置 |
| `fontRoleTable` | 表格字体 (table_font) | Table Font (table_font) | 字体预览与设置 |
| `skinProbeWin98` | Win98 皮肤探针 | Win98 Skin Probe | M1 皮肤切换器 |
| `commandPaletteOpen` | 命令面板 | Command Palette | 顶栏按钮与标题 |
| `commandSearchPlaceholder` | 搜索命令、资产或切换外观... | Search commands, assets, or appearance... | 命令面板输入 |
| `commandNoResults` | 没有匹配的命令 | No matching commands | 空结果 |
| `appearanceSettingsTitle` | 外观设置 | Appearance Settings | 设置页标题 |
| `themeLight` | Material 浅色 | Material Light | 主题名 |
| `themeDark` | Material 深色 | Material Dark | 主题名 |
| `terminalHarmonized` | 调和色板 | Harmonized Palette | 终端配色模式 |
| `terminalMonochrome` | 严格纯色模式 | Strict Monochrome | 终端配色模式 |
| `switchLanguageTooltip` | 切换界面语言（中文 / English） | Switch UI language (中文 / English) | 语言切换 |
| `localeZhLabel` | 当前语言：简体中文 | Current language: Simplified Chinese | 语言状态 |
| `localeEnLabel` | 当前语言：English | Current language: English | 语言状态 |

### 8.3 通用操作与错误码文案

| Key | 简体中文 | English | 对应错误码 / 场景 |
| :--- | :--- | :--- | :--- |
| `actionOk` / `actionCancel` / `actionClose` | 确定 / 取消 / 关闭 | OK / Cancel / Close | 通用对话框 |
| `minimumWindowTitle` | 窗口尺寸过小 | Window Too Small | `< 1024 × 640` 提示 |
| `minimumWindowMessage` | 工作台最小客户区尺寸为 1024 × 640。 | Workbench requires a minimum client size of 1024 × 640. | `< 1024 × 640` 提示 |
| `errorInvalidArgument` | 参数无效。 | Invalid argument. | `INVALID_ARGUMENT` |
| `errorUnsupportedCommand` | 当前版本不支持此命令。 | This command is not supported in this version. | `UNSUPPORTED_COMMAND` |
| `errorNotReady` | 对应功能将在后续里程碑开放。 | This feature will open in a later milestone. | `NOT_READY` |
| `errorThemeNotFound` | 找不到指定主题。 | The selected theme was not found. | `THEME_NOT_FOUND` |
| `errorThemeInvalid` | 主题文件无效，已保留当前主题。 | The theme file is invalid; the previous theme was kept. | `THEME_INVALID` |
| `errorFontUnavailable` | 找不到指定字体，已使用回退字体。 | The selected font is unavailable; a fallback font is used. | `FONT_UNAVAILABLE` |
| `errorCancelled` | 操作已取消。 | Operation cancelled. | `CANCELLED` |
| `errorInternal` | 发生内部错误，请重试。 | An internal error occurred. Please try again. | `INTERNAL` |

---

## 9. 终端 ANSI 16 色调和与严格纯色模式

- **背景与基础色绑定**：终端背景、前景、光标与选区色强制使用主主题 `[colors]`（禁止与主工作区形成色块割裂）。
- **调和色板（默认）**：`ansi_0`–`ansi_15` 按主题明暗分别调和并校验对比度（深色主题需避免 `ansi_0` 过暗贴近 `#111318` 背景），在保持语义辨识（红错误、黄警告、绿成功、蓝信息/路径）的同时消除刺眼原生饱和色。
- **严格纯色模式**：开启后忽略全部 ANSI 颜色与 256/24-bit 扩展色，仅保留主主题 `foreground` / `background` 及粗体、反显、下划线；光标与选区仍保持主题态。关闭开关后无损恢复彩色映射，不重排终端网格。

---

## 10. Win98 皮肤探针验收要求

Win98 探针用于端到端验证 `ChromePainter` 能在 **v2 五区骨架** 的固定矩形内完成 3D 凹凸边框绘制，而非交付完整 Win98 主题：

| 探针组件 | 固定尺寸 | 验证要点 |
| :--- | :--- | :--- |
| 导航轨槽位按钮 | `40 × 40`（位于 `48dp` 轨内） | 选中态凹陷 3D 框画在 `40 × 40` 内部，左侧指示线不撑宽 `48dp` 导航轨 |
| 紧凑按钮 / 皮肤切换按钮 | 高 `28` / `32` | 默认凸起双线边框、按下凹陷内缩 1dp、聚焦虚线框内绘，热区尺寸不变 |
| 工作区标签与分屏面板 | 顶栏高 `40` / 面板边框内缩 `1` | Win98 经典直角凹凸边框在 `1px` 内缩槽绘制，不触发侧栏与顶栏 `1px` 对齐偏移 |
| 固定行单行文本 | 固定 `StrutStyle` | 中英文长标签均在固定行框内省略，切换探针不引发垂直跳动 |

---

## 11. Golden 与 `RenderBox` 零位移验证规范

1. **双重断言缺一不可**：
   - **坐标不变量测试**：在同一组件树中于 Material 深色、Material 浅色与 Win98 皮肤探针间切换，采集中枢区域（导航轨、侧栏、顶栏、分屏窗格、抽屉、状态栏）及探针按钮的全局 `RenderBox` 坐标与宽高，要求**精确相等（容差为 `0.0`）**；
   - **Golden 像素回归**：在 `1024 × 640` 与 `1440 × 900` 两个基准下，覆盖中文、英文、中英混排、三类字体切换及调和/严格纯色终端视图，像素基线变更须经人工 Diff 审阅。
2. **M1 验收前提**：在 `#26` 实现落地前，当前仓库仅含 `ui/test/golden/.gitkeep`，相关 Golden 测试用例随 `#26` 一并建立并在 CI 实测。

---

## 12. 阶段未决项与复核责任

| 编号 | 事项 | 当前结论 / 建议 | 实施与验收归属 |
| :--- | :--- | :--- | :--- |
| **U1** | 窗口尺寸与标题栏归属 | **已定稿**：采用系统原生标题栏，最小 `1024 × 640` 与参考 `1440 × 900` 均指客户区逻辑像素 | `#26` 三端桌面窗口配置与实测验证 |
| **U2** | Stitch 15 屏矩阵验收口径 | **已定稿**（2026-12-15 维护者确认 Stitch v2 十五屏矩阵） | 全部 15 屏归档为 M1 冻结参考基线 |
| **U3** | 抽屉内联阈值 | 展开侧栏 + `320` 抽屉后主区 `>= 560` 时允许内联，否则覆盖 | `#26` 响应式断点与测试验证 |
| **U4** | 三类字体默认栈与打包许可 | 主题默认栈 + 跨平台系统回退，测试固定字体用于 Golden | `#26` 选定可分发字体、核验许可并落地 Golden |
| **U5** | Flutter SDK 与 `ui/pubspec.lock` 锁定 | 按 `#34` 审核约定，在 `#26` 配置完整 Flutter 环境时锁定 SDK 与 `pubspec.lock` | `#26` PR 一并验收与 CI 锁定 |
| **U6** | Rust↔Flutter FRB 字段与错误码 | 采用第 7.4 节控制面契约草案 | `#26` 与 `ltf-theme-spec` / `ltf-ffi` 联调冻结 |
| **U7** | 主题对比度自动校验 | `ltf-theme-spec` 校验普通文本 `4.5:1`、边界 `3.0:1` | `#26` 随 TOML 主题包实测验证 |

---

## 13. Pin 后定稿复核清单

已完成全部复核并确认定稿（复核日期：`2026-12-15`，确认人：`janssenkm`）：

- [x] 维护者已在 Google Stitch 对核心母版（`node_10054462412070205933`、`node_16529493060652031603`、`node_10081698698260020908` 等 15 屏矩阵相关基准）完成 **Pin 定稿**。
- [x] 逐项核对第 1.2 节与第 3.2 节 `LayoutMetrics` 数值表（48 / 264 / 40 / 28 / 320 / 24）。
- [x] 核对第 4 节断点在 `1024 × 640` 与 `1440 × 900` 下的侧栏折叠与抽屉覆盖规则。
- [x] 核对第 7 节主题 TOML Schema、五套皮肤规范与 Rust↔Flutter 控制面命令/事件/错误码草案。
- [x] 核对第 8 节中英 `.arb` Key 清单无遗漏且兼容英文长文本截断规则。
- [x] Issue `#32` 评论区已记录定稿结论，PR `#41` 转为 Ready 并经 CI 验证合入 `main`。
