# Personal Knowledge Base Rules (`AGENTS.md`)

When working with the user's personal knowledge base (`D:\personal-kb` or via the `personal-kb` MCP tools):

1. **Search First**: Before solving recurring technical, operations, foreign-trade, or configuration issues, call `kb_search` (or check `INDEX.md`) to reuse proven past solutions.
2. **Merge & Revise — Never Duplicate**: Before saving any new knowledge, ALWAYS search for existing documents on the same topic.
   - If an existing document covers the same topic: read it first (`kb_read`), then **revise/merge** the improved solution into that same file (replacing outdated steps or structuring multiple solutions clearly by scenario). Never create redundant files like `topic_v2.md`.
   - Only create a new file when no existing document covers the topic.
3. **Auto-Categorization**:
   - `01-company`: Company projects (YIMS/LCP, die-casting, SCADA/gateway, DB diagnostics, industrial agents, server ops)
   - `02-foreign-trade`: Foreign trade (independent website, Google SEO/GSC, Meta/Facebook/WhatsApp, generator export)
   - `03-personal`: Personal tools, hardware troubleshooting, AI workflows/prompts, personal study
   - `04-other`: Uncategorized / general reusable references
4. **No Redaction Required**: This is the user's private GitHub repository (`github.com/hylxj/personal-kb`); preserve exact technical details unless the user asks otherwise.
5. **Sync**: Use `kb_upsert(..., push=true)` (or `kb_manager.py sync --push`) to automatically rebuild `INDEX.md`, update `.kb_index.db`, and push ONLY to `github.com/hylxj/personal-kb.git`.
