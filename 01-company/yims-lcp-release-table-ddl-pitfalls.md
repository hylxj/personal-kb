---
title: YIMs+（LCP）平台发版机制与典型隐藏坑避坑手册
category: 01-company
tags: [yims, lcp, release, system_menu, layout, spreadjs, vue-row-key, ddl, mysql8, base_code]
summary: 总结 YIMs+ 146→147 发版自动 DDL 机制、system_menu 写 NULL 导入 147 变空串致顶部导航塌陷、发版漏非主键索引、业务配置表不同步、MasterTableSource 重复 id 与分页返回值坑、SpreadJS 19.2.1 按钮失效、base_code 并发撞号、MySQL 8.0 year_month 保留字及字段超长引发 Vue 假报错的根因与解法。
updated: 2026-12-31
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

## 8. `system_menu` 写 `NULL` 导入 147 变空串 `''` 致顶部导航塌陷（2026-12-24 & 2026-12-31 二次踩坑）

- **典型现象**：在 146 开发/测试完全正常的页面，一发版导入 147 后打开，顶部深色导航栏（`YIMs | 周期报告 | 黄宇`）被挤在页面左侧约 37% 宽、下方整片纯白空白，左侧菜单树和主表被整体挤到右侧 63%。
- **根因链路**：
  1. `system_menu` 物理表结构为 `` `layout` varchar(20) DEFAULT '' ``、`` `theme` varchar(20) DEFAULT '' ``、`` `flatten_children` bit(1) DEFAULT b'1' ``；
  2. SQL 建菜单时若将目录/页面（`type IN (1, 2)`）写成 `flatten_children = b'0', layout = NULL, theme = NULL`：
     - **146 上潜伏不报错**：前端对 JSON `null` 触发默认回退 `'top'`；
     - **发版导入 147 立刻爆发**：平台发版执行新行 `INSERT` 时跳过 `null` 字段，MySQL 填入列默认值空字符串 `''`；前端收到 `layout = ''` 不触发回退，`'' !== 'top'` 直接掉进左侧栏布局分支；
     - 即使曾在 147 单独修过 `layout='top'`，若 146 源库未同步清零，重发时 146 上的 `flatten_children=0` 仍会把 147 覆盖回 `0`。
- **永久根治（三层防线）**：
  1. **清零存量**：用 `sql/79_dml_fix_all_menu_layout_top_146_147_20261231.sql` 在 **146 与 147 双库同时执行**，将全部 43 个自建 `type IN (1,2)` 菜单统一改为 `layout='top', theme='light', flatten_children=b'1'`，183 个 `type=3` 按钮改为 `layout='', theme='', flatten_children=b'1'`；
  2. **锁死 SQL 生成红线**：已落地强制规则 `.agents/rules/yims-system-menu-release-guard.md` 并同步写入三大建模块 skill，凡写 `system_menu` 严禁 `NULL`，`type IN (1,2)` 必写 `b'1', 'top', 'light'` 且 `ON DUPLICATE KEY UPDATE` 必含这 3 列；
  3. **发版后巡检/平台兜底**：发版后跑一行 `SELECT COUNT(*) FROM system_menu WHERE deleted=0 AND type IN (1,2) AND (layout IS NULL OR layout='' OR theme IS NULL OR theme='')` 必须为 `0`；最彻底则由平台研发改 `system_menu.layout` 列默认值为 `'top'`（或前端判断 `(!layout || layout === 'top')`）。

## 9. 业务配置表数据不随 146→147 发版同步（如 `yims_ai_report_schedule_config`）

- 平台发版仅同步元数据表，**不同步业务表内数据**。例如 12-30 能源报表发版后，147 上 `yims_ai_report_schedule_config` 仍只有旧的 8 条（缺 7 条能源报告注册记录且缺 `uk_report_code`），需用 `sql/80_dml_147_sync_energy_ai_schedule_config_20261231.sql`（`WHERE NOT EXISTS` 幂等事务）补齐到 147，夜间 `aiReportIdleDispatcher` 才会调度能源报告跑 AI。

## 10. `base_data_source_table_column.type` 误写 `'text'` 致 147 物理表 `LONGTEXT` 退化为 64KB `TEXT`

- **现象**：146 生成能源报告完全正常，发版到 147 后首次点「生成月份报告」报 `ExecuteScriptException: Data truncation: Data too long for column 'report_html' at row 1`（伴随前端监控弹 `Javascript-Vue语法异常`）。
- **根因**：146 物理表 DDL 建了 `LONGTEXT`，但 `base_data_source_table_column.type` 写成了 `'text'`；146→147 发版按元数据自动建表，将 7 张能源报告表全部 29 个大字段（`report_html` / `report_data_json` / `ai_analysis_md` / `ai_analysis_html` / `diff_reasons_json`）建成了 64KB 的 `TEXT`。
- **修复与铁律**：147 跑 `sql/81`（DDL 升 `LONGTEXT`）+ 146/147 双库跑 `sql/82`（事务把元数据 `type` 改为 `'longtext'`）；以后凡物理表是 `LONGTEXT` / `MEDIUMTEXT` / `JSON`，`base_data_source_table_column.type` 必须原样写 `'longtext'` / `'mediumtext'` / `'json'`，严禁降级写 `'text'`。

## 11. `base_code.for_prompt` JSON 写 `b'0'` 报错、通用函数搜索匹配规则与 138 SR 缺列

- **`base_code.for_prompt` 列类型是 `JSON`**：写 `b'0'` 会触发 `Cannot create a JSON value from a string with CHARACTER SET 'binary'` 导致事务脚本半途失败，必须写 `NULL`。
- **「通用函数」搜索框仅匹配 `base_data_source_catalog.name`**：不匹配 `code` 与 `base_code.function_name`；创建自定义函数目录记录时，`name` 必须填英文函数名（如 `mountDeviceDataTrendH5`），写中文描述会导致在平台搜索函数名搜不到。
- **138 测试 StarRocks 缺 `is_high_speed` 列**：146 测试环境老看板带高低速筛选会报 `Column 'f.is_high_speed' cannot be resolved`，需在 `192.168.0.138:9030 / lcp_stage` 执行 `ALTER TABLE lcp_stage.yims_record_finish ADD COLUMN is_high_speed tinyint(4) NULL COMMENT "是否高速(1高速 0低速)" AFTER equipment_number` 补齐（StarRocks 同表一次仅能执行一个 Schema Change）。
