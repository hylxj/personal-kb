---
title: YIMs+ 四大核心指标（稼动率/不良率/直行率/达成率）规则统一与 20 项源码改造（sql/78）
category: 01-company
tags: [yims-plus, kpi-formula, DailyRateHistoryTask, active-rate, ng-rate, straight-rate, achieve-rate, mysql-bigint]
summary: YIMs+ 稼动率/不良率/直行率/达成率四大核心指标对标 2026-12-16 确认版 F 列全量核对与 20 项平台函数/看板改造（sql/78），以及 MySQL 元组 IN 雪花 ID 丢精度等 4 个核心避坑点。
updated: 2026-12-30
sources: [d6ad9c28-49f5-40c9-81bf-9e5ac2dce9b1]
---

## 1. 背景与确认口径（2026-12-16 确认版 F 列 + 2026-12-30 落地 `sql/78`）

对标《YIMs+指标计算规则统计2026年12月16日确认版.xlsx》F 列（2026-12-11 修订版），核对并统一了 YIMs+（`192.168.0.146 / lcp_stage` → 同步 `192.168.0.147 / lcp`）四大核心指标（稼动率、不良率、直行率、达成率）共 **20 个**平台函数与推移分析看板脚本（事务脚本 `d:\工作项目\yims_skill\sql\78_dml_kpi_rules_align_f_col_20261230.sql` 及配套回滚脚本 `78_rollback_kpi_rules_align_f_col_20261230.sql`）。

### 用户最终拍板的 5 条业务边界

1. **达成率报工数**：**不过滤** `erp_qd_material_config` 白名单（白名单只在报工/QD 模块使用；达成率直接汇总 `erp_order_report.ok_qty`，08:00~次日 07:59:59 业务日窗口）。
2. **工位日直行率**（`getEquipmentStationOutputCount` `2074296829393039361`）：保留 `ex_flag = 0` 与 `mode = '3'`，**包含无二维码记录、取消 `qr_codes` 去重**，按 `投入OK累计次数 ÷ 累计投入次数`（`SUM(result=1) / COUNT(*)`，重复投算多次）。
3. **压铸实际稼动率**：合模数统一改查 StarRocks `dc_shot_record`（`line_code` + `product_code` = `yims_model.code`），覆盖 `DailyRateHistoryTask`、`calculateShiftPlanCtSum` 与 `getShotAutoRate`。
4. **比率上限**：稼动率、日/月达成率、小时达成率全部**维持 `<= 100%` 封顶**。
5. **保留不变的范围**：压铸不良率（`压铸课统计` 及不良率推移中的压铸分支）不动；`不良推移管理表`（`buildNgTrendManageReport`）与 `仕损月报`（`2059554369475506178` / `buildMonthlyLossSummaryData`）暂不动；`buildMonthlyActiveRateReportData`（制造部）的「部全体」改按部下全部已开启产线拉平求均值。

---

## 2. 四大指标最终计算公式与核心函数映射

