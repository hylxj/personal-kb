---
title: 发电机外贸客户订单与全套单证系统（GenTrade Pro）架构、实战功能与合同风控
category: 02-foreign-trade
tags: [foreign-trade, generator, trade-docs, sales-contract, sqlite, nodejs, deployment]
summary: 总结成都鼎钢卓越科技发电机外贸系统 GenTrade Pro 的开源选型评估、4C8G 服务器低内存混布架构、P0-P2 全量业务功能及发电机出口合同法务风控要点。
updated: 2026-12-30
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

## 6. 跨境开发信双通道 API 直发与海外 SMTP 中转架构

- **网络连通现实**：国内阿里云 `8.156.40.186` 无法直连 `smtp.gmail.com` 与 `gmail.googleapis.com`（直接超时），但可直连 `api.resend.com` / `api.brevo.com` 及海外独立站 `8.220.89.60`；而 `8.220.89.60` 直连 `smtp.gmail.com:465 / 587` 秒通。
- **双通道方案（`server/email_sender.ts` + `email_config` / `email_send_logs` 表）**：
  1. **Gmail 通道（最快落地）**：`dinggang4500@gmail.com` 开启两步验证 + 生成 **16 位应用专用密码**（不用 OAuth 2.0，因个人测试态 OAuth 每 7 天失效），由 ERP 经 `X-Site-Secret` 签名调海外 `8.220.89.60` 的 `/api/internal/smtp-relay`（支持最大 `10MB` 附件）加密直连 Google `465` 端口；发信自动进入 Gmail「已发送」箱、永不过期。
  2. **Resend / Brevo / 企业 SMTP 通道**：国内直连 `Resend API`（免费 3,000 封/月，配 3 条 DNS 即可用 `sales@dinggangpower.com` 提升老外信任度）或 `Brevo API`（300 封/天）及阿里云/腾讯企业邮。
- **防封、操作文档与常见报错排查**：默认上限 `35 封/天` + 最小间隔 `15 秒`、同一收件人 `24 小时内` 重发拦截提醒、支持多选线索邮箱 + 抄送 + 挂 3 个附件（PDF 报价单/画册/Excel），发送成功自动改线索状态为「已发开发信」并写入 CRM 跟进记录。完整操作手册见仓库 `docs/外贸邮件直发配置操作说明书.md`（及 3 页矢量 PDF）。
  - 报错 **`535`**：99% 为误填 Gmail 登录密码而非 16 位应用专用密码（`myaccount.google.com/apppasswords`），或复制遗漏字符；
  - **搜不到 `apppasswords` 入口**：未开启 Google 两步验证，或刚开启后需退出并重新登录一次 Google 账号刷新。
