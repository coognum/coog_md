# 一、PVT 驱动设计方案

## 1.1 文档信息

| 项目    | 内容                                                               |
| ----- | ---------------------------------------------------------------- |
| 评审基线  | `0a895402102ba10eedde9d6199688994e8288c59` (`[pvt] add pvt drv`) |
| 适用平台  | Grace / RT-Thread                                                |
| 驱动设备名 | `pvtc`                                                           |
| 编译开关  | `BSP_USING_PVT`                                                  |

本文根据提交 `0a895402` 的代码整理，用于软件、芯片和验证人员共同评审。本文描述的是该提交中的实际实现以及在emu上的验证记录。

## 1.2 背景与目标

PVT（Process、Voltage、Temperature）驱动用于访问芯片内部的工艺、供电电压和温度监测单元，并向上层屏蔽 Cluster、UCIE、PCIe 和 DMS 四类硬件实例在地址、寄存器布局及采样流程上的差异。

本方案目标如下：

- 通过统一的 RT-Thread 设备控制接口提供温度、电压和工艺原始码读取能力。
    
- 支持采样时序、平均采样模式及硬件轮询模式配置。
    
- 通过传感器 ID 映射具体寄存器基址和硬件类型。
    
- 对访问过程进行互斥保护，避免多个线程同时修改共享时钟和控制寄存器。
    
- 为后续原始码校准及物理量换算保留 HAL 接入点。
    

当前版本返回硬件原始采样码，不负责换算为摄氏度、电压值或工艺等级。

## 1.3 软件架构

![PVT 软件分层架构：业务与诊断模块经 HAL、RT-Thread pvtc 设备访问 MMIO 和 PVT 硬件](../../_attachments/grace/node/pvtc/pvt-software-architecture.png)

> 图解源文件：[`pvt-software-architecture.svg`](../../_attachments/grace/node/pvtc/pvt-software-architecture.svg)。实线箭头表示同步调用或向下访问；Driver 内四张卡片表示并列职责，不表示固定执行顺序。

各层职责：

|层级|主要文件|职责|
|---|---|---|
|公共接口|`include/hal/hal_drv_pvtc.h`|定义命令、类型、传感器 ID 和控制参数|
|HAL|`hal/pvtc/hal_pvtc.[ch]`|查找 `pvtc` 设备并封装 `rt_device_control()`|
|Driver|`drivers/pvtc/drv_pvtc.[ch]`|设备注册、互斥、参数分发、寄存器操作和采样流程|
|Board|`board/imc/src/board.c`|pre-init 初始化驱动，post-init 初始化 HAL|
|Build|Driver/HAL `SConscript`|在 `BSP_USING_PVT` 开启时参与编译|

## 1.4 硬件实例及寻址

驱动通过静态表 `g_pvtc_module_info[]` 将 `pvtc_id_e` 映射为寄存器基址和 PVT 类型，共管理 27 个实例：

|类型|实例数|ID 范围|单实例探针能力|
|---|---|---|---|
|Cluster|8|`0x000`～`0x007`|5 个温度探针|
|UCIE|2|`0x100`～`0x101`|2 个温度探针|
|PCIe|1|`0x200`|1 个温度探针|
|DMS|16|`0x300`～`0x30f`|不使用通用 `probe_id` 选择流程|

ID 的高字节用于区分硬件域，低字节用于区分域内实例。实现中不依赖 ID 连续性，而是遍历映射表查找，因此新增实例时需要同时增加枚举值、地址宏和映射项。

## 1.5 外部接口

### 1.5.1 初始化接口

rt_int32_t drv_pvtc_init(void);  
rt_err_t hal_pvtc_init(void);

- `drv_pvtc_init()` 初始化互斥锁、配置全部实例的默认参数，并注册名为 `pvtc` 的 misc 设备。
    
- `hal_pvtc_init()` 通过 `rt_device_find()` 获取设备句柄。
    
- Board 初始化顺序为：pre-init 调用 Driver 初始化，post-init 调用 HAL 初始化。
    

### 1.5.2 控制接口

rt_err_t hal_pvt_ctrl(void *cmd);

输入实际类型为 `hal_pvtc_ctrl_cmd_t *`：

typedef struct hal_pvtc_ctrl_cmd {  
    pvtc_cmd_e       operation;  
    pvtc_ctrl_args_t args;  
} hal_pvtc_ctrl_cmd_t;

`args.pvtc_id` 指定传感器实例；`args.pvt_args` 同时承载输入参数和输出数据。

|命令|输入|输出|支持范围|
|---|---|---|---|
|`PVTC_CMD_GET_TEMPERATURE`|`pvtc_id`、`probe_id`|`data`|全部类型|
|`PVTC_CMD_GET_VOLTAGE`|`pvtc_id`|`data`|全部类型；通用 PVT 固定读取主探针|
|`PVTC_CMD_GET_PROCCESS`|`pvtc_id`|`data`|Cluster、UCIE、PCIe|
|`PVTC_CMD_SET_TIMING`|`pvtc_id`、`set_timing`|无|Cluster、UCIE、PCIe|
|`PVTC_CMD_SET_HW_LOOP`|`pvtc_id`、`hw_loop_en`|无|Cluster、UCIE|
|`PVTC_CMD_SET_AVG_SAMPLE`|`pvtc_id`、`avg_mode`|无|全部类型|

