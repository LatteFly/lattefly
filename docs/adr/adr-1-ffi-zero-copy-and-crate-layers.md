# ADR-1: Rust Core + Flutter 极薄 UI 零拷贝通道与 ltf-* 五层 Crate 分层红线

- **状态**：Accepted
- **日期**：2026-12-14
- **关联 Issue / PR**：#23

## 一、背景与待解决的问题

LatteFly 定位为跨平台一体化运维工作台，核心优先级为 **安全第一 > 性能第二 > 美工第三**，并受限于 `docs/roadmap.md` 定义的五要素工程指标（资产数据安全性、跨平台兼容性、空转与运行资源占用、代码纯净度与低序列化开销、Google 美学）。

在技术栈选型与全仓骨架落地前，必须解决以下两类根本性架构风险：

1. **跨语言边界序列化卡顿与内存膨胀风险**：运维工作台同时包含百万级行数据库查询表格、千表级以上 ER/模型图、GB 级会话日志/导出文件阅读，以及高吞吐终端（VT100/xterm）与远程桌面（RDP/VNC）画面刷新。若桌面 UI 与底层引擎之间采用常规 JSON 或 Protobuf 进行整表、全图或高频帧的跨进程/跨 FFI 序列化传输，会直接造成主线程掉帧卡顿、GC 压力激增与常驻内存失控。
2. **多业务域演进中的 Crate 腐化与依赖失控风险**：全仓覆盖密码学 Vault、硬件密钥包装、多跳隧道链、SSH/串口/GUI、VFS、多分类数据库（含空间数据库与未来纯 Rust 自研驱动）、图形布局、大文本笔记、零知识同步及 AI 门禁等复杂模块。若缺乏严格的物理分层、单 Crate 内部边界与 `unsafe` / C 依赖管控，极易出现业务域横向互相引用、基础设施反向依赖上层、非受控 C/C++ `-sys` 库破坏商店沙箱（MAS / MSIX / Snap / Flatpak）兼容性及未来服务端（`LatteFly-Server`）与移动端/鸿蒙核心代码复用受阻的问题。

## 二、备选方案对比

围绕「跨平台桌面壳 + Rust 核心引擎」的组合方式，对比三种主流方案：

| 方案 | 优点 | 缺点 / 代价 |
| :--- | :--- | :--- |
| **纯 Rust GUI（如 GPUI / Slint / Iced）** | 全栈单一语言，无 FFI 跨边界开销，空转常驻内存理论上最低，二进制交付最紧凑。 | 桌面三端复杂控件生态（二维虚拟表格、多窗口、输入法/中文混排、无障碍、复杂表单与快捷键体系）仍不成熟；自定义皮肤绘制与商业级桌面细节打磨成本高，会拖慢功能域交付节奏；移动端/多端生态弱于 Flutter。 |
| **WebView 桌面壳（Tauri）** | 前端界面生态丰富、研发上手快，自带系统 WebView 沙箱隔离。 | 受制于系统 WebView（WebView2 / WebKitGTK / WKWebView）版本与渲染行为差异，三端视觉一致性与复杂键盘快捷键拦截较难彻底对齐；JS/Rust 跨 IPC 通道（通常依赖 JSON 或异步消息桥）在百万行表格高频滚动、千表图元自绘及高帧率远程桌面纹理上屏场景下存在明显数据拷贝与通信开销；多进程 WebView 内存占用叠加亦较高。 |
| **Rust Core + 极薄 Flutter UI Shell（选定）** | Rust 承担全部安全、协议、计算与内存缓冲，Flutter 提供 AMD64/ARM64 桌面三端一致的 Skia/Impeller 自绘管线、完善的中英文本排印与输入法支持、成熟的声明式主题与 `LeafRenderObjectWidget` 低层自绘扩展能力；支持通过二进制 FFI + 零/低拷贝切片与纹理通道绕开大对象序列化。 | **存在客观运行代价**：Flutter 引擎本身需要常驻运行时与渲染管线，空转常驻内存高于纯 Rust 原生 GUI，且安装包体积更大；同时要求严格约束 Dart 侧仅保留极薄展示逻辑，避免在 Dart 堆中重复持有业务数据。 |

> **实测待办声明**：Flutter 桌面壳在 Windows/Linux/macOS（AMD64/ARM64）上的真实空转常驻内存基线，以及零拷贝通道在百万行表格翻页与千表级图元传输下的端到端吞吐表现，**禁止在未实测前预设数值，统一交由 `#25` Spike 实测验证**。

