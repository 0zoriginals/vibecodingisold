# validate-plugin-fresh-install.ps1 — Clean-room plugin smoke test (Windows).
#
# Windows / PowerShell counterpart of validate-plugin-fresh-install.sh.
# Copies plugins/vibecodingisold/ into a temp directory, runs the plugin's own
# smoke-test.ps1 from that copy, and asserts a 0/0 result.
#
# Exit codes:
#   0  fresh install passes smoke (0 errors, 0 warnings)
#   1  fresh install reports any error or warning
#   2  invariant failure (plugin source missing, copy failed)

$ErrorActionPreference = "Stop"

$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$PluginSrc = Join-Path $RepoRoot "plugins\vibecodingisold"

if (-not (Test-Path -PathType Container $PluginSrc)) {
    Write-Error "ERROR: plugin source not found at $PluginSrc"
    exit 2
}
$PluginSmoke = Join-Path $PluginSrc "scripts\smoke-test.ps1"
if (-not (Test-Path -PathType Leaf $PluginSmoke)) {
    Write-Error "ERROR: plugin smoke-test.ps1 not found at $PluginSmoke"
    exit 2
}

$TmpRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("vci-fresh-install-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $TmpRoot | Out-Null
$TmpPlugin = Join-Path $TmpRoot "vibecodingisold"
New-Item -ItemType Directory -Path $TmpPlugin | Out-Null

Write-Host "Fresh-install plugin smoke test"
Write-Host "==============================="
Write-Host "Source: $PluginSrc"
Write-Host "Target: $TmpPlugin"
Write-Host ""

try {
    foreach ($entry in @(".claude-plugin", "commands", "core", "scripts", "skills")) {
        $src = Join-Path $PluginSrc $entry
        if (Test-Path $src) {
            Copy-Item -Path $src -Destination $TmpPlugin -Recurse -Force
        }
    }
    Get-ChildItem -Path $PluginSrc -File | ForEach-Object {
        Copy-Item -Path $_.FullName -Destination $TmpPlugin -Force
    }

    Write-Host "Plugin copied. Running smoke test..."
    Write-Host ""

    $OutputFile = Join-Path $TmpRoot "smoke-output.txt"
    $TmpSmoke = Join-Path $TmpPlugin "scripts\smoke-test.ps1"
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $TmpSmoke 2>&1 | Tee-Object -FilePath $OutputFile
    $SmokeExit = $LASTEXITCODE
    if ($null -eq $SmokeExit) { $SmokeExit = 0 }

    if ($SmokeExit -ne 0) {
        Write-Host ""
        Write-Host "FAIL: smoke-test exited $SmokeExit inside the fresh install."
        exit 1
    }

    $SummaryLine = Get-Content $OutputFile | Where-Object { $_ -match "^Summary:" } | Select-Object -Last 1
    if ([string]::IsNullOrWhiteSpace($SummaryLine)) {
        Write-Host ""
        Write-Host "FAIL: could not find 'Summary:' line in smoke output."
        exit 1
    }

    if ($SummaryLine -match "^Summary:\s*(\d+)\s*errors,\s*(\d+)\s*warnings") {
        $ErrorCount = [int]$Matches[1]
        $WarnCount = [int]$Matches[2]
    } else {
        Write-Host "FAIL: 'Summary:' line did not match expected pattern: $SummaryLine"
        exit 1
    }

    Write-Host ""
    Write-Host ("Fresh-install summary: {0} errors, {1} warnings." -f $ErrorCount, $WarnCount)
    if ($ErrorCount -ne 0 -or $WarnCount -ne 0) {
        Write-Host "FAIL: fresh install must produce 0 errors and 0 warnings."
        exit 1
    }
    Write-Host "Fresh install passed (0 errors, 0 warnings)."
    exit 0
}
finally {
    if (Test-Path $TmpRoot) {
        Remove-Item -Path $TmpRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
}
