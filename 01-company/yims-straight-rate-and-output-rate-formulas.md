---
title: YIMs+ 直行率（新老系统/多机种/月度口径）与产出工程倍率计算规则全解
category: 01-company
tags: [yims, straight-rate, fpy, output-rate, ct, kpi-formula]
summary: 厘清工位/设备/工程/产线四级直行率在新老 YIMS 间的关键口径差异、多机种合并与前端请求竞态错线问题，以及产出工程倍率对实际产量与最频 CT 的收敛改法。
updated: 2026-12-25
sources: [bae90bc6-564c-4212-b49b-15de3ba18d53]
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
