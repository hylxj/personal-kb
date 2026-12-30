---
title: 外贸双向实时同声传译系统（DINGGANG Live Interpreter）云端+本地双模架构与运维
category: 02-foreign-trade
tags: [同声传译, Gemini Live API, WebAudio, WASAPI, VB-Cable, 8.156.40.186, live-interpreter]
summary: 记录自研双向实时同声传译系统 live-interpreter 在 8.156.40.186:8771/live/ 统一工作台的云端 WebAudio 部署拓扑、海外 10808 隧道复用、浏览器虚拟麦路由及 Windows 本地双模用法。
updated: 2026-12-30
sources: [8fcf5b16-7d0d-4995-86e4-8b1e1096cd84]
---

## 1. 仓库与线上部署拓扑（云端 + 本地双模同一套代码）

- **个人 GitHub 仓库**：`https://github.com/hylxj/live-interpreter.git`（Private 私有仓库，分支 `main`）
- **本地路径**：`D:\Projects\live-interpreter`
- **线上部署（阿里云 `8.156.40.186` 统一工作台）**：
  - **访问入口**：`https://8.156.40.186:8771/live/`（已集成在统一工作台首页 `portal/index.html` 的「外贸实时同声传译」卡片）
  - **服务端目录**：`/opt/live-interpreter`（配置文件 `/opt/live-interpreter/.env`，`APP_MODE=cloud`）
  - **systemd 服务**：`live-interpreter.service`（监听 `127.0.0.1:8605`，`MemoryMax=256M`，实测常驻内存仅 **~66 MB**）
  - **Nginx SSO 反代**：`/etc/nginx/conf.d/promo-ssl.conf` 的 `location /live/`，接入 `auth_request /_auth_verify` 单点登录并透传 `X-Auth-User` / `X-Auth-Role`（仅 `admin` 可查看/修改服务器 `GEMINI_API_KEY`，`sales` / `operator` 登录后免配 Key 直接使用），开启 WebSocket `Upgrade` 与 `3600s` 长连接超时。
  - **免梯子原理**：直接复用 `8.156.40.186` 常驻的 `promo-heygen-tunnel.service`（`socks5h://127.0.0.1:10808` → 海外 `8.220.89.60`），`websockets` + `python-socks[asyncio]` 直连 Google Gemini Live API，因此**公司或家里电脑浏览器无需开代理即可使用**。

## 2. 云端 WebAudio 模式工作原理（多用户隔离）

每个浏览器连接 `/live/ws/web-session` 独立分配一路 Gemini Live 会话（支持老板在家、业务员在公司同时使用互不串音）：
1. **通道 A（听老外：外语 → 中文）**：
   - 浏览器调用 `navigator.mediaDevices.getDisplayMedia({ video: true, audio: true, systemAudio: 'include' })`（弹窗选「整个屏幕」并勾选**「同时共享系统音频」**，自动停掉画面帧仅保留音频流），抓取本机 Zoom / WhatsApp / Teams / 网页声音；
   - 浏览器 `16kHz` 采样转 `Int16 PCM` 二进制帧发给服务器 → Gemini Live 返回实时双语字幕（可选 `24kHz` 中文同传语音播报到耳机）。
2. **通道 B（我说中文 → 老外听英语）**：
   - 浏览器 `getUserMedia` 采集物理麦克风 → Gemini Live（注入 20 组鼎钢柴油发电机与外贸术语表 `glossary.py`）实时返回地道英文商务语音（`24kHz PCM`）；
   - 浏览器通过 `AudioContext.setSinkId`（及 `<audio>.setSinkId` 兜底）直接输出到本机安装的免费虚拟声卡 **`CABLE Input (VB-Audio Virtual Cable)`**，会议软件麦克风选 **`CABLE Output`**，对面客户直接听到流利英文。
3. **防回声铁律**：开会务必佩戴耳机；右上角「弹出悬浮字幕窗」（`?overlay=1`）通过 `BroadcastChannel` 零额外连接同步实时双语字幕。

## 2.5 Voxis 级「双向 100% 纯替声模式」（电脑微信 / WhatsApp 电话互不听原声）

