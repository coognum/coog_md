# Diagram Brief

- audience_knows: 固件工程师与专利代理人，理解 Flash、目录、CRC 和配置接口。
- reader_gap: 生成、打包、加载各阶段如何通过数据结构与校验覆盖关系对应。
- learning_question: 五张图依次回答系统关系、层级偏移、校验关系、调用流程及变更影响。
- source_evidence: 用户提供的 image_tool 与 firmware 项目；版本与定位见 ../../../../wiki/sources/flash-entry-code-review.md。
- unverified_or_inferred: 图 1 消费者为接口契约；图 2 为通用相对布局；图 5 为 inferred 教学数值。未声称硬件实测。
- must_keep: 两级选择、两个偏移基准、三级 CRC、可选固定分区槽位、失败结果语义。
- main_symbols: SKU、模块头、Entry Table、CRC、C1 至 C3、S1 至 S6。
- omit_details: 全量结构体、私有产品参数、寄存器位图和未实现的硬件电路。
- reading_order: 图 1 左构建右设备；图 2 左镜像右产品；图 3 左向上生成右向下验证；图 4 从上向下；图 5 从修改前到影响范围。
- arrow_semantics: 图 1 数据传递；图 2 存储次序与展开；图 3 处理顺序；图 4 主流程与错误返回；图 5 变更关系。
- output_assets: figures-v2/fig-01-system.svg 及 PNG；fig-02-layout；fig-03-crc；fig-04-load；fig-05-rebuild。
- pilot_gate: approved；用户确认前一轮技术主线、正文深度和图示风格，并补充源码位置。
- approval_baseline: ../pilot-20260905/validation-chain.png；白底、灰色与浅蓝卡片、黑色细箭头、对应分栏。
- acceptance_checks: 图文逐项对应；源码证据边界；SVG 文字重叠检查；全图与页宽检查；Word 全页渲染；UTF-8 和相对链接。

- revision_scope: 用户要求全文概括化；沿用已批准样章风格，通用图去除硬编码参数，具体数值集中在实施例。
