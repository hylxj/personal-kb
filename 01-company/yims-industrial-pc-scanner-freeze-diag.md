---
title: 车间新购工业一体机（Intel J1900 + 基恩士 SRX100）扫码失焦与整机死机软硬件排查
category: 01-company
tags: [yims, pad-report, industrial-pc, j1900, keyence, chrome]
summary: 排查并解决上汽产线新一体机「扫不上 + 持续扫整机僵死」问题，覆盖前端自动保焦/音频单例/版本弹窗去重、中文输入法干扰及 Intel J1900 + Win10 1909 三项硬件系统优化。
updated: 2026-12-25
sources: [b379e41e-fc60-41e6-a28a-35f7086c9280]
---

## 1. 软件侧 P0 加固（`D:\工作项目\report` 前端）

- `pad/report` 经跨域 `<iframe>` 嵌入，靠扫码枪 HID 键盘模拟录入普通 `<input>`。
- 缺陷与修复：① 全局按键捕获自动回焦 `ScanPanel`（含 180ms 弹窗淡出复核）；② 加 IME 保护（`e.isComposing || e.keyCode===229`）并**卸载第三方中文输入法只留美式键盘**（防 `Shift+字母` 误切中文吞回车与 TSF/GDI 队列拥堵）；③ `padReportAudio.ts` 改 `Map` 音频单例复用（消 `new Audio()` 泄漏）；④ `useVersionCheck.ts` 弹窗去重并 `clearInterval`。

## 2. 硬件/系统侧真正元凶与 3 项优化

- 问题集中在新购 **Intel J1900（2013 年低功耗芯片）+ 8G + Win10 1909** 机器（无蓝屏冻死 + Chrome CPU 98.8%）。
- **3 项落地优化**：① **BIOS 关闭处理器深度节能（C-State）**（消 J1900 Win10 休眠死锁通病）；② **关闭 Chrome 硬件加速 + 后台应用/通知**（CPU 降至个位数）；③ **调大虚拟内存**（`4096~8192 MB`）+ 电源高性能（最小处理器状态 100%）。后续采购避开 J1900，统一选 Intel N100 / J6412 / i3 及以上。
