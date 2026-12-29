---
title: AI 视频生成（Veo 3 / 图生视频）提示词工程与穿帮修复实战
category: 03-personal
tags: [Veo3, Gemini, GoogleFlow, AI视频, PromptEngineering, 穿帮修复, 后期精剪]
summary: 总结 Google Veo 3 / 图生视频在商业写实与工业大片中的工具选型、垫图规范、高成功率提示词防穿帮规则，以及零消耗额度的后期手术修补方案。
updated: 2026-12-29
sources: [4981a57c-6e9c-4a55-a142-31cda6a6d6c7, 62c90d12-e275-4026-847c-a0333d1b990b]
---

## 1. 工具选型与生成铁律

- **Google Flow**（`labs.google/fx/tools/flow`）：首选，原生支持 `9:16` 竖屏、`Frames to Video`（首帧垫图）与 Veo 3 原生音效，无中文水印。
- **Gemini 网页版生成视频防错模式**：在对话中点击图片卡片右上角 `... → 生成视频` 只会出无声 GIF 动图；必须切入专门的 **`描述视频` + `10 秒` + `纵向 9:16` + `视频`** 模式。若内置生图 `gemini-nano-banana-3` 报 `HTTP 503 No capacity available`，可改为 **2 张一组错峰**或由已登录的 `gemini.google.com/app` 网页端接力生成。
- **铁律 1 — 一条镜头一个新对话**：绝不在同一个 Gemini 对话框连续生成两条视频，否则触发「延长视频」或跨场景上下文串戏。
- **铁律 2 — Gemini 网页点下载无反应**：先播放视频，鼠标放画面上按 **`Shift + 右键` →「将视频另存为…」**；签名链接过期则 `F5` 刷新或从左侧「库」重进。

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
