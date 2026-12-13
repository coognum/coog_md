# Diagram Brief

- audience_knows: 熟悉 C、RT-Thread 设备模型和基本 MMIO 概念的软件、芯片及验证人员
- reader_gap: 尚未建立 PVT 请求从业务层经 HAL、misc device 到硬件的完整调用关系，也不清楚 Driver 层承担的公共与分类型职责
- learning_question: 一次 PVT 控制请求如何逐层到达硬件，各层分别负责什么？
- source_evidence: `grace/pvtc/pvt.md` 第 1.1～1.3 节；文档声明的评审基线为提交 `0a895402102ba10eedde9d6199688994e8288c59`
- unverified_or_inferred: 当前仓库未包含该评审基线的完整 Driver/HAL 源码；图中关系仅复述目标文档已确认的架构，不推断寄存器时序或隐藏硬件行为
- must_keep: 业务/诊断模块、PVT HAL、RT-Thread misc device、设备互斥、ID 映射、通用采样流程、DMS 专用采样流程、MMIO/PVT 硬件、Board 初始化顺序、编译开关
- main_symbols: `hal_pvt_ctrl()`、`rt_device_control()`、`pvtc`、`pvtc_ctrl_args_t`、`BSP_USING_PVT`
- omit_details: 具体命令枚举、寄存器字段、探针数量、采样时序和函数内部辅助调用；这些内容由后续章节说明
- reading_order: 主路径自上而下；右侧装配信息自上而下
- arrow_semantics: 实线蓝色箭头表示同步调用或向下访问；Driver 内部卡片表示其并列职责，不暗示执行顺序
- output_assets: `_attachments/grace/node/pvtc/pvt-software-architecture.svg` 与 `_attachments/grace/node/pvtc/pvt-software-architecture.png`，嵌入 `grace/pvtc/pvt.md`
- pilot_gate: 单张独立架构图，不需要批量图解审批门禁
- approval_baseline: 无既定样式；采用 Wiki 友好的浅色分层卡片、16:11 画布和可编辑 SVG
- acceptance_checks: 页面宽度可识别四层主路径，100% 视图可读文件名与职责，SVG 文本/箭头 lint 通过，PNG 目视检查通过，Markdown 相对链接与 UTF-8 检查通过
