#!/usr/bin/env python3
"""scripts/check_workspace_governance.py 正负例自测套件（含端到端临时 Workspace 与元数据测试）。"""

from __future__ import annotations

import pathlib
import tempfile
import unittest

from check_workspace_governance import (
    check_metadata_dependencies,
    classify_crate_path,
    run_governance_checks,
)


def make_minimal_workspace(base: pathlib.Path) -> pathlib.Path:
    """在临时目录生成含代表性 L0/L2/L3/L4 Crate 的合法最小 Cargo Workspace。"""
    crates = [
        ("crates/foundation/ltf-types", "ltf-types", [], False, False),
        ("crates/foundation/ltf-mem", "ltf-mem", [], True, False),
        ("crates/infra/ltf-keyring", "ltf-keyring", [], True, False),
        ("crates/infra/ltf-vault", "ltf-vault", ["ltf-keyring"], False, False),
        ("crates/domains/remote/ltf-term-vt", "ltf-term-vt", [], False, False),
        ("crates/domains/remote/ltf-remote-ssh", "ltf-remote-ssh", ["ltf-term-vt"], False, False),
        ("crates/domains/db/ltf-db-core", "ltf-db-core", [], False, False),
        ("crates/domains/db/ltf-db-drv-rdbms", "ltf-db-drv-rdbms", ["ltf-db-core"], False, False),
        ("crates/domains/db/ltf-db-drv-spatial", "ltf-db-drv-spatial", ["ltf-db-core"], False, False),
        ("crates/app/ltf-runtime", "ltf-runtime", ["ltf-types"], False, False),
        ("crates/app/ltf-theme-spec", "ltf-theme-spec", [], False, False),
        ("crates/app/ltf-ffi", "ltf-ffi", ["ltf-runtime"], True, True),
    ]

    members_toml = "\n".join(f'    "{rel}",' for rel, *_ in crates)
    ws_deps = "\n".join(f'{name} = {{ path = "{rel}" }}' for rel, name, *_ in crates)
    (base / "Cargo.toml").write_text(
        f"""[workspace]
resolver = "2"
members = [
{members_toml}
]

[workspace.package]
version = "0.1.0"
edition = "2024"
license = "Apache-2.0"

[workspace.lints.rust]
unsafe_code = "deny"

[workspace.lints.clippy]
all = {{ level = "warn", priority = -1 }}
undocumented_unsafe_blocks = "deny"

[workspace.dependencies]
{ws_deps}
""",
        encoding="utf-8",
    )

    for rel, name, deps, is_whitelist, is_ffi in crates:
        crate_dir = base / rel
        (crate_dir / "src").mkdir(parents=True, exist_ok=True)
        extra_lib = '[lib]\ncrate-type = ["cdylib", "staticlib", "rlib"]\n\n' if is_ffi else ""
        deps_block = "\n".join(f"{d}.workspace = true" for d in deps)
        (crate_dir / "Cargo.toml").write_text(
            f"""[package]
name = "{name}"
version.workspace = true
edition.workspace = true
license.workspace = true

{extra_lib}[dependencies]
{deps_block}

[lints]
workspace = true
""",
            encoding="utf-8",
        )
        (crate_dir / "README.md").write_text(f"# {name}\n", encoding="utf-8")
        lib_prefix = "" if is_whitelist else "#![forbid(unsafe_code)]\n"
        (crate_dir / "src" / "lib.rs").write_text(
            f'{lib_prefix}pub const NAME: &str = "{name}";\n',
            encoding="utf-8",
        )

    return base


def build_placements(root: pathlib.Path):
    placements = {}
    for cargo_toml in sorted((root / "crates").rglob("Cargo.toml")):
        rel = cargo_toml.parent.relative_to(root).as_posix()
        p = classify_crate_path(rel)
        assert p is not None, rel
        placements[p.name] = p
    return placements


