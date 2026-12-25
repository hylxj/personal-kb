---
title: SCADA 网关（lcp-gateway-go）工位防呆写回 2 排查与仓库治理
category: 01-company
tags: [scada, lcp-gateway-go, plc, postgres, mongodb, git-audit]
summary: 记录 172.168.13.251 AI 检查设备 CH22240/CH22241 持续向 PLC 写回 2 的双根因全链路排查法、给电气/PLC 的 4 组硬证据模式，以及 lcp_scada_gateway 线上版本核验与合分支前审计。
updated: 2026-12-25
sources: [4923d4b2-8a91-444c-b704-93fb4c07f6ed, 14f7f30e-3dd4-4322-9d02-2e5f95cb1ded]
---

## 1. `CH22240`（HT12 AI 检查，及孪生机 `CH22241`）一直给 PLC 写回 `2` 排查

- **采集唤醒机制**：
  - `station_end_*` 与 `station_qr_ready_*` 采集频率为 `0`（不主动轮询），必须由 `station_standard_heart`（500ms 轮询）检测到 **`0 → 1` 上升沿**后唤醒执行。
  - `end_result`（如 `D5152,1`）是完工结果（1=OK/2=NG），不是触发点；触发点是 `end_signal_1_1~2_2`（`D5007~D5010`）。
  - 写回 `2` 表示「上序没做 / `qr_process_record` 无前序记录」。
- **双致命根因叠加（只修一个仍写 `2`）**：
  1. **本机完工采集 3 个月 0 触发**：`end_signal_1_1~2_2 (D5007~D5010)` 自 `09-28` 拆成独立 4 地址后从未产生 `0→1` 跳变 → `1_1`/`2_1` 无 `qr_process_record` 落库 → `1_2`/`2_2` 查本机前序必写回 `2`。
  2. **二维码读数稳定少前 2 字节（偏移 1 个 PLC 字）**：`1_2 (D5060,10)` 与 `2_2 (D5120,10)` 实读结果恒定缺失前 2 位 `PA`（19→17 位、20→18 位），精确匹配 `qrcodes` 必失败。
- **反驳「PLC 说没问题」的 4 组硬证据**：
  1. 同采集组/同 TCP/同 `0→1` 代码下，紧邻 `D5006` 开工采到 1,142 次、`D5020/5050/5080/5110` 扫码采到 2,435 次，唯独 `D5007~D5010` 0 次；
  2. 单件零拦截跑完逐秒日志（开工 → 写回 1 → 流向下工位，全程 `end_signal` 无跳变）；
  3. 同网关同脚本邻居 `CH22229` 当日正常完工 1,200+ 次，排除网关/脚本 Bug；
  4. 孪生机 `CH22241` 在 `09-28` 拆地址同日同步归零。
  - **10 秒当面定案法**：数采页面点 `station_standard_heart` 实时监控，与 PLC 监控表并排看（恒 0 / 恒 1 不复位 / 非 1 值 / 脉宽 `<500ms`）。
- **运维避坑**：
  - 修改 `172.168.13.251:5432 / scada_collect_test` PG 配置后，**必须到数采界面对 `device_heart_info` / `station_standard_heart` 点「暂停 → 启动」**，`lcp-gateway-go` 才会重载内存缓存；
  - 应急止血：将 `1_2`/`2_2` 的 `skip_project` 临时改为 `fake@0`；治本后再恢复 `fake@1`。

## 2. `lcp_scada_gateway` 线上版本核验与合分支审计

- **线上部署分布**：`172.168.14.251`（压铸主服）运行挂载二进制 `/data/gateway/go_build_scada_linux`（`a6c3581`）；`172.168.13.251`（非压铸采集服）运行镜像内 `/app/go_build_scada_linux`（`013eefc`）；`12.248` 为老版 `ytc-smart-factory-gateway-go`。
- **`main-lzy → main` 合并前 4 大风险**：① 夹带 79 个 `temp/_*.py` 排查脚本含 PG/Mongo 密码；② `Jenkinsfile` (`PROD_HOST`) 与 `conf/application-dev.yaml` 目标服被从 `14.251` 改成了 `13.251`；③ `main.go` 新增每日 06:00 `CleanupMongoByTime(3)` 自动删 3 个月前 Mongo 数据；④ 远端存在未合入的并行分支 `main_tzt_1109` 与 `main-luoj`。
