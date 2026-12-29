---
title: YIMs+ 直行率（新老系统/多机种/月度口径）与产出工程倍率计算规则全解
category: 01-company
tags: [yims, straight-rate, fpy, output-rate, ct, kpi-formula]
summary: 厘清工位/设备/工程/产线四级直行率在新老 YIMS 间的关键口径差异、多机种合并与前端请求竞态错线问题，以及产出工程倍率对实际产量与最频 CT 的收敛改法。
updated: 2026-12-29
sources: [bae90bc6-564c-4212-b49b-15de3ba18d53, fdf74319-02da-420a-b8b0-e648929a61bc]
---

## 1. 四级直行率：新 YIMs+（146）vs 老 YIMS（143 `pass_rate_algorithm='2'`）

- **原始数据**：新系统强制 `mode='3'` 且有有效二维码（查 SR `yims_record_finish`）；老系统不限 `mode` 且无码逐条算（滤 `ex_flag=false`）。
- **设备层**：新系统读 `yims_project_equipment.execution_mode`（`1=串行` 算术平均、`2=并行` 按产出加权）；老系统按工位 DAG 路径串均并权。
- **工程层（最大差异）**：新系统 `calculateLineFPY` 一律按设备产出并行加权；老系统在 `pass_rate_algorithm='2'` 下取工程下各设备 `MIN`。
- **产线层与月推移**：跨机种日汇总均为各机种等权算术平均（新系统会把 0 产出排班机种 `100%` 算入拉高均值，策略告警 `strategyFpy` 按投入数加权）；月推移老系统取「机种×工程月均值 `MIN`」，新系统直接求 `AVG(straight_rate)`。
- **看板串线坑**：老 YIMS `straightRate/shiftAnalysis/index.vue` 切换产线未取消慢速 `/analysis-month` 请求，先发后回覆盖当前选中产线。

## 2. 产出工程倍率（`yims_config_input_output_num.out_rate`）

- 公式：`实际生产数量 = 产出工程数量 × out_rate`（保留 4 位小数支持 `0.5`，ERP 报工数与处置数不乘）；`最频 CT = 原最频 CT ÷ out_rate`（先按原始单次 CT 做 `0.6~2×planCt` 过滤，算完再除倍率）。
- 全库收敛在 **3 个核心函数**：`getProductionCountByProductionLineModelAndDate`、`getCTModeByProductionLineModelAndDate`、`calculateShiftPlanCountSum`（供 `yims_dashboard_history_count.product_num`）。

## 3. 直行率统计看板（`2013820227480981505`）口径错位与图表 Bug 排查清单

排查「报警占比饼图全 10%」及「红柱产品 NG 与蓝柱报警 TOP10 对不上」时，核实为以下 **代码 Bug + 配置坑 + 统计口径差**：
1. **右下饼图 `PIE_1`（`4a1c4c9f`）全显示 10%**：SQL 只过滤了整机 `r.result = '2'`，未过滤 `yims_record_finish_auto` 检查项本身是否 NG（缺 `IFNULL(a.value, '') <> '1'`）；每次整机 NG 会写入全部 59 个检查项导致所有项 `COUNT(*)` 完全相等，截取前 10 全部均为 `10%`。
2. **下面 3 张图没吃顶部日期筛选**：模板日期字段名是 `date`，但红柱 `201fb28a`、蓝柱 `8f77e238`、饼图 `4a1c4c9f` 全错写成 `conditions?.date1`，取不到值后静默回退为「当月 1 号~今天」。
3. **检查项上下限错配导致 99% 误报**：`yims_inspect_auto_child` 若将上下限同时配成 `0.000 / 0.000`（如 `测定1电流1500mA P4值`），只要实测不为 0 就全判 `danger`，连合格品也被算进报警 TOP1。
4. **红柱 vs 蓝柱/饼图口径三重错位**：
   - 红柱滤 `ex_flag = 0`、按 `COUNT(DISTINCT qr_codes)` 去重且只显示 `yims_shift_plan` 有排班的日期；
   - 蓝柱查 `yims_record_finish_auto_child` 且按 `COUNT(DISTINCT r.record_id)` 计数（复测多次重复累计，1 次 NG 并发多个 `danger` 子项）；饼图查的则是父表 `yims_record_finish_auto`（`...判定`）。
5. **中部折线 `XYY_NG`（`201fb28a`）两条线写反 & 分组冲突**：代码返回 `series: [seriesTarget, seriesRate, seriesNg]` 把「实际直行率」和「目标直行率」写反；且 `WHERE` 传 8 点业务日窗却按自然日 `GROUP BY DATE(start_time)` 分组。
