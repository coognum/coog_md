---
type: index
title: 知识库首页
status: active
---

# Obsidian × Wiki × GitHub × AI 知识库

这是一个以 Markdown 为唯一持久知识产品的协作仓库：

- Obsidian：阅读、编辑、搜索与双向链接界面；
- `wiki/`：面向人的知识正文与导航；
- `wiki/ai/`：面向 AI 的入口、规则与工作流；
- `.raw/`、`wiki/sources/`：原始证据和可检索来源；
- `_attachments/`：图片与图源；
- Git/GitHub：差异审查、历史、备份和跨设备协作。

## 快速开始

1. 安装 Obsidian 和 Git。
2. 用 Obsidian 打开本仓库根目录作为 Vault。
3. 人类从 [`wiki/index.md`](wiki/index.md) 开始阅读。
4. AI 从 [`AGENTS.md`](AGENTS.md) 开始工作。
5. 新知识先放入 [`wiki/inbox/index.md`](wiki/inbox/index.md)，核实后再归档到主题页。
6. 提交前运行 `powershell -ExecutionPolicy Bypass -File scripts/check-vault.ps1`。

GitHub 连接和跨设备同步见 [`wiki/ai/workflows/github-collaboration.md`](wiki/ai/workflows/github-collaboration.md)。

## 最小工作流

```text
来源 → 证据记录 → 解释性页面 → 索引 / hot / log → 校验 → Git 审查 → GitHub
```

## 安全边界

不要把密码、Token、Cookie、私钥或个人隐私提交到仓库。真实凭据只放在已被 `.gitignore` 排除的 `.secrets/` 中，知识页只记录获取方式、负责人和轮换规则。
