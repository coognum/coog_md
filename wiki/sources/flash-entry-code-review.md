---
type: source
title: Flash Entry Table 源码核对与专利修订依据
status: reviewed
updated: 2026-09-05
---

# Flash Entry Table 源码核对与专利修订依据

本页记录对用户指定 image_tool 和 firmware 项目的远端只读核查结论。仅保存必要摘要、版本和来源定位，不复制源码及 Excel 原件。内部源码及硬件配置不是公开专利查新来源；不得将项目具体产品参数或完整文件用于外部查询。本文由[专利修订入口](../../grace/patents/flash-entry-patent.md)引用。

## 核查基线

- image_tool：提交 `5cce4b9f98497f0e7169ee397ca4b72463faf023`，当次 Git 状态无改动。
- firmware：`fw-01` 提交 `6e8526ad7ea305519275a7cc5f3eac6ce84ea764`；存在与本次无关的未跟踪文档和测试文件，未修改。
- `fw-01` 与 `fw-02` 的 `aigc_sdk/grace/applications/imc/flash_entry/flash_entry.c` 内容一致，SHA-256 为 `6adfe173a05e17a5b0bb6e6d63cb5024982a1f2238658597f4d659e53bfb7fdc`。
- 两个副本的 `aigc_sdk/grace/include/flash_layout.h` 内容一致，SHA-256 为 `c5c5c0974307529252345eff0cb2093cc0e8c52d0f5310a03fca9666cea4d543`。
- 工作簿：image_tool 的 `grace/table/aigc_entry_gracec_bringup.xlsx`；SHA-256 为 `af2caf01efeed6fdcdabbacaf2c404e181e829fba6a093c908427022ee42b5bb`。

核查时间为 2026-09-05；没有运行原生成器，没有修改远端源码，没有构建或烧写固件。用户所述 home 路径和应用保存的 data3 路径均可访问，读取以应用登记项目为准。

## 实现与原稿的差异

| 结论 | 来源定位 | 状态及专利处理 |
|---|---|---|
| 数据 CRC、模块头集合 CRC、全局目录 CRC 自下而上生成 | `grace/src/generate_entry.py`：`generate_sku_entry` 80 行起、`generate_entry_allinone` 141 行起 | source-confirmed，主线保留 |
| 全局 CRC 跳过自身 4 B，不是置零后纳入；覆盖有效产品项 | 同文件 191—192 行及 `include/image.py` 109 行起 | source-confirmed，纠正样章约定 |
| 模块偏移相对 SKU；SKU 偏移相对 Entry Table | 同文件 113—129、163—174 行；加载器 303—347 行 | source-confirmed，纠正“一种格式只能选一种偏移基准” |
| 产品占用长度按 4096 B 取整，镜像前有 1024 B 预留 | 生成器 19—20、163—174 行 | source-confirmed；不宣称 SKU 起点绝对 4 KB 对齐 |
| 产品目录项按列表位置写，加载按板型直接下标 | 生成器 186 行；加载器 299 行附近 | source-confirmed；稀疏 ID 查找是新增设计 |
| 生成器可跳过缺省模块，加载器按 sheet_index 取位置 | 生成器 80—87 行；加载器 320 行附近 | source-confirmed；稀疏目录与直接索引需匹配，不能声称任意缺省均可正常加载 |
| 加载器检查 real_size 等于 sheet_size | 加载器 332 行附近 | source-confirmed；不是版本协商或完整容量验证 |
| 数据直接读入 load_addr 后校验 CRC | 加载器 `flash_entry_read_sheet_and_verify` 226 行起及 347 行 | source-confirmed；失败可能已改写输出，不存在私有暂存发布 |
| 上层数量、下标与偏移尚缺完整范围限制 | 加载器 `flash_entry_get_entry_table_header`、`flash_entry_load_entry_table` | source-confirmed 静态检查；未执行越界故障注入 |
| 全局格式版本字段不存在；SKU 和模块版本只存储，加载器未判断 | `grace/include/image.py` 86—118 行；固件 `flash_layout.h` 102—132 行 | source-confirmed，版本协商移至增强实施方式 |
| 缺省镜像分区槽位保留，写镜像按类型映射 | `grace/src/parse_flash_layout.py` 的 `init_flash_layout`；`generate_bin_file.py` 的 `write_images` | source-confirmed，作为配套技术组合；字典映射本身未拒绝重复类型 |
| 加载 Entry Table 用固定子系统槽位并检查 UUID、CRC | 加载器 `flash_entry_get_subsys_partition_table` 123 行起 | source-confirmed；另有链式 UUID 查找函数，但不是本次主路径 |
| 配置生成默认 CRC16，可选择 CRC32；加载固定 crc16 | `grace/build_image.py` 257、283 行；`include/image.py` 220 行；加载器 31 行附近 | source-confirmed，不能宣称任意算法可直接替换 |
| 当前 board.json 只列一个产品，模块清单含六模块 | `grace/table/board.json`、`grace/src/entry_table.json` | source-confirmed；多产品是结构支持能力，不是实测结论 |
| 本次 aigc_sdk C/H 检索未见外部调用该加载接口 | `flash_entry_load_entry_table` 的限定范围引用检索 | unverified：完整集成与硬件使用效果未证实，不推断接口没有任何外部调用 |

