# LatteFly 产品蓝图、Crate 骨架与里程碑总纲（Roadmap）

> 本文档是 LatteFly 项目的长期产品与工程蓝图（Single Source of Truth），与 `docs/adr/` 共同构成项目级持久化记忆。
> 任何新增需求拆解、里程碑立项或模块设计前，维护者与 AI 协作者都必须先核对本蓝图及已定案的 `Accepted` ADR，不得擅自偏离既定边界。

---

## 一、产品定位、优先级与五要素指标

- **产品名称**：**LatteFly**
- **产品定位**：面向运维工程师与技术管理人员的跨平台一体化运维工作台。
- **核心优先级**：**安全第一 > 性能第二 > 美工第三**。

### 五要素落地基线

| 要素 | 目标与核心风险 | 架构级硬约束 |
| :--- | :--- | :--- |
| **1. 资产数据安全性（第一）** | 防止明文落盘、内存泄露、AI 越权或同步端窥探 | Rust 全权掌控 Vault 与加密；零知识端到端加密（E2EE）；敏感内存自动清零（`zeroize`）；AI 门禁凭据零暴露；严格不读取本地 `~/.ssh` |
| **2. 跨平台兼容性** | 应对多操作系统、多架构及商店沙箱（MAS / MSIX / Snap / Flatpak）限制 | 核心协议栈坚持 **Pure Rust** 优先（零外部二进制与隐式 C 动态库依赖）；通过 `ltf-platform` 区分直装版与商店沙箱版能力 |
| **3. 空转与运行资源占用** | 避免常驻后台高内存、心跳忙轮询与大对象整表常驻 | Rust Tokio 纯事件驱动（零忙轮询）；非活跃连接与缓冲按 LRU 回收；海量结果集与大文件仅按视口按需流式加载 |
| **4. 代码纯净度与低序列化开销** | Rust 主力，其余仅限 UI；避免 Dart↔Rust 高频 JSON/Protobuf 序列化卡顿 | **Rust Core + 极薄 Flutter UI Shell**；控制面走二进制 FFI（FRB v2），数据面走 Handle 视口分页切片、扁平 `Uint8List`/`Float32List` 或 GPU External Texture 零拷贝 |
| **5. Google 美学（第三）** | 防止复古或个性化主题破坏功能排版、中英混排或终端可读性 | **`LayoutMetrics` 与视觉皮肤严格解耦（换肤不换布局）**；UI / 代码 / 表格三类字体独立配置；终端配色与主界面色板同步 |

### 极端性能场景专项方案

1. **巨量检索结果表格渲染（百万级行）**：Rust 侧采用列式紧凑缓冲或临时本地溢写，仅返回 `ResultSetHandle` 与元数据；Flutter 侧采用二维虚拟滚动，仅按当前视口窗口拉取紧凑二进制切片，禁止整表序列化进 Dart 堆。
2. **巨量数据对象 ER/模型图渲染（千表级以上）**：R-Tree 空间索引、分组与锁定节点布局约束、正交避障路由全部在 Rust 后台计算；仅将视口相交图元以 `Float32List` 发给 Flutter `LeafRenderObjectWidget` 自绘，并配合 LOD（细节分级）缩放裁剪。
3. **巨量笔记与超长会话日志读写（参考 EmEditor）**：常规知识笔记（Notion 风格 Block）与超长文本采用双模引擎——Block 笔记以开放 Markdown + 扩展块持久化；GB 级日志/导出 SQL 采用 Rust `mmap` + Piece Table + 异步行偏移索引，实现秒开与恒定低内存。
4. **高吞吐终端与远程桌面**：终端 VT100/xterm 状态机驻留 Rust 侧，仅增量同步可见单元格网格（含主题色板索引）；RDP/VNC 在 Rust 侧解码后通过共享像素/GPU External Texture 零拷贝上屏。

---

## 二、平台分发矩阵、商店沙箱与鸿蒙/移动端策略

### 1. 桌面主线分发矩阵（分系统与架构版本基线）

| 操作系统 | 支持架构与版本基线 | 直装分发产物 | 应用商店合规产物 |
| :--- | :--- | :--- | :--- |
| **Windows** | AMD64 + ARM64（Windows 11 最新稳定版） | 原生安装包（MSI / NSIS） | Microsoft Store（MSIX） |
| **Linux** | AMD64 + ARM64（主流最新 LTS 发行版，CI 基线 Ubuntu 24.04） | Tarball / AppImage / DEB / RPM | Snapcraft（snapd）+ Flathub（Flatpak） |
| **macOS** | **ARM64**：支持最新 macOS 27+（向下兼容 26）<br/>**AMD64**：兼容支持截至 Intel 最终版 macOS 26（Tahoe） | Notarized DMG | Mac App Store（MAS） |

### 2. 商店沙箱应对策略

- Mac App Store 强制 App Sandbox（禁止直读 `~/.ssh`、禁止随意外调系统二进制、串口受限）；Flatpak / Snap 受 XDG Desktop Portal 与接口声明限制；MSIX 存在文件与注册表虚拟化。
- **架构要求**：在 `ltf-platform` 中抽象 `PlatformCapability` 区分直装版与商店版能力；文件访问统一适配系统 File Picker / Security-Scoped Bookmarks / XDG Portal；核心网络、SSH、数据库、加密协议坚持纯 Rust 内置实现，不依赖外调系统命令。

### 3. 鸿蒙版本与移动端（iOS / Android）演进策略

