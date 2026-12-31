---
title: 鼎钢外贸独立站门户（dinggang_site）架构、多语言逻辑与线上运维加固
category: 02-foreign-trade
tags: [foreign-trade, independent-site, nginx, certbot, deployment, dinggang]
summary: 记录外贸独立站 dinggang_site 的仓库位置、多语言切换优先级、阿里云 8.220.89.60 部署拓扑、HTTPS 自动续期、跨服 SMTP/IMAP 中转，以及面向海外经销商/OEM/SKD 组装厂的 B2B 渠道定位改版。
updated: 2026-12-31
sources: [51c28df1-43e1-403a-bad9-8d82ebd28cde, 4981a57c-6e9c-4a55-a142-31cda6a6d6c7, 62c90d12-e275-4026-847c-a0333d1b990b]
---

## 1. 项目与部署概览

- **GitHub 仓库**：`https://github.com/hylxj/dinggang_site.git`（私有仓库，分支 `main`）
- **本地路径**：`D:\Projects\dinggang_site`
- **线上服务器**：阿里云 `8.220.89.60`（Alibaba Cloud Linux 4.0.7，2 核 / 1.6 GiB / 40G 磁盘）
- **线上代码目录**：`/opt/dinggang_site`（询盘数据目录 `/opt/dinggang_site/data/`）
- **域名**：`dinggangpower.com`、`www.dinggangpower.com`
- **服务架构**：
  - 后端：`dinggang-site.service`（`python3.11 /opt/dinggang_site/server.py`，监听 `127.0.0.1:8769`，常驻内存 ~13.8 MB）
  - 反向代理：Nginx（`/etc/nginx/conf.d/dinggangpower.conf`），对外开放 `80`/`443` 并反代至 `127.0.0.1:8769`
  - 端口策略：无 Docker、未开 firewalld（走阿里云安全组），仅开放 `22`、`80`、`443`

## 2. 多语言显示优先级逻辑（`js/site.js`）

`lang()` 当前按浏览器自动识别：
1. **URL 参数**：`?lang=en` 或 `?lang=zh` 优先；
2. **本地记忆**：读取 `localStorage['dinggang-lang']`（验证默认语言时需用无痕窗口或清除该键值）；
3. **浏览器语言**：`navigator.language` 以 `zh` 开头显示中文，否则显示英文。
- *SEO 注意点*：若改为全球默认英文，需同步更新所有页面的 `<html lang="en">`、静态 `<title>`、`<meta name="description">` 及首页 JSON-LD，并升级 `site.js?v=N` 破除缓存。

## 3. 线上运维加固与避坑要点

1. **防重启 502**：`dinggang-site.service` 需确保 `systemctl daemon-reload && systemctl enable dinggang-site`（`nginx`、`dinggang-site`、`crond` 均为 `active + enabled`）。
2. **裸域与 `www` 双域名 HTTPS**：Let's Encrypt 证书通过 Certbot 同时覆盖 `dinggangpower.com` 与 `www.dinggangpower.com`，HTTP 80 端口均 301 跳转至 HTTPS 443。
3. **证书自动续期**：已配置 `/etc/cron.d/certbot-renew`，每日 `03:15` 执行 `/usr/bin/certbot renew --quiet --deploy-hook "systemctl reload nginx"`。
4. **部署脚本与线上对齐**：`deploy_remote.py`（提交 `48a3840`）发布时保留线上 Certbot 管理的 `/etc/nginx/conf.d/dinggangpower.conf`，不再写入旧 `8767` 端口配置。

## 4. 在线选型台与海外 SMTP 中转扩展（2026-12）

- **右下角客服窗「去 AI 化」方案 A**：去掉 `24/7 AI` 标签，改为 **工厂顾问台** 形象（按钮 `Sizing & Quote Desk` / `选型与快速报价` + 白底金边鼎钢 `DG` 厂徽 Logo + 弹窗 `Leo · Factory Sizing Desk` + 绿点 `● Online` + 底部 `Instant Sizing · Formal PI by Export Engineer`），平时不主动提 AI（客户追问时才坦诚并引导人工工程师）。
- **机型同步与无水印图**：通过 ERP「一键同步到独立站」实时生成公开机型详情页（已含 `PK-25KVA / PK-25KVA-S / PK-60KVA / PK-60KVA-S` 等共 **96 款**公开机型、`122` 个 Sitemap URL），产品图需裁剪去除供应商车间横幅及手机水印（如 `CUM-500KW-v2.jpg`）。
- **跨服 SMTP 安全中转（`server.py`）**：新增 `/api/internal/smtp-relay`（`X-Site-Secret` 签名校验 + SMTP 白名单），支撑国内 `8.156.40.186` ERP 经 `8.220.89.60` 向 `smtp.gmail.com:465` 发送开发信。

## 5. B2B 经销商 / OEM / 本地组装厂渠道化改版（2026-12-31，`v=13`，125 页）

解决早期站点话术偏“卖单台给终端矿山/医院”的偏差，转向核心 B 端渠道定位（不改已有 URL 权重，全站统一口径为 `96+ Stocked Models`）：
1. **顶部主导航新增 `Dealers & OEM` 专页（`/dealer-oem-skd.html`）**：
   - **经销商整柜批发**：主打多功率段（20–625kVA）开架+静音箱+拖车综合 Excel 批发报价表 + 4 套 `20GP / 40HQ` 94% 满载混柜配方（大水冷机缝隙塞 3–15kW 风冷便携机）+ 随柜 1,000h 三滤易损件包；
   - **100% 无厂标中性贴牌 OEM（零撬客承诺）**：支持定制 RAL 颜色、激光 Logo、外文铭牌、控制器开机画面，承诺不在机器/包装留我方联系方式；
   - **本地发电机组装厂 SKD 散件 & 壳体单供**：突出 SKD 半散件出口省 **15%–30% 进口关税** + 叠装省近半海运费，支持单供 CNC 静音箱壳体、底座油箱、移动拖车、ATS 柜及纯铜电球。
2. **充实 `Factory & QA（about.html）` 审厂页**：补充定制喷塑静音箱/双开门隔音棉/V12 装配线/矿山集装箱 4 组车间实拍大图，明确 10–15 天整柜交期与 25%–110% 阶梯负载箱视频验机。
3. **全站询盘表单升级（`contact.html`）**：首项新增「客户合作身份」下拉（`Dealer / Wholesale Distributor`、`Local Genset Factory (OEM/SKD/Canopies)`、`EPC Contractor`、`Industrial End-User`），自动回流 ERP CRM 备注识别大经销商与同行组装厂。
