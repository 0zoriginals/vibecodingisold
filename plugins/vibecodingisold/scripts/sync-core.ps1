# vibecodingisold Core Sync (PowerShell)
#
# Re-vendors the canonical core/ from the repo root into the plugin tree.
# Run after editing any file under repo-root/core/ to propagate changes
# into the plugin distribution. CI will fail if the two trees drift.

$ErrorActionPreference = "Stop"

$PluginCore = (Get-Item $PSScriptRoot).Parent.FullName + "\core"
$RepoRoot = (Get-Item $PSScriptRoot).Parent.Parent.Parent.FullName
$RepoCore = Join-Path $RepoRoot "core"

if (-not (Test-Path $RepoCore)) {
    Write-Host "ERROR: Repo-root core/ not found at $RepoCore"
    Write-Host "This script must be run from inside the vibecodingisold repo."
    exit 1
}

Write-Host "Syncing canonical core/"
Write-Host "  From: $RepoCore"
Write-Host "  To:   $PluginCore"
Write-Host ""

if (Test-Path $PluginCore) {
    Remove-Item -Recurse -Force $PluginCore
}
Copy-Item -Recurse -Force $RepoCore $PluginCore

$FileCount = (Get-ChildItem $PluginCore -Recurse -File).Count
Write-Host "Sync complete. $FileCount files vendored."
Write-Host ""
Write-Host "Next: commit the change with message 'chore: re-vendor core/ into plugin'"
