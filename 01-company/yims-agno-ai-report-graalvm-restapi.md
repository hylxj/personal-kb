---
title: YIMs+ 后台定时任务调用 Agno 智能体 3 个底层 Bug 与闲时错峰调度体系
category: 01-company
tags: [yims, agno, graalvm, restapi, ai-report, scheduler]
summary: 定位 YIMs+ 后台定时任务调 Agno 全部失败的 3 个非鉴权底层 Bug（OkHttp multipart 正则不匹配、RestManager 顶层数组反序列化返回 null、GraalVM LinkedHashMap 调 JSON.stringify 得 "{}"），并建立全厂 8 类 AI 报告闲时错峰调度中心。
updated: 2026-12-25
sources: [b379e41e-fc60-41e6-a28a-35f7086c9280]
---

## 1. Agno 接口与 3 个非鉴权底层 Bug（反编译 jar 实锤）

- 接口文档：`http://192.168.0.146:20006/docs`，后端地址读 `yims_config_global_param.code = 'yims_mom_agent_origin'`。
- **Bug 1 — 后端 POST 用 `'multipart'` 导致 `session_id` 被覆盖**：OkHttp 发 `multipart/form-data` 会在 `Content-Disposition` 后多加 `Content-Length` 行，致 `agent_engine/context/session_middleware.py` 正则匹配失败，生成随机 12 位 `session_id` 覆盖传入 UUID。**解决**：后端 POST 统一改 **`'form'`（`application/x-www-form-urlencoded`）**。
- **Bug 2 — 后端 GET 调 `/agno/agents/.../runs?session_id=xxx` 返回 `response: null`**：`RestManager.executeRequest()` 硬编码 `JsonUtils.parse(body, Map.class)`，顶层 JSON 数组 `[...]` 反序列化异常被吞并 `return null`。**解决**：改调返回顶层对象 `{...}` 的两步端点：`GET /agno/c-session-detail-new?session_id={sid}` → `GET /agno/sessions/{sid}/runs/{runId}`。
- **Bug 3 — GraalVM 中 `JSON.stringify(res.response)` 恒返回 `"{}"`**：`new RestHelper().request()` 返回原生 Java `LinkedHashMap`，必须用 `.get('key')` / 索引 helper（`jGet/jLen/jAt/jStr`）直读字段。

## 2. 全厂 8 类 AI 报告闲时错峰调度与防假超时体系

- 纳管 8 张 AI 报告表，各表补 `ai_retry_count` 与 `ai_trigger_time`（轮询 40 分钟超时必须按 `ai_trigger_time` 算，避免队列等待期间被误杀）。
- 配置表 `yims_ai_report_schedule_config` + 审计表 `yims_ai_report_retry_log` + `yims_ai_report_global_max_concurrent = 2`；`aiReportIdleDispatcher` 每 5 分钟在 `22:00-07:30` 按优先级（`P10~P40`）以 `mode: 'retry_ai'`（复用 `report_data_json`、不覆人工区）错峰补跑。
- **平台注册坑**：公共函数在 `base_code` 必须 `type = 'function'`、`biz_code = 函数名`；`MasterTableCellValueMap` 必须返回 `{ id, label }`。
