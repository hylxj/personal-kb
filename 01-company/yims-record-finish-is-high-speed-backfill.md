---
title: 千万级 yims_record_finish（MySQL + StarRocks + 双中台映射）零锁表加列与历史回填实战
category: 01-company
tags: [yims, mysql, starrocks, ddl, backfill, is_high_speed]
summary: 记录为 1,283 万行 yims_record_finish 在线追加 is_high_speed 字段、同步两张平台映射表与 5 个采集函数、以及百万级历史数据在 StarRocks 3.5 与 MySQL 147 平滑回填的完整规范与语法避坑。
updated: 2026-12-25
sources: [bae90bc6-564c-4212-b49b-15de3ba18d53]
---

## 1. 零锁表物理加列与双中台映射

- **物理加列**：MySQL 8.0.30（7.44 GB）放表末尾、允许 `NULL`（非压铸置 `NULL` 防误判低速）并显式指定 `ALGORITHM=INSTANT` 毫秒级完成；StarRocks 137 开启 `fast_schema_evolution = true` 秒级完成。
- **易漏双中台映射**：`base_data_source_table` 中 `yims_record_finish` 同时存在两张映射表：`2034159713851019266`（`完工信号表`→SR 137）和 `2084151255322652673`（`完工记录-业务库`→MySQL 147），均须补列。
- **5 处采集函数**：`syncFinishRecord`、`dc_sync_info/MessageHandling`、`dc_msg/MessageHandling`、`disposeDcData`，以及**最易漏的 `syncFinishDataToStarRocks`（`TABLE_CFGS.yims_record_finish.columns` 追加 `'is_high_speed'`）**。

## 2. 百万级历史数据平滑回填避坑

- 不可靠「改 MySQL → 重置 `sync_flag=0`」重推：147 仅留近 3 个月且 `syncFinishDataToStarRocks` 对 SR 已存在 `id` 直接跳过 `INSERT`。
- **StarRocks 3.5 `UPDATE ... FROM` 语法坑**：不支持 `FROM (SELECT ...)` 直接套子查询，必须写成 **`WITH src AS (...) UPDATE yims_record_finish SET is_high_speed = src.hs FROM src WHERE ...`**。按 `device_code = equipment_number` + `end_time ± 15s` 关联 `dc_shot_data_history` 分 13 批回填 131.5 万行。
- **147 MySQL 回刷**：Node 脚本从 SR 按天拉结果，每批 1,000 行独立事务 + `80ms` 间隔 + `WHERE is_high_speed IS NULL` 幂等回刷（97.8 万行 3~8 分钟平滑完成）。