## 三、最终决策

确定采用 **Rust Core + 极薄 Flutter UI Shell** 架构，并以不可逆红线固化零拷贝通道规范、五层 Crate 依赖金字塔、单 Crate 内部骨架与代码洁癖门禁。

### 1. 总体分工边界（Rust Core + 极薄 Flutter UI Shell）

- **Rust Core（100% 业务与状态机）**：承担全部安全加解密、硬件密钥包装、Vault 存储、多跳隧道链、网络/数据库/文件协议、VT 状态机、图布局与空间索引、大文本引擎、同步状态机及 AI 审批门禁。Rust 侧保持 **零 Flutter / Dart 运行时依赖**，确保可独立编译单测、兼容应用商店沙箱，并在未来直接供 `LatteFly-Server` 及鸿蒙/移动端复用。
- **Flutter UI Shell（极薄展示与采集层）**：仅负责界面布局（受 `LayoutMetrics` 冻结约束）、主题皮肤绘制（`ChromePainter`）、用户键鼠/输入法事件采集以及基于 `.arb` 的中英文渲染。严禁在 Dart 层实现任何协议解析、凭据加解密、连接状态机或全量结果集/大文件缓存。

### 2. 控制面 / 数据面分离与零/低拷贝通道

- **控制面（FRB v2 二进制通道）**：所有交互指令、表单配置、连接控制、轻量状态变更订阅与强类型错误码均通过 Flutter Rust Bridge v2（FRB v2）生成强类型二进制通道传输，不使用明文 JSON 胶水。
- **数据面（严禁大对象 JSON / Protobuf 跨 FFI）与缓冲区生命周期契约**：凡涉及海量数据或高频渲染的场景，一律保留数据源在 Rust 侧，仅通过以下专用通道向 Flutter 输送视口所需最小数据，并严格执行跨 FFI 所有权契约：
  1. **百万级行查询表格（`ltf-db-core`）**：Rust 侧采用列式紧凑缓冲或本地临时加密溢写，仅向 Dart 返回 `ResultSetHandle` 句柄与列元数据；Flutter 二维虚拟滚动组件按当前可视行列窗口分页拉取扁平二进制 `Uint8List` 切片，禁止整表序列化进入 Dart 堆。
  2. **千表级以上 ER / 模型图（`ltf-graph-layout`）**：R-Tree 空间索引、分组/锁定节点约束布局及正交避障路由全部在 Rust 后台完成；按当前视口矩形裁剪并结合 LOD（细节分级）过滤后，将图元指令编码为紧凑 `Float32List` 批量流发送给 Flutter `LeafRenderObjectWidget` 直接绘制。
  3. **高吞吐终端与远程桌面（`ltf-term-vt` / `ltf-remote-gui`）**：终端 VT100/xterm 状态机驻留 Rust 侧，仅按脏区域增量同步可见单元格网格（颜色字段使用主题色板索引而非重复文本/色值串）；RDP/VNC 在 Rust 侧解码帧缓冲后，通过共享像素缓冲 / GPU External Texture 零拷贝上屏。
  4. **GB 级笔记与超长日志（`ltf-text-engine`）**：Rust 侧以 `mmap` + Piece Table + 异步行偏移索引承载文本，仅按视口起止行号向 Flutter 推送可见行切片，保持恒定低内存。
  5. **跨 FFI 缓冲区所有权与回收铁律（防外部视图与派生视图悬垂 UAF）**：
     - **默认模型（单次线性拷贝移交所有权）**：切片数据面（`ResultSetHandle` 视口分页、`Float32List` 批量图元、终端可见网格、大文本行切片）**默认采用单次线性拷贝（`memcpy`）直接生成 Dart 托管 `Uint8List`/`Float32List` 移交所有权**。该模型仍免除结构化编解码反序列化开销，且内存生命周期完全交由 Dart GC 托管，彻底消除原视图及其派生 `sublistView` 的跨语言悬垂 UAF 风险；
     - **零拷贝租约模型（实验备选，须经 `#25` 验证通过后方可启用）**：严禁将“业务层可手动提前释放的 `release_slice`”与“`Finalizer` 自动回收”并存混用。若后续启用只读外部视图租约，**必须将 Rust `Arc<SliceBuffer>` 的唯一最终回收责任绑定到 Dart 原生外部缓冲区的 `NativeFinalizer`**（原视图及其全部派生 `sublistView` 共享同一外部缓冲区引用计数，直至 Dart GC 确认全部视图不可达后才唯一触发递减释放）；外层查询取消、关窗或 LRU 淘汰仅允许以原子幂等标记注销查询句柄，**绝不允许提前释放尚有 Dart 视图可达的原生缓冲区**；
     - **纹理数据面**：External Texture 采用双缓冲/三缓冲帧交换，必须在收到 Flutter `TextureRegistry` 注销完成回调且无渲染线程持有后，方可释放底层像素缓冲。

