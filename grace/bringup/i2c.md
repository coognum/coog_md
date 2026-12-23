---
title: Grace I²C Bring-up 排障记录
updated: 2026-12-23
---

# Grace I²C Bring-up 排障记录

若 PMBus 偶发返回 2，日志显示 `mask=0x10 want=1` 且恢复成功，见 [BYTE_DONE 超时复盘与双 Die 验证](pmic.md#byte_done-超时复盘)。下文记录的是更早的接收结束与恢复问题。

本次遇到两种现象。写 CT7432 量程后串口失去响应，优先查 PIN8 和 CPLD 下电记录。串口仍能执行命令、双字节读报 8 后连续报 7，则先查 I²C 接收结束时序和错误恢复。两者需要分别验证。

## 双字节读取报错

以下是同一次实板测试的执行顺序。保留最后一次单字节读，用它判断前一次失败是否影响后续访问。

| 命令 | 实测结果 |
| --- | --- |
| `agc i2c -o 0 -a 1 0x4c -r 0x00 -l 1` | `0x58`，若 RANGE=1，整数部分为 24°C |
| `agc i2c -o 0 -a 1 0x4c -r 0x00 -l 2` | 8，RT_EIO |
| `agc i2c -o 0 -a 1 0x4c -r 0xfe -l 1` | 7，RT_EBUSY。另一轮故障前读取该地址为 `0x59` |

`agc sensor -o 0` 依次读 Local、Remote1、Remote2 的 0x00、0x01、0x23，每次两字节。Local 与表中第二条命令均经 hal_i2c_read，先写寄存器地址，再用重复 START 读数据。三路分别报 8、7、7。直接用 I²C 命令也能复现，排查应从温度换算之前开始。

`agc sensor -o 1` 在 I²C0、0x40 读电压寄存器 0x02 时已报 7，尚未读到电流和功率。该控制器独立于 I²C1，应单查启动时功耗传感器的双字节厂商 ID 读取及校准结果。板级调用未检查初始化返回值。

### 接收结束时序

故障版本在取出前一个字节后才设置末字节 NACK 和 STOP。硬件可能已经推进接收，软件错过设置时机（inferred）。尚无波形证明首次错误发生在哪个阶段。

FW `dae4156b` 的 drv_i2c_read_msg 按长度处理。

- 单字节仍手动设置 NACK 和 STOP，读取后等待 STOP 完成。
- 多字节先写 RX_SIZE，再使能 AUTO_END 并切换到读方向。取完数据后等待 BUSY 清零，检查剩余计数为零，恢复原来的 AUTO_END、方向和 ACK 配置。

### 手动 NACK、STOP 与 AUTO_END 的时序对比

两种方式期望的总线波形相同。以 TPA626（I²C0，7 位地址 `0x40`）读取 `0xFE` 为例，以下是预期顺序，尚无逻辑分析仪实测波形。地址和寄存器号由从机应答，两个数据字节由主机应答。

```text
START → 0x80 ACK → 0xFE ACK → repeated START → 0x81 ACK → 0x55 ACK → 0x49 NACK → STOP
```

**关键差异在于何时决定结束接收。** 手动方式由 CPU 根据还要从 FIFO 取几个字节来决定何时请求结束。AUTO_END 在接收开始前就把长度交给控制器，CPU 无需在两个字节之间改写 ACK 和 STOP。

| 阶段 | 芯来 SDK 手动模式 | Grace 统一 AUTO_END 模式 |
| --- | --- | --- |
| 读地址应答后 | 关闭自动结束，允许 ACK，切换读方向 | 先写 `RX_SIZE=2`，再一次写 SETUP，同时允许 ACK、使能 AUTO_END、切换读方向 |
| 第一个字节 | 等 RX FIFO 非空，取出 DATA0，软件剩余计数变为 1 | 等 RX FIFO 非空，取出 DATA0，无需修改 SETUP |
| 最后一个字节 | 先写 NACK，再请求 STOP，随后等 FIFO 非空并取出 DATA1 | 直接等 FIFO 非空并取出 DATA1，控制器按预设长度结束传输 |
| 完成判断 | 等待 `SETUP.STOP` 清零 | 等待 `BUSY=0`，核对 `RX_SIZE=0`，恢复原自动结束、方向和 ACK 配置，成功后清 EOT |

表中先后顺序是 CPU 访问寄存器的顺序。**请求 STOP 和总线上出现 STOP 是两个时刻。** FIFO 非空只说明数据可取，BYTE_DONE 也没有给出状态机暂停的保证。单字节手动读在切换方向后就请求 NACK 和 STOP，双字节读还要先等首字节入 FIFO 并取出，因此多了一段受轮询、调度和寄存器访问延迟影响的时间。AUTO_END 消除了这段软件配置时机的依赖。末字节 NACK 的具体采样时刻仍需抓波形确认。

对照来源为芯来 `nuclei-sdk-1112` 的 `soc_test_cases/ns_core0/I2C/i2c0/I2C_eeprom_polling/eeprom.c`（`Eeprom_BufferRead`）和 `SoC/ns_core0/Common/Source/Drivers/ns_i2c.c`（`I2C_Read`），以及 2026-12-21 的 `fw-01/aigc_sdk/grace/drivers/i2c/drv_i2c.c`（`drv_i2c_read_msg`）。

### 待验证：手动 NACK 和 STOP 的采样时机

2026-12-21 实板记录。芯来 SDK 的 I2C0 EEPROM 轮询示例 `Eeprom_BufferRead()` 在读取末字节前手动设置 NACK 和 STOP。推测（inferred）首字节进入 RX FIFO 后，硬件可能继续推进，CPU 取出首字节时未必还处于预期的控制窗口。NACK 或 STOP 究竟过早、过晚，或另有原因，均为 unverified。

**已有证据**（本次会话串口日志与 `fw-01` 工作区 `drivers/i2c/drv_i2c.c`，测试改动未提交）

- I²C0 读 TPA626 时，手动结束出现 `ret=8 status=0xd0009011`（BUS_ERROR）。增加 BYTE_DONE 置位、清零等待后，另一次在 `stage=rx2` 超时，`status=0x00009000 stop=0`。当时总线空闲、RX FIFO 空，不能据此确定线上发了几个字节。
- 后续单、多字节统一先写 RX_SIZE，再使能 AUTO_END 并切换读方向。正常双字节快照中，取出两字节后的剩余计数依次为 2、1，BUSY 清零后为 0 且 EOT=1。计数更新与软件取数不同步，尚不能证明手动模式的采样时刻。
- AUTO_END 早期曾出现超时和错误值。后续 TPA626 保留和移除快照各 1000 次均返回 `0x55 0x49`。移除快照后与 I²C1 CT7432（0x4C，0xFE 返回 0x59）交替读各 1000 次也通过。仅统计参数和结果可核对的命令，未覆盖同一控制器切换长度。

**后续实验**（尚未执行，保留 AUTO_END 为对照）

- [ ] 固定 `agc i2c -o 0 -a 0 0x40 -r 0xfe -l 2`。首字节出 FIFO 后延时 0、1、5、10、20、40、60、80、100、150 µs，再设置 NACK、STOP。先小样本，能正常恢复再扩至每组 1000 次。分别统计错误值、超时、BUS_ERROR、ARB_LOST 和 FIFO 满。无法恢复即暂停，丢失仲裁时不强发 STOP。
- [ ] 对比 SDK 分两次写、一次写 SETUP 同时配置 NACK 和 STOP、先 NACK 再取末字节后发 STOP。保持总线频率和负载一致，记录实测 SCL。观察成功窗口是否随 SCL 周期变化。
- [ ] 接逻辑分析仪抓 SDA/SCL，用空闲 GPIO 标记首字节出 FIFO、请求 NACK 和 STOP。另做首字节入 FIFO 后暂不读 RXDATA 的有界实验，观察 SCL 是否继续。核对两个第九时钟的应答、STOP 位置及有无第三字节。若线上两字节和结束时序均正确而软件超时，转查 FIFO 和轮询逻辑。

### 为什么后续持续报 7

驱动的 7 表示恢复路径返回 RT_EBUSY，单凭返回码无法断定 BUSY 位持续为 1。普通轮询耗尽返回 2（RT_ETIMEOUT）。

1. 传输出错且 bus_active 为真时，drv_i2c_transfer 尝试恢复，但丢弃恢复返回值，外层仍看到首次错误。8 可能来自总线错误、仲裁丢失或数据 NACK 等。
2. 仅本次已启动传输、仍是主机且未丢失仲裁等条件满足时才请求 STOP。恢复最多轮询 65536 次。BUSY、MASTER_STATE 或 STOP 任何一项未清零，都会在 soft reset 之前返回 7。角色异常或恢复后再次忙也能返回 7。
3. 下次访问若仍有故障或角色异常，入口调用 drv_i2c_recover(reg, RT_FALSE)，不会重新发送 STOP。若只有 BUSY，则走普通空闲等待。

建议在首次错误和恢复退出时分别记录控制器号、传输阶段、原始 STATUS、SETUP、RX_SIZE、原始错误和恢复返回值。同步采集 SDA/SCL，区分外设拉低、其他主机占用和内部状态机异常。丢失仲裁时不能强发 STOP。忙时强制复位或 GPIO 清总线尚未实施，需先确认 IP 约束和总线所有权。

## CT7432 切换量程后疑似下电

实板曾向 I²C1、0x4C 的 CONFIG1（0x03）写 0x04，CLI 报写成功并返回提示符。之后失去响应的原因仍为 unverified。按板端反馈，CPLD 监控 PIN8。若高限仍是默认 0x55，RANGE 从 0 切到 1 后阈值会从 85°C 降到 21°C，室温即可触发报警。报警导致 CPLD 下电为 inferred，需核对 PIN8、供电使能时序及 CPLD 锁存原因。

PIN8 在 CONFIG1 bit5 为 0 时输出 ALERT，为 1 时输出 THERM2。两者使用相同高限。ALERT 还可能因低温或远端二极管开路触发。PIN7 的 THERM 使用独立门限 0x20、0x19、0x1A，本次未写入。

固件最终目标为 **65°C**。每次初始化都写 Local、Remote1、Remote2 高限 MSB（0x05、0x07、0x15），保留 CONFIG1 其他位。下表假设小数位为默认零，驱动未改写小数位和低限。

| 目标模式 | 编码 | 执行顺序 |
| --- | --- | --- |
| Normal | 0x41 | 若需切换，先清 RANGE，再写高限 |
| Extended | 0x81 | 先写高限，成功后按需置 RANGE |

各寄存器分次写入，无回读或回滚。普通模式下预写扩展编码时的引脚行为仍待实测。不要在带自动下电保护的板上单独切换 RANGE 来复现。

## 回归与证据

恢复分支后的 IMC 编译和链接通过。修复后完整实板日志、异常恢复效果和下电因果均为 unverified。回归时记录板号、镜像提交和启动日志，重跑表中三条命令，确认连续双字节读成功且后续单字节读仍可用。再核对三路温度和电压、电流幅值、功率（mV、mA、mW），并读回 CONFIG1、高限和 PIN8 电平。

- 实板证据来自 2026-12-18 提供的 AGC 串口日志。故障镜像的精确提交未记录。
- FW `dae4156b`，相对固件仓库的 `aigc_sdk/grace/`，见 `drivers/i2c/drv_i2c.c` 第 476–638 行、`hal/i2c/device/hal_temp_sensor.{c,h}`、`hal/i2c/device/hal_power_sensor.c` 和 `board/imc/src/board.c`。命令见固件根目录下 `test/agc_cli/grace/agc_{i2c,sensor}.c`，错误码见 `rtthread/include/rtdef.h`。
- 器件依据为 CT7432AMMR.pdf，SENSYLINK Ver.1.1，第 16、21、23、29–33 页。
