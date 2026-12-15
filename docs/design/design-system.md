# LatteFly 桌面工作台设计契约

> **状态：草案，待 Stitch Pin 后定稿。**
>
> Stitch 项目：`LatteFly`（Project ID `6557644958635803078`）；母版屏幕 ID `node_15213839214771512758`（1440 × 900）；生成会话 ID `1888279204185666945`。2026-12-15 已按维护者要求修订为左侧连续栏、标签与内容左缘平齐及深色配色。生成结果与过程文件仅存于本地 `staging/M1/32-workbench-design/`。
>
> 本文尚未完成 Google Stitch Pin，不是已定稿的设计证据，也不代表 `#32` 已完成验收。本文冻结下一阶段实施使用的建议值，供界面骨架、主题底座与 Rust↔Flutter 接口预研共同遵循；Pin 后必须按文末清单复核，并记录差异与批准结论。
>
> 适用阶段：M1 主工作台母版、主题底座与 Win98 皮肤探针。业务页面只继承本文的区域、度量、字体、加载与交互约束；具体业务操作在对应里程碑的 Stitch Pin 后写入 `docs/design/features/<domain>.md`。

## 1. 契约边界与依据

本文遵循以下已接受决策，不新增业务范围，不改变 Crate 依赖方向。

- `docs/roadmap.md`：Rust Core + 极薄 Flutter UI Shell；安全第一、性能第二、美工第三。
- `docs/adr/adr-6-theme-layout-decoupling-and-ui-structure.md`：`LayoutMetrics` 不可变，皮肤只改绘制；UI/代码/表格三类字体独立；终端跟随主主题；设计、令牌数据、绘制代码三层分离。
- `docs/governance/issue-and-milestone-spec.md`：Pin 后冻结命令、事件、数据结构、错误码与 l10n Key；Stitch 导出必须映射统一令牌和 `.arb`。
- `docs/design/README.md`：过程图放 `staging/`，定稿规范放本文档及 `themes/`、`features/`。

### 1.1 本草案冻结的建议值

| 项目 | 冻结建议值 | 实施说明 |
| :--- | :--- | :--- |
| 最小窗口 | 1024 × 640 | 建议按 Flutter 客户区逻辑像素解释，不含操作系统标题栏；Pin 后复核此口径 |
| 参考窗口 | 1440 × 900 | 用于母版、Golden 与 Stitch 对照 |
| toolbar | 48 | 窗口顶部固定单行 |
| tab | 40 | 工作区标签栏固定单行 |
| asset sidebar | 展开 280，折叠 48 | 资产目录主侧栏 |
| detail panel | 320 | 默认收起；不占主内容宽度 |
| status bar | 28 | 窗口底部固定单行 |
| 栅格 | 8dp | 1dp 仅用于绘制细线、1dp 调整和文字内部度量，不用于新增布局间距阶梯 |
| 控件高度 | 32 / 40 | 紧凑型 32，主操作型 40 |
| 侧栏行高 | 32 | 目录、列表和导航项 |
| 页面/面板 padding | 16 | 不再使用 24 |
| 区块间距 | 8 / 16 | 不再使用 12 |
| 固定单行文本 | `StrutStyle` | 强制固定行高与基线占位 |
| 字体 | UI / code / table 三类独立 | 按用户偏好 > 主题 > 系统回退解析 |
| 皮肤 | 只改绘制，不改外接盒 | 控件位置、尺寸、热区和滚动条占位不随主题变化 |

这些数值是实施基线，不是 Pin 完成声明。任何修改都必须回到 Design Issue 评审，不能由某个皮肤私自定义覆盖。

### 1.2 当前骨架与本文的差异

当前 `ui/lib/theme/layout_metrics.dart` 仅含 `toolbarHeight = 48`、`pagePadding = 24`、`sectionSpacing = 12`、`cardBorderWidth = 1` 的骨架默认值。除 toolbar 外，边距与间距不符合本文；tab、侧栏、详情面板、状态栏等字段也尚未建立。

后续实施必须把 24/12 迁移到 16/8/16，并补齐完整字段。不得把当前骨架默认值解释为已冻结终值，也不得为了迁就旧默认值修改本文建议值。本次只建立文档契约，不修改上述 Dart 文件。

## 2. 信息架构与区域

### 2.1 单一工作台壳

窗口采用固定的五区结构。业务模块在工作区内切换，不为每个模块另起一套全局导航。

