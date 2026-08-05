---
title: TRACE32 JTAG访问eFuse技术指南
aliases:
  - GraceC eFuse JTAG访问
  - JTAG2APB eFuse调试
tags:
  - grace
  - firmware
  - trace32
  - jtag
  - efuse
  - jtag2apb
status: validated-static
version: 1.0
date: 2026-08-05
related_script: grace_efuse_jtag.cmm
---

# TRACE32 JTAG访问eFuse技术指南

本文档说明如何使用 Lauterbach TRACE32，通过 GraceC 第三组 SOC JTAG 的 JTAG2APB 通路访问 eFuse 控制寄存器。

文档与当前脚本 `grace_efuse_jtag.cmm` 保持一致：

- JTAG2APB IR 宽度：8 bit
- APB 地址宽度：32 bit
- APB 数据宽度：32 bit
- eFuse 控制寄存器起始地址：`0x0000_0700`
- eFuse 地址字段：`row[7:0] → CTRL[29:22]`，`col[5:0] → CTRL[21:16]`
- 参数范围：`row=0x00～0xFF`，`col=0x00～0x1F`

> [!danger] WRITE不可逆
> `WRITE` 命令会立即把指定 eFuse bit 从 `0` 永久烧写为 `1`，脚本不要求二次确认。只能对已批准的空白测试位执行，禁止在密钥、启动配置、版本回滚保护或量产数据区域试写。

## 1. 快速使用

### 1.1 读取

```text
DO grace_efuse_jtag.cmm READ 0x00 0x00
```

### 1.2 烧写

```text
DO grace_efuse_jtag.cmm WRITE 0x04 0x03
```

两个参数分别写入 `JTAG_EFUSE_CTRL` 的 row 和 col 字段，不是 APB 寄存器地址。上例 `row=0x04`、`col=0x03`，组合地址字段为 `(0x04 << 6) | 0x03 = 0x0103`。

## 2. 系统访问路径

```mermaid
flowchart LR
    T32["TRACE32 PowerDebug<br/>JTAG 100 kHz"]
    PAD["第三组 SOC JTAG PAD"]
    MUX["TAP MUX<br/>TAP_EN_SEL = 5'b00010"]
    J2A["JTAG2APB<br/>IR: 0x02 / 0x03 / 0x04"]
    EFUSE["efuse_cfg<br/>APB 0x700～0x70C"]

    T32 --> PAD --> MUX --> J2A --> EFUSE
```

GraceC 的第三组 SOC JTAG 复用于 PCIe/C2C PHY、eFuse/OTP 以及全 SOC 寄存器空间访问。当前脚本访问的是 JTAG2APB 通路，因此必须选择：

```text
io_jtag_soc_tap_en[4:0] = 5'b00010
```

`5'b00001` 对应直接 eFuse TAP，不属于当前脚本的访问路径。

## 3. 硬件与环境前提

执行脚本前必须确认：

1. TRACE32 已连接第三组 SOC JTAG：`TCK`、`TMS`、`TDI`、目标 `TDO`、`TRSTN`、`VTREF` 和 `GND`。
2. `io_jtag_soc_tap_en[4:0]` 已由 PAD、strap 或测试治具配置为 `5'b00010`。
3. JTAG2APB 是当前唯一选中的 TAP，IR 宽度为 8 bit。
4. IMC、JTAG2APB 和目标 APB 域已经释放复位，相关时钟正常。
5. eFuse 读时钟可用；执行写操作时，eFuse 编程电源和物理时序满足 IP 要求。
6. 当前 TRACE32 实例没有正在执行的 CPU 调试事务。

> [!warning] TRACE32会话状态
> 脚本会执行 `SYStem.Mode Down`，随后直接控制 JTAG TAP。如果 TRACE32 正在调试 CPU，请先保存现场并停止其他 JTAG 访问。

## 4. JTAG2APB协议

### 4.1 指令定义

| IR指令 | 名称 | DR宽度与方向 | 作用 |
|---:|---|---|---|
| `0x02` | APB Write | 64 bit，TDI | 提交 `{write_data[31:0], address[31:0]}` |
| `0x03` | APB Read Address | 32 bit，TDI | 提交 32 位 APB 读地址 |
| `0x04` | APB Read Data | 32 bit，TDO | 移入 `0xFFFF_FFFF`，同时移出读数据 |
| `0xFF` | BYPASS | 实现相关 | 脚本结束时恢复旁路状态 |

