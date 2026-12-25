---
title: YIMS+ 数据存储全景与 71GB 大表 bpm_execution_log 零侵入列裁剪同步到 StarRocks
category: 01-company
tags: [yims, starrocks, mysql, data-sync, bpm_execution_log, architecture]
summary: 梳理 YIMS+ MySQL/StarRocks/智能体视图 3 层分工全景，并总结 71.3GB bpm_execution_log 不改原表、按主键水位裁剪 4 个大 JSON 列增量同步至 StarRocks（压缩后仅 15MB）的标准架构。
updated: 2026-12-25
sources: [b379e41e-fc60-41e6-a28a-35f7086c9280]
---

## 1. 数据分工全景

- **MySQL（`192.168.0.147 / lcp`，`ctx.db`）**：359 张业务表，负责 OLTP 事务、表单/BPM、主数据、排班、报工/ERP、点检/维保/模具、日结汇总表及 QA/完工热写入（含 `sync_flag`）。
- **StarRocks（`192.168.0.137:9030 / lcp`，`ctx.scadaDB`）**：129 张物理表 + **100 个 `view_*` 视图**，负责高频压射/熔炉/能源/设备状态、亿级 QA/完工分析看板、以及全部智能体只读问数（智能体严禁直查 MySQL）。

## 2. 71GB 大表 `bpm_execution_log` 零侵入列裁剪同步方案

- **痛点**：`bpm_execution_log`（46.6 万行，71.3 GB）99% 体积在 4 个大 JSON 列（`view_json` 均值 96KB/最大 408KB、`variables` 48KB），绝不能整表同步进 StarRocks。
- **方案**：实测只增不改，**无需对 71G 原表加 `sync_flag` DDL 或回写 `UPDATE`**。
  - StarRocks 建 10 列精简主键表（`PRIMARY KEY(id)`，`LZ4` 压缩仅 ~15 MB）；
  - MySQL 建 10 秒定时事件 `syncBpmExecutionLog` → MQ → `ctx.getLock('sync_sr_bpm_execution_log', 120)` → 查 SR `MAX(id)` 水位 → MySQL `WHERE id > ? ORDER BY id ASC LIMIT 2000` 主键顺序扫描 → 每 500 条批量写 SR（失败降级逐条），全平台所有 BPM 视图通用取审批人与审批时间。
