# 跨设备 / 跨智能体接入指南

你的知识库底层是纯 Markdown + GitHub 私有仓库（`https://github.com/hylxj/personal-kb.git`），并提供一个零依赖 Python MCP Server（`scripts/kb_mcp_server.py`），可同时在以下工具中无缝读写：

---

## 1. 家里的 Antigravity（一键同步）

```powershell
# 1. 克隆仓库到 D:\personal-kb（或其他目录）
git clone https://github.com/hylxj/personal-kb.git D:\personal-kb

# 2. 运行一键安装脚本（配置全局 Skill、Rule 与 MCP）
powershell -ExecutionPolicy Bypass -File D:\personal-kb\setup\install_agy.ps1
```

## 2. Cursor / Windsurf / Claude Code

在 Cursor 设置 → **MCP Servers** 中新增一个 `stdio` 类型的 MCP 配置（JSON 示例）：

```json
{
  "mcpServers": {
    "personal-kb": {
      "command": "py",
      "args": ["-3", "D:\\personal-kb\\scripts\\kb_mcp_server.py"]
    }
  }
}
```

配置后，你在任意项目里打开 Cursor，都可以直接让它：
* 搜知识库：`先用 personal-kb 查一下我之前怎么解决的`
* 存/合并知识：`把这次排查方案合并更新到我的 personal-kb`

## 3. DeepSeek（通过 Cherry Studio / Chatbox 桌面端）

1. 在 Cherry Studio 设置 → **MCP 服务器** 中添加同一个 `stdio` 配置：
   * 命令：`py`
   * 参数：`-3 D:\personal-kb\scripts\kb_mcp_server.py`
2. 在对话中开启 `personal-kb` MCP 工具，DeepSeek 即可直接搜索与更新你的个人知识库。

## 4. 手机/平板阅读（Obsidian）

将本仓库同步到手机后，直接用 Obsidian 打开文件夹即可按分类、标签、双链阅读全部知识卡片。
