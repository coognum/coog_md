---
title: Grace USART 启动阶段接收中断风暴
updated: 2026-12-29
---

# Grace USART 启动阶段接收中断风暴

**最终方案：在 `drv_usart_dev_init()` 中将 `rx_indicate` 初始化为 `drv_usart_default_rx_ind`。** Shell 接管前，默认回调从 RX FIFO 读出并丢弃数据，避免中断源持续有效。Shell 线程运行后，`agc_shell_set_device()` 将回调替换为 `agc_shell_rx_ind`，恢复正常命令输入。需要执行的命令请等 `agcsh$` 出现后再输入。

## 现场判断

| 现象 | 优先检查 | 处置 |
|---|---|---|
| 提前输入后卡住，停止发送仍不恢复 | ISR 是否反复进入、回调是否为空、FIFO 深度是否不变 | 在使能本核中断前安装默认回调，保证每次有数据就读出一个字符 |
| CP Master 未接线也出现接收请求 | 示波器查看 Die0 USART1_RX 空闲电平和毛刺，核对板号及 J55 | 确认电路匹配后按下文设置上拉，断开外部 TX 做对照 |
| 持续输入时中断频繁，停发后 FIFO 排空、Shell 可响应 | 对比停发前后的 RXIP、FIFO 和线程进度 | 区分正常接收负载与中断源一直未撤销的情况 |
| 仅有 I²C 设备初始化报错 | 保存首次失败阶段、STATUS、SETUP 和时间戳 | 按 [I²C 排障记录](i2c.md) 独立定位，不能用串口输出夹杂字符判定因果 |

软件缺陷影响 IMC 和 CP Master。J55 对应的硬件风险仅涉及图示的 Die0 USART1_RX。两者可能叠加：悬空噪声可能提供第一个字符，旧驱动即使没有后续输入也可能持续响应同一个请求（`inferred`）。

## 问题现象

| 对象 | 触发条件与现象 | 验证进度 |
|---|---|---|
| IMC（USART0） | 进入 RTOS 前就开始输入，启动打印曾停在 `[d2d       ]: d2d init start.` | 早期提前绑定方案实板通过，最终默认回调版实板回归 `unverified` |
| CP Master（USART1） | 在 IMC 执行 `agc screen -o 1 -f 1`，CP Master 打印不全。刚出现启动打印就连续敲回车可复现，未接串口线时也报告过卡住 | 修复后实板回归 `unverified` |

最后一条打印只能说明程序执行过该位置。IMC 的这条日志来自调度器启动前的 `drv_d2d_init()`，不能据此判定 CPU 停在该函数中。

## 原因分析

USART 接收水位设为 0，RX FIFO 非空即可产生接收请求。CPU 暂时屏蔽中断时，硬件仍可接收字符。驱动把 USART 注册为 ECLIC 电平触发中断，处理函数的关键逻辑如下。

```c
if (!(sts->empty))
{
    if (pdev->dev.rx_indicate)
    {
        pdev->dev.rx_indicate(&pdev->dev, 1);
    }
}
```

旧版只在 Shell 线程入口绑定回调。`rt_thread_init()` 保存入口地址，`rt_thread_startup()` 在此启动阶段只把线程放入就绪队列，两者都没有执行 `agc_shell_thread_entry()`。

**故障路径（`inferred`）**：如果首次响应中断时 FIFO 非空且 `rx_indicate == RT_NULL`，ISR 会直接返回，未读取数据。接收请求仍有效，CPU 可能反复进入 ISR，使负责注册回调的 Shell 线程一直得不到运行机会。即使只预输入有限个字符，也可能持续触发。现场未采集连续 ISR 计数或 PC 轨迹。

## 修改前后的执行时序

两版都在 `agc_shell_thread_entry()` 中绑定 Shell。变化发生在更早的设备初始化阶段。下表按正常启动路径排列，假设在 Shell 运行前已有字符积压。

### IMC（USART0）

| 时刻 | 修改前 | 最终方案 |
|---|---|---|
| `drv_usart_full_init()` 初始化硬件并注册设备 | `rx_indicate = RT_NULL` | 注册默认回调，再使能本核 ECLIC 中断 |
| `agc_shell_init()` 完成 | Shell 线程就绪，回调为空 | Shell 线程就绪，默认回调有效 |
| 首次 `mret` 恢复全局中断，响应接收请求 | ISR 未读 FIFO，可能反复进入 | 每次回调读出并丢弃一个字符 |
| Shell 线程获得调度 | 若陷入风暴，可能执行不到这里 | 用 Shell 回调替换默认回调 |

IMC 初始化 USART0 时已使能 RXIE，但全局中断仍关闭。`rt_hw_interrupt_enable(level)` 恢复之前保存的状态，原先 MIE 为 0 就仍为 0。首次切换到线程时，`rt_hw_context_switch_to()` 执行 `mret`，将初始上下文的 MPIE 恢复到 MIE。

### CP Master（USART1）

