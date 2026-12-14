# `ltf-keyring`

- **所属层级**：`L2 infra`
- **职责边界**：硬件密钥包装（TPM/CNG、SE/Keychain、SecretService；unsafe 白名单）。
- **安全与代码约束**：属于受控 `unsafe` 白名单（仅允许经过审核的受控模块在附带 `// SAFETY:` 注释时使用，M1 骨架零 `unsafe`）。
- **依赖边界**：严格遵守 `docs/adr/adr-1-ffi-zero-copy-and-crate-layers.md` 定义的五层单向依赖金字塔与域内依赖规则。
- **M1 非目标**：当前仅提供可编译、可单测的最小工程骨架，不包含真实协议实现、复杂 Trait 或未验证第三方依赖。
