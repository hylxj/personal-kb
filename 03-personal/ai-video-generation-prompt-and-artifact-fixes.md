---
title: AI 视频生成（Veo 3 / 图生视频）提示词工程与穿帮修复实战
category: 03-personal
tags: [Veo3, Gemini, GoogleFlow, AI视频, PromptEngineering, 穿帮修复, 后期精剪]
summary: 总结 Google Veo 3 / 图生视频在商业写实与工业大片中的工具选型、垫图规范、高成功率提示词防穿帮规则，以及零消耗额度的后期手术修补方案。
updated: 2026-12-31
sources: [4981a57c-6e9c-4a55-a142-31cda6a6d6c7, 62c90d12-e275-4026-847c-a0333d1b990b]
---

## 1. 工具选型与生成铁律

- **Google Flow**（`labs.google/fx/tools/flow`）：首选，原生支持 `9:16` 竖屏、`Frames to Video`（首帧垫图）与 Veo 3 原生音效，无中文水印。
- **Gemini 网页版生成视频防错模式**：在对话中点击图片卡片右上角 `... → 生成视频` 只会出无声 GIF 动图；必须切入专门的 **`描述视频` + `10 秒` + `纵向 9:16` + `视频`** 模式。若内置生图 `gemini-nano-banana-3` 报 `HTTP 503 No capacity available`，可改为 **2 张一组错峰**或由已登录的 `gemini.google.com/app` 网页端接力生成。
- **铁律 1 — 一条镜头一个新对话**：绝不在同一个 Gemini 对话框连续生成或要求「重新生成/改一下」，否则会丢掉原首帧图（换台机器）、触发「延长视频」或把上一条失败毛病带入；必须新建干净对话、重传首帧图后再提交提示词。
- **铁律 2 — Gemini 网页点下载无反应 & 假卡死排查**：先播放视频，鼠标放画面上按 **`Shift + 右键` →「将视频另存为…」**；若页面“正在生成”消失变成空白+停止键、既无报错也无额度提示，多为前端进度轮询断流，去左侧「媒体库」往往已渲染完成；签名链接过期则 `F5` 刷新或从媒体库重进。

## 2. 首帧垫图（Image-to-Video）规范

1. **干净无字**：剔除带中文贴纸、二维码、水印或杂乱人影的图；
2. **预先裁成 9:16 竖屏**：避免模型自动居中裁切掉关键细节；
3. **光影对齐**：换场景需明写 `Place ONLY this exact <subject> — completely replace the indoor warehouse background with <new night environment>`；
4. **跨段无缝续接**：无损截取第 1 段最后 1 帧作为第 2 段首帧图，机位与环境 100% 连续；
5. **先质检首帧比例**：道具比例失真必须重画首帧再进图生视频。

## 3. 高成功率提示词防穿帮规则

