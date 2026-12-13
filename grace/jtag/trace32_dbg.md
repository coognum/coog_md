---
title: TRACE32 调试 Grace SoC regbank 寄存器
type: guide
---

# TRACE32 调试 Grace SoC regbank 寄存器

[返回 JTAG 调试](index.md) · [TRACE32 连接与基本操作](trace32%20jtag使用方式.md)

Attach 到 IMC 或 CP 后，如果当前调试通路能访问目标寄存器的内存映射地址（MMIO），就可以保留当前 TAP，用 `Data.Long()` 读取、用 `Data.Set` 写入。读成功不能证明有写权限。

**Grace 验证状态（unverified）**：尚未实测 IMC、CP 直读直写目标 regbank。仓库已有独立的 [JTAG2APB 脚本](trace32脚本/soc_jtag_reg.cmm)。两条通路的地址需分别查表，不能直接套用。

## 1. 暂停 Core，先读一个寄存器

以下命令中的 `0x04000000` 仅为示例。先查当前芯片版本和所选 Core 的地址表，确认 TRACE32 当前地址空间及 MMU 映射、访问权限和寄存器宽度。示例假设地址按 4 字节对齐，允许 32 位访问。首次验证建议选有已知值、读取无副作用的版本号寄存器。

```text
Break
PRINT %Hex Data.Long(0x04000000)
```

核对输出与预期值。若要连续查看多个寄存器，先确认整个窗口覆盖的地址都可安全读取，再执行以下命令。

```text
Data.dump 0x04000000 /Long
```

若需保持 Core 运行，且目标硬件和调试配置支持运行时访问，可在运行时使用以下命令。窗口刷新会重复读取，避免覆盖读清零寄存器。

```text
Data.dump E:0x04000000 /Long
```

## 2. 修改寄存器并回读

**写入前换成允许修改的普通 RW 寄存器**，核对保留位和写入副作用，记录原值。下面各例独立使用。暂停当前 Core 并不会阻止其他 Core 或硬件更新寄存器。

### 整个 32 位寄存器写入

仅当全部位都允许写入目标值时使用。也可在 `Data.dump` 窗口选中目标值，通过 **Modify...** 修改。

```text
PRINT %Hex Data.Long(0x04000000)
Data.Set 0x04000000 %Long 0x12345678
PRINT %Hex Data.Long(0x04000000)
```

### 只修改指定位

读改写会把整个 32 位值写回。仅适用于读取无副作用、其他位可原值写回且没有并发更新的寄存器。若硬件提供专用 SET 或 CLEAR 寄存器，优先按手册使用。

将 bit[3] 置 1：

```text
Data.Set 0x04000000 %Long (Data.Long(0x04000000)|0x00000008)
```

将 bit[3] 清零：

```text
Data.Set 0x04000000 %Long (Data.Long(0x04000000)&0xFFFFFFF7)
```

将 bit[7:4] 改为 `0x5`，先清除原字段，再写入左移 4 位后的值：

```text
Data.Set 0x04000000 %Long ((Data.Long(0x04000000)&0xFFFFFF0F)|0x50)
```

执行所选命令后，用 `PRINT %Hex Data.Long(0x04000000)` 回读，对比目标字段与其余位。确认可以恢复执行后，用 `Go` 继续运行。

| 属性 | 操作注意事项 |
| --- | --- |
| RO / WO | RO 只读。WO 只写，按手册指定的状态或行为验证写入。 |
| W1C / W1S | 写 1 分别清零或置位。按字段定义写掩码，避免将读出的 1 原样写回。 |
| RC | 读取会清零，避免自动刷新、读改写和例行回读。 |

## 3. Core 访问失败时

先核对 IMC 或 CP 的地址映射、访问宽度和权限，再检查目标模块的时钟、电源域及复位状态。若能读但写入不生效，检查写保护、字段属性，以及固件或硬件是否覆盖了写入值。

若需改走独立的 JTAG2APB 通路，按[连接指南](trace32%20jtag使用方式.md)切换到 SoC 全局寄存器 TAP `0x02`。切换可能中断当前 Core 调试会话。在脚本目录执行，按桥接地址表替换占位符。写入和回读仍需符合寄存器属性。

```text
DO soc_jtag_reg.cmm READ <32位地址>
DO soc_jtag_reg.cmm WRITE <32位地址> <32位数据>
DO soc_jtag_reg.cmm READ <32位地址>
```

从 `SOC JTAG READ` 输出核对地址和值。命令细节见 Lauterbach [Data 命令参考](https://www2.lauterbach.com/pdf/general_ref_d.pdf)和 [RISC-V 调试手册](https://www2.lauterbach.com/pdf/debugger_riscv.pdf)。