- **鸿蒙（HarmonyOS NEXT / OpenHarmony）影响评估**：
  - Rust Core 层可交叉编译至 `aarch64-unknown-linux-ohos`，只要保持 **Pure Rust 优先、零桌面专属 C 库强耦合**，核心引擎可高比例复用；
  - UI 层因 Flutter 官方尚未原生支持鸿蒙，若强行跟进社区魔改分支会拖累桌面主线升级，且串口、Keyring、多窗口与文件选择器均需额外 ArkTS / N-API 适配。
- **统一节奏**：`M1`–`M36` 聚焦桌面三端打透，同时在 `ltf-crypto`、`ltf-sync-proto`、`ltf-platform` 中为 iOS/Android 与鸿蒙预留接口红线；桌面 1.0 稳定后另开独立 `Spike` 评估鸿蒙路线（社区 Flutter 鸿蒙分支 vs 原生 ArkUI 薄壳直调 Rust `.so`）并启动移动端专项适配。

---

## 三、领域划分与全仓 `ltf-*` Crate 骨架

全仓所有 Rust Crate（含应用组装与未来 CLI 入口）**统一使用短前缀 `ltf-`**；目录组织采用 **5 层单向依赖金字塔**（目录名不带数字序号，仅允许上层依赖下层，严禁跨层逆向依赖，同层业务域之间禁止横向耦合）。

### 1. Workspace 物理目录骨架

```text
crates/
├── foundation/                   # 【L0 基础底座：零业务、零 UI、纯 Rust】
│   ├── ltf-types/                # 强类型 ID、错误基类、通用 Result、单位与时间原语
│   ├── ltf-platform/             # 平台与沙箱能力抽象（Direct vs MAS/MSIX/Snap/Flatpak、Portal/Bookmarks）
│   ├── ltf-telemetry/            # 脱敏日志、诊断追踪、空转与运行资源自监控
│   └── ltf-mem/                  # zeroize 敏感内存容器、mmap 分块缓冲、零拷贝切片原语
│
├── protocol/                     # 【L1 共享契约：未来 LatteFly-Server 直接复用层】
│   ├── ltf-crypto/               # 3 层零知识加密原语（Argon2id/XChaCha20-Poly1305/AES-GCM/Ed25519）
│   ├── ltf-schema/               # 资产、凭据、隧道链、笔记、同步块、审计事件稳定 Schema
│   └── ltf-sync-proto/           # 增量同步协议、版本向量、冲突描述与密文块校验
│
├── infra/                        # 【L2 核心安全与网络基建】
│   ├── ltf-keyring/              # 硬件密钥包装（Win TPM/CNG、macOS/iOS SE/Keychain、Linux TPM/SecretService）
│   ├── ltf-vault/                # 本地加密 Vault、独立凭据中心（严禁读 ~/.ssh）、内置加密 Known Hosts
│   ├── ltf-asset/                # 统一资产目录树 + 目录级属性（凭据/隧道链）继承与局部覆盖引擎
│   ├── ltf-tunnel/               # 独立隧道中心：多跳隧道链、节点级主备（Failover）、虚拟通道/端口映射
│   └── ltf-audit/                # 全域操作审计事件总线 + DLP 隐私脱敏管道
│
├── domains/                      # 【L3 平行业务域：独立编译单测，禁止域间横向耦合】
│   ├── remote/                   # [域 A: 远程管理]
│   │   ├── ltf-term-vt/          # 纯 Rust VT100/xterm 状态机与网格差分（绑定主题色板索引）
│   │   ├── ltf-remote-ssh/       # 纯 Rust SSH 会话与多重跳板（基于 ltf-tunnel）
│   │   ├── ltf-remote-serial/    # 串口协议与沙箱权限适配
│   │   └── ltf-remote-gui/       # 纯 Rust RDP / VNC 与共享像素帧缓冲
│   ├── vfs/                      # [域 B: 远程文件管理]
│   │   ├── ltf-vfs-core/         # 统一 VFS Trait、双面板传输队列、断点续传、限速、目录对比
│   │   ├── ltf-vfs-sftp/         # SFTP（复用隧道链与凭据库）
│   │   ├── ltf-vfs-cloud/        # WebDAV / S3 / Google Drive / Dropbox / 123pan
│   │   └── ltf-vfs-netfs/        # SMB/CIFS（+ 前置 Spike 评估后的可选 NFS/AFS）
│   ├── db/                       # [域 C: 多分类数据库与纯 Rust 主打自研驱动]
│   │   ├── ltf-db-core/          # 分类模型、Capability Trait、隧道连接池、列式结果集 Handle 缓冲
│   │   ├── ltf-db-sql/           # SQL 解析与方言包框架（Dialect Pack）、DDL/元数据统一抽象
│   │   ├── ltf-db-spatial/       # 空间数据库核心：WKB/WKT/GeoJSON 几何、SRID/CRS、空间索引与图层模型
│   │   ├── ltf-db-drv-rdbms/     # 纯 Rust 关系型驱动簇（PG/MySQL/SQLite/MSSQL + 国产兼容方言）
│   │   ├── ltf-db-drv-nosql/     # 纯 Rust KV/文档/时序/OLAP 驱动簇（Redis/Mongo/TDengine/ClickHouse 等）
│   │   ├── ltf-db-drv-spatial/   # 纯 Rust 空间驱动簇（PostGIS/GeoPackage/FileGDB/ArcSDE 元数据层）
│   │   └── ltf-db-drv-native/    # 长周期纯 Rust 自研重型协议驱动簇（Oracle TNS / 达梦原生协议等）
│   ├── modeling/                 # [域 D: 模型图与图形布局引擎]
│   │   ├── ltf-graph-core/       # 统一模型图 IR（ER / 文档结构 / 空间要素模型 + 分组/锁定约束）
│   │   └── ltf-graph-layout/     # R-Tree 空间索引、多算法布局（含锁定节点）、正交避障路由、LOD 视口切片
│   ├── notes/                    # [域 E: 笔记与巨量文本]
│   │   ├── ltf-text-engine/      # EmEditor 级超大文本引擎（mmap + Piece Table + 异步行索引）
│   │   └── ltf-notes/            # Notion 风格 Block 笔记（Markdown+Block）+ 审计自动归档与总结
│   ├── sync/                     # [域 F: 零知识多端同步]
│   │   ├── ltf-sync-engine/      # 增量同步状态机、冲突检测与三方合并
│   │   └── ltf-sync-transport/   # WebDAV / FTPS / S3 / 局域网 mDNS+加密直连 / 未来 Server 适配
│   └── ai/                       # [域 G: 强门禁 AI 运维]
│       ├── ltf-ai-gate/          # 强制门禁（凭据零暴露、L0/L1/L2 审批、DLP 脱敏）
│       └── ltf-ai-agent/         # 云端+本地 LLM 适配、会话存笔记/勾选笔记载记忆
│
└── app/                          # 【L4 应用组装与零拷贝桥接】
    ├── ltf-runtime/              # 应用生命周期、跨领域编排、后台空闲资源回收
    ├── ltf-theme-spec/           # LayoutMetrics 冻结契约与终端色板映射规范
    └── ltf-ffi/                  # FRB v2 控制面 + 零拷贝 Handle 切片 / External Texture 导出
```

