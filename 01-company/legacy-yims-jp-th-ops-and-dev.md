---
title: 老 YIMS（日本 YIJ/YRJ、泰国 YSC）性能调优、运维排障与业务改造集锦
category: 01-company
tags: [legacy-yims, yij, yrj, ysc, mysql8, performance, excel, electric-board, calendar, jenkins]
summary: 整合老 YIMS（yims_cloud + ytc-web-applications）海外线上与国内实战主题：YIJ 2.47 亿大表索引治理与僵尸索引清理、泰国 YSC 单核 VM + my.cnf 777 故障、YRJ/YIJ 电力看板导入与区域拆分规则、LuckyExcel 日文注音乱码修复、多 Sheet 导入与 MTBF/点检改造，以及工厂日历批设置清空周末 Bug 溯源与 Jenkins 发版核验。
updated: 2026-12-31
sources: [02fcb1bf-0e97-4529-8dda-9329323e0e93]
---

## 1. 日本 YIJ（`10.101.10.16:33066 / yims`）检查数据倾向分析性能优化

- **3 重根因**：
  1. **归档留半年导致表膨胀**：`ArchiveServiceImpl` 硬编码 `minusDays(183)`，主表实留 6 个月：`base_record_finish` 1,967 万行（15.6 GB）、`base_record_finish_auto_child` **2.47 亿行（74.4 GB）**，活跃三表 136.8 GB。
  2. **子表无覆盖索引回表放大 10~20 倍 + 多余大表 JOIN**：下拉框 `countListOtherInfo` 只查主表 `other_info` 却 JOIN 了 2.47 亿行子表。
  3. **宿主机内存吃紧**：8C/16G 同机跑 MySQL8 + ES(4G) + RocketMQ(4G) + MinIO，已吃 4.5~4.8 GB Swap，`innodb_buffer_pool_size` 仅 **3 GB**。
- **落地与避坑**：
  - `RecordFinishMapper.xml` 的 `countListOtherInfo` 改单表查主表 + `EXISTS` 短路，耗时降至 **2.08s**。
  - **黄金窗口一次性在线建索引**：周日 12:00 JST 经 `/home/laojun/ops/run_yij_p0_index.sh` 自动摘 cron + `flock` + 临时调 `innodb_online_alter_log_max_size=1G`（`trap` 恢复 `128M`）+ `innodb_ddl_buffer_size=64M` + 串行 `ALGORITHM=INPLACE, LOCK=NONE`。主表 `idx_process_qa_del_time` 4m20s、子表覆盖索引 `idx_record_child_cover (record_id, inspect_auto_child_id, deleted, inspect_auto_id, value)` 65m40s（净增 ~22 GB），实现 `Using index` 零回表。
  - **前端超时木桶**：3 GB 缓存冷查 `count` 均 27.26s，被 `request.js` 全局 `30s` 掐断，需放宽 `count` 至 `120s`；治本仍需扩宿主机至 32 GB（Buffer Pool 16 GB）。
  - **僵尸索引清理（2026-12-27 已执行落地）**：周日 `12:00 JST` 一次性 `crontab` 仅耗时 **3 秒**成功删除 `idx_create_time`（1s）和 `idx_inspect_auto_id`（<1s），且自动摘除定时任务并留存结构备份 `/home/laojun/ops/backup/schema_before_drop_20261227.sql`（日志 `/home/laojun/ops/yij_drop_unused_index_20261227.log`）；二级索引总占用由 `52.69 GB` 降至 `35.29 GB`，净释放 `17.47 GB` 表内空闲空间（`DATA_FREE=18.46 GB`）；**不可删** `idx_record_id`（22.76 GB）与新覆盖索引 `idx_record_child_cover`（12.53 GB）。
  - **内存扩容后 Buffer Pool 待调优**：客户已于 `2026-12-26` 将 `10.101.10.16` 宿主机内存从 `16 GB` 升至 **`32 GB`**（当前空闲 `16 GiB`，Swap 降至 `2.0 MiB`），但 `my.cnf` 仍为 `innodb_buffer_pool_size=3G`；待客户邮件确认后，可用 MySQL 8.0 `SET GLOBAL` 在线热扩至 **`12G`** 并写入 `/etc/mysql/conf.d/my.cnf` 持久化（无需重启，留 7~9 GB 余量给 ES/MQ/OS）。

## 2. 泰国 YSC（`147.100.0.5` / `147.100.0.8`）CPU 100% & `Too many connections`

