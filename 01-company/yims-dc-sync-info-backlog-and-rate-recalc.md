---
title: 压铸稼动率异常偏低（队列积压）与合模数台账漏算排查及根治
category: 01-company
tags: [yims, die-casting, mq-backlog, DailyRateHistoryTask, mould-close]
summary: 排查压铸机正常生产却稼动率暴跌（qaDataWarnAlarmMsgTrigger 同步重查询拖死 dc_sync_info 队列）及补排班漏算合模台账（rebuildMouldClose 排末尾超时），并固化重算与兜底机制。
updated: 2026-12-31
sources: [bae90bc6-564c-4212-b49b-15de3ba18d53, d6ad9c28-49f5-40c9-81bf-9e5ac2dce9b1]
---

## 1. 稼动率异常偏低（`dc_sync_info` 队列积压）

- **三层对账**：压铸 Mongo `172.168.14.251` 心跳正常 + SR `dc_shot_record` 压射正常，但 `yims_record_finish` 停滞 → 查 147 `base_message_history` 发现 `dc_sync_info` 落后 18.5 小时（每条耗 15~25s）。
- **根因**：`updateInspectInfo`（`2080102857372135426`）与 `processAutoInspection`（`2034175454608363522`）末尾同步 `await qaDataWarnAlarmMsgTrigger(...)`，每次压射对全部重要项目做全历史 `REGEXP` 扫描 + 跨库查 SR。
- **止血与重算**：注释两处同步调用，队列立即追平；重算直接调用 `DailyRateHistoryTask(targetDate, null)`（内置先清 `yims_rate_history` 重算、自动删已达标 `yims_strategy` 异常单）。

## 2. 压铸合模数台账（`yims_mould_close_record`）漏算

- **禁区**：切忌在「合模数台账」页面手工点「新增」（会调 `updateMouldCombined` 导致模具总合模数重复累加）。
- **正确补算**：调用 `recalcAfterHistoryShiftPlanChange({ shiftPlanId, production_line_id, shift_day, skipNotActive: true })`。
- **根治**：原函数把 5 个重步骤串行且 `rebuildMouldClose` 排第 5 步常被超时掐断 → 提前到第 1 步；并在每日 08:00 `autoCalcCombined`（`2046820694426185729`）增幂等防重 + 近 3 天漏单自动兜底巡检。
- **典型误删场景（排班改错班次）**：若次日 08:00 后有管理员批量修改历史排班时把班次选错（例如实际 `1S` 白班生产却错改成 `shift_type='6'` `1班制（2S）` 夜班），`recalcAfterHistoryShiftPlanChange` 会先 `DELETE` 该机台当前在机模具的昨日合模记录，再按错误的 `2S` 时间窗查 StarRocks 得 0 条，导致合模台账被删空且昨日稼动率/达成率/CT 一并清零（`yims_mould_info` 实时累计值不受影响）。**排查特征**：`yims_shift_plan.update_time > 08:00` + `yims_mould_close_record` 自增 ID 出现断号。**解法**：直接在排班页面改回正确班制（如 `1班制（1S）`）保存，自动触发重算全量无损恢复（切忌手工新增合模数）。
- **压铸平均值口径**：`设备检查项目`「计算平均值」（`1999292954549731329`）压铸线（`type='Casting'`）取 `全自动模式(4)` + `高速压射(is_high_speed=1)`，非压铸线取 `自动模式(3)`。
