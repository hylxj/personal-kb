---
title: MoneyPrinterTurbo / Promo Studio 视频生成智能体架构与部署运维指南
category: 03-personal
tags: [MoneyPrinterTurbo, PromoStudio, HyperFrames, HeyGen, MiniMax, SenseVoice, FFmpeg, Nginx, SSH隧道, DealerStory, 素材去重]
summary: 基于开源 MoneyPrinterTurbo 二次开发的 B2B 视频生成智能体（promo_agent）完整架构、四大制片引擎（含爆款经销商 4 拍爽剧）、素材库来源分类/标签/MD5 去重规范、HyperFrames 网页版式、音视频母带、HeyGen 隧道中转、SenseVoice 离线语音录入与低流量服务器部署避坑方案。
updated: 2026-12-31
sources: [4981a57c-6e9c-4a55-a142-31cda6a6d6c7, 62c90d12-e275-4026-847c-a0333d1b990b]
---

## 1. 核心架构与流水线设计

- **仓库定位**：个人 Fork 自 `MoneyPrinterTurbo`（分支 `feat/laodai-borrow`），核心模块为 `promo_agent/`。
- **核心改进（解决原版音画错位）**：采用 **TTS-First（先逐镜头配音拿真实时长 → 再裁切/对齐画面）**，彻底消除口播与画面错位。
- **9 步主流程**（`promo_agent/run.py`）：`ingest → storyboard → tts → media → render → assemble → qc → pack → variants`。
- **四大制片引擎**：
  1. **标准产品片引擎**：素材视觉打标 + DeepSeek 写分镜（强事实校验，绝不用 AI 生成产品本体）+ 多套工业视觉皮肤 + 多平台发布包。
  2. **高定品牌大片引擎**（`promo_agent/cinema_film.py`，`/studio/#/cinema`）：固化 5 幕电影结构（痛点断电 → 极简黑金 `5 SECONDS.` 过场 → 机组中控自启 → 复电高潮 → 末尾 ≤20% 极简品牌落版），内置亮度骤降/骤升自动踩点检测与防叠音校验。
  3. **原生无广告 Reels 工坊**（`promo_agent/native_reels.py`，`#/native-reels`）：纯本地 `ffmpeg` 渲染（0 AI 积分消耗），自动扫描发动机轰鸣音量峰值掐头去尾剪成 `8s/10s/12s/15s`、保留低频加厚引擎原声（`-14 LUFS`），支持白字黑描边 / 白底胶囊 / 0 文字 3 种风格与 6 套工业题材预设，产出「正文+首评置顶+行业群转发」零限流发布三件套。
  4. **爆款经销商 4 拍爽剧模板引擎**（`promo_agent/dealer_story.py`，`/studio/#/dealer-story`）：内置 6 大海外场景防翻车 Gemini 提示词生成器 + 多段上传/素材库混拼（起点/终点裁剪、跳过中间穿帮段、单段 `0.5x–2.5x` 变速不变调、拆段插补镜）+ 3 段递进底部安全区不重样英文字幕 + `+85Hz` 柴油低频增强，10 秒纯服务器 FFmpeg 一次输出「爆款字幕版 + 无字纯原生版 + 零限流发布三件套」。
- **公共素材库分类打标与「仅留最优版」去重规范**（`promo_agent/library_meta.py` + `storage/library_meta.json` + 全局规则 `C:\Users\huangyu\.gemini\config\rules\promo-library-sync.md`）：
  - 按来源分为 **`AI 生成（ai）` / `工厂实拍（real）` / `制作成片（finished）` / `其他（other）`**，支持多标签 `AND/OR` 筛选、空格多关键词组合搜及批量改类打标；
  - **入库与去重铁律**：多次生成只留最终验收最好的那一版（废稿与换装跑脸旧图严禁入库）；入库前比对 MD5 与同题材旧版，发现重复或被精剪替代的旧版统一安全移出至 `/opt/promo/storage/_dedup_archive_YYYYMMDD/`（保证线上素材库 `MD5 重复 = 0`）。
- **智能体闭环能力**：
  - **配音实测 → 自动控时**：前置语速校验（`readcheck`：英文 2.6–3.0 词/秒，中文 4.0–4.5 字/秒）；`do_tts` 后若超目标时长，先微调语速（上限 `1.22x`），仍超则回传各镜实测秒数给 DeepSeek 精简重配（最多 2 轮）。
  - **跨任务素材去重记忆**：`storage/library_usage.json` 与 `/var/tmp/used_clips_registry.json` 记账，优先推荐未用素材。
  - **视觉质检自愈**（`inspect.py`）：`is_dark_scene()` 对断电/夜景豁免黑场误报；检出 `text_covers_subject` 时自动切 `clean` 样式单镜头重渲。

## 2. HyperFrames 网页动效版式接入与排坑

