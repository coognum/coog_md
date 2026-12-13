---
type: design-and-validation
title: IMC2Host Memory 方案与验证
status: draft
updated: 2026-09-08
evidence: mixed
---

# IMC2Host Memory 方案与验证

## 1. 目的与边界

本文给出 IMC 通过 PCIe/Data NoC 访问 Host Memory 的最小验证方案，覆盖：

- Host 为目标 PCIe 设备分配可 DMA 访问的 coherent buffer；
- Host 打印 DMA 地址，测试人员手动输入 IMC；
- IMC 读取 Host 初始化的数据；
- IMC 写入指定数据，Host 通过 debugfs 回读并校验；
- 失败时区分地址截断、IOMMU、PCIe 请求和读 completion 等问题。

本文不依赖 mailbox/IPC。IMC 侧优先使用现有 `agc reg` 命令完成冒烟验证。

## 2. 验收标准

满足以下条件时，可判定最小链路验证通过：

1. Host debugfs 显示 DMA buffer 初始 pattern 正确；
2. IMC 按连续偏移读取时，值与 `0x12340000 + byte_offset` 一致；
3. IMC 写入后，Host 能看到 `0x90000000 + byte_offset`；
4. PCIe AER、IOMMU/DMAR 和内核日志无本次访问引起的新错误；
5. 模块重载后使用新 DMA 地址复测，结果仍一致。

完整 PASS 应同时包含读、写两个方向。只验证一个方向不能证明双向链路正常。

## 3. 数据路径与地址约定

```text
Host CPU
  -> cpu_addr（仅 Host 内核使用）
  -> coherent DMA buffer
  -> dma_addr/IOVA（提供给 IMC）
  -> PCIe Memory Read/Write
  -> IMC Data NoC 高地址窗口
  -> IMC aperture
```

### 3.1 两类地址不可混用

| 名称 | 使用方 | 用途 |
| --- | --- | --- |
| `cpu_addr` | Host CPU | 内核读写 buffer 的虚拟地址，不得输入 IMC |
| `dma_addr` | IMC/设备 | DMA API 返回的 DMA 地址或 IOVA，必须完整保留所有高位 |
| `tagged_addr` | IMC CLI/转换函数 | `dma_addr` 设置 Host Memory 路由 bit48 后的地址 |

地址构造为：

```c
tagged_addr = BIT_ULL(48) | dma_addr;
```

Host 只打印并提供原始 `dma_addr`，不要在 Host 侧预先加 bit48。

### 3.2 地址计算示例

以下均为示例，不得替代现场日志中的地址：

```text
Host dma_addr : 0x0000000165356000
设置 bit48 后 : 0x0001000165356000
IMC CLI 输入  : 0x1000165356000
预期 AR_H/AW_H: 0x00020002
预期 aperture : 0xe5356000
```

## 4. Host 侧方案

### 4.1 集成方式

优先级如下：

1. 若目标设备已绑定正式驱动，将 DMA 分配和 debugfs 逻辑临时集成到正式驱动；
2. 若设备未被占用，可使用独立最小 PCI 测试模块；
3. 不允许测试模块与正式驱动同时绑定同一个 Function。

测试设备示例为 `20da:0100`。BDF（如 `41:00.0`）必须以现场 `lspci -nn` 为准。

### 4.2 最小测试驱动