顶层其余目录规划：
- `assets/themes/*.toml`：声明式纯数据主题包（所有内置及未来自定义皮肤的色板、字体配置与对比度元数据）。
- `ui/`：极薄 Flutter 桌面 UI 壳，严格分层为 `l10n/`（中英 `.arb`）、`lib/theme/{layout_metrics.dart, ltf_theme_extension.dart, chrome/}`、`lib/design_system/`、`lib/widgets/`、`lib/features/` 与 `test/golden/`（零布局偏移回归测试）。
- `docs/`：蓝图（`roadmap.md`）、架构决策（`adr/`）、交互与视觉设计定稿（`design/{design-system.md, themes/, features/}`）、技术调研结论（`spikes/`）与治理规范（`governance/`）。
- `staging/`：本地未入库草稿、Google Stitch 导出过程大图与 L1 POC（仅 `staging/README.md` 入库）。

### 2. 单个 Crate 内部组织与 `lib.rs` / `main.rs` 规范

1. **入口文件规范（遵循 Rust 行业主流工程约定）**：
   - **所有库 Crate 与 `ltf-ffi` 只保留 `src/lib.rs`，严禁创建 `src/main.rs`**；`ltf-ffi` 通过 `Cargo.toml` 声明 `crate-type = ["cdylib", "staticlib", "rlib"]` 供 Flutter 链接；
   - **独立可执行入口 Crate**（仅当未来引入如 `ltf-cli` 等命令行工具时）：采用 **Thin `src/main.rs` + `src/lib.rs`** 模式，`src/main.rs` 仅放最小参数解析与启动胶水，业务仍保留在 `src/lib.rs` 以便集成测试；
   - 手工验证示例放在 `examples/*.rs`，面向公开 API 的集成测试放在 `tests/*.rs`，性能基准测试放在 `benches/*.rs`。
2. **标准内部目录骨架**：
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
   │   └── internal/  # pub(crate) 内部工具
   ├── tests/
   └── benches/
   ```
   子模块文件组织统一采用 Rust 2021/2024 现代规范 **`<module>.rs` + `<module>/` 目录**（禁用老旧 `mod.rs`）。
3. **代码洁癖硬约束**：
   - Workspace 统一配置 `unsafe_code = "deny"`（覆盖 lib、`tests/`、`examples/`、`benches/` 与 `build.rs` 全编译目标），CI 强制检查每个成员 `Cargo.toml` 继承 `[lints] workspace = true` 且未覆盖降级，并禁止除 `ltf-mem`、`ltf-keyring`、`ltf-ffi` 三个白名单 Crate 受控模块（须附完整 `// SAFETY:` 说明）之外的任意文件降低 `unsafe_code` 等级（`allow`/`warn`/`expect` 等）；非白名单 Crate 的 `src/lib.rs` 可叠加显式 `#![forbid(unsafe_code)]`；
   - CI 接入 `cargo-deny` 与 `cargo metadata` 门禁，严禁隐式引入未审批的 C/C++ `-sys`/`links`/`cc` 原生依赖与跨层/跨域逆向依赖。

---

## 四、核心功能域已定稿决策清单

### 1. 零知识密钥体系与独立凭据管理中心（`ltf-crypto` / `ltf-keyring` / `ltf-vault`）

- **3 层密钥架构（跨端统一主密钥 + 硬件自动包裹，无需在 Windows/iOS 各自手动设业务 KEY）**：
  1. **跨端统一层（Vault Master Key, VMK）**：用户仅维护一套主密码（+ 离线 Recovery Key），经 **Argon2id** 派生 KEK 解包 VMK；每条资产、凭据、笔记和同步块采用独立随机 DEK 做信封加密（**XChaCha20-Poly1305** 或 **AES-256-GCM**，AAD 绑定对象 ID 与版本号防篡改）。
  2. **本机硬件包裹层（Device Key Wrapping）**：严格区分 **Tier-A（硬件级强制用户验证）**（Win TPM 2.0/CNG + Windows Hello、macOS/iOS Secure Enclave + Keychain 访问控制、Linux TPM 2.0）与 **Tier-B（纯软件系统凭据库回退）**（Credential Manager、无 TPM 的 Secret Service）。无可用 Tier-A 硬件安全模块时，**默认拒绝免密持久化 VMK**（须用户阅读风险警告并显式勾选才可缓存）；严禁静默降级。
  3. **设备身份层（Device Identity Keypair）**：每台设备首次初始化生成独立 Ed25519 密钥对，用于局域网同步配对认证及未来服务端设备审计与单设备吊销；如需剥夺已吊销设备对后续数据的解密能力，须同步触发 VMK 密钥换代（Key Rotation）。
