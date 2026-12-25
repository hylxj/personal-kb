---
title: 鼎钢外贸独立站门户（dinggang_site）架构、多语言逻辑与线上运维加固
category: 02-foreign-trade
tags: [foreign-trade, independent-site, nginx, certbot, deployment, dinggang]
summary: 记录外贸独立站 dinggang_site 的仓库位置、多语言切换优先级、阿里云 8.220.89.60 部署拓扑，以及 HTTPS 证书扩展、自动续期与部署脚本对齐方案。
updated: 2026-12-25
sources: [51c28df1-43e1-403a-bad9-8d82ebd28cde]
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
