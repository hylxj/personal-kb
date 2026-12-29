---
title: 服务器宕机应急——品质/设备点检离线 Excel 共享盘双向同步架构
category: 01-company
tags: [yims, disaster-recovery, excel, smb, docker, python, spot-check, quality-record]
summary: 记录将现场点检与 YIMs+ 服务器物理解耦的应急方案：基于 192.168.0.85 共享盘 + 146/147 Python Docker 服务实现防呆模板自动生成、简化命名离线填报、恢复后 Dry-Run 预检 + 逐文件事务入库 + 原生 BPM 推送。
updated: 2026-12-29
sources: [b379e41e-fc60-41e6-a28a-35f7086c9280, bae90bc6-564c-4212-b49b-15de3ba18d53]
---

## 1. 部署拓扑与连接信息

- **源码与文档**：归档于 `D:\工作项目\tools\yims-emergency-excel-sync`（远程 `http://192.168.0.140/other/tools.git`，`main` 分支，当前线上版本 `v1.0.3`）。
- **Docker 服务**：容器 `yims-emergency-excel-sync`，唯一线上生产节点部署于 `192.168.0.147:18585`（`/home/zngc/yims-emergency-excel-sync/`，旧镜像 `v1.0.2` 及备份存 `/home/zngc/ops-backup/`；`146` 测试容器已停用防双写共享盘）。
- **共享文件夹（纯用户态 SMB3 / 445 端口）**：`\\192.168.0.85\制造部\YIMs网络应急电子版记录\`，账号 `zhizaobu` / 密码 `zzb@xrc234`（需本机 `Win+R` 登录缓存凭据或 `net use` 映射后可直读）。
- **目录层级**：`部门\产线\机种\品质点检|设备点检\`，模板仅生成确有点检项目的首/中/末件文件，模板内按夹具全量展开行。

## 2. 模板生成与现场离线填报防呆规范

- **每日增量更新（凌晨 02:00）**：Python 读主数据算 MD5 对比 `_yims_template_manifest.json`，仅变更项重生成 `[模板]*.xlsx`，避免白天全量刷新拖垮线上数据库。
- **防呆与零阻力设计**：
  - 工作表保护（**`openpyxl` 反向布尔值大坑，已在 `v1.0.3` 修复**）：OOXML/openpyxl 中 `selectLockedCells = False` / `selectUnlockedCells = False`（XML `"0"`）才代表**允许选中**；误设为 `True` 会导致即使 `locked="0"` 的白色输入格也彻底点不进去（且复制改名/另存为都会继承）。`v1.0.3` 已在 `excel_builder.py` 将 `selectLockedCells`、`selectUnlockedCells`、`formatColumns`、`formatRows` 全部改为 `False` 并默认聚焦首个可填格（品质 `B2` / 设备 `H1`），同时 `generator.py` 升 `template_version = 3` 触发全量重刷 5,039 份模板；若遇到未刷新旧模板，可临时点 Excel「审阅 → 撤销工作表保护」（无密码）解锁。
  - 深度隐藏页 `_yims_meta`（`veryHidden`）：存数据库主键 ID，实现回传 100% 精确回填；
  - **取消文件只读属性、去掉模板内冗余大段说明**：方便现场直接复制模板改名即填（`v1.0.1`）；
  - **简化命名规则**：另存为或复制时**必须删掉文件名开头的 `[模板]`**（后台跳过带 `[模板]` 文件）且保存在原目录；品质点检为 `日期 + 工程 + 首/中/末件`；设备点检为 `日期 + 设备编号`。

## 3. 服务恢复后可控回传与原生 BPM 接入

- **两步手动触发**（YIMs+ 菜单「应急点检同步管理」）：
  1. **扫描预检（Dry-Run）**：扫描共享盘填报文件，校验格式、计算 SHA-256 与业务主键防重、预判 OK/NG 并在报告中高亮 NG 提醒人工跟进；
  2. **执行同步入库**：逐文件独立事务写入品质 3 表 / 设备 2 表 + `yims_emergency_excel_sync_log`；成功文件移至 `_已同步归档/YYYY-MM/`，失败文件移至 `_同步失败待修正/` 并附 `.error.txt`。
- **接回原生审批流**：YIMs+ 脚本调用 `ctx.pub.publish('yims_topic_flow_state_change', ...)` 推送线长/品担确认待办；NG 实测落库标记 `result = '2'` 并高亮。
