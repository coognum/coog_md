---
title: Grace 时钟与复位
updated: 2026-12-15
---

# Grace 时钟与复位

调试时先分清三件事。**PLL 锁定**说明时钟源可用，**切换和门控**决定时钟能否到达目标模块，**rst_done** 表示复位释放流程完成。只读到 lock 无法证明子系统已经可以访问。

## 依据与适用范围

- 2026-12-15 项目方在本次对话中确认了单 die 的 Cluster 数量、IMC 与 Fabric PLL 的归属，以及失锁自动回退行为。MAS 通用切换段仅明确 PLL0 自动回退，本文按本次确认记录失锁行为。
- [IMC MAS v0.82](Grace_imc_ss_mas_v0.82.docx) 的 IMC Clock and Reset Generator → Clock、Reset 以及 §3.3.1.3 用于核对 IMC 行为。[System 寄存器表](regbank/AIGCIC_IMC_sys_reg.csv) 用于核对信号名和位号。
- [25.时钟和复位](https://hcnl90h70f1g.feishu.cn/wiki/NXLbwBs52i2IYHkqjKoc1SjlnMc) 提供跨子系统需求和 PE 调频条件。[CRG 介绍及配置](https://hcnl90h70f1g.feishu.cn/wiki/TSA7wCplgiE0MxklWxKcZcJJncd) 补充门控、握手和时序。[PLL 介绍及配置](https://hcnl90h70f1g.feishu.cn/wiki/O10LwtVPNiOljVk1BsKcNN7fnBf) 区分工艺约束和异常路径。
- 下文图号按来源正文中的图片顺序计数。MAS 图用 DOCX 内部关系编号定位。结论来自文档对照，尚未做 RTL 或板级验证。

## 从参考钟到目标模块

| [25] 图 1 · 全芯片连接 | MAS rId23 · IMC CRG wrapper |
| --- | --- |
| ![总体时钟树](../../_attachments/grace/crg/N1.png) | ![IMC 时钟树](../../_attachments/grace/crg/M23.png) |

**PLL 归属**　IMC PLL 和两路 Fabric PLL（FAB_A、FAB_B）均位于 IMC 子系统，与 MAS rId23 和本地状态表一致。[25] 还将 CP、VPU 等 PLL 画在 IMC_CRG 内，MAS 修订记录则说明 PLL 在各子系统实现。CP/VPU 的具体实例位置仍为 `unverified`。

| PLL 图 12 · IMC 分支                                 | PLL 图 13 · Fabric 分支                                  |
| ------------------------------------------------- | ----------------------------------------------------- |
| ![IMC 分频路径](../../_attachments/grace/crg/O12.png) | ![Fabric 双 PLL](../../_attachments/grace/crg/O13.png) |

| 路径 | 目标频率 | 启动与切换条件 |
| --- | --- | --- |
| ref_clk、RTC | 50 MHz | 晶振参考钟，RTC 保持在参考频率 |
| IMC SYS、SMBus、PMU | 1200 MHz | IMC 硬件解复位且 PLL 锁定后可自动切换。strap 或 eFuse 可要求启动期间保持参考钟，启动后软件可屏蔽该限制 |
| MCU Core | 600 MHz | IMC 主路径二分频。TRNG 采样默认再六分频至 100 MHz |
| PVTC | 8.33 / 4.16 MHz | 按 MAS Clock 表和图 12 记录，接口概述中的 8 / 4 MHz 为简写（inferred） |
| TOP Data / Ctrl Fabric | 1600 MHz | 默认参考钟。FAB_A/B 选一路，再与参考钟选择。控制总线时钟不可关断 |

**Fabric 与 PE 分开处理。** MAS 的 Fabric 动态调频支持软件和 PMU，默认软件，PMU 只支持整数模式。按请求区分只配置、只切换、配置后切换，检查返回的 ack 和成功状态。[25] 对 PE 的要求是先停业务、确认 idle，再切换 PE PLL_A/B。两组 A/B 名称相近，不能据此复用控制位。

## 从 Board Cap 到 PLL 寄存器

2026-12-15 在 [116 开发环境](../index.md#固件远程开发) 只读追踪。下文路径分别相对 `image_tool/grace`（`addced3`）、`load/loader-01/grace`（`8a2cd6a`）和 `firmware/fw-01/aigc_sdk/grace`（`17cea0c0`）。这些是核对时的源码版本，现存镜像的构建提交为 `unverified`。

**Board Cap 保存目标频率（MHz），驱动在运行时计算分频参数。** 改频率时先确认使用该字段的调用路径，再核对板型、版本镜像和运行时的时钟源。MAS 的设计频率、表内目标值、PLL 实际输出和最终模块时钟可能不同。

### 打包与镜像布局

1. `build_image.py` 的 `generate_bin` 调用 `generate_entry_table` 重新生成表。单独的 `entry` 模式只生成表。修改工作簿后若只重编 Loader/FW，现有镜像中的表不会随之变化。
2. `src/generate_entry.py` 读取 `table/board.json` 和 `src/entry_table.json`。当前 board_id 0 对应 `table/aigc_entry_gracec_bringup.xlsx`。按板型调用 `table/excel2csv.py` 的 `split_file`，再由 `src/parse_csv.py` 处理 `board_cap_entry.csv`。按行顺序、size 和 value 序列化到 `board_cap_entry.bin`。PLL 字段每项 2 字节，字段顺序须与两端 `include/flash_layout.h` 一致。
3. `generate_sku_entry` 将 `board_cap_info_entry` 放在 SKU 的第 0 个 sheet，计算载荷 CRC。`generate_entry_allinone` 写入 SKU 信息、sheet 头区 CRC 和总表头 CRC，生成 `image/gpu_fw_entry_table_allinone.bin`。打包器按 boards 列表顺序写 entry，Loader 直接以板号作数组下标，增加 SKU 时要对照两者顺序。
4. `src/parse_flash_layout.py` 把生成文件绑定到 `entry_table` 分区。`src/generate_bin_file.py` 的 `save_bin_file` 按分区地址和 raw_offs 写入完整镜像。

| 当前完整镜像中的位置 | 计算方式 | 文件偏移 |
| --- | --- | --- |
| All-in-One 表头 | flash_addr 0x4A000 + raw_offs 0x400 | 0x4A400 |
| SKU 0 的 sheet 头区 | 表头起点 + SKU offset 0x400 | 0x4A800 |
| Board Cap 数据 | SKU 起点 + sheet offset 0x400 | 0x4AC00 |
| PLL 配置起点 | Board Cap + offsetof(pll) 0x220 | 0x4AE20 |

这些偏移仅对应下述完整 bin。更新包、独立表及其他版本应各自解析头部。

### Loader 读取与 FW 交接

`board/src/platform.c` 的 `bl_board_init → bl_system_premain_init → bl_system_init → bl_load_board_cap_entry` 从启动参数取得 board_type。eFuse 模式会用 eFuse 的板型覆盖 strap 值。随后 `common/flash/flash_entry.c` 的 `flash_load_entry_table` 定位分区、校验表头、索引 `entry[board_id]`，按 sheet 编号读取描述符，检查真实长度与 `sizeof(aigc_board_cap_entry_t)` 相等，校验 SKU 头区和 sheet 数据 CRC，最后通过 `flash_xip_read` 读入 ILM。

Loader 的 `LOADER_ENTRY_TBL_BOARD_CAP_OFFSET` 和 FW 的 `ENTRY_TABLE_BOARD_CAP_FROM_LOADER` 都是 715 × 1024 字节，见两端 `include/board_cfg.h`。Loader 通过 `flash_get_board_cap_info()` 访问，FW 的 OISA 路径直接读 `ILM_BASE + 0xB2C00`。这是运行时内存位置，与 Flash 偏移分开计算。

### 哪些频率实际进入驱动

| Board Cap 相对偏移与字段 | 镜像值（MHz） | 已追到的路径 |
| --- | --- | --- |
| 0x222 / 0x224 · pll_fab_a_freq / pll_fab_b_freq | 1000 / 1000 | Loader 的 `bl_boot_process → bl_boot_fabric_init → bl_fabric_pll_init`，非 HAPS 先配 A，失败再尝试 B。两路均失败会返回错误，启动函数提前退出。成功后才执行 Fabric 开钟、解复位和 done 检查 |
| 0x248 / 0x24A · pll_cp_freq / pll_vpu_freq | 1000 / 1000 | Loader 的 `drivers/cp/drv_cp.c` 和 `drivers/vpu/drv_vpu.c` 分别经 `drv_cp_pll_init`、`drv_vpu_pll_init` 传入 `drv_clk_init_pll` |
| 0x24E · pll_c2c_freq | 875 | FW 非 BACKDOOR 的 OISA 读表路径在 `drivers/oisa/drv_oisa.c` 填入 top.pll_freq，`hal/oisa/hal_oisa.c` 乘 MHz 转成 Hz，调用 `hal_clk_set_pll(PLL_MSS_ID, …)`，成功后单独选择 PLL_A |
| 0x246 · pll_imc_freq | 1200 | Loader 的 `drv_clk_clock_init` 根据平台和当前时钟源设置 system_core_clock。该函数没有使用此字段重配 IMC PLL |
| Cluster 0–3 的 PE A/B 与 Cluster A/B | 1000 / 1100 | Loader 的 `bl_boot_process` 中 Cluster 和 DMS 初始化调用已注释。FW 的 `applications/imc/pm/pm_dvfs.c` 使用运行时目标 kHz 转 Hz，配置空闲 PE PLL 后切换 A/B。此路径从 Board Cap 读取 Cluster 掩码 |

**写寄存器的分界。** Loader 的 `drivers/clock/drv_clock.c` 先计算参数，再切到参考钟，进入 BYPASS、关闭 PLL、写参数、等待 1 ms、使能、再等待 1 ms 检查锁定。成功后退出 BYPASS，Fabric 先选 A/B，再选 PLL 输出。FW 的 `hal/clk/hal_clk.c` 通过 `SET_PLL_CMD` 进入 `drivers/clk/drv_clk.c` 的 `drv_clk_ctrl → drv_clk_set_pll`，写参后等 1 µs 再使能并检查锁定。调用者用 `hal_clk_set_src_clk` 完成源选择。

**开关语义待核实。** 表中 `pll_cfg_flag` 为 0，表注释说明 0 使用默认值、1 使用表内频率。当前两端查到该字段的结构定义，但上述 Fabric、CP、VPU、C2C 路径直接取频率，未见以该标志分支。不能仅凭标志为 0 推断表内值失效。IMC、PCIe、UCIE、DMS 等字段是否另有消费者仍为 `unverified`。

### 116 现存产物核对

- `output/image_v1.1.2_gracec.bin` 的 SKU 0 Board Cap 为 **988 字节**。当前 XLSX 与 CSV 独立按行重建的结果一致。提取两端结构定义，按 RT_NAME_MAX=8 用主机 GCC 静态断言核对，长度均为 988，pll 偏移均为 0x220。未使用目标板编译器验证。
- 当前工作簿与镜像的 PLL 区逐字节一致。整个 Board Cap 有 10 字节不同，涉及 cls_pe_info、generation_type、lane_count 和 resize_bar_type。cls_pe_info 在表中为 0xFFFFFFEE，在镜像中为 0x00000011。FW 的 DVFS 遇到置位的 Cluster 位会跳过该 Cluster，`drivers/misc/drv_misc.c` 还可能依据 eFuse 配置覆盖掩码。排查实际参与调频的 Cluster 时应读运行时值。
- `image/gpu_fw_entry_table_allinone.bin` 的同一 sheet 仅 **810 字节**。两份 sheet 版本号均为 2，长度却不同。按当前 Loader 的长度检查，直接使用这份独立表会触发 size mismatch（inferred）。来源差异尚未确认，复现 v1.1.2 时以完整镜像内的表为准。

## PLL 重配与失锁

依据 MAS §3.3.1.3 和飞书 PLL 的工艺约束。以下算例仅适用于 5 nm 整数模式。频率单位均为 MHz。

1. 将使用者切到可用的其他时钟源，开启 BYPASS，再将 `pllen` 拉低。重新配置会清中断，排障时先保存原状态。
2. 计算 `FPFD = 50 / REFDIV`，`FVCO = FPFD × FBDIV`，`FOUT = FVCO / POSTDIV1 / POSTDIV2`。后两项代入有效分频值，编码 0 按 1 处理，第一项后分频不得小于第二项。
3. 检查 REFDIV 为 1–10、FBDIV 为 16–1280、FVCO 为 1600–6400。5 nm 小数模式的前两项范围改为 1–5、20–640。14 nm 使用单独的 POSTDIV，不能套用双后分频公式。
4. 先检查超时阈值，写入参数后等至少 1 µs，再拉高 `pllen`。确认 lock 后关闭 BYPASS，最后切回 PLL。超时则保留可用时钟并记录状态。

### 116 上的 Loader 与 FW 如何选参

2026-12-15 只读核对 [116 开发副本](../index.md#固件远程开发)。以下路径相对各仓库根目录。两个 Loader 副本的驱动 C 文件内容一致，两个 FW 副本的驱动 C 文件内容也一致。行号取自 01 副本。

| 阶段与版本 | 入口与约束 | 输入及查找顺序 |
| --- | --- | --- |
| Loader 01 `8a2cd6a` | `grace/drivers/clock/drv_clock.c` 第 24–154 行，同目录 `drv_clock.h` | 整数 MHz。先查 MSS 875 MHz 固定配置，再搜 5 nm 整数解。无解返回 `RT_ERROR` |
| FW 01 `17cea0c0` | `aigc_sdk/grace/drivers/clk/drv_clk.c` 第 64–71、113–317 行，`aigc_sdk/grace/include/hal/hal_drv_clk.h` | Hz。按 PLL ID 选工艺，先查 MSS 875 MHz 固定配置，再搜整数解，最后搜小数解 |

两者的入口均为 `drv_clk_cal_pll_para`。固定配置同时匹配 ID 和频率。Loader 没有通用小数搜索，但固定配置可以直接携带 FRAC。FW 的固定配置宏名含 C2C，实际匹配的是 `PLL_MSS_ID`。

**整数搜索。** 5 nm 表按有效后分频乘积从大到小排列，每个乘积只保留一组。计算 `VCO = 目标频率 × D1 × D2`，过高跳过，过低结束。用同一单位求 `g = gcd(VCO, FREF)`，得到 `FBDIV = VCO / g` 和 `REFDIV = FREF / g`。取首个满足约束的解，关闭 DSM。两端宏都将有效除数减一写入寄存器，读回时加一。

| 5 nm 目标 | 首个合法 VCO | FBDIV / REFDIV | 有效 D1、D2 | 寄存器 POSTDIV1、2 |
| --- | --- | --- | --- | --- |
| 1200 MHz | 6000 MHz | 120 / 1 | 5、1 | 4、0 |
| 1600 MHz | 6400 MHz | 128 / 1 | 4、1 | 3、0 |

以上为按代码推算的结果（inferred），未读板上寄存器。以 1200 MHz 为例，六分频需要 7200 MHz，超过上限，五分频即命中。2400 MHz 再二分频也能产生同一输出，但搜索会提前返回。

**FW 小数搜索。** `drv_clk_find_fractional_pll_cfg` 仍按 VCO 降序，在每组后分频内按 REFDIV 升序遍历。将 `VCO × REFDIV` 除以 FREF，商为 FBDIV，余数按 `round(余数 × 2^24 / FREF)` 量化为 FRAC。满量程向 FBDIV 进一并归零，跳过 FRAC 为零或反馈分频越界的候选。按回算频率四舍五入到 Hz 后的绝对误差择优，同误差保留先遇到的解，误差为零即停止。此处零误差指整数 Hz 精度。

**FW 的 14 nm 分支。** 从 `PLL_CLS0_DMS_ID` 起使用单后分频，按 128 到 1 搜索。50 MHz 参考钟下 REFDIV 至少为 2，约分后不足时按同一倍数放大 FBDIV 和 REFDIV。当前头文件按 VDDPOST < 0.72 V 将 VCO 上限设为 4000 MHz，低于飞书通用上限 5000 MHz。复现该版本时按 4000 MHz 筛选。

### 锁定时间与异常检查

**超时预算**　MAS 给出的锁定时间为 1000–2500 个 REFDIV/FREF 周期。50 MHz 下 REFDIV=1 对应 20–50 µs，REFDIV=4 对应 80–200 µs（inferred）。默认阈值 0x1FFF 按 MAS 计 8192 周期，以 REFDIV=1 为基准。使用更大 REFDIV 前先调整阈值，包括使能 PMU 前。

| 现象 | 首先检查 | 后续判断 |
| --- | --- | --- |
| 启动未锁定 | `PLL_IMC_STATUS`、`PLL_FAB_A_STATUS`、`PLL_FAB_B_STATUS` 的 bit 9 timeout、bit 8 lock | 复查参考钟、分频和阈值。MAS 允许 TOP Ctrl Fabric 随 IMC 释放，不能由启动成功反推 FAB PLL 已锁定 |
| 运行中失锁 | 保存 `pll_unlock_cnt`、当前选择和中断状态 | PLL 失锁时硬件自动切到参考时钟。MAS 的 Fabric 动态调频段还明确说明活动 PLL 重新锁定后会自动切回。其他路径重锁后是否自动切回为 `unverified` |
| 中断未清 | 区分 timeout 与 unlock | MAS 说明寄存器清除只覆盖 unlock，拉低 pllen 重配可清两类中断。先切走使用者 |

## 子系统软件复位

依据 MAS Reset → 复位操作注意事项、子系统复位握手流程，以及飞书 CRG → 时钟门控和复位。

1. **准备**　在非复位期间配置 Common CRG 计数器。停业务，切回参考钟。需要 warm reset 时先与 PCIe 握手。
2. **排空接口**　置位目标 `RST_HAND_REQ` 并计时。收到 hand_ack 表示接口已处理干净。握手失败按 MAS 升级复位，具体超时预算 `unverified`。
3. **施加复位**　先底层、后上层。发出复位请求后再撤销 hand_req，避免接口提前恢复。IMC Bus 和 Core 会复位自身，MAS 对二者规定自动释放。
4. **准备释放**　使能 TOP Data Fabric 时钟和目标 clk_en。前者让异步桥返回完成信号，后者允许排空无复位端的寄存器。FSM 在复位边沿短暂关钟，因此 clk_en 置位不代表输出始终跳变。
5. **逐级释放**　先上层、后底层。每一级都等对应 rst_done 拉高，再继续下一步。hand_ack 只确认排空，不能代替 rst_done。

| CRG 图 7 · 软件请求 | MAS rId29 · 软件与硬件请求 |
| --- | --- |
| ![飞书复位窗口](../../_attachments/grace/crg/T7.png) | ![MAS 复位窗口](../../_attachments/grace/crg/M29.png) |

**读图差异**　左图在 IN_RST 中恢复输出时钟，并在释放边沿前后再次关钟。右图显式画出 DATA_FLUSH，分别列出软件请求和硬件复位输入。两图 cnt_val 的区间标注不同，不能按图累加出统一固定等待时间。MAS 和 CRG 都写到默认 128、各项 ≥128，MAS 另建议 >128。保留默认值与主动调参应分开考虑，调参时建议 >128，最终以 rst_done 判断完成。

**卡在 rst_done 时**　每个 die 有 4 个 Cluster。读取目标 die 的 `IMC_RST_STATUS`，bit 10–13 依次对应本 die 的 Cluster 0–3。[25] 中的 8 个 Cluster 不能作为单 die 的数量。bit 2/3 对应 Data/Ctrl Fabric，bit 4 对应 PCIe，bit 8/9 对应 VPU/CP。先查 Data Fabric 和目标门控，再查父级释放、目标复位请求和时钟源。

### FW 的复位调用与完成检查

2026-12-15 只读核对 116 的 FW 01（`17cea0c0`）。FW 02 的 `drv_subsys.c` 与 01 内容一致。以下路径相对 `aigc_sdk/grace/`，行号取自 FW 01。

**先查调用者传入的 op。** `include/hal/hal_drv_subsys.h` 中 `SUBSYS_RESET = 3` 组合了施加和释放复位，`SUBSYS_HAND = 4` 是独立标志。仅传 `SUBSYS_RESET` 会跳过驱动里的握手和 PE 隔离分支。例如 `applications/imc/ipc_cmd/ipc_cmd.c` 第 46、66 行均只传前者。是否另有上层排空操作为 `unverified`。

调用路径为 `hal/subsys/hal_subsys.c` 的 `hal_subsys_cmd` → `hal_subsys_ctrl` → `rt_device_control` → `drivers/subsys/drv_subsys.c` 的 `drv_subsys_ctrl` → `drv_subsys_cfg`。组级 ID（低 8 位为 0）必须通过 data 传入位图。复位和门控命令共用配置函数，但该函数未统一执行切参考钟、使能 Data Fabric 和目标门控，需沿调用路径另查这些前置条件。

| 阶段 | FW 执行条件与行为 | drv_subsys.c |
| --- | --- | --- |
| 接口握手 | 带 HAND 时，SS0 按映射表请求握手，单独复位 SMBus 时跳过。SS1 仅包含 MSS 位时才对 MSS 握手。等待所有目标 ACK 置位 | 189–270 |
| PE 隔离 | 带 HAND 且目标为 Cluster 0–3 的 PE 时，请求 AXI 主从隔离，等待两端 idle 且对应 Cluster busy 位清零。先复位 Cluster 会使 PE 的 idle 检查失去前提 | 320–410 |
| 施加复位 | 普通请求位置 1，代码中从 `SUBSYS_RST_SERDES_HSS` 到 `SUBSYS_RST_CLS3_DMS_PLL_CTL` 的 ID 区间采用相反极性。写入后延迟 10 µs，再按需撤销握手请求 | 411–486 |
| 释放与确认 | 反向写位，完成全部释放写入后延迟 50 µs，按映射读取一次 done 寄存器。没有映射表或有效 done 位时直接返回成功 | 108–157、487–504 |

**区分两种失败。** `drivers/subsys/drv_subsys.h` 第 19–20 行将两项循环上限均设为 10000。握手每轮延迟 10 µs，PE 隔离每轮 1 µs，累计延迟预算分别约 100 ms 和 10 ms（inferred，另有寄存器访问开销）。超时返回 `RT_ETIMEOUT`，当前函数提前退出，未执行 MAS 所述的升级复位。握手超时时正常撤销请求的路径也未执行，排查时检查 HAND_REQ 残留和上层恢复逻辑。

若释放后有目标 done 位未置位，驱动返回 `RT_ERROR`，并把 `(~reg_val) & done_bit` 写回 data，位为 1 表示缺失。只有实际执行 done 检查时才能按此解释 data。**50 µs 后的单次采样与持续轮询不同**，排查时同时记录返回码、缺失位和稍后的硬件状态。以上结论来自静态读码，未在板上触发复位。

## 上电与外部复位

- MAS 将 IMC 自动释放与 memory repair、eFuse load 及 PLL lock 或超时判断关联。检查各自完成和超时状态，区分降级启动与正常运行。
- PERST# 对 PCIe 是下降沿复位、高电平释放。MAS 对其他受影响逻辑描述为延迟 256 周期自动释放。启动期间还要检查硬件启动选择、首次上升沿后的屏蔽和 `pcie_ext_load_done` 后的解屏蔽，不能仅凭 PAD 电平推断内部复位。
