---
title: 三坐标（CMM）多夹具漏导 & 扫码枪故障缺码入库修复与隔离规范
category: 01-company
tags: [yims, cmm, three-coordinate, go, file_oper_plugin]
summary: 定位 147:8066 Go 解析服务 file_oper_plugin 未推 Git 被覆盖导致多夹具回退、**扫码 占位符误判真码及 0 命中静默进 success/ 的缺陷，确立有码必扫真码、不匹配进 unmatched/ 规范。
updated: 2026-12-25
sources: [bae90bc6-564c-4212-b49b-15de3ba18d53]
---

## 1. 组件与根因

- Go 服务 `D:\工作项目\tools\file_oper_plugin`（`192.168.0.140/other/tools.git`）→ 147 容器 `ytc-smart-three-open`（端口 `8066`，目录 `/data/share/threecoordinate/{scan,success,unmatched}`）；平台定时任务 `threeCoordinateJob`（每 30 分钟）。
- **3 个根因**：① 早期多夹具修复未 push Git，后续基于旧版重编译覆盖了 `parseFixCodeSections`；② `handler.go` 把占位符 `**扫码` 误当合法二维码 `"扫码"`；③ `threeCoordinateJob` 0 命中仍无条件移入 `success/` 掩盖扫码枪故障。

## 2. 严格隔离矩阵与历史补录要点

- `handler.go` 统一按 `**WORK ID` 分段（`parseMixedWorkIDSections`），真码进 `qrCodeList`，`**扫码`/无码进 `fixCodeList`；`fileop.go` `Move` 自动 `os.MkdirAll`。
- `queryQualityDataByFix` 严格限定 `AND (a.qr_code IS NULL OR TRIM(a.qr_code) = '')`：**有码必扫真码，绝不降级按夹具匹配**；0 命中移入 `unmatched/` 暴露异常。
- 历史 SQL 补录明细后，须调 `yims_topic_flow_state_change`（每批 30 条）推 BPM 状态（历史单推荐 `end_all` 归档防刷爆待办）；另须确认产线配置项 `asc_row > 0` 非 0。