若希望达到 **“对面听不到我的中文原声、只听翻译后的英文；我也听不到对面的外语原声、只听翻译后的中文”**（即 Voxis 同款完全替声效果），必须用 **2 根免费虚拟音频线**把通话软件（如电脑微信 `WeChat.exe`）的输入和输出同时与物理声卡隔离：

```text
【去程：我说中文 → 对面只听英文（0 中文原声）】
我的真实麦克风 ──► 同传网页第3栏 ──► [虚拟线1: CABLE In] ══► [CABLE Out] ──► 微信的麦克风

【回程：对面说外语 → 我只听中文（0 外语原声）】
微信的扬声器 ──► [虚拟线2: Hi-Fi Cable In (静音隔离)] ══► [Hi-Fi Cable Out] ──► 同传网页第2栏 ──► 我的真实耳机
```

- **两根免费虚拟线**：
  1. 第 1 根（已装）：**VB-CABLE**（`CABLE In` / `CABLE Out`）
  2. 第 2 根（同官网免费）：**VB-Audio Hi-Fi Cable**（`https://vb-audio.com/Cable/#DownloadASIOBridge` 下载 `HiFiCableAsioBridgeSetup.zip` 管理员安装）
- **绑定电脑微信声卡（无需微信内置开关）**：在电脑微信拨通语音时，按 `Win + R` 输入 `ms-settings:apps-volume` 打开 Windows **音量合成器**，找到 **微信**：
  - **输出设备（扬声器）** 改为 **`Hi-Fi Cable Input`**（把对方原声关进虚拟管道，不进自己耳机）；
  - **输入设备（麦克风）** 改为 **`CABLE Output`**（断开真实麦克风，对方彻底听不到中文原声）。
- **同传网页一键切换**：刷新 `/live/` 点击顶部绿色按钮 **「🎯 一键设为 Voxis 纯替声模式」** 即可自动勾选中文播报、关闭本人英文回放并匹配双虚拟线。

## 3. 远程部署排坑记录

1. **阿里云 ECS 装 Python 大包慢**：从公网镜像拉 `numpy`/`cryptography` 等大包易被限速（曾耗时 30 分钟），在阿里云 ECS 上优先指定阿里云内网源 `http://mirrors.cloud.aliyuncs.com/pypi/simple/ --trusted-host mirrors.cloud.aliyuncs.com`。
2. **Windows OpenSSH 远程脚本防挂死**：避免在 PowerShell `@"..."@`（含 CRLF）内嵌多行 heredoc 与管道 `systemctl status ... | head`；改用本地构造 LF 脚本经 `stdin` 传给 `ssh root@host "python3 -"` 秒级返回不挂句柄。
3. **Gemini `native-audio` 模型模态强约束（`1007` 报错）**：`gemini-2.5-flash-native-audio-*` 原生音频模型**不支持** `response_modalities=["TEXT"]`（会报 `1007`）。即便在「只看中文字幕、不播中文语音（`play_audio=False`）」模式下，也必须传 `response_modalities=["AUDIO"]` + `output_audio_transcription=AudioTranscriptionConfig()`，服务端只下发 `output_transcription` 字幕文本、丢弃音频帧即可。
4. **`google-genai` `session.receive()` 单轮自动 `break` 坑**：官方 SDK 的 `async for resp in session.receive():` 在收到 `turn_complete` 后会自动 `break` 结束生成器！外层必须包裹 `while not closed:` 持续循环，否则说完第一句话整个连接就会退出重连。
5. **Windows Chromium WebAudio 静音与虚拟麦自测三坑**：
   - 切勿强制 `new AudioContext({ sampleRate: 16000 })` 接 `MediaStreamSource`（与 Windows 声卡原生 48kHz 不一致时易出全 0 静音），且经历 `getDisplayMedia` 弹窗后必须显式 `await audioCtx.resume()` 唤醒，在 JS 里从原生采样率线性降采样至 `16kHz`；
   - `getDisplayMedia` 的视频轨不要立刻 `stop()`（用 `2x2 @ 1fps` 保活至停止同传），否则部分 Chromium 版本会连带掐断系统音频内录；
   - 当英文语音输出选为 `CABLE Input` 虚拟麦时，声音只进虚拟管道不进本人耳机，前端需提供独立的 `default` 扬声器/耳机副播放器（本地监听开关）方便用户自测听见合成英文。
