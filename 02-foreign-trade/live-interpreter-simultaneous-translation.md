---
title: 外贸双向实时同声传译系统（DINGGANG Live Interpreter）云端+本地双模架构与运维
category: 02-foreign-trade
tags: [同声传译, Gemini Live API, WebAudio, WASAPI, VB-Cable, 8.156.40.186, live-interpreter]
summary: 记录自研双向实时同声传译系统 live-interpreter 在 8.156.40.186:8771/live/ 统一工作台的云端 WebAudio 部署拓扑、Voxis 级 Windows 全局声卡一键接管（免配置微信/WhatsApp）、海外 10808 隧道复用及排坑实录。
updated: 2026-12-31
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

## 2.5 Voxis 级「Windows 全局声卡一键接管」（免配置微信 / WhatsApp，双向 100% 纯替声）

为了实现与商业软件 **Voxis** 完全一致的体验——**无需在电脑微信、WhatsApp Desktop、Teams 等任何第三方软件里改音频设置，对面彻底听不到中文原声（只听英文），自己耳机也彻底听不到对方外语原声（只听中文）**：

### 核心路由原理（全局劫持默认/通信声卡 + 浏览器显式硬件 ID 直连）

微信 PC 版、WhatsApp 桌面版等通讯软件默认跟随 Windows 的 **默认设备（`eConsole=0` / `eMultimedia=1`）与默认通信设备（`eCommunications=2`）**。只需一键把 Windows 这 3 个角色的全局默认输入/输出切到两根虚拟线，同时让 Chrome `/live/` 页面**绕过 `default` / `communications` 引用、直接绑定物理耳机与物理麦克风的真实硬件 `deviceId`**：

```text
【去程：我说中文 → 对面只听英文（0 中文原声，微信/WhatsApp 免设置）】
我的物理麦克风(显式硬件ID) ──► 同传网页第3栏 ──► [CABLE Input] ══► [Windows 全局默认+通信麦: CABLE Output] ──► 微信 / WhatsApp / Teams

【回程：对面说外语 → 我只听中文（0 外语原声，微信/WhatsApp 免设置）】
微信 / WhatsApp / Teams ──► [Windows 全局默认+通信扬声器: Hi-Fi Cable Input] ══► [Hi-Fi Cable Output] ──► 同传网页第2栏 ──► 我的物理耳机(显式 setSinkId)
```

### 三步实操（仅首次装一次驱动，日常双击即用）

1. **安装两根免费虚拟音频线（仅首次）**：
   - 第 1 根：**VB-CABLE**（`https://vb-audio.com/Cable/`，`CABLE Input` / `CABLE Output`，负责去程禁中文原声）
   - 第 2 根：**VB-Audio Hi-Fi Cable**（`https://vb-audio.com/Cable/#DownloadASIOBridge` 下载 `HiFiCableAsioBridgeSetup.zip` 管理员安装，负责回程禁外语原声）
2. **通话前双击全局接管开关**：
   - 在 `https://8.156.40.186:8771/live/` 顶部（或左上角第 0 栏卡片）点击 **「⚡ 下载全局声卡接管开关 (.bat)」**（`Voxis-Global-Audio-Switch.bat`，零第三方依赖，内置 Windows 原生 C# CoreAudio `IPolicyConfig10`）。
   - 通话前双击运行：自动备份原物理声卡的 3 个角色配置（`%TEMP%\dg_voxis_audio_backup.json`），并将系统全局默认+通信麦克风切到 `CABLE Output`、全局默认+通信扬声器切到 `Hi-Fi Cable Input`。
   - **挂断即恢复**：通话结束后在黑框按**回车键**、**直接点右上角 `X` 关闭窗口**（C# `SetConsoleCtrlHandler` + `CoInitializeEx` 毫秒级拦截恢复），或**再次双击该 `.bat`**，都会无损恢复原物理扬声器与麦克风。
3. **网页一键锁定物理硬件并启动**：
   - 点击 `/live/` 页面 **「🎯 一键锁定 Voxis 模式」**（自动排除 `default`/`communications`/虚拟声卡/立体声混音，精准锁定物理耳机与物理麦克风硬件 `deviceId`，优先选用 `CABLE Input` 2ch 标准虚拟麦） → 点击 **「▶ 启动同声传译」**，直接打开微信或 WhatsApp 打电话即可。
   - *(备选：若不想全局切换电脑声卡，也可按 `Win + R` → `ms-settings:apps-volume` 在 Windows 音量合成器里单独把微信的输出设为 `Hi-Fi Cable Input`、输入设为 `CABLE Output`。)*

