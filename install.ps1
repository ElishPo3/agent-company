param(
    [ValidateSet("all", "antigravity", "claude", "codex")]
    [string]$Target = "all",

    [ValidateSet("project", "global")]
    [string]$Scope = "project",

    [string]$ProjectPath = (Get-Location).Path,

    [switch]$InitWorkspace
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$AdaptersDir = Join-Path $RepoRoot "adapters"

function Copy-DirMerge {
    param([string]$Source, [string]$Dest)
    if (-not (Test-Path $Source)) { throw "Missing source: $Source" }
    New-Item -ItemType Directory -Force -Path $Dest | Out-Null
    Copy-Item -Path (Join-Path $Source "*") -Destination $Dest -Recurse -Force
}

if (-not (Test-Path $AdaptersDir)) {
    Write-Host "Adapters not built yet. Running python scripts/sync.py..."
    python (Join-Path $RepoRoot "scripts\sync.py")
}

$targets = if ($Target -eq "all") { @("antigravity", "claude", "codex") } else { @($Target) }

foreach ($t in $targets) {
    switch ($t) {
        "antigravity" {
            $src = Join-Path $AdaptersDir "antigravity"
            if ($Scope -eq "global") {
                $dest = Join-Path $HOME ".gemini\config\plugins\agent-company"
                Copy-DirMerge -Source $src -Dest $dest
                Write-Host "[Antigravity] Installed global plugin -> $dest"
            } else {
                $dest = Join-Path $ProjectPath ".agents\plugins\agent-company"
                Copy-DirMerge -Source $src -Dest $dest
                Write-Host "[Antigravity] Installed project plugin -> $dest"
            }
        }
        "claude" {
            $src = Join-Path $AdaptersDir "claude"
            if ($Scope -eq "global") {
                $destClaude = Join-Path $HOME ".claude"
                Copy-DirMerge -Source (Join-Path $src ".claude") -Dest $destClaude
                Write-Host "[Claude Code] Installed global agents & skills -> $destClaude"
            } else {
                Copy-DirMerge -Source (Join-Path $src ".claude") -Dest (Join-Path $ProjectPath ".claude")
                Copy-DirMerge -Source (Join-Path $src ".claude-plugin") -Dest (Join-Path $ProjectPath ".claude-plugin")
                $claudeMdDest = Join-Path $ProjectPath "CLAUDE.md"
                if (-not (Test-Path $claudeMdDest)) {
                    Copy-Item (Join-Path $src "CLAUDE.md") $claudeMdDest
                } else {
                    Write-Host "[Claude Code] Kept existing CLAUDE.md (check adapters/claude/CLAUDE.md to merge)."
                }
                Write-Host "[Claude Code] Installed project config -> $ProjectPath"
            }
        }
        "codex" {
            $src = Join-Path $AdaptersDir "codex"
            if ($Scope -eq "global") {
                $codexHome = Join-Path $HOME ".codex"
                $agentsSkillsHome = Join-Path $HOME ".agents\skills"
                Copy-DirMerge -Source (Join-Path $src ".codex\agents") -Dest (Join-Path $codexHome "agents")
                Copy-DirMerge -Source (Join-Path $src ".agents\skills") -Dest $agentsSkillsHome
                $cfgDest = Join-Path $codexHome "config.toml"
                if (-not (Test-Path $cfgDest)) {
                    Copy-Item (Join-Path $src ".codex\config.toml") $cfgDest
                } else {
                    Write-Host "[Codex CLI] Kept existing $cfgDest (ensure 'multi_agent = true' is enabled)."
                }
                Write-Host "[Codex CLI] Installed global agents & skills -> $codexHome"
            } else {
                Copy-DirMerge -Source (Join-Path $src ".codex\agents") -Dest (Join-Path $ProjectPath ".codex\agents")
                Copy-DirMerge -Source (Join-Path $src ".agents\skills") -Dest (Join-Path $ProjectPath ".agents\skills")
                $cfgDest = Join-Path $ProjectPath ".codex\config.toml"
                if (-not (Test-Path $cfgDest)) {
                    Copy-Item (Join-Path $src ".codex\config.toml") $cfgDest
                }
                $agentsMdDest = Join-Path $ProjectPath "AGENTS.md"
                if (-not (Test-Path $agentsMdDest)) {
                    Copy-Item (Join-Path $src "AGENTS.md") $agentsMdDest
                } else {
                    Write-Host "[Codex CLI] Kept existing AGENTS.md (check adapters/codex/AGENTS.md to merge)."
                }
                Write-Host "[Codex CLI] Installed project config -> $ProjectPath"
            }
        }
    }
}

if ($InitWorkspace) {
    $companyDest = Join-Path $ProjectPath ".company"
    if (-not (Test-Path $companyDest)) {
        Copy-DirMerge -Source (Join-Path $RepoRoot "templates\company-workspace") -Dest $companyDest
        Write-Host "[Workspace] Initialized .company/ state -> $companyDest"
    } else {
        Write-Host "[Workspace] .company/ already exists at $companyDest"
    }
}
