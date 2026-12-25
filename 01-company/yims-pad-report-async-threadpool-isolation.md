---
title: 一体机误报「上序跳工程 NG」根因（共用异步池拥堵）与三线程池舱壁隔离改造
category: 01-company
tags: [yims, pad-report, java, thread-pool, bulkhead, kingdee]
summary: 定位 T260 一检扫完变绿但二检连续 6~7 分钟报「上序跳工程 NG」的跨产线队列阻塞根因，通过 yims_record_finish 同步写入 + 扫码/打印/ERP 三线程池隔离根治。
updated: 2026-12-25
sources: [b379e41e-fc60-41e6-a28a-35f7086c9280]
---

## 1. 根因链路（`D:\工作项目\report`）

- 一检扫码先同步写处置表 `yims_product_disposal_record` 即变绿，再把「写 `yims_record_finish` + 推 SCADA」扔进全厂共用 8 线程异步池 `padReportTaskExecutor`（`core=8, queue=1000`，队列不满 1000 永不扩容）。
- 二检校验上序只查 `yims_record_finish`。早高峰其它产线报工串行发 6 次外部 HTTP（打小箱票 + 金蝶审核，常态 65~126s）瞬间占满 8 线程，致一检 `yims_record_finish` 排队延迟 6~7 分钟。

## 2. 三线程池舱壁隔离改造

1. **本地写库同步化**：`PadReportScanFinishRecordServiceImpl` 写本地 MySQL `yims_record_finish`（3~10ms）改同步执行（异常兜底不阻断扫码），仅外部 SCADA HTTP 推送留异步（`afterCommit` 触发）。
2. **三线程池隔离**（`PadReportAsyncConfiguration`）：
   - `padReportTaskExecutor`（`@Primary`，轻快扫码池）：仅跑 SCADA 推送、扫码报警、CT、MQ；
   - `padReportErpTaskExecutor`（`core=16, max=32, queue=200`）：专跑金蝶 ERP 同步与调拨；
   - `padReportPrintTaskExecutor`（`core=8, max=16, queue=200`）：专跑自动出小箱票。
3. **排队告警**：三池统一加 `TaskDecorator`，排队 `>3000ms` 自动打 `WARN` 日志。