| 常见穿帮现象 | 根因 | 已验证的防坑写法 |
| :--- | :--- | :--- |
| **凭空出现乱码文字/水印** | 未禁画面文字或让 AI 画动态数字 | 末尾必加 `No on-screen text, no subtitles, no watermarks`；读数/字幕留后期叠 |
| **角落多出三脚架和手机** | 写了 `smartphone on a tripod` | 改写 `completely static fixed security-camera perspective, zero camera movement` + `strictly no tripod, no phone, no camera equipment` |
| **关门后冒黑烟 / 末尾乱加戏** | 时长过长 + 写了 `exhaust / heat shimmer` | 动作 6s 内只生成 **8 秒**；删 `exhaust` 词；加 `Clean clear sky the ENTIRE time. Strictly NO smoke, NO black exhaust, NO white vapor` |
| **前景道具拉远倒塌/融化** | 物体孤立摆中央 | 写明固定在钢柱/拖车架侧面，让镜头直接向前飞越使其自然划出画底 |
| **航拍末尾凭空刷出假人** | 要求工人转身竖大拇指 | 航拍不强加摆拍；写 `Every worker stays focused on work — NO one looks at the camera, NO posing, NO people appearing out of nowhere` |
| **断电不够震撼 / 像微缩模型 / 窗户仍亮灯** | 写黄昏导致天仍亮；模型对否定词 `no lights` 不敏感 | 断电必写 `pitch-black midnight sky`；**用正向物理状态替代否定句**（写 `every window snaps into solid pitch-black dark glass, string lights turn completely dead and black`）；拉开三段尺度（仰拍 → 穿门推入 → 航拍） |
| **大物体进场时原主体突然消失/偷偷跳切** | 原主体堵在 9:16 画面正中，新物体（如直升机）没空间降落导致模型偷切机位 | 明确写死 **EXACT SPATIAL LAYOUT**（如主体固定 `LEFT THIRD`，留空 `CENTER & RIGHT` 给进场物体）+ **`SINGLE CONTINUOUS UNBROKEN TAKE, ZERO scene cuts`** |
| **出现老式拉闸打火花** | 未约束自动化交互 | 明确 `NO human hands, NO manual switches, NO sparks, completely unattended automatic operation` |
| **排气管防雨铁盖被崩飞上天** | 写了 `rain-flapper cap pops open` | 模型会字面理解成铁盖像瓶塞一样飞出去；**删掉活动盖子**，用固定敞口 30cm 短波纹直排管 + `NO lid flying off` |
| **室内冷启动排气管炸出“蘑菇云”** | 室内复杂钢构天花板无天空背景与风向锚点 | AI 不会在室内合理散烟；冷启动冲黑烟**必须配户外阳光/阴天浅色天空留白背景**（40% 上方空域）顺风散淡 |
| **手部连续做两步操作时“捏空气/按钮消失”** | 1.5s 内要求先拧钥匙再按绿钮 | **1 个片段只做 1 个精细手部动作**：首帧图就让钥匙处于 `ON` 位，提示词只写用右食指正中直按绿钮（禁碰钥匙和红急停） |
| **绕机拐弯 90° 或大跨度走近导致部件融化漂移** | 从侧面硬拐未露出的水箱正面，或从 3m 一口气贴到 40cm | 严禁让 AI 脑补未露出的 90° 盲区；改用**正面首帧硬切机位**；远景稳拍保持 ~2m 仅微推 30cm，加 `STRICT GEOMETRY LOCK` 锁死空滤桶与排气管分离 |
| **工业机械动作（如制砖机）侧向穿模/逆向摔砖** | 无图直出文生或尾帧右侧留有空隙，AI 错画侧向传送带+铁栏杆 | **先出“物理直线几何”首帧图**：明确 `inline front-discharge pallet brick press`、模具正下方托板直连正前方同一条直线钢滚筒轨道、`ZERO sideways barrier / ZERO height drop`，目视验真后再转图生视频，最后对过慢出砖段做 `1.7x` 变速不变调提节奏 |
| **室内冷启动被白墙/顶灯照成“冒白烟”** | 室内强顶灯把 `grey exhaust` 照透 | 室内静音箱改为洁净无烟（`clean near-smokeless modern exhaust, NO white steam`）；需浓黑烟柱的户外开架机强制写 `DENSE DARK CHARCOAL-BLACK diesel smoke, NEVER white steam` |

## 4. 零额度后期“手术级”去穿帮技巧

1. **精准截断法**：逐帧抽图 + 逐秒测音量，在穿帮帧之前直接截出（如 15s 片 8.9s 冒烟但 0~7.6s 完美，直接切在 `7.5s`）。
2. **双版择优拼合法**：取 v1 完美前半段 + v2 完美后半段拼出零穿帮精华。
3. **1.16× 推近双机位切镜**：切掉中段 2 秒穿帮后，后半段做 `1.16×` 裁切推近模拟双机位切换。
4. **闪白转场掩盖衔接瑕疵**：复电亮灯瞬间用闪白切入满光稳定帧。
5. **20–25 秒高定剪辑公式**：禁用推销口吻，用深沉电影旁白（如 MiniMax `English_Trustworthy_Man`）全片 5 句短金句 + `66Hz→26Hz` 低频 Sub-Bass 声效 + 前 80% 零贴片框、末尾 ≤4 秒极简品牌落版。

## 5. 真人探厂与 3D 工业拆解大片最优工程配方（2026-12 实战验证）