| 时刻 | 修改前 | 最终方案 |
|---|---|---|
| IMC 初始化 USART1 硬件并使能 RXIE | 可积压输入 | 可积压输入 |
| CP Master 调用 `drv_usart_register()` | `rx_indicate = RT_NULL` | 注册默认回调，再使能本核 ECLIC 中断 |
| 首次 `mret` 后，main 执行 `hal_usart_unmask_int()` | 若有数据，ISR 无回调可读 FIFO | 默认回调已就绪，可读取积压数据 |
| Shell 线程获得调度 | 若陷入风暴，可能执行不到这里 | 用 Shell 回调替换默认回调 |

按启动时 USART1 到 CP 的路由被屏蔽的配置，main（优先级 10）通常先于 Shell（优先级 20）执行 `rt_hw_board_pos_init()` 并解屏蔽。最终方案保持线程优先级、调度顺序和中断使能时机不变。

## 解决方案

### 软件修复：驱动提供默认接收回调

最终固件改动仅涉及 `aigc_sdk/grace/drivers/usart/drv_usart.c`。默认回调直接读硬件寄存器，无需等待 Shell 设备打开、信号量或缓冲区就绪。

```c
static rt_err_t drv_usart_default_rx_ind(rt_device_t dev, rt_size_t size)
{
    drv_usart_device_t *pdev = (drv_usart_device_t *)dev->user_data;

    /* Discard pending RX data before the application binds. */
    if (!(pdev->reg->status & USART_STATUS_EMPTY))
    {
        (void)pdev->reg->rxdata.rx_data;
    }

    return RT_EOK;
}
```

在 `drv_usart_dev_init()` 中将原先的 `RT_NULL` 改为以下赋值。

```c
usart_device[id].dev.rx_indicate = drv_usart_default_rx_ind;
```

Shell 成功打开控制台后，执行 `rt_device_set_rx_indicate(dev, agc_shell_rx_ind)`。此后接收回调通过 `rt_device_read()` 取数据，写入有空间的环形缓冲区并释放信号量。默认回调已读走的字符不会交给 Shell，接管时 FIFO 中尚未读出的字符仍可能被解析。CP User 默认未启用 CLI，安装默认回调不会自动开启 Shell 或解除中断路由屏蔽。

### 为什么不需要手动清 RXIP

**调用回调本身不会清中断。消除接收水位请求的是读取 `RXDATA` 后 FIFO 深度下降。** `rx_data` 为易失寄存器字段，`(void)` 只丢弃返回值，实际读操作仍会执行。

- `UART_RXCTRL.RXCNT` 是接收水位，当前为 0。`UART_INT_EN.RXIE` 使能后，FIFO 深度大于水位就会产生请求。`UART_STATUS.RXIP`（bit 1）是只读位，深度降到水位或以下时请求撤销，无需写 1，也无需每次清空整个 FIFO。
- 例如积压 3 个字符且没有新输入，当前 ISR 每次通知处理 1 个字符。深度依次为 `3 → 2 → 1 → 0`，前两次返回后仍可能再次响应，最后一次读完才解除水位条件。持续输入或 RX 悬空产生噪声时，仍可能有高频中断。
- `UART_STATUS` 的溢出（bit 4）和奇偶校验错误（bit 5）属于写 1 清除（W1C）标志。若启用对应错误中断，需按手册单独处理。默认回调仅处理 RX 数据，不清这些错误位。

依据为 [MCU Reference Manual](../imc/Nuclei_Aigcic-grace_Reference_Manual.pdf) 第 21 章，第 457 页水位中断条件、第 460 页表 21.8 和 21.9、第 462 页表 21.10。

### 硬件措施：通过 J55 上拉 CP Master 的 RX

UART 空闲电平为高。外部串口未连接且无其他偏置时，Die0 的 USART1_RX（PAD6）可能悬空，噪声可能被识别为输入（`inferred`）。**板卡与下表原理图一致时，断电后将 J55 的 1、2 脚短接**，通过 R389 把 RX 上拉至 1.8 V。上拉不能阻止真实按键产生数据，仍需保留软件修复。

| J55 跳线帽 | 电路连接 | 对 RX 的影响 |
|---|---|---|
| **1–2 短接** | Pin 1 经 R389（10 kΩ）接 DIE0_VDD_1P8V，Pin 2 经 R524（0 Ω）接 DIE0_UART1_RX | 推荐配置，外部 TX 未驱动时保持空闲高电平 |
| 2–3 短接 | Pin 2 经 Pin 3、R390（100 Ω）接 GND | 强下拉，不用于正常 UART 接收 |
| 不装跳线帽 | Pin 2 不接上述上下拉支路 | J55 不提供偏置，实际电平取决于其他连接 |

**实板验证（`unverified`）**

