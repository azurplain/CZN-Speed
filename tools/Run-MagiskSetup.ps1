param(
    [string]$InstallerDir = "",
    [string]$AdbPath = ""
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$ConfigPath = Join-Path $RepoRoot "mumu-config.json"

function Resolve-AdbExe {
    param([string]$Explicit)
    if ($Explicit -and (Test-Path -LiteralPath $Explicit)) {
        return (Resolve-Path -LiteralPath $Explicit).Path
    }
    if (Test-Path -LiteralPath $ConfigPath) {
        try {
            $cfg = Get-Content -LiteralPath $ConfigPath -Raw -Encoding UTF8 | ConvertFrom-Json
            if ($cfg.adb_path -and (Test-Path -LiteralPath $cfg.adb_path)) {
                return $cfg.adb_path
            }
        } catch {}
    }
    if ($env:MUMU_ADB -and (Test-Path -LiteralPath $env:MUMU_ADB)) {
        return $env:MUMU_ADB
    }
    $candidates = @(
        "C:\Program Files\Netease\MuMuPlayer\nx_main\adb.exe",
        "C:\Program Files\Netease\MuMu\nx_main\adb.exe",
        "C:\Program Files\Netease\MuMuPlayer-12.0\shell\adb.exe",
        "C:\Program Files\Netease\MuMuPlayerGlobal-12.0\shell\adb.exe"
    )
    foreach ($c in $candidates) {
        if (Test-Path -LiteralPath $c) { return $c }
    }
    $cmd = Get-Command adb -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    throw "未找到 adb.exe，请先在控制台点击「指定 MuMu 目录」或通过 -AdbPath 指定。"
}

function Resolve-InstallerScript {
    param([string]$ExplicitDir)
    $dirs = @()
    if ($ExplicitDir) { $dirs += $ExplicitDir }
    if (Test-Path -LiteralPath $ConfigPath) {
        try {
            $cfg = Get-Content -LiteralPath $ConfigPath -Raw -Encoding UTF8 | ConvertFrom-Json
            if ($cfg.magisk_installer_dir) { $dirs += $cfg.magisk_installer_dir }
        } catch {}
    }
    $dirs += @(
        (Join-Path $PSScriptRoot "mumu_magisk_lsposed_oneclick"),
        "C:\应用\mumu_magisk_lsposed_oneclick-main",
        (Join-Path $RepoRoot "mumu_magisk_lsposed_oneclick-main"),
        (Join-Path $env:USERPROFILE "Downloads\mumu_magisk_lsposed_oneclick-main"),
        (Join-Path $env:USERPROFILE "Desktop\mumu_magisk_lsposed_oneclick-main")
    )
    foreach ($d in $dirs) {
        if (-not $d) { continue }
        $script = Join-Path $d "Install-Mumu-Magisk-Vector.ps1"
        if (Test-Path -LiteralPath $script) {
            return (Resolve-Path -LiteralPath $script).Path
        }
    }
    return $null
}

function Detect-MuMuBridgeEndpoint {
    param([string]$AdbExe)
    $mgr = Join-Path (Split-Path -Parent $AdbExe) "MuMuManager.exe"
    $ports = @()
    if (Test-Path -LiteralPath $mgr) {
        try {
            $raw = & $mgr info -v all 2>$null
            $json = $raw | ConvertFrom-Json
            foreach ($prop in $json.PSObject.Properties) {
                $row = $prop.Value
                if ($row.is_android_started -and $row.adb_port -gt 0) {
                    $ports += [int]$row.adb_port
                }
            }
        } catch {}
    }
    if ($ports.Count -eq 0) { $ports = @(16384, 16385, 16416) }

    foreach ($p in $ports) {
        $serial = "127.0.0.1:$p"
        & $AdbExe connect $serial *> $null
        $out = & $AdbExe -s $serial shell "ip -4 addr show 2>/dev/null" 2>$null
        if ($LASTEXITCODE -eq 0 -and $out) {
            foreach ($line in ($out -split "`n")) {
                if ($line -match 'inet\s+(\d+\.\d+\.\d+\.\d+)/') {
                    $ip = $Matches[1]
                    if ($ip -notlike '127.*' -and $ip -notlike '10.0.2.*' -and $ip -notlike '169.254.*') {
                        return "$ip`:5555"
                    }
                }
            }
        }
    }
    return $null
}

$adbExe = Resolve-AdbExe -Explicit $AdbPath
Write-Host "[CZN-Speed] 已定位 ADB: $adbExe" -ForegroundColor Cyan

$installerScript = Resolve-InstallerScript -ExplicitDir $InstallerDir
if (-not $installerScript) {
    Write-Host "[CZN-Speed] 未在本机找到 mumu_magisk_lsposed_oneclick-main。" -ForegroundColor Yellow
    Write-Host "请先下载：https://github.com/Bascter-Main/mumu_magisk_lsposed_oneclick" -ForegroundColor Yellow
    Write-Host "解压后可传参运行：.\tools\Run-MagiskSetup.ps1 -InstallerDir <解压目录>" -ForegroundColor Yellow
    Start-Process "https://github.com/Bascter-Main/mumu_magisk_lsposed_oneclick"
    exit 1
}

$installerRoot = Split-Path -Parent $installerScript
Write-Host "[CZN-Speed] 已定位一键刷机脚本: $installerScript" -ForegroundColor Cyan

$bridge = Detect-MuMuBridgeEndpoint -AdbExe $adbExe
if ($bridge) {
    $cfgDir = Join-Path $installerRoot "config"
    New-Item -ItemType Directory -Force -Path $cfgDir | Out-Null
    $lastDev = Join-Path $cfgDir "last-device.txt"
    [System.IO.File]::WriteAllText($lastDev, "$bridge`n", [System.Text.Encoding]::ASCII)
    Write-Host "[CZN-Speed] 已自动检测到 MuMu 桥接地址并写入默认选项: $bridge" -ForegroundColor Green
    Write-Host "            （稍后脚本提示「Mumu 设备地址」时直接按回车即可！）" -ForegroundColor Green
} else {
    Write-Host "[CZN-Speed] 未自动检测到桥接 IP，请在 MuMu 设置中开启「网络桥接模式」后按提示输入 IP:5555。" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "[提示] 运行前请确认目标 MuMu 实例已临时开启「手机 Root 权限」与「网络桥接模式」；刷完重启生效后再关回。" -ForegroundColor Cyan
Write-Host ""

& powershell.exe -NoProfile -ExecutionPolicy Bypass -File $installerScript -AdbPath $adbExe
