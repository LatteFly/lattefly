#!/usr/bin/env python3
"""LatteFly 全仓 Rust Workspace 架构分层、unsafe 门禁与原生绑定校验脚本。

依据 ADR-1、ADR-3、ADR-5 执行以下硬门禁：
1. crates/ 五层目录边界、命名一致性、禁用 mod.rs、库 Crate 禁用 src/main.rs、ltf-ffi crate-type；
2. 根 [workspace.lints.rust] unsafe_code = "deny" 与全部成员 [lints] workspace = true 继承；
3. 非白名单 Crate（除 ltf-mem / ltf-keyring / ltf-ffi）在全部编译目标禁止降级或使用 unsafe；
4. 基于 cargo metadata 的五层单向依赖 DAG、L3 域隔离及 DB 域内依赖红线；
5. 基于 cargo metadata 拦截未白名单 links != null、*-sys、cc/bindgen 等原生绑定；
6. 禁止 .gitmodules / 160000 Git Submodule（防止 SHA-1 混挂）。
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from typing import Any

LAYER_ORDER = {
    "foundation": 0,
    "protocol": 1,
    "infra": 2,
    "domains": 3,
    "app": 4,
}

UNSAFE_WHITELIST = frozenset({"ltf-mem", "ltf-keyring", "ltf-ffi"})
NATIVE_BINDING_WHITELIST: frozenset[str] = frozenset()
FORBIDDEN_BUILD_TOOLS = frozenset({"cc", "bindgen", "cmake", "pkg-config", "nasm-rs"})

UNSAFE_KEYWORD_RE = re.compile(r"\bunsafe\b")
FORBID_UNSAFE_RE = re.compile(
    r"#!\s*\[\s*forbid\s*\(\s*(?:rust\s*::\s*)?unsafe_code\s*\)\s*\]"
)
LINT_LEVEL_START_RE = re.compile(r"\b(allow|warn|expect)\s*\(")
UNSAFE_CODE_TOKEN_RE = re.compile(r"(?:\brust\s*::\s*)?\bunsafe_code\b")
RAW_STRING_START_RE = re.compile(r'(?:br|cr|r)(#*)(")')

DB_DOMAIN_ALLOWED_DEPS: dict[str, frozenset[str]] = {
    "ltf-db-core": frozenset(),
    "ltf-db-sql": frozenset({"ltf-db-core"}),
    "ltf-db-spatial": frozenset({"ltf-db-core"}),
    "ltf-db-drv-rdbms": frozenset({"ltf-db-core", "ltf-db-sql"}),
    "ltf-db-drv-nosql": frozenset({"ltf-db-core", "ltf-db-sql"}),
    "ltf-db-drv-spatial": frozenset({"ltf-db-core", "ltf-db-sql", "ltf-db-spatial"}),
    "ltf-db-drv-native": frozenset({"ltf-db-core", "ltf-db-sql", "ltf-db-spatial"}),
}


@dataclass(frozen=True)
class CratePlacement:
    name: str
    rel_path: str
    layer: int
    layer_name: str
    domain: str | None


def strip_rust_comments_and_strings(source: str) -> str:
    """剥离 Rust 注释与字符串/字符字面量，保留属性与关键字结构。"""
    out: list[str] = []
    n = len(source)
    i = 0
    block_depth = 0

    while i < n:
        ch = source[i]
        nxt = source[i + 1] if i + 1 < n else ""

        if block_depth > 0:
            if ch == "/" and nxt == "*":
                block_depth += 1
                i += 2
            elif ch == "*" and nxt == "/":
                block_depth -= 1
                i += 2
            else:
                if ch == "\n":
                    out.append("\n")
                i += 1
            continue

        # 行注释
        if ch == "/" and nxt == "/":
            i += 2
            while i < n and source[i] != "\n":
                i += 1
            continue

        # 块注释（支持嵌套）
        if ch == "/" and nxt == "*":
            block_depth = 1
            i += 2
            continue

        # 原始字符串 r"..." / r#"..."# / br#"..."# / cr#"..."#
        raw_match = RAW_STRING_START_RE.match(source, i)
        if raw_match and (i == 0 or not (source[i - 1].isalnum() or source[i - 1] == "_")):
            hashes = raw_match.group(1)
            end_marker = '"' + hashes
            i = raw_match.end()
            out.append('" "')
            end_pos = source.find(end_marker, i)
            if end_pos == -1:
                break
            i = end_pos + len(end_marker)
            continue

        # 普通字符串 "..." 或 b"..." / c"..."
        if ch == '"' or (
            ch in ("b", "c")
            and nxt == '"'
            and (i == 0 or not (source[i - 1].isalnum() or source[i - 1] == "_"))
        ):
            if ch != '"':
                i += 1
            i += 1
            out.append('" "')
            while i < n:
                if source[i] == "\\":
                    i += 2
                    continue
                if source[i] == '"':
                    i += 1
                    break
                i += 1
            continue

        # 字符字面量 'a' / '\n' / b'a'，注意区分生命周期 'a
        if ch == "'" or (
            ch == "b"
            and nxt == "'"
            and (i == 0 or not (source[i - 1].isalnum() or source[i - 1] == "_"))
        ):
            j = i + 2 if ch == "b" else i + 1
            if j < n and source[j] == "\\":
                k = j + 2
                while k < n and k < j + 12 and source[k] not in ("'", "\n"):
                    k += 1
                if k < n and source[k] == "'":
                    out.append("' '")
                    i = k + 1
                    continue
            elif j + 1 < n and source[j] != "'" and source[j] != "\n" and source[j + 1] == "'":
                out.append("' '")
                i = j + 2
                continue

        out.append(ch)
        i += 1

    return "".join(out)


def find_unsafe_code_downgrades(stripped_code: str) -> list[str]:
    """检测剥离注释与字面量后的代码中是否存在 allow/warn/expect(... unsafe_code ...) 写法。"""
    hits: list[str] = []
    for match in LINT_LEVEL_START_RE.finditer(stripped_code):
        level = match.group(1)
        pos = match.end()
        depth = 1
        end = pos
        while end < len(stripped_code) and depth > 0:
            c = stripped_code[end]
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
            end += 1
        inner = stripped_code[pos : end - 1 if depth == 0 else end]
        if UNSAFE_CODE_TOKEN_RE.search(inner):
            hits.append(f"{level}({inner.strip()})")
    return hits


def classify_crate_path(rel_posix: str) -> CratePlacement | None:
    parts = pathlib.PurePosixPath(rel_posix).parts
    if len(parts) < 3 or parts[0] != "crates":
        return None
    layer_name = parts[1]
    if layer_name not in LAYER_ORDER:
        return None
    if layer_name == "domains":
        if len(parts) != 4:
            return None
        domain = parts[2]
        crate_dir = parts[3]
    else:
        if len(parts) != 3:
            return None
        domain = None
        crate_dir = parts[2]
    if not crate_dir.startswith("ltf-"):
        return None
    return CratePlacement(
        name=crate_dir,
        rel_path=rel_posix,
        layer=LAYER_ORDER[layer_name],
        layer_name=layer_name,
        domain=domain,
    )


def load_toml(path: pathlib.Path) -> dict[str, Any]:
    with path.open("rb") as f:
        return tomllib.load(f)


def check_submodules(root: pathlib.Path, check_git_index: bool = True) -> list[str]:
    errors: list[str] = []
    if (root / ".gitmodules").exists():
        errors.append("禁止存在 .gitmodules：本仓为 SHA-256 仓库，严禁混挂 Git Submodule")
    if check_git_index and (root / ".git").exists():
        try:
            stage_out = subprocess.check_output(
                ["git", "-C", str(root), "ls-files", "--stage"],
                text=True,
                stderr=subprocess.DEVNULL,
            )
            for line in stage_out.splitlines():
                if line.startswith("160000 "):
                    errors.append(f"Git 索引包含禁用的 160000 gitlink 子模块条目: {line}")
        except subprocess.CalledProcessError as exc:
            errors.append(f"无法检查 Git 索引中的子模块条目: {exc}")
    return errors


def check_workspace_layout_and_lints(root: pathlib.Path) -> tuple[list[str], dict[str, CratePlacement]]:
    errors: list[str] = []
    placements: dict[str, CratePlacement] = {}

    root_cargo_path = root / "Cargo.toml"
    if not root_cargo_path.is_file():
        return ["根目录缺少 Cargo.toml"], placements

    root_cargo = load_toml(root_cargo_path)
    ws = root_cargo.get("workspace")
    if not isinstance(ws, dict):
        return ["根 Cargo.toml 缺少 [workspace] 配置"], placements

    # 校验根 workspace.lints.rust.unsafe_code = "deny" 及 clippy.undocumented_unsafe_blocks = "deny"
    ws_unsafe = (
        ws.get("lints", {})
        .get("rust", {})
        .get("unsafe_code")
    )
    if ws_unsafe != "deny":
        errors.append(
            f'根 Cargo.toml 必须设置 [workspace.lints.rust] unsafe_code = "deny"（当前: {ws_unsafe!r}）'
        )
    ws_undoc_unsafe = (
        ws.get("lints", {})
        .get("clippy", {})
        .get("undocumented_unsafe_blocks")
    )
    if ws_undoc_unsafe != "deny":
        errors.append(
            f'根 Cargo.toml 必须设置 [workspace.lints.clippy] undocumented_unsafe_blocks = "deny"（当前: {ws_undoc_unsafe!r}）'
        )

    members = ws.get("members", [])
    if not isinstance(members, list) or not members:
        errors.append("根 Cargo.toml [workspace].members 不能为空")
        return errors, placements

    # 检查 crates/ 下所有 Cargo.toml 均已纳入 workspace.members 且无非法目录
    crates_root = root / "crates"
    if not crates_root.is_dir():
        errors.append("缺少 crates/ 目录")
        return errors, placements

    discovered_rel_paths = sorted(
        p.parent.relative_to(root).as_posix()
        for p in crates_root.rglob("Cargo.toml")
        if "target" not in p.parts
    )
    member_set = set(members)
    for rel in discovered_rel_paths:
        if rel not in member_set:
            errors.append(f"crates/ 下发现未纳入 [workspace].members 的目录: {rel}")

    # 禁止 crates/ 下任何位置出现 mod.rs
    for mod_rs in sorted(crates_root.rglob("mod.rs")):
        if "target" not in mod_rs.parts:
            errors.append(f"禁用旧式 mod.rs，请改用 <module>.rs + <module>/：{mod_rs.relative_to(root)}")

    for rel in members:
        rel_norm = pathlib.PurePosixPath(rel).as_posix()
        crate_dir = root / rel_norm
        placement = classify_crate_path(rel_norm)
        if placement is None:
            errors.append(
                f"Workspace 成员路径不符合五层目录红线（crates/{{foundation,protocol,infra,domains/<domain>,app}}/ltf-*）: {rel_norm}"
            )
            continue

        manifest_path = crate_dir / "Cargo.toml"
        if not manifest_path.is_file():
            errors.append(f"缺少 Crate 清单文件: {rel_norm}/Cargo.toml")
            continue

        manifest = load_toml(manifest_path)
        pkg = manifest.get("package", {})
        pkg_name = pkg.get("name")
        if pkg_name != placement.name:
            errors.append(
                f"{rel_norm}/Cargo.toml package.name ({pkg_name!r}) 与目录名 ({placement.name!r}) 不一致"
            )
            continue

        if pkg_name in placements:
            errors.append(f"检测到重复的 Crate 名称: {pkg_name}")
            continue
        placements[pkg_name] = placement

        # 校验必须显式继承 workspace lints，且不得覆盖或降级 unsafe_code
        lints_cfg = manifest.get("lints")
        if lints_cfg != {"workspace": True}:
            errors.append(
                f"{rel_norm}/Cargo.toml 必须严格设置 [lints] workspace = true（禁止成员级覆盖或遗漏，当前: {lints_cfg!r}）"
            )

        # 校验标准骨架基础文件
        if not (crate_dir / "README.md").is_file():
            errors.append(f"{rel_norm} 缺少 README.md")
        lib_rs = crate_dir / "src" / "lib.rs"
        if not lib_rs.is_file():
            errors.append(f"{rel_norm} 缺少 src/lib.rs")
        if (crate_dir / "src" / "main.rs").is_file():
            errors.append(f"库 Crate {rel_norm} 严禁创建 src/main.rs（ADR-1 约束）")

        # 校验 ltf-ffi crate-type
        if pkg_name == "ltf-ffi":
            crate_types = set(manifest.get("lib", {}).get("crate-type", []))
            required_types = {"cdylib", "staticlib", "rlib"}
            if not required_types.issubset(crate_types):
                errors.append(
                    f"ltf-ffi [lib].crate-type 必须包含 {sorted(required_types)}（当前: {sorted(crate_types)}）"
                )

        # 校验全部编译目标（src/、tests/、examples/、benches/、build.rs）unsafe 规则
        is_whitelist = pkg_name in UNSAFE_WHITELIST
        if not is_whitelist and lib_rs.is_file():
            stripped_lib = strip_rust_comments_and_strings(lib_rs.read_text(encoding="utf-8"))
            if not FORBID_UNSAFE_RE.search(stripped_lib):
                errors.append(
                    f"非白名单 Crate {pkg_name} ({rel_norm}/src/lib.rs) 必须声明 #![forbid(unsafe_code)]"
                )

        if not is_whitelist:
            rs_files = sorted(
                p for p in crate_dir.rglob("*.rs") if "target" not in p.parts
            )
            for rs_file in rs_files:
                stripped = strip_rust_comments_and_strings(rs_file.read_text(encoding="utf-8"))
                downgrades = find_unsafe_code_downgrades(stripped)
                if downgrades:
                    errors.append(
                        f"非白名单 Crate {pkg_name} 在 {rs_file.relative_to(root)} 试图降级 unsafe_code: {downgrades}"
                    )
                if UNSAFE_KEYWORD_RE.search(stripped):
                    errors.append(
                        f"非白名单 Crate {pkg_name} 在 {rs_file.relative_to(root)} 使用了 unsafe 关键字"
                    )

    return errors, placements


def check_metadata_dependencies(
    metadata: dict[str, Any],
    placements: dict[str, CratePlacement],
) -> list[str]:
    errors: list[str] = []
    packages = metadata.get("packages", [])
    ws_member_ids = set(metadata.get("workspace_members", []))
    by_id = {pkg["id"]: pkg for pkg in packages}

    # 1. 原生绑定拦截（所有非白名单包均禁止 links != null；非 workspace 包额外拦截 *-sys 与构建工具）
    for pkg in packages:
        name = pkg["name"]
        if name in NATIVE_BINDING_WHITELIST:
            continue
        links = pkg.get("links")
        if links is not None:
            errors.append(
                f"拦截未白名单原生绑定 Crate {name} (links = {links!r})"
            )
        if pkg["id"] in ws_member_ids or name in placements:
            continue
        if name.endswith("-sys") or name in FORBIDDEN_BUILD_TOOLS:
            errors.append(
                f"拦截未白名单原生系统/构建依赖 Crate {name}（违反 ADR-1/ADR-5 Pure Rust 红线）"
            )

    # 2. 五层单向依赖、L3 域隔离与 DB 域内依赖红线
    # 同时检查 package["dependencies"]（即使在 --no-deps 或手写测试下也能覆盖 dev/build/normal 依赖）
    # 以及 resolve.nodes（若存在）
    for pkg in packages:
        src_name = pkg["name"]
        if src_name not in placements:
            continue
        src = placements[src_name]
        dep_names: set[str] = set()
        for dep in pkg.get("dependencies", []):
            if dep.get("name") in placements:
                dep_names.add(dep["name"])

        resolve = metadata.get("resolve") or {}
        for node in resolve.get("nodes", []):
            if node.get("id") == pkg["id"]:
                for dep_ref in node.get("deps", []):
                    target_pkg = by_id.get(dep_ref.get("pkg"))
                    if target_pkg and target_pkg["name"] in placements:
                        dep_names.add(target_pkg["name"])

        for dep_name in sorted(dep_names):
            dst = placements[dep_name]
            if dst.name == src.name:
                continue
            if dst.layer > src.layer:
                errors.append(
                    f"禁止跨层逆向依赖: {src.name} ({src.layer_name}) -> {dst.name} ({dst.layer_name})"
                )
            if src.layer == 3 and dst.layer == 3 and src.domain != dst.domain:
                errors.append(
                    f"禁止 L3 跨业务域横向耦合: {src.name} (domains/{src.domain}) -> {dst.name} (domains/{dst.domain})"
                )
            if src.domain == "db" and dst.domain == "db":
                if src.name == "ltf-db-drv-spatial" and dst.name == "ltf-db-drv-rdbms":
                    errors.append(
                        "禁止空间驱动直接依赖关系型驱动 (ltf-db-drv-spatial -> ltf-db-drv-rdbms)，请改经 ltf-db-core 能力抽象或由 L4 编排（ADR-5）"
                    )
                elif (
                    src.name in DB_DOMAIN_ALLOWED_DEPS
                    and dst.name not in DB_DOMAIN_ALLOWED_DEPS[src.name]
                ):
                    errors.append(
                        f"禁止数据库域内违规依赖 ({src.name} -> {dst.name})，仅允许单向依赖 {sorted(DB_DOMAIN_ALLOWED_DEPS[src.name])}（ADR-5）"
                    )

    return errors


def load_cargo_metadata(root: pathlib.Path) -> dict[str, Any]:
    out = subprocess.check_output(
        ["cargo", "metadata", "--format-version", "1", "--manifest-path", str(root / "Cargo.toml")],
        text=True,
    )
    return json.loads(out)


def run_governance_checks(
    root: pathlib.Path,
    metadata: dict[str, Any] | None = None,
    check_git_index: bool = True,
) -> list[str]:
    errors: list[str] = []
    errors.extend(check_submodules(root, check_git_index=check_git_index))
    layout_errors, placements = check_workspace_layout_and_lints(root)
    errors.extend(layout_errors)
    if metadata is None and placements:
        metadata = load_cargo_metadata(root)
    if metadata is not None:
        errors.extend(check_metadata_dependencies(metadata, placements))
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="校验 LatteFly Workspace 分层、unsafe 与原生依赖门禁")
    parser.add_argument("--root", type=pathlib.Path, default=pathlib.Path.cwd(), help="仓库根目录")
    parser.add_argument("--metadata-json", type=pathlib.Path, help="可选：外部提供的 cargo metadata JSON 文件")
    args = parser.parse_args(argv)

    metadata = None
    if args.metadata_json is not None:
        metadata = json.loads(args.metadata_json.read_text(encoding="utf-8"))

    errors = run_governance_checks(args.root.resolve(), metadata=metadata)
    if errors:
        print("Workspace governance gate FAILED:", file=sys.stderr)
        for idx, err in enumerate(errors, 1):
            print(f"  {idx}. {err}", file=sys.stderr)
        return 1

    print("OK: All workspace governance gates passed (layers, lints, unsafe, native bindings, submodules).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