class WorkspaceGovernanceTests(unittest.TestCase):
    def test_valid_minimal_workspace_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_minimal_workspace(pathlib.Path(tmp))
            errors = run_governance_checks(root, check_git_index=False)
            self.assertEqual(errors, [])

    def test_blocks_reverse_layer_dependency(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_minimal_workspace(pathlib.Path(tmp))
            # 违规：L3 ltf-term-vt 逆向依赖 L4 ltf-theme-spec
            vt_cargo = root / "crates/domains/remote/ltf-term-vt/Cargo.toml"
            vt_cargo.write_text(
                vt_cargo.read_text(encoding="utf-8").replace(
                    "[dependencies]\n", "[dependencies]\nltf-theme-spec.workspace = true\n"
                ),
                encoding="utf-8",
            )
            errors = run_governance_checks(root, check_git_index=False)
            self.assertTrue(any("禁止跨层逆向依赖" in e and "ltf-term-vt" in e for e in errors), errors)

    def test_blocks_l3_cross_domain_dependency(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_minimal_workspace(pathlib.Path(tmp))
            ssh_cargo = root / "crates/domains/remote/ltf-remote-ssh/Cargo.toml"
            ssh_cargo.write_text(
                ssh_cargo.read_text(encoding="utf-8").replace(
                    "[dependencies]\n", "[dependencies]\nltf-db-core.workspace = true\n"
                ),
                encoding="utf-8",
            )
            errors = run_governance_checks(root, check_git_index=False)
            self.assertTrue(any("禁止 L3 跨业务域横向耦合" in e for e in errors), errors)

    def test_blocks_spatial_driver_depending_on_rdbms_driver(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_minimal_workspace(pathlib.Path(tmp))
            sp_cargo = root / "crates/domains/db/ltf-db-drv-spatial/Cargo.toml"
            sp_cargo.write_text(
                sp_cargo.read_text(encoding="utf-8").replace(
                    "[dependencies]\n", "[dependencies]\nltf-db-drv-rdbms.workspace = true\n"
                ),
                encoding="utf-8",
            )
            errors = run_governance_checks(root, check_git_index=False)
            self.assertTrue(any("ltf-db-drv-spatial -> ltf-db-drv-rdbms" in e for e in errors), errors)

    def test_blocks_missing_or_overridden_workspace_lints(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_minimal_workspace(pathlib.Path(tmp))
            platform_cargo = root / "crates/foundation/ltf-types/Cargo.toml"
            platform_cargo.write_text(
                platform_cargo.read_text(encoding="utf-8").replace(
                    "[lints]\nworkspace = true\n",
                    '[lints.rust]\nunsafe_code = "allow"\n',
                ),
                encoding="utf-8",
            )
            errors = run_governance_checks(root, check_git_index=False)
            self.assertTrue(any("[lints] workspace = true" in e for e in errors), errors)

    def test_blocks_unsafe_downgrade_in_tests_examples_benches_build(self) -> None:
        cases = [
            ("tests/it.rs", '#[allow(unsafe_code)]\n#[test]\nfn t() {}\n'),
            ("examples/ex.rs", '#[warn(rust::unsafe_code)]\nfn main() {}\n'),
            ("benches/bench.rs", '#![expect(unsafe_code)]\nfn main() {}\n'),
            ("build.rs", '#![cfg_attr(all(), allow(lint_x, unsafe_code))]\nfn main() {}\n'),
            ("src/bad.rs", "pub fn bad() { unsafe { } }\n"),
        ]
        for rel_file, content in cases:
            with self.subTest(rel_file=rel_file):
                with tempfile.TemporaryDirectory() as tmp:
                    root = make_minimal_workspace(pathlib.Path(tmp))
                    target = root / "crates/infra/ltf-vault" / rel_file
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(content, encoding="utf-8")
                    errors = run_governance_checks(root, metadata={}, check_git_index=False)
                    self.assertTrue(
                        any("ltf-vault" in e and ("降级 unsafe_code" in e or "使用了 unsafe" in e) for e in errors),
                        f"{rel_file}: {errors}",
                    )

    def test_blocks_missing_forbid_in_non_whitelist_crate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_minimal_workspace(pathlib.Path(tmp))
            lib_rs = root / "crates/infra/ltf-vault/src/lib.rs"
            lib_rs.write_text('pub const NAME: &str = "ltf-vault";\n', encoding="utf-8")
            errors = run_governance_checks(root, metadata={}, check_git_index=False)
            self.assertTrue(any("#![forbid(unsafe_code)]" in e for e in errors), errors)

    def test_ignores_unsafe_words_inside_comments_and_strings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_minimal_workspace(pathlib.Path(tmp))
            lib_rs = root / "crates/infra/ltf-vault/src/lib.rs"
            lib_rs.write_text(
                '''#![forbid(unsafe_code)]
// #[allow(unsafe_code)] unsafe { }
/* nested /* unsafe */ #[warn(unsafe_code)] */
pub const DOC: &str = "unsafe #[allow(unsafe_code)]";
pub const RAW: &str = r#"#[expect(unsafe_code)]"#;
''',
                encoding="utf-8",
            )
            errors = run_governance_checks(root, metadata={}, check_git_index=False)
            self.assertEqual(errors, [])

    def test_blocks_mod_rs_and_main_rs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_minimal_workspace(pathlib.Path(tmp))
            (root / "crates/foundation/ltf-types/src/sub").mkdir()
            (root / "crates/foundation/ltf-types/src/sub/mod.rs").write_text("", encoding="utf-8")
            (root / "crates/app/ltf-ffi/src/main.rs").write_text("fn main() {}\n", encoding="utf-8")
            errors = run_governance_checks(root, metadata={}, check_git_index=False)
            self.assertTrue(any("mod.rs" in e for e in errors), errors)
            self.assertTrue(any("src/main.rs" in e for e in errors), errors)

    def test_blocks_unapproved_native_bindings_in_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_minimal_workspace(pathlib.Path(tmp))
            placements = build_placements(root)
            synthetic_metadata = {
                "workspace_members": [],
                "packages": [
                    {"id": "ext-1", "name": "libsqlite3-sys", "links": "sqlite3", "dependencies": []},
                    {"id": "ext-2", "name": "cc", "links": None, "dependencies": []},
                    {"id": "ext-3", "name": "bindgen", "links": None, "dependencies": []},
                    {"id": "ext-4", "name": "custom-native", "links": "foo", "dependencies": []},
                    {"id": "ext-5", "name": "rustls", "links": None, "dependencies": []},
                ],
                "resolve": {"nodes": []},
            }
            errors = check_metadata_dependencies(synthetic_metadata, placements)
            self.assertTrue(any("libsqlite3-sys" in e and "links" in e for e in errors), errors)
            self.assertTrue(any("Crate cc" in e for e in errors), errors)
            self.assertTrue(any("Crate bindgen" in e for e in errors), errors)
            self.assertTrue(any("custom-native" in e and "links" in e for e in errors), errors)
            self.assertFalse(any("rustls" in e for e in errors), errors)

    def test_blocks_gitmodules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_minimal_workspace(pathlib.Path(tmp))
            (root / ".gitmodules").write_text("", encoding="utf-8")
            errors = run_governance_checks(root, metadata={}, check_git_index=False)
            self.assertTrue(any(".gitmodules" in e for e in errors), errors)

    def test_blocks_db_domain_reverse_and_cross_driver_dependencies(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_minimal_workspace(pathlib.Path(tmp))
            # 1. 驱动间横向依赖（经真实 cargo metadata 端到端校验）
            rdbms_cargo = root / "crates/domains/db/ltf-db-drv-rdbms/Cargo.toml"
            rdbms_cargo.write_text(
                rdbms_cargo.read_text(encoding="utf-8").replace(
                    "[dependencies]\n", "[dependencies]\nltf-db-drv-spatial.workspace = true\n"
                ),
                encoding="utf-8",
            )
            errors = run_governance_checks(root, check_git_index=False)
            self.assertTrue(
                any("ltf-db-drv-rdbms -> ltf-db-drv-spatial" in e for e in errors), errors
            )

            # 2. 域内反向依赖（避免 Cargo 自身先报环依赖错误，直接校验证件元数据检查）
            placements = build_placements(root)
            synthetic_metadata = {
                "workspace_members": ["ws-db-core"],
                "packages": [
                    {
                        "id": "ws-db-core",
                        "name": "ltf-db-core",
                        "links": None,
                        "dependencies": [{"name": "ltf-db-drv-rdbms"}],
                    }
                ],
                "resolve": {"nodes": []},
            }
            reverse_errors = check_metadata_dependencies(synthetic_metadata, placements)
            self.assertTrue(
                any("ltf-db-core -> ltf-db-drv-rdbms" in e for e in reverse_errors),
                reverse_errors,
            )

    def test_blocks_workspace_member_declaring_links(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_minimal_workspace(pathlib.Path(tmp))
            placements = build_placements(root)
            synthetic_metadata = {
                "workspace_members": ["ws-vault"],
                "packages": [
                    {"id": "ws-vault", "name": "ltf-vault", "links": "custom", "dependencies": []},
                ],
                "resolve": {"nodes": []},
            }
            errors = check_metadata_dependencies(synthetic_metadata, placements)
            self.assertTrue(any("ltf-vault" in e and "links" in e for e in errors), errors)

    def test_blocks_missing_undocumented_unsafe_blocks_lint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_minimal_workspace(pathlib.Path(tmp))
            root_cargo = root / "Cargo.toml"
            root_cargo.write_text(
                root_cargo.read_text(encoding="utf-8").replace(
                    'undocumented_unsafe_blocks = "deny"\n', ""
                ),
                encoding="utf-8",
            )
            errors = run_governance_checks(root, metadata={}, check_git_index=False)
            self.assertTrue(
                any("undocumented_unsafe_blocks" in e for e in errors), errors
            )


if __name__ == "__main__":
    unittest.main()
