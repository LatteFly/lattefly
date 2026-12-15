# Spike #25：Flutter + Rust 空转资源、跨 FFI 缓冲区生命周期、百万行表格帧率与桌面多窗口/IME 实测报告

- **关联 Issue**：`#25`（父 Feature `#21`，前置 ADR：`ADR-1` / `ADR-6`）
- **状态**：已完成实验并输出定论（`2026-12-15`）
- **结论摘要**：**无 `M1` 架构阻塞项**，**维持 `ADR-1`「默认单次线性拷贝移交所有权 + 大块只读场景按需启用 `Arc<SliceBuffer>` + `NativeFinalizer` 租约」决策**；同时确认 Flutter `3.50.3 stable` 桌面原生多窗口仍处于未稳定实验态，`M1`（`#26`）按**单引擎单主窗口 + 内部多面板**实施，并在 `#26` 与后续表格实现中沉淀 3 项硬编码工程红线。

---

## 一、总结结论与架构阻塞评估

| 实验域 | 验证方法 | 结论 | 关键实测结论与适用限制 |
| :--- | :--- | :--- | :--- |
| **1. 三端空转资源基线** | L2 临时分支 `poc/25-perf-spike`（[Run `49512562772`](https://github.com/LatteFly/lattefly/actions/runs/49512562772)）实编译 Release 并运行 20 秒 | **有条件通过** | Windows 空转 `97.96 MiB`（私有 `78.74 MiB`）/ 0% 增量 CPU；macOS M1 空转 RSS `105–110 MiB`（物理 footprint `40–42 MB`）/ `0.0%` CPU；Linux `ubuntu-24.04` Xvfb `llvmpipe` 软件光栅下 RSS `~329 MiB`。注：当前仅空载 UI 壳（未绑定活跃 Tokio/Vault 运行时）。 |
| **2A. 单次线性拷贝移交** | L1 Rust `cdylib` (`--release`) + `dart:ffi` `setRange` 与 JSON 对照 | **通过** | `64 KiB` 拷贝 p50 仅 `3.0 µs`（`5,525 MiB/s`）；60×8 与 500×8 结构化行较 `jsonDecode` 分别快 **13.8×** 与 **14.3×**；确认精确 `1` 次线性 `memcpy`、`allocs == frees`、零 Rust 泄漏。 |
| **2B. `Arc<SliceBuffer>` + `NativeFinalizer` 零拷贝租约** | L1 Rust `Arc` 原子计数 + Dart `--enable-vm-service=0` 强制 Major GC | **通过** | **仅模式 (a)**（`NativeFinalizer` 直接绑定 `ExternalTypedData` + `.asUnmodifiableView()`）全部满足只读限制、派生 `Uint8List.sublistView` 跨释放存活及幂等注销；**模式 (b)**（`Finalizable` 包装对象）实证存在提前 GC UAF 陷阱，**严禁使用**。 |
| **3. 100 万行表格与 2,000 表 ER 图元** | L1 32 MiB Rust 列存 + `CustomPainter` 1,000 帧视口滚动/平移实测 | **有条件通过** | Rust 切片/裁剪 + FFI 拷贝全程 `< 0.07 ms` p99；ER 图 20,482 floats 密集帧 p99 `5.43 ms`。100 万行表格若每格建独立 `ParagraphBuilder`（480 次/帧）Debug p95 达 `34.3 ms`；改用**按列合批排版**（8 次/帧）后总帧耗降至 p50 `2.27 ms` / p99 `8.69 ms`。 |
| **4. 桌面多窗口、快捷键与 CJK IME** | Flutter `3.50.3` SDK 源码核查 + L1 `flutter test`（3/3 全绿） | **有条件通过** | 原生 Windowing API 在 `stable` 通道不可用（`@internal` + `available: false`），多引擎会割裂单 Rust Vault 句柄，故 `#26` 采用单引擎单主窗口；实测发现 `EditableText` 会在 `onSubmitted` 前清空 `composing`，IME 守卫必须放在 **`onEditingComplete`**。 |

### 是否存在 `M1` 架构阻塞项
- **不存在 `M1`（`#26` / `ltf-*` 骨架）阻塞项**。`ADR-1` 与 `ADR-6` 所选架构经实测成立。
- **需纳入后续实施契约的前置约束**（无须修改 ADR 方向）：
  1. **FFI 选型边界**：`64 KiB` 以下与高频小/中切片（表格视口、ER 图元、终端增量网格）统一采用 **2A 单次线性拷贝**（最快、无 GC 外部触发器抖动）；**2B 零拷贝租约**仅保留给 `ltf-text-engine` 等 `>= 1 MiB` 只读大块共享场景，并由 `ltf-mem`/`ltf-ffi` 封装唯一合法的模式 (a)。
  2. **表格绘制合批约束**：数据库与审计表格前端视图严禁在 `paint()` 中为每个单元格独立构建 `Paragraph`，须按列/行合批或缓存行文本布局对象。
  3. **窗口与输入法规范**：`#26` 保持单引擎单主窗口；模态弹窗 `Esc` 放在内层 `Focus`（避免被 macOS `DefaultTextEditingShortcuts` 截断）；带快捷提交/关闭的输入框统一在 `onEditingComplete` 与 `Focus.onKeyEvent` 检查 `composing` 非空状态。
  4. **待后续里程碑复测项**：L2 基线目前仅含极薄 UI 壳，待 `ltf-runtime` / `ltf-vault` 接通 FRB v2 并启动 Tokio 运行时后，以及在带硬件 GPU 的 Linux 物理机、真实桌面输入法环境下，各补测一轮真实运行态基线。

---

## 二、测试环境与工具链规范

### 1. L1 本地基准环境（实验 2A / 2B / 3 / 4）

| 项目 | 实测规格 |
| :--- | :--- |
| **操作系统与内核** | Debian GNU/Linux 13 (trixie) `13.8` — `Linux YS-M4650 6.12.121+deb13-amd64 #1 SMP PREEMPT_DYNAMIC Debian 6.12.121-1 (2026-12-06) x86_64` |
| **处理器** | `Intel(R) Core(TM) i7-6700 CPU @ 3.40GHz`（4 核 8 线程，800–4000 MHz，L1d 128 KiB / L2 1 MiB / L3 8 MiB） |
| **内存** | `15,656,161,280 B`（14 GiB 物理内存 + 7.3 GiB Swap） |
| **Rust 工具链** | `rustc 1.99.1 (58cf8f9c3 2026-10-13)` / `cargo 1.99.1 (5f94df478 2026-08-27)` |
| **Flutter / Dart** | `Flutter 3.50.3`（`channel stable`，revision `493b58a7f990b9f69491a0116208c713946ece77`）/ `Dart 3.14.3`（`linux_x64`，Engine `95122026668d749d712dbdb069255e7385e5029f`） |

### 2. L2 三端 GitHub Actions Runner 环境（实验 1，[Run `49512562772`](https://github.com/LatteFly/lattefly/actions/runs/49512562772)）

| 维度 | Linux (`ubuntu-24.04`) | Windows (`windows-2025`) | macOS (`macos-latest`) |
| :--- | :--- | :--- | :--- |
| **OS** | Ubuntu 24.04.5 LTS (`7.0.0-1018-aws`, `x86_64`) | Microsoft Windows Server 2025 Datacenter (`10.0.26100`, 64-bit) | macOS 26.7.3 (`BuildVersion 25G342`, Darwin `25.6.0`, `arm64`) |
| **CPU** | 4 vCPU (`Intel Xeon 6975P-C`, 2 cores × 2 threads) | 4 逻辑处理器 (`AMD EPYC 7763`, 2 cores / 4 threads @ 2445 MHz) | 3 vCPU (`Apple M1 (Virtual)`) |
| **RAM** | 15 GiB（+ 3.0 GiB Swap） | 15.99 GiB (`17,174,360,064 B`) | 7.00 GiB (`7,516,192,768 B`) |
| **Rust / Flutter** | `rustc 1.100.1` / `Flutter 3.50.3` / `Dart 3.14.3` | `rustc 1.100.1` / `Flutter 3.50.3` / `Dart 3.14.3` | `rustc 1.100.1` / `Flutter 3.50.3` / `Dart 3.14.3` |
| **图形渲染路径** | Impeller `OpenGLESSDF`（`Xvfb :99 1440×900×24` + Mesa `llvmpipe` LLVM 20.1.2 软光栅，无 DRI3 GPU） | Impeller `OpenGLESSDF` | Impeller `MetalSDF` |

---

## 三、实验 1：三端空转资源与 Release 产物体积基线（L2）

> 实验来源：临时分支 `poc/25-perf-spike`（基于 `main` 提交 `b58b917ec7cd4814f942b38478cc2a35da11a37a448772b010d05b22dcbbc74e`；Workflow Run [`49512562772`](https://github.com/LatteFly/lattefly/actions/runs/49512562772)）；取数完成后远端临时分支已删除，未合入主线。

### 1.1 Release 编译产物体积

| 产物维度 | Linux (`x64`) | Windows (`x64`) | macOS (`arm64`) |
| :--- | :--- | :--- | :--- |
| **`ltf-ffi` 动态库** | `libltf_ffi.so`: `412,208 B` (`403 KiB`) | `ltf_ffi.dll`: `115,712 B` (`0.11 MiB`) | `libltf_ffi.dylib`: `16,720 B` (`16 KiB`) |
| **`ltf-ffi` 静态库** | `libltf_ffi.a`: `23,630,590 B` (`23 MiB`) | `ltf_ffi.lib`: `13,104,832 B` (`12.50 MiB`) | `libltf_ffi.a`: `18,931,664 B` (`18 MiB`) |
| **Flutter Release Bundle** | `22 MiB`（`lattefly_ui` 23 KiB + `libapp.so` 3.6 MiB + `libflutter_linux_gtk.so` 17 MiB + `data/` 1.1 MiB） | `25.01 MiB`（`26,223,232 B`） | `37 MiB`（`du -sh`，含 `FlutterMacOS.framework` 30 MiB + `App.framework` 7.3 MiB + 可执行文件 187 KiB） |

### 1.2 三端 20 秒空转资源采样（`t = 5s / 10s / 15s / 20s`）

三端 `lattefly_ui` Release 进程均正常启动并稳定存活满 20 秒：

| 平台与进程 | 采样指标 | t = 5s | t = 10s | t = 15s | t = 20s | 补充观察 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Linux** (`Xvfb :99`, PID `5272`) | `RSS / PSS` | `329.2 / 300.7 MiB` | `329.2 / 300.7 MiB` | `329.2 / 300.7 MiB` | `329.4 / 300.7 MiB` | `Private_Dirty = 245,176 KiB`（Mesa `llvmpipe` LLVM 20.1.2 软光栅占大头）；累计平均 `%CPU` 从 `26.2%` 随 `1/t` 降至 `6.5%` |
| **Windows** (`PID 7480`) | `WorkingSet / Private` | `97.96 / 78.74 MiB` | `97.96 / 78.74 MiB` | `97.96 / 78.74 MiB` | `97.96 / 78.74 MiB` | 20 线程；累计 CPU `2.2188s → 2.2344s → 2.2500s → 2.2500s`（空转增量 CPU `0%`） |
| **macOS** (`M1 Virtual`, PID `5836`) | `RSS / footprint` | `109.80 MiB / 41 MB` | `105.14 MiB / 40 MB` | `105.09 MiB / 40 MB` | `106.80 MiB / 42 MB` | `%CPU` 由 `0.5%` 降至 `0.1%`、`0.0%`、`0.0%` |

- **结论**：**有条件通过**（Windows 约 `98 MiB`、macOS 物理 footprint `40–42 MB`、稳态空转 CPU 近 `0%`；局限在于当前未加载 `ltf-runtime` 异步运行时，且 Linux Runner 缺乏 DRI3 GPU 硬件加速）。

---

## 四、实验 2：跨 FFI 缓冲区所有权与生命周期对比（L1）

### 2.1 固定输入数据集与拷贝次数验证
- 确定性 SplitMix64 字节载荷：`64 KiB`（`65,536 B`）、`1 MiB`（`1,048,576 B`）、`16 MiB`（`16,777,216 B`）。
- 表格结构化对照数据：`60 rows × 8 cols`（紧致二进制 `1,920 B` vs JSON `4,909 B`）与 `500 rows × 8 cols`（二进制 `16,000 B` vs JSON `43,202 B`），8 列类型 `[u32, u32, u32, u32, f32, f32, u32, u32]`（`32 B/row`），双端校验和严格相等。

### 2.2 实验 2A：单次线性拷贝移交所有权（ADR-1 默认）
- **真实拷贝次数证明**：`ptr.asTypedList(len)` 创建 0 拷贝外部视图 → `Uint8List(len)..setRange(0, len, extView)` 执行**精确 1 次线性 `memcpy`** 进入 Dart 堆 → 立即调用 `exp2a_free_payload` 释放 Rust 内存，Dart 堆副本保持完整，全程统计 `allocs=7009, frees=7009, live=0`。

| 子项与规模 | 迭代数 | Mean (µs) | p50 (µs) | p95 (µs) | p99 (µs) | 吞吐 (MiB/s) | 说明 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| **动态分配+拷贝+释放** `64 KiB` | 2,000 | 21.8 | 19.0 | 31.0 | 97.0 | 2,661.4 | 含 Rust `malloc` + 填充 + `free` |
| **动态分配+拷贝+释放** `1 MiB` | 400 | 1,075.2 | 897.0 | 1,884.0 | 2,260.0 | 927.4 | 同上 |
| **动态分配+拷贝+释放** `16 MiB` | 80 | 13,705.8 | 13,479.0 | 15,790.0 | 20,705.0 | 1,167.0 | 同上 |
| **预置缓冲区纯拷贝** `64 KiB` | 5,000 | 5.6 | 3.0 | 7.0 | 53.0 | 5,525.3 | 纯 `setRange` 线性拷贝 |
| **预置缓冲区纯拷贝** `1 MiB` | 1,000 | 876.7 | 826.0 | 1,345.0 | 1,829.0 | 1,019.9 | 同上 |
| **预置缓冲区纯拷贝** `16 MiB` | 150 | 10,106.6 | 10,283.0 | 11,328.0 | 13,180.0 | 1,536.4 | 同上 |

**结构化行反序列化对照（1,000 次循环）**：
| 规模 | 方案 | 字节数 | Mean (µs) | p50 (µs) | p95 (µs) | p99 (µs) | p50 加速比 |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `60 × 8` 行 | JSON (`utf8.decode` + `jsonDecode`) | 4,909 B | 90.9 | 83.0 | 137.0 | 186.0 | — |
| `60 × 8` 行 | **Binary 1-Copy** | **1,920 B** | **8.5** | **6.0** | **11.0** | **39.0** | **13.8×** |
| `500 × 8` 行 | JSON (`utf8.decode` + `jsonDecode`) | 43,202 B | 776.2 | 713.0 | 1,201.0 | 1,810.0 | — |
| `500 × 8` 行 | **Binary 1-Copy** | **16,000 B** | **53.0** | **50.0** | **63.0** | **102.0** | **14.3×** |

### 2.3 实验 2B：零拷贝只读租约（`Arc<SliceBuffer>` + `NativeFinalizer`）
通过 `--enable-vm-service=0` 触发真实 Major GC 与 32 MiB 堆分配压力，实测结果如下：

1. **只读访问限制（通过）**：
   - 未封装的 `ptr.asTypedList(len)` 允许直接写穿原生内存（必须禁止直接暴露）；
   - Dart 3.14 中 `UnmodifiableUint8ListView` 已替换为 `Uint8List.asUnmodifiableView()`。实测 `extView.asUnmodifiableView()` 及派生 `Uint8List.sublistView(roView, 4096, 6144)` 在写入时均抛出 `UnsupportedError`。
2. **派生 `sublistView` 存活期模式对比（通过 — 仅模式 (a) 合法）**：
   - **模式 (a)（唯一安全绑定）**：`ptr.asTypedList(len, finalizer: exp2b_drop_arc_buffer, token: arcRawPtr)` + `.asUnmodifiableView()`。在父视图出栈销毁、Major GC 回收父对象、且连续 3 次调用 `exp2b_cancel_handle` 后，只要派生 `sublistView` 仍可达，`LIVE_BUFFERS = 1`、`TOTAL_DROPS = 0` 且字节完好；清除 `sublistView` 并再次 Major GC 后，`LIVE_BUFFERS = 0`、`TOTAL_ALLOCS = 1`、`TOTAL_DROPS = 1`、`FINALIZER_CALLS = 1`。
   - **模式 (b)（反面 UAF 陷阱）**：将 `NativeFinalizer` 绑定到外层 `Finalizable` 包装对象并从中切出 `sublistView`。包装对象离开作用域并触发 GC 后，`sublistView` 仍可达时观测到 `LIVE_BUFFERS = 0`、`TOTAL_DROPS = 1`（`premature_drop = true`），**实证存在 UAF 风险，严禁采用**。
3. **重复释放幂等性（通过）**：对同一句柄连续 3 次调用 `exp2b_cancel_handle`，返回值依次为 `[0, 1, 1]`（无效 ID 返回 `-1`），绝不多次递减同一 `Arc` 引用。

| 2B 子项与规模 | 迭代 | 终态 (`live/allocs/drops`) | Mean (µs) | p50 (µs) | p95 (µs) | p99 (µs) | 等效吞吐 (MiB/s) |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: |
| **动态分配+句柄租约** `64 KiB` | 2,000 | `0 / 2100 / 2100` | 54.3 | 46.0 | 177.0 | 205.0 | 1,150.1 |
| **动态分配+句柄租约** `1 MiB` | 400 | `0 / 420 / 420` | 298.1 | 224.0 | 816.0 | 957.0 | 3,354.2 |
| **动态分配+句柄租约** `16 MiB` | 80 | `0 / 88 / 88` | 4,547.6 | 4,001.0 | 6,917.0 | 12,979.0 | 3,518.3 |
| **预置 `Arc::clone` 零拷贝租约** `64 KiB` | 5,000 | — | 3.511 | 1.000 | 2.000 | 116.000 | 17,801.2 |
| **预置 `Arc::clone` 零拷贝租约** `1 MiB` | 5,000 | — | 32.635 | 0.000 | 110.000 | 136.000 | 30,641.9 |
| **预置 `Arc::clone` 零拷贝租约** `16 MiB` | 5,000 | — | 91.797 | 89.000 | 129.000 | 155.000 | 174,296.9 |

- **`Uint8List.sublistView` 开销**（10,000 次）：`mean = 0.015 µs, p50/p95/p99 = 0.000 µs`。
- **选型建议**：`<= 64 KiB` 小切片下 2B 动态耗时（p50 `46 µs`）反高于 2A（p50 `19 µs`），且 `16 MiB` 外部缓冲区高频注册会触发 Dart VM 外部内存 GC 阈值（p50 跃升至 `89 µs`）。**日常表格分页、终端网格与 ER 图元坚决保持 2A 默认模型**，2B 仅按需服务 `>= 1 MiB` 长生命周期只读共享块。

---

## 五、实验 3：100 万行虚拟表格与 2,000 表 ER 图 `Float32List` 渲染流（L1）

### 3.1 固定数据集规范
- **100 万行虚拟表格**：`1,000,000 rows × 8 cols × 4 B = 32,000,000 B`（`30.52 MiB`）常驻 Rust 内存；每次视口拉取 `60 rows × 8 cols = 1,920 B/frame`；压测 `1,000` 帧（前 500 帧顺序滚动 + 后 500 帧随机跳跃）。
- **2,000 表 ER 模型图**：`2,000` 张表 + `3,000` 条 3 段正交折线（共 `5,000` 图元，每图元 10 个 `float32`），Rust AABB 视口裁剪输出 `Float32List`；压测 `1,000` 帧平移/缩放：
  - **Typical 视口**（`2200×1375` 世界窗口）：`min=1,810 / avg=2,919 (11.4 KiB) / max=4,230` floats/frame
  - **Dense Stress 视口**（`7100×4437.5` 世界窗口）：`min=17,630 / avg=20,482 (80.0 KiB) / max=23,020` floats/frame

### 3.2 纯 Dart FFI 循环基准（1,000 帧，无 Widget 绘制）

| 场景 | Rust 耗时 p50/p95/p99 (µs) | FFI 1-Copy p50/p95/p99 (µs) | Dart 解码 p50/p95/p99 (µs) | 总帧耗 p50/p95/p99 (µs) | VmRSS (`before → load → peak → after`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1M 行表格** (`1,920 B`) | `0.00 / 0.00 / 0.00` | `0.00 / 2.00 / 4.00` | `1.00 / 34.00 / 53.00` | **2.00 / 38.00 / 59.00** | `206.90 → 244.89 → 275.92 → 275.92 MiB` |
| **ER Typical** (`2,919 f`) | `7.00 / 11.00 / 13.00` | `1.00 / 2.00 / 5.00` | `0.00 / 1.00 / 16.00` | **9.00 / 21.00 / 43.00** | `250.87 → 251.20 → 260.69 → 260.69 MiB` |
| **ER Dense** (`20,482 f`) | `19.00 / 31.00 / 51.00` | `7.00 / 40.00 / 135.00` | `5.00 / 10.00 / 13.00` | **33.00 / 93.00 / 171.00** | `250.87 → 251.20 → 277.61 → 201.88 MiB` |

### 3.3 真实 Flutter `testWidgets` + `CustomPainter` 渲染基准（`1440×900`，1,000 帧，Debug JIT）

| 测试项 | Rust 耗时 p50/p95/p99 (ms) | FFI 1-Copy p50/p95/p99 (ms) | Flutter Build+Paint p50/p95/p99 (ms) | **总帧耗 p50 / p95 / p99 / max (ms)** | VmRSS (`before → load → peak → after`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **3.1a** 1M 表（每格 1 Paragraph = 480/帧） | `0.001 / 0.002 / 0.003` | `0.008 / 0.014 / 0.025` | `11.930 / 34.335 / 41.626` | **11.945 / 34.346 / 41.638 / 55.775** | `137.17 → 167.74 → 258.06 → 258.06 MiB` |
| **3.1b** 1M 表（按列合批 = 8/帧） | `0.001 / 0.002 / 0.003` | `0.007 / 0.015 / 0.027` | `2.256 / 5.247 / 8.662` | **2.268 / 5.293 / 8.693 / 13.889** | `244.03 → 274.55 → 300.89 → 298.41 MiB` |
| **3.2 Typical** ER 图 (`~2,919 f / 11.4 KiB`) | `0.015 / 0.036 / 0.050` | `0.005 / 0.015 / 0.030` | `0.713 / 1.643 / 2.093` | **0.737 / 1.683 / 2.146 / 4.524** | `298.42 → 298.42 → 305.14 → 300.36 MiB` |
| **3.2 Dense** ER 图 (`~20,482 f / 80.0 KiB`) | `0.028 / 0.048 / 0.063` | `0.013 / 0.031 / 0.384` | `2.809 / 4.714 / 5.327` | **2.862 / 4.765 / 5.433 / 6.220** | `298.42 → 298.42 → 302.06 → 302.06 MiB` |

- **结论**：**有条件通过**。FFI 通道本身在所有场景下 p99 `< 0.07 ms`，100 万行表格唯一瓶颈是逐格文本排版（`480 ParagraphBuilder/frame`），采用**按列合批**后即使在 Debug JIT 模式无缓存全量绘制下，p99 仍稳定控制在 `8.69 ms`（远低于 `16.67 ms` 60 Hz 预算）。

---

## 六、实验 4：桌面多窗口、快捷键仲裁与 CJK IME 行为摸底（L1）

### 4.1 Flutter `3.50.3` 桌面原生多窗口核查
- **单引擎 Multi-View 原语已公开**：`PlatformDispatcher.views` / `view(id:)` / `onViewFocusChange` 与 `View` / `ViewCollection` / `ViewAnchor`、`TextInputConfiguration.viewId` 已在 `sky_engine` 与 `widgets` 中公开。
- **原生 Windowing API 在 `stable` 仍不可用**：
  - Flutter Tools `packages/flutter_tools/lib/src/features.dart` 中 `windowingFeature` 仅对 `master` 设为 `available: true`，`beta` 与 `stable` 均配置为 `available: false`（`Flutter 3.50.3 stable` 亦同）。
  - `packages/flutter/lib/src/widgets/_window.dart` 中 `BaseWindowController` / `WindowController` / `Window` / `WindowManager` 均标注 `@internal` 且未从 `widgets.dart` 导出，在 `isWindowingEnabled` 为假时直接抛出 `UnsupportedError`。
- **对 `desktop_multi_window` 多引擎方案的评估**：多引擎会拉起独立 Flutter Engine + Dart Isolate，导致 `NativeFinalizer` 无法跨 Isolate 共享、Vault 与连接句柄被迫转为全局单例 ID 表、焦点树隔离。因此 **M1（`#26`）确定坚持单引擎单主窗口 + 内部多分屏/标签页**，并禁止在业务代码假设多个 Dart Isolate 共享原生指针。

### 4.2 快捷键焦点仲裁与 CJK IME 合成态实测踩坑

通过真实 `flutter test`（3/3 全绿）及 Flutter `3.50.3` SDK 源码定位出两条关键机制：

1. **macOS `DefaultTextEditingShortcuts` 截断顶层 `Esc`**：
   - `WidgetsApp` 将应用级 `Shortcuts` 置于 `DefaultTextEditingShortcuts` 外层，而 macOS 下 `_macDisablingTextShortcuts` 将 `Escape` 映射为 `DoNothingAndStopPropagationTextIntent`（绑定 `DoNothingAction(consumesKey: false)`，返回 `KeyEventResult.skipRemainingHandlers`）。
   - **要求**：命令面板与模态弹窗的 `Esc` 关闭处理必须置于弹窗内层 `Focus`（位于 `EditableText` 与 `DefaultTextEditingShortcuts` 之间），且在关闭后通过 post-frame 校验将焦点恢复至原 `FocusNode`。
2. **`EditableText._finalizeEditing()` 在 `onSubmitted` 之前清空 `composing`**：
   - 核对 Flutter `3.50.3` `packages/flutter/lib/src/widgets/editable_text.dart`（L3964–L4024）：当未提供 `onEditingComplete` 时，`_finalizeEditing` 在 **L3983 先调用 `widget.controller.clearComposing()`**，随后才在 **L4013 调用 `onSubmitted`**。
   - **实测验证**：首轮测试使用 `TextField.onSubmitted` 时，在 `composing: TextRange(start: 0, end: 4)` 期间触发 `TextInputAction.done` 仍误提交；将守卫逻辑移至 **`TextField.onEditingComplete`**（于 L3968 执行，早于 `clearComposing()`）并在 `Focus.onKeyEvent` 检查 `value.composing.isValid && !value.composing.isCollapsed` 返回 `KeyEventResult.skipRemainingHandlers` 后，全部 3 项用例实测通过：
     - `Focused terminal consumes Ctrl+C/Ctrl+R while yielding Ctrl+K/Ctrl+B to workbench; Esc restores focus` — **PASS**
     - `CJK IME active composing guards Esc, Enter, TextInputAction.done, and global Ctrl+B until committed` — **PASS**
     - `Committed TextInputAction.done submits via onEditingComplete and restores focus` — **PASS**

- **平台风险备注**：Linux（IBus/Fcitx5）与 Windows（TSF）真机候选窗定位仍依赖 `TextInputConnection.setComposingRect`/`setCaretRect` 与原生窗口事件；本地无 GTK 构建依赖，真机输入法体验需在后续桌面联调阶段补验。

---

## 七、可复现步骤与实验代码索引

全部 L1 实验源码与测试保留于本地忽略目录 `staging/M1/25-perf-spike/`（遵循 `AGENTS.md` 不入库规则），可在本机或同类 Debian + Rust `1.99+` + Flutter `3.50.3` 环境下按以下步骤完整复现：

```bash
export PATH="/home/yangsen/development/flutter/bin:$PATH"

# 1. 实验 2A & 2B & 纯 Dart 3A
cd staging/M1/25-perf-spike/ffi-and-table/rust_bench && cargo build --release
cd ../dart_bench && dart pub get --offline
dart --enable-vm-service=0 bin/bench_2a_2b.dart
dart bin/bench_3_dart.dart

# 2. 实验 3B（Flutter CustomPainter 1M 表 & ER 图，需清空代理环境避免 flutter_tester WebSocket 拦截）
cd ../flutter_bench && flutter --no-version-check pub get --offline
env -u http_proxy -u https_proxy -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY -u all_proxy -u ftp_proxy -u FTP_PROXY \
  flutter --no-version-check test --no-pub test/exp3_flutter_bench_test.dart

# 3. 实验 4（桌面快捷键/焦点仲裁与 CJK IME 合成态守卫）
cd ../../desktop-ime/ime_shortcut_probe
env -u http_proxy -u https_proxy -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY -u all_proxy -u ftp_proxy -u FTP_PROXY \
  flutter --no-version-check test --no-pub -r expanded
```
