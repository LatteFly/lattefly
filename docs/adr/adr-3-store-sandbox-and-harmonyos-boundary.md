# ADR-3: 跨平台商店沙箱能力抽象、鸿蒙预留红线与 Server 分仓策略

- **状态**：Accepted
- **日期**：2026-12-14
- **关联 Issue / PR**：#23

## 一、背景与待解决的问题

LatteFly 规划在桌面端覆盖 Windows（直装 + MSIX，AMD64 + ARM64 最新版）、Linux（直装 + Snap + Flatpak，AMD64 + ARM64 最新 LTS）与 macOS（Notarized DMG + Mac App Store MAS；ARM64 最新 macOS 27+/26，AMD64 兼容支持截至 Intel 最终版 macOS 26 Tahoe）。多渠道分发与后续跨端/服务端演进带来三个必须尽早定界的架构问题：

1. **应用商店沙箱差异巨大**：MAS 强制 App Sandbox（禁读 `~/.ssh`、禁外调系统二进制、限制串口与设备访问），MSIX 存在文件系统与注册表虚拟化，Flatpak 与 Snap 受 XDG Desktop Portal 与接口声明约束。若业务代码假设直装环境的完整宿主权限，商店版将无法过审或运行异常。
2. **鸿蒙（HarmonyOS NEXT / OpenHarmony）冲击评估**：Flutter 官方尚未原生支持鸿蒙。若在桌面端主线早期直接跟进社区分支，会拖慢 `M1`–`M14` 节奏；若放任 Rust 核心层绑定桌面专属 C 库，又会导致未来向鸿蒙或移动端迁移时无法复用核心引擎。
3. **`LatteFly-Server` 仓库与协议边界**：未来规划中的 `LatteFly-Server` 包含「仅资产同步」与「资产 + 隧道」两种形态，并面向 Team 与 MSP 多租户场景。需要明确其与桌面客户端的仓库归属关系，以及在本仓 Git SHA-256 格式下如何安全复用共享协议层。

## 二、备选方案对比

### 1. 跨商店适配策略

| 方案 | 优点 | 缺点 / 代价 |
| :--- | :--- | :--- |
| 方案 A：按直装逻辑硬跑，商店版删功能或堆条件判断 | 直装前期实现快，无需提前抽象平台接口 | 平台分支散落业务层；外调命令行工具在沙箱内失效；各渠道差异难以维护与测试 |
| 方案 B（选定）：`ltf-platform` 抽象 `PlatformCapability` + Pure Rust 协议栈 | 平台差异收口至 L0 底座；内置纯 Rust 协议天然免疫禁调外部命令限制；业务域与 UI 按能力探测一致降级 | `M1` 需建立能力抽象骨架，后续域需按规范接入 Portal / Bookmarks 等授权接口（实际沙箱性能与权限调用表现待后续实测确认） |

### 2. 鸿蒙与移动端演进路线

| 方案 | 优点 | 缺点 / 代价 |
| :--- | :--- | :--- |
| 方案 A：`M1` 起绑定社区 Flutter 鸿蒙分支同步发版 | 早期即可在鸿蒙设备运行界面壳 | 上游 Flutter 升级受制于社区分支节奏；桌面主线被迫分摊大量 ArkTS / N-API 适配与回归成本 |
| 方案 B（选定）：`M1`–`M14` 严守 Rust Core 零桌面 C 库依赖为鸿蒙留接口，1.0 后独立 Spike 决策 | 桌面 `M1`–`M14` 单主线推进不被拖慢；Rust 核心层保持交叉编译可行性，1.0 后再基于成熟引擎实测选型 | 1.0 封板前不发布官方鸿蒙端；需在 `M1`–`M14` 通过依赖门禁持续限制桌面 C 库引入（交叉编译与桥接细节待 1.0 后独立 Spike 实测确认） |

### 3. `LatteFly-Server` 仓库组织策略

| 方案 | 优点 | 缺点 / 代价 |
| :--- | :--- | :--- |
| 方案 A：合入当前客户端 Monorepo | 跨端改协议时无需同步仓库，本地联调直接 | 商业许可、公网部署安全审计面与客户端混杂；服务端与桌面端发版节奏和 CI 相互耦合 |
| 方案 B（选定）：桌面 1.0 稳定后独立分仓 `LatteFly/lattefly-server` 并复用 `crates/protocol/` | 商业许可、安全审计与独立发布完全隔离；服务端单仓模块化支持多种形态；共享 `crates/protocol/` 保证线协议同源 | 鉴于 Cargo 对 SHA-256 Git 远端存在拉取限制，跨仓复用主路径须采用版本化包发布或本地 SHA-256 clone + `path` 依赖 |

