# Install personal-kb global Skill & Rule for Antigravity on any Windows machine
$kbRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$cfgRoot = Join-Path $env:USERPROFILE ".gemini\config"
$skillDir = Join-Path $cfgRoot "skills\personal-kb"
$ruleDir = Join-Path $cfgRoot "rules"

New-Item -ItemType Directory -Force -Path $skillDir | Out-Null
New-Item -ItemType Directory -Force -Path $ruleDir | Out-Null

Copy-Item -Force (Join-Path $kbRoot "setup\SKILL.md") (Join-Path $skillDir "SKILL.md")
Copy-Item -Force (Join-Path $kbRoot "setup\personal-kb.rule.md") (Join-Path $ruleDir "personal-kb.md")

py -3 (Join-Path $kbRoot "scripts\kb_manager.py") rebuild
Write-Host "Installed personal-kb Skill & Rule successfully for $kbRoot" -ForegroundColor Green
