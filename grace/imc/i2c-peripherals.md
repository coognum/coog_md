---
title: Grace IMC I²C 外设驱动方案
updated: 2026-12-22
status: active
---

# Grace IMC I²C 外设驱动方案

**2026-12-22 实板更新**　fw-01 已由 `pm_init()` 调用 `hal_pmic_init()`，PM Sheet 改为 1776 B，候选按固定行宽定位。新版布局、一供 8 条 Rail 的换算验证与二供待验证项见 [PMIC 遥测与 Entry Table 实板调试](../bringup/pmic.md)。下文各节保留 12 月 15 日的源码和镜像布局，旧偏移不能套用到新版。

**2026-12-15 接入状态**　IMC 启动代码注册 I²C0–3 并绑定 HAL 句柄。MUX、功率监测、温度、LED 和 EEPROM 已有设备驱动，板级初始化调用仍在 `#if 0` 内。PMIC 的型号识别、测量和调压接口也已实现，但未找到 `hal_pmic_init()` 调用点。因此总线初始化成功只能证明控制器可供调用，不能证明外设已配置或 PMIC 已可用于 DVFS。

本文按 2026-12-15 在 [116 开发环境](../index.md#固件远程开发) 读取的 FW 源码、打包表和现存镜像整理。地址和器件名称来自配置表，实际焊装及总线响应为 `unverified`。

## 1. 两张表各管什么

| 来源 | 载入时机与位置 | 驱动使用的内容 |
| --- | --- | --- |
| Board Cap，sheet 0 | Loader 按板型从 Flash 读取，FW 访问 `ILM_BASE + ENTRY_TABLE_BOARD_CAP_FROM_LOADER` | `aigc_board_cap_entry_t.i2c_periph_cfg` 确定控制器、从地址、MUX 连接、普通外设参数，以及各 PMIC 位点的电源轨数和候选数 |
| PM Entry，sheet 5 | 启用电源管理时，`pm_init()` 尝试从 Flash 独立加载 | 表中包含 PMIC 候选型号、厂商 ID、PAGE/POUT 能力、每页电压上下限、量测比例和电源轨路由。当前 FW 的 PM 结构尚未接入这些字段 |

Board Cap 的打包、SKU 寻址和 ILM 交接见 [从 Board Cap 到 PLL 寄存器](clock-reset.md#从-board-cap-到-pll-寄存器)。下述偏移均相对各自 sheet 的数据起点。当前 bringup 表中 I²C 配置从 Board Cap 的 `0x88` 开始。

## 2. 启动与总线传输

| 阶段 | 代码入口 | 实际动作 |
| --- | --- | --- |
| 设备注册 | `board/imc/src/board.c` 的 `rt_hw_board_init → rt_hw_board_pre_init → drv_i2c_init` | 每个控制器独立互斥锁，逐路复位、等待 100 µs、使能、开启 SCL 低电平超时，采用 600 MHz 输入的 Standard 模式时序表，向 RT-Thread 注册设备 |
| HAL 绑定 | `applications/sys/main.c:56 → rt_hw_board_pos_init → hal_i2c_init` | 用 `rt_device_find` 查找四个设备。任一缺失即返回错误，当前板级调用点未检查返回值 |
| 外设初始化 | `board/imc/src/board.c:387–398` | MUX、温度、功率、LED、EEPROM 的调用被禁用。随后仅在定义 `APP_USING_POWER_MGT` 时调用 `pm_init`。当前 `board/imc/build_script/rtconfig.h` 中该宏被注释，实际发布构建选项为 `unverified` |

设备层通过 `hal_i2c_write/read → hal_i2c_ctrl → dev->control → drv_i2c_ctrl → drv_i2c_transfer` 访问硬件。写操作提交一条消息。寄存器读在同一次传输内先写寄存器地址，再用重复 START 读数据。即使前置写长度为零，当前 HAL 仍提交两条消息，接入纯读设备时应核对波形。

控制器在互斥锁内等待总线空闲，轮询地址和数据阶段，出错且总线仍活跃时尝试发 STOP。驱动的 `DRV_I2C_TIMEOUT_VAL = 0x00FFFFFF` 是循环预算，不能直接换算成毫秒。不同控制器可独立工作。同一控制器的锁只覆盖一次 control，无法保证跨调用的 MUX 选路、PMBus PAGE 选择与后续访问连续执行。

## 3. 板级连接与普通外设

映射取自 `aigc_entry_gracec_bringup.xlsx` 对应的 `board_cap_entry.csv`。下表用驱动接收的从地址，未左移。普通设备实现位于 `hal/i2c/device/`。

| 总线 | 地址 | 配置项与器件 | 初始化和运行行为 |
| --- | --- | --- | --- |
| I²C0 | 0x73 | `i2c_mux` · PCA9543 | `hal_i2c_mux_init` 缓存配置并写 0x02 打开通道 1。表中 channel_mask=0x03，当前选择接口只接受 0、1、2 |
| I²C0 | 0x40 | `i2c_power[2]` · TPA626 / INA226 | 同地址的两个候选，依次比较 MFR_ID 0x5549 / 0x5449，共用一个运行时实例。写校准寄存器后提供 mV、mA、mW 读数 |
| I²C0 | 0x21、0x44–0x48 | `i2c_pmic[6]` | 六个物理位点，结合 PM Entry 选择型号并按 rail 寻址，见下一节 |
| I²C1 | 0x4C | `i2c_temp` · CT7432 | 按 range_mode 读改写 CONFIG1。支持本地、远端 1、远端 2。当前扩展模式把 12 位原始码减 1024，返回单位为 1/16 °C，调用者再除以 16 |
| I²C2 | 0x20 | `i2c_led` · TPT2955 | `hal_led_init` 缓存设备参数，提供单字节寄存器读写。灯位、方向和有效电平需由板级逻辑确定 |
| I²C3 | 0x51 | `i2c_eeprom[0]` · P24C02A | strap die_id=0，1 字节内部地址，容量 256 B，页长 8 B |
| I²C3 | 0x51 | `i2c_eeprom[1]` · GT24C64 | strap die_id=1，2 字节内部地址，容量 8192 B，页长 32 B |

**功率监测。** `hal_power_sensor.c` 使用整数公式 `CAL = 5120000000 / (current_lsb × shunt_resistor)`。当前表值 2000 和 1000000 代入后截断为 2（inferred）。代码日志将两者标为 µA/LSB 和 µΩ，实际分流电阻及量纲需与板级资料核实。电压按 1.25 mV/LSB 换算，功率 LSB 为电流 LSB 的 25 倍。两次 ID 都未命中时，当前循环仍可能使用最后一个候选写校准值。

**EEPROM。** `hal_eeprom.c` 按 die 选择一个实例，读写检查容量。写入按页剩余长度拆分，每段等待 5 ms。die_id 超界时初始化仍返回成功，调用前要确认已选中有效配置且 page_size 非零。两个同地址条目对应不同 die。

## 4. PMIC 如何从两张表定位电源轨

Board Cap 描述物理连接，PM Entry 用供应商候选记录描述器件差异，用路由表把逻辑 rail 绑定到位点和 PAGE。当前每个位点有两个候选。下表按 `hal/pm/hal_pmic.h` 的枚举顺序核对了 v1.1.2 镜像中的 12 个候选名与 8 条路由。

| 位点 | I²C0 地址 | mux_connected | 候选 0 / 1 | PAGE 0（rail ID） | PAGE 1（rail ID） |
| --- | --- | --- | --- | --- | --- |
| PMIC0 | 0x21 | 0 | X1A2G5B / MP29816 | VDD_CORE (0) | BD_VDD_SOC (1) |
| PMIC1 | 0x44 | 0 | X152C4D / MP2973 | VDD_SOC (2) | DRAM_VCC (3) |
| PMIC2 | 0x45 | 0x02 | IS6615B / TDA3872 | UCIE_VCC (4) | — |
| PMIC3 | 0x46 | 0x02 | IS6615B / TDA3872 | SRAM_VDDCE (5) | — |
| PMIC4 | 0x47 | 0x02 | IS6615B / TDA3872 | DRAM_VEQ (6) | — |
| PMIC5 | 0x48 | 0x02 | IS6615B / TDA3872 | DRAM_VPPEX (7) | — |

### 参数匹配

1. `hal_pmic_init(pm_cfg, route_cfg, rail_num)` 从 ILM 复制六个位点。按前面各位点的 supply_count 累计值定位本位点的候选组，不能仅按位点编号索引。
2. 每个 `hal_pmic_pm_cfg_t` 为 80 B，包含 8 B 名称、MFR ID 长度及最多 3 B ID、能力标志和两页各 32 B 参数。当前表的候选区从 `0xC8` 开始，12 × 80 B 后到达 `0x488`。路由区由 8 个 4 B 的 `hal_pmic_route_t` 组成，结束于 `0x4A8`（不含）。这些偏移只适用于该表布局。
3. `hal_pmic_select_supply` 按候选长度读 PMBus MFR_ID，比较成功后保存该候选。运行时 `hal_pmic_lookup_rail` 按 rail ID 查 pmic_index 和 page，检查地址非零、索引和页号有效。

### 一次访问怎样执行

以 **BD_VDD_SOC** 为例，rail 1 查到 PMIC0、PAGE 1，于 I²C0 地址 0x21 访问。若选中型号的 page_flag 有效，先写 PAGE=1，再读对应测量寄存器。VDD_CORE 与它共用同一地址，区别在 PAGE。

- **协议**　`hal_pmic_write/read` 在普通 I²C HAL 上构造 PMBus 命令，写入附带 CRC8 PEC，读取校验 PEC，块读另查长度。PEC 不匹配返回 `RT_ECRC`。
- **遥测**　按页选择 vout、iout、power 的 format、num、den。驱动按格式提取并处理符号，按 `code × num / den` 缩放。支持 POUT 时直接读取，否则由电压与电流折算功率。
- **调压**　`hal_pmic_set_voltage` 先检查 min_mv/max_mv，按 `round(target_mv × den / num)` 量化，检查 16 位范围并反算边界，按需选择 PAGE，最后低字节在前写 VOUT_COMMAND。参数有效性、实物型号和回读验证之前，不能据表内范围判断板上可调电压。
- **上层消费者**　`applications/imc/pm/pm_dvfs.c` 通过 PMIC 接口访问 VDD_CORE。板级功耗由 `pm_power_wall.c` 调用 `hal_power_sensor_get_power`，与按 rail 读取 PMIC 功率是两条路径。

## 5. 当前接入缺口与验证顺序

### 首先核对版本和内存布局

| 核对项 | 观察结果 | 影响 |
| --- | --- | --- |
| PM sheet 版本匹配 | FW 的 `pm_entry_cfg_t` 为 784 B，含 global、pw、th_wall、dvfs、idle、boost。v1.1.2 镜像 sheet 5 为 1774 B，独立 All-in-One 为 950 B | `hal/spi/flash_entry/flash_entry.c:335` 要求长度相等。当前源码若与上述任一产物组合，会在加载阶段返回错误（inferred）。这不证明 v1.1.2 当时的 FW 启动失败 |
| PMIC 初始化 | `pm_init.c` 加载 PM 表后依次初始化 DVFS、功率墙、温度墙，退出时释放表。两个 FW 副本均未检出 `hal_pmic_init` 调用 | 必须先对齐 PM 数据结构，再在消费者启动前完成 PMIC 初始化，保留所需数据副本 |
| 路由复制长度 | `hal_pmic.c:468` 起的初始化函数按 `rail_num × sizeof(hal_pmic_pm_cfg_t)` 分配并复制路由 | 8 条路由应复制 32 B，现代码会复制 640 B。若传入独立的 32 B 路由缓冲区会越界读取（inferred）。应按 `sizeof(hal_pmic_route_t)` 计算并验证源长度 |
| 候选识别失败 | ID 不相等但最后一次读取成功时，选择函数可能返回成功。初始化还会跳过失败位点并最终返回成功 | 需单独记录匹配状态，验证 mfr.len、supply_count、页数和换算因子。未匹配位点禁止参与调压 |
| MUX 和并发 | PMIC 读写使用 bus_id 和 slave_addr，未见根据 mux_connected 自动切路。MUX 初始化固定选通道 1 | 若运行期切路或多线程访问同一器件，要保护选路、选页及实际读写这个完整操作 |

### 建议验证顺序（未执行）

1. 固定 FW 提交、构建宏、镜像与板号。读取两张 sheet 的真实长度和 CRC，先对齐 PM 表版本和路由复制长度。避免仅放开编译开关就启动 DVFS。
2. 确认四个控制器均已注册并绑定，检查实际输入时钟与 Standard 时序表匹配。对照日志分清控制器缺失、BUSY、NACK、轮询超时和 PEC 错误。
3. 验证 MUX 选路，按表只读识别功率监测器与 PMIC，记录总线、地址、候选 ID、匹配结果和 PAGE。确认 EEPROM 选型与 die 对应，检查三路温度的量纲。
4. 逐 rail 对照独立测量值，检查共享 PMIC 的不同 PAGE 是否串读。确认异常路径能够禁止调压后，再安排受控调压及 DVFS 联调。

## 6. 证据范围

- FW 01 / 02 均为 `92fd1a8a`，路径相对 `aigc_sdk/grace/`。主查 `drivers/i2c/drv_i2c.c:484–690`、`hal/i2c/hal_i2c.c:15–106`、`hal/i2c/device/`、`hal/pm/hal_pmic.c:19–530`、`include/flash_layout.h`、`applications/imc/pm/pm_init.{c,h}`。PM 结构长度按源码定义并用主机 GCC 静态断言复核。
- Image Tool 为 `addced3`，路径相对 `image_tool/grace/`。对照 `table/aigc_entry_gracec_bringup/{board_cap_entry,pm_entry}.csv`、`src/entry_table.json`、`output/image_v1.1.2_gracec.bin`、`image/gpu_fw_entry_table_allinone.bin`。镜像对应的历史 FW 提交为 `unverified`。
- 本次为只读源码和镜像核对。未重新编译固件、访问板上 I²C 总线或修改电源配置。
