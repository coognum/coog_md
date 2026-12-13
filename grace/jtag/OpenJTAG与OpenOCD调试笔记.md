---
title: OpenJTAG与OpenOCD调试笔记
aliases:
  - OpenJTAG
  - OpenOCD JTAG调试
tags:
  - grace
  - firmware
  - jtag
  - openjtag
  - openocd
status: unverified
date: 2026-08-05
source_note: user-provided OpenJTAG draft
---

# OpenJTAG 与 OpenOCD 调试笔记

> [!note] 证据状态
> 本页由用户提供的 OpenJTAG 草稿迁移而来，尚未逐项对照 IEEE 1149.1、OpenOCD 官方文档及 GraceC RTL 验证。文中的硬件参数、配置片段和操作步骤均为 `unverified`，用于实际硬件前应再次核对。

# 一、JTAG

## 1.1 什么是 JTAG

**JTAG**（Joint Test Action Group）是一种**IEEE 1149.1**标准，最初用于**PCB 互连测试**（边界扫描）。后来被广泛应用于：

* 芯片内部调试
* Flash 编程
* FPGA 配置
* 片上系统（SoC）内部总线访问

JTAG 的核心是一个**TAP（Test Access Port）控制器**，通过**4 或 5 根信号线**控制芯片内部的一组**指令寄存器（IR）**和**数据寄存器（DR）**，从而实现对芯片内部逻辑的观察与控制。

## 1.2 JTAG 的物理接口与信号

标准 JTAG 使用**5 根信号**（最少 4 根，TRST 可选）：

| 信号名      | 方向     | 作用                                           |
| -------- | ------ | -------------------------------------------- |
| **TCK**  | 输入     | 测试时钟，驱动 TAP 状态机及移位操作。                        |
| **TMS**  | 输入     | 测试模式选择，在 TCK 上升沿采样，决定状态机下一状态。                |
| **TDI**  | 输入     | 测试数据输入，在`Shift-IR`/`Shift-DR`状态下将串行数据移入芯片。   |
| **TDO**  | 输出     | 测试数据输出，在移位状态下将芯片内部数据串行移出。                    |
| **TRST** | 输入（可选） | 测试复位，低电平有效，可异步复位 TAP 状态机到`Test-Logic-Reset`。 |

**典型连接图：**

多个 JTAG 器件可以 **串联** 成 **JTAG 链**：上一个器件的 TDO 连接到下一个器件的 TDI。

![JTAG 链中的 CPU 与 FPGA 串联连接](../../_attachments/grace/firmware/openjtag/jtag-chain.png)

## 1.3 TAP 控制器与状态机

TAP 控制器是一个**16 状态的有限状态机**，由**TCK**和**TMS**驱动。每个 TCK 上升沿，当前状态根据 TMS 值（0 或 1）决定下一个状态。

TAP 状态机分为**三大区域**：复位/空闲、指令寄存器（IR）扫描路径、数据寄存器（DR）扫描路径。

![JTAG TAP 控制器状态机](../../_attachments/grace/firmware/openjtag/tap-state-machine.png)

1. **复位与空闲状态**

| 状态名（标准）              | 常见别名       | 作用                                                                                               |
| -------------------- | ---------- | ------------------------------------------------------------------------------------------------ |
| **Test-Logic-Reset** | `RESET`    | 上电或硬件复位后的初始状态。TAP 逻辑被禁用，指令寄存器被强制设为`IDCODE`（若支持）或`BYPASS`。保持**TMS=1**连续 5 个 TCK 可强制进入此状态。         |
| **Run-Test/Idle**    | `RUN/IDLE` | 空闲状态，不执行任何移位或捕获操作。通常作为扫描序列的起点和终点。当 TMS=0 时维持本状态；TMS=1 则离开本状态进入`Select-DR-Scan`或`Select-IR-Scan`。 |

2. **指令寄存器（IR）扫描路径**这组状态用于**选择**将要访问的指令寄存器。

| 状态                 | 功能                                                                      |
| ------------------ | ----------------------------------------------------------------------- |
| **Select-IR-Scan** | 从`Run-Test/Idle`且 TMS=0 进入。选择 IR 路径的入口。                                 |
| **Capture-IR**     | 将固定数据并行加载到指令寄存器（IR）中，为后续移位输出做准备。                                        |
| **Shift-IR**       | 在 TCK 作用下，**移出**捕获的旧数据，同时**移入**新的指令码（从 TDI 输入）。TMS=0 时继续移位，TMS=1 时退出移位。 |
| **Exit1-IR**       | 临时状态，用于决定下一步是暂停（TMS=0 → Pause-IR）还是直接更新（TMS=1 → Update-IR）。             |
| **Pause-IR**       | 允许**暂停**IR 移位，常用于低速调试或分块传输。TMS=1 离开到 Exit2-IR。                          |
| **Exit2-IR**       | 从暂停恢复后进入此状态，TMS=1 进入 Update-IR，TMS=0 重新进入 Shift-IR（但极少使用）。              |
| **Update-IR**      | 将移位寄存器中的新指令**锁存**到并行指令寄存器中，新指令生效。                                       |

