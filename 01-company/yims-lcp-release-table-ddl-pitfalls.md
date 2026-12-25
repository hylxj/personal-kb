---
title: YIMs+（LCP）平台发版机制与 3 类典型隐藏坑避坑手册
category: 01-company
tags: [yims, lcp, release, spreadjs, vue-row-key, ddl]
summary: 总结 YIMs+ 146→147 发版自动 DDL 机制、MasterTableSource 重复 id 导致 Vue 表格重影及 flow-state Long 反序列化报错、以及 SpreadJS 19.2.1 升级导致整列只读误杀按钮的根因与解法。
updated: 2026-12-25
sources: [b379e41e-fc60-41e6-a28a-35f7086c9280]
---

## 1. 146→147 发版自动跑物理表 DDL（`Duplicate column name` 坑）

- 平台发版工具会对比 146 与 147 的 `base_data_source_table_column`，自动对 147 物理表执行 `ALTER TABLE` 并联动 137 StarRocks。
- **规范**：加列/改列只需在 146 改好物理表 + 中间表，交由发版自动同步 147/137；若提前在 147 手工跑了 DDL 却未补 `base_data_source_table_column`，发版会报 `Duplicate column name`（需先用纯 DML 事务补齐 147 元数据再发版）。

## 2. Vue `row-key="id"` 重复键重影 + `flow-state` 强制纯数字 `Long` 坑

- `生产订单` `MasterTableSource`（`2022138094513295362`）`LEFT JOIN` 多产线物料配置，同一 `erp_prd_mo.id` 返回多行，触发 Vue keyed diff 就地复写多个同 key 节点。
- 前端自动把所有 `row.id` 传给 `/admin-api/base/db-helper/flow-state`（Java 反序列化为 `Long`），拼带下划线字符串会直接报 `HttpMessageNotReadableException`。
- **正确解法**：原主表 ID 保留到 `row.mo_id`（按钮取 `row.mo_id ?? row.FID ?? row.id`），行键用纯数字组合公式（如 `Number(row.id) * 1000000 + Number(row.basic_id || 0)`）。

## 3. SpreadJS 19.2.1 升级导致表单按钮点击完全失效

- 2026-12-14 现网前端升级至 SpreadJS `19.2.1`，`TextLinkCellType.processMouseUp` 由读单元格样式改为 `sheet.getActualStyle(r,c)`（**向上继承整列样式**）。
- 若业务列整列设了 `allowEditInCell: false`（如 C 列），位于该列顶部的按钮格（如 `C1`「临时保存」）若未显式设单元格级 `allowEditInCell: true`，点击会在引擎层直接 `return false` 不进 `OnClicked`。**解法**：按钮格单独设 `allowEditInCell: true` 或移至未锁列。
