---
title: YIMs+ 能源周期报表全套体系（配置联动 + 7 张报表 + 人工总结 + PPT 投屏改版）
category: 01-company
tags: [yims-plus, energy-report, spreadjs, starrocks, ai-report, ppt-report, scheduler]
summary: 记录 YIMs+ 周期报告→能源报告模块从 0 到 1 全套架构（Phase 1 能源生产线/期基准/期目标/市政电量/计划产量 4 大前置配置、Phase 2 全厂与分 5 课 7 张能源报表及年度月度总调度）、仪表台账去「占比」+ 1表多线按当日报工产量动态均摊电量，及生产性管理报告与计划书改版。
updated: 2026-12-30
sources: [b379e41e-fc60-41e6-a28a-35f7086c9280, d6ad9c28-49f5-40c9-81bf-9e5ac2dce9b1]
---

## 1. Phase 1：能源报表 4 大前置配置与业务联动（`周期报告 → 能源报告 → 能源报表配置`）

1. **《能源生产线管理》新增「云星空成本中心生产线」联动**：
   - `yims_energy_production_line_relation` 增加 `erp_workshop_id` / `erp_workshop_name`，来源 ERP 报工配置 `yims_erp_config.erp_workshop → erp_bd_department.FName`；
   - 选中 YIMs 生产线仅映射 1 个加工车间时**自动默认选上**，多个时下拉收敛为这几个车间手选，无映射时兜底全量车间。
2. **《期基准值管理》（`yims_energy_period_baseline`）**：
   - 列表按「期 × 能源生产线」展平 5 列；支持「同步计算」按有数据月份求平均（**制造 1 课**取上一期 `10月~次年3月` 6 个月，**其余 4 课**取上一年 `1月~12月` 12 个月，跳过未采集月）；电表口径为 `08:00~次日08:00`，月选择器必须用 **`MonthPickerCellType`**；
   - **三入口自动联动**：手工新增/打开提交、同步计算提交、以及每年 `4月1日 10:00` 定时事件 `generateEnergyPeriodBaseline` 保存基准后，**自动联动创建/补齐《期目标值管理》**（不覆盖已手工改过的目标行）并展开同步 12 个月写入《单件目标值管理》。
3. **《期目标值管理》（`yims_energy_period_coeff` + `yims_energy_period_target`）**：
   - 新增/打开页在 `*期` 旁放置**唯一系数 `*目标用电量系数`**（默认 `0.962`，差异分析共用同一系数，字段兼容写入 `target_elec_coeff` / `diff_total_coeff`）；
   - 放开成对必填校验（允许单填用电量或产量，缺失侧及单件耗电量存 `NULL`）；提交时自动同步 `single_electricity` 至 `yims_energy_single_target_value`（12 个月，严格保留水/气目标值与备注）。
4. **《市政计量总电量管理》&《生产线计划产量配置》**：
   - `yims_energy_municipal_electricity` 按 `(period, ym)` 归一化存储，新增/打开为横向 12 个月单行录入并实时对照内部大区域合计；
   - `yims_energy_line_plan_output` 支持右上角「从小日程汇总」，沿用《小日程月报》口径取 `production_plan(is_first_edition=1)` + `yims_production_model_bom` 去重汇总至能源生产线。

## 2. Phase 2：7 张能源周期报表与年度/月度总调度

- **Wave 1（全厂 4 表，`sort=1..4`）**：
  1. `生产线每日单件耗电量统计表`（`yims_energy_daily_line_consumption_report`）：7 大区域日明细 + 产线按日 3 列（完整3列/仅用电/仅单件切换），日汇总缺失自动回退小时表 `08:00~次日08:00` 聚合；
  2. `生产线每月单件耗电量统计表`（`yims_energy_monthly_line_consumption_report`）：`期(多选)` 筛选，冻结左 4 列 + 15 组 × 3 列，超目标浅红底高亮；
  3. `大区域用电量统计表`（`yims_energy_large_area_report`）：7 大区域 + 内部合计 / 市政总表 / 差值 + 右侧**纯内联 SVG 交互饼图**；
  4. `生产线电量差异分析`（`yims_energy_diff_analysis_report`）：上上月 vs 上月对比，行内填差异原因，**保留「空压机及其它电量(b)」支持用户手填计划/实绩电量**，实时联动重算 `电量小计(c=a+b)`、`电量合计(d=c×当期唯一系数)`、`电量差异`、`差异率` 且重算不覆盖手填值；AI 逐条剖析实绩-计划 `>3000 KWh` 产线。
- **Wave 2（分 5 课 3 推移管理表，`sort=5..7`，共 15 个课子菜单）**：
  5. `生产线月度电量推移管理表`（`yims_energy_monthly_elec_trend_report`）：2 列网格纯内联 SVG 双轴组合图（蓝柱产量 + 橙线用电量 + 目标虚线），AI 重点抓「量降电不降/待机损耗」；
  6. `生产线月度单件电量推移管理表`（`yims_energy_monthly_single_trend_report`）：2 列 SVG 单件推移折线图（期基准灰点线 / 期目标绿虚线 / 实绩蓝线超标红点）；
  7. `生产线按日电量推移管理表`（`yims_energy_daily_elec_trend_report`）：支持 `期(多选) + 开始月~结束月`，SVG 1~31 日双柱双线图，**零产量耗电 `>=50 KWh` 标橙柱空载警示**，单件基准优先取《单件目标值管理》当月值。
