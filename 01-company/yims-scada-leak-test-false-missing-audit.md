---
title: 压检机二维码「漏采集」争议三层取证排查法
category: 01-company
tags: [yims, scada, plc, mongodb, poka-yoke, troubleshooting]
summary: 总结通过网关日志、MongoDB 信号链与 PLC 物理运行状态 D7001 精准定责压检机漏采集的方法，并揭示 mode=2 手动模式不发握手信号与 stationQrReady 返回码 2 误导现场的两大盲区。
updated: 2026-12-28
sources: [bae90bc6-564c-4212-b49b-15de3ba18d53]
---

## 1. 三层核验链路（`172.168.13.251`）

1. `lcp-gateway-go` 日志核对 PLC IP 断线/超时/报错（零报错即排除网络网关）。
2. MongoDB `wip_start_station_1`（`D7020`）= `qr_ready_check`（`D7023`）= `station_end`（`D7030`）= `147 MySQL yims_record_finish`（1:1 吻合即排除中途丢数）。
3. **一锤定音证据**：若 `device_heart_info.status` 接了真实 PLC 运行状态寄存器（如 `CH22227` 的 `D7001,1`），直接比对物理运行周期次数 vs `station_end` 条数即可 100% 定责是否现场跳站漏做；若配 `fake@0`（如 `CH22228`），结合 `mode=2` 手动模式时间窗反推（手动模式 PLC 不发握手信号）。

## 2. 防呆误导盲区（`stationQrReady.js`）

- 返回码 `2` 在 HMI 统一显示「上序 NG」，但混杂「上序无记录」与「上序早就 OK 但放反工位/重复回投导致最新履历在其它工序」。
- `1_2` 拦截失败后仍把 `res=0` 写入 `qr_process_record` 反过来锁死 `1_1`，操作员拿回压检机重测才解锁，误以为压检机漏采。**治本**：补接真实 `status` 点位、PLC 封堵手动模式流出、拆分错误码且 `judge!=1` 不写 `qr_process_record`。

## 3. 多台前序设备串联/并列配置规范（`stationQrReady.js` / `stationEndNew.js`）

- 当某个工位存在多台可并列前序设备时（如 `CH21716` 对应 `YS20198&YS20211&YS20219`）：
  1. **`skip_equip_num`**：多台设备编号用 **`&`** 分隔，脚本通过 `String(skipEquipNum).split("&")` 解析；右侧常量建议配为 `string`（`dt=1`，配 `int` 虽因 `fake@` 原样字符串可生效但语义不规范）。
  2. **`skip_project_station` 必须同下标 `&` 对齐**：代码按数组下标一一对应每台前序设备的工位号；若只填 `fake@1`，第 2、3 台对应下标为空会退化为**不限制工位号**，标准写法必须配成 **`fake@1&1&1`**（若某台允许多个工位，单段内用逗号分隔，如 `1,2&1&1`）。
