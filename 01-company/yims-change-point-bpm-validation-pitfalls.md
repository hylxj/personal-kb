---
title: YIMs+ 报修联动变化点「外部流转」跳过节点校验与字段被覆盖排查（repairChangePushState）
category: 01-company
tags: [yims-plus, change-point, equipment-repair, bpm, validation, repairChangePushState]
summary: 定位 YIMs+ 变化点流转到「检技确认（节点5）」时因缺必填项（如「修了/换了什么?」）卡死且无法补填的根因，还原历史归档表追踪覆盖真相，并确立外部流转前置校验与自动兜底修复方案。
updated: 2026-12-30
sources: [d6ad9c28-49f5-40c9-81bf-9e5ac2dce9b1]
---

## 1. 故障现象与归档表取证法

- **现象**：变化点单据流转至节点 `5（检技确认）` 点击「通过」时，报错 `【基本补充信息】第3行【修了/换了什么?】为必填项`，但检技节点权限无法修改/补填该字段，单据卡死。
- **正常联动逻辑**：报修单维修完成提交（`2041679551381114881_workflow_2 :: OnSubmit`，`vid=2104847072765210625`）会调用 `ctx.funcs.updateChangePointDefined(data.id)`（`code_id=2064939848999956482`，`vid=2064939849092231170`），将 `yims_equipment_repair.fix_meth`（故障对策）回填至关联变化点 `yims_change_point_record_defined (type='1')` 的 `修了/换了什么?`。
- **历史覆盖取证技巧**：`yims_change_point_record_defined_delete` 表保存了每次提交「删旧插新」的历史快照。实查 `2127570401929802681` 发现：`12-29 12:58` 维修完成确实已成功回填 `fix_meth`，但 `12-30 08:34` 提交变化点时写回新快照 `修了/换了什么? = null`（典型原因为编辑页在维修完成前已打开未刷新直接提交覆盖，或人为误清空）。

## 2. 两大校验漏洞根因

1. **核心漏洞 — `repairChangePushState`（`vid=2097610178687987714`）「外部流转」跳过节点 4 校验**：
   - 当报修单已过节点 `7（现场确认）` 且变化点通过节点 `3（品担处置）` 时（或变化点先到节点 4、后报修单过节点 7），`repairChangePushState` 直接发送 `yims_topic_flow_state_change` 驱动 BPM **将变化点 `4 → 5` 外部流转推给检技**。
   - **该外部流转不会触发 `workflow_4 :: OnSubmit` 和 `saveProcessData(wb, '4')`**。而部分分类将 `修了/换了什么?`、`异常解除后相关尺寸确认记录` 等字段配置为 `audit_node = '4,5'`（不在 `start` 和 `3` 校验），导致空值单据一路无拦截直通节点 5 卡死。
2. **附带漏洞 — `saveProcessData`（`vid=2011337031287836675`）与 `updateChangePointDefined`**：
   - 手动审批节点 4 时，`validateTable` 仅校验 `audit_node` 含 `'4'` 的字段，若某字段仅配置为 `'5'` 必填仍会漏到检技；
   - `workflow_2 :: OnSubmit` 中 `updateChangePointDefined` 与 `generateRepairNotActiveRecordData` 共用同一 `try/catch`（前者报错会静默跳过回填），且 `third_type = ?` 精确匹配在转单后易漏匹配。

## 3. 根治改造与紧急修数方案

- **流转前置拦截（待拍板落地）**：
  1. **`repairChangePushState`**：在发送 `4 → 5` 外部流转前，先查库校验主表及 `baseInfoTable` / `responsibleInfoTable` 所有 `required = true` 且 `audit_node` 含 `'4'` 或 `'5'` 的字段；若仅缺 `修了/换了什么?` 且关联报修单 `fix_meth` 非空则自动回填后再放行，否则**阻止自动推至节点 5**，停留在节点 `4（待线长/Team长确认）` 并提示缺失项名称；
  2. **`saveProcessData` & `workflow_2`**：手动提交节点 `4` 时一并兜底校验 `audit_node` 含 `'5'` 的字段；`updateChangePointDefined` 拆出独立 `try/catch` 并改为 `third_type IN ('equipment_repair','tech_repair')`。
- **已卡在节点 5 的存量单据快速修复（如 `sql/70`）**：核实 `yims_change_point_record_defined` 对应 `id` 与 `record_id`，在 `START TRANSACTION; ... COMMIT;` 中保留其余 JSON 项不变，仅回填 `修了/换了什么?` 为关联报修单的 `fix_meth`，让检技直接点「通过」。