## 3. 远程部署排坑记录

1. **阿里云 ECS 装 Python 大包慢**：从公网镜像拉 `numpy`/`cryptography` 等大包易被限速（曾耗时 30 分钟），在阿里云 ECS 上优先指定阿里云内网源 `http://mirrors.cloud.aliyuncs.com/pypi/simple/ --trusted-host mirrors.cloud.aliyuncs.com`。
2. **Windows OpenSSH 远程脚本防挂死**：避免在 PowerShell `@"..."@`（含 CRLF）内嵌多行 heredoc 与管道 `systemctl status ... | head`；改用本地构造 LF 脚本经 `stdin` 传给 `ssh root@host "python3 -"` 秒级返回不挂句柄。
3. **Gemini `native-audio` 模型模态强约束（`1007` 报错）**：`gemini-2.5-flash-native-audio-*` 原生音频模型**不支持** `response_modalities=["TEXT"]`（会报 `1007`）。即便在「只看中文字幕、不播中文语音（`play_audio=False`）」模式下，也必须传 `response_modalities=["AUDIO"]` + `output_audio_transcription=AudioTranscriptionConfig()`，服务端只下发 `output_transcription` 字幕文本、丢弃音频帧即可。
4. **`google-genai` `session.receive()` 单轮自动 `break` 坑**：官方 SDK 的 `async for resp in session.receive():` 在收到 `turn_complete` 后会自动 `break` 结束生成器！外层必须包裹 `while not closed:` 持续循环，否则说完第一句话整个连接就会退出重连。
5. **Windows Chromium WebAudio 静音与虚拟麦自测三坑**：
   - 切勿强制 `new AudioContext({ sampleRate: 16000 })` 接 `MediaStreamSource`（与 Windows 声卡原生 48kHz 不一致时易出全 0 静音），且经历 `getDisplayMedia` 弹窗后必须显式 `await audioCtx.resume()` 唤醒，在 JS 里从原生采样率线性降采样至 `16kHz`；
   - `getDisplayMedia` 的视频轨不要立刻 `stop()`（用 `2x2 @ 1fps` 保活至停止同传），否则部分 Chromium 版本会连带掐断系统音频内录；
   - 当英文语音输出选为 `CABLE Input` 虚拟麦时，声音只进虚拟管道不进本人耳机，前端副播放器（本地监听开关）必须显式绑定物理耳机 `listenOut` 的硬件 `deviceId`（不可用 `'default'`，否则全局默认切换开启时会灌回 `Hi-Fi Cable Input` 造成同传回环）。
   - **跨声卡时钟与回声消除（AEC）导致物理麦克风 0% 静音**：当系统默认扬声器切到 `Hi-Fi Cable Input`（默认 44.1kHz）而物理麦为 `Realtek`（48kHz）时，若浏览器用无 `sinkId` 的 `AudioContext` 采集且开启 `echoCancellation: true`，Chromium WebRTC AEC 跨驱动时钟失配会导致物理麦采集电平卡在 0%。解法：优先用 Chromium 原生 `MediaStreamTrackProcessor` 直接从硬件 `MediaStreamTrack` 读取音频帧（完全脱离输出时钟依赖），关闭虚拟路由场景下的 `echoCancellation`，并叠加 `2.2x` 麦克风增益与 `new AudioContext({ sinkId })` 直连目标设备。
   - **原生音频模型 `(Silence)` 静音坑与 `Hi-Fi Cable` 采样率对齐**：`gemini-2.5-flash-native-audio-*` 提示词中严禁写“请保持沉默”，且需声明“若对方说中文（如通话自测）直接用中文复述传达”，否则自测说中文时模型会输出 `(Silence)` 不发声；同时在 Windows 声音面板中需保持 `Hi-Fi Cable Input` 与 `Hi-Fi Cable Output` 采样率一致（统一为 `48000 Hz`）防止虚拟线爆音断字。