调用示例：

hal_pvtc_ctrl_cmd_t cmd = {0};  
​  
cmd.operation = PVTC_CMD_GET_TEMPERATURE;  
cmd.args.pvtc_id = PVTC_CLUSTER0_SENSOR_0;  
cmd.args.pvt_args.probe_id = 0;  
​  
if (hal_pvt_ctrl(&cmd) == RT_EOK)  
{  
    rt_uint64_t raw_temperature = cmd.args.pvt_args.data;  
}

## 1.6 功能支持矩阵

|功能|Cluster|UCIE|PCIe|DMS|
|---|---|---|---|---|
|温度原始码|支持|支持|支持|支持|
|电压原始码|支持|支持|支持|支持|
|工艺原始码|支持|支持|支持|不支持|
|探针选择|0～4|0～1|仅 0|不适用|
|硬件轮询|支持|支持|不支持|不支持|
|时序配置|支持|支持|支持|不支持|
|平均采样配置|支持|支持|支持|支持|

## 1.7 核心处理流程

### 1.7.1 命令分发与并发保护

所有 HAL 请求最终进入 `drv_pvtc_ctrl()`：

1. 永久等待并获取设备级 mutex。
    
2. 根据 `pvtc_cmd_e` 分发至对应处理函数。
    
3. 完成寄存器访问或采样。
    
4. 释放 mutex 并返回 RT-Thread 错误码。
    

设备级锁覆盖所有 PVT 实例。该粒度会串行化采样，但能够保护共享 PLL 分频寄存器，并避免同一实例控制寄存器发生并发读改写冲突。

### 1.7.2 Cluster、UCIE、PCIe 温度采样

1. 将共享 PVT 时钟设置为 4 MHz。
    
2. 设置 TS 模式为温度模式。
    
3. 校验并选择 `probe_id`。
    
4. 读取当前 `hw_loop_en` 状态。
    
5. 使能 TS 和 ADC。
    
6. 轮询 valid 位，超时上限为 1000 us。
    
7. valid 后额外延时 100 us，规避硬件vaild信号异常流程。
    
8. 读取采样寄存器。
    
9. 关闭 TS 和 ADC。
    
10. 软件模式返回所选探针的 12-bit 数据；硬件轮询模式返回组合后的多探针数据。
    

Cluster 将两个 30-bit sample 寄存器组合为 60-bit；UCIE 读取一个 32-bit sample 寄存器；PCIe 从 status 寄存器提取 12-bit TS sample。

### 1.7.3 Cluster、UCIE、PCIe 电压采样

1. 设置 4 MHz 时钟和电压模式。
    
2. 固定使用主探针 0。
    
3. 使能 TS 和 ADC，并等待 valid，超时 1000 us。
    
4. valid 后延时 100 us。
    
5. 读取并返回低 12-bit 原始码。
    
6. 关闭 TS 和 ADC。
    

### 1.7.4 工艺采样

1. 拒绝 DMS 类型。
    
2. 将共享 PVT 时钟设置为 8 MHz。
    
3. 设置 TS 选择域为 process 模式。
    
4. 使能 PS 并等待 valid，超时 1000 us。
    
5. valid 后延时 100 us。
    
6. 读取 12-bit PS sample，关闭 PS 并返回原始码。
    

### 1.7.5 DMS 温度和电压采样

DMS 使用独立控制和采样寄存器：

1. 使能平均采样并关闭校准模式。
    
2. 通过 `capture_mode` 选择温度或电压。
    
3. 退出 ADC power-down 并使能 TS。
    
4. 固定等待 1200 us。
    
5. 从三个 12-bit sample 中取最大值作为结果。
    
6. 关闭 TS 并使 ADC 进入 power-down。
    

### 1.7.6 配置流程

- 时序：配置 `setup_timing`、`req_timing` 和 `setup_prb_timing`；PCIe 使用 CTRL2，Cluster/UCIE 使用 SET_TIMING。
    
- 平均采样：Cluster/UCIE 写 `avg_mode_ts`，PCIe 写 CTRL1 的 `avg_mode_ts`，DMS 写 `average_size`。
    
- 硬件轮询：仅 Cluster/UCIE 写 `hw_loop_en`。
    
- 默认值：setup timing=`0x20`，request timing=`0x40`，setup probe timing=`0x0`，average mode=`0x3`，hardware loop=关闭。
    

## 1.8 寄存器访问策略

- 所有寄存器均采用 MMIO 读写：`readl()` / `writel()`。
    
- 配置字段采用读－改－写，尽量保留寄存器中的其他位。
    
