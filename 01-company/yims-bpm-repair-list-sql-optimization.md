---
title: YIMs+ 保全/技术报修列表 20 秒超时排查与覆盖索引+延迟关联优化
category: 01-company
tags: [yims, mysql, bpm_process_instance, sql-optimization, covering-index, deferred-join]
summary: 解决 repairRecordDataSource（27 个报修菜单共用）因 bpm_process_instance 3.4GB 聚簇索引回表与 9 表 JOIN 分页 COUNT 导致的 20 秒 JDBC 超时，响应降至 20~300ms。
updated: 2026-12-25
sources: [b379e41e-fc60-41e6-a28a-35f7086c9280]
---

## 1. 现象与根因

- `192.168.0.147 / lcp` 报修列表报 `ExecuteScriptException: Communications link failure (20s)`。
- `bpm_process_instance` 虽仅 12.5 万行，但因 `bind_data_flows` 存大 JSON/图片致聚簇索引达 **3.4 GB**，原索引 `idx_business_key_definition_code(business_key, definition_code)` 未覆盖 `current_node_id`，2.25 万行驱动表逐行回表读 3.4 GB。

## 2. 索引改造与关键坑点

- **坑点**：仅新增 `idx_biz_def_node(business_key, definition_code, current_node_id)` 后依然慢——因旧索引前两列相同且更短，MySQL 优化器继续选了旧索引，**必须同步删除冗余旧索引**：
```sql
ALTER TABLE bpm_process_instance
  ADD INDEX idx_biz_def_node (business_key, definition_code, current_node_id),
  ADD INDEX idx_def_node_biz (definition_code, current_node_id, business_key),
  DROP INDEX idx_business_key_definition_code,
  ALGORITHM=INPLACE, LOCK=NONE;
```

## 3. 代码优化（`repairRecordDataSource`，`code_id=2041690277902553090`，覆盖 27 菜单）

1. 状态不含 `'start'` 时，`LEFT JOIN` + `COALESCE(i.current_node_id,'start') IN (...)` 改为 **`INNER JOIN` + `i.current_node_id IN (...)`**，直接命中 `idx_def_node_biz`（`维修暂停` `9,587ms → 19.7ms`）。
2. `已确认`（占 99%）与 `全部记录` 改为 **「轻量 `COUNT(*)` + 延迟关联」**：先只 JOIN 条件必需表查 `CAST(a.id AS CHAR)`（防 19 位雪花 ID 精度丢失）取当前页 20 个 ID，再回表 `WHERE a.id IN (...)` 查 `a.*` + 9 张维度表（降至 `<0.3s`）；顺手清 `全部记录`（`2041679552249335809`）第 55 行残留 `debugger;`。
