param(
    [string]$ZigPath = ""
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$SourceFile = Join-Path $PSScriptRoot "native_clock.c"
$OutBin = Join-Path $RepoRoot "tools\native-clock"
$OutSha = Join-Path $RepoRoot "tools\native-clock.sha256"

if (-not $ZigPath) {
    if ($env:ZIG_EXE -and (Test-Path $env:ZIG_EXE)) {
        $ZigPath = $env:ZIG_EXE
    } elseif (Get-Command zig -ErrorAction SilentlyContinue) {
        $ZigPath = (Get-Command zig).Source
    } elseif ($env:USERPROFILE -and (Test-Path (Join-Path $env:USERPROFILE "CZN-Speed-Lab\tools\zig-x86_64-windows-0.15.2\zig.exe"))) {
        $ZigPath = Join-Path $env:USERPROFILE "CZN-Speed-Lab\tools\zig-x86_64-windows-0.15.2\zig.exe"
    } else {
        throw "Zig compiler not found. Install Zig 0.15.2+ or pass -ZigPath <path-to-zig.exe>."
    }
}

$ZigVersion = (& $ZigPath version).Trim()
Write-Host "Using Zig $ZigVersion ($ZigPath)"

& $ZigPath build-exe `
    -target x86_64-linux-musl `
    -lc `
    -O ReleaseFast `
    -static `
    -fstrip `
    -j4 `
    "-femit-bin=$OutBin" `
    -cflags -std=c11 -Wall -Wextra -Werror -- `
    $SourceFile

if ($LASTEXITCODE -ne 0) {
    throw "Zig build failed with exit code $LASTEXITCODE"
}

$Hash = (Get-FileHash -Path $OutBin -Algorithm SHA256).Hash.ToLowerInvariant()
[System.IO.File]::WriteAllText($OutSha, "$Hash`n", [System.Text.Encoding]::ASCII)

$Size = (Get-Item $OutBin).Length
Write-Host "Built $OutBin ($Size bytes)"
Write-Host "SHA-256: $Hash"
