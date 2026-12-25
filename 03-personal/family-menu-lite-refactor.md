---
title: 每日菜谱项目（family-menu）极简轻量架构重构实践（Go + SQLite 单二进制）
category: 03-personal
tags: [personal-project, go, sqlite, vue3, lightweight, deployment]
summary: 记录个人家庭饭桌决策系统 family-menu 从 Spring Boot + MySQL（~700MB-1GB 内存）重构为 Go + SQLite + go:embed 单二进制（仅 9.6MB 内存）的瘦身范式与部署信息。
updated: 2026-12-25
sources: [ea2dbac9-72ed-4716-b653-eef238392bfc]
---

## 1. 项目信息与部署拓扑

- **GitHub 仓库**：`https://github.com/hylxj/family-menu`（分支 `master`，重构提交 `8225220`）
- **本地路径**：`d:\工作项目\family-menu`
- **功能定位**：家庭饭桌决策系统（内置 55 道川菜/345 条菜谱食材种子数据、7 天不重样菜单生成、购物清单聚合、家庭成员忌口管理、用餐历史）。
- **线上部署（`8.156.40.186`）**：
  - 可执行文件：`/opt/family-menu/family-menu`（单文件 **12.01 MB**）
  - 数据文件：`/opt/family-menu/data/family_menu.db`（备份只需拷贝单文件）
  - systemd 服务：`family-menu.service`（开机自启，监听 `:8080`，`MemoryMax=128M`）
  - 访问地址：`http://8.156.40.186:8080`（健康检查 `/api/health`）

## 2. 轻量重构范式（小工具省内存模板）

- **原架构痛点**：仅 5 张表、~20 个 CRUD 接口，但部署了 MySQL 8.0（350–500 MB）+ Spring Boot 3 / JDK 17（250–400 MB）+ Nginx 容器，合计占用 **650 MB – 1 GB 内存**。
- **重构方案（100% 复用原 Vue 3 + Element Plus 前端）**：
  1. **后端换 Go 标准库 HTTP**（`main.go`、`internal/handler/handler.go`），保持 `/api/*` 响应格式完全兼容；
  2. **数据库换纯 Go SQLite**（`internal/db/db.go`），首次启动自动导入内置 `seed.sql`；
  3. **砍掉独立 Nginx**：Vue 打包产物 `web/dist` 通过 `go:embed`（`web/embed.go`）直接内嵌进二进制。
- **实测效果**：常驻内存从 **~700 MB–1 GB** 降至 **9.6 MB（RSS）**，零外部依赖，适合个人低配 VPS 长期常驻。