- **双真凶**：
  1. VMware 虚拟机仅分 **1 核 vCPU**（`yimssvr01`/`02` 均 `CPU(s): 1`），单核扛 9 个容器；
  2. **`/data/mysql/conf/my.cnf` 权限为 `777`**：MySQL 忽略 world-writable 配置，导致 `max_connections` 退回默认 `151` 爆 `ERROR 1040`，且 `innodb_buffer_pool_size` 退回默认 `128 MB`。
- **止血**：备份 `my.cnf` 到 `~/` → 追加 `innodb_buffer_pool_size=3G` → `chmod 644 /data/mysql/conf/my.cnf` → `docker restart mysql8`；同时联系泰国 IT 恢复两台虚拟机至 **8 vCPU**。

## 3. 日本 YRJ / YIJ 电力看板导入与区域配置规则

- `ElectricImportJob` 单天必须凑齐字典 `electric_file_type` 全部 8 份 CSV，差一字即整天跳过。
- **防 `Duplicate key` 500 铁律**：同一 `area_id` 绝不能同时勾 `report_type=1`（日报）和 `3`（月报），必须拆成父子两条区域（父节点 `1`、子节点 `2,3`），并同步复制 `Day` 日计划；须建顶层 `code='B01'` 绑外气温（`file_source_type=7, cols=1`）。
- `cols` 从 `0` 开始计，支持逗号多列求和。

## 4. 老 YIMS 业务开发与踩坑

- **MTBF vs MTTR**：乘设备台数的是 **MTBF 分子（稼动时间）**而非 MTTR（`MovingManagerImpl.physicsLineMovingTime`）；YIJ/YRJ 通过 `langManager.isJp()` 改为按产线统计时不乘 `equipmentSize`。
- **LuckyExcel 日文注音乱码**：在 `ExcelViewer/index.vue` 复用 `xlsx` 内置 `CFB`，拉取 `.xlsx` 后正则剔除 `<rPh>...</rPh>` 与 `<phoneticPr .../>` 再交 `LuckyExcel`。
- **多 Sheet 产线导入（`ProductionLineBundleImportServiceImpl`）**：EasyExcel 3.1.5 按固定下标 `0~13` 读且**不跳过隐藏 Sheet**，隐藏 `機種情報④` 不可删/挪顺序且隐藏前须清空第 2 行起数据；首工步兼容 `0 / 首工步 / 初工順 / First Route`。
- **YIJ/YRJ 线长确认 NG 拦截 & 点检审批可编辑**：品质检测校验全量行（不受「只看 NG」过滤影响）；设备点检 `base_spot_equipment_record_data` 加 `remark varchar(500)`，`llConfirm` 同事务保存并重算 OK/NG 拦截。
- **批量设置工厂日历清空未勾选星期 Bug（`CalendarInfoServiceImpl.submitBatchCalendarInfo`）**：
  - **现象与根因**：2026-01-20 提交 `7492cf6ce7` 将原先的 `selectList` + `saveOrUpdateBatch` 改为按 `dateRange + physicsLineId` 整段软删（`deleted=1`）再仅插入本次勾选 `weekList`，导致先设周末再设整年工作日时把刚设好的周末全数软删清空。
  - **修复（`feature-IL38-hy` `12ae605ac2` → `main`）**：先按 `dateRange + weekList` 计算命中的 `targetDates`（兼容双击单日 `weekList` 为空），仅分批查并原地 `saveOrUpdateBatch` 更新命中日期（保留未勾选星期，清理同日多余重复行）。
  - **线上版本影响与 Jenkins 核验**：因 `yims-module-system` 很少随 `base` 发版，通过 Jenkins（`http://192.168.0.140:8081`）构建记录交叉各库 `system_calendar_info` `deleted=1` 行数确认：**日本 YIJ（`#29` 2025-11-04）、YRJ（`#4` 2025-11-03）、美国 YNA（`#29` 2025-11-03）** 均早于 `2026-01-20` 故线上安全；**国内老 YIMS 生产（YTC `#337` 2026-09-17）** 与 `package-yims-cloud-gateway-infra-system #31` 已带此 Bug。后续无论修国内还是发日本 `system`，必须先将 `12ae605ac2` 合入 `main` 重跑 `package-yims-cloud-gateway-infra-system` 打新包。
  - **138 测试发版耗时 22.5 分钟排查**：`test-yims-cloud` Maven 编译仅 ~3 分钟，其余 ~16 分钟为清理过 Docker 缓存后串行 `docker build` 4 个服务（`gateway`/`system`/`infra`/`base`）各从 `mirrors.aliyun.com/alpine/v3.9` 重装 `fontconfig`/`ttf-dejavu`/`tzdata`，基础层重缓存后即恢复正常速度。