### 4.2 APB写操作

逻辑 DR 定义为：

```text
DR[63:0] = {write_data[31:0], address[31:0]}
```

TRACE32 的 `%Long` 按 LSB-first 移位。因此命令中先写地址，再写数据：

```cmm
GOSUB JTAG_SetIR 0x02

; RTI -> Select-DR -> Capture-DR -> Shift-DR
JTAG.SHIFTTMS 1 0 0

; 先移入32位地址，再移入32位数据
JTAG.SHIFTREG %Long &address &write_data

; Exit1-DR -> Update-DR -> RTI
JTAG.SHIFTTMS 1 0
```

### 4.3 APB读操作

一次 APB 读由两个 JTAG 指令阶段组成：

1. 使用 IR=`0x03` 移入 32 位 APB 地址。
2. 等待 APB 请求完成。
3. 使用 IR=`0x04` 移入 32 位 dummy data，同时从 TDO 获取 APB 读数据。

关键代码：

```cmm
; 提交32位APB地址
GOSUB JTAG_SetIR 0x03
JTAG.SHIFTTMS 1 0 0
JTAG.SHIFTREG %Long &address
JTAG.SHIFTTMS 1 0

WAIT 1.ms

; 获取32位APB数据
GOSUB JTAG_SetIR 0x04
JTAG.SHIFTTMS 1 0 0
JTAG.SHIFTREG %Long 0xFFFFFFFF
&captured_data=JTAG.SHIFT()
JTAG.SHIFTTMS 1 0
```

### 4.4 流水读处理

JTAG2APB 的读数据具有流水特性。第一次 IR=`0x04` 可能返回上一笔 APB 读数据，因此脚本对同一地址执行两次完整读周期：

```mermaid
sequenceDiagram
    participant T32 as TRACE32
    participant J2A as JTAG2APB
    participant APB as APB Register

    T32->>J2A: IR=0x03, DR=address
    J2A->>APB: 发起第一次APB读
    T32->>J2A: IR=0x04, DR=0xFFFFFFFF
    J2A-->>T32: 返回旧数据，丢弃
    T32->>J2A: IR=0x03, DR=address
    J2A->>APB: 发起第二次APB读
    T32->>J2A: IR=0x04, DR=0xFFFFFFFF
    J2A-->>T32: 返回目标寄存器有效数据
```

> [!important] 读取必须执行两次
> 如果只执行一次 `0x03 → 0x04`，得到的可能是上一笔寄存器的数据。

## 5. TAP状态转换

| 操作 | TMS序列 | 结果 |
|---|---|---|
| TAP Reset | `1 1 1 1 1 0` | Test-Logic-Reset → Run-Test/Idle |
| 进入 Shift-IR | `1 1 0 0` | RTI → Shift-IR |
| 更新 IR | `SHIFTREG` 后 `1 0` | Exit1-IR → Update-IR → RTI |
| 进入 Shift-DR | `1 0 0` | RTI → Shift-DR |
| 更新 DR | `SHIFTREG` 后 `1 0` | Exit1-DR → Update-DR → RTI |

脚本初始化：

```cmm
SYStem.Mode Down
SYStem.JtagClock 100.kHz

JTAG.USECLOCK ON
JTAG.PARKSTATE RTI
JTAG.LOCK
JTAG.PIN ENable

; Test-Logic-Reset -> Run-Test/Idle
JTAG.SHIFTTMS 1 1 1 1 1 0
```

## 6. eFuse寄存器定义

| APB地址 | 寄存器 | 访问属性 | 字段 | 说明 |
|---:|---|:---:|---|---|
| `0x0000_0700` | `JTAG_EFUSE_CTRL` | RW | `[29:22] row`<br>`[21:16] col`<br>`[4] efuse_write`<br>`[0] efuse_read` | eFuse行列地址和读写请求控制 |
| `0x0000_0704` | `JTAG_EFUSE_DOUT` | RO | `[31:0] efuse_dout` | eFuse 32位读取结果 |
| `0x0000_0708` | `JTAG_EFUSE_STATE` | RO | `[9:8] efuse_gt`<br>`[4] write_done`<br>`[0] read_done` | 状态和完成标志 |
| `0x0000_070C` | `JTAG_EFUSE_TEST` | RW | `[3:1] efuse_ts`<br>`[0] efuse_te` | 测试模式；当前脚本不写入 |

