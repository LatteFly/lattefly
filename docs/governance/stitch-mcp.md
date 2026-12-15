# 项目级 Google Stitch MCP

本仓库为五种 AI 工具提供同一套 Stitch MCP stdio 入口。所有工具都调用 `scripts/stitch_mcp.mjs`，由启动器固定使用 `@google/stitch@0.14.1`，后端连接 Google 托管的 `https://stitch.googleapis.com/mcp`。

## 凭据

凭据不进入 Git。启动器按以下顺序读取：

1. 当前进程环境变量；进程值优先。首选变量名为 `APIKEY_STITCH`。
2. `$XDG_CONFIG_HOME/lattefly/stitch.env`，未设置 XDG 目录时为 `~/.config/lattefly/stitch.env`。
3. 可用 `LATTEFLY_STITCH_ENV` 指定其他用户级文件路径。

启动器将 `APIKEY_STITCH` 映射为官方 MCP 所需的 `STITCH_API_KEY`。兼容旧的 `STITCH_API_KEY`；两者同时存在时，`APIKEY_STITCH` 优先。

文件示例（不要在仓库中创建此文件）：

```bash
APIKEY_STITCH='你的密钥'
```

凭据文件放在仓库外，并限制为仅当前用户可读写：

```bash
chmod 600 ~/.config/lattefly/stitch.env
git check-ignore -v .env
```

如果文件已存在但 `APIKEY_STITCH` 为空，需要先在 Stitch 的 Settings → API Keys 创建密钥，再写入该用户级文件。不要粘贴到 Issue、PR 或聊天中。

也支持 `STITCH_API_KEY`、`STITCH_ACCESS_TOKEN`、`GOOGLE_CLOUD_PROJECT` 和 `STITCH_PROJECT_ID`。OAuth Access Token 会过期；需要自动续期时，使用 Google Cloud / gcloud ADC 获取新 Token 后更新用户级配置。API Key 与 Access Token 至少设置一个。

如果网络需要代理，可在用户级文件设置 `LATTEFLY_MCP_PROXY`。启动器在尚未设置 `HTTPS_PROXY` / `https_proxy` 时将其作为 HTTP/HTTPS 代理，并设置 `NODE_USE_ENV_PROXY=1`。该 Node 内置代理开关要求 Node.js 24 或更高版本；仅设置 `HTTPS_PROXY` 对当前官方 MCP 不生效。代理地址属于本机环境，不写入仓库配置。

## 各工具配置

均从仓库根目录启动。相对路径以项目根目录为工作目录。

| 工具 | 项目级配置 | 加载方式 |
| --- | --- | --- |
| Claude Code | `.mcp.json` | 首次提示时批准项目 MCP；用 `/mcp` 查看连接 |
| agy / Antigravity CLI | `.agents/mcp_config.json` | `agy mcp list`。当前安装的 agy 1.5.16 只管理用户级 `mcp_config.json`，项目文件用于保留仓库契约；本机已通过 `agy mcp add stitch node <仓库绝对路径>/scripts/stitch_mcp.mjs` 注册用户级入口 |
| Codex | `.codex/config.toml` | 将仓库标记为受信任项目；用 `codex mcp list` 检查。旧版本可能读取用户级 `~/.codex/config.toml` 中的 `[mcp_servers.stitch]` |
| OpenCode | `.opencode/opencode.json` | `opencode mcp list`。配置显式传递 `HOME`、`XDG_CONFIG_HOME` 与 `LATTEFLY_STITCH_ENV`，避免 MCP 子进程丢失用户级配置路径 |
| ZCode | `.zcode/config.json` | 在 Workspace MCP 页面信任项目配置；用 `zcode mcp list` 检查 |

Codex 的本地命令配置不含密钥；如使用官方远程 HTTP 方式，认证头必须引用环境变量名，不能填写密钥值。

## 验证

```bash
# 语法与文件解析
node --check scripts/stitch_mcp.mjs
python3 -m json.tool .mcp.json >/dev/null
python3 -m json.tool .agents/mcp_config.json >/dev/null
python3 -m json.tool .opencode/opencode.json >/dev/null
python3 -m json.tool .zcode/config.json >/dev/null

# Claude Code 连接与工具清单
claude mcp get stitch
```

首次运行 `npx` 需要访问 npm registry，并会缓存固定版本的官方包。通过 `npx @google/stitch` 启动时使用 `mcp start` 子命令，而不是包提供的 `stitch-mcp` bin 名。连接失败时先检查：工作目录是否为仓库根目录、Node.js 是否不低于 20、用户级凭据文件是否存在且权限为 `600`、网络是否能访问 Google Stitch。

## 能力边界

官方 MCP 当前实际暴露 7 个工具：`stitch_find`、`stitch_get`、`stitch_create`、`stitch_delete`、`stitch_edit`、`stitch_generate`、`stitch_url`。它不提供 Pin / finalize 工具。#32 要求的 Pin 定稿仍需在 Stitch 网页端完成，并在 Issue 中记录 Project ID、Screen IDs 与定稿时间。MCP 不直接生成 Flutter 代码，Flutter 代码转换仍由编码 Agent 按本项目主题与多语言契约完成。

## 来源

- [Stitch MCP 设置](https://stitch.google.com/docs/mcp/setup)
- [Stitch MCP Reference](https://stitch.google.com/docs/mcp/reference)
- [@google/stitch](https://www.npmjs.com/package/@google/stitch)
- [Claude Code MCP](https://code.claude.com/docs/en/mcp)
- [OpenCode MCP](https://opencode.ai/docs/mcp-servers/)
- [ZCode MCP](https://zcode.z.ai/en/docs/mcp-services)

核验日期：2026-12-15。升级包版本时需复核参数、认证方式和工具清单。
