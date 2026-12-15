//! `ltf-mem` (L0 foundation): zeroize 敏感内存容器、mmap 分块缓冲与切片原语（unsafe 白名单）。
//!
//! 处于受控 `unsafe` 白名单，继承 Workspace `unsafe_code = "deny"`。

/// Crate 标识名。
pub const CRATE_NAME: &str = "ltf-mem";

/// Crate 所属架构层级标识。
pub const LAYER: &str = "L0 foundation";

/// 返回 Crate 最小身份元数据 `(name, layer)`，用于 M1 骨架联通性验证。
#[must_use]
pub const fn identity() -> (&'static str, &'static str) {
    (CRATE_NAME, LAYER)
}

#[cfg(test)]
mod tests {
    use super::{CRATE_NAME, LAYER, identity};

    #[test]
    fn identity_matches_expected_crate_and_layer() {
        assert_eq!(identity(), (CRATE_NAME, LAYER));
        assert!(CRATE_NAME.starts_with("ltf-"));
    }
}