## 7. 地址语义

访问过程包含两类不同地址：

| 地址类型 | 宽度 | 示例 | 用途 |
|---|---:|---:|---|
| APB寄存器地址 | 32 bit | `0x0000_0700` | JTAG2APB访问 CTRL/DOUT/STATE/TEST |
| `row` | 8 bit | `0x04` | 写入 `JTAG_EFUSE_CTRL[29:22]` |
| `col` | 6 bit字段，合法最大值`0x1F` | `0x03` | 写入 `JTAG_EFUSE_CTRL[21:16]` |

脚本接受的行列范围为：

```text
row: 0x00 ～ 0xFF
col: 0x00 ～ 0x1F
```

CTRL 基础值计算：

```cmm
&efuse_addr_field=(((&row<<6.)|&col)&0x3FFF)
&ctrl_idle=(&efuse_addr_field<<16.)&0x3FFF0000
```

读请求：

```cmm
GOSUB APB_Write 0x700 (&ctrl_idle|0x00000001)
```

写请求：

```cmm
GOSUB APB_Write 0x700 (&ctrl_idle|0x00000010)
```

> [!note] col范围
> `CTRL[21:16]` 在寄存器上占 6 bit，但当前方案规定 `col` 最大值为 `0x1F`。脚本据此限制 `col=0x00～0x1F`，不会接受 `0x20～0x3F`。

## 8. READ操作流程

```mermaid
flowchart TD
    A["校验 READ、row 和 col"] --> B["CTRL[29:22] = row<br/>CTRL[21:16] = col"]
    B --> C["等待1 us"]
    C --> D["CTRL.read = 1"]
    D --> E{"轮询 STATE.read_done<br/>超时500 ms"}
    E -->|done| F["读取 DOUT"]
    E -->|timeout| X["清请求并释放JTAG"]
    F --> G["CTRL.read = 0"]
    G --> H["打印并返回32位数据"]
```

详细步骤：

1. 校验命令、`row=0x00～0xFF` 和 `col=0x00～0x1F`。
2. 计算 `efuse_addr_field = (row << 6) | col`，再计算 `ctrl_idle = efuse_addr_field << 16`。
3. 写 `CTRL=ctrl_idle`，先给地址并确保读写请求均为低。
4. 等待 `1 µs`，大于设计建议的 `60 ns` 地址稳定时间。
5. 写 `CTRL=ctrl_idle | 0x1`，置位 `efuse_read`。
6. 轮询 `STATE[0] read_done`，总超时 `500 ms`。
7. done 到达后读取 `DOUT`。
8. 写 `CTRL=ctrl_idle`，拉低读请求。
9. 打印 row、col、组合地址字段、数据和状态，并返回 32 位数据。

示例：

```text
DO grace_efuse_jtag.cmm READ 0x00 0x00
```

可能输出：

```text
EFUSE READ  row=0x00 col=0x00 addr_field=0x0000 data=0x12345678 state=0x00000001
```

> [!note] DOUT解释
> `DOUT` 是当前 row/col 地址对应的 32 位结果。具体 bit 位置需要结合最终 RTL、eFuse IP 手册或项目 eFuse 映射表解释。

## 9. WRITE操作流程

```mermaid
flowchart TD
    A["确认目标row/col可损耗且当前为0"] --> B["组装row/col到CTRL[29:16]"]
    B --> C["等待1 us"]
    C --> D["CTRL.write = 1"]
    D --> E{"轮询 STATE.write_done<br/>超时500 ms"}
    E -->|done| F["CTRL.write = 0"]
    E -->|timeout| X["停止操作并检查状态<br/>不要立即重试"]
    F --> G["对同一row/col执行READ"]
    G --> H["输出readback"]
```

详细步骤：

1. 确认目标 row/col 属于已批准的测试区。
2. 使用 READ 或其他可信路径确认目标 bit 当前为 `0`。
3. 计算并写入 `ctrl_idle`，保持读写请求为低。
4. 等待 `1 µs`。
5. 写 `CTRL=ctrl_idle | 0x10`，置位 `efuse_write`。
6. 轮询 `STATE[4] write_done`，总超时 `500 ms`。
7. done 到达后写 `CTRL=ctrl_idle`，拉低写请求。
8. 等待 `1 µs`。
9. 针对同一 row/col 执行完整 READ，获取 readback。
10. 打印 row、col、组合地址字段、readback 和状态。

