---
title: YIMs+ 后台定时任务调用 Agno 智能体 4 个底层 Bug 与闲时错峰调度体系
category: 01-company
tags: [yims, agno, graalvm, restapi, ai-report, scheduler, cancelled]
summary: 定位 YIMs+ 后台定时任务调 Agno 的 4 个非鉴权底层 Bug（OkHttp multipart 正则不匹配、RestManager 顶层数组返 null、GraalVM LinkedHashMap 调 JSON.stringify 得 "{}"、/c-session-detail-new 对非流式后台任务 15s 误判僵尸 CANCELLED），确立纯只读 /agno/c-sessions/{sid} 轮询与全厂 8 类 AI 报告闲时错峰调度体系。
updated: 2026-12-29
sources: [b379e41e-fc60-41e6-a28a-35f7086c9280, d6ad9c28-49f5-40c9-81bf-9e5ac2dce9b1]
---

## 1. Agno 接口与 4 个非鉴权底层 Bug（反编译 jar + agent_engine 源码实锤）

- 接口文档：`http://192.168.0.146:20006/docs`，后端地址读 `yims_config_global_param.code = 'yims_mom_agent_origin'`（生产 `http://mom.yimsplus.com`）。
- **代码执行器（`code-executor`）异步调用架构**：`lcp_cloud`（`CodeExecutorController → CodeExeManagerImpl → CodeExeFeign`）调用独立微服务 `code-exe-server`（`/code-exe-api/execute`）在 GraalVM JS 沙箱内运行业务脚本，其 `RestManager` 底层采用 **OkHttp 同步阻塞 `.execute()`**（且沙箱内无 `fetch`/`FormData`/`setTimeout`）。因此**不改 Java 底层源码**，在脚本侧通过「`POST background=true, stream=false`（`<1s` 拿受理回执并记 `ai_status='RUNNING'`）+ 独立 5 分钟 MQ `mode='poll'` 轮询 + 前端弹窗按需单条轮询」实现完全异步解耦。
- **Bug 1 — 后端 POST 用 `'multipart'` 导致 `session_id` 被覆盖**：OkHttp 发 `multipart/form-data` 会在 `Content-Disposition` 后多加 `Content-Length` 行，致 `agent_engine/context/session_middleware.py` 正则匹配失败，生成随机 12 位 `session_id` 覆盖传入 UUID。**解决**：后端 POST 统一改 **`'form'`（`application/x-www-form-urlencoded`）**。
- **Bug 2 — 后端 GET 调 `/agno/agents/.../runs?session_id=xxx` 返回 `response: null`**：`RestManager.executeRequest()` 硬编码 `JsonUtils.parse(body, Map.class)`，顶层 JSON 数组 `[...]` 反序列化异常被吞并 `return null`。
- **Bug 3 — GraalVM 中 `JSON.stringify(res.response)` 恒返回 `"{}"`**：`new RestHelper().request()` 返回原生 Java `LinkedHashMap`，必须用 `.get('key')` / 索引 helper（`jGet/jLen/jAt/jStr`）直读字段。
- **Bug 4 — 后端轮询 `/agno/c-session-detail-new` 触发 51 秒误杀 `status=CANCELLED`（2026-12-29 实锤，替代旧两步方案）**：
  - **根因**：`agent_engine/service/session_runs.py` 的 `/c-session-detail-new` 会调用 `reconcile_active_run_status` → `is_active_run_alive`；超过 **15 秒**宽限且不在 `EventStream` 缓冲中的 `RUNNING` 任务会被误判“僵尸 run”直接返回 `CANCELLED`。而 `EventStream` 只登记 `stream=true` 流式请求，不登记定时任务发出的 `stream=false, background=true` 任务，导致所有耗时 `>51s`（首次轮询时刻）的正常任务全被误杀为 `FAILED`，即使几秒后 Agno 实际已正常 `COMPLETED`。
  - **终极解法（仅改业务调用侧，零改 `agent_engine`）**：
    1. 8 个报告任务的后端轮询统一改走纯只读顶层对象端点 **`GET /agno/c-sessions/{session_id}`**（底层 `load_session_runs_list` 不调用僵尸收敛，单次请求直接拿回 `data.runs` 中最新顶层 run 的 `status` + 完整 `content`；仅 `COMPLETED` 且正文空时回退 `/agno/sessions/{sid}/runs/{runId}`）。
    2. `poll` 逻辑对 `status = CANCELLED` 增加 **10 分钟宽限期**（距 `ai_trigger_time < 10 分钟` 继续视为 `stillRunning` 等下次轮询复核，防止外部打开会话页误触发收敛导致丢弃正文）。

## 2. 全厂 8 类 AI 报告闲时错峰调度与展示规范

- 纳管 8 张 AI 报告表（稼动率/CT/小时出来高/重点课题/仕损月度汇总/不良仕损清单/生产性总报告/月度直行率），各表均补 `ai_retry_count` 与 `ai_trigger_time`（发版不自动建新增物理列，需同步补物理 DDL 与数据源元数据；轮询 40 分钟超时按 `ai_trigger_time` 算，避免排队期间被误判超时）。
- **并发与窗口**：配置表 `yims_ai_report_schedule_config` + 审计表 `yims_ai_report_retry_log`；`yims_ai_report_global_max_concurrent = 3`、`monthly_straight_rate.max_concurrent = 3`（275 条直行率按每 5 分钟 3 条 = 36 条/h，可在 `22:00-07:30` 单夜窗口全量消化）；`aiReportIdleDispatcher` 每 5 分钟按优先级（`P10~P40`）以 `mode: 'retry_ai'`（复用 `report_data_json`、不覆人工区）错峰补跑。
- **列表状态展示（方案 A）**：每日刷新重置 `ai_status = 'PENDING'` 等待夜间重跑时，只要库中已有 `ai_analysis_md` 旧结论，列表/详情页统一展示为「已生成」而非「待生成」，避免白天误导用户以为报告异常。
- **平台注册与 147 上线同步坑**：
  - 公共函数在 `base_code` 必须 `type = 'function'`、`biz_code = 函数名`；`MasterTableCellValueMap` 必须返回 `{ id, label }`。
  - **146→147 漏同步表结构与业务配置**：若未将 `ai_retry_count`、`ai_trigger_time` 写入中间表 `base_data_source_table_column`，发版会漏掉物理列导致 147 报 `Unknown column 'ai_retry_count'`；需补齐 147 物理列（`45_ddl`）并对齐双库 16 条中间表记录（`46_dml`）。
  - 业务配置表不随发版同步：`147` 上 `yims_ai_report_schedule_config` 为 0 行且缺全局参数 `yims_ai_report_global_max_concurrent` 时，`aiReportIdleDispatcher` 每分钟刷错 `IndexOutOfBoundsException: Index 0 out of bounds for length 0`（需在 147 初始化 `48_dml` 补齐全局并发数与 8 条调度配置）。
  - **小时出来高生成后页面空白根因**：`yims_production_line_headcount.headcount_json` 为 `{}`（未在「生产线人数管理」填写各产线月度人数，分母缺失导致目标/实际全空）。
