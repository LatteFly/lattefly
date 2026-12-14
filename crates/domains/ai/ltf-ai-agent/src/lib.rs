#![forbid(unsafe_code)]

//! `ltf-ai-agent` (L3 domains/ai): 云端与本地 LLM 适配及笔记记忆闭环。

/// Crate 标识名。
pub const CRATE_NAME: &str = "ltf-ai-agent";

/// Crate 所属架构层级标识。
pub const LAYER: &str = "L3 domains/ai";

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
