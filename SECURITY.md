# 安全策略与漏洞上报指南（Security Policy）

## 一、私密上报方式

如发现本仓库存在潜在安全漏洞、凭据泄露风险或供应链隐患，**请勿在公开 GitHub Issue、Pull Request 或 Discussions 中直接披露细节**。

请通过以下受控渠道私密提交：
- **GitHub Private Vulnerability Reporting（Security Advisories）**：
  前往仓库 **Security → Advisories → Report a vulnerability**（`https://github.com/LatteFly/lattefly/security/advisories/new`）提交报告。

## 二、报告建议包含的信息

- 受影响的组件、文件路径、版本号或 64 位 SHA-256 Commit ID；
- 可复现的最小验证步骤与影响评估；
- 修复建议（如已知）。

## 三、仓库内建防线说明

- 仓库已启用 **Secret Scanning**、**Push Protection** 与 **Dependabot Security Updates**；
- 仓库工作流强制锁定 Commit SHA、运行于受限权限与 `ubuntu-24.04` 环境。