- **总调度与部署避坑**：
  - 定时事件：`generateEnergyAnnualReports`（每年 `4/1 10:05`）+ `generateEnergyMonthlyReports`（每月 `1日 10:00`）调用 `energyReportsScheduleOrchestrator` 串行刷新全部 7 类 19 张报表，并接入 `aiReportIdleDispatcher` 优先级 `50..62` 夜间 `22:00-07:30` 错峰跑 AI（`manufacturing_manager` 零工具 Plan B）；
  - **热激活 MQ 消费**：上线后需在「消息处理脚本」将 `generateEnergyPeriodBaseline_init` / `generateEnergyAnnualReports_init` / `generateEnergyMonthlyReports_init` 去掉 `_init` 保存一次；
  - **避坑**：物理表日期列避免用 MySQL 8.0 保留字 `year_month`（用 `biz_month` 或反引号）；`MasterTableSource` 必须用原生分页返回 `{ data, total }`。

## 3. 生产性管理 3 报告「人工分析及总结」& PPT 报告浅灰投屏改版

- **3 份报告追加可保存「人工分析及总结」**（月度稼动率推移 / CT达成情况 / 月度小时出来高推移）：
  - 物理表及元数据新增 `manual_summary` (`LONGTEXT`) 与 `manual_updated_time` (`DATETIME`)；
  - `*Task` 新增 `mode='save_manual'` 仅更新人工区与 `report_html`（不动 AI 状态），且 `annual/daily/monthly/single/retry_ai/poll` 全路径**先读回再重渲染，防止定时刷新或重跑 AI 冲掉人工总结**；`view*Modal` 检测无 `id="manual-summary-input"` 时对历史旧快照无感补渲染。
- **生产性报告 PPT 网页版（浅灰投屏 + 全屏放大）**：
  - 舞台/导航/工具栏改浅灰（`#ECEEF2` / `#E5E7EB`）+ 纯黑 `#000000` 微软雅黑（**题目 `13pt` 加粗，字段正文 `11pt`** 适配投影）；
  - 左侧导航简化为白底黑字 `24px` 粗体 **`P1..P18`**（可收起/展开）；工具栏移至底部居中浮动可折叠，常规与全屏下均支持 **`Enter` 下一页 / `Shift+Enter` 上一页**（按钮点击自动失焦防误触，输入框回车正常换行）；
  - 全报告 18 页全部 23 处图表/表格追加右上角 **`⛶ 放大查看`（`98vw × 96vh` 占满整屏，带缩放与吸顶表头）**；`viewMonthlyProductivityReportModal` 通过 `data-ui-theme="light-gray-v4"`（`sql/68_20261230`）自动无感重渲染历史报告（无需重算或重复调 AI）：**恢复顶部固定浅灰工具栏**（左：`收起导航 / PPT 放映模式 / 纵向通览模式`；右：`全屏演示 / 导出 HTML`），将 **`◀ 上一页 | P1 / 18 | 下一页 ▶` 独立拆为右下角浮动条 `.pager-float`**（`bottom: 14px; right: 20px;`，打印/PDF 时自动隐藏）。

## 4. 仪表台账去「占比」与「1 表多线」按当日报工产量动态均摊电量

- **字段策略（零 DDL 兼容 StarRocks）**：`yims_energy_instrument_physics_line_relation.rate` 在 147 上为 `NOT NULL` 无默认值，且同步至 StarRocks 137 并被智能体视图 `view_energy_meter` 读取。方案为**前端 `_create`/`_edit-or-view` 彻底移除「占比」列（子表 `B:D` 合并放 `能源生产线`，`E` 列放 `删除`，第 3 列改只读 `_merge_pad2` 防 `Column4`），库表保留 `rate` 列**；提交时新增默认写 `rate=1.00 / symbol='add'`，编辑自动保留既有 `symbol`（如 1029/1031 的 `subtract`）及 1 表 1 线历史 `rate`（如表 181 的 `0.50`）。
- **两段式动态均摊架构（下游零改动、能量 100% 守恒）**：
  1. **整点采集实时分摊（`dc_elec_all` `MessageHandling`）**：1 表 1 线沿用原静态 `rate` 逻辑；1 表多线必须**先按正负符号（`add` / `subtract`）分组独立处理**——只有「同符号且产线数 > 1」的共享分摊组才按当日营业日（`08:00~次日08:00`）`erp_order_report.ok_qty` 占比分摊并守恒尾差（全 0 产量按 `1/N` 等额均摊）；若为一正一负子表扣减（如表 `182` `CVT 1#柜分表` 在 `S39` 为 `add`、在 `S40` 为 `subtract`），两侧各自独立按 100% 全量加减，还原上一小时总读数只取单侧符号分组，严禁跨正负号累加或按产量拆分；
  2. **日终兜底重算（`recalcMultiLineMeterElecDaily`，每日 `08:15` MySQL Event + MQ 消费）**：按 `(instrument_id, normalized_symbol)` 分组筛选 `HAVING COUNT(*) > 1`，仅重算同符号共享分摊组，复用分布式锁 `yims_energy_elec_all:{instrumentId}` 幂等回刷小时明细与日汇总。上线需在平台「消息处理脚本」将 `recalcMultiLineMeterElecDaily_init` 去 `_init` 保存一次热激活。
