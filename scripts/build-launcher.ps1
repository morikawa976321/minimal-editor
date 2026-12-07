# Builds build/launcher.exe, the fast Start-menu launcher (scripts/launcher.rs).
# Optional: without it app.vbs uses the PowerShell route (slower, same result).
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
New-Item -ItemType Directory -Force (Join-Path $repo 'build') | Out-Null
$staging = Join-Path $repo "build/launcher-build-$([Guid]::NewGuid().ToString('N')).exe"
$canonical = Join-Path $repo 'build/launcher.exe'
try {
    & rustc --edition=2021 -C opt-level=s -C debuginfo=0 -C codegen-units=1 (Join-Path $repo 'scripts/launcher.rs') -o $staging
    if ($LASTEXITCODE -ne 0) { throw 'Launcher build failed; previous executable is intact' }
    # A running image can be renamed but not overwritten; the launcher only runs for a moment.
    Move-Item -LiteralPath $staging -Destination $canonical -Force
} finally {
    foreach ($leftover in @($staging, ($staging -replace '\.exe$', '.pdb'))) {
        if (Test-Path -LiteralPath $leftover) { Remove-Item -LiteralPath $leftover }
    }
}
Write-Output $canonical