## 三、最终决策

### 1. 桌面分发矩阵与沙箱能力抽象（`ltf-platform`）

- **分系统与架构的明确分发矩阵**（反映 Apple macOS 27 已限定 Apple Silicon 的现实，替代模糊的“全端最新版”口号）：
  - **Windows**：AMD64 + ARM64（Windows 11 最新稳定版）——直装（MSI / NSIS） + Microsoft Store（MSIX）；
  - **Linux**：AMD64 + ARM64（主流最新 LTS 发行版，CI 基线 Ubuntu 24.04）——直装（Tarball / AppImage / DEB / RPM） + Snapcraft（snapd） + Flathub（Flatpak）；
  - **macOS**：
    - **ARM64（Apple Silicon）**：支持最新 macOS 27+（向下兼容 macOS 26），产出 Notarized DMG + Mac App Store（MAS）；
    - **AMD64（Intel Mac）**：定位为兼容支持截至 Intel 最终版 **macOS 26（Tahoe）**，随商店与开发者工具链窗口期提供 DMG / MAS 构建，不承诺支持仅限 Apple Silicon 的 macOS 27+。
- **沙箱机制显式适配**：
  - **macOS MAS（App Sandbox）**：遵守沙箱隔离，不直接读取 `~/.ssh` 等宿主敏感目录，不外调系统二进制；串口与本地资源访问严格走授权机制；
  - **Windows MSIX**：识别文件系统与注册表虚拟化行为，Vault、缓存与配置严格落盘于系统提供的应用数据容器目录，不向安装目录写入可变状态；
  - **Linux Flatpak / Snap**：遵守 XDG Desktop Portal 与声明式接口边界（文件访问、密钥服务、串口与网络接口），不假设宿主全盘读写权限。
- **核心协议 100% Pure Rust 红线**：网络、SSH、数据库驱动、VFS 与加密协议全部内置 Pure Rust 实现，**严禁外调系统命令行二进制**（如系统 `ssh`、数据库 CLI 或外部同步工具）；严格遵守不读取宿主 `~/.ssh` 的安全红线（见 `docs/roadmap.md`）。
- **统一文件授权接口**：在 `crates/foundation/ltf-platform` 封装统一的文件选择、持久化授权令牌与标准目录获取接口，按分发目标适配 macOS Security-Scoped Bookmarks、Linux XDG Desktop Portal 及 Windows 系统 File Picker，业务域禁止硬编码宿主路径。
- **编译特性与运行时探测结合**：通过 Cargo 编译特性区分直装版与商店版构建形态，并在 `ltf-platform` 中暴露 `PlatformCapability` 探测结构与统一读取 Trait（描述沙箱状态、授权串口可用性、自更新能力与本地端口绑定边界等），供上层业务与 UI 决定交互引导或功能降级。具体运行占用与基础调度表现待 `#25` Spike 实测确认，各商店真机沙箱权限边界待 `M14` 前实测验证。

### 2. 鸿蒙与移动端预留红线

- **主线不阻塞原则**：`M1`–`M14` 专注打透 Windows / Linux / macOS 桌面端，**不将鸿蒙（HarmonyOS NEXT / OpenHarmony）或 iOS / Android 列为桌面主线发版阻塞项**。
- **核心四层零桌面 C 库耦合红线**：`crates/foundation`、`crates/protocol`、`crates/infra`、`crates/domains` 必须保持 Pure Rust 优先，严禁引入桌面专属 C/C++ `-sys` 动态库强依赖或桌面窗口系统直绑；其中 L2 `ltf-keyring` 实现 TPM 2.0 / CNG / Keychain 时必须通过 `#[cfg(target_os = ...)]` 条件编译适配器与 `ports` Trait 严格隔离，严禁在 `Cargo.toml` 引入无条件桌面原生依赖（如无条件引入 Linux `tss2-esys-sys`）破坏 `aarch64-unknown-linux-ohos` 等目标交叉编译（具体交叉编译链路与产物验证待后续专项实测确认）。
- **桌面原生能力下沉隔离**：系统托盘、平台文件授权适配、`ltf-keyring`（L2 条件编译硬件/系统钥匙串适配器）与窗口/纹理桥接（L4 `ltf-ffi`）严格收口于受控适配层，核心业务逻辑通过 `ports` Trait 解耦。
- **1.0 后独立 Spike 决策机制**：桌面 1.0 稳定封板后，立项独立 `Spike` 实测对比 **「社区 Flutter 鸿蒙分支」** 与 **「原生 ArkUI 薄壳直调 Rust `.so`」** 两条路线（含输入法、多窗口、串口、Keyring 与渲染桥接成本），并同步启动 iOS / Android 专项适配。

