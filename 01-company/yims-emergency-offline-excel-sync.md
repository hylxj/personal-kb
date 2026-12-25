---
title: 服务器宕机应急——品质/设备点检离线 Excel 共享盘双向同步架构
category: 01-company
tags: [yims, disaster-recovery, excel, smb, docker, python]
summary: 记录将现场点检与 YIMs+ 服务器物理解耦的应急方案：基于 192.168.0.85 共享盘 + 147:18585 Python Docker 服务实现防呆模板自动生成、宕机离线填报、恢复后 Dry-Run 预检 + 逐文件事务入库 + 原生 BPM 推送。
updated: 2026-12-25
sources: [b379e41e-fc60-41e6-a28a-35f7086c9280]
---

## 三角色解耦架构

- **源码与容器**：归档于 `D:\工作项目\tools`（`services/emergency_excel_sync/`），容器 `yims-emergency-excel-sync` 运行于 `192.168.0.147:18585`。
- **平时增量备模（每日 02:00）**：Python 读 147 主数据算 MD5 对比 `_yims_template_manifest.json`，仅变更项重生成 `[模板]*.xlsx` 经纯用户态 SMB3（445 端口）写入 `\\192.168.0.85\制造部\YIMs网络应急电子版记录\部门\产线\机种\品质点检|设备点检\`。
- **三道防呆设计**：工作表保护（锁表头/标准，仅白格可填 + 下拉 + 超差标红）、深度隐藏页 `_yims_meta`（`veryHidden`，存数据库主键实现 100% 精确回填）、取消只读属性简化命名。
- **恢复后可控回传**：YIMs+「应急点检同步管理」先「扫描预检」（Dry-Run 校验格式 + SHA-256/业务主键防重 + 预判 OK/NG），再「执行同步入库」：逐文件独立事务写品质 3 表/设备 2 表 + `yims_emergency_excel_sync_log`，成功移 `_已同步归档/YYYY-MM/`，失败移 `_同步失败待修正/` 附 `.error.txt`。
- **接回原生 BPM**：YIMs+ 脚本调 `ctx.pub.publish('yims_topic_flow_state_change', ...)` 推线长/品担待办，NG 记 `result='2'` 并高亮。
