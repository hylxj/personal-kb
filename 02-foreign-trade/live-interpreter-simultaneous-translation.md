---
title: 外贸双向实时同声传译桌面工具（DINGGANG Live Interpreter）架构与跨机使用
category: 02-foreign-trade
tags: [同声传译, Gemini Live API, WASAPI, VB-Cable, pyaudiowpatch, 外贸会议, live-interpreter]
summary: 记录自研双向实时同声传译桌面工具 live-interpreter 的 GitHub 仓库、WASAPI 扬声器内录 + VB-Cable 虚拟麦音频路由原理、Gemini Live API 双通道配置与家里/公司一键启动方法。
updated: 2026-12-30
sources: [8fcf5b16-7d0d-4995-86e4-8b1e1096cd84]
---

## 1. 项目仓库与目录

- **个人 GitHub 仓库**：`https://github.com/hylxj/live-interpreter.git`（Private 私有仓库，分支 `main`）
- **公司本地路径**：`D:\Projects\live-interpreter`
- **一键启动脚本**：双击 `start.bat`（新电脑首次双击会自动检测 Python 3、创建 `.venv`、安装 `requirements.txt` + `pyaudiowpatch`、生成 `.env` 并打开控制台 `http://127.0.0.1:8790`）。

## 2. 双通道实时同传架构

1. **通道 A（听老外：扬声器内录 → 中文）**：
   - 使用 `pyaudiowpatch`（备选 `soundcard`）调用 Windows 原生 **WASAPI Loopback** 抓取耳机/扬声器播放声音（无需改系统驱动）；
   - 经纯 `numpy` 线性重采样为 `16kHz mono int16 PCM` 推入 Gemini Live API（`v1beta`），实时返回双语字幕，并可选开启 `24kHz` 中文同传语音播报到耳机。
2. **通道 B（我说中文 → 老外听英语）**：
   - 采集物理麦克风中文语音 → Gemini Live API（系统指令绑定 20 组柴油发电机与外贸术语表 `glossary.py`）实时生成地道商务英语语音（`24kHz PCM`）；
   - 写入免费虚拟声卡 **`CABLE Input (VB-Audio Virtual Cable)`**，会议软件（Zoom / Teams / WhatsApp / Google Meet）将麦克风选为 **`CABLE Output`**，对方直接听到英文。
3. **关键防坑**：
   - **必须佩戴耳机**：物理隔离扬声器与麦克风，防止回声循环翻译；
   - **国内代理**：默认读取 `.env` 中的 `HTTPS_PROXY=http://127.0.0.1:7890`（FlClash）；
   - **悬浮字幕窗**：控制台右上角点击「弹出悬浮字幕窗」（`/?overlay=1`）可独立置顶挂在会议画面旁。

## 3. 家里电脑快速使用步骤

```powershell
git clone https://github.com/hylxj/live-interpreter.git
cd live-interpreter
# 直接双击 start.bat，在打开的网页填入 GEMINI_API_KEY 保存即可
```
- 若需将英文语音灌入会议软件，安装免费 [VB-Cable](https://vb-audio.com/Cable/)（管理员运行 `VBCABLE_Setup_x64.exe`）并重启一次电脑。
