---
title: 压铸智能体平台（agent_engine + biz_agent_workspace）架构解析与超时诊断
category: 01-company
tags: [ai-agent, agent-engine, biz-agent-workspace, agno, gitlab-140, diagnostics]
summary: 总结公司内网 192.168.0.140 GitLab 只读拉取机制、agent_engine (0.8.41) + biz_agent_workspace 的单主循环+三层解耦生产架构与短板，以及 146 PG 会话 616 秒超时的实战拆解方法。
updated: 2026-12-25
sources: [5f2fb33d-c502-4dda-8b32-3e699ebf994e, 0fdb0096-37fb-4251-a4bb-6454343adff0]
---

## 1. `192.168.0.140` GitLab 概况与只读拉取机制

- `192.168.0.140`（`zngc140`，62G 内存 / 1TB 盘）部署 `gitlab`（80/443/8022）、`jenkins` (8081)、`nexus` (9998)、`nacos` (8848)、`elasticsearch` (9200)、`portainer` (9010)。
- **安全只读拉取（全局技能 `gitlab-140-pull`）**：从 `D:\yw\server-pos\servers.md` 在内存解析凭据，通过 `git -c credential.helper= -c "http.extraHeader=Authorization: Basic ..."` 执行 `pull/fetch/clone`，不改 `.git/config`、不写临时文件、严禁 `commit`/`push`。

## 2. `agent_engine` (0.8.41) + `biz_agent_workspace` 核心架构与短板

- **引擎与业务彻底解耦**：`agent_engine`（`agno==3.1.11` + FastAPI + PG/pgvector + Redis + MCP，发包内网 Nexus）负责 YAML 装配、会话隔离、护栏与编排；`biz_agent_workspace` 仅含 `agents.yaml`、`tools/` 与 `skills/`，通过 `create_app` 启动（端口 `20002`）。
- **范式演进**：从多角色 Team 升级为 **单主循环 Agent + 内置 Subagent（`explorer` 只读 + `general` 通用）+ `TodoToolkit` + 三层解耦**：
  - Layer 1：极简原子 Tool（~7 个）；
  - Layer 2：确定性 Python SDK（如 `tools/cad/sdk.py`、11 个 `business_metrics` 脚本）以 Code-as-Action 组合；
  - Layer 3：按需渐进披露 `skills/`（`business_metrics` / `cad_engineering` / `plc_diagnosis` / `starrocks_query` / `visualization`）。
- **生产级运行时护栏**：KV-Cache 前缀保稳、多模态图片高低水位批退（`20→6`）+ 坏图拦截、双阈值 In-Run Compaction（150k 软上限）、三级防死磕熔断器、浏览器环境/执行分离、`CodingTools` 路径互斥锁、`PythonTools` 凭据环境变量清洗、SSE 读超时拆分与 Redis 事件流断流续传。
- **5 大短板**：① `agno_patches.py`（Patch 1~9）深度 Monkey-Patch 强锁 `agno==3.1.11`；② `PythonTools` 缺 OS 级沙箱；③ `agents.yaml`（1049 行）缺模板复用；④ 缺业务黄金题自动化 Eval；⑤ 周边文档滞后。

## 3. 146 智能体会话超时诊断实战（`192.168.0.146:5432 / lcp_agent_stage`）

- **排查方式**：直查 `public.agno_sessions` 与 `public.agno_runs` 导出 `run_data` JSON，按消息时间戳拆解 LLM 调用 vs 工具耗时。
- **案例（会话 `01a29cb1`，耗时 616s 报 `Request timed out.`）**：
  - 前 25 轮（92 条消息）共 254s（LLM 245s + 工具 9s）；**第 26 轮**携带 `47.5k` tokens 让 `glm-5.4-think-max` 输出整页自包含 HTML，挂起 **362s（撞 360s 单轮读超时）**。
  - **优化要点**：补齐 Prompt 产线编码、修复内置 `grep` 对中文/`|` 正则失效、限制测试库停更数据时的盲目扩窗轮次、拆分大 HTML 输出避免单轮撞 360s 超时。