示例：

```text
DO grace_efuse_jtag.cmm WRITE 0x04 0x03
```

> [!danger] 写超时处理
> 设计说明指出，即使控制信号发生异常复位，eFuse 仍可能完成当前一笔操作。发生 `write_done` 超时、复位或 JTAG 链路中断后，不要立即重试；应先恢复硬件状态并检查 `STATE`、readback 和目标 bit，防止重复编程。

## 10. 脚本结构

| 子程序 | 作用 |
|---|---|
| `JTAG_Init` | 进入 Down、配置100 kHz、RTI、LOCK、探针使能和TAP Reset |
| `JTAG_SetIR` | 按8位IR宽度装载 `0x02/0x03/0x04/0xFF` |
| `APB_Write` | 用两个 `%Long` 提交32位地址和32位数据 |
| `APB_ReadCycle` | 完成一次地址提交和数据取回 |
| `APB_Read` | 执行两次流水读并返回第二次数据 |
| `EFUSE_WaitDone` | 轮询STATE，用 `OS.TIMER()` 实施500 ms超时 |
| `JTAG_Close` | 选择BYPASS、TMS/TDI拉低并释放JTAG锁 |
| 错误处理标签 | 尽力清请求、复位TAP、释放端口并打印诊断信息 |

## 11. 参数与返回值

### 11.1 参数

| 参数 | 说明 |
|---|---|
| `operation` | `READ` 或 `WRITE`，不区分大小写 |
| `row` | `0x00～0xFF`，写入 `CTRL[29:22]` |
| `col` | `0x00～0x1F`，写入 `CTRL[21:16]` |

### 11.2 返回值

| 操作 | 返回值 |
|---|---|
| `READ` | `JTAG_EFUSE_DOUT` 的32位数据 |
| `WRITE` | 写完成后，对同一row/col执行READ所得的32位readback |
| 错误/超时 | 无有效返回值；查看TRACE32 AREA中的 `%ERROR` 信息 |

## 12. 错误处理与清理

脚本区分三类错误：

1. 参数错误：命令不是 `READ/WRITE`，row/col缺失，row超出8位或col大于`0x1F`。
2. eFuse done 超时：`read_done` 或 `write_done` 在500 ms内未到达。
3. JTAG/PRACTICE错误：JTAG链路、TDO、复位、时钟或APB访问异常。

错误路径会尽力执行：

```text
若请求已拉高：写 CTRL=ctrl_idle 清除请求
        ↓
TAP进入 Test-Logic-Reset
        ↓
选择 BYPASS 或恢复安全状态
        ↓
TMS/TDI拉低
        ↓
JTAG.UNLOCK
```

典型错误信息：

```text
SOC JTAG eFuse access failed. Check TAP select=5'b00010,
TDO wiring, target power/reset/clock, and APB address decode.
```

## 13. 常见问题排查

| 现象 | 优先检查 | 处理建议 |
|---|---|---|
| 读值恒为 `0` 或 `0xFFFF_FFFF` | TAP选择、TDO路由、VTREF、TRSTN | 确认 `TAP_EN_SEL=0x02`，TRACE32 TDO接到JTAG2APB输出 |
| APB读值滞后一笔 | 是否只执行一次 `0x03 → 0x04` | 必须执行两次完整读周期并丢弃第一次数据 |
| `read_done` 超时 | eFuse复位、50 MHz参考时钟、APB时钟 | 确认相关域已解复位；必要时降低JTAG频率 |
| `write_done` 超时 | eFuse编程电源、目标位、控制器状态 | 不要立即重试；先清请求并检查状态与readback |
| 数据与软件视图不一致 | row/col映射、shadow更新时机 | 使用同一row/col对照RTL/IP文档和shadow/regbank |
| TRACE32报告JTAG busy | 活动CPU调试会话或端口未释放 | 停止其他访问，必要时手动 `JTAG.UNLOCK` 后重新初始化 |
| 链路不稳定 | TCK频率、信号完整性、地线、VTREF | 从100 kHz开始，稳定后再逐步提高 |

## 14. 上板验收流程

