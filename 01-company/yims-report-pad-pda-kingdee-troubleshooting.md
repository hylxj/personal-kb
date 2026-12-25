---
title: 一体机报工与 PDA 联动金蝶 ERP 排障手册（重码、删单吞错、重复下推、大箱票差异）
category: 01-company
tags: [report, pad-report, pda, kingdee-erp, box-ticket, yims-plus, troubleshooting]
summary: 汇总一体机 D:\工作项目\report、yims_pda 与金蝶 ERP（192.168.0.158:10005 / 8182）联动的四大高频线上问题：二检重码拦截、删单吞错与反审核死循环、PDA 委外收料超时重复下推、有工序汇报无生产入库大箱票差异。
updated: 2026-12-25
sources: [4923d4b2-8a91-444c-b704-93fb4c07f6ed, bc864281-b6ef-45a8-9b7a-e0d6bdeba374, 14f7f30e-3dd4-4322-9d02-2e5f95cb1ded, b379e41e-fc60-41e6-a28a-35f7086c9280]
---

## 1. 一体机扫码重码防呆机制（`PadReportServiceImpl.scanSubmit`）

- 源码：`D:\工作项目\report\src\main\java\com\yamada\report\service\pad\impl\PadReportServiceImpl.java`（L1149-1259）。
- 防重查两张表：先查已报工表 `erp_order_report_pro_group`，再查未报工临时表 `yims_product_disposal_record_for_check`（按逗号拆段 `FIND_IN_SET`）；同件二次扫码放行复用，**另一件产品共用任一子件二维码**直接判为他品重码拦截、写 NG 完工并写 `yims_pad_report_scan_alarm (DUPLICATE)`。
- 一检（`report=0`）不进临时表；二检（`report=1`）一扫 OK 即占坑防混箱。

## 2. 报工单据删不掉 & 吞错排查（147 + `158:8182` `report-mom`）

- **双层叠加**：① `delReportBack`（`2077676138417680385`）调删除接口失败被 `try/catch` 吞错；② 平板 `APP报工记录` `OnClicked` 接着调已废弃的 `ctx.releaseSeqNo`（`192.168.0.160:8080` 恒 500）误弹 `Java-未知异常`。
- **金蝶 3 类真实报错**：① **负库存 + 反审核死循环**（第 1 次 `unAudit` 成功但 `delete` 报负库存回滚留「重新审核」态，后续无条件反审核死循环）；② 工序计划累计合格数 < 累计转出数；③ 索引超数组界限 / 超时。
- **纯平台 JS 修复（146/147 已上线）**：`delReportBack` 校验 `code` 并内嵌 `formatErrMsg` 解析金蝶嵌套 JSON；平板 `OnClicked` 弹窗展示原因并注释废弃 `releaseSeqNo`；Web `DeleteRecord` 失败抛 `DataError`。

## 3. PDA 委外收料单重复下推入库报错（`yims_pda` + `158:10005`）

- **根因**：后端同步 `push → submit → audit` 耗时 40+ 秒，PDA `request.js` 写死 `timeout: 10000` → 10s 前端超时但后台金蝶已生成 `CGRK` 并关闭收料单 → 现场重扫触发金蝶 7 条固定模板报错。
- **交互坑**：PDA「库存调拨」页扫 `YD-PUR_ReceiveBill` 走 `scanType='3'` 生成的是 `CGRK`（非直接调拨单 `ZJDB`）；移仓需扫 `PG-00###...`。本地 `D:\工作项目\yims_pda` 源码落后于 `report\front\public\pda\assets\`，重打包前须先对齐。
- **治本**：下推前预查 `PUR_ReceiveBill` 状态并带出已有 `CGRK` 单号；`submitAndAudit` 改异步 + PDA 超时改 `60000ms`。

## 4. 金蝶报大箱码票失败/差异（「有工序汇报无生产入库」）

- **职责边界**：YIMS 仅推送并审核金蝶工序汇报（`SFC_OperationReport`），**从不直接建生产入库单（`PRD_INSTOCK`）**——入库单由金蝶审核时自动下推，YIMS 补偿任务不回查下游 `PRD_INSTOCK`。
- **故障特征**：`erp_order_report` 出现 `erp_id/qr_id` 突然 **`+10000` 跳号**（金蝶/SQL Server 重启）且审核阻塞十几分钟，极易导致工序汇报已审 `C` 但未自动下推入库单，金蝶即时库存少一箱。
- **处理**：**不改 147 数据库**，直接在金蝶打开 `GXHB*` 工序汇报单点「下查」：有未审入库单则审核，无则手工下推并审核即可恢复大箱票。
- **初物标识未打印排查**：同查 `erp_order_report.is_initial = 1` 与大箱码模板（如 `id=3489864`）是否含 `${initalPrintStr}`。
