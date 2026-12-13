# AI 项目契约

本文件是所有 AI 进入本仓库时的首读入口。

## 读取顺序

1. 本文件；
2. `wiki/ai/agent-operating-guide.md`；
3. `wiki/index.md`；
4. `wiki/ai/index.md` 或任务对应的主题索引；
5. 相关来源、正文与 Git 状态。

## 目录地图

- `grace/`：Grace 项目技术笔记、调试脚本与验证记录；
- `grace/patents/`：Grace 专利、交底书、版本资料与图源；
- `wiki/topics/`：经过整理的 canonical 主题正文；
- `wiki/inbox/`：尚未完成核实和归档的临时入口；
- `wiki/sources/`：可检索的来源镜像与证据说明；
- `.raw/`：不直接面向读者的原始材料；
- `_attachments/`：图片、图表和可编辑图源；
- `wiki/ai/`：AI 操作规则、工作流、项目知识和复盘；
- `wiki/meta/`：知识库维护规则；
- `.secrets/`：本地敏感数据，严禁读取后回显或提交。

## 写入规则

- 优先更新既有 canonical 页面，避免复制同一知识；
- 事实必须能追溯到来源；推断标记为 `inferred`，未知标记为 `unverified`；
- 使用相对 Markdown 链接，不写本机绝对路径；
- 新增重要页面时同步更新相关 `index.md`、`wiki/hot.md` 和 `wiki/log.md`；
- 只修改当前任务所需文件，保护用户未提交的工作；
- 写后回读，运行 `scripts/check-vault.ps1`，并审查 `git diff`。

## Git 与发布

- 未经用户明确授权，不执行 commit 或 push；
- 不使用 destructive reset、checkout 或 force-push 覆盖他人工作；
- 提交时只暂存本次任务文件；
- push 后核对本地 commit 与远端 ref。

## Secrets

禁止把秘密写入 Markdown、日志、截图、Issue 或聊天。若任务需要凭据，只记录安全获取流程；发现疑似凭据时立即停止传播并提醒轮换。