```text
┌──────────────────────────── toolbar 48 ────────────────────────────┐
│ 应用入口 / 工作区切换 / 搜索与命令入口 / 外观与语言             │
├──────────────────────────── tab 40 ────────────────────────────────┤
│ 工作区标签：可关闭、可横向滚动，不改变栏高                         │
├──────────────┬───────────────────────────────┬───────────────────┤
│ asset        │ 主工作区                      │ detail             │
│ sidebar      │ 业务页面 / 表格 / 终端 / 画布 │ 320，默认收起      │
│ 280 / 48     │ 唯一弹性区域                  │ 窄窗改为覆盖层     │
├──────────────┴───────────────────────────────┴───────────────────┤
│ status 28：连接状态 / 当前对象 / 后台任务 / 提示                   │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 区域表

| 区域 | 职责 | 固定与弹性尺寸 | 默认状态 | 不允许的行为 |
| :--- | :--- | :--- | :--- | :--- |
| toolbar | 应用标识、工作区入口、全局搜索/命令入口、外观与语言入口 | 高 48 | 始终可见 | 不换成两行；不因主题增加阴影占位 |
| tab bar | 已打开工作项标签、关闭、更多项入口 | 高 40 | 至少一个母版工作项 | 不因标题变长增加栏高；不挤占状态栏 |
| asset sidebar | 资产目录、收藏、目录操作入口 | 宽 280 / 48 | 参考窗口展开 | 不用内容最小宽度反向撑开侧栏 |
| workspace | 当前业务页面或占位页 | 宽、高自适应 | 填满剩余空间 | 不把整表或整份日志一次性交给 Dart 堆 |
| detail panel | 当前对象属性、上下文操作 | 宽 320 | 收起 | 不在最小窗口强制与侧栏同时内联 |
| status bar | 连接、任务、对象数量、简短状态 | 高 28 | 始终可见 | 不用多行错误描述；详细错误进日志/对话框 |
| command palette | 跨工作区搜索命令并执行 | 覆盖层，宽 560，最大不超过视口减 32 | 关闭 | 不抢占当前工作项焦点；不显示明文凭据 |
| menu / dialog | 上下文操作、确认与设置 | 菜单行高 32；对话框宽度按内容设上限 | 按需打开 | 不通过弹窗改写 `LayoutMetrics` |

### 2.3 母版视觉方向

2026-12-15 修订后的 Stitch 母版采用深色系作为首要视觉参考，同时保留 Material 浅色主题的契约与回归要求：

- 顶部 Logo 区与左侧资产面板同宽、同背景、同右边界，形成连续左侧栏；两者之间不留缝隙、圆角缺口或独立悬浮卡片。
- 多标签栏从主内容区左边缘开始，即左侧面板右边界；不延伸到 Logo 区或左侧面板上方。
- 使用低亮度中性深灰背景、分层表面、细边框和克制的蓝色强调色。禁止纯黑大片背景、渐变与夸张阴影。
- 深色调整只改变视觉令牌，不改变第 3 节的任何尺寸、行高与热区。浅色、深色与复古皮肤必须通过同一套零位移测试。

### 2.4 导航与状态

- 一级入口以工作区标签和命令面板为骨架，资产侧栏只负责资产上下文，不承载全部业务导航。
- M1 只实现工作台壳与可导航占位能力。终端、数据库、文件、笔记等入口是否可见由对应里程碑的 Pin 决定，不把占位页当成业务已交付。
- 当前选中项、展开路径、侧栏状态、详情状态和活动标签必须可区分；不能只靠颜色表达。
- 状态栏按“关键状态 > 当前对象 > 任务摘要 > 次要提示”优先级截断，保证连接状态优先可见。

## 3. 尺寸与度量

### 3.1 单位与盒模型

- 所有度量使用 Flutter 逻辑像素；8dp 栅格用于布局，不等同于物理像素或操作系统缩放。
- 外接盒尺寸包含边框、内边距和内容区域。皮肤画笔在给定矩形内部绘制，边框不得把盒子撑大。
- 同一视觉规格只定义一个布局事实来源：`LayoutMetrics`。主题 TOML 不包含布局字段，皮肤不得复制尺寸常量。
- 圆角、阴影、渐变、边框粗细和表面材质属于视觉令牌；它们只能改变内部像素，不得改变外部布局结果。

### 3.2 全局度量表

| 令牌 | 数值 | 用途 |
| :--- | :--- | :--- |
| `window.minWidth` | 1024 | 最小客户区宽度 |
| `window.minHeight` | 640 | 最小客户区高度 |
| `window.referenceWidth` | 1440 | 参考母版宽度 |
| `window.referenceHeight` | 900 | 参考母版高度 |
| `grid.unit` | 8 | 基础栅格 |
| `toolbar.height` | 48 | 全局工具栏 |
| `tab.height` | 40 | 工作区标签栏 |
| `assetSidebar.widthExpanded` | 280 | 资产侧栏展开态 |
| `assetSidebar.widthCollapsed` | 48 | 资产侧栏折叠态 |
| `detailPanel.width` | 320 | 详情面板及窄窗覆盖层 |
| `statusBar.height` | 28 | 状态栏 |
| `page.padding` | 16 | 页面与面板统一内边距 |
| `section.gapCompact` | 8 | 紧密关联区块间距 |
| `section.gapDefault` | 16 | 默认区块间距 |
| `control.heightCompact` | 32 | 紧凑按钮、输入框、菜单项、侧栏行 |
| `control.heightDefault` | 40 | 主按钮、主要输入框、标签 |
| `sidebar.rowHeight` | 32 | 资产树和列表行 |
| `divider.stroke` | 1 | 分割线视觉宽度；不额外增加布局厚度 |
| `panel.borderInset` | 1 | 面板边框内缩绘制，不改变外接盒 |
| `commandPalette.width` | 560 | 命令面板基础宽度 |
| `commandPalette.maxWidth` | 视口宽减 32 | 覆盖层水平安全边距 |
| `commandPalette.rowHeight` | 40 | 命令结果行 |
| `dialog.maxWidth` | 480 | 通用对话框建议上限；特殊业务表格另按 Pin 定义 |
| `tooltip.delay` | 500ms | 悬停提示建议延迟；不改变触发区域 |

### 3.3 字体与行高度量表

字号和行高同样属于布局契约，不能由皮肤调整。具体字体族来自主题与用户偏好，字号不能随字体族切换。

| 文本角色 | 字号 | 固定行高 | 字号令牌 | 典型使用 |
| :--- | :--- | :--- | :--- | :--- |
| UI caption | 12 | 16 | `ui.caption` | 状态栏、辅助说明、时间戳 |
| UI body | 14 | 20 | `ui.body` | 标签、菜单、表单、正文 |
| UI subtitle | 16 | 24 | `ui.subtitle` | 面板标题、分区标题 |
| code | 13 | 18 | `code.body` | 终端、SQL、日志 |
| table | 12 | 16 | `table.compact` | 密集表格默认行 |
| table emphasized | 13 | 18 | `table.default` | 需要提高可读性的表格行 |

- 所有固定高度单行文本启用强制 `StrutStyle`，使用对应字号、行高与 `forceStrutHeight`；基线由固定行框决定，不由字体偶然升降部决定。
- 32 高控件配 16 行高，40 高控件配 20 行高；剩余空间均分，不靠内容高度撑开控件。
- 代码区若显示行号，行号与正文共享 code 行高和基线；表格行高由 table 令牌决定，不能由单元格内容决定。

### 3.4 组件度量表

| 组件 | 外接尺寸 | 内部规则 |
| :--- | :--- | :--- |
| toolbar 按钮 | 32 × 32 热区，40 × 40 可用于主要入口 | 图标不改变热区；tooltip 不参与布局 |
| tab | 最小宽 96，高 40 | 标题单行省略；关闭按钮使用 32 热区 |
| 侧栏标题 | 高 32 | 与侧栏行对齐 |
| 资产树行 | 高 32 | 缩进每级 16；展开箭头热区至少 32 |
| 面板标题栏 | 高 40 | 标题单行，操作按钮 32 |
| 详情字段行 | 最小高 32，按内容以 8 的倍数增高 | 标签与值分区；长值换行或滚动，不撑宽面板 |
| 表格表头 | 高 32 | 单行；排序图标不改变列宽分配结果 |
| 表格数据行 | 默认 32 | 单元格单行省略，全文由详情或复制获得 |
| 文本输入框 | 高 32 / 40 | 边框内缩；错误提示在框外固定区域显示 |
| 主按钮 | 高 40 | 最小水平内边距 16；宽度由内容决定但受父容器约束 |
| 对话框按钮 | 高 40 | 操作区与内容区间距 16 |
| 滚动条 | 建议视觉宽 8，热区 16 | 热区不得覆盖相邻可点击控件；具体平台适配待 Pin 复核 |
| 分割线 | 视觉 1 | 使用固定位置，不用阴影模拟额外占位 |

## 4. 响应式与最小宽度退化

### 4.1 宽度规则

| 客户区宽度 | 资产侧栏 | 详情面板 | 主工作区与退化动作 |
| :--- | :--- | :--- | :--- |
| < 1024 | 不允许进入正常工作台 | 不允许进入正常工作台 | 阻止启动并提示最小尺寸；若由用户拖小，钳制到 1024 × 640 后重排，不压缩固定栏高度 |
| 1024–1151 | 初始折叠 48；用户可展开 280 | 强制覆盖层，不内联 | 详情从右侧覆盖主区，宽 320；打开时保留主区布局，关闭恢复原焦点 |
| 1152–1279 | 初始展开 280；可手动折叠 | 覆盖层 | 侧栏手动展开不改变栏高和主区最小宽度 |
| 1280–1439 | 展开 280；可手动折叠 | 默认收起；用户打开时先尝试内联，主区不足则覆盖层 | 内联条件为展开侧栏 + 320 详情后主区不少于 560 |
| ≥ 1440 | 展开 280；可手动折叠 | 默认收起；打开时可内联 | 参考态：详情打开后主区仍约 840 |

“初始”只影响新会话或首次布局。用户显式折叠/展开状态可在当前会话保留，但任何状态都必须满足最小窗口约束。主题切换、语言切换和详情开关均不得重置该状态。

### 4.2 高度与内容退化

- 640 高度下固定区域共占 48 + 40 + 28 = 116，剩余工作区为 524。主区不得要求固定最小高度把状态栏顶出窗口。
- 主区高度不足时优先滚动其内容，不缩减 toolbar、tab、status 三类固定栏。
- 标签过多时标签栏内部横向滚动，不增加高度，不换行。
- 状态栏只保留一个高优先级状态与计数；其他状态进入可展开的任务面板。任务面板的具体交互在对应业务 Pin 中定义。
- 侧栏内容只垂直滚动；树缩进不能引起水平滚动，长名称省略并显示 tooltip。
- 详情面板在小高度下分为固定标题和可滚动内容区，底部操作区不遮挡内容。

### 4.3 文本与语言退化

- 界面从英文切到中文、从中文切到英文时，区域宽度与控件高度完全不变。
- 英文长标签优先省略，不把英文硬拆成多行；重要操作必须有可访问的完整名称。
- 最小窗口不允许通过缩小字号、改行高或缩减侧栏折叠宽度来“解决”溢出。
- 业务自定义内容可以声明最小宽度；当主区低于该宽度时，改为内部横向滚动或覆盖式详情，不能反向压缩全局固定区。

## 5. 键鼠、焦点与命令面板

### 5.1 默认快捷键

下表是工作台壳建议绑定。终端、编辑器等拥有自身按键语义的活动区域优先消费本地按键；命令面板、窗口级关闭与设置入口除外。macOS 以 `Cmd` 对应 `Ctrl`，最终映射需在三端 Pin 复核。

| 快捷键 | 命令 ID | 行为 |
| :--- | :--- | :--- |
| `Ctrl+K` | `workbench.commandPalette.open` | 打开命令面板，输入框聚焦并选中已有查询 |
| `Ctrl+B` | `workbench.assets.toggle` | 展开或折叠资产侧栏 |
| `Ctrl+Shift+D` | `workbench.detail.toggle` | 打开或收起当前对象详情 |
| `Ctrl+,` | `appearance.settings.open` | 打开外观设置 |
| `Ctrl+Tab` / `Ctrl+Shift+Tab` | `workbench.tab.next` / `workbench.tab.previous` | 循环切换工作项 |
| `Ctrl+1`–`Ctrl+9` | `workbench.tab.select` | 选择对应序号标签 |
| `Ctrl+W` | `workbench.tab.close` | 请求关闭当前标签；有未保存状态时先确认 |
| `Esc` | 上下文动作 | 优先关闭命令面板/菜单/覆盖层；无覆盖层时取消当前局部选择 |

快捷键不能绕过未保存确认、权限或安全审批。快捷键提示使用 l10n 文本，平台符号在 UI 适配层转换，不写死在业务文案中。

### 5.2 命令面板

1. 打开时保留当前工作区和选择，不清空终端输入、表格选择或草稿。
2. 面板由查询输入、命令结果列表、空结果和错误状态组成。结果行高 40，单行省略；最多显示 8 行，列表内部滚动。
3. 查询按命令标题、关键词、分类匹配；标题与分类均来自 `.arb`，匹配前做 Unicode 规范化与大小写折叠。
4. `↑` / `↓` 循环移动高亮项，`Enter` 执行，`Esc` 关闭并还原焦点。鼠标悬停只改变视觉高亮，不抢占键盘高亮。
5. 执行前显示命令说明和必要参数；高风险命令必须显示风险与确认，不在搜索阶段执行。
6. 执行中禁用重复提交但允许取消；成功显示简短状态，失败显示稳定错误码和本地化说明。
7. 最近使用只能存命令 ID 与时间，不存查询中的资产名、地址、口令或终端输出。
8. 面板关闭后键盘焦点回到触发按钮或原活动区域。结果为空时显示 l10n 文案，并保留输入框焦点。

### 5.3 鼠标与焦点

- 所有图标按钮必须有 tooltip 与语义化可访问名称；不能只靠图标表达功能。
- 菜单项高亮、选中、禁用和危险操作必须有文字或图形标记，不能只靠颜色。
- 焦点指示器在控件外接盒内绘制，厚度建议 1–2dp，不改变热区、布局或滚动位置。
- tooltip 用于展示被截断的完整单行文本；交互控件不依赖 tooltip 才能被发现。
- 右键菜单遵循系统位置约束，贴边时翻转；菜单打开后键盘方向键、`Enter`、`Esc` 可用。
- 双击、拖动选择与点击冲突由业务区域声明；工作台壳不拦截业务区未声明的指针事件。

## 6. 三类字体、截断与终端度量

### 6.1 字体职责与解析

| 字体令牌 | 用途 | 必需能力 | 禁止用途 |
| :--- | :--- | :--- | :--- |
| `ui_font` | 菜单、标签、导航、表单、弹窗、状态栏 | 简体中文与英文均衡，CJK 回退可用 | 不作为代码或数字表格字体 |
| `code_font` | SSH 终端、SQL、日志、配置代码 | 严格等宽 ASCII；易区分 `0/O`、`1/l/I`；稳定基线 | 不用比例字体模拟代码对齐 |
| `table_font` | 查询结果、文件列表数值列、审计统计 | 等宽数字（Tabular Figures）；列值不滚动抖动 | 不用 UI 字体替代表格数字对齐 |

字体解析顺序固定为：

1. 用户显式偏好：逐类覆盖，不要求一次设置三类。
2. 当前激活主题的三类默认字体栈。
3. 平台系统回退链：覆盖中文、英文、代码与表格所需字形。

切换主题不得清除用户显式字体偏好。“跟随主题”必须是可恢复的显式状态，不能把用户选择和主题默认值混存。

### 6.2 截断与折行规则

| 场景 | 规则 | 完整内容入口 |
| :--- | :--- | :--- |
| toolbar、tab、侧栏行、菜单、状态栏 | `maxLines: 1` + `TextOverflow.ellipsis` + 固定 `StrutStyle` | tooltip；对象详情 |
| 表格单元格 | 单行省略，列宽由列定义与可用宽度决定 | 详情、复制、需要时的查看器 |
| 路径、主机名、长标识 | 尾部省略优先，保留末尾关键信息时可使用中间省略，但组件必须统一 | tooltip 与复制 |
| 详情说明、配置文本 | 固定行高倍数折行，外层定界滚动 | 滚动或专用编辑器 |
| 终端与代码 | 不允许省略号改变语义；按网格绘制，越界字形在单元格内裁剪或缩放 | 横向滚动、选择复制、搜索 |

禁止仅用字符数截断。必须先按实际文本绘制宽度计算，并考虑中英混排、组合字符和字体回退。省略号本身也必须落在固定行框内。

### 6.3 终端网格

- Rust `ltf-term-vt` 维护单元格索引，Flutter 按可见单元格增量绘制；不把整段 ANSI 文本反复交给 Dart 排版。
- ASCII 占 1 格，CJK 全角占 2 格。组合字符附着在前一单元格，不新增列。
- 以 `code_font` 的 ASCII 前进宽度为单格宽；CJK 回退字形按 2 格宽约束绘制，不改变列坐标。
- 字形越界时裁剪或缩放到单元格框内，不能推动后续字符。
- 字体加载未完成时先显示测量占位，完成后再绘制；不得先按比例字体布局再切换，造成可见跳动。

## 7. 主题 TOML 与 Rust↔Flutter 加载契约

> 本节为接口草案。字段、错误码与版本策略需在 Pin 时与 Rust/Flutter 实施方共同复核；当前仓库尚无主题 TOML 实现，不得把示例视为已加载成功的主题包。

### 7.1 职责与目录

| 层 | 位置 | 职责 |
| :--- | :--- | :--- |
| 设计文档 | `docs/design/` | 信息架构、交互、度量、视觉约束 |
| 令牌事实来源 | `assets/themes/*.toml` | 三类字体默认栈、色板、ANSI 16 色、对比度元数据 |
| 契约解析与校验 | `crates/app/ltf-theme-spec/` | L4 解析 TOML、版本校验、生成不可变快照、注入索引色板 |
| 编排与桥接 | `ltf-runtime` / `ltf-ffi` | 读取用户偏好、选择主题、向 Flutter 暴露控制面快照 |
| UI 绘制 | `ui/lib/theme/`、`ui/lib/design_system/` | 映射 `ThemeData` / `LtfThemeExtension`，由 `ChromePainter` 绘制皮肤 |

`ltf-term-vt` 与 `ltf-graph-layout` 只接收 L4 注入的抽象色板索引或 `ports` 值对象，严禁依赖 `ltf-theme-spec`。终端高频路径传单元格与色板索引，不传高频 JSON 或逐格颜色字符串。

### 7.2 TOML 字段草案

| 字段 | 类型 | 必需 | 规则 |
| :--- | :--- | :--- | :--- |
| `schema_version` | 整数 | 是 | 首版为 1；未知主版本拒绝加载 |
| `id` | 稳定字符串 | 是 | 全仓唯一，用于偏好持久化和测试快照 |
| `family` | 枚举字符串 | 是 | `material`、`win31`、`win98`、`winxp`、`win10`、`classic_mac` |
| `mode` | 枚举字符串 | 是 | `light` 或 `dark` |
| `ui_font` | 字符串数组 | 是 | 按顺序回退，不能为空 |
| `code_font` | 字符串数组 | 是 | 等宽候选链，不能为空 |
| `table_font` | 字符串数组 | 是 | 等宽数字候选链，不能为空 |
| `colors.*` | `#RRGGBB` | 是 | 见下方语义色清单 |
| `ansi_0`–`ansi_15` | `#RRGGBB` | 是 | 与终端背景构成可读映射 |
| `metadata.contrast_reference` | 字符串 | 是 | 记录对比度计算或审核依据；不伪造“已审核”结论 |
| `metadata.min_normal_contrast` | 数值 | 是 | 普通文本门槛建议 4.5 |

主题包禁止出现窗口尺寸、面板宽度、间距、行高、控件高度、字号或热区字段。字体族可以变化，字号与行高仍由 `LayoutMetrics` 决定。

### 7.3 TOML 结构示例

以下仅演示结构。色值为可解析的示例，不是已选定的 Material 或复古主题色板；实施时必须用真实主题数据替换并完成对比度验证。

```toml
schema_version = 1
id = "example-material-dark"
family = "material"
mode = "dark"

ui_font = ["system-ui", "Noto Sans CJK SC", "Microsoft YaHei UI"]
code_font = ["monospace", "Noto Sans Mono CJK SC"]
table_font = ["monospace", "Noto Sans Mono CJK SC"]

ansi_0 = "#4B5563"
ansi_1 = "#F28B82"
ansi_2 = "#81C995"
ansi_3 = "#FDD663"
ansi_4 = "#8AB4F8"
ansi_5 = "#C58AF9"
ansi_6 = "#78D9EC"
ansi_7 = "#D5DBE5"
ansi_8 = "#9AA4B2"
ansi_9 = "#F28B82"
ansi_10 = "#81C995"
ansi_11 = "#FDD663"
ansi_12 = "#8AB4F8"
ansi_13 = "#C58AF9"
ansi_14 = "#78D9EC"
ansi_15 = "#FFFFFF"

[colors]
background = "#12151C"
surface = "#1A1F29"
surface_variant = "#232A36"
foreground = "#E5E9F0"
foreground_muted = "#AAB4C3"
border = "#4A5568"
accent = "#8AB4F8"
on_accent = "#10141B"
danger = "#F2B8B5"
warning = "#E7C48A"
success = "#A8D5BA"
selection = "#28456B"
cursor = "#E5E9F0"

[metadata]
contrast_reference = "example-only; replace with verified evidence"
min_normal_contrast = 4.5
```

### 7.4 语义色清单

每个主题必须提供 `background`、`surface`、`surface_variant`、`foreground`、`foreground_muted`、`border`、`accent`、`on_accent`、`danger`、`warning`、`success`、`selection`、`cursor`。皮肤可在这些语义色上做绘制变化，但不得自行发明业务页面色值。

建议验收门槛：普通文本与所在背景至少 4.5:1，大文本至少 3:1，关键控件边界和焦点指示至少 3:1。复古皮肤也必须满足；不能用“复古风格”豁免可读性。具体门槛与测量工具需 Pin 后确认。

### 7.5 解析、偏好与加载顺序

1. 启动时枚举并校验主题包目录，拒绝 schema 主版本不兼容、缺字段、非法色值或字体栈为空的包。
2. 校验三类字体、语义色与 ANSI 映射。字体缺失时按系统回退解析，并记录实际回退链。
3. 读取用户偏好：主题 ID、每类字体显式选择、严格纯色模式、界面语言。偏好不含主题色值的第二份副本。
4. 按“用户显式字体 > 当前主题字体 > 系统回退”生成解析后的字体令牌。
5. L4 生成带 `schema_version`、`theme_id`、字体栈、语义色、ANSI 索引和纯色模式状态的不可变快照。
6. 通过 `ltf-runtime` / `ltf-ffi` 控制面一次发送快照；Flutter 构建 `ThemeData`、`LtfThemeExtension` 与 `ChromePainter`。
7. Flutter 回执包含实际解析到的字体族和失败回退项。Rust 不直接读取 Dart 字体度量。
8. 切换主题时保留当前滚动位置、选区、输入、标签顺序、侧栏与详情状态。加载失败保持当前主题，并显示本地化错误。

主题切换属于低频控制面操作，可以接受完整快照。终端输出、表格切片等高频数据不得附带主题快照。

### 7.6 Rust↔Flutter 接口草案

| 方向 | 名称 | 载荷草案 | 结果/约束 |
| :--- | :--- | :--- | :--- |
| Flutter → Rust | `ThemeCommand::SetTheme` | `request_id`、`theme_id` | 校验并广播 `ThemeChanged`；失败保留旧主题 |
| Flutter → Rust | `ThemeCommand::SetFontOverride` | `request_id`、`font_role`、`family` 或 `follow_theme` | 只改指定字体类 |
| Flutter → Rust | `ThemeCommand::SetMonochrome` | `request_id`、`enabled` | 持久化偏好并更新终端模式 |
| Flutter → Rust | `LocaleCommand::SetLocale` | `request_id`、`locale` | 只支持 `zh` / `en`；界面文案仍由 Flutter `.arb` 生成 |
| Flutter → Rust | `ShellCommand::Execute` | `request_id`、`command_id`、类型化参数 | M1 可返回 `NOT_READY` 或 Mock 结果，不得伪装业务成功 |
| Rust → Flutter | `ThemeChanged` | 完整主题快照、回退信息 | Flutter 原子替换主题，不触发工作区重建 |
| Rust → Flutter | `PreferenceChanged` | 变更的偏好字段、版本号 | 用于跨窗口同步，不携带秘密 |
| Rust → Flutter | `CommandFinished` | `request_id`、`success`、稳定错误码、非敏感摘要 | 文案由 Flutter 根据错误码和 l10n Key 生成 |
| Rust → Flutter | `PaletteIndices` | ANSI 0–15 的逻辑索引、主主题语义索引 | L3 渲染器不接收 L4 类型，不产生反向依赖 |

通用错误码草案：`INVALID_ARGUMENT`、`UNSUPPORTED_COMMAND`、`NOT_READY`、`THEME_NOT_FOUND`、`THEME_INVALID`、`FONT_UNAVAILABLE`、`CANCELLED`、`INTERNAL`。错误正文不得回显口令、私钥、Token 或完整敏感资产地址。

Pin 时必须确认：快照字段命名、参数联合类型、错误码集合、窗口数量下的偏好广播，以及 Rust Mock 与真实 Core 的切换边界。

## 8. 中英 l10n Key 清单

中文为主界面，英文为第二展示语言。所有可见文案必须来自 `.arb`；命令 ID、错误码、枚举值和字体族名不翻译。现有 `appTitle`、`shellHeadline`、`shellSubtitle`、`switchLanguageTooltip`、`localeZhLabel`、`localeEnLabel` 保留并继续使用。

### 8.1 工作台与导航

| Key | 简体中文 | English | 使用位置 |
| :--- | :--- | :--- | :--- |
| `appTitle` | LatteFly 运维工作台 | LatteFly Ops Workbench | 窗口标题 |
| `shellHeadline` | LatteFly 桌面工作台骨架已就绪 | LatteFly Thin Desktop Shell Ready | M1 母版标题 |
| `shellSubtitle` | 安全第一 · 性能第二 · 美工第三 | Security First · Performance Second · Craft Third | M1 母版说明 |
| `workspace` | 工作区 | Workspace | 工作区入口 |
| `workspaceSwitcherTooltip` | 切换工作区 | Switch workspace | toolbar |
| `assetsTitle` | 资产 | Assets | 侧栏标题 |
| `assetsExpandTooltip` | 展开资产侧栏 | Expand asset sidebar | 折叠态按钮 |
| `assetsCollapseTooltip` | 折叠资产侧栏 | Collapse asset sidebar | 展开态按钮 |
| `assetSearchPlaceholder` | 搜索资产 | Search assets | 侧栏搜索 |
| `assetEmpty` | 暂无资产 | No assets | 侧栏空状态 |
| `favorites` | 收藏 | Favorites | 侧栏分组 |
| `recentItems` | 最近使用 | Recent | 侧栏分组 |
| `detailTitle` | 详情 | Details | 详情标题 |
| `detailCloseTooltip` | 关闭详情 | Close details | 详情关闭 |
| `detailEmpty` | 选择一个对象以查看详情 | Select an item to view details | 详情空状态 |
| `closeTabTooltip` | 关闭标签 | Close tab | 标签关闭 |
| `moreTabsTooltip` | 更多工作项 | More workspaces | 标签溢出 |
| `workbenchReady` | 工作台就绪 | Workbench ready | 状态栏 |
| `statusConnected` | 已连接 | Connected | 连接状态 |
| `statusDisconnected` | 未连接 | Disconnected | 连接状态 |
| `statusConnecting` | 连接中 | Connecting | 连接状态 |
| `statusBusy` | 处理中 | Working | 后台状态 |
| `statusItemCount` | {count} 项 | {count} items | 对象计数，使用 ICU 复数 |
| `statusTaskCount` | {count} 个后台任务 | {count} background tasks | 任务计数，使用 ICU 复数 |

### 8.2 命令面板与设置

| Key | 简体中文 | English | 使用位置 |
| :--- | :--- | :--- | :--- |
| `commandPaletteTitle` | 命令面板 | Command palette | 面板标题 |
| `commandSearchPlaceholder` | 搜索命令或设置 | Search commands or settings | 查询输入 |
| `commandGroupWorkbench` | 工作台 | Workbench | 命令分类 |
| `commandGroupAppearance` | 外观 | Appearance | 命令分类 |
| `commandGroupLanguage` | 语言 | Language | 命令分类 |
| `commandNoResults` | 没有匹配的命令 | No matching commands | 空结果 |
| `commandRunning` | 正在执行命令 | Running command | 执行状态 |
| `commandSucceeded` | 命令已完成 | Command completed | 成功状态 |
| `commandFailed` | 命令执行失败 | Command failed | 失败状态 |
| `commandCancel` | 取消 | Cancel | 取消按钮 |
| `appearanceSettingsTitle` | 外观设置 | Appearance settings | 设置标题 |
| `themeLabel` | 主题 | Theme | 设置字段 |
| `themeLight` | 浅色 | Light | 主题名称 |
| `themeDark` | 深色 | Dark | 主题名称 |
| `themeFollowSystem` | 跟随系统 | Follow system | 主题选择 |
| `fontUiLabel` | 界面字体 | UI font | 字体设置 |
| `fontCodeLabel` | 代码字体 | Code font | 字体设置 |
| `fontTableLabel` | 表格字体 | Table font | 字体设置 |
| `fontFollowTheme` | 跟随主题 | Follow theme | 字体覆盖状态 |
| `fontSystemDefault` | 系统默认 | System default | 字体回退名称 |
| `terminalColorModeLabel` | 终端配色 | Terminal colors | 设置分组 |
| `terminalHarmonized` | 主题调和色板 | Harmonized theme palette | 默认模式 |
| `terminalMonochrome` | 严格纯色模式 | Strict monochrome | 纯色模式 |
| `languageLabel` | 界面语言 | Interface language | 设置字段 |
| `languageChinese` | 简体中文 | Simplified Chinese | 语言名称 |
| `languageEnglish` | 英语 | English | 语言名称 |
| `switchLanguageTooltip` | 切换界面语言（中文 / English） | Switch UI language (中文 / English) | 语言按钮 |
| `localeZhLabel` | 当前语言：简体中文 | Current language: Simplified Chinese | 语言状态 |
| `localeEnLabel` | 当前语言：English | Current language: English | 语言状态 |

### 8.3 通用操作、确认与错误

| Key | 简体中文 | English | 使用位置 |
| :--- | :--- | :--- | :--- |
| `actionOk` | 确定 | OK | 对话框 |
| `actionCancel` | 取消 | Cancel | 对话框 |
| `actionClose` | 关闭 | Close | 关闭按钮 |
| `actionApply` | 应用 | Apply | 设置 |
| `actionReset` | 恢复默认 | Reset | 设置 |
| `actionRetry` | 重试 | Retry | 错误恢复 |
| `actionCopy` | 复制 | Copy | 上下文操作 |
| `actionExpand` | 展开 | Expand | 树节点 |
| `actionCollapse` | 收起 | Collapse | 树节点 |
| `confirmDiscardTitle` | 有未保存的更改 | You have unsaved changes | 确认标题 |
| `confirmDiscardMessage` | 关闭后将丢失未保存的更改。是否继续？ | Closing will discard unsaved changes. Continue? | 确认正文 |
| `minimumWindowTitle` | 窗口尺寸过小 | Window too small | 最小尺寸提示 |
| `minimumWindowMessage` | 工作台最小尺寸为 1024 × 640。 | The workbench requires a minimum size of 1024 × 640. | 最小尺寸提示 |
| `genericLoading` | 加载中 | Loading | 局部等待 |
| `genericNotAvailable` | 暂不可用 | Not available | 能力缺失 |
| `errorInvalidArgument` | 参数无效。 | Invalid argument. | `INVALID_ARGUMENT` |
| `errorUnsupportedCommand` | 当前版本不支持此命令。 | This command is not supported in this version. | `UNSUPPORTED_COMMAND` |
| `errorNotReady` | 对应功能尚未就绪。 | This feature is not ready yet. | `NOT_READY` |
| `errorThemeNotFound` | 找不到指定主题。 | The selected theme was not found. | `THEME_NOT_FOUND` |
| `errorThemeInvalid` | 主题文件无效，已保留当前主题。 | The theme is invalid. The current theme was kept. | `THEME_INVALID` |
| `errorFontUnavailable` | 找不到指定字体，已使用回退字体。 | The selected font is unavailable. A fallback font is being used. | `FONT_UNAVAILABLE` |
| `errorCancelled` | 操作已取消。 | The operation was cancelled. | `CANCELLED` |
| `errorInternal` | 发生内部错误，请重试。 | An internal error occurred. Please try again. | `INTERNAL` |
| `errorDetailsLabel` | 错误代码：{code} | Error code: {code} | 非敏感诊断信息 |

规则：

- `.arb` 使用稳定的 lowerCamelCase Key；已存在 Key 不改名。动态值使用 ICU 占位符，不在 Dart 中拼接句子。
- 普通文本、长文本、按钮、tooltip 分别使用不同 Key，即使当前译文相同，也不得互相替代。
- Rust 只返回稳定错误码；Flutter 负责本地化，禁止展示 Rust 的原始英文错误字符串作为最终界面文案。
- 词条新增时中英必须同步。英文明显变长时仍按第 4 节退化，不改尺寸。

## 9. ANSI 16 色与严格纯色模式

### 9.1 默认主题调和色板

终端背景、默认前景、光标和选区强制绑定主主题。ANSI 只定义逻辑索引，具体 RGB 由当前主题的 `ansi_0`–`ansi_15` 提供。

| 索引 | 逻辑角色 | 主要用途 |
| :--- | :--- | :--- |
| 0 | 黑/基础暗色 | 默认暗色文本或暗色背景元素 |
| 1 | 红 | 错误、失败、删除 |
| 2 | 绿 | 成功、就绪 |
| 3 | 黄 | 警告、待处理 |
| 4 | 蓝 | 信息、链接、路径提示 |
| 5 | 品红 | 特殊标记、类型区分 |
| 6 | 青 | 次要信息、选中提示 |
| 7 | 白/基础亮色 | 默认亮色文本或亮色背景元素 |
| 8 | 亮黑/次级暗色 | 注释、弱化信息 |
| 9 | 亮红 | 强错误 |
| 10 | 亮绿 | 强成功 |
| 11 | 亮黄 | 强警告 |
| 12 | 亮蓝 | 强信息 |
| 13 | 亮品红 | 强标记 |
| 14 | 亮青 | 上次要信息 |
| 15 | 亮白/高亮 | 高亮文本 |

角色相同不代表浅色与深色主题必须交换索引。主题作者为每个 `mode` 分别选色并校验对比度。普通文本建议全部达到 4.5:1；粗体也不能成为低对比度豁免理由。前景与背景相同或无法区分视为主题校验失败。

### 9.2 严格纯色模式

- 用户可在终端或外观设置开启。开关持久化，并作为终端渲染状态同步。
- 开启后忽略所有 ANSI 0–15 前景色和背景色，不执行 256 色或真彩色扩展。
- 所有字符仅使用主主题 `foreground` / `background`；允许基础粗体、反显，不通过颜色、透明度混合或近似色制造额外色彩。
- 选区与光标仍使用主主题 `selection` / `cursor`，它们是界面状态色，不属于 ANSI 输出色。
- 下划线等非颜色属性可保留，但不能承载颜色语义。
- 关闭后恢复当前主题的 ANSI 16 色映射，不清空终端内容，不改变行列和滚动位置。

### 9.3 验收样本

同一段测试输出必须覆盖：普通文本、ANSI 0–15、粗体、反显、清屏、光标移动、CJK 全角、组合字符和长行。分别在 Material 浅色、Material 深色、Win98 探针和严格纯色模式下截图；核对索引映射、对比度、网格位置与内容完整性。

## 10. Win98 探针验收

Win98 探针用于证明 `ChromePainter` 能在固定盒内完成复古绘制，不是交付完整 Win98 主题。探针至少包含按钮与面板，覆盖以下状态。

| 探针对象 | 状态 | 验收点 |
| :--- | :--- | :--- |
| 按钮 32 × 32 | 默认、悬停、按下、禁用、聚焦 | 3D 凸起/凹陷双线边框完整画在盒内；按下不改变热区 |
| 按钮 40 × 40 | 默认、按下、聚焦 | 与 32 按钮共享同一皮肤逻辑，仅外接高度不同 |
| 面板 | 凸起、凹陷、禁用 | 边框内缩 1dp；标题栏与内容区位置不随皮肤变化 |
| 选中状态 | 选中/未选中 | 通过边框和标记共同表达，不改变行高与列宽 |
| 文本 | 中文、英文长文本、截断 | 固定 `StrutStyle`，省略号不越界，完整名称可访问 |

验收要求：

1. 同一组件树分别套用 Material 浅色、Material 深色与 Win98 探针，业务状态和输入完全一致。
2. 三个主题下所有探针组件的全局 `RenderBox` 位置与尺寸逐一相同，偏移为 0。
3. 按钮、面板、树行、tab 的点击热区与焦点顺序完全一致。
4. Win98 视觉截图确认边框、高光、阴影均未溢出盒外，不使用额外 margin/padding 补偿。
5. 在 1024 × 640 和 1440 × 900 两个尺寸重复，确认窗口重排不引入主题相关差异。
6. 记录 Flutter、Dart、操作系统、字体和 DPR 环境。未在真实 Windows 上验证时，只能记录宿主平台截图结果，不能宣称 Windows 验收通过。

## 11. Golden 与零位移验证

### 11.1 两类断言

| 断言 | 比较内容 | 主题切换要求 |
| :--- | :--- | : |
| 布局不变量 | 关键 `RenderBox` 的全局 x/y/width/height、热区、滚动位置、焦点 | 跨主题必须完全一致 |
| Golden 像素 | 控件、面板和母版在固定环境下的截图 | 允许皮肤像素不同，但必须与对应主题基线一致 |

Golden 不能替代坐标断言，坐标相同也不能证明复古绘制正确，两者都要保留。

### 11.2 布局不变量方法

1. 为工作台区域和组件建立稳定 Key，例如 toolbar、tab bar、asset sidebar、workspace、detail panel、status bar、探针按钮和面板。
2. 固定窗口逻辑尺寸、DPR、locale、字体回退、文本、图标、滚动位置和业务状态。
3. 渲染 Material 浅色并采集每个 `RenderBox` 的全局矩形、尺寸与热区；序列化为 JSON 或测试快照。
4. 原子切换到 Material 深色与 Win98，不重建工作区状态树；每帧等待同一渲染条件后重新采集。
5. 对 x、y、width、height 做精确相等断言，不用近似容差掩盖布局变化。比较前统一坐标变换，不直接比较不同 DPR 的物理像素。
6. 重复切换 10 次并执行打开/关闭详情、折叠/展开侧栏、切换语言、tab 滚动，确认每次稳定后坐标都回到相同结果。

### 11.3 Golden 方法

- 固定测试字体和宿主环境。中文字体必须随测试可复现，不能依赖某台机器恰好安装了某字体。
- 参考母版使用 1440 × 900；最小窗口使用 1024 × 640。至少覆盖 Material 浅色、Material 深色、Win98 探针和纯色终端。
- 文本样本包含：中英混排、超长英文、超长中文、CJK 全角、组合字符、数字表格、代码易混字符。
- Golden 按主题、窗口尺寸、locale、字体栈命名。只有像素变化没有坐标变化时，仍需人工确认是有意皮肤变更。
- CI 使用 `flutter test` 执行坐标断言；像素基线使用 `flutter test --update-goldens` 在受控维护环境更新，更新后必须人工审阅 Diff。
- 当前仓库只有 `ui/test/golden/.gitkeep`，尚未建立上述测试。以下是实施后的目标命令，不代表现在已存在或已运行：

```bash
cd ui
flutter test test/golden/layout_invariance_test.dart
flutter test test/golden/workbench_material_test.dart
flutter test test/golden/win98_probe_test.dart
flutter test test/golden/terminal_palette_test.dart
```

### 11.4 回归矩阵

| 维度 | 必测组合 |
| :--- | :--- |
| 尺寸 | 1024 × 640、1440 × 900 |
| 主题 | Material 浅色、Material 深色、Win98 探针 |
| 语言 | 简体中文、English |
| 侧栏 | 展开 280、折叠 48 |
| 详情 | 收起、窄窗覆盖、参考窗内联 |
| 字体 | 主题默认、用户覆盖、系统回退 |
| 文本 | 短文本、长英文、长中文、中英混排、组合字符 |
| 终端 | 调和 ANSI 16 色、严格纯色、粗体、反显、CJK |

## 12. 未决项

以下问题不能由实施方静默决定。Pin 后逐项记录结论、证据和批准人。

| 编号 | 未决项 | 当前建议 | 影响 |
| :--- | :--- | :--- | :--- |
| U1 | 最小/参考窗口是否含 OS 标题栏 | 按 Flutter 客户区逻辑像素 | 三端窗口配置与响应式断点 |
| U2 | Stitch 画布与 8dp 栅格的映射方式 | 以逻辑像素标注，导出后映射令牌 | 设计稿到代码的转换方式 |
| U3 | 参考窗详情内联阈值 | 主区不少于 560 才内联，否则覆盖 | 1152–1439 宽度行为 |
| U4 | M1 实际工作区入口和占位页范围 | 只做壳与命令底座，不预造业务页 | IA 与命令清单 |
| U5 | 三类字体的具体字体族、许可与打包方式 | 主题默认栈 + 系统回退；测试字体单独固定 | 包体、跨平台 Golden |
| U6 | Rust↔Flutter 字段名、参数联合类型与错误码 | 采用第 7.6 节草案 | FRB 契约冻结 |
| U7 | 主题对比度门槛与自动校验实现 | 普通文本 4.5:1，关键边界 3:1 | 复古主题可读性 |
| U8 | 严格纯色模式的偏好存储与跨窗口同步 | 存用户偏好，由 L4 广播 | 终端与设置一致性 |
| U9 | macOS 快捷键和 Linux 窗口管理器边界行为 | `Cmd` 对应 `Ctrl`，三端实测 | 键鼠契约 |
| U10 | 滚动条热区、焦点环和 tooltip 的平台差异 | 视觉 8 / 热区 16，平台适配不改外接盒 | 三端一致性 |
| U11 | Golden 测试字体、容差策略和基线更新流程 | 固定字体；坐标零容差；像素人工审阅 | CI 稳定性 |
| U12 | Win98 探针是否在真实 Windows 验收 | 目标平台必须补测，宿主结果不外推 | M1 验收证据 |

## 13. Pin 后复核清单

只有以下项目均有记录后，才能把本文状态改为“已定稿”。不得仅因设计稿导出完成就标记 Pin 完成。

- [ ] Stitch Pin 已实际完成，记录 Pin 版本、链接或不可变标识及日期。
- [ ] 逐项核对第 1.1 节建议值，记录任何差异；未批准前不得改动。
- [ ] 核对最小/参考窗口是否含系统标题栏，确认 U1 口径。
- [ ] 在 1024 × 640 与 1440 × 900 检查 IA、侧栏、详情、标签和状态栏。
- [ ] 检查英文长文案与中文文案，确认省略、tooltip 和换行规则可实现。
- [ ] 确认三类字体候选、许可、打包和系统回退链。
- [ ] 冻结 TOML schema、主题快照、命令、事件、错误码和 Mock/真实 Core 边界。
- [ ] 核对中英 l10n Key 清单；中英词条齐全，占位符和 ICU 复数一致。
- [ ] 确认 ANSI 16 色角色映射、对比度门槛和严格纯色模式行为。
- [ ] 确认 Win98 探针组件、状态、尺寸与目标平台测试环境。
- [ ] 确认 Golden 字体环境、坐标零容差断言、像素基线审阅与更新流程。
- [ ] 关闭或明确转交第 12 节所有未决项；未决项有负责人和验收条件。
- [ ] 复核本文与 `LayoutMetrics`、`LtfThemeExtension`、`ChromePainter` 实施计划一致。
- [ ] 在 Design Issue 记录 Pin 结论和契约冻结引用，再允许前后端按契约并行实施。