6. **Windows 10/11 COM 切换默认声卡与 `.bat` 单行长度坑**：
   - 旧版 Vista `IPolicyConfigVista`（`{568b9108-...}`）在 Win10/11 会报 `0x80040154`（未注册类），必须使用 Win10/11 `IPolicyConfig` IID `{F8679F50-850A-41CF-9C72-430F290290C8}` + CLSID `{870AF99C-171D-4F9E-AF0D-E63DF40C2BC9}`，并同时设置 `role = 0 (eConsole), 1 (eMultimedia), 2 (eCommunications)` 才能接管微信/WhatsApp 通话；
   - `SetConsoleCtrlHandler` 捕获窗口点 `X` 关闭事件时运行在系统新建信号线程，回调内必须先调 `CoInitializeEx(IntPtr.Zero, 0)` 初始化 COM 才能成功恢复声卡；
   - `cmd.exe` 单行命令硬上限为 `8191` 字符，内嵌 Base64 脚本的 `.bat` 严禁拼成单行超长 `-Command "..."`，应按 76 字符分行写为 `::B64:...` 注释行再由 PowerShell `Get-Content $env:BAT_SELF` 读取解码。

## 4. Gemini Live API 计费标准、免费额度与省钱铁律

系统当前使用的原生语音同传模型 `gemini-2.5-flash-native-audio-preview-12-2025` 官方计费与免费规则如下：

1. **官方单价（Paid Tier 按量计费，无月租）**：
   - **音频输入**：`3.00 USD / 100 万 Tokens`（折算率约 `25 ~ 32 Tokens/秒`，单路 1 小时约 `11.5 万 Tokens`，连静音流也会计入输入）；
   - **音频输出**：`12.00 USD / 100 万 Tokens`；
   - **文本输入 / 文本字幕输出**：输入 `0.50 USD / 100 万 Tokens`，输出 `2.00 USD / 100 万 Tokens`；
   - **实战双向通话成本**：双通道全开打满 **1 小时**外贸电话约消耗 **`1.5 ~ 1.7 USD`（约合人民币 `11 ~ 12 元/小时`，约 `0.2 元/分钟`）**。
2. **新账号两类免费额度区分**：
   - **Google AI Studio 永久免费层（Free Tier，免绑卡）**：`0 USD`，按天刷新免费配额，但限制并发连接数（约 3~5 路）与每日建连次数（约 20 次/天），适合开发调试与短通话测试，且免费层数据可能被 Google 用于模型改进；升级 Paid Tier 1 后不限日常通话且承诺业务语音不用于训练。
   - **Google Cloud（GCP）新注册 `300 USD`（90 天）试用赠金避坑**：GCP 新绑外币卡赠送的 `300 USD` 赠金**不能抵扣 Google AI Studio（`AIzaSy...` Key）账单**，但**可以抵扣 GCP 企业侧 Vertex AI 的 Gemini Live API** 及云服务器等 GCP 资源。
   - **Google AI Pro / Ultra 个人订阅自带每月 Gemini API 额度（可直接抵扣 `AIzaSy...` Key！）**：
     - **Google AI Pro**：每月赠送 **`10 USD`** Gemini API 额度；
     - **Google AI Ultra 5x（`99.99 USD/月`）**：每月赠送 **`40 USD`** Gemini API 额度（够双向同传打满约 **25 小时/月**）；
     - **Google AI Ultra 20x（`249.99 USD/月`）**：每月赠送 **`100 USD`** Gemini API 额度；
     - 每月赠送额度**未用完可按月滚存累加，单笔有效期 12 个月**。注意默认不会自动生效，需用订阅该会员的个人 `@gmail.com` 主号登录 `https://aistudio.google.com/`，在左侧菜单点击 **`Claim monthly credits`**，按引导绑定你的 API Key 所属项目并勾选 **`Auto-apply`**（首次激活结算资料可能需预充 `5 USD` 初始化），使 API Key 状态从 `Free` 变为 `Paid` 后即可直接抵扣并享受商业隐私保护（语音不用于训练）。**权限边界**：上述额度仅绑定在付款的**家庭组管理员主号**名下，**家庭组共享子号无法领取**（AI Studio 无入口）；子号可独立绑个人外币卡按量充值 `$5~$10`（账单与通话隐私与家庭组完全隔离），或用独立新 Gmail 领 GCP `$300`（90 天）通过 **Vertex AI**（创建服务账号授 `Vertex AI User` 角色导出 `.json` 密钥，且保持免费试用状态不点 `Upgrade` 则额度耗尽自动暂停 **0 扣费风险**）调用同等 Gemini Live 能力。
3. **省钱铁律**：通话一结束务必点击页面右上角 **`⏹ 停止`** 断开 WebSocket——因为实时音频流不断开时，静音帧仍会按 `~32 Tokens/秒` 持续计入音频输入（双路空挂 1 小时约 `0.69 USD` ≈ 5 元人民币）。
