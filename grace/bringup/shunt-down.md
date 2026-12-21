---
title: Grace GPIO26 主动下电（Shunt Down）
updated: 2026-12-17
---

# Grace GPIO26 主动下电（Shunt Down）

2026-12-17 实板验证通过。IMC 将 PAD127 上的 LGPIO26 拉低，CPLD 执行下电。上电后 GPIO26 处于高阻态，板上有外部上拉。此时输出数据已经是 0，**切换到开漏输出才会主动拉低引脚**。

## 使用 CLI

以下命令适用于入口改名后的固件。使用 `agc gpio -h` 查看帮助，单独输入 `agc gpio` 不触发下电。

> [!warning] 执行后可能立即掉电
> 先保存日志并停止写入。命令没有二次确认，串口可能来不及返回。通用解析器使用 `atoi()`，模拟测试中 `-o abc` 也会被解析为 0。不要用非法参数在实板上试错。

```bash
agc gpio -o 0
```

## 上层调用

在 GPIO 初始化完成后，从线程上下文调用。调用前应保证 PAD127 选择 mode0，且 OUT_MASK[26] 为 1。

```c
#include "hal_gpio.h"

rt_err_t ret = hal_gpio_shunt_down();
```

1. 检查 GPIO 设备是否已初始化。通过 `GPIO_WRITE_BIT` 将 `OVAL[26]` 清零，避免沿用其他业务留下的高电平数据。写入失败则返回错误。
2. 通过 `GPIO_SET_OUTPUT_TYPE` 选择 `GPIO_OPEN_DRAIN`。驱动清除 `MODE0[26]` 并置位 `MODE1[26]`，保留同组其他引脚配置。HAL 不改写 OUT_MASK 或 IOMUX。

`RT_EOK` 只表示驱动操作成功。确认下电要观察板级电源状态。CPLD 的锁存时长和恢复上电条件仍为 `unverified`。

## 实板验证记录

以下是下电前的只读命令和实测结果。GPIO26 属于 Group 0，位掩码为 `0x04000000`。

| 只读命令 | 实测值 | 判读 |
| --- | --- | --- |
| `agc reg -o 0 -a 0x0200D008` | `0x00000000` | MODE0[26] = 0 |
| `agc reg -o 0 -a 0x0200D00C` | `0x00000000` | MODE1[26] = 0，两位组合为高阻态 |
| `agc reg -o 0 -a 0x0200D010` | `0x00000000` | OVAL[26] = 0，不能据此判断引脚电平 |
| `agc reg -o 0 -a 0x0200D044` | `0xFFFFFFFF` | OUT_MASK[26] = 1，允许更新输出 |
| `agc reg -o 0 -a 0x0400091C` | `0x00000000` | PAD_MODE_SEL7[31:30] = 0，PAD127 选择 LGPIO26 |

**单寄存器验证**。在上述状态下，实板执行 `agc reg -o 1 -a 0x0200D00C -d 0x04000000` 后成功下电。该命令会覆盖整个 MODE1，可能清除同组其他引脚的配置。日常使用上面的专用 CLI。

若未下电，先核对复用与屏蔽位。再检查 `{MODE1[26], MODE0[26]}` 是否为 `10`、OVAL[26] 是否为 0。若配置正确，测量 PAD127 电平并检查 CPLD 是否收到请求。

## 实现与依据

- 固件基线为 fw-02 分支 `shunt_down` 的提交 `5b8b6793`。在固件仓库执行 `git show 5b8b6793` 可查看完整改动。
- `test/agc_cli/grace/agc_gpio.c`（在 `5b8b6793` 中为 `agc_poweroff.c`）通过 SConscript 注册，沿用 `agc_reg.c` 的十进制解析。操作码为 0，仅要求 `-o`，参数掩码为 `0x1`。无需修改公共 CLI 框架。
- `aigc_sdk/grace/hal/gpio/hal_gpio.h` 定义 `HAL_GPIO_POWEROFF` 为 26 并声明接口。实现见同目录 `hal_gpio.c`，寄存器操作见 `aigc_sdk/grace/drivers/gpio/drv_gpio.c`。
- [MCU 参考手册第 14 章](../imc/Nuclei_Aigcic-grace_Reference_Manual.pdf#page=298) 的表 14.4～14.6 定义模式与输出数据，[表 14.15](../imc/Nuclei_Aigcic-grace_Reference_Manual.pdf#page=301) 定义输出屏蔽位。
- [SoC GPIO List](https://confluence.aigcic.com/display/SOC/soc+gpio+list) 的 PAD127 行说明外部上拉、mode0 和 CPLD 职责。[IMC System 寄存器表](../imc/regbank/AIGCIC_IMC_sys_reg.csv) 记录 IOMUX_PAD_MODE_SEL7。

[返回 Bring-up 索引](index.md)
