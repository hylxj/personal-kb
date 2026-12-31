---
title: 发电机外贸客户订单与全套单证系统（GenTrade Pro）架构、实战功能与合同风控
category: 02-foreign-trade
tags: [foreign-trade, generator, trade-docs, email-automation, imap-sync, sqlite, nodejs, deployment]
summary: 总结成都鼎钢卓越科技发电机外贸系统 GenTrade Pro 的架构、P0-P2 全量单证功能、合同风控，以及西非拓客自动打标、定时智能发信、IMAP 回信/退信同步与数据分析闭环。
updated: 2026-12-31
sources: [14c1e9b0-3306-40a2-8f9d-fd27ffcc071e, 4981a57c-6e9c-4a55-a142-31cda6a6d6c7]
---

## 1. 项目与部署拓扑

- **公司主体**：成都鼎钢卓越科技有限公司 / `CHENGDU DINGGANG ZHUOYUE TECHNOLOGY CO., LTD.`
- **GitHub 仓库**：`https://github.com/hylxj/generator-trade-web`（分支 `main`）
- **本地路径**：`D:\Projects\generator-trade-web`（本地调试端口 `127.0.0.1:8602`）
- **线上部署（`8.156.40.186`，4 核 8G）**：
  - 部署目录：`/opt/generator-trade-web`
  - SQLite 数据：`/opt/generator-trade-web/data/trade.db`（WAL 模式）；订单附件：`/opt/generator-trade-web/data/uploads/`
  - systemd 服务：`generator-trade.service`（监听 `127.0.0.1:8602`，`MemoryMax=512M`，**实测完整版常驻内存仅 ~68 MB**）
  - Nginx 反代：`/etc/nginx/conf.d/generator-trade.conf`，对外端口 `8770`（需阿里云安全组放行 TCP `8770`）

## 2. 开源项目横向对比与自研选型结论

| 项目 | 技术栈 | 结论 |
| :--- | :--- | :--- |
| `joyzqj/tradedocs`（单证通） | 纯静态 HTML/JS + `localStorage` | 单证字段与 12 套出口单据思路最贴近，但无后端数据库，无法管客户/订单 |
| `piratuks/invoice-builder` | Electron + React + TS + SQLite | 桌面底座好（MIT），但缺中国外贸单证/装箱/报关字段，拆改成本高于自建 |
| `zhangjiabao271-web/foreign-trade` | FastAPI + Next.js + PG + MinIO + Celery | 常驻 1.5–2.5 GB，不适合与视频生成同机混布 |
| `zhul-cloud/zhul-trade-erp` | Spring Boot + MySQL + React | 常驻 2.5–4.0 GB，4C8G 同机混布极易 OOM |

## 3. 4C8G 服务器与视频生成系统（`/opt/promo`）混布的 4 条架构原则

1. **超轻量技术栈**：React + TypeScript + **Node v22 原生 `node:sqlite`**（零编译依赖、无独立数据库常驻内存），直接 `systemd + Nginx` 部署（无需 Docker）。
2. **PDF 导出方案演进（已升级服务端无头 Chrome 矢量直出）**：早期用前端 `CSS @media print` 防抢内存；现已新增 `server/pdf_export.ts`（`POST /api/pdf/render`），在 `8.156.40.186` 挂载中/英/阿/越字体并按需调用本机 Google Chrome 无头渲染，点击「导出高清 PDF」直接下载 `.pdf`（无需弹出打印窗），纯矢量文字可复制（约 `150–300 KB`、耗时 `~0.9s`）、零页眉页脚、自动内联 Logo/公章/产品图并兼容 7 套单证与阿拉伯语 RTL。
3. **服务资源硬限额**：systemd 配置 `MemoryMax=512M`。
4. **开启 4G Swap 兜底防 OOM**：创建 `/swapfile`（4G）写入 `/etc/fstab`，并配置 `vm.swappiness=10`（持久化至 `/etc/sysctl.d/99-swappiness.conf`）。

## 4. 已实现的 P0–P2 核心业务能力

