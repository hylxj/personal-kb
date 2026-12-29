---
name: personal-kb
description: 维护并检索用户的个人知识库（D:\personal-kb，同步至个人 GitHub 私有仓库 hylxj/personal-kb）。当用户遇到技术/运维/外贸/工具排查问题时先查库参考；每次对话解决有复用价值的问题后，自动查重、合并修订旧方案（绝不冗余新建）、重建索引并推送至个人 GitHub。
---

# Personal Knowledge Base (`personal-kb`)

- **本地路径**：`D:\personal-kb`
- **远程仓库**：`https://github.com/hylxj/personal-kb.git`（仅推个人 GitHub，禁止关联或推到 140 厂库）
- **优先检索/写入方式**：已注册 MCP 工具 `kb_search` / `kb_index` / `kb_read` / `kb_upsert` / `kb_sync`；若当前会话未加载 MCP，可回退命令行 `py -3 D:\personal-kb\scripts\kb_manager.py`。

## 1. 四大分类（自动归类）

| 目录 | 归类范围 |
| :--- | :--- |
| `01-company/` | 公司项目：YIMS/LCP 平台、压铸排班与日报、数据采集网关、车间产线硬件/扫码枪、MySQL/StarRocks/Mongo 排障、工业智能体、内网服务器运维等 |
| `02-foreign-trade/` | 外贸相关：独立站建站与 Google SEO/GSC、Facebook/WhatsApp 养号与防封、阿里云域名备案、发电机出口与外贸社媒获客等 |
| `03-personal/` | 个人沉淀：个人软件项目、浏览器/系统工具排障、通用 AI 工具/模型/视频提示词工作流、个人效率与理财笔记等 |
| `04-other/` | 其它：跨领域或暂未归类的可复用知识 |

## 2. 问前先查（快速复用）

遇到排障、配置、外贸、开发等可复用问题时，先查知识库：
- MCP：`kb_search(query="关键词")` / `kb_read(path="...")`
- 命令行：`py -3 D:\personal-kb\scripts\kb_manager.py search "关键词"` 或阅读 `D:\personal-kb\INDEX.md`

命中相关卡片后，优先参考并结合最新情况作答。

## 3. 答后自动维护（智能合并修订，严禁冗余）

每次对话解决完**有复用价值**的问题后（排除纯闲聊、天气/简单百科问答），按以下流程维护知识库：

1. **先同步并查重**：`kb_sync()` / `kb_search(query="主题关键词")`（或命令行 `kb_manager.py sync` + `search`）。
2. **判断「合并修订」还是「新建」**：
   - **已有同主题文档**：必须先读取原文档，将新结论/新方案**直接融合、修正或覆盖过时的旧方案**（如有多种适用场景，在同一文档内分场景清晰列出），**严禁**新建 `xxx_v2.md` 或 `xxx_20261225.md` 这类冗余副本。
   - **尚无同主题文档**：在对应分类目录下新建语义化命名的 `.md`（英文/拼音短横线命名），带完整 YAML Frontmatter（`title / category / tags / summary / updated / sources`）。
3. **保留真实细节**：此仓库为个人私有库，按用户要求**无需脱敏**，保留完整可复用的命令、配置与结论。
4. **重建索引并推送个人 GitHub**：`kb_upsert(..., push=true)` 或：
   ```powershell
   py -3 D:\personal-kb\scripts\kb_manager.py sync --push --message "kb: <简短变更说明>"
   ```
