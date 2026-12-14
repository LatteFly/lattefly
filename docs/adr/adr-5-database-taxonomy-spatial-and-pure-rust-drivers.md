# ADR-5: 多分类与空间数据库（GIS）体系及纯 Rust 主打自研驱动架构

- **状态**：Accepted
- **日期**：2026-12-14
- **关联 Issue / PR**：#23

## 一、背景与待解决的问题

LatteFly 面向运维工程师与技术管理人员，数据库管理与开发模块需参考 Navicat、PLSQL Developer 与 DBeaver 的成熟工程规范，覆盖主流关系型、非关系型、国产数据库以及空间数据库（GIS）。同时，项目必须满足 `docs/roadmap.md` 确立的架构红线：

1. **分类与方言治理问题**：数据库品类横跨关系型、KV、文档、时序、列式分析与空间数据库。若将“国产数据库”单设为一级分类，会导致同源协议（如基于 PostgreSQL 或 MySQL 协议演进的国产数据库）在驱动、SQL 解析和 UI 交互上出现大量重复与语义割裂。
2. **代码纯净度与商店沙箱约束**：LatteFly 需同时分发直装包与商店沙箱产物（Windows MSIX、Linux Snap/Flatpak、macOS MAS，并预留未来鸿蒙及移动端 Rust Core 交叉编译复用）。直接绑定厂商闭源 C 动态库（如 Oracle OCI、达梦 DPI、GDAL、ODBC 驱动管理器）会破坏 `#![forbid(unsafe_code)]` 纯净度，引入跨平台构建与商店沙箱签名障碍，且强迫用户本机预装第三方客户端。
3. **Rust 生态协议覆盖不均**：PostgreSQL、MySQL、Redis 等已有较成熟的纯 Rust 异步线协议基础；但 Oracle 原生 TNS、达梦 DM 原生协议、GeoPackage、FileGDB、Enterprise Geodatabase 在纯 Rust 生态中缺乏完整或开箱即用的实现，需要制定不阻塞主线节奏的分梯队自研策略。
4. **大数据量与图形低开销要求**：百万行查询结果集和海量空间要素若直接整表序列化进 Dart 堆，会导致内存暴涨和界面卡顿，必须与 `ADR-1` 的零拷贝句柄机制和 `ADR-4` 的隧道复用体系对齐。

## 二、备选方案对比

### 1. 数据库分类维度对比

| 方案 | 优点 | 缺点 / 代价 |
| :--- | :--- | :--- |
| **方案 A：按厂商或“国产”属性单独建类** | 资产列表中可直观看到“国产数据库”分组；短期内便于按品牌堆砌表单 | 同源内核能力重复开发（例如兼容 PG/MySQL 的国产库仍要重写元数据与 SQL 编辑器路径）；跨品牌融合引擎（如混合关系与分析、空间扩展）归类混乱 |
| **方案 B：按 6 大技术方向分类（国产按技术属性归入对应类别，以方言包区分细节）**（采纳） | 协议驱动、Capability Trait 与专属视图按技术模型高内聚复用；通过独立方言包精确处理国产数据库特有的系统表、DDL 与对象；标签/筛选可单独满足“国产”检索需求 | 需在 `ltf-db-sql` 设计细粒度方言包抽象，防止兼容系数据库误用上游原版系统目录查询 |

### 2. 数据库驱动技术路线对比