### 3. 全仓 `ltf-*` 五层单向依赖金字塔

全仓 Rust Crate 统一使用短前缀 `ltf-`，物理目录位于 `crates/` 下，目录名不带数字序号，严格遵循 **自上而下单向依赖下层** 原则（严禁下层逆向依赖上层；L2 基础设施层内部允许严格单向无环（DAG）复用，如 `ltf-tunnel` → `ltf-vault` → `ltf-keyring`；严禁 L3 同层业务域之间横向耦合；跨业务域联动统一上收至 L4 `ltf-runtime` 编排）：

```text
crates/
├── foundation/                   # L0 基础底座：零业务、零 UI、纯 Rust
│   ├── ltf-types                 # 强类型 ID、错误基类、通用 Result、单位与时间原语
│   ├── ltf-platform              # 平台与商店沙箱能力抽象（Direct vs MAS/MSIX/Snap/Flatpak）
│   ├── ltf-telemetry             # 脱敏日志、诊断追踪、空转与运行资源自监控
│   └── ltf-mem                   # zeroize 敏感内存容器、mmap 分块缓冲、零拷贝切片原语
│
├── protocol/                     # L1 共享契约：未来 LatteFly-Server 直接复用层
│   ├── ltf-crypto                # 3 层零知识加密原语
│   ├── ltf-schema                # 资产、凭据、隧道链、笔记、同步块、审计事件稳定 Schema
│   └── ltf-sync-proto            # 增量同步协议、版本向量、冲突描述与密文块校验
│
├── infra/                        # L2 核心安全与网络基建
│   ├── ltf-keyring               # 硬件密钥包装（TPM/CNG、SE/Keychain、SecretService）
│   ├── ltf-vault                 # 本地加密 Vault 与独立凭据中心（严禁读取 ~/.ssh）
│   ├── ltf-asset                 # 统一资产目录树与目录级属性继承/局部覆盖引擎
│   ├── ltf-tunnel                # 独立隧道中心（多跳链、节点级主备、虚拟通道/端口映射）
│   └── ltf-audit                 # 全域操作审计事件总线与 DLP 隐私脱敏管道
│
├── domains/                      # L3 平行业务域：域内可按需分层，域间严禁横向耦合
│   ├── remote/                   # [域 A: 远程管理]
│   │   ├── ltf-term-vt           # 纯 Rust VT100/xterm 状态机与可见网格差分
│   │   ├── ltf-remote-ssh        # 纯 Rust SSH 会话与多重跳板
│   │   ├── ltf-remote-serial     # 串口协议与沙箱权限适配
│   │   └── ltf-remote-gui        # 纯 Rust RDP / VNC 与共享像素帧缓冲
│   ├── vfs/                      # [域 B: 远程文件管理]
│   │   ├── ltf-vfs-core          # 统一 VFS Trait、双面板传输队列、断点续传、限速、对比
│   │   ├── ltf-vfs-sftp          # SFTP 适配
│   │   ├── ltf-vfs-cloud         # WebDAV / S3 / Google Drive / Dropbox / 123pan
│   │   └── ltf-vfs-netfs         # SMB/CIFS（及 Spike 评估后的可选扩展）
│   ├── db/                       # [域 C: 多分类数据库与纯 Rust 驱动]
│   │   ├── ltf-db-core           # 分类模型、Capability Trait、连接池、列式 Handle 缓冲
│   │   ├── ltf-db-sql            # SQL 解析与方言包框架、DDL/元数据统一抽象
│   │   ├── ltf-db-spatial        # 空间数据库核心（WKB/WKT/GeoJSON、SRID/CRS、空间索引）
│   │   ├── ltf-db-drv-rdbms      # 纯 Rust 关系型驱动簇
│   │   ├── ltf-db-drv-nosql      # 纯 Rust KV / 文档 / 时序 / OLAP 驱动簇
│   │   ├── ltf-db-drv-spatial    # 纯 Rust 空间驱动簇
│   │   └── ltf-db-drv-native     # 长周期纯 Rust 自研重型协议驱动簇
│   ├── modeling/                 # [域 D: 模型图与图形布局引擎]
│   │   ├── ltf-graph-core        # 统一模型图 IR（分组/锁定约束）
│   │   └── ltf-graph-layout      # R-Tree 索引、多算法布局、正交避障路由、LOD 视口切片
│   ├── notes/                    # [域 E: 笔记与巨量文本]
│   │   ├── ltf-text-engine       # 超大文本引擎（mmap + Piece Table + 异步行索引）
│   │   └── ltf-notes             # Notion 风格 Block 笔记与审计自动归档摘要
│   ├── sync/                     # [域 F: 零知识多端同步]
│   │   ├── ltf-sync-engine       # 增量同步状态机、冲突检测与三方合并
│   │   └── ltf-sync-transport    # WebDAV / FTPS / S3 / 局域网 mDNS 直连 / Server 适配
│   └── ai/                       # [域 G: 强门禁 AI 运维]
│       ├── ltf-ai-gate           # 强制门禁（凭据零暴露、L0/L1/L2 审批、DLP 脱敏）
│       └── ltf-ai-agent          # 云端与本地 LLM 适配、笔记记忆闭环
│
└── app/                          # L4 应用组装与零拷贝桥接
    ├── ltf-runtime               # 应用生命周期、跨领域编排、后台空闲资源回收
    ├── ltf-theme-spec            # LayoutMetrics 冻结契约与终端色板映射规范
    └── ltf-ffi                   # FRB v2 控制面与零拷贝 Handle / External Texture 导出
```