3. **数据寄存器（DR）扫描路径**当指令寄存器已被设为某条指令，DR 路径用于**访问**对应的数据寄存器。

| 状态                 | 功能                                                     |
| ------------------ | ------------------------------------------------------ |
| **Select-DR-Scan** | 从`Run-Test/Idle`且 TMS=1 进入。选择 DR 路径的入口。                |
| **Capture-DR**     | 将当前选中数据寄存器的**并行内容**捕获到 DR 移位寄存器中。                      |
| **Shift-DR**       | 移出捕获的数据，同时移入新数据。TMS=0 继续移位，TMS=1 退出。                   |
| **Exit1-DR**       | 类似`Exit1-IR`，决定下一步：TMS=0 → Pause-DR，TMS=1 → Update-DR。 |
| **Pause-DR**       | 暂停数据移位。TMS=1 离开到 Exit2-DR。                             |
| **Exit2-DR**       | 从暂停恢复后进入，TMS=1 → Update-DR，TMS=0 → Shift-DR。           |
| **Update-DR**      | 将移位寄存器的新数据**锁存**到选中的数据寄存器中，使其输出生效。                     |

4. **关键信号与时序**

* **TCK**：独立时钟，驱动状态机每一步。
* **TMS**：在每个 TCK 上升沿被采样，决定下一状态。**只要需要改变状态，就须提前设置好 TMS 并保持到下一个 TCK 沿**。
* **TDI**：在 `Shift-IR` / `Shift-DR` 状态下，每个 TCK 上升沿采样 TDI 作为移入数据。
* **TDO**：在 `Shift-IR` / `Shift-DR` 状态下，每个 TCK 下降沿输出移位寄存器的当前最低位

​

比如如下波形:开始位于状态TEST\_LOGIC/RESET，在TCK的上升沿看TMS, 如下0->1->1。即对应状态：

TEST\_LOGIC/RESET -> RUN\_TEST/IDLE-> SELECT\_DR\_SCAN -> SELECT\_IR\_SCAN

![逻辑分析仪中的 TMS、TCK 与 TAP 状态变化](../../_attachments/grace/firmware/openjtag/jtag-waveform.png)

​

# 二、OpenJTAG

​

## 2.1 概述

OpenJTAG并非指单一的调试器，而是一个由开源软件与开源硬件共同构成的、完整的JTAG调试解决方案。

* **OpenJTAG硬件**: 它本身是一个USB接口转JTAG协议的适配器，基于FT245芯片和Altera CPLD构建。
* **OpenOCD软件**: OpenJTAG硬件本身是个“哑巴”协议转换器，需要**OpenOCD**（Open On-Chip Debugger）这个开源软件来驱动。

还可以使用python实现？

​

OpenOCD（Open On‑Chip Debugger）诞生于 2005 年的德国奥格斯堡应用技术大学，最初是 Dominic Rath 的毕业设计课题，如今已成长为全球社区共同维护的开源项目。其核心目标是：**为嵌入式目标设备提供调试、系统内编程和边界扫描测试能力**，同时充当调试器硬件与上层调试软件之间的“桥梁”。

OpenOCD 的价值体现在以下三方面：

* **统一接口**：将不同厂商、不同协议的调试适配器（JTAG、SWD 等）抽象为统一的上层命令，降低开发者的学习成本。
* **开源生态**：完全免费，配合 `arm-none-eabi-gcc`、GDB、VSCode 等工具，可以构建完整的嵌入式开发环境，规避商业 IDE 的授权限制。
* **跨平台支持**：在 Windows、Linux、macOS 上均可运行，支持 ARM、MIPS、RISC‑V、PowerPC 等多种架构的处理器及各类片上 Flash。

​

## 2.2 OpenOCD 架构与工作原理

OpenOCD 位于调试主机（PC）与目标硬件之间，承担协议转换和任务调度职责：

