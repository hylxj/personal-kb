---
title: YIMs+ 复杂表格表单与 StarRocks 数据中心视图开发避坑
category: 01-company
tags: [yims-plus, spreadjs, starrocks, data-center-view, snowflake-id, html5, canvas2d, goview]
summary: 沉淀 YIMs+ 复杂 Excel 风格计划书模块（CT 削减推进计划）、StarRocks 通用视图 view_process_device 开发，以及 GoView 看板空壳直挂原生 HTML5+Canvas 2D 微应用（设备数据倾向分析）的核心模式与典型坑点。
updated: 2026-12-31
sources: [4923d4b2-8a91-444c-b704-93fb4c07f6ed, d6ad9c28-49f5-40c9-81bf-9e5ac2dce9b1, b379e41e-fc60-41e6-a28a-35f7086c9280]
---

## 1. 复杂表单模块（计划书类 `CT削减推进计划` / `生产性向上实行计划书` 与 SpreadJS 避坑）

- **单表 + 语义 JSON 架构（CT 削减推进计划 `2133045203688288258`）**：`yims_ct_reduction_plan.ct_items_json` 冗余保存 `id/name`，日程按真实 `YYYY-MM` 作键，兼顾整表还原与智能体分析；财年动态表头（`FactoryAnnual=1995`，4 月~次年 3 月）；每条事项成对 2 行（计划/实绩）用原生 SpreadJS `addSpan` 纵向合并 + 右侧操作列成对增删；共享生成函数 `generateCtReductionPlan` + MySQL Event + MQ `MessageHandling` + 手动生成按钮。
- **动态行/列高亮规则**：
  - **`CT削减推进计划`**：某事项当月有计划或实绩时，将高亮底色 `#D6F3FC` 从 `NO`（B 列）经 `日程`（I 列）**连续拉通至本月之前的所有月份列**，无缝衔接本月列 `#B3E9FA`；清空当月值时实时恢复白底。
  - **`生产性向上实行计划书`（`2132999578368143361`）**：当月列（含月份表头 R7、课级 KPI 汇总 R8~R10 及明细）+ 当月有计划/实绩的施策两行（`B..Y` 列，不含右侧操作列 `Z`）均用浅蓝 `#E8F4FD` 标注，在 `OnLoaded / OnValueChanged / OnClicked` 实时联动重算，切入历史/未来不含当月期数自动全表白底。
- **SpreadJS 模板 & 组件 4 大避坑**：
  1. `07_OnLoaded.js` 工程去重集合误写为 `new Map()` 却调用 `.add()` 报错（应为 `new Set()`）。
  2. **Table 绑定覆盖中文表头**：`showHeader: true` 绑定数据时 Table 会用英文字段名覆盖表头行；必须使用 **YIMs+ 双行表头**（可见行放中文蓝灰表头 + 必填红 `*`，Table 内部绑定表头下移一行设 `visible: false`）。
  3. **消除横穿空白区黑线与 Excel 坐标条**：设 `frozenlineColor: 'transparent'`、`rowHeaderVisible/colHeaderVisible: false`，文本与数字列加 `textIndent: 1`。
  4. **日期月份被自动解析成 `2025/1/1`**：单元格禁用普通文本改用平台原生 **`MonthPickerCellType`**（`OnLoaded`/`OnValueChanged` 按 `YYYY-MM-01 00:00:00` 绑定赋值、显示 `YYYY-MM`，脚本用 `normalizeYm` 兼容解析）。

## 2. StarRocks 数据中心视图开发（`view_process_device` / `view_line_monthly_actual_headcount`）