- **真人探厂「零穿帮 + 多语种复用」公式（方案 A）**：摒弃站桩念稿，改为**动作驱动**（推门、拍钢底座、手指白色双机滤、开关静音箱对比分贝），提示词写死 `keeps mouth naturally closed and does NOT speak` 与 `rigid geometry with zero morphing`，后段无缝混剪 4K 真实试机镜头，并叠加**英文工程师画外音 + 20% 现场车间原声**——同一套动作原片可 1 分钟一键切换英/法/西/阿/中 5 国旁白。
- **3D 工业拆解终极路线（V3 黑金混成流 > 纯代码建模）**：
  - *踩坑教训*：用 Blender Python 代码（`bmesh`）手搓模型即使开 EEVEE Next 也易呈“积木玩具感”，且网上免费 CAD 95% 为缺内部活塞/细密铜丝的空心壳子；
  - *最优解*：**AI 负责百万级 CG 视觉奇观**（统一 `#040508` 曜石黑暗棚 + 阳极氧化钛黑/烟熏蓝宝石剖切 + 冰川青×香槟金双色追光 + 上下留 ≥25% 纯黑净空区 + 等离子光刃/热失控火花，严禁画面出现文字）**+ Remotion 负责外层工业数据包装**（思源宋体无框排版 + 严格符合 $P=I^2R$ 的实时温升/三相正弦波形曲线 + 无版权 808 踩点纯器乐 BGM，避免纯静默断档）。

## 6. 实拍质感工业设备冷启动（去 AI 味）与口播/后期硬切规则

- **开口英文口播多镜统一**：每句台词精准控制在 **20 词以内**（7.5–8.5 秒从容说完不抢拍、不吞字），多镜统一锁定同一音色描述（如沉稳中国外贸工程师男中音）；后期 FFmpeg 用 `-14 LUFS` 统一响度、裁去首尾呼吸停顿，可输出「原生无广告 Reels 版」与「顶部磨砂 ERP 参数卡专业版」双版本。
- **反平庸冷启动「4 要素爆款公式」**（避免机器干站在大晴天原地冒烟）：
  1. **前 1.5s 事件触发器**：放满水杯 / 拧钥匙按绿钮 / 暴雨打铁壳 / 漆黑停电待机；
  2. **小物体微物理反馈**：水杯细密同心涟漪一滴不洒 / 透明柴油软管供油轻颤 / 水珠在振动的槽钢底座上弹跳（瞬间消除静态贴图感）；
  3. **强烈光影/天气反差**：暴雨湿反光 / 停电漆黑合闸突亮全场 / 户外强阳光阴影；
  4. **声音「起—落—变」三段层次**（并严禁 `turbine/whine` 等诱发吸尘器尖啸的词，改用 `deep, throaty, low-frequency 1500-RPM 6-cylinder diesel mechanical rumble`）。
- **两段 10 秒毫秒级硬切实战**：如「第 1 段特写食指按绿钮（`2.83s` 卡在 24V 马达哒哒即将起爆那一帧）」→ 硬切「第 2 段带同款立式控制箱的斜 45° 远景冲天黑烟柱（避开第 5 秒后二次冒烟）」，配 `40ms` 音频交叉淡入与 `85Hz` 柴油低频增强，若配参数卡首幕放底部水泥地避让顶部冲天黑烟。

## 7. ERP `/studio` 接入 Veo 视频生成的架构选型与避坑结论

- **严禁把个人/家庭子号 `gemini.google.com`（Ultra 网页态）放上云服务器跑无头自动化**：本地日常代理 IP 与云服务器机房 IP（如 `8.220.89.60`）异地双挂同一 Cookie + 无头浏览器指纹极易触发 Google 账号异常风控锁号（违反网页端 ToS），且 `__Secure-1PSIDTS` 高频轮换易断流、常驻 Chrome 还会挤爆 `4C8G` 服务器内存。
- **推荐双轨落地架构**：
  1. **零成本零风控接力（个人出精品空镜）**：`/studio` 生成标准防穿帮提示词与 `9:16` 首帧垫图 → 本地真实浏览器（已登录 Ultra 的 `Google Flow` / `Gemini`）生成下载至本地监听目录 → 自动走 `archive_videos_to_server.py`（SHA256 去重）秒传 `8.156.40.186:/opt/promo/storage/library/` 供 `/studio` 自动配音包装成片；
  2. **官方全自动 API（业务员后台直点）**：服务器走 `10808` 隧道直调官方 **Veo 3.1 API**（无免费层，按秒计费：`Veo 3.1 Lite` 约 `0.05 USD/秒`、8 秒约 `2.9 元`；`Veo 3.1 Fast` 约 `0.08~0.12 USD/秒`；`Veo 3.1 Standard` `0.40 USD/秒`；可用独立新号领 GCP `300 USD` 试用赠金走 Vertex AI 抵扣，与主力 Ultra 账号完全隔离）。