```
+----------------+      +----------------+      +-------------------+
| 目标芯片        |<---->|   JTAG适配器    |<---->| OpenOCD 服务端    |
| (Cortex-M等)   |      | (ST-Link/J-Link)|      | (主机进程)        |
+----------------+      +----------------+      +-------------------+
                                                        |
                                                        | TCP/IP
                                                        v
                                                 +-----------+
                                                 |    客户端  |
                                                 | (CLI/IDE) |
                                                 +-----------+
```

* **调试适配器**：执行电平转换和信号时序控制，将主机的 USB/并行指令转换为 JTAG/SWD 物理信号。
* **OpenOCD 服务端**：加载配置文件后，驱动适配器与目标芯片通信，并提供 **GDB 远程协议服务** 与 **Telnet 管理接口**。

​

## 2.3 核心组件

根据配置文件的层级结构和执行流程，OpenOCD 主要包含以下模块：

* **调试适配器驱动**：控制物理层的 JTAG 信号，并根据不同适配器加载对应的配置（如 `stlink.cfg`、`jlink.cfg`）。
* **TAP（Test Access Port）管理**：解析芯片内 JTAG 链上的各 TAP，支持指令寄存器（IR）和数据寄存器（DR）的扫描。
* **处理器目标抽象**：对不同 CPU 架构（ARM、RISC‑V、MIPS）提供调试接口，统一 `halt`、`resume`、`step` 等操作。
* **闪存编程驱动**：支持 STM32、LPC、AT91SAM 等系列内部 Flash 以及外部 CFI NOR Flash 的烧写与校验。
* **命令服务层**：默认监听 **3333 端口（GDB）** 和 **4444 端口（Telnet）**，Windows/WSL 环境下可通过 `bindto 0.0.0.0` 开放远程连接。

​

## 2.4 配置文件

OpenOCD 采用**分层配置文件结构**，配置项使用 TCL 语法描述，通常按如下层次组合：

| 层级            | 文件位置示例                     | 内容                                                               |
| ------------- | -------------------------- | ---------------------------------------------------------------- |
| 接口（interface） | `interface/stlink-v2.cfg`  | 调试适配器型号、时钟速度、传输协议                                                |
| 目标（target）    | `target/stm32f4x.cfg`      | CPU 类型、**TAP 定义**、Flash 布局、复位行为 // TODO：未知 CPU 类型如何定义 |
| 开发板（board）    | `board/stm32f429disc1.cfg` | 电路板配置。board 文件包含特定于某块电路板的初始化项                                    |

**1）Interface：配置你的调试器外设**

`interface`文件位于`scripts/interface/`目录下。它的核心任务是告诉 OpenOCD 正在使用什么调试器，并设置好通信所需的基本参数。一个基本的`interface`文件通常包含以下几个关键部分：

* **指定驱动**：这是最关键的一步，用于加载正确的调试器驱动程序。
* **识别设备**：对于 USB 调试器，通常需要声明其 USB VID（厂商ID）和 PID（产品ID），以便 OpenOCD 能找到对应的设备。
* **可选配置**：根据需要设置传输协议（`transport select`）、接口速度（`adapter speed`）等参数。

**示例**：

参考`interface/stlink.cfg`文件：

```
# scripts/interface/stlink.cfg
#
# 1. 指定调试器驱动为 'st-link'
adapter driver st-link

# 2. 识别：声明支持的 USB VID:PID 组合
st-link vid_pid 0x0483 0x3744 0x0483 0x3748 0x0483 0x374b \
                 0x0483 0x374d 0x0483 0x374e 0x0483 0x374f \
                 0x0483 0x3752 0x0483 0x3753 0x0483 0x3754 \
                 0x0483 0x3755 0x0483 0x3757

# 传输协议选择通常在 board 文件中配置，但也可在此设置。
# transport select jtag
# transport select swd
```

这个文件通过`adapter driver st-link`告诉 OpenOCD 使用`st-link`驱动，并通过`st-link vid_pid`列出所有已知的 ST-Link 设备 ID。这样 OpenOCD 就能识别并连接调试器了。

```
# SPDX-License-Identifier: GPL-2.0-or-later

#
# Sipeed USB-JTAG/TTL RISC-V Debugger
#
# https://www.seeedstudio.com/Sipeed-USB-JTAG-TTL-RISC-V-Debugger-p-2910.html
#

adapter driver ftdi                              # 选择适配器驱动,设置 OpenOCD 使用 ftdi 驱动
ftdi device_desc "Dual RS232"                    # 根据产品信息,指定 USB 设备描述字符串。(对于有多个FTDI设备)
ftdi vid_pid 0x0403 0x6010                       # 指定 USB 设备的 VID 和 PID
ftdi channel 0                                   # 选择 FTDI 芯片内部通道

# Every pin set as high impedance except TCK, TDI, TDO, TMS and RST
ftdi layout_init 0x0028 0x002b                   # 初始化 FTDI GPIO 的数据和方向寄存器

transport select jtag                            # 选择 JTAG 传输协议

# nSRST defined on pin RST of the Debugger (pin ADBUS5 [AD5] on the FT2232D chip)
ftdi layout_signal nSRST -data 0x0020 -oe 0x0020 # 定义 nSRST 信号

```

