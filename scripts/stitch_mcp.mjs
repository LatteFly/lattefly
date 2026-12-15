#!/usr/bin/env node
// 五种 AI 工具共用的 Google Stitch MCP stdio 启动器。
// 凭据只从进程环境或用户级文件读取，绝不写入仓库或命令行参数。
import { spawn } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';

const PACKAGE = '@google/stitch@0.14.1';
const INPUT_KEYS = ['APIKEY_STITCH', 'STITCH_API_KEY', 'STITCH_ACCESS_TOKEN', 'GOOGLE_CLOUD_PROJECT', 'STITCH_PROJECT_ID', 'LATTEFLY_MCP_PROXY'];

function readCredentialFile(path) {
  const values = {};
  for (const rawLine of readFileSync(path, 'utf8').split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line || line.startsWith('#')) continue;
    const match = /^(?:export\s+)?([A-Z_][A-Z0-9_]*)\s*=\s*(.*)$/.exec(line);
    if (!match || !INPUT_KEYS.includes(match[1])) continue;
    let value = match[2].trim();
    if ((value.startsWith('"') && value.endsWith('"')) || (value.startsWith("'") && value.endsWith("'"))) {
      value = value.slice(1, -1);
    }
    values[match[1]] = value;
  }
  return values;
}

const configHome = process.env.XDG_CONFIG_HOME || join(homedir(), '.config');
const credentialFile = process.env.LATTEFLY_STITCH_ENV || join(configHome, 'lattefly', 'stitch.env');
let fileValues = {};
try {
  fileValues = readCredentialFile(credentialFile);
} catch (error) {
  if (error.code !== 'ENOENT') throw error;
}

const env = { ...process.env };
for (const key of INPUT_KEYS) {
  if (env[key]) continue;
  const value = fileValues[key];
  if (value) env[key] = value;
}

if (env.APIKEY_STITCH && !env.STITCH_API_KEY) env.STITCH_API_KEY = env.APIKEY_STITCH;
if (!env.HTTPS_PROXY && !env.https_proxy && env.LATTEFLY_MCP_PROXY) {
  env.HTTPS_PROXY = env.LATTEFLY_MCP_PROXY;
  env.HTTP_PROXY = env.LATTEFLY_MCP_PROXY;
  env.NODE_USE_ENV_PROXY = '1';
}
if (!env.STITCH_API_KEY && !env.STITCH_ACCESS_TOKEN) {
  console.error(`缺少 Stitch 凭据：请设置 STITCH_API_KEY，或创建权限为 600 的 ${credentialFile}`);
  process.exit(2);
}

const child = spawn('npx', ['--yes', PACKAGE, 'mcp', 'start'], {
  env,
  stdio: 'inherit',
  shell: process.platform === 'win32',
});

child.on('error', (error) => {
  console.error(`无法启动 Stitch MCP：${error.message}`);
  process.exit(1);
});
child.on('exit', (code, signal) => {
  if (signal) process.kill(process.pid, signal);
  else process.exit(code ?? 1);
});