## Excel 与布局推导

只读提取了 notice、version 和六个模块工作表的结构。根据 `size` 声明列及首个空行终止规则统计：板级 810 B、C2C 571 B、D2D 306 B、DMS 8508 B、DMS LUT 10240 B、功耗 950 B。数据长度合计 21385 B；从 SKU 内偏移 1024 开始，静态推导 SKU 实际长度 22409 B、占用步长 24576 B、单 SKU 镜像 25600 B。**inferred**：这些是字段声明加生成逻辑的推导，没有执行序列化数值检查，不能当作生成产物实测。

版本表后续同名行覆盖先前记录；当前产品及板级版本为 0.0.2，其余五个模块为 0.0.1。该结论不证明加载端判断了版本。模块中真实硬件参数值不在本页复刻。

## 公开技术检索边界

以“固件配置”“配置加载”执行公布站发明检索，返回 6 条初步命中；分类提示包括 G06F9。随后以 G06F9 加“固件”“配置”收口时高级查询超时，未得到有效第二轮结果。未将无关的大模型、雷达等命中纳入专利背景，未声称已完成穷尽查新。使用公开专利文本补充对比。

| 公开资料 | 实际核验与作用 |
|---|---|
| [CN122691667A](http://epub.cnipa.gov.cn/patent/CN122691667A) | 公布站摘要，2026-09-04 公布；固件重启后读取新配置及共享表单信息，作为配置加载方向旁证，不是本案最近邻 |
| [EP3620916A1](https://patents.google.com/patent/EP3620916A1/en) | 可检索正文片段包含 Board ID、产品列表、strap 目录及参数映射；详情页抓取失败，对比限于取得的片段 |
| [US11379212B2](https://patents.google.com/patent/US11379212B2/en) | 公开正文，用于配置与固件分离、配置更新方向对比 |
| [US20200050767A1](https://patents.google.com/patent/US20200050767A1/en) | 公开正文，认证输入文件后更新设置；用于区分损坏检测与来源认证 |
| [EP4318285B1](https://data.epo.org/publication-server/rest/v1.2/publication-dates/2025-02-19/patents/EP4318285NWB1/document.pdf) | 官方专利文本第 0038—0042、0053—0054 段；分块地址、大小、哈希及分层验证，不把分层校验本身视为新颖 |
| [UEFI PI](https://uefi.org/specs/PI/1.8A/V3_Design_Discussion.html) | 固件卷和文件组织、头部校验的规范背景 |

尚未进行完整权利要求特征表、同族与申请日适用性核验，因此创新性结论为 unverified。当前建议保护的是在本案产品与模块目录中实现的具体关联，不是“配置分离”或“多级校验”的泛化命题。
