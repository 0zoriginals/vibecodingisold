# Placeholder Replacement — Pre-Launch Step

Before pushing to GitHub, replace the canonical placeholder token with your actual GitHub handle.

## Canonical token

- `YOUR-GH-HANDLE` — your GitHub username (e.g., `yusufcanoz`).

The full repo URL is constructed as `https://github.com/YOUR-GH-HANDLE/vibecodingisold` everywhere it appears, so a single token replacement is sufficient.

## Files affected

- `launch-posts/x-thread.md` (2 occurrences)
- `launch-posts/hn-launch.md` (3 occurrences)
- `launch-posts/reddit-r-saas.md` (2 occurrences)
- `launch-posts/reddit-r-claudeai.md` (2 occurrences)
- `launch-posts/reddit-r-indiehackers.md` (2 occurrences)

Total: 11 occurrences of `YOUR-GH-HANDLE` across 5 launch-post files.

## Replacement commands

### PowerShell (Windows)

```powershell
$handle = 'your-actual-handle'
Get-ChildItem -Path .\launch-posts -Filter *.md -File |
  Where-Object { $_.Name -ne '_PLACEHOLDER-REPLACEMENT.md' } |
  ForEach-Object {
    (Get-Content $_.FullName -Raw) -replace 'YOUR-GH-HANDLE', $handle |
      Set-Content -NoNewline $_.FullName -Encoding utf8
  }
```

### Bash / Linux / macOS / Git Bash

```bash
HANDLE='your-actual-handle'
find launch-posts -type f -name '*.md' ! -name '_PLACEHOLDER-REPLACEMENT.md' \
  -exec sed -i "s/YOUR-GH-HANDLE/${HANDLE}/g" {} +
```

(macOS BSD `sed`: replace `-i` with `-i ''`.)

## Verification

After replacement, confirm zero remaining placeholders:

```bash
grep -rn 'YOUR-GH-HANDLE' launch-posts/ || echo 'OK — no placeholders left'
```

PowerShell equivalent:

```powershell
Select-String -Path .\launch-posts\*.md -Pattern 'YOUR-GH-HANDLE' -SimpleMatch
# (no output = clean)
```

## After replacement

Delete this file (`launch-posts/_PLACEHOLDER-REPLACEMENT.md`) before pushing — it has no value in the public repo.