- 不同 PVT 类型通过 `pvtc_type_t` 选择寄存器偏移和位域布局。
    
- 完成状态：Cluster/UCIE 使用 STATUS bit0，PCIe 使用 STATUS bit24，DMS 的通用等待函数定义为 CALIB_DONE bit0，但当前 DMS 采样路径未调用该等待函数。
    

## 1.9 返回值与异常策略

|场景|返回值|
|---|---|
|操作成功|`RT_EOK`|
|命令不支持或参数非法|`RT_EINVAL`|
|采样等待超时|`RT_ETIMEOUT`|
|设备查找或注册失败|`RT_ERROR` 或底层 RT-Thread 错误码|

HAL 在底层返回非 `RT_EOK` 时记录 operation 和错误码。Driver 对探针越界、不支持的 DMS process 检测以及采样超时记录错误日志。

# 二、pvtc验证记录
目前在emu上，cluster/pcie/ucie模块都的读到都是固定值12'h5a5，只能测一下连通性。

cli debug命令：
![](../../_attachments/Pasted%20image%2020260827101452.png)
## 2.1 cluster
### 2.1.1 set timing
```
agc reg -o 0 -a 0x488110c
agc pvt -o 3 -p 0 -d 0x64032
```
![](../../_attachments/Pasted%20image%2020260827101909.png)
### 2.1.2 set hw loop
```
agc reg -o 0 -a 0x4881100
agc pvt -o 4 -p 0 -d 1
```
![](../../_attachments/Pasted%20image%2020260827102915.png)
### 2.1.3 set avg mode
```
agc pvt -o 5 -p 0 -d 1
```
![](../../_attachments/Pasted%20image%2020260827115635.png)
### 2.1.4 get temp
1.  hw loop disable
```
agc pvt -o 0 -p 0 0
agc reg -o 0 -a 0x4881120
agc reg -o 0 -a 0x4881124
```
![](../../_attachments/Pasted%20image%2020260827152049.png)
2. hw loop enable
```
agc pvt -o 4 -p 0 -d 1
agc pvt -o 0 -p 0 1
```
![](../../_attachments/Pasted%20image%2020260827163934.png)
### 2.1.5 get vol
```
agc pvt -o 1 -p 0
```
![](../../_attachments/Pasted%20image%2020260827174545.png)
### 2.1.6 get ps
```
agc pvt -o 2 -p 0 0
```
![](../../_attachments/Pasted%20image%2020260904134601.png)
读出来的值不符合预期，抓了波形给设计同事看，发现是他给emu的rtl代码问题，赋值错了，波形是符合预期的。

## 2.2 PCIE
### 2.2.1 set timing
```
agc reg -o 0 -a 0x50010b4
agc pvt -o 3 -p 0x200 -d 0x64032
```

![](../../_attachments/Pasted%20image%2020260904135024.png)

### 2.2.2 set avg mode
```
agc pvt -o 5 -p 0x300 -d 1
agc reg -o 0 -a 0x50010b0
```
![](../../_attachments/Pasted%20image%2020260904141912.png)

### 2.2.3 set hw loop
```
agc pvt -o 4 -p 0x200 -d 1
```
![](../../_attachments/Pasted%20image%2020260904143537.png)

### 2.2.4 get temp/vol/ps

![](../../_attachments/Pasted%20image%2020260904143718.png)

## 2.3 UCIE

### 2.3.1 set timing
```
agc reg -o 0 -a 0x781006c
agc pvt -o 3 -p 0x100 -d 0x64032
```
![](../../_attachments/Pasted%20image%2020260904150834.png)

### 2.3.2 set hw loop
```
agc reg -o 0 -a 0x7810060
agc pvt -o 4 -p 0x100 -d 1
```
![](../../_attachments/Pasted%20image%2020260904150937.png)

### 2.3.3 set avg mode
```
agc pvt -o 5 -p 0x100 -d 1
```
![](../../_attachments/Pasted%20image%2020260904151122.png)
### 2.3.4 get temp
1.  hw loop disable
```
agc pvt -o 0 -p 0 0
agc reg -o 0 -a 0x4881120
agc reg -o 0 -a 0x4881124
```
![](../../_attachments/Pasted%20image%2020260904151245.png)

2. hw loop enable
```
agc pvt -o 4 -p 0x100 -d 1
agc pvt -o 0 -p 0x100 1
```
![](../../_attachments/Pasted%20image%2020260904151208.png)
### 2.3.5 get vol
```
agc pvt -o 1 -p 0x100
```
![](../../_attachments/Pasted%20image%2020260904151343.png)
### 2.3.6 get ps
```
agc pvt -o 2 -p 0x100
```
![](../../_attachments/Pasted%20image%2020260904151457.png)

## 2.4 DMS

### 1.2.1 get temp & vol
```
agc pvt -o 0 -p 0x300
agc pvt -o 1 -p 0x300
```

![](../../_attachments/Pasted%20image%2020260904134159.png)