​

```
ftdi layout_init <data> <direction> ：初始化 FTDI 芯片 GPIO 引脚的方向（输入/输出）和初始电平
每个通道有 16 个 GPIO：
低 8 位（bit 7～0） → ADBUS[7:0]（D0~D7）
高 8 位（bit 15～8） → ACBUS[7:0]（C0~C7）

ADBUS：Data Bus
对应16位控制字的低8位
ACBUS：Control Bus
对应16位控制字的高8位

一般JTAG引脚分配：
ADBUS (AD0~AD7)
AD0 = TCK
AD1 = TDI
AD2 = TDO
AD3 = TMS

ACBUS (AC0~AC7) → 复位/控制
AC0 = nTRST (测试复位)
AC1 = nSRST (系统复位)

ftdi layout_signal 信号名 -参数 掩码值
把JTAG信号（TCK/TMS/TDI/TDO/nRESET）绑定到 FTDI 的具体引脚（ADBUSx / ACBUSx）
-oe: 输出使能引脚（Output Enable）→ 对应方向控制位
-data:数据输出引脚 -> 对应输出电平位
-input:数据输入引脚 -> 对应输入读取位
```

​

**2）target：定义你的目标芯片**

`target`文件位于`script/target/`目录下，用来描述一颗具体的芯片。这是最复杂但也是复用性最高的文件。一个典型的`target`文件流程如下：

* 声明TAP：使用 jtag newtap 命令定义芯片内 JTAG 链上的访问端口（TAP）。
* 创建目标：使用 target create 命令创建 CPU 核心目标。
* 配置工作区：设置 work-area-\* 参数，指定一块 RAM 作为下载算法的临时存储。
* 配置Flash：使用 flash bank 命令定义芯片的内部 Flash。

​

**注意：**

对于未知的

**示例：**

```
# SPDX-License-Identifier: GPL-2.0-or-later

# script for stm32f4x family

#
# stm32f4 devices support both JTAG and SWD transports.
# 加载依赖工具脚本
source [find target/swj-dp.tcl]
source [find mem_helper.tcl]

# 芯片名称定义
if { [info exists CHIPNAME] } {
   set _CHIPNAME $CHIPNAME
} else {
   set _CHIPNAME stm32f4x
}

set _ENDIAN little

# Work-area is a space in RAM used for flash programming
# By default use 32kB (Available RAM in smallest device STM32F410)
# 工作缓存区配置，烧录程序时用的 RAM 临时缓存
if { [info exists WORKAREASIZE] } {
   set _WORKAREASIZE $WORKAREASIZE
} else {
   set _WORKAREASIZE 0x8000
}

#jtag scan chain
if { [info exists CPUTAPID] } {
   set _CPUTAPID $CPUTAPID
} else {
   if { [using_jtag] } {
      # See STM Document RM0090
      # Section 38.6.3 - corresponds to Cortex-M4 r0p1
      set _CPUTAPID 0x4ba00477
   } {
      set _CPUTAPID 0x2ba01477
   }
}

# 定义一个TAP，并指定它支持SWJ既可通过JTAG也可通过SWD访问）。
swj_newdap $_CHIPNAME cpu -irlen 4 -ircapture 0x1 -irmask 0xf -expected-id $_CPUTAPID
# 创建一个 DAP对象，关联到上一步定义的TAP。
dap create $_CHIPNAME.dap -chain-position $_CHIPNAME.cpu

# JTAG模式下创建边界扫描tap
if {[using_jtag]} {
   jtag newtap $_CHIPNAME bs -irlen 5
}

set _TARGETNAME $_CHIPNAME.cpu
target create $_TARGETNAME cortex_m -endian $_ENDIAN -dap $_CHIPNAME.dap

# 工作区物理地址配置，STM32F4 RAM 的起始物理地址
$_TARGETNAME configure -work-area-phys 0x20000000 -work-area-size $_WORKAREASIZE -work-area-backup 0

set _FLASHNAME $_CHIPNAME.flash
flash bank $_FLASHNAME stm32f2x 0 0 0 0 $_TARGETNAME

flash bank $_CHIPNAME.otp stm32f2x 0x1fff7800 0 0 0 $_TARGETNAME

if { [info exists QUADSPI] && $QUADSPI } {
   set a [llength [flash list]]
   set _QSPINAME $_CHIPNAME.qspi
   flash bank $_QSPINAME stmqspi 0x90000000 0 0 0 $_TARGETNAME 0xA0001000
}
```

