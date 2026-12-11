# Installs the Claude Code profile. Usage:
#   .\setup-claude.ps1 [-TargetRoot <dir>] [-SkipCodex]
param(
    [string]$TargetRoot = $env:USERPROFILE,
    [switch]$SkipCodex
)

$ErrorActionPreference = 'Stop'
$RepoRoot = $PSScriptRoot
$ProfileRoot = Join-Path $RepoRoot 'profiles/claude'
$AgentsSource = Join-Path $ProfileRoot 'agents'
$SkillsSource = Join-Path $ProfileRoot 'skills'

if (-not (Test-Path $AgentsSource) -or -not (Test-Path $SkillsSource)) {
    throw "Claude profile not found at $ProfileRoot"
}

$stamp = Get-Date -Format 'yyyyMMddHHmmssfff'
$copied = 0
$backedUp = 0

function Copy-WithBackup {
    param([string]$Source, [string]$Destination)
    $parent = Split-Path -Parent $Destination
    if (-not (Test-Path $parent)) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }
    if (Test-Path $Destination) {
        Copy-Item $Destination "$Destination.bak-$stamp" -Force
        $script:backedUp++
    }
    Copy-Item $Source $Destination -Force
    $script:copied++
}

$claudeAgents = Join-Path $TargetRoot '.claude/agents'
$claudeSkills = Join-Path $TargetRoot '.claude/skills'
New-Item -ItemType Directory -Path $claudeAgents -Force | Out-Null
New-Item -ItemType Directory -Path $claudeSkills -Force | Out-Null

Get-ChildItem $AgentsSource -Filter '*.md' -File | ForEach-Object {
    Copy-WithBackup $_.FullName (Join-Path $claudeAgents $_.Name)
}

$claudeSkillBackups = Join-Path $TargetRoot '.claude/backups/skills'
Get-ChildItem $SkillsSource -Directory | ForEach-Object {
    $destination = Join-Path $claudeSkills $_.Name
    if (Test-Path $destination) {
        $backupDir = Join-Path $claudeSkillBackups "$stamp/$($_.Name)"
        New-Item -ItemType Directory -Path (Split-Path -Parent $backupDir) -Force | Out-Null
        Move-Item $destination $backupDir -Force
        $script:backedUp++
    }
    Copy-Item $_.FullName $destination -Recurse -Force
    $script:copied++
}

if (-not $SkipCodex) {
    $codexSkills = Join-Path $TargetRoot '.codex/skills'
    New-Item -ItemType Directory -Path $codexSkills -Force | Out-Null
    $codexSkillBackups = Join-Path $TargetRoot '.codex/backups/skills'
    foreach ($name in @('pass-ui-design', 'pass-ui-review')) {
        $source = Join-Path $SkillsSource $name
        $destination = Join-Path $codexSkills $name
        if (Test-Path $destination) {
            $backupDir = Join-Path $codexSkillBackups "$stamp/$name"
            New-Item -ItemType Directory -Path (Split-Path -Parent $backupDir) -Force | Out-Null
            Move-Item $destination $backupDir -Force
            $script:backedUp++
        }
        Copy-Item $source $destination -Recurse -Force
        $script:copied++
    }
}

Write-Host "Installed $copied item(s) into $TargetRoot (backups: $backedUp)."
Write-Host "Restart Claude Code; for Codex, restart the agent session."
