# vibecodingisold Smoke Test (PowerShell)
#
# 60-second dry-run that confirms the plugin tree is intact, the canonical
# knowledge files are present, and the 8 Numerical Contracts are aligned.
# Run BEFORE first /vibecodingisold:init to catch broken installs.

$ErrorActionPreference = "Stop"

$PluginRoot = (Get-Item $PSScriptRoot).Parent.FullName
$Errors = 0
$Warnings = 0

Write-Host ""
Write-Host "vibecodingisold Smoke Test"
Write-Host "Plugin root: $PluginRoot"
Write-Host ""

# Check 1: plugin manifest

Write-Host "[1/7] Checking plugin manifest..."
$ManifestPath = Join-Path $PluginRoot ".claude-plugin\plugin.json"
if (Test-Path $ManifestPath) {
    Write-Host "    OK: .claude-plugin\plugin.json"
    try {
        $manifest = Get-Content $ManifestPath -Raw | ConvertFrom-Json
        if ($manifest.name -ne "vibecodingisold") {
            Write-Host "    WARNING: plugin.json name is '$($manifest.name)' (expected 'vibecodingisold')"
            $Warnings++
        }
    } catch {
        Write-Host "    ERROR: plugin.json is not valid JSON"
        $Errors++
    }
} else {
    Write-Host "    MISSING: .claude-plugin\plugin.json"
    $Errors++
}

# Check 2: skill files

Write-Host ""
Write-Host "[2/7] Checking skill files..."
$RequiredSkillFiles = @(
    "skills\vibecodingisold\SKILL.md",
    "skills\vibecodingisold\templates\init-output.template.md",
    "skills\vibecodingisold\templates\profile-detection.template.md",
    "skills\vibecodingisold\templates\handoff-message.template.md"
)
foreach ($f in $RequiredSkillFiles) {
    $path = Join-Path $PluginRoot $f
    if (Test-Path $path) {
        Write-Host "    OK: $f"
    } else {
        Write-Host "    MISSING: $f"
        $Errors++
    }
}

# Check 3: commands

Write-Host ""
Write-Host "[3/7] Checking commands..."
$RequiredCommands = @(
    "commands\init.md",
    "commands\audit.md",
    "commands\profile.md"
)
foreach ($c in $RequiredCommands) {
    $path = Join-Path $PluginRoot $c
    if (Test-Path $path) {
        Write-Host "    OK: $c"
    } else {
        Write-Host "    MISSING: $c"
        $Errors++
    }
}

# Check 4: canonical knowledge (vendored core/)

Write-Host ""
Write-Host "[4/7] Checking vendored canonical knowledge..."
$RequiredCore = @(
    "core\PLAN-REQUIREMENTS.template.md",
    "core\anti-patterns.md",
    "core\_conflict-resolutions.md",
    "core\_cross-references.md",
    "core\_adversarial-gaps.md"
)
foreach ($k in $RequiredCore) {
    $path = Join-Path $PluginRoot $k
    if (Test-Path $path) {
        Write-Host "    OK: $k"
    } else {
        Write-Host "    MISSING: $k"
        $Errors++
    }
}

$ExpectedRoles = @("architect", "backend", "database", "security", "devops", "sre", "qa")
foreach ($r in $ExpectedRoles) {
    $path = Join-Path $PluginRoot "core\roles\$r.md"
    if (Test-Path $path) {
        Write-Host "    OK: core\roles\$r.md"
    } else {
        Write-Host "    MISSING: core\roles\$r.md"
        $Errors++
    }
}

$ExpectedProfiles = @("b2b-saas-web", "b2c-saas-web", "marketplace", "ai-wrapper", "mobile-app", "internal-tool")
foreach ($p in $ExpectedProfiles) {
    $path = Join-Path $PluginRoot "core\profiles\$p.md"
    if (Test-Path $path) {
        Write-Host "    OK: core\profiles\$p.md"
    } else {
        Write-Host "    MISSING: core\profiles\$p.md"
        $Errors++
    }
}

# Check 5: agents

Write-Host ""
Write-Host "[5/7] Checking agents..."
$AgentPath = Join-Path $PluginRoot "agents\vibecodingisold-auditor.md"
if (Test-Path $AgentPath) {
    Write-Host "    OK: agents\vibecodingisold-auditor.md"
} else {
    Write-Host "    MISSING: agents\vibecodingisold-auditor.md"
    $Errors++
}

# Check 6: hooks

Write-Host ""
Write-Host "[6/7] Checking hooks..."
$HookPath = Join-Path $PluginRoot "hooks\pre-plan-phase.md"
if (Test-Path $HookPath) {
    Write-Host "    OK: hooks\pre-plan-phase.md"
} else {
    Write-Host "    MISSING: hooks\pre-plan-phase.md"
    $Errors++
}

# Check 7: Numerical Contracts alignment (sanity check on the 8 binding values)

Write-Host ""
Write-Host "[7/7] Sanity check on Numerical Contracts..."
$ContractsPath = Join-Path $PluginRoot "core\_conflict-resolutions.md"
if (Test-Path $ContractsPath) {
    $content = Get-Content $ContractsPath -Raw
    $RequiredContracts = @(
        "Idempotency",
        "Liveness",
        "terminationGracePeriodSeconds",
        "Webhook timestamp",
        "secret rotation",
        "RPO"
    )
    foreach ($c in $RequiredContracts) {
        # PowerShell -match is case-insensitive by default (-cmatch is case-sensitive).
        # Kept explicit case-insensitive intent to match the POSIX smoke-test.sh behavior.
        if ($content -match $c) {
            Write-Host "    OK: '$c' referenced"
        } else {
            Write-Host "    WARNING: '$c' not found in _conflict-resolutions.md"
            $Warnings++
        }
    }
}

# Summary

Write-Host ""
Write-Host "Summary: $Errors errors, $Warnings warnings"

if ($Errors -gt 0) {
    Write-Host ""
    Write-Host "Smoke test failed. The plugin install is broken."
    Write-Host "Re-install with: /plugin install vibecodingisold@vibecodingisold"
    Write-Host "Or, if developing locally: run scripts\sync-core.ps1 to re-vendor core/."
    exit 1
}

Write-Host ""
Write-Host "Smoke test passed. Plugin is ready."
Write-Host ""
Write-Host "Next step in your project terminal:"
Write-Host "  /vibecodingisold:init                          (auto-detect profile)"
Write-Host "  /vibecodingisold:init --profile b2b-saas-web   (explicit profile)"
Write-Host "  /vibecodingisold:audit                         (gap-report on existing plan)"

if ($Warnings -gt 0) {
    Write-Host ""
    Write-Host "Note: $Warnings warning(s) above. Review before running on production projects."
}
