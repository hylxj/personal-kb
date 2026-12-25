# Personal Knowledge Base (`personal-kb`)

个人长期知识沉淀仓库，支持 **Antigravity（公司 + 家里）、Cursor、DeepSeek（Cherry Studio）与 Obsidian** 跨端共享与实时更新。

## 目录分类

| 目录 | 分类说明 |
| :--- | :--- |
| `01-company/` | 公司项目：YIMS/LCP 平台、压铸排班与日报、采集网关、数据库排查、工业智能体、服务器运维等 |
| `02-foreign-trade/` | 外贸相关：独立站建设与 Google SEO/GSC、Facebook/WhatsApp 养号与防封、发电机出口业务等 |
| `03-personal/` | 个人沉淀：软硬件工具排查（如扫码枪、浏览器插件）、AI 工具/提示词、个人开发与学习笔记等 |
| `04-other/` | 其它：暂未归类或跨领域通用参考 |

## 维护原则（防冗余、持续演进）

1. **先查后写**：新增任何知识前，先查 `INDEX.md` 或调用 `kb_search`。
2. **同主题合并修订**：遇到同一问题的更好方案或修正，**直接更新原文档**（修正旧方案或补充场景对比），绝不生成重复副本。
3. **自动索引与同步**：每次更新自动重建 `INDEX.md` 与本地 SQLite 全文索引（`.kb_index.db`），并实时同步至个人 GitHub 私有仓库。

## 跨设备 / 跨工具接入

详见 [setup/README.md](setup/README.md)。