### 4. 单 Crate 内部标准骨架

1. **入口文件约束**：
   - 所有库 Crate（L0–L4）及 `ltf-ffi` **只保留 `src/lib.rs`，严禁创建 `src/main.rs`**；
   - `ltf-ffi` 的 `Cargo.toml` 声明 `crate-type = ["cdylib", "staticlib", "rlib"]`，同时满足桌面三端动态/静态链接与 Rust 侧集成测试；
   - 仅当未来引入独立命令行工具（如 `ltf-cli`）时，允许采用 **Thin `src/main.rs` + `src/lib.rs`** 模式，`src/main.rs` 仅承载最小命令行参数解析与启动胶水，业务实现仍保留在 `src/lib.rs`。
2. **现代模块组织**：统一使用 Rust 2021/2024 的 `<module>.rs` + `<module>/` 目录形式，**全仓禁用 `mod.rs`**。
3. **标准目录结构**：每个 `ltf-*` Crate 统一按以下骨架组织（按职责按需裁剪空目录，但不得自造并行命名）：
   ```text
   ltf-<module>/
   ├── Cargo.toml     # 继承 workspace lints
   ├── README.md      # 职责边界、所属层级、公开 API 概览与非目标说明
   ├── src/
   │   ├── lib.rs     # 唯一对外门面，严格收口 pub 导出
   │   ├── error.rs   # 域内强类型错误（thiserror）与错误码映射
   │   ├── model/     # 纯数据结构与值对象（无 IO、无副作用）
   │   ├── ports/     # Trait 契约接口（驱动/存储/传输依赖倒置）
   │   ├── engine/    # 核心算法与状态机（纯内存可高频单测）
   │   ├── adapters/  # 具体协议/驱动/系统适配实现
   │   └── internal/  # pub(crate) 内部辅助工具
   ├── tests/         # 面向公开 API 的集成测试
   ├── benches/       # 性能基准测试
   └── examples/      # 手工验证最小示例
   ```

### 5. 代码洁癖、安全与依赖门禁红线

