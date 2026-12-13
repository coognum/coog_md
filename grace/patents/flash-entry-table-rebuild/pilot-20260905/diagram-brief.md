# Diagram Brief

- audience_knows: 专利代理人和固件工程师；了解 Flash、目录、CRC 和硬件初始化。
- reader_gap: 数据层级与验证次序之间的约束，及校验前读、校验后用的边界。
- learning_question: 生成端写入的逐层校验信息如何限制加载端读取和发布配置？
- source_evidence: ../一种面向多产品硬件的分层索引式Flash配置镜像生成与固件加载方法、系统、芯片及存储介质_20260903141722.md 的 3.2.3 至 3.2.8；已读取同名 Word 正文和表格。
- unverified_or_inferred: 固定入口限界、标识唯一性拒绝策略和暂存副本发布为 inferred 补强设计；实现状态 unverified。
- must_keep: 生成方向、加载方向、产品与模块二级选择、三级 CRC、边界先行、失败不可用。
- main_symbols: Entry Table、产品目录项、模块描述头、配置数据块、CRC、S1 至 S4。
- omit_details: 地址常数、结构体完整字段、寄存器、双槽更新、签名算法。
- reading_order: 左列自下向上生成；右列自上向下加载；横向比对相同数据层。
- arrow_semantics: 黑色实线箭头只表示执行先后，不表示跨设备实时调用。
- output_assets: validation-chain.svg、validation-chain.png、validation-chain-page.png。
- pilot_gate: required；代表图和完整正文样章等待用户审阅后再扩展全稿。
- approval_baseline: 尚未批准；采用白底、低饱和填色、黑色细线，单层不超过两行解释。
- acceptance_checks: 页面宽度与全尺寸读图、文字重叠检查、UTF-8 与相对链接校验、核对源文、审查 Git 差异。