- **P0（安全与基础展示）**：`scrypt` 加盐哈希 + HMAC Token 全站登录鉴权；公司 Logo 与透明底电子公章/签名图上传及显隐开关；产品实拍图前端压缩上传与单证缩略图；SQLite `.db` 与 `.json` 一键备份。
- **单证工作台**：一次录入 7 套单证实时联动（QT / PI / SC / CI / PL / 出口报关单 / 代理报关委托书）、9 款配色主题、11 种输出语言统一联动、自动英文金额大写。
- **发电机正式机型库（122 款）**：6 大系列（康明斯 30、玉柴 21、帕金斯 28、上柴 8、济柴 11、柴油水泵机组 24），支持长/宽/高（mm）独立录入、CBM 自动联动计算、功率段 HS 编码及系列筛选。
- **P1（外贸实战提效）**：工厂含税底价 + 出口退税（默认 13%）+ 杂费内部毛利测算（`ExchangeRate-API` 主源 + `Frankfurter` 备源实时汇率，15 分钟缓存）；多笔收款流水与水单自动汇总；订单附件归档（≤15MB/个）；一键生成英文报价/催款邮件与 WhatsApp 话术；一键导出 `.xls`。
- **P2（进阶与协作）**：重货「体积 + 限重」双重装柜校核（20GP 限重 21.8t / 40GP·40HQ 限重 26.5t，超重红灯预警）；粘贴询盘文本智能解析自动匹配机型填单；多用户角色权限隔离（`admin` vs `sales`）。

## 5. 发电机出口正式合同（SC）法务风控要点

内置 **6 套合同模板**（完整 18 条英文版/中文版 + 3 大自动填充附件、精简 9 条 T/T、即期 L/C、中英双语、精简商务版），关键风控条款：
1. **质保三限定（必加防坑）**：首次调试起 12 个月 / 提单日起 18 个月 / **累计运行 1,000 小时**（三者先到为准），防止非洲/矿山客户 24h 主用连轴转；写清易损件、过载、劣质燃油、违规接线等 9 项免责，且质保仅含零件合理成本（不含目的国关税、人工、吊装与停机损失）。
2. **防收款诈骗**：未经公章书面授权，向个人或第三方账户打款不算履约。
3. **交期双起算**：从收到预付款 **且** 买方书面确认技术参数/铭牌/包装次日起算。
4. **出厂验货与所有权**：明确 ISO 8528 `0%~110%` 满载测试与 SGS/BV 验货；禁止擅自扣款抵销，风险按 Incoterms 转移但所有权收齐尾款后转移。
5. **签约谈判策略**：大单（≥5 万美金）用 18 条+3 附件正式版（初稿不主动写卖方逾期罚款）；纯英文新客户发英文版；小试单用精简版加快成交。

## 6. 跨境开发信全自动闭环：找客清洗打标 → 定时智能发信 → IMAP 回信同步与分析

- **网络连通与双中转架构**：国内阿里云 `8.156.40.186` 无法直连 `smtp.gmail.com` / `imap.gmail.com`，统一经海外独立站 `8.220.89.60`（`dinggang_site/server.py`，`X-Site-Secret` 鉴权 + 严格域名白名单）提供：
  1. **`POST /api/internal/smtp-relay`**：用同一套 Gmail 账号 + **16 位应用专用密码**（无需易过期的 OAuth）走 `smtp.gmail.com:465` 直发，支持最大 `10MB` 附件；
  2. **`POST /api/internal/imap-sync`**：复用同一套 16 位密码走只读 `BODY.PEEK[]`（不改写邮箱未读状态）连 `imap.gmail.com:993`，每 15 分钟自动拉取收件箱，匹配客户回信（关联 `In-Reply-To`/`References`/发件人邮箱，自动标记 `replied` 并停发后续跟进）、自动识别退信（`Mail Delivery Subsystem`，打标 `邮箱退信` 并排除群发），同时过滤 `noreply`/Meta 广告收据等系统通知，仅沉淀真实客户回信与询盘至 `email_replies`。
- **多维智能打标与主邮箱清洗（`server/lead_finder.ts`）**：
  - 覆盖西非 6 国（`GH` 加纳、`NG` 尼日利亚、`CI` 科特迪瓦、`TG` 多哥、`BJ` 贝宁、`CM` 喀麦隆）及东/南非、东南亚、中东等预设，含 `utc_offset` 与 `lang`（`en`/`fr`/`es`）；
  - `pickPrimaryEmail` 优先匹配与官网同域名的业务邮箱，屏蔽 `wa.link`/`freshdesk.com` 并降权 `25bonjour@...` 类数字粘连邮箱；
  - `classifyAndTagLead` 自动贴上角色（`独立经销商`/`机电工程商`/`设备租赁商`/`维保配件商`/`品牌官方代理/原厂`/`同行/出口厂家`/`非核心行业`/`社媒噪点`）、品牌倾向、语种区、通道质量与优先级（`S-高优目标`/`A-常规开发`/`B-仅WA`/`X-暂不群发`），默认自动排除原厂分支（Cummins/Mantrac/AKSA/Jubaili/Mikano/CFAO）与中国/土耳其同行出口厂家（`.cn` 等）。
