---
title: Cursor 到 Antigravity 技能/规则迁移、跨机同步与日常使用备忘
category: 03-personal
tags: [antigravity, cursor, skills, sync, privacy, proxy, workflow, models]
summary: 记录 Cursor 本地与云端技能/规则迁移至 Antigravity 的标准路径、GitHub 私有库跨机同步方案、Google 家庭组隐私隔离结论、Antigravity 模型选型速查及常用 UI/额度/代理排查备忘。
updated: 2026-12-31
sources: [85c4b28a-cc2d-4678-86b0-42b1825a8b46, ea2dbac9-72ed-4716-b653-eef238392bfc, bd0e8abd-8c1b-4e2e-b6a5-2eab8f888dc5, 8fcf5b16-7d0d-4995-86e4-8b1e1096cd84]
---

## 1. Cursor → Antigravity 迁移路径与规范转换

- **项目级技能**：`.cursor/skills/` 与 Antigravity 完全兼容，直接复制至 `.agents/skills/`。
- **Cursor 云端/市场技能本地缓存路径**：
  `C:\Users\huangyu\AppData\Local\Cursor\AgentStores\cursor_agent_stores\u450337237\files\skills`
- **规则转换**：`.cursor/rules/*.mdc` 迁移至 `.agents/rules/*.md`，将 `alwaysApply: true` 改为 Antigravity 原生 frontmatter `trigger: always_on`。
- **生效作用域**：
  - 仅当前项目：`.agents/rules/*.md`、`.agents/skills/*/SKILL.md`
  - 全局跨项目：`~/.gemini/config/rules/*.md`、`~/.gemini/config/skills/*/SKILL.md`

## 2. 跨电脑同步与隐私边界

- **会话存储**：本地 Agent 会话存在 `C:\Users\huangyu\.gemini\antigravity\`，**不会**随 Google 账号自动跨机同步。
- **Google 家庭组隐私与 Ultra API 额度边界**：成员间的对话、Skills、Google Drive 完全隔离；但 Google AI Pro/Ultra 赠送的每月 `$10 / $40 / $100` Gemini API Credits **仅限家庭组管理员主号**在 `aistudio.google.com` 领取，**家庭组共享子号无法领取**。子号可独立绑外币卡开通 AI Studio 按量付费（账单与隐私与家庭组完全隔离），或用独立新 Gmail 领 GCP `$300`（90 天）通过 **Vertex AI**（创建服务账号 + `Vertex AI User` 角色 + JSON 密钥，且保持免费试用状态不点 `Upgrade` 则额度耗尽自动暂停 **0 扣费风险**）调用同源 Gemini Live / Veo 3.1 API。
- **技能跨机同步仓库**：`https://github.com/hylxj/skill`（本地 `d:\工作项目\skill`），日常推送 `cd d:\工作项目\skill; .\sync.ps1 -Push`。

## 3. 客户端操作、额度与本机代理备忘

- **对话列表按文件夹分组**：左侧点筛选图标 → `Group by` 改为 **`Repo`** 或 **`Project`**（勿选 `Status`）。
- **额度查看**：Antigravity 输入 `/quota` 或 `/usage`（Flash 模型消耗远低于 Pro）。
- **本机代理环境**：FlClash（配置目录 `C:\Users\huangyu\AppData\Roaming\com.follow\clash`，监听 `127.0.0.1:7890`，规则分流）；若终端内网请求异常，检查 IDE 进程继承的 `NO_PROXY` 是否出现异常拼接。
- **开 FlClash 代理后无法访问公司内网域名（`mom.yimsplus.com` / `dev.yimsplus.com:8100`）**：
  - 系统代理模式：FlClash → 系统代理「选项」/ 工具→网络 → **绕过域（Bypass Domain）** 添加 `*.yimsplus.com`（及 `lotcom.yna.us` 等内网域名），关闭再重开系统代理即可生效；
  - 虚拟网卡（TUN）模式：配置 → 覆写规则添加 `DOMAIN-SUFFIX,yimsplus.com,DIRECT`。
- **内置浏览器本地文件上传硬性确认与桌面隔离**：Antigravity 浏览器模块与用户桌面的外部 Chrome 登录态完全隔离，且向外部网页上传本地文件属于防数据泄露硬护栏，**即使开 Turbo 模式也必须人工逐次点 `Yes, allow this time` 无法永久授权**（亦不会接管物理鼠标去盲点微信等第三方桌面窗）；生图/改图可直接对话调内置 Nano Banana，批量图生视频改走后端直调 Gemini / Vertex AI / MiniMax API 彻底绕开手动点击。
- **本地 `.md` / 个人知识库免费阅读编辑器**：全库检索浏览首选 **Obsidian**（直接将 `D:\personal-kb` 作为本地仓库打开）；双击单个 `.md` 所见即所得编辑选 **MarkText**（`winget install MarkText.MarkText`，Typora 免费开源平替，Windows 右键「打开方式 → 始终」绑定）。

## 4. Antigravity 模型选型速查

| 模型 | 定位 | 适用场景 |
| :--- | :--- | :--- |
| **Gemini 4 Carbon** | 重型深度推理旗舰 | 超难跨仓库架构重构、深度疑难排查、严密逻辑推理（最深但较慢） |
| **Gemini 4 Neon** | 全能工程旗舰 | 仓库级代码、复杂 Agent、百万上下文、前端 UI 设计（实力与速度最佳平衡） |
| **Gemini 4 Hydrogen** | 极速日常主力 | 日常问答、常规代码/小 Bug、快速迭代（最快最省额度） |
| **Orchestrator (Neon High)** | 编排协作模式 | 多步复杂大任务：强模型规划把关 + 轻模型执行，兼顾质量与速度 |
| **Claude Opus 5.5** | Anthropic 旗舰 | 严谨代码重构、长链路自主编程、高密度文档分析 |
| **Claude Sonnet 5.5** | Anthropic 日常主力 | 日常开发、修 Bug、结构化文档 |
