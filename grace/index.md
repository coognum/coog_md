---
type: index
title: Grace 笔记索引
status: active
---

# Grace 笔记

按技术主题查找笔记。新笔记放入对应目录，并在该目录的索引中登记。

- [Bring-up](bringup/index.md) · [USART 启动中断风暴](bringup/usart-rx-interrupt-storm.md)、GPIO26 主动下电与实板验证
- [JTAG 调试](jtag/index.md) · TRACE32、OpenJTAG、OpenOCD、BootROM 调试、PHY（PCIe、C2C、UCIe）与 eFuse 访问
- [主机内存访问](memory/index.md) · IMC2Host Memory 方案与验证
- [PVT 监测](pvtc/index.md) · RT-Thread 驱动设计与实现
- [专利与技术交底书](patents/index.md) · Flash Entry Table、All-in-One Entry Table、共享 JTAG 与交底书模板

## IMC 子系统资料

- [Grace IMC I²C 外设驱动方案](imc/i2c-peripherals.md) · 总线拓扑、Board Cap、PMIC 选型与电源轨路由
- [Grace 时钟与复位](imc/clock-reset.md) · 时钟树、PLL 调频、复位握手与状态排查
- [IMC 子系统 MAS v0.82](imc/Grace_imc_ss_mas_v0.82.docx)
- [IMC MCU 参考手册](imc/Nuclei_Aigcic-grace_Reference_Manual.pdf) · Nuclei Aigcic-grace，第 14 章 LGPIO
- 寄存器表（CSV） · [Global](imc/regbank/AIGCIC_IMC_global_reg.csv) · [System](imc/regbank/AIGCIC_IMC_sys_reg.csv) · [eFuse](imc/regbank/AIGCIC_IMC_efuse_reg.csv)

## 固件远程开发

通过 SSH 连接 `cong.wu@192.168.80.116`（端口 `22`）。源码位于远端 `~/code/`，编译和镜像打包工具位于 `~/code/image_tool/`。

| 启动阶段 | 开发副本 01 | 开发副本 02 |
| --- | --- | --- |
| BootROM | `~/code/bootrom/bootrom-01/` | `~/code/bootrom/bootrom-02/` |
| Loader | `~/code/load/loader-01/` | `~/code/load/loader-02/` |
| Firmware | `~/code/firmware/fw-01/` | `~/code/firmware/fw-02/` |

每个阶段的两个副本来自该阶段的同一 Git 仓库。编号仅用于区分并行开发的工作目录。各副本的分支、提交和本地修改可能不同。动手前在目标副本中运行 `git status -sb` 和 `git log -1 --oneline`，确认工作区状态，避免覆盖或自动同步另一副本的改动。

2026-12-13 已通过 SSH 登录并核对目录名称。副本用途及打包工具职责由项目维护者说明。
