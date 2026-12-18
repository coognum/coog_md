---
type: guide
title: GraceC 第三组 SOC JTAG 访问 PHY
status: unverified
---

# GraceC 第三组 SOC JTAG 访问 PHY

[pcie_phy_jtag.cmm](trace32脚本/pcie_phy_jtag.cmm) 用于选通单个 PCIe PHY 后探测链路、读取 IDCODE 和访问 CRSEL。脚本待在 TRACE32 和目标硬件上验证。

## 1. 接线和选路

1. TRACE32 接到第三组 SOC JTAG。接好探头参考电压和地。PAD74/75/76 分别是 TCK/TMS/TDI，PAD77/78/79/80 分别是 TDO0/1/2/3，PAD81 是低有效 `TRESETN`。根据目标板原理图或集成 RTL，确认该 PHY 的 TDO 实际出在哪个 PAD，以及板上是否有外部 TDO MUX，再把该路接到探头 TDO 输入。方案未列出各 PHY 到 TDO0–3 的映射。
2. 选通板卡或仿真平台的 SOC JTAG 端口。HAPS 现有记录使用 `fpga_jtag_sel[1:0]=2'b01`。在停 TCK 时，将 `io_jtag_soc_tap_en[4:0]` 设置为下表对应值，并保持稳定。单路访问前确认对应子系统的广播使能为 0。若要清除已有广播配置，先查当前版本的 IMC 寄存器定义。方案的 `0x880[0]` 示例对应 Buffer Die。
3. 释放 TAP 复位，并按目标 PHY 要求使能电源、CSR 时钟和相关复位。PCIe 5 PHY x4 还需确认 PHY 侧 `cr_para_sel=0`，该信号只允许在 `cr_para_clk` 和 `jtag_tck` 均停用时修改。脚本默认从 `25.kHz` 开始，进入 `SYStem.Mode Down` 后接管 JTAG。

| 目标 | `io_jtag_soc_tap_en[4:0]` |
| --- | --- |
| PCIe PHY0、1、2、3（x4） | `0x04`、`0x05`、`0x06`、`0x07` |
| C2C SerDes0 PHY0、1、2（x4） | `0x0A`、`0x0B`、`0x0C` |
| UCIe0 PHY0、1、2、3（x16） | `0x12`、`0x13`、`0x14`、`0x15` |
| UCIe0 PHY4、5、6、7（x16） | `0x0E`、`0x0F`、`0x10`、`0x11` |
| UCIe1 PHY0、1、2、3（x16） | `0x1A`、`0x1B`、`0x1C`、`0x1D` |
| UCIe1 PHY4、5、6、7（x16） | `0x16`、`0x17`、`0x18`、`0x19` |

选 `0x01` 会进入 eFuse JTAG2APB，选 `0x02` 会进入 SoC regbank JTAG2APB。直接 PHY 路径使用各自的 TAP 协议。已验证 eFuse 脚本提供 TRACE32 手动接管、TAP 复位和扫描状态转换的参考。

以现有 HAPS 层次中的 UCIe0 PHY0 为例，在 HAPS 控制端选路后，再到 TRACE32 执行探测。

```text
signal force -name haps_top.fpga_jtag_sel[1:0] -value 2'b01
signal force -name haps_top.u_AIGCIC_TOP.u_AIGCIC_IMC_top.u_AIGC_IMC_iomux_top.jtag_tap_en_sel[4:0] -value 5'b10010
```

## 2. 验证 TAP 链路

在脚本所在目录执行：

```text
DO pcie_phy_jtag.cmm IDCODE
```

脚本复位 TAP 后直接读取 IDCODE。将返回值与目标 PHY 的预期值核对。若读值异常，检查 TDO 选路、TAP 复位和时钟。

## 3. 读取 UniVista UCIe PHY CSR

访问 UCIe0 PHY0 时使用选路值 0x12。下表记录 UniVista UCIe-SP 的 CSR 扫描协议。地址是已编码的 chain0[11:0]，需结合 IP 的 CSR 映射确认。

| 步骤 | IR | DR | 动作 |
| --- | --- | --- | --- |
| 设置请求 | `0x9`（4 位） | chain0（16 位） | `[15:14]=00` 选择 CSR 读，`[13:12]=0`，`[11:0]` 为已编码地址 |
| 发起读 | `0xB`（4 位） | chain2（1 位） | 移入并更新 `1` |
| 取返回值 | `0xA`（4 位） | chain1（33 位） | 第一位 TDO 为有效标志。脚本按随后 32 位为 LSB-first CSR 数据解码，同时打印原始 33 位值，位序待实测 |

chain1 第一位为 0 时，可重扫 chain1 等待有效。验证时用已知复位值或可独立读取的只读 CSR 比对结果。

## 4. 访问 C2C Altaria PHY CSR

