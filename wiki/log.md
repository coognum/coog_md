---
type: log
title: 知识库维护日志
---

# 维护日志

## 2026-12-29

- 更新 [USART 启动阶段接收中断风暴](../grace/bringup/usart-rx-interrupt-storm.md)，记录最终采用的 `drv_usart_default_rx_ind`、RXIP 撤销条件及两端启动时序，补充 J55 硬件核查方法、I03 COM14 两轮输入结果与镜像验证边界。

## 2026-12-22

- 新增 [Grace PMIC 实板调试记录](../grace/bringup/pmic.md)，保存 Entry Table 版本差异、指数对照实验及一供 8 条 Rail 原始读数，登记二供默认参数待验证项，标明旧版 I²C 文档的适用范围。

## 2026-12-21

- [Grace I²C 接收时序对比](../grace/bringup/i2c.md#手动-nackstop-与-auto_end-的时序对比) 记录手动结束与 AUTO_END 的寄存器操作顺序、实板回归结果和待验证的采样时机。

## 2026-12-18

- [Grace I²C Bring-up](../grace/bringup/i2c.md) 记录双字节读报 8 后持续报 7 的复现步骤、接收时序修复和 PIN8 门限配置。
- 根据远程主机只读核查结果，整理 [Windows 串口转 Telnet 部署与验收](topics/windows-serial-telnet.md)，区分实测配置与新机部署建议。

## 2026-12-17

- 新建 [Grace Bring-up](../grace/bringup/index.md)，记录 [GPIO26 主动下电](../grace/bringup/shunt-down.md) 实测与固件实现，将 [MCU 参考手册](../grace/imc/Nuclei_Aigcic-grace_Reference_Manual.pdf) 与 IMC MAS 一同归档。

## 2026-12-15

- 对照 116 上的 FW、Board Cap 与 PM Entry，新增 [Grace IMC I²C 外设驱动方案](../grace/imc/i2c-peripherals.md)，记录 PM sheet 长度不匹配和路由复制长度问题。

- 追踪 [Board Cap 到 PLL 寄存器](../grace/imc/clock-reset.md#从-board-cap-到-pll-寄存器)，对照 116 的工作簿、独立表和 v1.1.2 完整镜像，记录同版本号下的 sheet 长度差异。

- 补充 [FW 复位调用与完成检查](../grace/imc/clock-reset.md#fw-的复位调用与完成检查)，区分可选握手、PE 隔离超时和释放后单次采样。

- 对照 116 的 Loader 与 FW 源码，补充 [PLL 参数搜索](../grace/imc/clock-reset.md#116-上的-loader-与-fw-如何选参)、分频编码和 14 nm 电压约束。

- 新增 [Grace 时钟与复位](../grace/imc/clock-reset.md)，保留六张对照图，记录单 die 的 4 个 Cluster、IMC 与 Fabric PLL 均位于 IMC 子系统及失锁自动切回参考钟的行为，保留复位计数窗口差异。

## 2026-12-13

- 整理 [TRACE32 读写 Grace regbank](../grace/jtag/trace32_dbg.md)，区分 Core MMIO 与独立 JTAG2APB 访问。

- 将 [Grace 项目](../grace/index.md)移至仓库根目录，集中整理[专利与技术交底书](../grace/patents/index.md)，保留 Wiki 来源记录。

- 将 [Grace 笔记](../grace/index.md)按技术主题归档，将 BootROM 调试、PHY 和 eFuse 访问资料归入 [JTAG 调试](../grace/jtag/index.md)，并同步脚本、图片和来源链接。

## 2026-11-25

- 更新 [GraceC TRACE32 JTAG 使用方式](../grace/jtag/trace32%20jtag使用方式.md)，补充 PowerDebug 占用与 `AUTOCONNECT`、ELF 加载、Attach 后定位与单步、`Data.dump` 内存查看和修改方法。

## 2026-11-10

- 补充 [GraceC TRACE32 JTAG 使用方式](../grace/jtag/trace32%20jtag使用方式.md)，记录适配器配置、板级接线、IMC/CP 停核调试及 SOC 脚本入口。

- 补充 [GraceC 第三组 SOC JTAG 访问 PHY](../grace/jtag/Trace32%20JTAG访问PHY技术指南.md)，记录 PHY 选路、BYPASS 探测和 UCIe CSR 读流程，并附 TRACE32 脚本。

- 补充 [Grace IMC BootROM JTAG 调试](../grace/jtag/jtag调试bootrom.md)，记录 TRACE32 接入、启动汇编与 `br_main` 的 PC 判定，以及复位后用硬件断点复现的方法。地址已与反汇编清单核对，板级参数待实机验证。

## 2026-09-08

- 新增 [IMC2Host Memory 方案与验证](../grace/memory/IMC2Host-Memory方案与验证.md)，整理 Host coherent DMA 分配、完整 DMA 地址与 bit48 路由、IMC 双向验证和故障定位；来源结论标记为待源码及目标板核实。
- 新增 [IMC2Host Memory 共享会话摘要](sources/imc2host-memory-chat-summary.md)，记录分享页来源、关键事实和未验证边界。

## 2026-09-05

- 对 Flash Entry Table 交底书完成全文表述优化：分离通用机制与具体实施参数，同步五张图，另存新版 Word/Markdown 并保留前版。

- 完成 [Flash Entry Table 专利修订](../grace/patents/flash-entry-patent.md)，新增带时间戳的 Word/Markdown 与五张可编辑图；保留旧稿。
- 记录[源码核对与公开技术检索边界](sources/flash-entry-code-review.md)，不复制内部源码及 Excel 原件；区分静态代码证据、布局推导与未验证效果。

## 2026-08-05

- 新增 Grace 笔记分区及 BootROM、Load、Firmware 分类导航；
- 收录 TRACE32 JTAG 访问 eFuse 技术指南，并接入 Wiki 与 Firmware 索引。
- 迁移 OpenJTAG/OpenOCD 调试笔记及 3 张配图，标记为 `unverified` 并接入 Firmware 索引。

## 2026-08-04

- 初始化 Obsidian、Wiki、GitHub 与 AI 协作骨架；
- 建立人类入口、AI 入口、证据分层、模板和校验脚本。

后续只记录影响导航、证据边界、工作流或重要正文的变更；普通措辞调整无需逐条记录。