- **独立凭据管理中心（严禁读取本地 `~/.ssh`）**：
  - **绝对禁止读取或写入**宿主机的 `~/.ssh/config`、`~/.ssh/id_*` 或 `~/.ssh/known_hosts`（无配置例外），严禁静默连接外部 `SSH_AUTH_SOCK`；
  - 仅支持显式手动导入：私钥通过原生 File Picker 或「从系统剪贴板导入」由 Rust 直接读入 `zeroize` 容器加密入库（**100% 不经过 Dart 堆**）；
  - 主机指纹库（Known Hosts）内置于加密 Vault 并随多端同步，首次建连禁止静默信任（TOFU 须人工确认），指纹变更强制硬阻断告警；
  - 凭据作为一等公民独立管理（SSH 密钥、密码、TOTP、SSH 证书、DB TLS 证书、云/网盘 Token、AI Key），支持资产复用与集中轮换。

### 2. 独立隧道管理中心与资产目录树（`ltf-tunnel` / `ltf-asset`）

- **独立隧道中心**：支持 Local Forward (`-L`)、Remote Forward (`-R`)、Dynamic SOCKS5 (`-D`)；默认通过**进程内虚拟通道**供内部 SSH/DB/VFS/GUI 消费（无本地端口暴露与冲突），按需开启本机端口映射给第三方工具。
- **多跳隧道链与节点级主备（Node-level Failover）**：
  - 支持有序多跳隧道链（`Hop 1 → Hop 2 → ... → Hop N`），任意一跳可配置为单节点或「主节点 + 1..N 备节点」高可用组；
  - 支持延迟探测、SSH Keepalive 健康检查与一键手动切主/切备；**自动回切（Auto-Failback）默认关闭**（可按需开启带防抖阈值），避免主节点抖动打断正在运行的变更；
  - **存量连接边界**：节点切备后新建连接无缝走健康备节点；对已中断的存量 TCP 流，终端/只读浏览提供明确提示与手动重连，数据库写事务与文件写入绝不盲目自动重放。
- **统一资产目录树**：目录可绑定默认凭据与隧道链，子目录与子资产自动继承并允许局部覆盖。

### 3. 远程管理协议与远程文件管理（`ltf-remote-*` / `ltf-vfs-*`）

- **远程管理**：
  - **`M4`–`M6` 交付**：M4 纯 Rust SSH 会话和高速终端（`ltf-term-vt`）、M5 多重跳板、M6 串口（`ltf-remote-serial`）；
  - **`M29`–`M30` 交付**：纯 Rust RDP / VNC（`ltf-remote-gui`，GPU/共享像素 External Texture 零拷贝上屏）。
- **远程文件管理（左右双面板）**：
  - **分批交付**：M6 Local、SFTP（复用隧道链与凭据库）、M24 WebDAV、S3、M25 SMB/CIFS、主流网盘（Google Drive、Dropbox、123pan），支持传输队列、断点续传、限速与目录差异对比；
  - **NFS / AFS 处理**：因生态与沙箱复杂度，作为 `M25` 前置 `Spike` 评估可行性与接入边界，不阻塞 `M25` 主线交付。

### 4. 多分类数据库、空间数据库（GIS）与纯 Rust 主打自研策略（`ltf-db-*`）

- **技术分类原则（不单设“国产”分类，国产数据库按技术属性归入对应类别）**：
  - **关系型（RDBMS）**：PostgreSQL、MySQL/MariaDB、SQLite、SQL Server、Oracle；国产达梦 DM、人大金仓 KingbaseES、openGauss、OceanBase、TiDB、PolarDB；
  - **键值型（KV）**：Redis、Valkey、Memcached、etcd；
  - **文档型（Document）**：MongoDB、CouchDB；
  - **时序型（Time-Series）**：InfluxDB、TimescaleDB、TDengine；
  - **列式/分析型（OLAP / Wide-Column）**：ClickHouse、Apache Doris、StarRocks、Cassandra；
  - **空间数据库（Spatial / GIS）**：PostGIS、GeoPackage (`.gpkg`)、FileGDB (`.gdb`)、Enterprise Geodatabase（ArcSDE 元数据层）。
