---
title: YIMs+（LCP）平台发版机制与典型隐藏坑避坑手册
category: 01-company
tags: [yims, lcp, release, spreadjs, vue-row-key, ddl, mysql8, base_code]
summary: 总结 YIMs+ 146→147 发版自动 DDL 机制、MasterTableSource 重复 id 与分页返回值坑、SpreadJS 19.2.1 按钮失效、base_code 并发撞号、MySQL 8.0 year_month 保留字及字段超长引发 Vue 假报错的根因与解法。
updated: 2026-12-30
sources: [b379e41e-fc60-41e6-a28a-35f7086c9280, fdf74319-02da-420a-b8b0-e648929a61bc, d6ad9c28-49f5-40c9-81bf-9e5ac2dce9b1]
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

## 4. `base_code` / `base_code_version` 顺序号段并发撞号坑

- 多个需求并行开发 SQL 时若共用相近顺序号段（如 `2138000000000005101~5109`），后执行的 SQL 会直接 `ON DUPLICATE KEY UPDATE` 覆盖前一个模块的模板/脚本（如把 JS 代码写进 `Template` 触发 `Unexpected token '/' ... is not valid JSON`）。
- **规范**：每项独立功能分配**日期戳独立 ID 段**（格式 `2138YYYYMMDD0000101+`，如 `2138202612280000101`）并在 146/147 双库预先核验 0 占用。

## 5. MySQL 8.0 `year_month` 保留字与 `MasterTableSource` 返回结构坑

- **MySQL 8.0 保留字 `year_month`**：`year_month` 在 MySQL 8.0 中属于间隔保留关键字，SQL 未加反引号 `` `year_month` `` 会直接报 `ExecuteScriptException: SQL syntax near 'year_month'`。新表建字段优先使用 **`biz_month`** 等非保留命名。
- **`MasterTableSource` 必须返回 `{ data, total }`**（配合 `ctx.db.query(sql, args, page, pageSize)` 原生分页）：返回 `{ total, list }` 会导致页面请求无报错但主表始终显示为空。

## 6. 数据库字段超长截断并发触发 `Javascript-Vue语法异常` 假象

- 当 `OnSubmit` 未做前置长度校验而直接 `INSERT/UPDATE` 超长文本（如 `WorkInstruction.project_name` 为 `varchar(30)` 却填入 82 字），MySQL 抛出 `Data truncation: Data too long for column ...`（`ExecuteScriptException`），同时异常冒泡至前端监控 SDK `runFuncStrWithTransaction` 会再弹一条 **`Javascript-Vue语法异常`**（实为后端 SQL 截断而非前端语法错误）。
- **改库规范**：执行物理表 `ALTER TABLE ... MODIFY COLUMN` 扩宽字段后，**必须同步事务 `UPDATE base_data_source_table_column SET length = '...' WHERE table_id = ...`**，防止后续在平台数据源页面点保存时把字段改回原窄长度。

## 7. 146→147 发版自动建表会丢失 `UNIQUE KEY` 与辅助索引（`ON DUPLICATE KEY UPDATE` 退化为纯 `INSERT`）

- **典型现象**：在 147 配置页关掉某生产线（如 `yims_report_production_line_config` 的 `5T0 O/P加工线`、`5T0组立线`）并重新生成报告后，关掉的产线仍在报告中显示，且来回开关过的产线（如 `5LJ加工线`）在报告中重复出现 2 行。
- **根因**：平台 146→147 发版按数据源元数据在 147 自动建物理表时，**不会同步 146 上通过 DDL 建的 `UNIQUE KEY` 与普通索引**（147 物理表往往只剩 `PRIMARY KEY (id)`）。于是所有依赖 `INSERT ... ON DUPLICATE KEY UPDATE` 的页面/任务（实测一次发版可涉及 25 张配置/报表表）在 147 上永远无法命中唯一键冲突，退化为不断新插重复行，旧的 `is_generate_report=1` 行始终残留。
- **标准排查与修复顺序（严格遵守 DML 与 DDL 分离）**：
  1. 用 `information_schema.STATISTICS` 对比 146 与 147 的 `NON_UNIQUE = 0` 唯一索引清单，并检测 147 是否已产生重复行；
  2. **先跑纯 DML 事务去重**（`START TRANSACTION; DELETE c FROM tbl c JOIN (SELECT uk_cols, MAX(id) keep_id ... HAVING COUNT(*)>1) d ON ... AND c.id < d.keep_id; COMMIT;`），保留最新操作状态；
  3. **再在事务外跑纯 DDL** `ALTER TABLE ... ADD UNIQUE KEY / ADD KEY` 一次性补齐所有缺失唯一索引与查询索引（如 `idx_ai_status_time`）。
- **防复发**：每次 146→147 首次发版带入新物理表后，第一时间复查 147 的 `UNIQUE KEY` 是否齐全；或者在 146 建表时同步把唯一索引登记到 `base_data_source_index`。
