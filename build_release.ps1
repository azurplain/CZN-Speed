param(
    [string]$Version = "v4.0"
)

$ErrorActionPreference = "Stop"
$RepoRoot = $PSScriptRoot
$Py = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$DistDir = Join-Path $RepoRoot "dist\CZN-Speed"
$ReleaseDir = Join-Path $RepoRoot "release"
$ZipPath = Join-Path $ReleaseDir "CZN-Speed-$Version-win64.zip"

if (-not (Test-Path -LiteralPath $Py)) {
    throw "Python venv not found at $Py"
}

Write-Host "[1/3] Building CZN-Speed.exe with PyInstaller..." -ForegroundColor Cyan
if (Test-Path -LiteralPath (Join-Path $RepoRoot "build")) { Remove-Item -Recurse -Force (Join-Path $RepoRoot "build") }
if (Test-Path -LiteralPath $DistDir) { Remove-Item -Recurse -Force $DistDir }

& $Py -m PyInstaller `
    --noconfirm `
    --clean `
    --onedir `
    --windowed `
    --name "CZN-Speed" `
    --collect-data customtkinter `
    --hidden-import customtkinter `
    --hidden-import darkdetect `
    --hidden-import i18n `
    --hidden-import engine_layout `
    --hidden-import runtime_session `
    --hidden-import gui `
    (Join-Path $RepoRoot "controller_native.py")

if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller build failed with exit code $LASTEXITCODE"
}

Write-Host "[2/3] Staging tools, bundled Magisk installer, assets, and READMEs..." -ForegroundColor Cyan
$DstTools = Join-Path $DistDir "tools"
$DstOneclick = Join-Path $DstTools "mumu_magisk_lsposed_oneclick"
$DstAssets = Join-Path $DistDir "assets"
New-Item -ItemType Directory -Force -Path $DstTools, $DstOneclick, $DstAssets | Out-Null

foreach ($f in @("native-clock", "native-clock.sha256", "Run-MagiskSetup.ps1")) {
    Copy-Item -LiteralPath (Join-Path $RepoRoot "tools\$f") -Destination (Join-Path $DstTools $f) -Force
}
foreach ($f in @("Install-Mumu-Magisk-Vector.ps1", "Uninstall-Mumu-Magisk-Vector.ps1", "Diagnose-Mumu-SystemRW.ps1", "install.cmd", "uninstall.cmd", "diagnose-system-rw.cmd", "README.md", "SHA256SUMS.txt")) {
    $src = Join-Path $RepoRoot "tools\mumu_magisk_lsposed_oneclick\$f"
    if (Test-Path -LiteralPath $src) {
        Copy-Item -LiteralPath $src -Destination (Join-Path $DstOneclick $f) -Force
    }
}
Copy-Item -LiteralPath (Join-Path $RepoRoot "assets\donate_qr.png") -Destination (Join-Path $DstAssets "donate_qr.png") -Force

foreach ($doc in @("README.md", "README_zh-TW.md", "README_en.md", "README_ja.md", "README_ko.md")) {
    Copy-Item -LiteralPath (Join-Path $RepoRoot $doc) -Destination (Join-Path $DistDir $doc) -Force
}

Write-Host "[3/3] Creating portable ZIP archive..." -ForegroundColor Cyan
New-Item -ItemType Directory -Force -Path $ReleaseDir | Out-Null
if (Test-Path -LiteralPath $ZipPath) { Remove-Item -Force $ZipPath }
Compress-Archive -Path $DistDir -DestinationPath $ZipPath -CompressionLevel Optimal

$ZipSizeMB = [Math]::Round((Get-Item $ZipPath).Length / 1MB, 2)
Write-Host "Built portable package: $ZipPath ($ZipSizeMB MB)" -ForegroundColor Green
