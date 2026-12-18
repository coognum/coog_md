---
type: guide
title: 用 TRACE32 JTAG 调试 Grace IMC BootROM
status: unverified
---

# 用 TRACE32 JTAG 调试 Grace IMC BootROM

Bring-up 时，如果 IMC 没有启动日志，先用 TRACE32 接入 IMC 的 JTAG，暂停目标核并读取 PC（程序计数器）。用目标版本的反汇编清单核对 PC 和指令，判断当前停在入口向量、`_start` 启动汇编，还是 BootROM C 代码。

实芯片的启动进度和断点以 [v1.0.0 BootROM 反汇编清单（历史版本）](https://github.com/coognum/coog_md/blob/d83acfd6cc3769508753fc928b7276f6a744d646/grace/jtag/gpu_fw_v1.0.0-grace-debug-bootrom.txt) 为准。第 6 节的仿真现场使用 `fad8143`。板级接线、JTAG 参数和复位行为仍待实机验证（`unverified`）。

## 1. 接到 IMC CPU 的 JTAG

1. 按当前板卡或仿真平台的接线表，在断电状态接好 TRACE32 探头。核对接口方向、GND、目标参考电压（VTref）、TCK、TMS、TDI、TDO，以及所用复位线。上电后确认目标有电，IMC 调试域有时钟，检查 IMC 核的复位状态。
2. 将板上的 JTAG 复用通路切到 **IMC CPU 调试口**，按平台要求启用调试访问。读取 PC 需要能访问 RISC-V Debug Module。SoC eFuse 或寄存器通路能扫描成功，只能说明对应 TAP 可访问。
3. 打开 RISC-V 版 TRACE32 PowerView。优先使用对应平台的 IMC `.cmm` 中的配置部分，在连接前核对 CPU、JTAG 链、Debug Module 路由、IMC hart（硬件线程）和 TCK。如果脚本包含复位、下载或设置 PC，保留现场时只执行配置部分。
4. 手动配置时，`SYStem.CPU RV32` 可作为通用 RV32 配置的起点，已有专用 CPU 配置时沿用专用配置。用 `SYStem.JtagClock` 设置平台确认可用的低速 TCK。链上有多个 TAP 时，按链路配置填写 `IRPRE/IRPOST/DRPRE/DRPOST` 等参数。反汇编清单无法确定具体核型号、hart 编号或 JTAG 链参数。 [Lauterbach RISC-V 调试手册](https://www2.lauterbach.com/pdf/debugger_riscv.pdf#page=13)

### 芯片当前状态与能否 Attach

下表以 TRACE32 已接入并选通 IMC JTAG 为前提。

| 调试模块（DM） | IMC 核                 | 能否 `Attach`、读 PC                                               |
| -------- | --------------------- | -------------------------------------------------------------- |
| 不可访问     | 未知                    | 无法 `Attach` 到 IMC。检查调试域的供电、时钟、复位和授权。                           |
| 可访问      | `unavailable`（例如仍在复位） | 可能看到核状态，暂时无法停核或读 PC。                                           |
| 可访问      | 可调试                   | 可以 `Attach`。核在运行时先用 `Break.direct` 暂停，再用 `Register.view` 读 PC。 |

只要 DM 可访问、IMC 核可调试，BootROM 尚未执行也可以 `Attach`。 [Lauterbach Attach 模式](https://www2.lauterbach.com/pdf/debugger_riscv.pdf#page=103) · [hart 不可用状态](https://www2.lauterbach.com/pdf/debugger_riscv.pdf#page=47)

## 2. 保留故障现场，读取 PC

完成平台配置后，在 PowerView 命令行依次执行：

```text
SYStem.Mode Attach
Break.direct
Register.view
List.auto
```

`Attach` 建立连接时保留目标 CPU 的运行状态，`Break.direct` 随后暂停执行。确认选中 IMC hart 且状态已暂停，再从 `Register.view` 记录 PC，并用 `List.auto` 对照当前位置的机器码和指令。如果 PC 可读而反汇编窗口无法读 ROM，可以先用静态清单定位，再排查 ROM 读取权限和调试内存访问方式。 [Lauterbach RISC-V 调试手册](https://www2.lauterbach.com/pdf/debugger_riscv.pdf#page=14)

有同版本 ELF 时，可以执行 `Data.LOAD.Elf "bootrom.elf" /NoCODE` 仅加载符号和调试信息，保留目标内存及 PC。只有 `.txt` 时，直接在清单里搜索去掉 `0x` 和前导零的 PC，例如用 `280000c:` 查 `0x0280000C`。排查现场时避免执行普通 `Data.LOAD.Elf`、`Register.Set PC` 或带复位的 `SYStem.Mode Up`。 [Lauterbach 关于 ELF 加载行为的说明](https://support.lauterbach.com/community/view/what-happens-behind-the-scene-when-running-d-load-to-load-an-elf-file)

### RV32 寄存器速查

TRACE32 的 `X0`–`X31` 是 32 位整数寄存器编号。下表列出标准 RISC-V 整数调用约定中的 ABI 名称。`PC` 单独显示，表示停核位置。`PRIV M` 表示机器模式。启动汇编或异常处理代码可以直接使用这些寄存器，分析现场时以当前指令和调用位置为准。 [RISC-V 整数寄存器约定](https://riscv-non-isa.github.io/riscv-elf-psabi-doc/#integer-register-convention)

| TRACE32 编号 | ABI 名称 | 常见用途 | 跨函数调用约定 |
| --- | --- | --- | --- |
| `X0` | `zero` | 恒为 0，写入被忽略 | 固定为 0 |
| `X1` | `ra` | 返回地址，通常指向调用指令后的下一条指令 | 调用者保存 |
| `X2` | `sp` | 栈指针，定位当前栈帧 | 被调用者恢复 |
| `X3` | `gp` | 全局指针，供链接器和代码访问相关全局数据 | 标准 ABI 保留 |
| `X4` | `tp` | 线程指针，可用于访问线程局部存储（TLS） | 标准 ABI 保留 |
| `X5`–`X7` | `t0`–`t2` | 临时寄存器 | 调用者保存 |
| `X8` | `s0` / `fp` | 保存寄存器。函数使用帧指针时也用它作 `fp` | 被调用者保存 |
| `X9` | `s1` | 保存寄存器 | 被调用者保存 |
| `X10`–`X11` | `a0`–`a1` | 前两个整数参数，也用于返回值 | 调用者保存 |
| `X12`–`X17` | `a2`–`a7` | 第 3 至第 8 个整数参数寄存器 | 调用者保存 |
| `X18`–`X27` | `s2`–`s11` | 保存寄存器 | 被调用者保存 |
| `X28`–`X31` | `t3`–`t6` | 临时寄存器 | 调用者保存 |

调用者保存表示调用方若还要使用原值，就要在调用前自行保留。被调用者保存表示被调用函数若改动该寄存器，返回前需要恢复原值。停在函数中途时，`a0`–`a7` 可能已被复用。TRACE32 中可用 `SETUP.DIS AbiNames` 让寄存器窗口和反汇编显示 ABI 名称。 [Lauterbach 寄存器命名设置](https://www2.lauterbach.com/pdf/debugger_riscv.pdf#page=32)

## 3. 用 PC 判断启动进度

下表按实芯片的 [v1.0.0 反汇编清单（历史版本）](https://github.com/coognum/coog_md/blob/d83acfd6cc3769508753fc928b7276f6a744d646/grace/jtag/gpu_fw_v1.0.0-grace-debug-bootrom.txt) 列出关键位置。查 PC 时匹配清单中带冒号的**指令地址**。例如，`0x028000F8` 搜 `28000f8:`，可看到 `jal` 跳到 `0x02803442 <br_main>`。区间内以清单列出的指令起始地址为准，压缩指令可占 2 字节。

| PC 或观测                         | 清单对应位置                                                                           | 现场判读                                                                                                                          |
| ------------------------------ | -------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| `0x02800000`                   | `vector_base`，`j _start`                                                         | 当前停在 BootROM 入口向量。单步若从此处到 `0x0280000C`，即观察到入口跳转。                                                                              |
| `0x0280000C`                   | `_start`，首条指令为 `csrc mstatus,8`                                                  | 已到达启动汇编入口。停在这一地址时，首条指令可能尚未执行。                                                                                                 |
| `0x02800010`–`0x028000F8` 中的指令 | `.init` 启动汇编主体。`0x02800020` 开始设 SP，`0x028000B0` 复制 `.data`，`0x028000D0` 清 `.bss` | 已进入启动汇编，可按指令定位进度。正常路径中，本版本 `.text` 的 LMA 和 VMA 都是 `0x02800138`，`0x02800070` 会跳到 `0x02800090`，跳过 `copy_text`（静态推导，`inferred`）。 |
| `0x028000F8` → `0x02803442`    | `jal br_main` → `br_main`                                                        | 停在 `0x028000F8` 表示已到汇编末尾的调用指令。单步跳到 `0x02803442`，或命中该地址的程序断点，即可确认已到 BootROM C 入口。                                              |
| `0x028000FC`                   | `loop`，跳回自身                                                                      | 按清单中的正常调用路径，这是 `br_main` 返回后的落点（`inferred`）。可用 `br_main` 断点复核实际路径。                                                            |
| `0x02800100` / `0x02800104`    | `early_exc_entry`，`wfi` / 跳回等待                                                   | 已到早期异常等待路径。先保留 PC、`mepc`、`mcause`、`mtval`、`mtvec`，再尝试继续或复位。用 `mepc` 回查触发位置，并结合 `mcause` 判断原因。                                 |
| 其他地址或读不到 PC                    | 在清单中查找对应代码，或检查调试连接                                                               | 先确认目标 hart、暂停状态、ROM 版本和地址映射。单次采样未落在 `.init`，只能说明暂停时的位置，启动汇编可能已经跑过。                                                            |

如果 PC 多次落在 `copy_data` 或 `clear_bss`，用指令单步观察 PC 和 `a0`/`a1` 是否推进。循环本身是初始化的一部分，单凭一次暂停的位置无法判断卡死。

## 4. 从复位复现，确认是否经过 `_start`

如果现有现场不足以判断，先记录当前寄存器和停止原因，再用平台支持的方式复位并在入口暂停。只有在平台已确认 `SYStem.Option.ResetMode`、复位影响范围和调试口可用的情况下，才用 `SYStem.Mode Up` 做复位并停核。实际能否停在入口取决于目标。 [Lauterbach RISC-V 调试手册](https://www2.lauterbach.com/pdf/debugger_riscv.pdf#page=103)

- 如果已经停在 `0x02800000`，切到汇编视图，用 **Step** 执行一条指令，确认 PC 到 `0x0280000C`。再执行一条应到 `0x02800010`，可确认 `_start` 的首条指令已执行。
- 如果停在 `_start` 之前，且 IMC hart 支持执行地址触发器，在暂停状态设置 `Break.Set P:0x0280000C /Program /Onchip`，用 `Break.List` 检查断点可用后执行 `Go`。命中时记录 PC 和停止原因。若已经停在 `_start`，可直接单步。
- 验证实芯片 `v1.0.0` 的 C 入口时，移除本次设置的 `_start` 断点，再设 `Break.Set P:0x02803442 /Program /Onchip`，检查后执行 `Go`。如果只能用一个硬件断点，两个位置依次验证。BootROM 中使用片上硬件断点，避免软件断点尝试改写指令。
- 如果断点未命中，检查它是否在目标执行该地址前已生效，复位是否清除了触发器，以及选中的 hart 和地址是否正确。若板上无法在复位释放前后及时停核，未命中不能用来判定启动汇编未执行。 [Lauterbach 断点命令手册](https://www2.lauterbach.com/pdf/general_ref_b.pdf)

## 5. 连接失败时先看哪里

| 现象 | 优先检查 |
| --- | --- |
| `Attach` 失败或扫描不稳定 | 打开 `AREA.view` 看报错。检查探头参考电压、地线、IMC JTAG 选通、链顺序和 IR 参数，再按平台支持范围降低 TCK。 |
| 能扫到 TAP，但无法停核或读取 PC | 检查是否连接到 IMC CPU 的 Debug Module、是否选中正确 hart、调试授权、IMC 时钟和复位。目标状态为 `unavailable` 时，先解决核不可用的问题。 |
| PC 可读但地址或机器码对不上 | 检查 ROM 构建版本、IMC 执行地址映射以及 PC 所在位置是否为有效指令。可用向量处 `a031` 和 `_start` 处 `30047073` 对照 ROM 内容。 |

建议在 bring-up 记录里保留板卡或仿真版本、ROM 版本、hart、连接模式、停止原因、PC 和对应指令。若进入异常等待，同时记录异常 CSR；若做了复位复现，区分复位前的现场 PC 和复位后的断点 PC。

## 6. fad8143 仿真现场示例

本次 TRACE32 寄存器截图显示 `PC = 0x028022AE`、`X1/ra = 0x028001BC`、`PRIV M`。该仿真版本的 `br_main` 入口是 `0x028035D4`。对照 [fad8143 反汇编（历史版本）](https://github.com/coognum/coog_md/blob/d83acfd6cc3769508753fc928b7276f6a744d646/grace/jtag/gpu_fw_fad8143-grace-debug-bootrom.txt) 的 `.text`：

- `0x028022AE` 是 `memset+0x1E`，指令为 `lw a5,-20(s0)`，位于逐字节写入循环中。
- `0x028001BC` 是 `br_cli` 中 `0x028001B8: jal 0x02802290 <memset>` 的返回地址。结合 PC 和 `ra`，现场与 `br_cli` 调用 `memset` 清缓冲区吻合（`inferred`）。

按正常启动路径，这表明 IMC 已经过 `_start`，进入 BootROM C 代码。`br_cli` 既可从 `br_board_init` 进入，也可在 `br_boot_process` 返回后从 `br_main` 进入。若要区分两条路径，查看 `br_cli` 的上一级调用者。单次暂停在 `memset` 循环里无法判断是否卡死。

本次截图已有可与清单匹配的 PC 和 `ra`，说明采样时 TRACE32 能读取 IMC hart 的寄存器。截图本身无法区分会话是通过 `Attach` 还是复位后建立的，也无法确认复位期间是否能连接。
