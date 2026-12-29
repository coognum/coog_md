---
type: dashboard
title: 近期上下文
updated: 2026-12-29
---

# 近期上下文

## 当前重点

- [USART 启动中断风暴](../grace/bringup/usart-rx-interrupt-storm.md) 最终采用驱动默认回调读取并丢弃启动期数据，Shell 线程运行后接管。I03 Die0 IMC 两轮输入未复现卡死，板上镜像、CP Master 与 J55 上拉效果待核实。

- [Grace PMIC 实板调试](../grace/bringup/pmic.md) 已核对一供 8 条 Rail 的电压、电流换算。二供仍为默认值，待实测。待查 Rail 1 电流波动、功率偏差与 I²C 超时。

- [Grace I²C Bring-up](../grace/bringup/i2c.md) 记录双字节读报 8 后持续报 7 的复现步骤、接收时序修复和 PIN8 门限配置。
- [Windows 串口转 Telnet](topics/windows-serial-telnet.md) 可直接交给 AI 在新主机上部署，含原程序复用和独立实现两条路径。
- [GPIO26 主动下电](../grace/bringup/shunt-down.md) 已实板验证，记录开漏输出条件、CLI 参数风险和寄存器读数。

- [Grace IMC I²C 外设驱动方案](../grace/imc/i2c-peripherals.md) 记录四路总线、六个 PMIC 位点及八条电源轨，标明当前启动路径和 PM 表接入缺口。
- [Grace 时钟与复位](../grace/imc/clock-reset.md) 对照飞书原图、IMC MAS v0.82 和寄存器表，记录 PLL 切换条件及复位完成检查。

- [TRACE32 读写 Grace regbank](../grace/jtag/trace32_dbg.md)（Core 直连读写待实测）

- [GraceC TRACE32 JTAG 使用方式](../grace/jtag/trace32%20jtag使用方式.md)汇总 PowerDebug 配置与占用处理、ELF/符号加载、Attach 单步、Data.dump、目标接线和三组 JTAG 调试。

- [GraceC 第三组 SOC JTAG 访问 PHY](../grace/jtag/Trace32%20JTAG访问PHY技术指南.md)整理了选路、TAP 探测和 UCIe CSR 读脚本，待目标板验证。

- [Grace IMC BootROM JTAG 调试](../grace/jtag/jtag调试bootrom.md)整理了 TRACE32 接入、读取 PC 和启动阶段判定步骤，地址已与反汇编清单核对，待目标平台实测。
- [IMC2Host Memory 方案与验证](../grace/memory/IMC2Host-Memory方案与验证.md)：已整理 Host coherent DMA buffer、IMC 双向访问、地址换算和故障定位流程，待目标板实测；
- [Grace 专利与技术交底书](../grace/patents/index.md)
- [Flash Entry Table 专利修订](../grace/patents/flash-entry-patent.md)：已完成全文概括化及五图同步，具体参数集中到实施例，保留基础实现与增强设计边界；
- 完成知识库初始化；
- 建立 Grace 固件调试知识入口，维护 TRACE32 eFuse 技术指南与 OpenJTAG/OpenOCD 调试笔记；
- 创建第一个真实主题页并补充可靠来源；
- 连接 GitHub 远端并完成一次受审查的同步。

## 待处理

- [ ] 将 `wiki/inbox/` 中已核实内容归档到 `wiki/topics/`；
- [ ] 根据团队实际情况填写 GitHub 分支和评审策略；
- [ ] 在第二台设备进行 clone/bootstrap 验证。