- **Capability Trait 与纯 Rust 主打自研策略**：
  - 通过 Trait 严格区分**通用能力**（连接/隧道复用/对象树/查询执行/导入导出/审计）与**分类专属能力**（关系型 DDL/外键/ER 图/事务；KV TTL/大 Key/PubSub；文档聚合管道；时序降采样；空间 SRID/CRS、空间索引、几何合法性检查与轻量二维矢量预览）；
  - **坚持纯 Rust 代码洁癖（可拉长周期自研，主线不依赖闭源 C 动态库）**：
    - **100% 纯 Rust 主打自研（绝不静态链接 `libsqlite3` 等 C 库，可拉长周期）**：
      - 数据库主线（`M7`–`M9`、`M12`–`M17`）：PG/MySQL/MSSQL/Redis/MongoDB/ClickHouse/TDengine 等纯 Rust 异步线协议主力 + 国产 PG/MySQL 兼容系独立方言包；SQLite 为 **100% 纯 Rust 本地嵌入式进程内引擎**（`spawn_blocking` + `ltf-platform` 沙箱授权），随纯 Rust 引擎成熟度渐进完善；
      - 空间数据库（`M18`–`M20`）：交付 PostGIS、纯 Rust 自研 GeoPackage（复用纯 Rust SQLite）、纯 Rust 自研 FileGDB（只读引擎一期）、现代 Enterprise Geodatabase（**`M20` 限定直连 PG / SQL Server 解析 `sde_*`/`gdb_items` 元数据与空间几何**；Oracle 与达梦空间扩展随 `M33` 验收；已废弃的旧版 5151 专有闭源服务协议不卡死主线）；
      - 重型闭源协议纯 Rust 自研（Oracle TNS、达梦 DM 原生线协议、Oracle/达梦空间直连与 FileGDB 写入）单独划入长周期里程碑 **`M33`–`M34`** 分阶段攻克。

### 5. 模型图引擎、笔记大文本、强门禁 AI 与零知识同步

- **模型图引擎（`ltf-graph-core` / `ltf-graph-layout`）**：覆盖关系型 ER 图、文档结构图、空间要素关系模型图；支持分组管理与**部分节点锁定后再参与自动排列**；提供多种自动排列算法（分层 Sugiyama / 力导向 / 正交网格 / 放射）与正交自动避障路由；R-Tree 裁剪 + LOD 分级渲染。
- **笔记与大文本（`ltf-text-engine` / `ltf-notes` / `ltf-audit`）**：Notion 风格块笔记（底层开放 Markdown + Block）+ EmEditor 级 `mmap`/Piece Table 大文本引擎；关联资产自动记录脱敏操作审计日志并生成摘要。
- **强门禁 AI 运维（`ltf-ai-gate` / `ltf-ai-agent`）**：Rust 侧强制门禁（凭据绝对零暴露、L0 只读 / L1 变更 / L2 高危三级风险人工审批、DLP 脱敏网关、支持云端与本地内网 LLM）；支持会话一键存入笔记、从勾选笔记加载运维记忆。
- **零知识同步与 `LatteFly-Server` 分仓策略**：
  - 客户端同步后端支持 WebDAV、FTPS（明文 FTP 默认禁用且须显式安全确认）、S3、局域网 mDNS 加密直连；
  - 桌面 1.0 稳定后**独立新建 `LatteFly/lattefly-server` 仓库**（直接复用本仓 `crates/protocol/` 下的 SHA-256 协议 crate）；服务端单仓通过模块开关支持「仅资产同步」与「资产 + 自研加密运维隧道」两种形态，以及 Team 版与 MSP 多租户版。

### 6. 主题体系与 UI/主题目录落位（`ltf-theme-spec` + `assets/themes/` + `ui/lib/theme/`）

- **换肤不换布局**：`LayoutMetrics` 冻结所有面板尺寸、间距、栅格与热区；所有主题只替换绘制皮肤（边框风格、圆角、阴影、控件装饰、色板与字体）。
- **三类字体独立控制**：UI 字体、代码字体、表格字体各自独立配置，互不干扰。
- **终端与主界面配色同步**：终端背景/前景/光标/选区严格跟随主主题；Shell ANSI 颜色默认使用**「主题调和色板」**（将 ANSI 16 色映射为当前主题的和谐高对比度色），同时提供**「严格纯色模式」**开关彻底关闭 ANSI 彩色渲染。
- **主题清单**：Google Material（浅色/深色默认主题）+ 复古系列（Windows 3.1、Windows 98、Windows XP、Windows 10 经典 Metro/Fluent、早期 Classic Mac，均严格保持零布局位移）。
- **三层目录落位（设计文档、令牌数据、绘制代码分离）**：
  1. `docs/design/`：存放工作台信息架构（`design-system.md`）、各主题视觉对比度规范（`themes/*.md`）以及各业务域在 Google Stitch **Pin 定稿**后的交互规范与契约文档（`features/<domain>.md`），过程草图与大尺寸参考图统一放 `staging/` 不入库；
  2. `crates/app/ltf-theme-spec/` + `assets/themes/*.toml`：跨端主题契约与声明式纯数据主题包（单一事实来源）；`ltf-theme-spec` 位于 L4，由 `ltf-runtime` / `ltf-ffi` 与 Flutter UI 统一读取并向 L3 终端（`ltf-term-vt` 索引模式）与模型图（`ltf-graph-layout`）完成色板映射，L3 严禁逆向依赖 L4；
  3. `ui/lib/theme/`（含 `chrome/`）+ `ui/test/golden/`：承载皮肤绘制（如 Material 圆角阴影与 Win98 3D 凸起边框 `ChromePainter`）及坐标/Golden 回归测试，业务页面禁止出现硬编码颜色、字号、间距与文本。
- **三阶段里程碑节奏**：
  1. **`M1`（底座与母版）**：定稿主工作台信息架构与冻结 `LayoutMetrics`（`docs/design/design-system.md`），交付默认 Google Material 浅/深色主题与三类字体底座，并用 **1 个复古控件皮肤探针（如 Win98 3D 边框按钮与面板框）**跑通 `ChromePainter` 抽象与零布局位移验证；
  2. **`M2–M34`（随域增量设计）**：随每个里程碑单一主战场，按 Google Stitch 四拍协同规范发起独立 `Design` 子 Issue 定稿该域界面；
  3. **`M35`（复古主题集中收口）**：基于已定型组件与 `M1` 验证过的皮肤接口，一次性打磨并验收全部 5 套复古主题包。