​

```
TAP（Test Access Port）
JTAG 调试的硬件接口，CPU 里自带的。
DAP（Debug Access Port）
ARM 官方定义的调试核心，用来读写 CPU 寄存器、内存。

SWJ = SWD + JTAG
同时支持两种调试协议。
$_CHIPNAME cpu：TAP的名称

-irlen 4：指令寄存器（IR）长度为4位
-ircapture 0x1：在Capture-IR状态时，TAP控制器期望从TDO读回的IR捕获值为0x1
-irmask 0xf：IR的位掩码
-expected-id $_CPUTAPID：期望读取到的IDCODE，用于核对芯片型号。
```

**3）Board：组装你的开发板**

* NOR闪存配置
* NAND闪存配置
* SDRAM和I/O配置的目标重置处理程序
* JTAG适配器重置配置
* 所有不是“芯片内部”的东西

​

## 2.5 运行OpenOCD

启动 OpenOCD 服务器，通过各种参数指定调试会话的运行方式。`--help` 选项显示如下：

```
openocd --help
--help       | -h    显示此帮助
--version    | -v    显示 OpenOCD 版本
--file       | -f    使用配置文件 <name>
--search     | -s    搜索配置文件和脚本的目录
--debug      | -d    设置调试级别为 3
--debug      | -d<n> 设置调试级别为 <level>
--log_output | -l    将日志输出重定向到文件 <name>
--command    | -c    执行 <command> 命令
```

**启动OpenOCD命令：**

```
openocd -f interface/ADAPTER.cfg -f board/MYBOARD.cfg
```

​

如果未指定任何 `-f` 或 `-c` 选项，OpenOCD 会尝试读取 `openocd.cfg` 配置文件。要指定一个或多个不同的配置文件，使用 `-f` 选项，例如：

OpenOCD 启动时，会先处理命令行提供的配置命令；如果未指定 `-c` 或 `-f file.cfg`，则读取 `openocd.cfg`。

**OpenOCD服务端启动成功后，另开一个终端启动GDB或者telnet进行调试：**

​

```
telnet localhost 4444
> reset halt
> flash erase_sector 0 0 7
> flash write_image firmware.bin 0x08000000
> resume
> exit
```

## 2.6 常用命令

无论是在 Telnet 控制台（`telnet localhost 4444`）还是通过`-c`参数传递，均可使用以下常用命令

**1）常规命令**

| 命令                        | 作用                                        |
| ------------------------- | ----------------------------------------- |
| `init`                    | 初始化调试接口和目标芯片（通常在加载配置后调用）                  |
| `reset [run\|halt\|init]` | 复位目标，`reset run`复位后运行，`reset halt`复位后暂停调试 |
| `halt`                    | 暂停目标 CPU 执行                               |
| `resume [address]`        | 恢复执行，带`address`表示从指定地址开始                  |
| `step`                    | 单步执行一条指令（进入函数）                            |

**2）内存访问**

| 命令                                | 作用                                |
| --------------------------------- | --------------------------------- |
| `mdw [addr] [count]`              | 以 32 位宽度读取内存（Memory Display Word） |
| `mdh [addr] [count]`              | 以 16 位宽度读取内存                      |
| `mdb [addr] [count]`              | 以 8 位宽度读取内存                       |
| `mww [addr] [value]`              | 以 32 位宽度写入内存                      |
| `mwh [addr] [value]`              | 以 16 位宽度写入内存                      |
| `mwb [addr] [value]`              | 以 8 位宽度写入内存                       |
| `dump_image <file> <addr> <size>` | 将内存区域保存到文件                        |
| `load_image <file> <addr>`        | 从文件加载数据到内存指定地址                    |

**3）Flash常用操作**

| 命令                                              | 作用                            |
| ----------------------------------------------- | ----------------------------- |
| `flash banks`                                   | 列出 Flash 的分区信息                |
| `flash erase_sector <bank> <first> <last>`      | 擦除 Flash 中的指定扇区               |
| `flash write_image <file> [addr]`               | 将二进制/Hex文件烧写到 Flash 的指定地址（可选） |
| `program <file> [addr] [verify] [reset] [exit]` | 烧录固件，并支持校验、复位和退出              |

