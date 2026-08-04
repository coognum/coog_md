---
type: workflow
title: GitHub 协作与跨设备同步
status: active
---

# GitHub 协作与跨设备同步

## 首次连接

在 GitHub 创建一个空仓库，建议设为 Private，不要预先生成 README。然后在本仓库根目录运行：

```powershell
git branch -M main
git remote add origin https://github.com/你的账号/你的仓库.git
git push -u origin main
```

若使用 SSH，把远端地址替换为 `git@github.com:你的账号/你的仓库.git`。

## 日常协作

```powershell
git fetch origin
git status
git switch -c note/简短主题
# 编辑并运行检查
git diff --check
git diff
git add <本次文件>
git commit -m "docs: 简述知识变更"
git push -u origin HEAD
```

在 GitHub 创建 Pull Request，检查来源、索引、链接和是否含敏感信息后再合并。多人或多 AI 同时工作时，每个主题使用独立分支；禁止 force-push 到共享分支。

## 新设备

```powershell
git clone https://github.com/你的账号/你的仓库.git
cd 你的仓库
powershell -ExecutionPolicy Bypass -File scripts/check-vault.ps1
```

随后用 Obsidian 打开仓库根目录。`.obsidian/workspace*.json` 等设备状态不会同步；稳定的仓库级配置会同步。