| 方案 | 优点 | 缺点 / 代价 |
| :--- | :--- | :--- |
| **方案 A：直接绑定厂商闭源 C 动态库（OCI / GDAL / DPI / ODBC）** | 短期可快速跑通冷门或复杂专有协议；厂商自有特性覆盖较快 | 破坏纯 Rust 代码洁癖，引入大量 `unsafe` FFI 与 `-sys` 绑定；依赖外部闭源二进制，难以通过 MAS/MSIX/Flatpak 商店沙箱审核与全架构（AMD64/ARM64）交叉编译；用户端配置成本高 |
| **方案 B：纯 Rust 主打自研 + 方言包抽象 + 重型专有协议长周期独立攻坚**（采纳） | 零闭源 C 库与外部客户端依赖，商店沙箱与跨平台构建纯净度最高；全链路复用 `ltf-tunnel` 进程内虚拟通道与 `ltf-vault` 凭据注入；可通过 `cargo-deny` 刚性守住供应链边界 | Oracle TNS、达梦原生协议与 FileGDB 写入等重型专有协议研发周期长，需单独拆出长周期里程碑，部分冷门或已废弃闭源协议不随初期主线交付 |

## 三、最终决策

### 1. 6 大技术分类模型（不单设“国产”类）

全产品统一采用 **6 大技术分类** 组织数据库模型、Capability Trait、驱动簇与工作台视图；**严禁单设“国产”一级分类**，国产数据库严格按其技术属性与底层协议谱系归入对应类别（如需按国产/信创筛选，仅作为资产元数据标签展示）：

| 技术分类 | 覆盖数据库代表（含国产按技术属性归入） | 核心交互与专属模型特征 |
| :--- | :--- | :--- |
| **1. 关系型（RDBMS）** | PostgreSQL、MySQL / MariaDB、SQLite、SQL Server、Oracle；国产：达梦 DM、人大金仓 KingbaseES、openGauss、OceanBase、TiDB、PolarDB | 模式（Schema）、表、视图、索引、外键、事务控制、DDL、PL/SQL 与存储过程/触发器 |
| **2. 键值型（KV）** | Redis、Valkey、Memcached、etcd | Key 命名空间/前缀树、TTL 生命周期、大 Key 采样分析、Pub/Sub 订阅 |
| **3. 文档型（Document）** | MongoDB、CouchDB | 集合、BSON/JSON 文档树、索引、聚合管道（Aggregation Pipeline）与文档结构推导 |
| **4. 时序型（Time-Series）** | InfluxDB、TimescaleDB、TDengine | 超表/超级表模型、时间分区、降采样（Downsampling）与保留策略查询 |
| **5. 列式 / 分析型（OLAP / Wide-Column）** | ClickHouse、Apache Doris、StarRocks、Cassandra | 分布式分片/副本拓扑、列存压缩统计、分区合并与物化视图 |
| **6. 空间数据库（Spatial / GIS）** | PostGIS、GeoPackage（`.gpkg`）、FileGDB（`.gdb`）、Enterprise Geodatabase（ArcSDE 元数据与空间层） | 图层/要素类、SRID/CRS 坐标系、空间索引、几何合法性检查、空间格式互转与轻量二维矢量预览 |

### 2. `ltf-db-core` Capability Trait 与零拷贝结果集

1. **Trait 能力分层隔离**
   在 `ltf-db-core` 中通过 Rust Trait 严格分离**通用基础能力**与**分类特有能力**，禁止在通用层硬编码某类数据库假设（如假设所有库都有表和 SQL）：
   - **通用能力 Trait**：
     - **连接与隧道复用**：直接复用 `ADR-4` 定义的 `ltf-tunnel` 进程内虚拟通道与多跳隧道链，不对外暴露本地随机端口；遵守节点级主备边界——隧道切备后新建连接无缝走健康备节点，已中断的存量写事务绝不盲目自动重放；
     - **凭据与资产绑定**：经由 `ltf-vault` 运行时注入凭据与 TLS 证书（敏感缓冲受 `zeroize` 保护），严禁在连接配置中明文落盘；
     - **资源回收与对象浏览**：非活跃连接按 LRU 策略自动回收；统一异步对象树浏览（惰性分页加载）；
     - **执行、导入导出与审计**：统一查询执行与流式取消、按格式导入导出，所有关键操作写入 `ltf-audit`（含 DLP 脱敏）。
   - **分类特有 Capability Trait**：
     - **关系型**：DDL 逆向与对比、外键/约束提取（供模型图使用）、显式事务管理（Begin/Commit/Rollback）、PL/SQL / 存储过程 / 函数 / 触发器管理；
     - **键值型**：Key 前缀扫描、TTL 编辑、大 Key 分布分析、Pub/Sub 实时消息流；
     - **文档型**：聚合管道阶段构建与分步预览、文档 Schema 采样推断；
     - **时序型**：时间区间窗口聚合、降采样预览、连续查询/保留策略查看；
     - **列式 / 分析型**：集群节点/分片状态查询、分区裁剪与列统计摘要；
     - **空间数据库（GIS）**：SRID / CRS 坐标系识别与投影定义管理、空间索引（GiST / R-Tree / `.spx`）状态检查与空间范围过滤、几何合法性检查（如空几何、自相交、环方向校验）、GeoJSON / WKT / WKB（含 EWKB）/ GPKG 二进制几何互转，以及轻量二维矢量预览（仅用于数据检查与几何核验，不演化为重型 GIS 制图软件）。