---

## 五、桌面产品路线图（M1–M36）

编号表示建议推进顺序，版本供立项参考，不设置交付期限。M1 范围不变。后续按实际使用、兼容性和恢复实验决定是否进入下一阶段。旧编号见 [ADR-7 对照表](adr/adr-7-delivery-sequence.md)。

- 按[里程碑规范](governance/issue-and-milestone-spec.md)逐个立项和收官，同时开放的里程碑最多两个。远期保留目标，不预建整批 Issue。跨阶段只在规范允许的前置设计或补丁场景并行。
- 沿用[模块前置调研](governance/research-spec.md)。先确定哪些操作可复用、需补充或须自研，关键未知项安排限时 Spike。父 Feature 记录样本、版本、平台、实测结果、限制与复核条件。多模块阶段按 2–4 个父 Feature 组织。
- 逐项标明成熟度。R0 表示已摸底，R1 表示已做原型实验并记录结论（可证伪），R2 表示在受控范围可用，R3 表示通过日常使用及异常恢复验证，R4 表示通过发布矩阵验收。与实验隔离级别 L1/L2 分开记录。下表列的是目标，实际支持范围以验收记录为准。

### 第一阶段 · 安全基础

| 里程碑 | 参考版本 | 交付目标 | 验收依据 |
| :--- | :--- | :--- | :--- |
| **`M1`** | `v0.1.0` | **蓝图、核心 ADR、Crate 骨架与性能 Spike** | `docs/roadmap.md`；`ADR-1`~`ADR-6`；`docs/design/design-system.md`；`ltf-*` 五层 Workspace 骨架与依赖/安全 CI；Flutter 三端壳（按架构版本基线 + 中英 l10n）；空转与零拷贝/百万行表格性能 Spike；主题底座（`assets/themes/*.toml` + 三类字体 + Google Material 明暗 + 1 个复古皮肤探针验证零布局位移） |
| **`M2`** | `v0.2.0` | **密码学、Vault 与凭据中心** | 先测三端 KDF、AEAD、硬件密钥与安全输入。实现主密码、双槽位 Recovery Key、Tier-A 硬件验证与 Tier-B 显式回退、换代及防回滚。独立恢复备份，验证错误密码、篡改、写入中断及锁定。私钥导入不经 Dart 堆，禁止读取 ~/.ssh，敏感操作留脱敏记录。 |
| **`M3`** | `v0.3.0` | **资产与数据生命周期** | 用 SSH、PG、SQLite、SFTP 和隧道定义验证目录继承、局部覆盖、凭据引用和多 Vault。演练迁移失败、跨库移动中断、删除恢复与垃圾清理。双实例实验验证冲突及引用完整性，交付基础审计。 |

### 第二阶段 · 远程运维

| 里程碑 | 参考版本 | 交付目标 | 验收依据 |
| :--- | :--- | :--- | :--- |
| **`M4`** | `v0.4.0` | **SSH 终端工作台** | 完成密码与密钥登录、内置 Known Hosts、首次人工确认和指纹突变硬阻断。验证多窗口、分屏、广播输入、CJK、搜索、复制粘贴、调和与纯色模式、休眠和重连。以真实日常使用检验长会话。 |
| **`M5`** | `v0.5.0` | **独立隧道与共享通道** | 验证进程内多跳、显式端口映射、节点主备、防抖及默认关闭自动回切。用 PG 独立取消通道、第二个 SSH 会话和 SFTP 并发传输实测。关闭终端不得误断其他通道，写入结果未知时禁止静默重放。 |
| **`M6`** | `v0.6.0` | **Local、SFTP 与串口** | 双面板浏览与文件操作，验证队列、取消、冲突处理和基础续传。串口独立验收设备发现、参数、收发、拔插恢复与沙箱权限，复用终端。保留可复现的传输校验记录。 |

### 第三阶段 · 数据库核心

| 里程碑 | 参考版本 | 交付目标 | 验收依据 |
| :--- | :--- | :--- | :--- |
| **`M7`** | `v0.7.0` | **数据库能力与 PostgreSQL** | 先核对各版本协议、目录、类型、认证、TLS、权限、COPY 和扩展。实现直连与隧道连接、对象树、事务、基础查询和取消。验证只读用户、未知类型及断链结果，按实例声明可用操作。 |
| **`M8`** | `v0.8.0` | **纯 Rust SQLite** | 经平台授权读取文件，按样本核对 Schema、查询、WAL 可见性和锁释放。区分停止等待与引擎停止。按下文逐项开放读写，保留 GeoPackage 样本。禁止静态或动态链接 libsqlite3。 |
| **`M9`** | `v0.9.0` | **SQL 编辑器与结果集** | PG 与 SQLite 共享高亮、补全、选中执行、历史、收藏、事务、基本编辑与导出。用宽表、大字段和百万行实测二维滚动、冻结列、按需加载、取消、资源回落和受控溢写。Flutter 仅持有视口所需数据。 |
| **`M10`** | `v0.10.0` | **元数据与基础 ER 图** | 从两库提取表、列、键、索引和约束。分开保存物理模型、逻辑关系、布局。验证手动关联、节点锁定、自动排列、基础导出与重新打开。权限收回、对象改名或刷新失败时保全用户成果。 |
| **`M11`** | `v0.11.0` | **单后端同步与架构验收** | 两台真实设备用单一后端（优先评估 WebDAV）同步同一 Vault 的资产、凭据、隧道、SQL 收藏与图布局。演练离线冲突、安全恢复及混合负载，复核 Redis 原型、BSON 样本和 PostGIS 字段的扩展成本。 |

