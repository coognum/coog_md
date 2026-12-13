---
type: source-note
title: IMC2Host Memory 共享会话摘要
status: unverified
source: https://chatgpt.com/s/cx_6a9fded4e1d08191b4a34b94cfcf6b49
retrieved: 2026-09-08
---

# IMC2Host Memory 共享会话摘要

## 来源边界

- 原始位置：[ChatGPT 共享会话](https://chatgpt.com/s/cx_6a9fded4e1d08191b4a34b94cfcf6b49)
- 获取日期：2026-09-08
- 作者/机构：用户与 ChatGPT 对话；具体代码仓库和硬件规格未随分享页提供
- 状态：`unverified`
- 引用页面：[IMC2Host Memory 方案与验证](../../grace/memory/IMC2Host-Memory方案与验证.md)

本文只保存可检索摘要和关键示例，不复制完整会话。分享链接的长期可访问性和内容稳定性未知。

## 关键事实摘要

1. Host 使用 `dma_alloc_coherent()` 为目标 PCIe 设备分配测试 buffer，同时获得 Host CPU 使用的 `cpu_addr` 和设备使用的 `dma_addr`。
2. 提供给 IMC 的必须是完整 `dma_addr`/IOVA，不能使用 `cpu_addr` 或自行推导物理地址。
3. IMC 访问 Host Memory 时设置地址 bit48：`tagged_addr = BIT_ULL(48) | dma_addr`。
4. 会话中的最终示例为：

   ```text
   dma_addr    = 0x0000000165356000
   tagged_addr = 0x0001000165356000
   AR_H/AW_H   = 0x00020002
   aperture    = 0xe5356000
   ```

5. 早期把地址写成 `0x1000065356000` 时丢失 DMA bit32，导致访问错误位置；正确命令示例为 `agc reg -o 0 -a 0x1000165356000`。
6. Host 初始化 pattern 为 `0x12340000 + byte_offset`；IMC 写入 pattern 为 `0x90000000 + byte_offset`。
7. Host 通过 `/sys/kernel/debug/imc_host_mem/buffer` 查看前 64 个 DWORD，并检查 IMC 写入结果。
8. 只写少量 DWORD 时整体 `IMC write pattern: NOT MATCHED` 属预期；覆盖完整检查区后才应显示 PASS。
9. 如果 IMC 写成功而读失败，应重点检查 PCIe read completion/读路由；若双向均失败，应先检查完整 DMA 地址、Bus Master、IOMMU 和 AER。
10. 模块卸载后 DMA 地址失效；模块重新加载后必须使用新地址。

## 尚待核实

- 当前固件中 `agc reg` 的 `-o 0/1/2` 和 `-s` 参数定义；
- bit48 的 Host Memory 路由定义；
- `AR_H/AW_H` 和 aperture 的精确计算公式；
- Data NoC 2 GiB 窗口限制和并发访问约束；
- 示例 PCI ID `20da:0100`、BDF 和地址是否适用于目标环境；
- 分享会话所引用 `oisa_cm.c`、`oisa_test_case.c` 行号对应的实际源码版本。

