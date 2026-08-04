---
type: note
title: 知识页面的证据状态
status: active
tags: [knowledge-management, evidence]
---

# 知识页面的证据状态

每个关键结论应使用以下状态之一：

| 状态 | 含义 | 写法要求 |
|---|---|---|
| Source fact | 来源中可直接找到 | 链接到来源并定位相关段落 |
| Artifact-confirmed | 由测试、构建或命令输出确认 | 记录复现步骤、日期和环境 |
| Inferred | 从多个事实推导 | 明确写出推理链和替代解释 |
| Unverified | 证据不足 | 不写成确定结论，列出验证动作 |

## 来源边界

- Source fact：本页的四级状态来自本仓库采用的协作方法论；
- Inferred：统一标记能够降低后续 AI 将推断误当事实的概率；
- Unverified：状态命名是否适合你的团队，需要在真实写作中验证。