1. 断电并断开串口适配器，记录原跳线位置。核对板卡版本、Pin 1 标记、R389 和 R524 的贴装与阻值，勿凭跳线座朝向判断编号。
2. 保持固件不变，对比原配置与 1–2 短接配置，每次更换跳线前断电。未接串口时，用示波器观察 J55 Pin 2 是否稳定在约 1.8 V，并通过 IMC 侧检查 CP Master 启动状态。
3. 接回电平兼容的串口适配器，验证正常收发和启动时预输入。分别记录未接线和接线结果，避免把适配器 TX 提供的空闲高电平当作板上上拉效果。

J55 配置依据为 2026-12-18 调试会话中提供的 Die0 UART1 原理图片段，当前板卡实际贴装及上拉后的效果尚未确认。PAD6 在 Mode0 下是否受 LGPIO33 内部上拉控制也为 `unverified`，不能仅凭寄存器回读判断。

## I03 启动输入实测（2026-12-29）

现场依据为本次联调的网页串口回显和发送记录。Host 执行重启，观察 I03 Die0 IMC（COM14，115200）。仅向该端口发送小写 `a`，不发回车。启动日志显示 `Commit: v1.0.0-bringup_start-de0f5eb1`。这是 Host 重启测试，未验证断电冷启动。

| 场次 | 网页端操作与覆盖范围 | 本轮新日志 |
|---|---|---|
| 无主动输入参考 | 首次未赶上发送窗口，自动化发送 0 个字符。未控制其他输入来源 | 见 PMIC[5] 配置及 `agcsh$`，未见 I²C 失败 |
| 逐键输入 | 共发送 46 个字符。第 35–46 次采样覆盖镜像加载、IMC 和 I²C 初始化，约每 100 ms 一次 | PMIC[0]–[5] 全部识别，出现 `agcsh$`，未见 I²C 失败 |
| 批量连续输入 | 启动前开始，每批 128 个字符，批间不主动等待。加载到电源管理初始化期间记录到 14 批，约 1,792 个字符 | 见 PCA9543 和 TPA626 配置，PMIC[0]–[5] 全部识别，出现 `agcsh$`，未见 I²C 失败 |

批量记录中，首末采样间隔 1.250 s，累计提交量从 34,560 增至 36,224，差值 1,664，对应约 1,331 字符/秒。14 批包含首个采样对应的一批。计数来自浏览器提交，未测 UART 线上字节数、FIFO 溢出或 ISR 频率。接管前字符可能被主动丢弃，不能依靠回显长度反推接收量。

**结论与边界**：两轮主动输入均未复现启动卡死或可见的 I²C 初始化失败。每种输入仅一次，未记录 ISR 轨迹，也未在提示符出现后执行命令验证交互。相同提交号无法区分本地未提交补丁，板上镜像与 `fw-02/usart_int` 构建产物的一致性为 `unverified`。本次未对 CP Master 注入字符，未调整 J55。串口输入是否诱发 I²C BUSY 仍为 `unverified`。

## 回归检查

1. 核对实际打包的镜像。反汇编确认默认回调在 FIFO 非空时读取 `RXDATA`，且没有中断内打印。检查 `drv_usart_dev_init()` 给实际设备实例安装了默认回调。
2. 分别测试正常启动和预输入。IMC 在 RTOS 启动前输入回车，CP Master 在刚出现打印时连续输入回车。确认均能完成启动，提示符出现后新输入的命令能够执行。无需期待默认回调已丢弃的字符回显。
3. 若复现，在 ISR 检查 `rx_indicate`、FIFO 深度和 `RXIP`。接管前应指向 `drv_usart_default_rx_ind`，接管后应指向 `agc_shell_rx_ind`。若 FIFO 已空却仍频繁进入，检查其他已使能的中断源及其状态位。

## 证据与版本

- 2026-12-15 至 12-17 记录 CP Master 复现条件。12-25 的 IMC 实板反馈对应早期方案，即在 `agc_shell_init()` 中提前绑定 Shell。该方案已撤回，不能用这次结果代替最终版实板回归。
- 2026-12-29 核对 `fw-02/usart_int`，基线 `de0f5eb1`。最终工作区仅新增默认回调并在设备初始化时注册，未改 Shell 和板级时序，已移除中断计数及调试打印。IMC Debug 编译通过，反汇编确认条件读取 RXDATA。I03 的 IMC 现场观察见上表。发布验收前需对照打包清单或镜像摘要确认实际加载版本，并补测 CP Master。
- 源码定位：`aigc_sdk/grace/drivers/usart/drv_usart.c` 中的 `drv_usart_dev_init()`、`drv_usart_irq_handler()`、`drv_usart_hw_init()`；`test/framework/shell/agc_shell.c` 中的 `agc_shell_thread_entry()` 和 `agc_shell_set_device()`。
- 启动时序：`aigc_sdk/grace/board/{imc,cp_master}/src/board.c`、`aigc_sdk/grace/applications/sys/main.c`、`rtthread/src/components.c`、`rtthread/src/scheduler.c` 和 `rtthread/libcpu/risc-v/nuclei/gcc/context_gcc.S`。
