# `ltf-db-drv-spatial`

- **所属层级**：`L3 domains/db`
- **职责边界**：纯 Rust 空间数据库驱动簇（仅依赖 ltf-db-core，严禁直连 rdbms 驱动）。
- **安全与代码约束**：非 `unsafe` 白名单 Crate：全编译目标禁止出现 `unsafe` 或任何 `unsafe_code` 降级属性。
- **依赖边界**：严格遵守 `docs/adr/adr-1-ffi-zero-copy-and-crate-layers.md` 定义的五层单向依赖金字塔与域内依赖规则。
- **M1 非目标**：当前仅提供可编译、可单测的最小工程骨架，不包含真实协议实现、复杂 Trait 或未验证第三方依赖。