- **表与目录**：挂在「智能体 → 通用」（`parent_id=2036270612636241921`），需同步 138/137 StarRocks DDL + 146 MySQL 5 张元数据表（`base_data_source_catalog` / `view` / `view_column` / `base_code` / `base_code_version`）。
- **JSON 展开与关联视图（`view_line_monthly_actual_headcount`）**：展开 `yims_production_line_headcount.headcount_json` 为 `(line_code, stat_month, actual_headcount)`，需先确认 MySQL → StarRocks Flink CDC（`146→138`、`147→137`）已同步基表后再执行 `CREATE OR REPLACE VIEW`，同产线跨课重复按 `update_time DESC, id DESC` 去重并过滤 `<= 0` 空值。
- **必避 2 个大坑**：
  1. **StarRocks `group_concat_max_len=1024` 截断非法 JSON**：多工位设备拼接 JSON 实测超 1,200 字节，`GROUP_CONCAT` 会直接截断成非法 JSON；**必须改用 `ARRAY_JOIN(ARRAY_AGG(JSON_STRING(JSON_OBJECT('station', ps.code, 'fix', ps.fixture_nums)) ORDER BY ps.code, ps.id), ',')`**，并外层 `SELECT DISTINCT` 消除重复配置脏行。
  2. **146 手工分配雪花 ID 并发撞号**：不同脚本同日使用相近手工 ID 段（如 `2138000000000002601`）会覆写 `base_data_source_catalog` 导致页面找不到视图；分配前需预留日期戳独立号段并查 9 张平台表 0 冲突。

## 3. YIMs+ 看板空壳直挂原生 HTML5 + Canvas 2D 微应用模式（`设备数据倾向分析`）

当需要一屏平铺 `4~72` 张实时图表且要求毫秒级渲染与定制交互时，GoView 原生 `DynamicGrid + ECharts` 会严重卡顿；可采用 **「极简 `base_chart_config`（`isBackendExecutes: false`）空壳 + 自定义函数浏览器端直挂原生 HTML5/Canvas 2D」**，不改公司 Vue 源码、零外部部署，直接复用 `ctx.db.query` 与 `ctx.openPage`（源码见 `yims_skill/code/device_data_trend_h5/`）：

1. **`Template` JSON 必须包裹在 `viewJson` 内部**：GoView 引擎仅读取 `viewJson.componentList`、`viewJson.pageEvents` 与 `viewJson.editCanvasConfig.previewScaleType: "full"`（`config_json` 配 `{"isBackendExecutes": false, "searchSchemas": []}`）。误将 `componentList` / `pageEvents` 放顶层会导致画布一片空白且不触发挂载脚本。
2. **穿透 `transform: scale` 定位无缩放视口 + 路由防重卸载**：在 `Template` 放 1 个透明锚点文本（如 `__YIMS_DEV_TREND_H5_ANCHOR_...__`），`OnInitConditions` 与 `OnRefreshingComponentValue` 双钩子异步触发（入口加路由级幂等锁）；挂载函数用 `document.createTreeWalker` 找到锚点后向上穿透 GoView 缩放层定位外层无缩放主视口（严格避开顶部导航与左侧菜单栏），以 `position: absolute; inset: 0` + `ResizeObserver` 覆盖，并定时监听路由变更自动卸载 DOM/样式还原容器。
3. **纯 MySQL 三步无 JOIN 查法与抽样护栏（零 StarRocks/智能体）**：
   - **边界**：147 生产 MySQL `yims_record_finish`（~992 万行）仅保留**近 ~2 个月热数据**（`2026-11-04` 至今），`yims_record_finish_auto_child` 达 6,025 万行；
   - **三步走索引**：① 查小表 `yims_inspect_auto` + `yims_inspect_auto_child(type='Value')` 取上下限/控限；② 查 `yims_record_finish`（强走 `idx_line_start_equipment`，单次上限 `MAX_DAYS=30` / `MAX_FINISH_SCAN=30000`）；超过 `2,000` 条（≤3 个检查项放宽至 `5,000`）时做 **100% 保留 NG（≤60% 上限）+ OK 等距抽样**；③ 将 `record_id` 按 `CHUNK_SIZE=400, CONCURRENCY=3` 分片并发查 `yims_record_finish_auto_child`（强走 `idx_rfac_record_id`，实测 35# 5 天 2,000 件×34 项单批 13,200 行耗时 ~334ms），前端内存计算 Cpk 与统计并通过 `devicePixelRatio` 原生 Canvas 2D 秒绘多图（点击单图放大可加载该单项全量最多 `10,000` 点）。
4. **下拉模糊搜索切勿拼入 19 位雪花 `id`**：仅按显示名称 `label` 过滤且前缀命中置顶，否则搜 `"29"` 会把所有 19 位雪花 ID 中恰含 `"29"` 的无关产线全匹配出来。