[c2c_phy_jtag.cmm](trace32脚本/c2c_phy_jtag.cmm) 适用于采用 ZeusCORE100 SF5 Altaria x4 TAP 协议的 C2C PHY。先在板卡或 HAPS 端按第 1 节选通单个 C2C TAP 和对应 TDO，再在 TRACE32 切到脚本目录执行：

```text
DO c2c_phy_jtag.cmm IDCODE
DO c2c_phy_jtag.cmm READ <0xCSR地址>
DO c2c_phy_jtag.cmm WRITE <0xCSR地址> <0x数据>
DO c2c_phy_jtag.cmm INIT_READ <0xCSR地址>
DO c2c_phy_jtag.cmm INIT_WRITE <0xCSR地址> <0x数据>
```

地址是 PHY 寄存器表给出的 32 位 CSR 地址，直接进入 `CSR_ACCESS[63:32]`。手册图 81 用 Common Block 的 `0x170` 展示帧编码。实际验证用对应实例中复位值已知的只读 CSR。

`READ` 和 `WRITE` 要求 PHY 已由 JTAG 主控。`INIT_READ` 和 `INIT_WRITE` 在同一次调用中复位 APB 接口、CSR 和 PHY，然后访问指定 CSR，并保留 JTAG 主控配置。已配置的 PHY 可使用普通读写。脚本每次调用都会复位 TAP，该操作是否清除 `APB_CONTROL` 待实板验证。可以先用 `INIT_READ` 读取一个复位值已知的 CSR，再用 `READ` 读取同一 CSR，检查跨调用时的主控状态。

### READ 的扫描顺序

| 步骤 | 操作 |
| --- | --- |
| 接管链路 | TRACE32 进入 `SYStem.Mode Down`，配置 25 kHz、锁定 JTAG、复位 TAP 并进入 Run-Test/Idle。 |
| 选择请求 IR | 发送 4 位 `CSR_ACCESS`（IR `0x3`）。 |
| 提交读请求 | 在同一次 Shift-DR 中按 LSB-first 发送 32 位零数据、32 位 CSR 地址、1 位读写标志 `0`。Update-DR 后回到 Idle，再补 8 个 TCK。 |
| 采集结果 | 选择 `CSR_READBACK`（IR `0x6`），一次 Shift-DR 采集 32 位 TDO。PHY 先送 bit 31，TRACE32 将首位放入原始值的 bit 0，因此脚本反转位序后打印并返回 CSR 值。 |
| 释放链路 | 选择 BYPASS（IR `0xF`），从 Idle 解锁 JTAG。 |

`WRITE` 用传入的数据替换帧中的 32 位零数据，并设置读写标志为 `1`。脚本打印已发出的写请求。需要确认写入效果时，根据寄存器的访问语义执行读回比对。

### 初始化依据与验证状态

Altaria 数据手册 v1.0.0 §9.3.1–9.3.4（第 140–144 页）给出 TAP、命令字段和时序。脚本按 §9.3.3 字段表解释 §9.3.4 的初始化示例。以下编码和等待时间待在 TRACE32 与目标板上验证。

| 控制项 | 脚本采用的序列 |
| --- | --- |
| `APB_RESET`，IR `0x4` | 按字段表的高有效定义发送 `1 → 0`。示例的顺序相反。 |
| `APB_CONTROL`，IR `0x5` | 按字段表的三个控制位发送 `1 → 5 → 7`，依次选 JTAG 主控、选 JTAG 时钟、释放 CSR 复位。该小节的 TDR Size 行写的是 1 位。 |
| `RST_CONTROL`，IR `0x7` | 发送 `0 → 2`，保持 POR 输入控制关闭，用 bit 1 释放低有效 PHY 复位。示例的 `1` 会切换到 POR 输入控制。 |
| CSR 完成时间 | 脚本给 Update-DR 后预留 8 个空闲 TCK。目标是否需要更多时钟待验证。 |

首次联调先比对 `IDCODE`，再读复位值已知的只读 CSR。探头所连 TDO、PHY 实例的 IP 版本，以及 TAP 复位后主控配置的保留行为均需按目标平台核对。

## 5. PCIe PHY CRSEL 访问

按第 1 节选通单个 PCIe PHY 和对应 TDO，确认广播关闭且 `cr_para_sel=0`。先读取并核对目标 IDCODE，再用地址和复位值已知的只读寄存器验证读回。地址参数直接填入 CRSEL 的 16 位 ADDRESS 字段。

```text
DO pcie_phy_jtag.cmm IDCODE
DO pcie_phy_jtag.cmm READ <0xCR地址>
DO pcie_phy_jtag.cmm WRITE <0xCR地址> <0x数据>
```

Synopsys PCIe 5 PHY x4 for SS 5LPE Databook（2.03a_cust5）§4.14.2、图 4-24 与表 4-16/4-17 给出 8 位 IR、32 位 IDCODE DR 和 18 位 CRSEL DR。IDCODE 的 IR 为 `0x01`，CRSEL 的 IR 为 `0x31`。CRSEL 按 LSB-first 移入，`[17:16]` 为 CMD，`[15:0]` 为地址或写数据。