**4）JTAG底层**

| 命令                                       | 作用                               |
| ---------------------------------------- | -------------------------------- |
| `irscan [tapname instruction]`           | 向 JTAG 指令寄存器扫描指定指令               |
| `drscan tapname [numbits value]`         | 向 JTAG 数据寄存器扫描指定比特序列             |
| `pathmove <tap_state0> <tap_state1> ...` | 手动控制 TAP 状态机经过指定的状态序列            |
| `scan_chain`                             | 显示 JTAG 链上所有 TAP（指令长度、IR/DR 容量等） |

​

OpenOCD 提供`drscan`和`irscan`命令，直接控制 JTAG TAP（Test Access Port）控制器的状态转换，读写指令寄存器（IR）和数据寄存器（DR）。这些命令用于绕过 OpenOCD 高层抽象，实现自定义或非标的 JTAG 序列。

### `drscan`– 数据寄存器扫描

* `drscan` _tapname_ \[numbits value] + \[-endstate tap\_state]
  * tapname: 使用`jtag newtap`命令创建的TAP名
  * **\[numbits value]**:numbit指定需要传输的比特位数，vaule要发送的数据
  * **\[endstate tap\_state]**: 其中`-endstate`是选项，tap\_state是一个枚举量，可供选择的状态名见下文
  * **示例**：`drscan mytap 8 0xAA -endstate DRPAUSE`→ 从`mytap`的 DR 移入 8 位数据`0xAA`，完成后进入`DRPAUSE`状态。

### `irscan`– 指令寄存器扫描

* `irscan` \[tapname instruction] + \[-endstate tap\_state]
  * **\[tapname instruction]**: 这个整体也是可选的，可以不加，若输入时，tapname同`drscan`，**instruction则与OpenOCD进行通信的JTAG TAP所对应jtag 命令编码(二进制码)**
  * **\[endstate tap\_state]**: 同上
  * **示例**：`irscan mytap 0x0E -endstate RUN/IDLE`→ 向`mytap`的 IR 写入指令`0x0E`，完成后回到`RUN/IDLE`。
* `TAP state names` (`irscan`和`drscan`中tap\_state可以选择其中一种)
  * **RESET:** 上电或硬件复位后的初始状态（Test-Logic-Reset）
  * **RUN/IDLE:** 空闲状态，TAP 不执行任何移位操作。
  * **DRSELECT:** 选择数据寄存器路径的入口。从 RUN/IDLE 进入后转向 DR 操作。
  * **DRCAPTURE:** 将目标 DR（如边界扫描寄存器）的当前值捕获到移位寄存器中
  * **DRSHIFT:** 在 TCK 下逐位移出捕获的数据，同时移入新数据
  * **DREXIT1:** DRSHIFT 后进入，用于决定是暂停（→ DRPAUSE）还是直接更新（→ DRUPDATE）。
  * **DRPAUSE:** 暂停数据移位，可在此重新配置或等待。
  * **DREXIT2:** 从 DRPAUSE 恢复移位后进入，准备结束移位。
  * **DRUPDATE:** 将移位寄存器中的新数据锁存到目标 DR 中，使其生效。
  * **IRSELECT:** 选择指令寄存器路径的入口
  * **IRCAPTURE:** 将固定值（如 IDCODE 低位）加载到 IR 移位寄存器中，准备移出
  * **IRSHIFT:** 在 TCK 上升沿将 IR 数据逐位移出，同时在下降沿移入新指令
  * **IREXIT1:** IRSHIFT 后进入，用于决定是暂停（→ IRPAUSE）还是直接更新（→ IRUPDATE）
  * **IRPAUSE:** 允许暂停指令移位，通常用于低速调试或分块写入。
  * **IREXIT2:** 从 IRPAUSE 恢复移位后，进入此状态并准备结束移位。
  * **IRUPDATE:** 将移入的新指令从移位寄存器锁存到指令寄存器中，使新指令生效。

​

# 三、GraceC方案

## 3.1 JTAG2APB模块

对于访问Efuse和整个SoC的寄存器空间，使用到了自研的jtag2apb模块，该模块的主要作用把JTAG下发的指令和数据转化为apb3的总线读写请求。

可配置parameter参数：

| Parameter        | Description         |
| ---------------- | ------------------- |
| APB\_ADDR\_WIDTH | 默认12bit，最大可配置为32bit |
| APB\_DATA\_WIDTH | 默认配置32bit           |

**功能描述：**