- **定时智能发信与数据分析（`server/email_automation.ts` + `EmailAutomationHub.tsx` + `LeadFinder.tsx`）**：
  - **界面双 Tab 拆分**：默认首屏「已查客户池」（顶部 6 张漏斗卡可点击快筛）与「挖掘新客户」（Serper 搜客 + 手动解析官网）分离，避免挤在一屏；
  - **防封预热调度器**（`email_scheduler_config`，上线默认关闭防误发）：第 1 周 15 封/天 → 第 2 周 25 封/天 → 稳态 30 封/天；仅周一至周五目标国当地上午 `08:30–11:30` 发送（`UTC+1` NG/BJ/CM 对应北京时间 `15:30–18:30`，`UTC+0` GH/CI/TG 对应 `16:30–19:30`），每封随机间隔 3–8 分钟；
  - **3 级精准语种识别（防喀麦隆等双语国误判）**：① 人工 `英语区`/`法语区` 标签最高优；② 公司名/官网文案/邮箱特征识别（含 `groupe électrogène`/`SARL`/`vente`/`location`/`bonjour@`/`.ci` 判法语，官网纯英文如喀麦隆 `Nagu Generator-Diesel` 自动切英文）；③ 国家主语种兜底（GH/NG 英文，CI/TG/BJ/CM/SN 法语）；支持 5 天未回自动发 1 次对应语种轻跟进（收到回信/退信即止）；
  - **多维分析看板**：漏斗总览 + 按国家 / 角色标签 / 优先级 / 模板 / 近 14 天趋势拆解发信量、退信率与回复率。
- **开发信核心业务话术与风控定稿（英/法模板通用准则）**：
  - **绝不笼统写死“全系 100% 纯铜”**：既防止价格战走量批发商觉得太贵不回信，又避免后续报价半铜/铝线经济款引发违约纠纷；同时也**不直白写“卖铝线/半铜”**拉低专业感。采用 **「按市场预算分级透明选配」**：`Brushless alternators matched to your market tier — from 100% pure copper options (Wuxi Faraday / Stamford / Leroy-Somer) to budget-friendly commercial builds, always clearly specified on every quote`；
  - **谨慎承诺细节**：负载测试写 `Pre-shipment running inspection and load-bank test video (up to 110% load)`（为小机常规试机留余地）；未核实具体组装厂控制器配置前不写死 `SmartGen / DeepSea`，改用通用数字自启动控制面板；
  - **防退信高回复钩子**：强调“不替代现有供应商、仅作备用比价渠道”（`keep us as a backup source`），结尾问最易回复的 `2 or 3 kVA ratings that move fastest for you`；纯文本商务风、零垃圾词、仅底部 1 条官网链接。
- **外贸钓鱼大单询盘识破 5 铁证（实战案例 `fluorconstructions.com` 16 台 100kVA 假大单）**：
  1. **高仿山寨域名**：正牌福陆官网为 `fluor.com` / `fluorconstructors.com`，钓鱼发件域偷改一字母为 `fluorconstructions.com`；
  2. **照搬化工模板露馅**：要求发电机厂提供化工/医药品才有的 `Certificate of Analysis (COA)`（成分分析报告）；
  3. **首封直接索要盖公章签字 PI**：跳过配置与付款谈判要 `stamped and signed PI`（常见套路：后续伪造中标通知骗 `$800–$3,500` 备案费/保函费，或 P 图篡改公章 PI 冒名行骗）；
  4. **职位违和**：跨国 EPC 均走采购部/供应商门户，而非 `Head of Commercial Finance` 用裸邮箱直询；
  5. **联系方式错漏**：美国地址与电话州区号不匹配，传真号仅 9 位（如 `330-368-422` 少 1 位）。
- **常见排查**：报错 `535` 99% 为误填 Gmail 登录密码而非 16 位应用专用密码（`myaccount.google.com/apppasswords`）；搜不到入口需先开两步验证并重登 Google 账号。操作手册见 `docs/外贸邮件直发配置操作说明书.md`。