2. **零拷贝结果集契约（对齐 `ADR-1`）**
   - 所有查询与要素属性扫描结果统一落入 Rust 侧列式紧凑缓冲；超阈值结果溢写至本地临时文件时，**必须使用本进程随机临时密钥加密、受 `ltf-mem` `zeroize` 保护并在 `ResultSetHandle` 释放或进程退出时立即销毁**（严禁明文或残余缓存落盘），向 Flutter UI 仅返回 `ResultSetHandle` 与轻量元数据（列定义、总行数/已加载行数、状态摘要）；
   - UI 表格（使用独立表格字体配置）仅按当前二维视口窗口拉取紧凑二进制切片，严禁将整表或海量几何集合序列化为 JSON / Dart 对象进入 Dart 堆；
   - 二维矢量预览切片在 Rust 侧完成空间边界裁剪与坐标抽稀后输出紧凑浮点数组，避免 UI 线程阻塞；
   - 具体百万行表格内存占用、视口切片延迟与空转资源基线**待 `#25` Spike 实测确认**。

### 3. 纯 Rust 主打自研三梯队落地策略

全仓数据库 Crate（`crates/domains/db/ltf-db-*`）严格遵守代码洁癖：强制继承 Workspace `unsafe_code = "deny"`（`[lints] workspace = true`）且全编译目标严禁任何降低 `unsafe_code` 等级的属性（`allow`/`warn`/`expect` 等，可叠加 `#![forbid(unsafe_code)]`），严禁引入闭源 C 动态库，并通过 CI `cargo-deny` 配合 `cargo metadata`（对齐 `ADR-1` 阻断 `links != null`、`*-sys`、`cc` 与 `bindgen`）门禁自动拦截未审批的 C/C++ 原生绑定（如 `libpq-sys`、`oci-sys`、`gdal-sys`、`odbc-sys`、`libsqlite3-sys` 等）。驱动落地按以下三个梯队分期推进：

1. **T1 梯队（`M5`–`M6`）：成熟纯 Rust 协议主力、纯 Rust 嵌入式 SQLite 与方言包**
   - **`M5`（`ltf-db-core`、`ltf-db-sql`、`ltf-db-drv-rdbms`）**：
     - 远程关系型库（PostgreSQL、MySQL/MariaDB、SQL Server）基于纯 Rust 异步网络线协议实现；
     - **SQLite（及后续 `M7` GeoPackage 底层）**：定位为**100% 纯 Rust 本地嵌入式进程内文件数据库引擎**（而非网络异步线协议），在 Tokio 运行时中通过受控阻塞工作池（`spawn_blocking`）封装调用，本地文件打开经 `ltf-platform` 沙箱授权（Bookmarks / Portal）；**绝不静态或动态链接 `libsqlite3`**，接受早期功能随纯 Rust 引擎成熟度渐进支持；
   - **国产 PG/MySQL 兼容系方言包**：针对人大金仓 KingbaseES、openGauss、OceanBase、TiDB、PolarDB 等，复用底层纯 Rust PG 或 MySQL 协议传输层，并在 `ltf-db-sql` 中按**独立方言包（Dialect Pack）**注册各库专属词法/语法规则、系统目录（Catalog）查询语句、专属数据类型与特有 DDL/对象模型，禁止以原版 PG/MySQL 元数据查询硬套国产兼容库；
   - **`M6`（`ltf-db-drv-nosql`）**：基于纯 Rust 异步协议实现覆盖 Redis/Valkey/Memcached/etcd、MongoDB/CouchDB、TDengine/InfluxDB/TimescaleDB、ClickHouse/Apache Doris/StarRocks/Cassandra 及各自专属视图；
   - 上述各协议选用的具体第三方纯 Rust crate 版本与兼容矩阵，在 `M5`/`M6` 实施前通过工程评估确认，不预设未经验证的库版本。