### 第四阶段 · 数据库扩充

| 里程碑 | 参考版本 | 交付目标 | 验收依据 |
| :--- | :--- | :--- | :--- |
| **`M12`** | `v0.12.0` | **MySQL 与 MariaDB** | 分别验证协议、类型、目录、DDL 与事务。记录两者版本差异并回归 PG 和 SQLite。 |
| **`M13`** | `v0.13.0` | **SQL Server** | 核验 TDS、认证、Schema、批处理与特有对象，验收查询、取消和事务状态。 |
| **`M14`** | `v0.14.0` | **国产兼容方言** | 按协议谱系接入翰高、KingbaseES、openGauss、OceanBase、TiDB 等候选。逐产品核对版本、系统目录、类型、权限、DDL 与事务，禁止仅凭握手判定兼容。 |
| **`M15`** | `v0.15.0` | **键值数据库** | 分别验证 Redis、Valkey、etcd 的键浏览及产品特性。按实例开放 TTL、订阅和大 Key 诊断，验证取消与资源释放。 |
| **`M16`** | `v0.16.0` | **文档数据库** | 用 MongoDB 验证嵌套文档、原生类型、索引、采样推断及聚合管道分步预览，核对编辑后类型保真。 |
| **`M17`** | `v0.17.0` | **搜索、时序与分析** | 分项评估 Elasticsearch、OpenSearch，TDengine、InfluxDB，ClickHouse、Doris、StarRocks。分别验收索引、时间窗口、降采样、聚合与分区。评估独立向量库，必要时另提拆分。 |
| **`M18`** | `v0.18.0` | **PostGIS 与轻量预览** | 复用 PG 通道，核验几何和地理类型、SRID、空间索引、过滤与二维矢量预览。无扩展或无权限时正确降级。 |
| **`M19`** | `v0.19.0` | **GeoPackage 与 Shapefile** | 复用已验证的 SQLite 能力，核对几何头、R-Tree、坐标系、编码、配套文件及格式互转。逐格式给出只读与写入证据。 |
| **`M20`** | `v0.20.0` | **FileGDB 只读与企业地理数据库** | 验证纯 Rust FileGDB 读取。复用 PG、SQL Server 直连解析 Enterprise Geodatabase 元数据与几何。旧 5151 服务协议不阻塞交付。 |

### 第五阶段 · 专业工作台

| 里程碑 | 参考版本 | 交付目标 | 验收依据 |
| :--- | :--- | :--- | :--- |
| **`M21`** | `v0.21.0` | **完整模型图** | 交付 ER、文档结构与空间要素图。验证无限画布、编组、部分锁定后多算法重排、正交避障、R-Tree、LOD、导出及逆向 DDL。 |
| **`M22`** | `v0.22.0` | **导入导出与同构比较** | 预览数据和结构差异，执行可选择的同构同步，核对空值、编码、精度、失败记录与结果校验。 |
| **`M23`** | `v0.23.0` | **异构迁移与 ETL** | 按来源和目标组合验收类型映射、转换规则、断点恢复和校验。覆盖文件、空间与关系型样本，明确不可逆转换。 |
| **`M24`** | `v0.24.0` | **WebDAV 与 S3 文件管理** | 区分目录与对象语义。验证条件写入、分片、断点续传、限速和目录差异比较。复用 M11 的传输经验。 |
| **`M25`** | `v0.25.0` | **网络文件系统与网盘** | 分别验证 SMB/CIFS、Google Drive、Dropbox、123pan 的授权、限流、冲突和恢复。NFS、AFS 先做专项实验，按证据决定接入范围。 |
| **`M26`** | `v0.26.0` | **通用文本与超大文件** | 用 GB 级样本验证 mmap、Piece Table、编码、长行、增量编辑、搜索和日志浏览，验证远程保存冲突与内存上限。 |
| **`M27`** | `v0.27.0` | **笔记与完整审计** | 交付块笔记、资产关联、审计检索、脱敏入笔记与摘要。验证引用变更、附件保留、清理和敏感内容隔离。 |

### 第六阶段 · 完整同步与智能化

| 里程碑 | 参考版本 | 交付目标 | 验收依据 |
| :--- | :--- | :--- | :--- |
| **`M28`** | `v0.28.0` | **多后端零知识同步** | 覆盖 WebDAV、FTPS、S3 与局域网 mDNS 加密直连。验证 PAKE + SAS 配对、增量密文、高水位、复杂冲突、设备吊销与 VMK 换代，复测历史副本恢复。 |
| **`M29`** | `v0.29.0` | **RDP** | 通过直连与隧道验证纯 Rust 图形会话、纹理传输、输入、缩放、断线及恢复。 |
| **`M30`** | `v0.30.0` | **VNC** | 复用图形基础，覆盖像素格式、输入、多会话资源隔离、切换和关闭。 |
| **`M31`** | `v0.31.0` | **AI Provider 与工具门禁** | 接入本地与云端模型。验证 L0/L1/L2 审批、DLP、凭据隔离、越权拒绝、取消和审计。 |
| **`M32`** | `v0.32.0` | **AI 工作流与笔记** | 按用户授权选择资产与笔记，验证多步操作、撤销授权、会话摘要、记忆范围和来源追溯。 |

### 第七阶段 · 专项与发布