```c
// imc_host_mem_test.c
#include <linux/module.h>
#include <linux/pci.h>
#include <linux/dma-mapping.h>
#include <linux/debugfs.h>
#include <linux/seq_file.h>

#define TEST_SIZE      0x400
#define TEST_VENDOR_ID 0x20da
#define TEST_DEVICE_ID 0x0100

struct imc_test_dev {
    struct pci_dev *pdev;
    void *cpu_addr;
    dma_addr_t dma_addr;
    size_t size;
    struct dentry *debugfs_dir;
};

static int buffer_show(struct seq_file *s, void *unused)
{
    struct imc_test_dev *test = s->private;
    u32 *data = test->cpu_addr;
    unsigned int i;
    bool imc_pattern_ok = true;

    dma_rmb();
    seq_printf(s, "cpu_addr=%p\n", test->cpu_addr);
    seq_printf(s, "dma_addr=%pad\n", &test->dma_addr);
    seq_printf(s, "size=0x%zx\n", test->size);

    for (i = 0; i < min_t(size_t, test->size / sizeof(u32), 64); i++) {
        if ((i % 4) == 0)
            seq_printf(s, "%04x:", i * 4);
        seq_printf(s, " %08x", READ_ONCE(data[i]));
        if ((i % 4) == 3)
            seq_putc(s, '\n');
        if (READ_ONCE(data[i]) != 0x90000000U + i * 4)
            imc_pattern_ok = false;
    }

    seq_printf(s, "\nIMC write pattern: %s\n",
               imc_pattern_ok ? "PASS" : "NOT MATCHED");
    return 0;
}

static int buffer_open(struct inode *inode, struct file *file)
{
    return single_open(file, buffer_show, inode->i_private);
}

static const struct file_operations buffer_fops = {
    .owner = THIS_MODULE,
    .open = buffer_open,
    .read = seq_read,
    .llseek = seq_lseek,
    .release = single_release,
};

static int imc_test_probe(struct pci_dev *pdev,
                          const struct pci_device_id *id)
{
    struct imc_test_dev *test;
    u32 *data;
    unsigned int i;
    int ret;

    ret = pci_enable_device(pdev);
    if (ret)
        return ret;
    pci_set_master(pdev);

    ret = dma_set_mask_and_coherent(&pdev->dev, DMA_BIT_MASK(64));
    if (ret) {
        ret = dma_set_mask_and_coherent(&pdev->dev, DMA_BIT_MASK(32));
        if (ret)
            goto err_disable_device;
    }

    test = devm_kzalloc(&pdev->dev, sizeof(*test), GFP_KERNEL);
    if (!test) {
        ret = -ENOMEM;
        goto err_disable_device;
    }

    test->pdev = pdev;
    test->size = TEST_SIZE;
    test->cpu_addr = dma_alloc_coherent(&pdev->dev, test->size,
                                         &test->dma_addr, GFP_KERNEL);
    if (!test->cpu_addr) {
        ret = -ENOMEM;
        goto err_disable_device;
    }

    data = test->cpu_addr;
    for (i = 0; i < test->size / sizeof(u32); i++)
        data[i] = 0x12340000U + i * 4;
    dma_wmb();

    test->debugfs_dir = debugfs_create_dir("imc_host_mem", NULL);
    if (IS_ERR_OR_NULL(test->debugfs_dir)) {
        ret = test->debugfs_dir ? PTR_ERR(test->debugfs_dir) : -ENOMEM;
        goto err_free_dma;
    }

    if (IS_ERR_OR_NULL(debugfs_create_file("buffer", 0400,
                                           test->debugfs_dir, test,
                                           &buffer_fops))) {
        ret = -ENOMEM;
        goto err_remove_debugfs;
    }

    pci_set_drvdata(pdev, test);
    dev_info(&pdev->dev, "IMC Host Memory test ready\n");
    dev_info(&pdev->dev, "CPU address : %p\n", test->cpu_addr);
    dev_info(&pdev->dev, "DMA address : %pad\n", &test->dma_addr);
    dev_info(&pdev->dev, "size        : 0x%zx\n", test->size);
    dev_info(&pdev->dev, "Enter the DMA address into IMC, not the CPU address\n");
    return 0;

err_remove_debugfs:
    debugfs_remove_recursive(test->debugfs_dir);
err_free_dma:
    dma_free_coherent(&pdev->dev, test->size,
                      test->cpu_addr, test->dma_addr);
err_disable_device:
    pci_clear_master(pdev);
    pci_disable_device(pdev);
    return ret;
}

static void imc_test_remove(struct pci_dev *pdev)
{
    struct imc_test_dev *test = pci_get_drvdata(pdev);

    debugfs_remove_recursive(test->debugfs_dir);
    dma_free_coherent(&pdev->dev, test->size,
                      test->cpu_addr, test->dma_addr);
    pci_clear_master(pdev);
    pci_disable_device(pdev);
}

static const struct pci_device_id imc_test_ids[] = {
    { PCI_DEVICE(TEST_VENDOR_ID, TEST_DEVICE_ID) },
    { }
};
MODULE_DEVICE_TABLE(pci, imc_test_ids);

static struct pci_driver imc_test_driver = {
    .name = "imc_host_mem_test",
    .id_table = imc_test_ids,
    .probe = imc_test_probe,
    .remove = imc_test_remove,
};
module_pci_driver(imc_test_driver);

MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("IMC access to Host Memory test");
```

