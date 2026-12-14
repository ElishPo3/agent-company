param(
    [ValidateSet("all", "antigravity", "claude", "codex")]
    [string]$Target = "all",

    [ValidateSet("project", "global")]
    [string]$Scope = "project",

    [ValidateSet("full", "startup", "enterprise", "rescue")]
    [string]$Profile = "full",

    [string[]]$Packs = @(),

    [string[]]$Mcp = @(),

    [string]$ProjectPath = (Get-Location).Path,

    [switch]$WithHooks,

    [switch]$InitWorkspace
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$AdaptersDir = Join-Path $RepoRoot "adapters"
$ProfilesPath = Join-Path $RepoRoot "core\profiles.json"

function Copy-DirMerge {
    param([string]$Source, [string]$Dest)
    if (-not (Test-Path $Source)) { throw "Missing source: $Source" }
    New-Item -ItemType Directory -Force -Path $Dest | Out-Null
    Copy-Item -Path (Join-Path $Source "*") -Destination $Dest -Recurse -Force
}

function Copy-FilteredAgents {
    param([string]$SourceDir, [string]$DestDir, [string]$Extension, [object]$AllowedList)
    New-Item -ItemType Directory -Force -Path $DestDir | Out-Null
    Get-ChildItem -Path $SourceDir -Filter "*$Extension" | ForEach-Object {
        $base = $_.BaseName
        if ($AllowedList -eq "*" -or $AllowedList -contains $base) {
            Copy-Item $_.FullName (Join-Path $DestDir $_.Name) -Force
        }
    }
}

if (-not (Test-Path $AdaptersDir)) {
    python (Join-Path $RepoRoot "scripts\sync.py")
}

$profilesJson = Get-Content $ProfilesPath -Raw | ConvertFrom-Json
$allowedAgents = $profilesJson.$Profile.agents
$targets = if ($Target -eq "all") { @("antigravity", "claude", "codex") } else { @($Target) }

foreach ($t in $targets) {
    switch ($t) {
        "antigravity" {
            $src = Join-Path $AdaptersDir "antigravity"
            $dest = if ($Scope -eq "global") { Join-Path $HOME ".gemini\config\plugins\agent-company" } else { Join-Path $ProjectPath ".agents\plugins\agent-company" }
            New-Item -ItemType Directory -Force -Path $dest | Out-Null
            Copy-Item (Join-Path $src "plugin.json") (Join-Path $dest "plugin.json") -Force
            Copy-DirMerge -Source (Join-Path $src "rules") -Dest (Join-Path $dest "rules")
            Copy-DirMerge -Source (Join-Path $src "skills") -Dest (Join-Path $dest "skills")
            if (Test-Path (Join-Path $src "assets")) { Copy-DirMerge -Source (Join-Path $src "assets") -Dest (Join-Path $dest "assets") }
            Copy-FilteredAgents -SourceDir (Join-Path $src "agents") -DestDir (Join-Path $dest "agents") -Extension ".md" -AllowedList $allowedAgents
            if ($WithHooks -and (Test-Path (Join-Path $src "hooks.json"))) {
                Copy-Item (Join-Path $src "hooks.json") (Join-Path $dest "hooks.json") -Force
                Copy-DirMerge -Source (Join-Path $src "hooks") -Dest (Join-Path $dest "hooks")
            }
            foreach ($pack in $Packs) {
                $packAg = Join-Path $AdaptersDir "packs\$pack\antigravity"
                if (-not (Test-Path $packAg)) { throw "Unknown pack: $pack" }
                if (Test-Path (Join-Path $packAg "agents")) { Copy-DirMerge -Source (Join-Path $packAg "agents") -Dest (Join-Path $dest "agents") }
                if (Test-Path (Join-Path $packAg "skills")) { Copy-DirMerge -Source (Join-Path $packAg "skills") -Dest (Join-Path $dest "skills") }
            }
            Write-Host "[Antigravity] Installed ($Scope, profile=$Profile) -> $dest"
        }
        "claude" {
            $src = Join-Path $AdaptersDir "claude"
            $claudeBase = if ($Scope -eq "global") { Join-Path $HOME ".claude" } else { Join-Path $ProjectPath ".claude" }
            Copy-FilteredAgents -SourceDir (Join-Path $src ".claude\agents") -DestDir (Join-Path $claudeBase "agents") -Extension ".md" -AllowedList $allowedAgents
            Copy-DirMerge -Source (Join-Path $src ".claude\skills") -Dest (Join-Path $claudeBase "skills")
            if ($WithHooks -and $Scope -eq "project") {
                Copy-DirMerge -Source (Join-Path $src ".claude\hooks") -Dest (Join-Path $claudeBase "hooks")
                $settingsDest = Join-Path $claudeBase "settings.json"
                if (-not (Test-Path $settingsDest)) { Copy-Item (Join-Path $src ".claude\settings.json") $settingsDest }
            }
            if ($Scope -eq "project") {
                Copy-DirMerge -Source (Join-Path $src ".claude-plugin") -Dest (Join-Path $ProjectPath ".claude-plugin")
                $claudeMdDest = Join-Path $ProjectPath "CLAUDE.md"
                if (-not (Test-Path $claudeMdDest)) { Copy-Item (Join-Path $src "CLAUDE.md") $claudeMdDest }
            }
            foreach ($pack in $Packs) {
                $packCl = Join-Path $AdaptersDir "packs\$pack\claude\.claude"
                if (-not (Test-Path $packCl)) { throw "Unknown pack: $pack" }
                if (Test-Path (Join-Path $packCl "agents")) { Copy-DirMerge -Source (Join-Path $packCl "agents") -Dest (Join-Path $claudeBase "agents") }
                if (Test-Path (Join-Path $packCl "skills")) { Copy-DirMerge -Source (Join-Path $packCl "skills") -Dest (Join-Path $claudeBase "skills") }
            }
            Write-Host "[Claude Code] Installed ($Scope, profile=$Profile) -> $claudeBase"
        }
        "codex" {
            $src = Join-Path $AdaptersDir "codex"
            $codexBase = if ($Scope -eq "global") { Join-Path $HOME ".codex" } else { Join-Path $ProjectPath ".codex" }
            $skillsDest = if ($Scope -eq "global") { Join-Path $HOME ".agents\skills" } else { Join-Path $ProjectPath ".agents\skills" }
            Copy-FilteredAgents -SourceDir (Join-Path $src ".codex\agents") -DestDir (Join-Path $codexBase "agents") -Extension ".toml" -AllowedList $allowedAgents
            Copy-DirMerge -Source (Join-Path $src ".agents\skills") -Dest $skillsDest
            $cfgDest = Join-Path $codexBase "config.toml"
            if (-not (Test-Path $cfgDest)) { Copy-Item (Join-Path $src ".codex\config.toml") $cfgDest }
            if ($Scope -eq "project") {
                $agentsMdDest = Join-Path $ProjectPath "AGENTS.md"
                if (-not (Test-Path $agentsMdDest)) { Copy-Item (Join-Path $src "AGENTS.md") $agentsMdDest }
            }
            foreach ($pack in $Packs) {
                $packCx = Join-Path $AdaptersDir "packs\$pack\codex"
                if (-not (Test-Path $packCx)) { throw "Unknown pack: $pack" }
                if (Test-Path (Join-Path $packCx ".codex\agents")) { Copy-DirMerge -Source (Join-Path $packCx ".codex\agents") -Dest (Join-Path $codexBase "agents") }
                if (Test-Path (Join-Path $packCx ".agents\skills")) { Copy-DirMerge -Source (Join-Path $packCx ".agents\skills") -Dest $skillsDest }
            }
            Write-Host "[Codex CLI] Installed ($Scope, profile=$Profile) -> $codexBase"
        }
    }
}

if ($Mcp.Count -gt 0 -and $Scope -eq "project") {
    $merged = @{ mcpServers = @{} }
    foreach ($m in $Mcp) {
        $presetFile = Join-Path $RepoRoot "presets\mcp\$m.json"
        if (-not (Test-Path $presetFile)) { throw "Unknown MCP preset: $m" }
        $parsed = Get-Content $presetFile -Raw | ConvertFrom-Json
        $parsed.mcpServers.PSObject.Properties | ForEach-Object { $merged.mcpServers[$_.Name] = $_.Value }
    }
    $mcpOut = Join-Path $ProjectPath ".mcp.json"
    if (-not (Test-Path $mcpOut)) {
        $merged | ConvertTo-Json -Depth 10 | Set-Content $mcpOut -Encoding UTF8
        Write-Host "[MCP] Wrote presets ($($Mcp -join ', ')) -> $mcpOut"
    } else {
        Write-Host "[MCP] Kept existing $mcpOut"
    }
}

if ($InitWorkspace) {
    python (Join-Path $RepoRoot "scripts\company.py") init --project $ProjectPath
}
