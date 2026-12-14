# 本地暂存区（staging）

本目录专门用于存放本地草稿、调研记录、临时设计稿、POC 实验代码与未定型方案。

## 推荐目录骨架（按 Milestone / Issue 组织）

```text
staging/
├── README.md                         # 本说明文件（唯一被 Git 跟踪）
├── _inbox/                           # 尚未立项建 Issue 的零散想法与草稿
├── M0.1/                             # 对应里程碑编号（如 M0、M0.1、M1）
│   └── 13-issue-spec/                # 命名格式: <issue-id>-<short-slug>/
│       ├── notes.md                  # 过程草稿、对比笔记
│       ├── design/                   # Google Stitch 导出的临时草稿与截图
│       └── poc/                      # L1 本地一次性 POC 实验代码
└── M1/
    └── ...
```

## 规则说明

1. 除本 `README.md` 外，本目录下的所有文件与子目录均已通过根目录 `.gitignore`（`/staging/*`）忽略，不会提交到 Git 仓库。
2. 禁止使用 `git add -f` 将本目录下的临时文件强行纳入版本控制，CI 流水线会检查并拦截此类提交。
3. **过程与沉淀分离**：`/staging/` 仅作过程工作台（不随仓库同步）；需要保留的结论、设计稿与决策必须在关闭 Issue 前整理沉淀至 `docs/spikes/`、`docs/design/` 或 `docs/adr/`。
4. 严禁在本目录存放任何明文密钥、私钥或 API Key（如 GitHub App `.pem`、Google Stitch API Key）。