* jtag转apb定义了三种指令，具体定义如下：
  * 当jtag发送的8bit指令instruction=8’h2；表示APB的write请求；
  * 当jtag发送的8bit指令instruction=8’h3；表示APB的read 地址；
  * 当jtag发送的8bit指令instruction=8’h4；表示APB的read 数据；
* 写操作：
  * 对于jtag2apb实现apb write操作：再IR阶段发送指令为instruction=8’h2；根据APB配置的地址和数据位宽，然后再DR阶段发送写的地址和数据，通过DR阶段发送的数据格式为\{APB\_DATA\_WIDTH,APB\_ADDR\_WIDTH};
* 读操作：
  * 对于jtag2apb实现apb read操作：需要完成两个读操作，第一次是把apb的read地址发送过来，把上一次read data 通过jtag shift出来；第二次操作把第一次发起的读操作的数据shift出来；具体的操作
    * 在IR阶段发送instruction=8’h3，在DR阶段发送地址\{APB\_ADDR\_WIDTH}；
    * 在IR阶段发送instruction=8’h4，在DR阶段发送\{APB\_DATA\_WIDTH\{1’b1}}；
    * 在IR阶段发送instruction=8’h3，在DR阶段发送地址\{APB\_ADDR\_WIDTH}；
    * 在IR阶段发送instruction=8’h4，在DR阶段发送\{APB\_DATA\_WIDTH\{1’b1}}；

**OpenOCD实现：**

```
openocd.cfg 
├── interface/          # 调试接口配置
│   └── openjtag.cfg    
├── board/              # 单板级配置
│   └── gracec.cfg      # 组合 interface + jtag2apb TAP
├── target/             # 目标芯片配置
│   └── jtag2apb.cfg    # 定义 JTAG2APB TAP 和访问函数
```

**interface:**

​

```
# OpenJTAG (FT2232 based) configuration

adapter driver ftdi

# FTDI VID/PID 根据实际调整
ftdi vid_pid 0x0403 0x6010

# 信号线布局，根据实际调整
ftdi layout_init 0x0028 0x001b
ftdi layout_signal nSRST -data 0x0010
ftdi layout_signal nTRST -data 0x0020

# 传输协议选择JTAG
transport select jtag

# 根据实际调整
adapter speed 1000
```

​

**target:**

```
# target/jtag2apb.cfg


# 地址位宽，默认12bit
if { [info exists APB_ADDR_WIDTH] } {
    set _APB_ADDR_WIDTH $APB_ADDR_WIDTH
} else {
    set _APB_ADDR_WIDTH 12
}

# 数据位宽，默认32bit
if { [info exists APB_DATA_WIDTH] } {
    set _APB_DATA_WIDTH $APB_DATA_WIDTH
} else {
    set _APB_DATA_WIDTH 32
}

# TAP 名称
if { [info exists JTAG2APB_TAPNAME] } {
    set _TAPNAME $JTAG2APB_TAPNAME
} else {
    set _TAPNAME jtag2apb.tap
}

# ----- TAP 定义 -----

jtag newtap jtag2apb tap -irlen 8 -ircapture 0x1 -irmask 0xFF

# ----- 指令码定义 -----
set APB_WRITE_IR       0x02
set APB_READ_ADDR_IR   0x03
set APB_READ_DATA_IR   0x04

# ----- APB 写操作 -----
proc apb_write { addr data } {
    global _TAPNAME APB_WRITE_IR
    global _APB_ADDR_WIDTH _APB_DATA_WIDTH

    set bits [expr $_APB_ADDR_WIDTH + $_APB_DATA_WIDTH]
    # 将数据拼接 (data << addr_width) | addr
    set scan_value [expr (($data << $_APB_ADDR_WIDTH) | ($addr & ((1 << $_APB_ADDR_WIDTH) - 1)))]

    irscan $_TAPNAME $APB_WRITE_IR -endstate RUN/IDLE
    drscan $_TAPNAME $bits $scan_value -endstate RUN/IDLE
    # 写完后回读反馈
}

# ----- APB 读操作 -----
proc apb_read { addr } {
    global _TAPNAME APB_READ_ADDR_IR APB_READ_DATA_IR
    global _APB_ADDR_WIDTH _APB_DATA_WIDTH

    # 第一步：发送读地址指令，同时移出上一次读取的数据
    irscan $_TAPNAME $APB_READ_ADDR_IR -endstate RUN/IDLE
    drscan $_TAPNAME $_APB_ADDR_WIDTH $addr -endstate RUN/IDLE
    # 第二步：发送读数据指令，移出本次读取的数据
    # 数据阶段填入全 1
    set dummy [expr (1 << $_APB_DATA_WIDTH) - 1]
    irscan $_TAPNAME $APB_READ_DATA_IR -endstate RUN/IDLE
    drscan $_TAPNAME $_APB_DATA_WIDTH $dummy -endstate RUN/IDLE
    
    irscan $_TAPNAME $APB_READ_ADDR_IR -endstate RUN/IDLE
    drscan $_TAPNAME $_APB_ADDR_WIDTH $addr -endstate RUN/IDLE


    irscan $_TAPNAME $APB_READ_DATA_IR -endstate RUN/IDLE
    set read_value [drscan $_TAPNAME $_APB_DATA_WIDTH $dummy -endstate RUN/IDLE]

    return $read_value
}

# ----- 可选：初始化时检查 TAP 是否存在 -----
proc jtag2apb_init {} {
    echo "JTAG2APB module initialized."
    echo "APB address width = $_APB_ADDR_WIDTH bits"
    echo "APB data width   = $_APB_DATA_WIDTH bits"
}

# 将初始化函数注册到启动事件
target init hook jtag2apb_init
```

