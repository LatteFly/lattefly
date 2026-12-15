#![forbid(unsafe_code)]

//! `ltf-vault` (L2 infra): 本地加密 Vault 与独立凭据中心（禁止自动扫描读取 ~/.ssh）。

/// Crate 标识名。
pub const CRATE_NAME: &str = "ltf-vault";

/// Crate 所属架构层级标识。
pub const LAYER: &str = "L2 infra";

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
