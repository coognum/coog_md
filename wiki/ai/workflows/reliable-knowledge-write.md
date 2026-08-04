---
type: workflow
title: 可靠知识写入
status: active
---

# 可靠知识写入

1. 读取 `AGENTS.md`、通用指南和相关索引。
2. 检查 Git 状态，识别已有未提交工作。
3. 定位真实来源，记录来源边界与证据状态。
4. 更新既有 canonical 页面，或从模板新建页面。
5. 更新相关索引；重要变化同步更新 `hot.md` 和 `log.md`。
6. 回读文件并运行 `scripts/check-vault.ps1`。
7. 审查 `git diff`，只暂存本次目标文件。
8. 获得授权后 commit/push，并核对远端 ref。
