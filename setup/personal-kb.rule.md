---
trigger: always_on
description: 个人知识库（D:\personal-kb）问前检索与答后智能合并沉淀规则
---

# 个人知识库自动闭环规则（personal-kb）

1. **问前先查**：用户询问技术排障、运维、外贸独立站/社媒、硬件工具或项目架构等可能沉淀过的问题时，优先调用 `personal-kb` MCP 工具（`kb_search` / `kb_read` / `kb_index`），或运行 `py -3 D:\personal-kb\scripts\kb_manager.py search "<关键词>"` / 阅读 `D:\personal-kb\INDEX.md`，优先参考已有验证方案。
2. **答后智能合并沉淀**：每次对话解决完有长期复用价值的问题后（跳过闲聊和一次性百科问答），遵循全局 skill `personal-kb`：
   - **先查重，再更新**：若已有同主题文档，直接读取并**修订/合并**（用更好的新方案覆盖过时旧方案或分场景整合），绝不生成冗余重复文件；
   - **自动分类**：按 `01-company`（公司项目、产线/车间设备、内网运维）/ `02-foreign-trade`（外贸独立站、SEO、社媒获客与单证）/ `03-personal`（个人项目、通用 AI 工具与生活效率）/ `04-other` 归档；
   - **不脱敏**：按用户明确要求保留完整真实细节，方便跨电脑/在家/出差复用；
   - **自动建索引并推送**：调用 `kb_upsert(..., push=true)` 或运行 `py -3 D:\personal-kb\scripts\kb_manager.py sync --push --message "kb: ..."` 同步至个人 GitHub 私有仓库 `hylxj/personal-kb`（绝不推公司 140 厂库）。