- **定位**：接入开源 `HyperFrames`（固定 `0.10.22`，装于 `storage/tools/`）接管动态文字层（滑入大字、MOQ 对比卡、逐词点亮字幕），输出透明 PNG 序列由 FFmpeg 叠层；皮肤含 `factory_gold` / `blueprint` / `outage_alert`。
- **三大已验证排坑**：
  1. **防偷偷联网**：加 Node 断网闸 `promo_agent/webstyle/offline_guard.cjs` 实现对外 0 连接。
  2. **无头 Chrome 偶发卡死**：设环境变量 `HF_STATIC_DEDUP_VERIFY_PAGES=1`（单活动页）后 0 卡死，并保留看门狗自动回退内置版式。
  3. **Linux 服务器部署**：装 Node + `/usr/bin/google-chrome` + `ffprobe`；systemd `promo.service` 的 `MemoryMax` 提至 `6G` 防 OOM；Linux 下 `browser_path()` 避免探测 Windows 路径。

## 3. 音频母带、MiniMax 克隆与离线 ASR

- **4 项标准音频工艺**：① 整篇连续合成 TTS 消切镜断层；② 去黑场淡入改 `xfade` 动感转场 + 切镜 Whoosh 音效；③ 保留 7%–10% 低通柔化现场车间底噪；④ **两遍线性响度标准化（Two-Pass `-14 LUFS` / `-1.5 dBFS`）**消除单遍 `loudnorm` 抽吸感。
- **MiniMax `speech-2.8-hd` 声音克隆踩坑**：
  - 订阅积分 Key（`sk-cp-...`）与按量付费 Key（`sk-api-...`）不可互换；
  - `2038: voice clone user forbidden` 需先完成个人实名认证；
  - `1008: insufficient balance`：克隆音色扣的是**账户钱包余额/代金券**，不扣订阅积分。
- **离线 ASR 与浏览器麦克风**：
  - 最佳 CPU 组合：`FunAudioLLM/SenseVoice-Small INT8`（228MB）+ `k2-fsa/sherpa-onnx`，4 核 CPU 热启动转写 **0.4 秒**、0 费用；
  - HTTP 禁麦克风解法：Nginx 配自签名 HTTPS 端口（如 `8771`，证书带 `IP:<SERVER_IP>` SAN）并放行安全组。

## 4. HeyGen 数字人 SSH SOCKS5 隧道与省钱结构

- **隧道方案**：国内机用 systemd 常驻 `promo-heygen-tunnel.service` 连海外机，仅监听本机 `127.0.0.1:10808`（公网 0 暴露），Python 装 `pysocks`，`config.toml` 配置 `socks5h://127.0.0.1:10808` 仅作用于 `heygen.py`。
- **性价比结构**：采用「头尾 8–10s HeyGen 实拍人像对口型（`type=image` 保留真实设备背景，约 $0.32）+ 中间 20s 纯设备/车间 B-Roll 快剪」。

## 5. 统一门户、20GB 省流优化与高频 Bug

- **双机统一架构**：国内主服（4C8G，端口 `8771` HTTPS）Nginx `auth_request` 统一 SSO 分流 `/`、`/erp/`、`/studio/`、`/kb/`；海外轻服（2C2G）负责独立站 + HeyGen 隧道出口 + AI 客服限流代理。
- **月 20GB 省流 4 层方案**：按需分页 + 后端生成 `≤360px` 缩略图（首屏省 **97.8%**）+ `/api/library/preview` 480p 前 25 秒预览缓存（省 **90.5%**）+ 7 天 `immutable` 强缓存。
- **高频 Bug**：子路径 `/studio` 视频 404 → `setVideoSrc()` 统一走 `apiUrl()`；Grid 缩略图被压扁 → 补 `grid-auto-rows: max-content; align-content: start;`；Linux `/tmp` 满 → 渲染临时目录切到数据盘。

## 6. 本地 RTX 4060 3D/Remotion 引擎与视频自动上云归档规范

- **本地 3D 自动化管线（`D:\Projects\dg-3d-studio\`）**：RTX 4060 (8GB) 运行 Blender 4.2.16（EEVEE Next `0.42~0.67s/帧`），通过 `world_to_camera_view` 逐帧导出 3D 零件屏幕坐标 `anchors.json` 给 **Remotion**（需调用本地 Chrome 防在线拉取内核卡死）叠加空间锁定发光标注线与实时波形曲线，配合 `numpy` 侧链压限音效合成。
- **视频自动上云留存铁律**（全局规则 `C:\Users\huangyu\.gemini\config\rules\promo-video-server-archive.md`）：本机新下载或新合成的 AI 原片与成片，均需改中文语义名并通过 `D:\Projects\dg-3d-studio\archive_videos_to_server.py` 按 **SHA256 去重**上传至 `8.156.40.186:/opt/promo/storage/library/` 对应分类目录（赋予 `promo:promo` 权限），同步在 `/studio/#/library` 可在线预览调用。
