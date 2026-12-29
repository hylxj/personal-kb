---
title: YIMs+（146/147）慢查询索引治理、点检性能埋点、平板排行与磁盘存储审计
category: 01-company
tags: [yims-plus, mysql-index, performance, observability, spot-check, quality-record, storage-audit, die-casting]
summary: 全面记录 146/147 生产库严重卡顿治理（千兆网卡满载、错误日志轮询、11 个在线索引、点检脚本去 N+1/加缓存）、端到端性能埋点与平板实测排行、以及 147 磁盘与 MySQL 大表存储审计。
updated: 2026-12-29
sources: [fdf74319-02da-420a-b8b0-e648929a61bc, b379e41e-fc60-41e6-a28a-35f7086c9280, bae90bc6-564c-4212-b49b-15de3ba18d53]
---

## 1. 147 生产环境严重卡顿 6 大根因与治理

1. **【头号杀手·平台框架】网卡打满 `125.8 MB/s`（千兆 100% 满载）**：
   - 158 服务端每秒 `28.4` 次无缓存全量拉取 `base_code`（`type='function'`）+ `base_code_version` 全部 926 个函数源码（`4.01 MB/次` → `113.9 MB/s`，占总带宽 `90.5%`）。需平台后端对 `base_code`/`base_code_version` 与 `kl_permission`（218 QPS）加 Caffeine/Redis 缓存并在保存发布时失效。
2. **【二号杀手·垃圾日志】`infra_api_error_log` 角标轮询吃掉 61% 读行压力**：
   - `dc_elec_all`（23.9 万条）+ `syncBpmExecutionLog`（6.1 万条）堆积 40.2 万条未处理记录，`SELECT COUNT(*) ... WHERE deleted=0 AND process_status=0` 实时 3.5 QPS 每秒扫 142.7 万行。
   - **解决**：分批事务将存量垃圾置 `process_status=1`，清理后全库 `Innodb_rows_read/s` 从 `232.4 万` 降至 `116.9 万`（-50%），轮询耗时 `138.5ms → 32ms`。
3. **【后台重炮】`updateProcurementData` 优化（146 `v27` / 147 `v26`）**：
   - 原将「全物料 × 当月天数」塞进几 MB 巨型 `CASE WHEN` 且 `DATE_FORMAT` 致索引失效（耗时 152~422s）。改为清 `debugger` + 按 `material_code` 范围查询 + `runPool` 并发 8 + 批量写入（50 物料/批 UPDATE、500 行/批 INSERT），降至 `<2s`。遗留：`updateProcurementPlanForSuppliedParts`（`2048676034604232706`）仍有 `debugger`/`DATE_FORMAT`。
4. **【147 在线补齐 11 个物理索引（`ALGORITHM=INPLACE, LOCK=NONE`）+ 元数据对齐】**：
   - `system_dict_data`：`idx_dict_type_deleted_val (dict_type, deleted, value)` + 覆盖索引 **`idx_dict_type_val_del_sort (dict_type, value, deleted, sort)`**；
   - `system_user_role`：`idx_user_deleted (user_id, deleted)`（消 1,860 万次/13天全扫）；
   - `yims_spot_equipment_record`：`idx_line_start (production_line_id, start_time)`、`idx_equip_machine_line_shift (equipment_id, machine_id, production_line_id, shift)`；
   - `yims_spot_equipment_record_data`（762.5 MB）：`idx_record_id (record_id)`（消 884ms 打开全扫 & 50.9s 提交锁表，降至 208ms）、`idx_line_ctime_equip`、`idx_spot_equip_time`；
   - `yims_project_quality_record`：`idx_line_model_start`、`idx_assigned_ctime`、**`idx_create_time_line (create_time, production_line_id)`**（默认列表 55~86ms → 7ms）；
   - `yims_equipment_repair`：`idx_line_type (production_line_id, type)`；
   - `yims_product_disposal_record_ng_detail`：`idx_record_id (record_id)`（消 50.9s 全表锁）。
   - **避坑**：`yims_*` 业务表新索引必须同步补录 `base_data_source_catalog` + `base_data_source_index`，`system_*` 系统表不写；MySQL `IN (20+ 产线)` 命中率 ≥38.2% 会退化全扫。