1. 连接第三组 SOC JTAG，不执行 WRITE。
2. 确认 `VTREF`、`TAP_EN_SEL=0x02`、复位和时钟。
3. 使用 READ 读取已知地址，确认没有超时。
4. 将结果与 shadow/regbank 或芯片已知数据交叉比对。
5. 由 eFuse owner 指定一个允许损耗的空白测试 bit。
6. 执行 READ，确认目标 bit 当前为 `0`。
7. 执行一次 WRITE。
8. WRITE 后按项目要求冷复位或重新加载 eFuse。
9. 再次 READ，并使用独立路径交叉验证。
10. 保存 TRACE32 日志、row、col、组合地址字段、readback、板号、电压和时间戳。

### 14.1 执行前检查表

| 检查项 | READ | WRITE |
|---|:---:|:---:|
| 第三组SOC JTAG已连接 | 必须 | 必须 |
| `TAP_EN_SEL=0x02` | 必须 | 必须 |
| IMC/JTAG2APB/APB时钟复位正常 | 必须 | 必须 |
| eFuse编程电源满足要求 | 按IP要求 | 必须 |
| 目标地址映射已确认 | 建议 | 必须 |
| 目标bit当前为0 | 不适用 | 必须 |
| 目标bit获准损耗 | 不适用 | 必须 |
| 日志保存路径已准备 | 建议 | 必须 |

## 15. 当前实现限制

1. 脚本假设 JTAG2APB 是唯一选中 TAP，没有实现多TAP的 `IR_PRE/IR_POST`、`DR_PRE/DR_POST`。
2. 脚本不会配置 `TAP_EN_SEL`；该信号必须由板级硬件或测试治具提前设置。
3. 脚本不会操作 `JTAG_EFUSE_TEST` 的 `TE/TS` 字段。
4. `500 ms` 是脚本级超时，不代表 eFuse IP 的保证完成时间。
5. eFuse APB寄存器固定使用 `0x700/0x704/0x708`；row/col分别进入 `CTRL[29:22]` 和 `CTRL[21:16]`。
6. 未连接目标板时，只能证明脚本结构和协议位宽正确，不能证明板级接线、电源和物理烧写时序正确。

## 16. 关键CMM代码

### 16.1 设置IR

```cmm
SUBROUTINE JTAG_SetIR
(
    ENTRY &instruction

    ; RTI -> Select-DR -> Select-IR -> Capture-IR -> Shift-IR
    JTAG.SHIFTTMS 1 1 0 0
    JTAG.SHIFTREG %Byte &instruction

    ; Exit1-IR -> Update-IR -> RTI
    JTAG.SHIFTTMS 1 0

    RETURN
)
```

### 16.2 32位地址APB写

```cmm
SUBROUTINE APB_Write
(
    ENTRY &address &write_data

    GOSUB JTAG_SetIR 0x02
    JTAG.SHIFTTMS 1 0 0
    JTAG.SHIFTREG %Long &address &write_data
    JTAG.SHIFTTMS 1 0

    RETURN
)
```

### 16.3 32位地址APB读

```cmm
GOSUB JTAG_SetIR 0x03
JTAG.SHIFTTMS 1 0 0
JTAG.SHIFTREG %Long &address
JTAG.SHIFTTMS 1 0

WAIT 1.ms

GOSUB JTAG_SetIR 0x04
JTAG.SHIFTTMS 1 0 0
JTAG.SHIFTREG %Long 0xFFFFFFFF
&captured_data=JTAG.SHIFT()
JTAG.SHIFTTMS 1 0
```

### 16.4 eFuse done轮询

```cmm
&deadline=OS.TIMER()+500.

WHILE (OS.TIMER()<&deadline)&&(&poll_done==0.)
(
    GOSUB APB_Read 0x708
    RETURNVALUES &poll_state

    IF (&poll_state&&done_mask)!=0x0
    (
        &poll_done=1.
    )
    ELSE
    (
        WAIT 1.ms
    )
)
```

## 17. 参考资料

1. `Grace_imc_ss_mas_v0.82 (3).docx`
   - 3.8 eFuse
   - 3.11 JTAG
2. eFuse寄存器定义截图
   - `efuse_cfg` block offset：`0x0000_0700`
3. Lauterbach《Training JTAG Interface》
   - <https://www2.lauterbach.com/pdf/training_jtag.pdf>
4. 配套脚本
   - `grace_efuse_jtag.cmm`

## 18. 修订记录

| 版本 | 日期 | 说明 |
|---|---|---|
| v1.0 | 2026-08-05 | 根据32位APB地址版本脚本生成初版技术指南 |