| 指标 | 日 / 实时口径 | 月 / 部门口径 | 核心函数 / 看板 `version_id` |
|---|---|---|---|
| **稼动率（非压铸）** | `Σ(企划CT × 产出工程OK/NG) ÷ (排班时长 - 固定不稼动 - 计划性停止 + 休息稼动)`（封顶 100%） | 产线 = 当月排班日 `AVG(active_rate)`；部门 = 负责产线排班日均值平均 | `DailyRateHistoryTask`（`2118181020077453313`）、`getActiveRateTrendData`（`2059199480564084738`）、`getDailyActiveTrendData`（`2059200074028740609`）、`buildMonthlyActiveRateReportData`（`2138000000000001344`） |
| **稼动率（压铸）** | `Σ(企划CT × dc_shot_record合模数) ÷ 有效工作时长`（封顶 100%） | 同上 | `DailyRateHistoryTask`、`calculateShiftPlanCtSum`（`2043564923753074690`）、`getShotAutoRate`（`2070059146877661186`） |
| **不良率（非压铸）** | `报废件数(result='2', 有码去重+无码累加) ÷ (ERP报工ok_qty + 报废件数)`（产线/机种/部门同源，封顶 100%） | 月/期/部门 = `Σ报废件数 ÷ (Σ报工数 + Σ报废件数)`（直查基础表，不走日均值） | `DailyRateHistoryTask`、`queryShiftDailyNoGood`（`2044218410199420930`，修历史漏 `return`）、`不良率推移(日)`（`2057380438010294273`）、`analysisNg`（`2059135680779448321`）、`analysisNgMonth`（`2059151137557245954`） |
| **直行率** | 工位 `SUM(result=1)/COUNT(*)`（`ex_flag=0, mode='3'`）→ 设备串均并权 → 工程并行加权 → 机种 `MIN` → 产线 `AVG` → 部门 `AVG` | 查 `yims_project_straight_history`：`工程月均 → 产线取各机种工程 MIN → 部门取产线 AVG`；前 4 期按 4 月~次年 3 月财年 | `getEquipmentStationOutputCount`（`2074296829393039361`）、`直行率推移(月)`（`2058728485323599874`）、`直行率推移(日)`（`2067529508829851650`）、`直行率及NG(日)`（`2068865906367328258`） |
| **达成率（日/月/小时）** | 日 = `ΣERP报工 ÷ Σ排班小日程计划`（封顶 100%）；小时 = `Σ产出工程小时OK ÷ Σ小时计划`（封顶 100%） | 月产线 = `月报工 ÷ 月计划`（封顶 100%）；月部门 = `AVG(产线月达成率)`；过滤未来排班月 | `DailyRateHistoryTask`、`达成率推移(月/日)`（`2059558720562589698` / `2059931543332253698`）、`单日达成率`（`2071819319317164034` / `2071851025155813377`）、`getLineHourAchieveRealtime`（`2090642941812994049`）、`getLineHourPlanRealtime`（`2090676453110771714`） |

---

## 3. 排查与回放中捕获的 4 个高频技术坑

1. **MySQL 行构造器元组 `IN` 导致 64 位雪花 ID 精度丢失（`getShotAutoRate` 恒返 0）**：
   - 原代码写 `WHERE (product_line_id, production_line_id, shift_day) IN ((?, ?, ?))`，当 `BIGINT` 列与字符串参数在行构造器里混合比较时，MySQL 会隐式转为 IEEE754 `DOUBLE`（53 位有效精度），导致 19 位雪花 ID 尾数截断匹配失败（0 行返回）。
   - **根治**：改为 `(production_line_id = ? AND LEFT(shift_day, 10) = ?) OR ...`，单列等值比较走精确整数/字符串比较，15# 压铸机 `YS20148` 立即从 `0` 恢复为 `67.1%`，与 `DailyRateHistoryTask` 完全一致。
2. **JS 函数体内 `const` 放在顶层主循环之后触发 TDZ（`ReferenceError: Cannot access before initialization`）**：
   - `DailyRateHistoryTask` 采用「主循环在前、内嵌 `async function` 声明在后」写法（依赖函数声明提升），但 `const` 缓存变量不会提升，必须声明在主循环顶部。
3. **`yims_rate_history` 混查漏过滤 `shift='all'` 与 `model_id=0`**：
   - `yims_rate_history` 同时存班次行、机种汇总行（`model_id!=0`）与产线汇总行（`model_id=0`）；原多个推移看板漏加 `model_id=0` 导致把机种行/班次行混入 `AVG`，且 `DailyRateHistoryTask` 阶段 3 机种行曾错用采集 `ng/input` 覆盖了报废/报工口径（5WL 产线行 `0.20%` vs 机种行 `11.00%`）。
4. **同步平台函数 `calculateMinutesFromStart` 在本地 Node 沙盒回放的注意点**：
   - `calculateNotActiveMinutes` 调用 `ctx.funcs.calculateMinutesFromStart(...)` 时**不加 `await`**（同步函数），本地用 Node Proxy 模拟 `ctx.funcs` 时不能统一包 `async`，必须预加载源码并直接同步转发返回值。
