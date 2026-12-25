---
title: YIMs+ 复杂表格表单与 StarRocks 数据中心视图开发避坑
category: 01-company
tags: [yims-plus, spreadjs, starrocks, data-center-view, snowflake-id]
summary: 沉淀 YIMs+ 复杂 Excel 风格计划书模块（CT 削减推进计划）及 StarRocks 通用视图 view_process_device 开发中的核心模式与典型坑点。
updated: 2026-12-25
sources: [4923d4b2-8a91-444c-b704-93fb4c07f6ed]
---

## 1. 复杂表单模块（CT 削减推进计划 `form_id=2133045203688288258`）

- **架构模式**：单表 + 语义 JSON 存储（`yims_ct_reduction_plan.ct_items_json`，冗余保存 `id/name`，日程按真实 `YYYY-MM` 作键，兼顾整表还原与智能体分析）；财年动态表头（`FactoryAnnual=1995`，4 月~次年 3 月）；每条事项成对 2 行（计划/实绩）用原生 SpreadJS `addSpan` 精确纵向合并 + 右侧操作列成对增删；共享生成函数 `generateCtReductionPlan` + MySQL Event + MQ `MessageHandling` + 顶部手动生成按钮。
- **踩坑**：`07_OnLoaded.js` 工程去重集合误写为 `new Map()` 却调用 `.add()`，导致打开即报 `seenNameByLine.add is not a function`（应为 `new Set()`）。

## 2. StarRocks 数据中心视图开发（`view_process_device`）

- **表与目录**：挂在「智能体 → 通用」（`parent_id=2036270612636241921`），需同步 138/137 StarRocks DDL + 146 MySQL 5 张元数据表（`base_data_source_catalog` / `view` / `view_column` / `base_code` / `base_code_version`）。
- **必避 2 个大坑**：
  1. **StarRocks `group_concat_max_len=1024` 截断非法 JSON**：多工位设备拼接 JSON 实测超 1,200 字节，`GROUP_CONCAT` 会直接截断成非法 JSON；**必须改用 `ARRAY_JOIN(ARRAY_AGG(JSON_STRING(JSON_OBJECT('station', ps.code, 'fix', ps.fixture_nums)) ORDER BY ps.code, ps.id), ',')`**，并外层 `SELECT DISTINCT` 消除重复配置脏行。
  2. **146 手工分配雪花 ID 并发撞号**：不同脚本同日使用相近手工 ID 段（如 `2138000000000002601`）会覆写 `base_data_source_catalog` 导致页面找不到视图；分配前需预留独立号段并查 9 张平台表 0 冲突。