​

**Board:**

```
# board/gracec_jtag2apb.cfg
# 用于 GraceC 芯片第(3)组 JTAG (访问寄存器空间/OTP/PHY)

# 1. 加载接口配置
source [find interface/openjtag.cfg]

# 2. 可选：覆盖目标参数 (若需要改变地址/数据宽度)
# set APB_ADDR_WIDTH 16
# set APB_DATA_WIDTH 32

# 3. 加载目标配置
source [find target/jtag2apb.cfg]

# 4. 其他板级初始化 (如复位配置)
# TODO


init
echo "GraceC JTAG2APB board ready."
```

​

**通过telnet调试：**

```
$ openocd -f openocd.cfg
$ telnet localhost 4444
> apb_write 0x1000 0x12345678
> apb_read 0x1000
0x12345678
```

​

## 3.2 Trace32

```
; 1. 基本配置
SYStem.RESet

SYStem.JtagClock 5MHz


; 3. 创建 APB 操作宏
APB_WRITE:
    LOCAL &addr &data

    JTAG.LOCK
    JTAG.PIN Enable
    JTAG.SHIFTTMS 1 1 1 1 1 0
    ; 1. 进入 Shift-IR，发送 IR 指令发送地址
    JTAG.SHIFTTMS 1 1 0 0
    JTAG.SHIFTIR %Byte 0x02
    ; 2. 进入 Shift-DR，发送地址+数据
    JTAG.SHIFTTMS 1 1 0 0
    JTAG.SHIFTTMS 1 0 0
    LOCAL &dr_data
    &dr_data = (&addr & 0xFFF) | ((&data & 0xFFFFFFFF) << 12)
    JTAG.SHIFTDR %Long &dr_data
    ; 3. 返回 idle
    JTAG.SHIFTTMS 1 1
    JTAG.SHIFTTMS 1 0
    JTAG.SHIFTTMS 1 0
    JTAG.PIN TMS 0
    JTAG.PIN TDI 0
    JTAG.UNLOCK
    ENDDO

APB_READ:
    LOCAL &addr &data
    JTAG.LOCK
    JTAG.PIN Enable
    JTAG.SHIFTTMS 1 1 1 1 1 0
    ; 1. 进入 Shift-IR，发送 IR 指令发送地址
    JTAG.SHIFTTMS 1 1 0 0
    JTAG.SHIFTIR %Byte 0x03
    JTAG.SHIFTTMS 1 1 0 0
    JTAG.SHIFTTMS 1 0 0
    JTAG.SHIFTDR %Word &addr
    JTAG.SHIFTTMS 1 1
    JTAG.SHIFTTMS 1 0
    ; 读取数据
    JTAG.SHIFTTMS 1 1 0 0
    JTAG.SHIFTIR %Byte 0x04
    JTAG.SHIFTTMS 1 1 0 0
    JTAG.SHIFTTMS 1 0 0
    JTAG.SHIFTDR %Long 0xFFFFFFFF
    JTAG.SHIFTTMS 1 1
    &data = JTAG.SHIFT()
    JTAG.SHIFTTMS 1 0
    JTAG.SHIFTTMS 1 0
    JTAG.PIN TMS 0
    JTAG.PIN TDI 0
    JTAG.UNLOCK
    ENDDO
    RETURN &data

; 4. 使用示例 - 读写某个 APB 寄存器
&test_val = APB_READ(0x100)
PRINT "Read APB 0x100 = 0x" &test_val
APB_WRITE(0x200, 0x5A5A5A5A)
```

​