| 里程碑 | 参考版本 | 交付目标 | 验收依据 |
| :--- | :--- | :--- | :--- |
| **`M33`** | `v0.33.0` | **Oracle 与达梦** | 分别验证纯 Rust TNS、DM 原生协议、认证、查询、事务和空间元数据直连。按产品记录证据与缺口，允许独立拆分。 |
| **`M34`** | `v0.34.0` | **FileGDB 写入** | 在副本上核对索引、几何、写入完整性、异常恢复与独立回读。证据不足时保持只读。 |
| **`M35`** | `v0.35.0` | **稳定化与发布候选** | 完成 Win3.1、Win98、WinXP、Win10 Metro/Fluent、早期 Mac 皮肤回归。复测跨版本恢复、三端沙箱、长期负载、安全审计与五要素，列出受支持矩阵和遗留问题。 |
| **`M36`** | `v1.0.0` | **桌面 1.0** | 按第二节平台矩阵验证直装与商店构建、签名、安装、升级及恢复。按已确认范围核对 Windows MSIX、Linux Snap/Flatpak、macOS MAS 等渠道，走既有签名 Tag 和 Draft-first 发布流程。 |

## 六、核心产品的验收顺序

### 数据能否长期恢复（M2–M3）

- M2 先验证密钥恢复、设备能力回退、格式升级和敏感内存清理。锁定、换库、休眠、删除或轮换凭据时，分别约定已有会话、未提交事务、后台任务及缓存的处理方式。M4 起用真实会话复测。
- M3 用同一逻辑 Vault 的两个本地副本模拟离线修改、并发移动、删除冲突和旧客户端重连。核对稳定 ID、版本、删除记录、引用与密钥代次。跨 Vault 复制另测新身份、引用重映射和重新加密，目标持久化前不得删除源。清理前验证无活跃引用且离线副本可安全收敛。
- 同步加密的资产定义、凭据、隧道和信任记录，指纹冲突单独确认。SQLite 绝对路径、文件授权和设备私钥保留在本机。活跃连接、查询缓存、终端缓冲不参与同步。历史、审计、附件及大文本在相应模块开工前确定保留期限、容量和按需同步范围。

### 会话能否独立结束（M4–M6）

M4 实测多会话广播输入的顺序、丢失、重复及断线目标处理。M5 的 PG 和 SFTP 只做消费者实验。PG 取消须能按原会话上下文另开通道，覆盖取消过晚、切备和取消通道失败。区分请求发出、原操作结束、事务状态与结果未知。M6 验证终端关闭不影响传输，传输取消不影响其他会话。

### 接口能否容纳异构数据（M7–M10）

- 冻结数据库公共接口前比较网络库、本地文件、KV、文档、搜索、向量、时序、分析和空间对象。用 Redis 最小连接、嵌套 BSON 和真实 PostGIS 字段检验非表格结果、可选操作与连接复用。能力由产品、版本、扩展、权限和平台共同限定。跨域操作仍由 L4 编排。
- SQLite 从首次读取即与官方引擎生成的脱敏样本对照。依次验证文件识别、只读一致性、元数据、测试副本写入与独立回读、锁和恢复、多版本双向兼容。无法确认 WAL 完整性时拒绝不安全读取。未验证写入保持关闭，单独跟踪，不阻塞可独立验收的 PG 工作。
- 在 M9 前确定编辑器的文档身份、版本、选区和增量更新边界，分别保留 VT、SQL 和块笔记语义。对照 M1 单次拷贝基线，租约仅在派生视图生命周期等实验通过后启用。M10 区分已存在、确实不存在、无权查看、未支持、未加载和失败，不能仅凭空结果删除逻辑关系。

### 能否组合使用（M11）

两台设备分别修改同一资产，验证冲突可见、删除不静默复活、凭据引用可恢复、SQLite 提示本机重新绑定、布局重开一致。验证吊销与换代后旧设备不能读取新增密文。三端记录 SSH 连续输出、SFTP、百万行查询和后台同步并行时的首屏、P95/P99 帧耗时、CPU、RSS、句柄、取消时间与关闭后的资源回落。固定数据和环境，对照 M1 及各业务基线，附复现步骤与未通过项。

## 七、远期调研与发布边界

- M2–M3 摸底纯 Rust SQLite，M4–M5 摸底 RDP/VNC，M7 摸底 Oracle、达梦与 FileGDB，M8 检查 GeoPackage 依赖。正式实施前复核版本、许可证、平台、沙箱和测试条件。M17、M33 的产品可分开评审，需改排时另提方案。
- 在 M3、M4、M6、M9、M11 后安排实际使用，随后按数据库、空间、迁移、同步、AI 和发布候选回归已有能力。数据损坏、敏感信息泄露、错误执行或恢复失败时暂停受影响操作，记录复现和修复条件。未满足的必需项不能计为完成。范围变更按既有规范另行确认。
- **1.0 核心**涵盖安全资产、多 Vault、SSH/SFTP、隧道、主流关系型、SQL、建模、文件、迁移、笔记、同步、恢复与三端稳定性，含主题及无障碍基础。
- **计划随 1.0 交付**的有异构与空间数据库、图形远程、AI、高级文件协议、超大文本、复古主题和各商店渠道。**待证据确定**的有 Oracle、达梦完整原生支持、FileGDB 完整写入及特殊协议。M35 逐项明确已通过、受限、延期及发布阻塞项，经维护者确认后进入 M36。延期须保留追踪记录。

> **1.0 后独立演进线**：
> 1. 独立分仓启动 `LatteFly/lattefly-server`（通过版本化包发布或本地 SHA-256 clone + `path` 复用 `crates/protocol/`；单仓模块化：仅资产 / 资产+隧道；Team 版与 MSP 多租户版）；
> 2. 启动鸿蒙（HarmonyOS NEXT）技术路线 Spike 与移动端（iOS / Android）专项适配。