- **配置变更与全厂电表核对避坑清单**：
  - **修改 `rate` 时的防跳变保护**：若某块表此前以 `rate != 1`（如表 `181` 的 `0.50`）写入过小时示数 `value = curEnergy * rate`，改为 `rate = 1.00` 或迁线时，必须同步把该表最新一条待回填整点（`diff = 0`）的 `value` 还原为 `100%`（如 `value * 2`）并更新其 `production_line_id`，否则下一整点会因 `curEnergy - 0.5*prevEnergy` 产生百万 kWh 级虚假尖峰；
  - **全厂电表 6 维核对链路**：同时比对 Excel（电表清单 + 电量计算依据 Col F/G + 采集器 11 IP）、`147/146` MySQL（`yims_energy_instrument` / `yims_energy_large_area_power_configuration` / `yims_energy_production_line_relation` / `yims_energy_instrument_physics_line_relation` / 近 7 天 `yims_energy_instrument_record`）、`172.168.14.251:5432` PG（`category_id = 65 电量采集` 11 台集线器与 178 个采集组）及 `172.168.14.251:27017` Mongo `dc_elec_all`，可一次性定位表号错配、采集器漏配/误录、报废表空轮询、产线错绑、符号配反、制表符 `\tadd`、孤儿关联及硬件整机离线（如 `集线器7#` `192.168.15.210/.211` 20 块表全灭）。
  - **PG 改表后必须重载网关缓存**：直连 `14.251:5432` PG 修改点位/采集组（`sql/73`）后，Go 采集网关启动时已将配置缓存在内存中，必须在采集平台 Web 界面对对应集线器（如 `集线器6-2# / 6-4# / 4#`）触发一次保存/下发（或重启容器）才立即生效。
  - **智能体单表视图正负抵消注意**：StarRocks `view_energy_meter_reading_day_record` / `hour_record` 若未带 `production_line_id` 字段，AI 直接查单块正负共用子表（如 `182`）时 `SUM(diff)` 会把 `+X` 与 `-X` 抵消为 `0`（不影响 7 张能源报表，有问答需求时再补 `energy_line_code`）。

## 5. 《CT 达成情况》按机种展开（`sql/76`）& 生产性两表「制造部」部级维度（`sql/77`）

- **《5.2 CT 达成情况》& PPT P14「产线 × 机种」改造（`sql/76`，5 个函数 146/147 通用）**：
  - **企画 CT 来源与多值拼接**：取当期（4 月~次年 3 月）`yims_shift_plan` JOIN `yims_shift_plan_model (model_id!=0)` JOIN `yims_model`；同一「产线 × 机种」存在多个不同企画 CT 时按首次排班先后去重并逗号拼接（整数去 `.0`、小数留 1 位，如 `64,54`、`16.5,23`），`.xls` 导出格加 **`mso-number-format:'\@'`** 防止 Excel 吞逗号识别成千分位 `6454`；
  - **实际 CT 与防汇总行干扰**：取 `yims_production_rate_history (rate_type='5', model_id!=0, real_value>0)` 按 `(production_line_id, model_id, 月份)` 求均值；注意 `DailyRateHistoryTask` 每班会额外插 1 条 `model_id=0, real_value=0` 汇总行，未剔除会导致企画 CT 均值向首机种偏移；
  - **逐月标红**：每月以「当月实际 CT > 当月该机种排班企画 CT」（无当月排班则回退全期均值）标红；SVG X 轴产线名与机种名须独立截断，避免长产线名截掉机种名。
- **《月度稼动率推移》&《月度小时出来高推移》追加制造部维度（`dept_code='SC'`，`sql/77` 12 个函数）**：
  - 列表排序 `FIELD(dept_code, 'SC', 'SC01', 'SC02', 'SC03', 'SCDC', 'SCSIN')` 置顶制造部；生产性报告（PPT）仅筛选 5 个课，天然隔离不混入部级记录；
  - **小时出来高部级汇总口径**：顶部组合图与摘要条按**全制造部 5 个课全部有效产线人时加权**（`Σ有效产量 ÷ Σ(净排班小时 × 人数)`），而非各课小时高的简单算术平均；明细表各课行与对应单课报告 100% 一致；
  - **SQL 直改 `base_code_version` 后不生效排查**：页面按钮脚本（`CustomAction`）实时拉取，但 `ctx.funcs` 全局函数（`type='function'`）会被前端内存或服务端缓存，部署 SQL 后页面需 **`Ctrl + F5` 强刷**；若仍走旧逻辑则到平台「自定义函数」打开对应函数点一次保存清服务端缓存。