这里补充了 debugfs 创建失败的回滚，避免 DMA buffer 泄漏。若当前内核的 debugfs API 返回值约定不同，应按目标内核版本调整。

### 4.3 Makefile

```makefile
obj-m += imc_host_mem_test.o
KDIR ?= /lib/modules/$(shell uname -r)/build

all:
	$(MAKE) -C $(KDIR) M=$(CURDIR) modules

clean:
	$(MAKE) -C $(KDIR) M=$(CURDIR) clean
```

## 5. 验证步骤

### 5.1 前置检查

```bash
lspci -nn
sudo lspci -s <BDF> -vv
```

确认目标设备 ID、当前绑定驱动和 `BusMaster+`。如果设备已绑定正式驱动，不要直接加载竞争绑定的测试模块。

### 5.2 构建和加载 Host 模块

```bash
make
sudo insmod imc_host_mem_test.ko
sudo dmesg | tail -30
```

![](../../_attachments/img_v3_0215c_b8f4d28e-d6a8-4846-9e05-20a3b553e02g.jpg)

```text
dma_addr=0x000000012e30c000
size=0x400
```

### 5.3 Host 基线检查

```bash
sudo cat /sys/kernel/debug/imc_host_mem/buffer
```

预期前四个 DWORD 为：

```text
0000: 12340000 12340004 12340008 1234000c
```

![](../../_attachments/img_v3_0215c_ba0b3b69-c3bd-45f7-91b3-8b383ab8d37g.jpg)
此时 `IMC write pattern: NOT MATCHED` 是正常结果，因为 IMC 尚未覆盖整个检查区。

### 5.4 构造 IMC 地址

使用完整原始 DMA 地址计算：

```text
TAGGED_ADDR = DMA_ADDR | 0x0001000000000000
```

示例：

```text
0x000000012e30c000 | 0x0001000000000000
= 0x000100012e30c000
```

### 5.5 IMC 读取 Host Memory

```text
agc reg -o 0 -a <TAGGED_ADDR>
agc reg -o 0 -a <TAGGED_ADDR+0x4>
agc reg -o 0 -a <TAGGED_ADDR+0x8>
```

示例：

```text
agc reg -o 0 -a 0x100012e30c000
agc reg -o 0 -a 0x100012e30c004
agc reg -o 0 -a 0x100012e30c008
```

预期依次返回：

```text
0x12340000
0x12340004
0x12340008
```

批量读取：

```text
agc reg -o 2 -a 0x100012e30c000 -s 100
```
![](../../_attachments/img_v3_0215c_9a9c7fc5-9a44-4fe5-b934-96bafefe05fg.jpg)

### 5.6 IMC 写入 Host Memory

先做两个 DWORD 的最小写入：

```text
agc reg -o 1 -a 0x100012e30c000 -d 0x90000000
agc reg -o 1 -a 0x100012e30c004 -d 0x90000004
```
![](../../_attachments/img_v3_0215c_f97ebacc-a815-4eb8-86db-a88703aee7fg.jpg)
然后在 Host 侧检查：

```bash
sudo cat /sys/kernel/debug/imc_host_mem/buffer
```

预期前两个 DWORD 变为：

```text
90000000 90000004
```

![](../../_attachments/img_v3_0215c_fabfeb4d-d16a-4f87-b394-f41167e9457g.jpg)
只写两个 DWORD 时，整体状态仍显示 `NOT MATCHED`，这是预期行为。若要得到 `IMC write pattern: PASS`，需让 IMC 按 `0x90000000 + byte_offset` 覆盖 debugfs 检查的全部 64 个 DWORD。

### 5.7 写后回读

```text
agc reg -o 0 -a 0x100012e30c008
```

![](../../_attachments/Pasted%20image%2020260909114246.png)

### 5.8 清理

停止所有 IMC 对该地址的访问后再执行：

```bash
sudo rmmod imc_host_mem_test
```

模块卸载后 DMA 地址立即失效。重新加载模块后必须重新读取日志并使用新地址，严禁复用旧地址。
