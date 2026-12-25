# 个人知识库自动闭环规则（personal-kb）

1. **问前先查**：用户询问技术排障、运维、外贸独立站/社媒、硬件工具或项目架构等可能沉淀过的问题时，先查 `D:\personal-kb\INDEX.md` 或运行 `py -3 D:\personal-kb\scripts\kb_manager.py search "<关键词>"`，优先参考已有方案。
2. **答后智能合并沉淀**：每次对话解决完有长期复用价值的问题后（跳过闲聊和一次性百科问答），遵循全局 skill `personal-kb`：
   - **先查重，再更新**：若已有同主题文档，直接读取并**修订/合并**（用更好的新方案替换旧方案或分场景整合），绝不生成冗余重复文件；
   - **自动分类**：按 `01-company` / `02-foreign-trade` / `03-personal` / `04-other` 归档；
   - **不脱敏**：保留完整真实细节；
   - **自动建索引并推送**：运行 `py -3 D:\personal-kb\scripts\kb_manager.py sync --push --message "kb: ..."` 同步至个人 GitHub 私有仓库 `hylxj/personal-kb`（绝不推公司 140 厂库）。
