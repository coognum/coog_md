---
type: topic
title: Flash Entry Table 专利修订
status: draft
updated: 2026-09-05
---

# Flash Entry Table 专利修订

本次修订聚焦多产品配置的两级目录、三级校验生成与加载关系，以及可选镜像缺省时的分区布局一致性。用户已批准图文样章方向，并提供生成端及加载端源码位置。最新正文按通用方案、可选实施方式和具体实施例组织；固定数值集中到实施例，保留已实现基础行为与增强设计的边界。

- [新版 Word](flash-entry-table-rebuild/rebuild-20260905/一种多产品Flash配置镜像生成与逐级校验加载方法及系统_20260905133941.docx)
- [新版 Markdown](flash-entry-table-rebuild/rebuild-20260905/一种多产品Flash配置镜像生成与逐级校验加载方法及系统_20260905133941.md)
- [源码核对、版本与公开技术检索边界](../../wiki/sources/flash-entry-code-review.md)
- [上一轮源码核对版 Word](flash-entry-table-rebuild/rebuild-20260905/一种多产品Flash配置镜像生成与逐级校验加载方法及系统_20260905130109.docx)
- [原稿](flash-entry-table-rebuild/一种面向多产品硬件的分层索引式Flash配置镜像生成与固件加载方法、系统、芯片及存储介质_20260903141722.docx)

## 图示与可编辑来源

![生成与加载的三级校验关系](flash-entry-table-rebuild/rebuild-20260905/figures-v2/fig-03-crc.png)

图解源文件：[系统组成](flash-entry-table-rebuild/rebuild-20260905/figures-v2/fig-01-system.svg)、[数据布局](flash-entry-table-rebuild/rebuild-20260905/figures-v2/fig-02-layout.svg)、[校验关系](flash-entry-table-rebuild/rebuild-20260905/figures-v2/fig-03-crc.svg)、[加载流程](flash-entry-table-rebuild/rebuild-20260905/figures-v2/fig-04-load.svg)、[变更影响](flash-entry-table-rebuild/rebuild-20260905/figures-v2/fig-05-rebuild.svg)。

## 证据状态

**source-confirmed**：两端目录字段、两个偏移基准、CRC 覆盖范围、直接数组索引、先读入目标 RAM 再校验、固定分区槽位和类型映射。

**inferred**：根据表格声明与生成逻辑计算的镜像长度；标识匹配、范围限界、版本判断和隔离发布等增强方案。

**unverified**：多产品硬件实测、加载接口完整集成、性能收益、掉电升级协议及完整专利新颖性与创造性结论。

源码与 Excel 原件未复制到本库；远端源码、原 Word 和用户既有改动均未修改。本次生成新的交底文件与五张可编辑配图。
