---
title: YIMs+ 模具报修→装模→生产确认→待送检关联断裂排查（repair_ids 误清空）
category: 01-company
tags: [yims, mould, bpm, repair_ids, bug-fix]
summary: 定位旧送检单终审通过时将模具 yims_mould_info.repair_ids 一刀切置 NULL、误清在途新维保单导致后续无法进入待送检列表的 Bug，并给出精准剔除修复。
updated: 2026-12-25
sources: [bae90bc6-564c-4212-b49b-15de3ba18d53]
---

## 1. 易混淆现象

- `production_confirmation_ledger` 列表的「操作时间」显示 `update_time`（确认提交时间）而非 `create_time`（装模生成时间），跨天确认容易误以为某次装模未生成记录。

## 2. 关联断裂根因与修复

- **根因**：`workflow_verify_four`（品管课长确认）的 `OnFlowChanging`（`2054822156678787074` / `2056928514970546177`）以及 3 处送检新增 `OnSubmit`（`2054822155240140802` / `2056195124772270081` / `2056928539410755586`）直接 `UPDATE yims_mould_info SET repair_ids = NULL WHERE id = ?`，误清在途新定期保养维保单 ID → 装模 `source_ids` 为空 → 同意量产回写不了 `yims_mould_repair.pcl_id` → 进不了待送检列表（要求 `pcl_id IS NOT NULL AND finish_need_quality = 1 AND inspect_id IS NULL`）。
- **修复**：改为按当前送检单 `source_ids` 精准剔除（`filter(s => !removeSet.has(s))`），保留其他在途维保单；历史断链单补齐 `yims_mould_repair.pcl_id`、`production_confirmation_ledger.source_ids`、`yims_mould_install_record.source_ids` 即可恢复。