5. **【点检脚本瓶颈】**：
   - `getDictColorMapByType('result_ok_ng')` 加 10 分钟内存缓存+并发去重+删 `debugger;`；
   - 列表 `MasterTableSource`（`2052631924034301953`）20 次串行查设备名改为 1 次批量查 + `Map` 回填；
   - `OnLoaded`（`2011336764060340226`）合并为 2 轮 `Promise.all`，删 `bindData` 前多余全表扫格；
   - `QdRecordOnEditSubmit`（`2062732732419600386`）改 50 行/批按主键 `id` 批量 `UPDATE ... CASE id WHEN ...`。

## 2. 品质 & 设备点检端到端轻量性能埋点（`yims_perf_trace_log`）

- 拆出 `db_ms` vs `ui_ms` + 同分钟跨人对照定责；字典 `perf_trace_config` 动态控开关与阈值（`slow_ms=1500` / `hang_ms=15000`）；通用内聚函数 `createQualityPerfTracer`（`2138000000000004052`）；含 **15 秒卡死哨兵（Watchdog）** 与 `PostSubmit_BPM` 盲区耗时记录；MySQL Event `evt_cleanup_yims_perf_trace_log` 每日 03:30 清理 14 天前。
- **现场实测结论**：卡慢 90%~100% 在 `db_ms`；极端卡死（最高 142.6s）= 老平板/局部工位弱网 × 20~30 次串行请求放大。
- **全厂 Android 平板排行与 12-28 压铸红米新平板实测**：
  - 最快 **Redmi Pad 2 Pro (`25099RP13C`, Android 16)** / **Redmi Pad Pro (`2405CRPFDC`)**（`ui=89~112ms`，0 卡死）；压铸线 12-28 实装新红米平板实测交互与打开/提交效率明显提升且无卡顿，已按压铸产线埋点卡顿频次分级输出更换优先级清单（`Desktop/压铸点检平板性能评估与更换优先级方案_20261228.md`）；
  - 重灾区为 **安卓 11 老平板 `KR511 / YA22X`**（占全厂 100% 卡死与 71% ≥5s 卡顿，列为 P0 优先更换对象）。
- **发版坑**：146→147 发版工具不同步物理二级索引与 MySQL Event，需在 147 手工补跑。

## 3. 147 服务器磁盘与 MySQL 大表存储审计（2026-12-24 基线）

- 1 TB 单分区 `/`（可用 944 GB），已用 **474 GB（51%）**，剩余 470 GB，本机无磁盘告警；净增速 **68~78 GB/月**（不治理 ~4 个月触 80%、~6~7 个月写满）。
- 占用大头：`/data/mysql` **281 GB（59.3%）**（`lcp` 239 GB + Binlog 5 天 24 GB + 旧备份 15 GB）、`/data/minio` **131 GB（27.6%）**。
- MySQL 95.1% 在三大表族：`base_message_history*`（80.9 GB，~7.6 GB/周只切不删）、`bpm_execution_log`（75 GB，均值 150 KB/行）、`yims_record_finish*`（63.4 GB，1.7 亿行）；另 `infra_api_error_log` 6.4 GB 含 5.2 GB 删除空洞。

## 4. 压铸机检查项目「计算平均值」0 条死循环

- 37# 压铸机 `锁模力A~D %` 口径从小数改为百分数后，跨期均值拉低导致上下限错设，后续 2,550 条正常记录全判 `danger`，勾选「不含 NG」重算被滤为 0 条；解法：重算时选「是否计算 NG 值 = 是」。
