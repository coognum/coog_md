---
type: guide
title: GraceC TRACE32 JTAG 使用方式
status: unverified
updated: 2026-11-25
---

## Overview

先让 PowerView 连上 PowerDebug，再通过探头接到 GraceC 的目标 JTAG 端口。调试 IMC 或 CP 时，用 RISC-V CPU 调试会话。访问第三组 SOC JTAG 上的 eFuse、全局寄存器或 PHY 时，按目标选路后在 PowerView 执行对应的脚本。

  

1. ## 创建适配器配置
    

适配器配置用于指定 **PowerView → PowerDebug** 的连接方式。目标板的 JTAG 端口、TAP 和 CPU 核在后续单独选择。

1. ### Windows T32Start
    
    1. 打开 `t32start.exe`。右键 **Configuration** **Tree** **→ Add → Configuration**，按 **F2** 命名，如 `GraceC-IMC`。使用同一台 PowerDebug 时，可以为 IMC、CP、SOC 分别保存配置，按需启动当前使用的一份。
        
    
    ![](https://hcnl90h70f1g.feishu.cn/space/api/box/stream/download/asynccode/?code=OThkYWY5YWJiNWEyZDJlYmQyZjg2MGVjM2E4MTEzNzdfUk53TkE4MW9NYnNWcm5sVmhzejg1emdZdGZSUGtYZ1lfVG9rZW46Sm9BMmJBWWNMb1JqQVZ4NXlQNmNMT2xRbnFoXzE3OTQzMDg5OTY6MTc5NDMxMjU5Nl9WNA&add_watermark=true&scene_type=CCM)
    
    2. 右键新配置，选择 **Add → Podbus Device Chain**。右键该链，添加与实物匹配的 **Power Debug** 型号，目前使用的是 **Power Debug PRO**。
        
    
    ![](https://hcnl90h70f1g.feishu.cn/space/api/box/stream/download/asynccode/?code=ZTEzNWZlNGYxYWQ5MzUwNjgyZTE2ZDg5ZGJjNzQ5NWNfWVBpdWNCdm9ZcmxmeXJIWTd5QkVjZXZrNldYNnZyU01fVG9rZW46VFBSQmJJUFhab3FOczB4a1FtZWNuZWRSbk5lXzE3OTQzMDg5OTY6MTc5NDMxMjU5Nl9WNA&add_watermark=true&scene_type=CCM)
    
    3. 在 Power Debug 节点下添加 **PowerView Instance**，将 **Target** 选为 **RISC-V**。
        
    
    ![](https://hcnl90h70f1g.feishu.cn/space/api/box/stream/download/asynccode/?code=Y2NjYjE2Y2ZiZjBiZWU3YjdjZGYxYjYwOTc5Njg5ZDZfSzlTc1pPZlpjbmd4blQxcUtoZllWOFhXbjZVNUVuUEVfVG9rZW46U1FQeGJJUmtyb1F5MjZ4SWlEc2NmZE80bjdkXzE3OTQzMDg5OTY6MTc5NDMxMjU5Nl9WNA&add_watermark=true&scene_type=CCM)
    
    ![](https://hcnl90h70f1g.feishu.cn/space/api/box/stream/download/asynccode/?code=OGM0YmIzYzNhZTg1ZmVlNzM5NzY4MzJlY2U3YzZhMmFfN3hDcFVjdFZ2anpMWEJQNDBTQVgwSTBNM0RJd2NwRVVfVG9rZW46REFESWJnbldhb0phMnZ4bDBNRGNXWk5ablFkXzE3OTQzMDg5OTY6MTc5NDMxMjU5Nl9WNA&add_watermark=true&scene_type=CCM)
    
    4. ###   连接设备
        
    
      按板卡和探头的连接器定义，在目标断电时接好探头。核对插头方向、**GND、VTref、TCK、****TMS****、****TDI****、TDO**。按原理图接复位线，区分 TAP 复位 **nTRST** 和系统复位 **nRESET/nSRST**。上电后确认目标参考电压、调试域时钟和复位状态。
    
    5. 右键**PowerView Interance，选择Start，开启trace32 Debug窗口**
        
        ![](https://hcnl90h70f1g.feishu.cn/space/api/box/stream/download/asynccode/?code=MTFiOGU1MjZmMWYxMzZhMzAyZWEyNTA4MWJmODdjM2FfNzlNd0xBdVhNNlZOZldQdWFmQ1drZG9mOEZEUEZBVHZfVG9rZW46SU9hS2J0eUx5bzNLMFR4UXRqZGM3YVlsbmJjXzE3OTQzMDg5OTY6MTc5NDMxMjU5Nl9WNA&add_watermark=true&scene_type=CCM)
        
    6. 设置 SYStem 窗口配置目标
        
    
      打开底部 **SYStem**，也可在左下角 `B::` 命令栏输入 `SYStem.state`或者再顶部状态栏选择**CPU -> System Settings**。如果窗口显示 `Mode=Down`、`CPU=NONE`、`JtagClock=10.0MHz`，说明 PowerView 已启动，CPU 调试会话尚未建立。
    
    ![](https://hcnl90h70f1g.feishu.cn/space/api/box/stream/download/asynccode/?code=NGMxNzQyMGQ4Y2U0NjE2NjcxZTkwMTVhNWI0N2U0OTZfRUNYc0ZJTXhCY3c3WFNBU2N6RFpxelJXTUJ2Nzl0OGhfVG9rZW46SUJVcWJoRUZRb1NBNU94d2ZJWWM5VEo4bjljXzE3OTQzMDg5OTY6MTc5NDMxMjU5Nl9WNA&add_watermark=true&scene_type=CCM)
    
    7. Attach cpu
        
            在 PowerView 使用当前平台的 CPU 配置，设置 `SYStem.CPU`、JTAG 时钟和 Debug Module/hart。IMC 配置RV32，CP配置RV64。配置完成后点击Attach，成功后PowerView显示running。
        
        ![](https://hcnl90h70f1g.feishu.cn/space/api/box/stream/download/asynccode/?code=Y2FhMzM2MmYyYmE1ZDZiMmVhMDEzNmVjYzhhYWJhZTNfNVQ1akl6UmJWRnBUQURlUXJCOGFjR1V4UWxCWWxBc1hfVG9rZW46U0w1VWJaMFA3b29iNTV4b2ZwbWMzRUFRblBkXzE3OTQzMDg5OTY6MTc5NDMxMjU5Nl9WNA&add_watermark=true&scene_type=CCM)
        
    

2. ## JTAG调试
    

3. ### 调试 IMC N300 或 CP N900

#### 1. 确认核和 hart，停核读 PC

按上面的步骤完成 **Attach**。目标原来在运行时，PowerView 显示 `running`。如果已经停住，直接读取寄存器，先记录现有的停止原因。排查当前现场时，从 `Attach` 进入，保留复位前的状态。 [TRACE32 RISC-V 调试手册](https://www2.lauterbach.com/pdf/debugger_riscv.pdf#page=103)

- **IMC N300**：确认当前会话连的是 IMC JTAG，选中 IMC hart，按前文的 `RV32` 配置调试。
- **CP N900**：确认当前会话连的是 CP JTAG，并按板级配置核对目标 N900 在五核菊花链里的 TAP 和 hart。若平台已配置为一个 SMP 会话，可用 `CORE.List` 查看并选择核，也可以用 `CORE.select <逻辑核号>` 切换寄存器视图。逻辑核号按当前配置确认。SMP 会话中的 **Break** 可能暂停整组核，切换当前视图不会改变这一点。若各核分别配置为独立会话，则在目标核对应的 PowerView 窗口里操作。 [TRACE32 CORE 命令参考](https://www2.lauterbach.com/pdf/general_ref_c.pdf)

目标仍在运行时，在左下角 `B::` 输入 `Break.direct`，确认状态变为 `stopped` 后，再逐条执行：

```text
Register.view
PRINT Register(PC)
List.auto
```

`Register.view` 也可点底部 **Register** 打开。在窗口里找到单独显示的 **PC** 行，记录完整十六进制地址。CP 用 RV64 时保留完整地址，尤其注意高 32 位。`PRINT Register(PC)` 可把同一个值输出到消息区，`List.auto` 打开当前 PC 附近的源码或反汇编。第一次停核时，同时记录 **目标核/hart、停止原因、PC、当前指令、特权级、`ra`（X1）和 `sp`（X2）**，再做单步或继续运行。 [TRACE32 RISC-V 调试手册](https://www2.lauterbach.com/pdf/debugger_riscv.pdf)

#### 2. 用 PC 定位函数、源码或启动阶段

1. **有同版本 ELF**：在停核状态下执行 `Data.LOAD.Elf "firmware.elf" /NoCODE`，将文件名替换为板上实际运行的构建产物。用 `List.auto` 查看 PC 对应的函数、指令和源码。需要查看调用者时，栈和调试信息可用时，可用 `Frame.view /Caller`。如果 PC 对不上符号，先核对构建版本和运行地址，CP 启用 MMU 或代码发生重定位时尤其要核对运行时地址映射。 [TRACE32 ELF 加载说明](https://support.lauterbach.com/community/view/what-happens-behind-the-scene-when-running-d-load-to-load-an-elf-file) · [TRACE32 RISC-V 调试手册](https://www2.lauterbach.com/pdf/debugger_riscv.pdf)
2. **只有反汇编清单**：按 PC 搜带冒号的指令地址，并核对该行机器码和前后的跳转。以 IMC 仿真版本 `fad8143` 为例，`PC=0x028022AE` 对应 `memset+0x1E` 的 `lw a5,-20(s0)`。同一现场的 `ra=0x028001BC` 可回查到 `br_cli` 调用 `memset` 的返回点，说明当时已进入 BootROM C 代码。若要判断清缓冲循环是否在推进，保存首份现场后再用 `Step.Asm` 观察指令和循环变量。 [IMC BootROM 调试记录与分版本清单](jtag调试bootrom.md)
3. **CP 多核卡住**：停住相关核后，逐核记录 PC、函数和停核状态。看到某核停在等待循环时，结合其他核的位置和共享状态判断它在等谁。单次 PC 采样只能说明采样时的位置；需要确认是否到过某处时，先保存现场，再在对应版本的函数入口或指令地址设片上程序断点，检查 `Break.List` 后复现。 [TRACE32 断点命令手册](https://www2.lauterbach.com/pdf/general_ref_b.pdf)

#### 3. PC 停在异常处理函数时

当前 PC 说明停核时执行到异常处理的哪一步。要找进入异常前的位置，读取接收该 trap 的特权级对应的 CSR，再用 EPC 查同一份 ELF 或反汇编。

| Trap 进入的模式 | 回查的位置 | 同时记录 |
| --- | --- | --- |
| M-mode | `mepc` | `mcause`、`mtval`、`mtvec` |
| S-mode | `sepc` | `scause`、`stval`、`stvec` |

例如读取 M-mode 的 `mepc`，IMC RV32 用 `PRINT Data.Long(CSR:0x341)`，CP RV64 用 `PRINT Data.Quad(CSR:0x341)`。以 `mcause/scause` 区分同步异常和中断，再解释 EPC 指向的位置。若处理函数会改写这些 CSR 或允许异常嵌套，优先核对入口保存的 trap frame。 [TRACE32 CSR 访问说明](https://www2.lauterbach.com/pdf/debugger_riscv.pdf) · [RISC-V 特权架构规范](https://docs.riscv.org/reference/isa/priv/machine.html)

如果 **PC 读不到**，先看 `AREA.view`，确认已 Attach、选对 hart 且确实停核。若 hart 显示 `unavailable`，检查该核供电、时钟和复位。如果 **PC 可读但反汇编读不到**，先用静态清单定位，再检查目标地址映射和调试器的程序内存访问方式。 [TRACE32 RISC-V 调试手册](https://www2.lauterbach.com/pdf/debugger_riscv.pdf)

### PowerDebug 被占用与强制接管

PowerView 提示 `ERROR: All debug modules are already in use.` 时，常见原因是另一个 PowerView 实例仍占用同一 PowerDebug、上一次会话异常退出后连接未释放，或 AMP 多核实例没有分别配置 `CORE=1`、`CORE=2`。先确认没有其他用户或自动化任务正在调试；强制接管会中断对方会话。

在 Windows 管理员 PowerShell 中可先查看再强制结束残留进程：

```powershell
Get-Process | Where-Object ProcessName -Like 't32*'
Get-Process | Where-Object ProcessName -Like 't32*' | Stop-Process -Force
```

若进程已结束但探针仍无法连接，给 PowerDebug 断电约 10 秒后重新上电。也可在实际启动使用的 `.t32` 配置文件中，让新会话自动接管设备：

```text
PBI=
USB
CONNECTIONMODE=AUTOCONNECT

```

`CONNECTIONMODE=AUTOCONNECT` 必须位于 `PBI=` 块内；块前后留空行，块内不要插入空行。网络连接时使用对应的 `PBI=NET` 和 `NODE=`。常见文件是 `C:\T32\config.t32`，但应以快捷方式或启动命令的 `-c <配置文件>` 参数为准。通过 `t32start.exe` 启动时，也可以在 USB/Ethernet Settings 的 Connection Mode 中设置。

该选项会自动接管并重置已被占用的调试模块，不等同于安全关闭旧会话，而且官方说明其连接模式不适用于多核调试配置。AMP 多实例应正确配置每个实例的 `CORE=n`，不能用自动抢占代替多核配置。 [Lauterbach 强制连接说明](https://support.lauterbach.com/kb/articles/how-to-force-a-connection-to-a-powerdebug-which-is-already-in-use) · [TRACE32 Installation Guide](https://www2.lauterbach.com/pdf/installation.pdf)

### 加载 ELF：下载程序或只加载符号

默认命令会按照 ELF 描述把代码和数据写入目标内存、加载调试信息，并把 PC 设置到 ELF 入口，但不会主动复位处理器：

```text
Data.LOAD.Elf "D:\project\build\firmware.elf"
```

它适用于已初始化且可写的 RAM 下载场景。若代码已烧入 Flash，或者 Attach 后需要保留现场，只加载与板上固件完全匹配的符号：

```text
Data.LOAD.Elf "D:\project\build\firmware.elf" /NoCODE
```

叠加另一份 ELF 的符号且不清除已有符号时可用：

```text
Data.LOAD.Elf "D:\project\build\module.elf" /NoCODE /NoClear
```

加载报 `bus error` 时，优先检查 ELF 加载地址是否属于可写 RAM、DDR 是否已初始化，以及 Flash 是否需要专用烧写算法。源码无法显示时，核对 ELF 是否带 `-g` 调试信息、源码路径、固件版本和运行时重定位。 [TRACE32 ELF 加载行为](https://support.lauterbach.com/community/view/what-happens-behind-the-scene-when-running-d-load-to-load-an-elf-file)

### Attach 后定位当前代码并单步

Attach 保留目标原有运行状态。先确认当前 PowerView 实例和 hart 正确，再暂停并加载符号：

```text
SYStem.Mode Attach
Break.direct
Data.LOAD.Elf "D:\project\build\firmware.elf" /NoCODE

Register.view
PRINT Register(PC)
List.auto
Frame.view
Var.Local
```

`List.auto` 中标出的指令或源码行就是当前 PC。`Register.view` 查看 PC、SP 和通用寄存器，`Frame.view` 查看调用栈，`Var.Local` 查看局部变量。常用执行控制为：

```text
Step.Single   ; 单步进入函数
Step.Over     ; 单步越过函数调用
Go.Up         ; 运行到当前函数返回到调用者
Go            ; 继续运行
Break.direct  ; 再次暂停
```

源码单步跳跃通常与编译优化有关，调试构建优先使用 `-Og -g` 或 `-O0 -g`。Attach 后只能看到暂停时的位置；要回看暂停前经过的代码，需要事先配置硬件 Trace，普通单步不能恢复执行历史。

### Data.dump 查看和修改目标内存

`Data.dump` 是内存查看器，不是保存 dump 文件的命令。可以从菜单 **View → Dump...** 打开，也可以直接输入地址或 ELF 符号：

```text
Data.dump 0x80000000 /Byte
Data.dump global_buffer /Byte /SpotLight
Data.dump Register(SP) /Long /Track
```

对话框中的主要选项如下：

| 选项 | 含义 |
| --- | --- |
| Address / Expression | 起始地址、符号名或表达式，例如 `0x80000000`、`global_buffer`。 |
| HLL | 按 C/C++ 高级语言表达式解释输入；普通数值地址通常不勾选。 |
| Byte / Word / Long | 每格分别按 8/16/32 bit 显示。 |
| runtime | CPU 运行时读取；要求目标支持运行时内存访问。 |
| Track | 跟随其他窗口的引用位置，或跟随寄存器/表达式的当前值。 |
| Orient | 将窗口起点对齐到便于阅读的二次幂边界，输入地址以箭头标记。 |
| Ascii | 同时显示字节对应的 ASCII 字符。 |
| SpotLight | 高亮最近数次运行或单步中发生变化的内存，颜色逐级变浅。 |

普通访问通常要求 core 已暂停。硬件支持运行时访问时，可以选择 `runtime` 或使用 `E:` 访问类：

```text
Data.dump E:0x80000000 /Long
```

运行时访问会增加调试总线负载。读取具有“读清零”等副作用的外设寄存器也会改变系统状态，外设优先使用与芯片描述匹配的 `PER.view`。修改内存可在窗口中使用 **Modify...**，或明确执行：

```text
Data.Set 0x80000000 %Long 0x12345678
Data.Set 0x80000004 %Byte 0x5A
```

写内存可能立即改变程序行为；不要在地址、宽度和目标区域未确认时修改代码区、栈、Flash 或外设寄存器。 [TRACE32 Data.dump 参考](https://www2.lauterbach.com/pdf/general_ref_d.pdf) · [SpotLight 说明](https://support.lauterbach.com/kb/articles/how-can-i-highlight-changes-in-trace32-memory-register-and-variable-windows)

### 调试SOC Jtag

第三组 SOC JTAG 用于读取 eFuse、SoC 全局寄存器和 PHY 状态。PowerView 启动后保持 **SYStem.Mode Down**，在板级选好端口和 TAP，再从 `B::` 命令栏运行脚本。脚本通过 `JTAG.LOCK` 接管 JTAG 口，手动发送 IR/DR。这里通过寄存器回读定位现场，无需对 CPU 执行 `Attach` 或 `Break`。 [TRACE32 JTAG 命令手册](https://www2.lauterbach.com/pdf/general_ref_j.pdf)

#### 1. 接线并选通目标 TAP

1. 从 CPU 调试切换过来时，先记录需要保留的现场，结束原端口上的调试或脚本操作。待 TCK 停止后，将探头接到第三组 SOC JTAG 或切换板上的 JTAG MUX。HAPS 验证记录中，`fpga_jtag_sel[1:0]=2'b01` 选通 SOC 端口。
2. 按 GraceC JTAG 方案核对信号。PAD74/75/76 分别是 TCK/TMS/TDI，PAD77–80 对应 TDO0–3，PAD81 是低有效的 `TRESETN`。按当前板卡原理图或集成 RTL 确认目标 TAP 使用哪一路 TDO，并检查 VTref、GND 和复位释放状态。
3. 设置 `io_jtag_soc_tap_en[4:0]` 并保持稳定。单路读回时确认对应子系统的广播已关闭，目标访问路径的时钟和复位均就绪。

| 调试对象 | TAP 选择值 | 访问路径 |
| --- | --- | --- |
| eFuse | `0x01` | JTAG2APB → eFuse 控制寄存器。HAPS 验证记录还设置了 `otp_mode_sel=1`。 |
| SoC 全局寄存器 | `0x02` | JTAG2APB → SoC regbank。 |
| PHY | 例如 PCIe PHY0 `0x04`、C2C SerDes0 PHY0 `0x0A`、UCIe0 PHY0 `0x12` | 直连目标 PHY TAP，由 PHY 自己解释 IR/DR。 [完整 PHY 选路表和 HAPS 示例](Trace32%20JTAG访问PHY技术指南.md) |
| Buffer Die | Cluster 0–3 依次为 `0x03`、`0x08`、`0x09`、`0x0D` | 选定实例后，按对应 IP 的 TAP 定义扫描。具体指令和 DR 帧需核对 IP 资料。 |

#### 2. 在 PowerView 做第一次读取

以下命令在各脚本所在目录执行，也可在 `DO` 后给出带双引号的完整脚本路径。每次换目标，先按上表重新选 TAP。**TCK 以脚本实际设置为准**。库内 eFuse 和 regbank 脚本会设置 `100 kHz`，PHY 脚本默认 `25 kHz`。现有 EMU 记录的上限为 `25 kHz`，在该环境使用前，先把运行的脚本副本调到平台允许的速率。

**eFuse，选 `0x01`**

```text
DO soc_efuse_jtag.cmm READ 0 0
```

参数是 `row` 和 `col`。从 `EFUSE READ` 输出记录 `data` 和 `state`，用该版本已知的内容核对。脚本会写控制寄存器发起读请求，再等待 `read_done`，该操作用于读取 eFuse 内容。烧写另由 `WRITE` 触发，且不可逆。 [eFuse 脚本](trace32脚本/soc_efuse_jtag.cmm) · [eFuse 寄存器与时序](TRACE32%20JTAG访问eFuse技术指南.md)

**SoC 全局寄存器，选 `0x02`**

```text
DO soc_jtag_reg.cmm READ <32位地址>
```

把占位符替换为当前版本寄存器表中可安全读取且有已知值的地址，例如版本号寄存器。从 `SOC JTAG READ` 输出核对地址和值。两条桥接路径都使用 JTAG2APB 指令，但 eFuse 脚本的 APB 地址字段为 12 位，regbank 脚本为 32 位。 [SoC 寄存器脚本](trace32脚本/soc_jtag_reg.cmm)

**PHY，选对应实例**

```text
DO pcie_phy_jtag.cmm IDCODE
```

将返回的 IDCODE 与目标 PCIe PHY 的预期值核对，随后可用 `READ` 读取已知值寄存器。[PCIe PHY 脚本](trace32脚本/pcie_phy_jtag.cmm) · [PHY 调试指南](Trace32%20JTAG访问PHY技术指南.md)

#### 3. 从回读结果定位故障

| 现象 | 优先检查 |
| --- | --- |
| 回读固定全 0 或全 1，PHY BYPASS 也失败 | 先确认所选 TAP、TDO 路由和输出使能，再查 VTref、GND、TCK 与 TAP 复位。单个寄存器的全 0 或全 1 需与该寄存器预期值一起判断。 |
| eFuse `READ` 超时 | 在 `AREA.view` 记录最后一次 `STATE`，核对 `0x01`、平台 OTP 访问模式，以及 eFuse/JTAG2APB 的时钟与复位。 |
| regbank 回读和预期不符 | 核对 `0x02`、寄存器的当前版本与 32 位地址，再用另一个已知只读寄存器区分地址译码和链路问题。 |
| PHY BYPASS 通过但 CSR 读无有效位 | 再核对实际 PHY 实例及 IP 版本、CSR 地址编码、访问域时钟和复位。BYPASS 通过只能验证扫描链路。 |

记录板卡或仿真版本、TAP 选择值、TDO 路由、脚本 TCK、执行命令和 `AREA.view` 的首条异常输出。若用 `PSTEP` 单步脚本并停在 `JTAG.LOCK` 之后，先让脚本走完清理与解锁，再切换 TAP。 [TRACE32 PRACTICE 命令手册](https://www2.lauterbach.com/pdf/practice_ref.pdf)
