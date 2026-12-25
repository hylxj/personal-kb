---
title: 加工线刀具更换实绩寿命归零/负数 & 长寿命分析缺失排查与修复
category: 01-company
tags: [yims, knife, tool-life, brother-cnc, sql-window-function]
summary: 定位自动采集换刀清零旧刀寿命、延迟登记覆盖峰值、Brother 兄弟机剩余倒数模式出现负数、以及 tableSourceknifeLonglifeAnalysis 窗口函数缺分组维度导致多机台记录消失的根因与修复。
updated: 2026-12-25
sources: [bae90bc6-564c-4212-b49b-15de3ba18d53]
---

## 1. 换刀旧刀寿命归零与覆盖（两层根因）

1. `2015699743899914242_create :: OnSubmit` 未区分自动采集（`is_auto_collection=1`），直接用默认 `old_knife_product_num=0` 刷零旧刀 `yims_knife_info.used_times` → **修法**：自动采集且未填数时仅置 `status=1`，并把旧刀当前 `used_times` 记入换刀记录。
2. 现场先复位 PLC、几小时后补录换刀，期间 `MessageHandlingToolLife`（`2034859314455252994`）把新刀 `1→27` 覆盖进旧刀 → **修法**：上机超 15 分钟且 `used_times > 0` 时加单调递增保护，采集值突降时跳过覆盖保留旧刀峰值。

## 2. 实绩寿命负数（Brother 兄弟机）

- `driver='2'`（剩余倒数模式）按 `actualUsed = t{n}_life - t{n}_life_used` 计算；当 CNC 手工把剩余值填大于设定寿命即出负数，现场在 CNC 刀具寿命画面修正（`剩余 <= 设定`），4 分钟内心跳自动刷正。

## 3. 长寿命分析多台设备记录消失

- `tableSourceknifeLonglifeAnalysis`（`2032329210751619073`）CTE 写成 `ROW_NUMBER() OVER (PARTITION BY figure_number_id ORDER BY create_time DESC, id DESC)`，共用图号的多台设备互相抢占 `rn=1`。
- **修法**：改为 `PARTITION BY production_line_id, model_id, project_equipment_id, slot_number, figure_number_id`（保留 `figure_number_id` 兼容同刀位刀盘+刀片组合刀）。