- `READ` 提交 `READ (11)` 与地址，在 Run-Test/Idle 送出 128 个 TCK（手册要求至少 100 个），随后用 `DATA (10)` 扫出前一次读取的结果。脚本同时打印原始 18 位 TDO 和按低 16 位解释的返回值。低 16 位取值属于 `inferred`，待实板验证。
- `WRITE` 先以 `ADDR (00)` 锁存地址，再以 `WRITE (01)` 提交数据。写后预留 128 个空闲 TCK。命令回显表示写帧已提交，写入效果按寄存器访问语义读回确认。

## 6. SOC JTAG 广播配置与逐路回读

广播使能后，对应子系统内所有 TAP 接收同一份 TDI。PAD 选路决定回读的 TDO 路径。以 PCIe 为例，广播可用于给同组 PHY 下发相同配置，关闭广播后逐个 PHY 检查结果。

| IMC 寄存器 | 字段 | 用途 |
| --- | --- | --- |
| `0x4000880`，`JTAG_CTRL`，RW | bit 0 / 1 / 2 / 3 | 分别使能 Buffer Die / PCIe / SerDes / UCIe 广播 |
| `0x4000700`，`STRAP_INFO`，RO | `jtag_tap_en_sel[25:21]` | 回读 `io_jtag_soc_tap_en[4:0]` 对应的选路值，计算式为 `(STRAP_INFO >> 21) & 0x1F` |

1. **进入 IMC 寄存器通路。** 确认 IMC 已释放复位且有可用时钟。在 TCK 停止时通过板级 PAD 或 HAPS 控制端将 `io_jtag_soc_tap_en` 设为 `0x02`，选通 SoC regbank JTAG2APB。用 [soc_jtag_reg.cmm](trace32脚本/soc_jtag_reg.cmm) 读取 `0x4000700`，检查 `[25:21]` 是否为 `0x02`，再读取 `0x4000880` 保存原值。选路由 PAD 或平台控制端设置，`STRAP_INFO` 字段只读。
2. **打开目标组广播。** PCIe 掩码为 `0x2`。以旧值按位或掩码得到新值，用 `WRITE` 写回 `0x4000880`，再读回核对目标位。保留其余位。
3. **下发相同配置。** 停 TCK，将 PAD 切到组内一个目标，例如 PCIe PHY0 的 `0x04`，并接好该路 TDO。对 PCIe PHY 确认 `cr_para_sel=0`。用 PCIe 脚本发出要广播的 `WRITE`。所有已使能的 PCIe TAP 接收同一写帧，当前 TDO 回显只对应所选路径。
4. **关闭广播。** 停 TCK，切回 `0x02`。重新读取 `0x4000880`，将当前值与 `0xFFFFFFFD` 按位与，写回并确认 bit 1 已清零。
5. **逐路回读。** 停 TCK 后依次选通 PCIe PHY0–3（`0x04`–`0x07`）及对应 TDO，用 PCIe 脚本的 `READ` 分别核对寄存器值。

```text
DO soc_jtag_reg.cmm READ 0x4000700
DO soc_jtag_reg.cmm READ 0x4000880
DO soc_jtag_reg.cmm WRITE 0x4000880 <计算后的32位十六进制值>
DO soc_jtag_reg.cmm READ 0x4000880
```

例如 `JTAG_CTRL` 初值为 `0x00000000` 时，打开 PCIe 广播写 `0x00000002`。关闭时若当前值仍为 `0x00000002`，写 `0x00000000`。该流程依据 GraceC JTAG 方案和 IMC 寄存器表，待实板验证。

## 依据与验证状态

- `GraceC_jtag方案.docx` 的 SOC JTAG PAD、JTAG 复用关系及广播模式章节提供板级选路和信号定义。HAPS 层次沿用库内 SOC JTAG 验证记录。
- 已验证的 `soc_efuse_jtag.cmm` 提供手动 JTAG 操作参考。Lauterbach 命令手册确认 `JTAG.SHIFTREG` 在最后一位退出 Shift，`JTAG.SHIFT()` 按 LSB-first 返回最多 64 位。 [TRACE32 JTAG 命令手册](https://www2.lauterbach.com/pdf/general_ref_j.pdf)
- UniVista UCIe-SP PHY User Guide（000-00328 Rev. 0.50）§3.9、§4.8.1、§4.8.3 给出 UCIe CSR 链与读顺序。Synopsys PCIe 5 PHY x4 for SS 5LPE Reference Manual（2.01a_cust5）§1.5、§1.8 给出 CR 选择及 JTAG 信号。
- 目标板的 TDO 映射、实际 PHY 版本、CSR 地址与返回数据仍为 `unverified`。