2. **T2 梯队（`M7`）：空间数据库纯 Rust 自研（`ltf-db-spatial` + `ltf-db-drv-spatial`）**
   - **`ltf-db-spatial` 核心引擎**：纯 Rust 实现 WKB/EWKB/WKT/GeoJSON 编解码、空间参考系（SRID/CRS）元数据模型、几何拓扑合法性检查、二维空间包围盒裁剪与轻量矢量预览切片输出；
   - **PostGIS**：复用 T1 纯 Rust PostgreSQL 协议通道，解析 `geometry` / `geography` 列及 `geometry_columns` / `spatial_ref_sys` 元数据；
   - **GeoPackage（`.gpkg`）**：直接复用 `M5` 的 **100% 纯 Rust SQLite 嵌入式引擎**，纯 Rust 自研实现 OGC GeoPackage 规范（`gpkg_contents`、`gpkg_spatial_ref_sys`、`gpkg_geometry_columns`、GeoPackage 二进制几何头与 R-Tree 空间索引），零 GDAL 与零 `libsqlite3` 依赖（功能随纯 Rust 引擎成熟度渐进完善）；
   - **FileGDB（`.gdb`）一期只读引擎**：纯 Rust 自研解析 `.gdb` 目录结构、`.gdbtable` / `.gdbtablx` 属性表、`.spx` 空间索引及压缩矢量几何，满足零 C++ SDK 依赖下的浏览器与查询预览需求（写入支持延后至 T3）；
   - **现代 Enterprise Geodatabase（`M7` 限定 PG / SQL Server）**：针对部署于关系库上的现代架构，直接复用 `M5` 已交付的纯 Rust **PostgreSQL 与 SQL Server** 驱动连接，并在 `ltf-db-drv-spatial` 中纯 Rust 解析 `sde_*`、`gdb_items` 等元数据表与空间几何列；**Oracle（及达梦 DM 空间扩展）上的 Enterprise Geodatabase 随 `M13` 原生驱动落地一并验收**（不在 `M7` 预支依赖）。同时**明确声明：已废弃的旧版 5151 端口闭源专有 RPC 服务协议不阻塞 `M7` 主线交付**，仅在未来确有存量需求时按需另开独立 `Spike` 评估；
   - **沙箱文件授权**：本地 `.gpkg` 与 `.gdb` 目录打开统一走 `ltf-platform` 文件选择与书签授权（MAS Security-Scoped Bookmarks / XDG Portal），满足应用商店沙箱合规。

3. **T3 梯队（`M13`）：长周期纯 Rust 自研重型专有协议（`ltf-db-drv-native`）**
   - 将 **Oracle 原生 TNS 协议**（支持经典及现代连接认证/数据类型/LOB/PLSQL 交互）、**达梦 DM 原生通信协议**、**Oracle / 达梦 DM 上的 Enterprise Geodatabase 空间直连**以及 **FileGDB 写入与空间索引维护扩展**划入长周期独立里程碑 `M13`；
   - 明确接受拉长这类重型专有协议的研发周期，以彻底规避 OCI / 达梦 DPI / Esri C++ SDK 带来的闭源动态库分发、平台 ABI 碎片、商店沙箱拦截与交叉编译断裂问题；
   - T3 协议握手细节、加密认证兼容与性能指标均待后续专项 `Spike` 与 `M13` 阶段实测确认，不在 `M5`–`M7` 阶段以引入 C 动态库作为临时妥协。