### 3. `LatteFly-Server` 分仓与协议复用决策

- **分仓时机与边界**：桌面 1.0 稳定后新建独立仓库 `LatteFly/lattefly-server`，不合入当前桌面客户端 Monorepo，以物理隔离商业许可、公网暴露面安全审计与服务端独立发版节奏。
- **服务端单仓模块化形态**：`LatteFly/lattefly-server` 内部采用单仓模块化设计，通过特性与运行配置开关同时覆盖两种产品形态，并支持 Team 版与 MSP 多租户版：
  1. **仅资产同步模式**：提供零知识密文块存储、设备配对与吊销、同步协调；
  2. **资产 + 自研运维隧道模式**：在资产同步之上叠加自研加密运维隧道与团队访问控制。
- **共享协议复用（`crates/protocol/`）**：客户端与 `LatteFly/lattefly-server` 共同依赖独立抽取的 L1 共享契约层 `crates/protocol/`（`ltf-crypto`、`ltf-schema`、`ltf-sync-proto`），确保零知识信封格式、Schema 版本与增量同步协议单一事实来源。
- **Git SHA-256 仓库跨仓依赖规范（实测修正）**：严格执行本仓 64 位 OID 的 Git SHA-256 约束（见 `AGENTS.md`）：
  1. 严禁在本仓或协议引用中混挂 SHA-1 格式的 Git Submodule；
  2. **经本地 Cargo `1.99.1` 实测，即使开启 `net.git-fetch-with-cli = true`，Cargo 初始化 `.cargo/git/db/` 默认仍使用 SHA-1，直接拉取 SHA-256 Git 远端仍会以 `mismatched algorithms: client sha1; server sha256` 失败**（Cargo 上游尚未原生完备支持）。因此，跨仓复用 `crates/protocol/` 的**主路径**定为**版本化包发布（发布至私有/内部 Cargo Registry 或公开 Registry 的标准 `.crate` 包，与 Git 对象格式解耦）**；本地多仓联合调试采用外部 `git -c init.defaultObjectFormat=sha256 clone` 检出后配置 Cargo `path` 依赖；直接 Cargo Git 依赖列为待 Cargo 上游原生支持 SHA-256 后再评估的远期备选。

## 四、影响与后续动作

- **`M1`（骨架与基线验证）**：
  - 落地 `crates/foundation/ltf-platform` 骨架及 `PlatformCapability` 探测结构与读取 Trait（定义直装与商店构建特征、标准应用目录与文件授权抽象接口）；
  - 在 `#24` 中按架构精确配置三端 CI 矩阵（含 macOS ARM64 与截至 macOS 26 Tahoe 的 AMD64 兼容性说明），并配置 Workspace 级依赖检查（`cargo-deny` 配合基于目标三元组的 `cargo metadata` 门禁脚本），拦截未审批的 C/C++ `-sys` 动态库引入，守住 `crates/foundation`、`crates/protocol`、`crates/infra`、`crates/domains` 的鸿蒙与移动端可交叉编译红线；
  - 配合 `#25` Spike 完成运行底座资源占用与基础性能基线实测确认。
- **`M3` / `M4`（域级沙箱接入）**：
  - `M3` 串口管理（`ltf-remote-serial`）与 `M4` 本地文件面板（`ltf-vfs-core`）统一通过 `ltf-platform` 请求文件与设备授权，并验证不依赖外部 CLI 工具与 `~/.ssh` 目录。
- **`M10`（同步协议稳定）**：
  - 完成 `ltf-sync-engine` / `ltf-sync-transport` 对接并冻结 `crates/protocol/`（`ltf-crypto`、`ltf-schema`、`ltf-sync-proto`）线协议与校验契约，按版本化包路径为 `LatteFly-Server` 复用铺平道路。
- **`M14`（全商店合规打包与 1.0 封板）**：
  - 完成 Windows（直装 + MSIX，AMD64+ARM64）、Linux（直装 + Snap + Flatpak，AMD64+ARM64）、macOS（Notarized DMG + MAS，ARM64 27+/26 + AMD64 截至 macOS 26 Tahoe）按架构版本矩阵打包、签名与沙箱权限声明合规实测验收。
- **1.0 后演进启动**：
  - 创建 `LatteFly/lattefly-server` 独立仓库并通过版本化包发布（或本地 SHA-256 clone + `path`）规范复用 `crates/protocol/`；
  - 开启鸿蒙路线独立 `Spike`，基于 1.0 稳定后的 Rust Core 实测评估社区 Flutter 鸿蒙分支与原生 ArkUI 薄壳方案。
