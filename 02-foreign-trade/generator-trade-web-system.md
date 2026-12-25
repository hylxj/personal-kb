---
title: 发电机外贸客户订单与全套单证系统（GenTrade Pro）架构、实战功能与合同风控
category: 02-foreign-trade
tags: [foreign-trade, generator, trade-docs, sales-contract, sqlite, nodejs, deployment]
summary: 总结成都鼎钢卓越科技发电机外贸系统 GenTrade Pro 的开源选型评估、4C8G 服务器低内存混布架构、P0-P2 全量业务功能及发电机出口合同法务风控要点。
updated: 2026-12-25
sources: [14c1e9b0-3306-40a2-8f9d-fd27ffcc071e]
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
2. **PDF 导出放浏览器端**：用前端 `CSS @media print` + 多页防截断导出高清 A4 PDF，**严禁在服务器安装 Puppeteer / Headless Chrome 转 PDF**，避免抢占视频合成 CPU/内存。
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
