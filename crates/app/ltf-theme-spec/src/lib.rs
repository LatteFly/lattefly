#![forbid(unsafe_code)]

//! `ltf-theme-spec` (L4 app): 主题包解析校验、LayoutMetrics 契约与终端调和色板规范。

/// Crate 标识名。
pub const CRATE_NAME: &str = "ltf-theme-spec";

/// Crate 所属架构层级标识。
pub const LAYER: &str = "L4 app";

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
