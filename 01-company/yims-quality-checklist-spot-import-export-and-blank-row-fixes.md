---
title: YIMs+ 品质特性/点检导入导出、空行/全0单据防呆与作业标准书隔离修复
category: 01-company
tags: [yims-plus, quality-checklist, spot-equipment, excel-import-export, adverse-disposal, work-instruction, spreadjs]
summary: 沉淀 YIMs+ 品质特性管理/点检项目老模板双向导入导出与百万行流式导出方案、SpreadJS 空行与不良品全 0 单据防呆漏洞修复、以及作业标准书/作业手顺共表串数据与审批不落库 Bug 根治经验。
updated: 2026-12-29
sources: [bae90bc6-564c-4212-b49b-15de3ba18d53, b379e41e-fc60-41e6-a28a-35f7086c9280, d6ad9c28-49f5-40c9-81bf-9e5ac2dce9b1, fdf74319-02da-420a-b8b0-e648929a61bc]
---

## 1. 品质特性管理 / 审批空行三源头与全链路清洗

- **症状**：打开新增页第 6 行出现空行（或把旧 `NULL` 脏数据顶到第一行），提交后空行直接写入正式表并计入 `item_count`。
- **三源头根因**：
  1. `147` 正式表 `yims_project_quality_checklist_items` 存量全 `NULL` 脏行 + 加载 SQL `ORDER BY b.sort ASC, a.check_number ASC`（MySQL 升序把 `NULL` 排在最前）；
  2. SpreadJS 明细表 `Table_a6e6fcc7`（`rowCount=2`）自带默认空行 + 脚本主动写入废弃占位对象 `{ baselineStr: '判断基准', frequencyStr: '确认频率' }`（模板不绑这两列，界面看似空行实为非空对象）；
  3. 共用 `QualityOnClicked` 执行 `insertRow(tableRange.rowCount - 2, 1)` 位置错位 + 5 个提交/审批入口未过滤空行。
- **治本**：在 10 个核心脚本统一嵌入 `isBlankQualityRow`（仅当 22 个明细业务列全空/未勾选才判空，不误删无 `name` 的目视项及 `0` 值），将废弃占位替换为 `[{}]`，在加载/提交/课长承认落正式表全链路过滤并重算 `item_count`（`48_dml_fix_quality_checklist_blank_row_146_20261228.sql`）。

## 2. 老 YIMs 导入导出对齐 & 百万行前端流式 Excel 导出

- **品质特性管理（26 列 `A 生产线 ~ Z 备注`，按工程分 Sheet）& 点检项目管理（20 列 `A 产品线 ~ T 点检类型`，按设备分 Sheet）**：
  - **判定类型与 6 列兼容映射**（对齐新 YIMs+ `OnSubmit` 与点检引擎）：
    - `上下限 (1)`：写 `high` / `low`；
    - `基准/公差 (2)`：写 `baseline` + `high/low` 并同步回填 `toleranceHigh` / `toleranceLow`；
    - `文字建议 (3)`：同时写 `baseline` 与 `description`。
  - **确认频率映射**：将老模板中文（`首件/每日`、`首件/班`、`首末件/班`、`全数`等）自动映射为 `getPendingItemsWithShiftLogic` 识别的规范 key（`first_day`、`first_shift`、`fl_shift`、`fml_always`、`changed_all`）。
  - **主数据消歧**：`通用` 映射 `machine_id = '-1'`；点检 `A 产品线` 兼容老 YIMs 产品线名（如 `压铸2 Team`）与跨线/共用具体生产线名，导出时反向还原确保无损回导；全量前置校验（0 写入）+ `ctx.runInNewTransaction` 分批 100 行入库。
- **百万行 QA 机数据防 OOM 导出（`QA机数据管理`）**：维表预加载走 MySQL(`ctx.db`)，明细走 StarRocks(`ctx.scadaDB`) 按天统计后自动合并/按小时切分为 **~2 万行窗口**拉取（无深分页 `OFFSET`）；前端零依赖流式 OOXML 构建器（`CompressionStream('deflate-raw')` 边拉边压缩、清理控制字符、二维码保留前导零），按设备分 Sheet，超过 `1,048,575` 行自动拆 `设备编号_2`。

## 3. 不良品报工 `num=0` 单据漏网与审批页白屏（`yims_adverse_disposal_record`）

- **全链路漏洞**：
  1. `yims_finished_split` 将 3 个子物料 `ng_num` 全配为 `0`；
  2. 弹窗 `scrap_material` 无 `OnSubmit` 校验；新增页 `2007979694694641666_create` `OnSubmit` 仅有 `materialListcheck.length === 0`（3 行全 0 长度仍为 3）且在校验前先 `INSERT` 主表，另存在 `maintenance` 未声明笔误（应为 `row.maintenance`）；
  3. 审批加载函数 `adverse_disposal_load` 查询 `WHERE record_id = ? and ng_num > 0` 返回空数组后未判空直接读 `itemRes[0].creator` 致 `TypeError` 白屏，而线长确认 `OnSubmit` 未拦空表放行推至待检技确认。
- **修复**：弹窗回填与新增 `OnSubmit` 均拦截子物料 `<0` 或全 `<=0` 且将行校验前移到 `INSERT` 主表之前（保留纯修 `ng_num=0, maintenance>0` 场景）；`adverse_disposal_load` 做空数组降级；线长/检技确认 `OnSubmit` 拦截空明细及 SpreadJS 空白占位 `[{}]`（`42_dml_fix_adverse_zero_ng_146_20261228.sql`）。

## 4. 作业标准书 vs 作业手顺共表串数据 & 审批编辑不落库

- **串数据 3 重原因**（`workinstruction`）：
  1. 复制表单「作业手顺」（`WorkInstruction_1`, `2071825334603411458`）与「作业标准书」（`WorkInstruction`, `2059144692841377794`）共用物理表且无类型隔离字段 → 新增 `doc_type varchar(32) NOT NULL DEFAULT 'standard'`（`'standard'` / `'procedure'`）及联合索引 `(doc_type, create_time)` 并隔离两端 `MasterTableSource` 与 `_create/_edit` `OnSubmit`；
  2. 两菜单 `MasterTableSource` 审批状态子查询只按 `business_key = CAST(wi.id AS CHAR)` 匹配，未限 `definition_code` 导致自增小整数 ID 串捞其它表审批实例，且 `CAST` 失效联合索引；
  3. 作业手顺编辑页因复制遗留硬编码 `formName: "WorkInstruction"`，修正为 `"WorkInstruction_1"`。
- **审批界面修改不落库**：作业手顺实际节点 `workflow_2`（确认）与作业标准书 `workflow_1`/`workflow_2` 的 `OnSubmit` 为 `NULL`、`OnFlowChanging` 为空壳（原 `UPDATE` 错留在废弃节点 `workflow_3`）。采用双保险补齐：`OnSubmit` 即时从 `Sheet1` 提取 11 个字段 `UPDATE`（含 `main_content` JSON 序列化）+ `OnFlowChanging` 逐项比对兜底防漏（`isReject=true` 驳回不覆盖）。