## 四、影响与后续动作

### 1. 对代码结构与依赖边界的影响

- `ltf-db-*` 全系列 Crate 严格位于 L3 业务域（`crates/domains/db/`），仅可依赖 L0（`ltf-types`、`ltf-platform`、`ltf-telemetry`、`ltf-mem`）、L1（`ltf-schema`）与 L2（`ltf-vault`、`ltf-asset`、`ltf-tunnel`、`ltf-audit`）；**在数据库域（`crates/domains/db/`）内部允许严格单向依赖**（`ltf-db-sql`、`ltf-db-spatial` 与各驱动簇 `ltf-db-drv-*` 单向依赖 `ltf-db-core`，且允许 `ltf-db-drv-spatial` 按需复用 `ltf-db-sql` 抽象），**严禁与远程管理、文件管理、模型图等 `crates/domains/` 下其他平行业务域直接横向耦合**。
- `ltf-db-drv-rdbms`、`ltf-db-drv-nosql`、`ltf-db-drv-spatial`、`ltf-db-drv-native` 均通过实现 `ltf-db-core` 的 Capability Trait 接入上层，保证新增方言或驱动不改动 `ltf-ffi` 与 Flutter UI 骨架。
- CI 中的 `cargo-deny` 与 `cargo metadata`（对齐 `ADR-1`）策略需配置针对数据库域 `links`/`*-sys`/`cc` 绑定与闭源依赖的禁止规则，防止任何 PR 隐式引入 C/C++ 驱动绑定。

### 2. 分期里程碑落地动作

- **`M1`（性能基线与门禁底座）**：在 `#25` Spike 中实测确认 `ADR-1` 列式缓冲与 `ResultSetHandle` 视口分页切片的内存、释放顺序、并发安全与实际拷贝次数；完成 `cargo-deny`、`cargo metadata` 门禁及 `unsafe_code = "deny"` workspace 规则落地。
- **`M5`（关系型主线）**：交付 `ltf-db-core`、`ltf-db-sql`（含国产 PG/MySQL 兼容方言包机制）及 `ltf-db-drv-rdbms`（含 100% 纯 Rust 本地嵌入式 SQLite 引擎），打通百万行零拷贝表格视图与 SQL 编辑器。
- **`M6`（非关系型主线）**：交付 `ltf-db-drv-nosql`，落地 KV、文档、时序与 OLAP 四类专属 Capability 与 UI 视图。
- **`M7`（空间数据库纯 Rust 引擎）**：交付 `ltf-db-spatial` 与 `ltf-db-drv-spatial`，落地 PostGIS、纯 Rust GeoPackage、纯 Rust FileGDB 一期只读、现代 Enterprise Geodatabase（限定 PG 与 SQL Server）、几何合法性检查、格式互转及轻量二维矢量预览。
- **`M8`（模型图引擎元数据复用）**：`ltf-graph-core` 与 `ltf-graph-layout` 经由 L4 `ltf-runtime` 编排与统一元数据契约，复用 `M5`–`M7` 提取的关系型外键/DDL、文档嵌套结构与空间要素关系元数据，生成 ER 图、文档结构图与空间要素模型图（含锁定部分节点后自动排列与逆向 DDL）。
- **`M13`（重型专有协议与扩展空间直连攻坚）**：在启动前立项对应 `Spike` 核验协议细节与测试环境矩阵，随后分阶段交付 `ltf-db-drv-native`（Oracle TNS、达梦 DM 原生协议、Oracle/达梦空间元数据直连以及 FileGDB 写入扩展）。
