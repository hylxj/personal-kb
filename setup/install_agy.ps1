# Install personal-kb global Skill, Always-On Rule & MCP Server for Antigravity on any Windows machine
$ErrorActionPreference = "Stop"
$kbRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$cfgRoot = Join-Path $env:USERPROFILE ".gemini\config"
$skillDir = Join-Path $cfgRoot "skills\personal-kb"
$ruleDir = Join-Path $cfgRoot "rules"
$mcpPath = Join-Path $cfgRoot "mcp_config.json"

New-Item -ItemType Directory -Force -Path $skillDir | Out-Null
New-Item -ItemType Directory -Force -Path $ruleDir | Out-Null

Copy-Item -Force (Join-Path $kbRoot "setup\SKILL.md") (Join-Path $skillDir "SKILL.md")
Copy-Item -Force (Join-Path $kbRoot "setup\personal-kb.rule.md") (Join-Path $ruleDir "personal-kb.md")

# Merge personal-kb stdio MCP server into ~/.gemini/config/mcp_config.json without clobbering other servers
$mcpScript = Join-Path $kbRoot "scripts\kb_mcp_server.py"
py -3 -c @"
import json, pathlib, sys
p = pathlib.Path(sys.argv[1])
script = sys.argv[2]
data = {}
if p.exists():
    raw = p.read_text(encoding='utf-8').strip()
    if raw:
        data = json.loads(raw)
servers = data.setdefault('mcpServers', {})
servers['personal-kb'] = {'command': 'py', 'args': ['-3', script], 'env': {'PYTHONUTF8': '1'}}
p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
"@ $mcpPath $mcpScript

py -3 (Join-Path $kbRoot "scripts\kb_manager.py") rebuild
Write-Host "Installed personal-kb Skill, Rule & MCP successfully for $kbRoot" -ForegroundColor Green