- **`unsafe` 严格受控（覆盖全成员与全编译目标）**：`[workspace.lints.rust]` 统一配置 `unsafe_code = "deny"`（直接覆盖库 `lib`、集成测试 `tests/`、示例 `examples/`、基准 `benches/` 与构建脚本 `build.rs` 全部独立编译目标）。CI 静态门禁必须同时执行两项校验：
  1. **Workspace Lint 强制继承校验**：验证 Workspace 内**每一个成员 Crate 的 `Cargo.toml`** 均显式配置 `[lints] workspace = true`，且未在成员级 `[lints.rust]` 中覆盖或降级 `unsafe_code` 级别；
  2. **全仓降级拦截校验**：扫描除以下 3 个白名单 Crate 受控模块（须附完整 `// SAFETY:` 注释论证内存与生命周期不变式）之外的全仓全部源码与独立编译目标（`src/`、`tests/`、`examples/`、`benches/`、`build.rs`），**拦截一切降低 `unsafe_code` 等级的属性或写法**（含 `allow(unsafe_code)`、`warn(unsafe_code)`、`expect(unsafe_code)` 等）；非白名单 Crate 的 `src/lib.rs` 顶部亦可叠加显式 `#![forbid(unsafe_code)]`：
  - `ltf-mem`（`mmap` 映射与零拷贝切片原语——L3 `ltf-text-engine` 严禁自带 `unsafe`，须完全通过 `ltf-mem` 封装消费，且 `ltf-mem` 须在 `// SAFETY:` 中明确应对外部文件截断/并发改写触发 `SIGBUS` 的防护策略，如只读快照校验、句柄锁或异常边界隔离）；
  - `ltf-keyring`（平台原生安全硬件 / Keyring 系统 API 绑定）；
  - `ltf-ffi`（FFI 句柄生命周期与共享纹理/缓冲区边界）。
- **Pure Rust 优先与 CI 自动化门禁**：
  - CI 必须接入 `cargo-deny`，对许可证、安全公告及已枚举黑名单依赖进行阻断式检查；
  - 鉴于 `cargo-deny` 无法通配拦截未枚举的隐式原生绑定，CI 必须额外运行基于 `cargo metadata` 的门禁脚本：阻断未在白名单内的 `links != null`、`*-sys`、`cc` 与 `bindgen` 构建依赖（防止破坏跨平台交叉编译与商店沙箱审核），并交叉对齐 `ADR-3` 校验无 SHA-1 Submodule（协议包跨仓发布遵循 `ADR-3` 版本化包机制）；
  - CI 必须运行 Workspace 分层依赖校验门禁（基于 `cargo metadata`），允许 L2 层内严格 DAG 复用，一旦出现逆向跨层依赖或 L3 域间横向依赖立即拦截失败。

## 四、影响与后续动作

### 对项目结构与演进的影响

- **正面收益**：物理目录与依赖门禁在 `M1` 期直接固化，避免后续 10+ 业务域并行推进时发生架构退化；L0–L1 纯 Rust 契约可直接被未来 `LatteFly-Server` 仓库复用，亦为 1.0 后鸿蒙/移动端适配保留核心复用的基础；控制面/数据面分离与生命周期契约消除了大数据量跨 FFI 序列化瓶颈与悬垂内存风险。
- **工程代价与约束**：研发需额外维护 FRB v2 控制面与 `Handle`/切片/纹理数据面两套交互模式，且所有新增 Crate 与第三方依赖均须通过分层校验与 `cargo-deny` 审核，前期脚手架和接口抽象工作量高于单 Crate 扁平开发。

### 后续落实 Issue

- **`#24`（Workspace 骨架、Flutter 壳与 CI 门禁落地）**：按照本 ADR 搭建 `crates/` 五层目录与全套 `ltf-*` Crate 占位骨架、单 Crate 标准目录、Workspace `unsafe_code = "deny"` lints、全成员 `[lints] workspace = true` 继承检查与全编译目标 `unsafe_code` 降级（`allow`/`warn`/`expect`）拦截、`cargo-deny` 与 `cargo metadata` 原生绑定/分层依赖/SHA-1 Submodule 门禁脚本以及极薄 Flutter 桌面壳骨架。
- **`#25`（空转内存与零拷贝通道性能 Spike 实测）**：在桌面三端真实运行环境中实测 Flutter 空转常驻内存基线、FRB v2 控制面调用延迟、默认单次线性拷贝移交与备选 `Arc<SliceBuffer>` + `NativeFinalizer` 租约两种模型的 `ResultSetHandle` 视口分页切片与 `Float32List` 图元渲染开销；租约模式启用前须在 `#25` 专项验证**只读访问限制、派生视图（`sublistView`）跨释放存活期、重复释放幂等性以及真实内存拷贝次数**（确保不同传输模型指标可比）。
