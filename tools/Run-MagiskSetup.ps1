param(
    [string]$InstallerDir = "",
    [string]$AdbPath = "",
    [string]$Lang = ""
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$ConfigPath = Join-Path $RepoRoot "mumu-config.json"

function Resolve-Lang {
    param([string]$Explicit)
    $valid = @("zh_CN", "zh_TW", "en", "ja", "ko")
    if ($Explicit -and ($valid -contains $Explicit)) { return $Explicit }
    if (Test-Path -LiteralPath $ConfigPath) {
        try {
            $cfg = Get-Content -LiteralPath $ConfigPath -Raw -Encoding UTF8 | ConvertFrom-Json
            if ($cfg.lang -and ($valid -contains $cfg.lang)) { return $cfg.lang }
        } catch {}
    }
    return "zh_CN"
}

$L = Resolve-Lang -Explicit $Lang

$Messages = @{
    "zh_CN" = @{
        banner     = "================ 安装 / 修复 Magisk 前置检查 ================"
        pre1       = "1. 当前 MuMu 实例为 Android 12 或 Android 15。"
        pre2       = "2. 已临时开启 Root 权限：设备设置 -> 其他/开发者选项 -> 开启手机 Root 权限。"
        pre3       = "3. 已开启可写系统盘：设备设置 -> 磁盘共享 -> 可写系统盘。"
        pre4       = "4. 已临时开启网络桥接模式：设备设置 -> 网络 -> 网络桥接模式（刷完后再改回 NAT）。"
        pre5       = "5. 已开启 ADB 调试，且上述设置修改后已重启模拟器；建议先创建快照。"
        adb_ok     = "[CZN-Speed] 已定位 ADB: {0}"
        adb_err    = "[CZN-Speed] 未找到 adb.exe。请先在控制台点击「指定 MuMu 目录」选择 MuMu 安装目录，或通过 -AdbPath 指定后重试。"
        script_ok  = "[CZN-Speed] 已定位内置一键脚本: {0}"
        script_err = "[CZN-Speed] 未找到内置的 Install-Mumu-Magisk-Vector.ps1，请确认 tools\mumu_magisk_lsposed_oneclick 目录完整。"
        bridge_ok  = "[CZN-Speed] 已自动检测到 MuMu 桥接地址并写入默认选项: {0}"
        bridge_tip = "            （稍后脚本提示「Mumu 设备地址」时直接按回车即可！）"
        bridge_no  = "[CZN-Speed] 未检测到桥接局域网 IP（若当前仍是 NAT 模式，请先在 MuMu 开启网络桥接并重启，再输入 MuMu 中显示的对外 IP:5555）。"
        after_tip  = "[提示] 安装完成并重启确认 Magisk 生效后，请关闭 MuMu 自带 Root 并切回 NAT 模式。"
    }
    "zh_TW" = @{
        banner     = "================ 安裝 / 修復 Magisk 前置檢查 ================"
        pre1       = "1. 目前 MuMu 實例為 Android 12 或 Android 15。"
        pre2       = "2. 已暫時開啟 Root 權限：裝置設定 -> 其他/開發者選項 -> 開啟手機 Root 權限。"
        pre3       = "3. 已開啟可寫系統碟：裝置設定 -> 磁碟共享 -> 可寫系統碟。"
        pre4       = "4. 已暫時開啟網路橋接模式：裝置設定 -> 網路 -> 網路橋接模式（刷完後再切回 NAT）。"
        pre5       = "5. 已開啟 ADB 除錯，且修改上述設定後已重啟模擬器；建議先建立快照。"
        adb_ok     = "[CZN-Speed] 已定位 ADB: {0}"
        adb_err    = "[CZN-Speed] 找不到 adb.exe。請先在控制台點擊「指定 MuMu 目錄」選擇安裝位置，或以 -AdbPath 指定後重試。"
        script_ok  = "[CZN-Speed] 已定位內建一鍵腳本: {0}"
        script_err = "[CZN-Speed] 找不到內建的 Install-Mumu-Magisk-Vector.ps1，請確認 tools\mumu_magisk_lsposed_oneclick 目錄完整。"
        bridge_ok  = "[CZN-Speed] 已自動偵測到 MuMu 橋接位址並寫入預設值: {0}"
        bridge_tip = "            （稍後腳本提示「Mumu 设备地址」時直接按 Enter 即可！）"
        bridge_no  = "[CZN-Speed] 未偵測到橋接區網 IP（若目前仍為 NAT 模式，請先在 MuMu 開啟網路橋接並重啟，再輸入模擬器顯示的 IP:5555）。"
        after_tip  = "[提示] 安裝完成並重啟確認 Magisk 生效後，請關閉 MuMu 內建 Root 並切回 NAT 模式。"
    }
    "en" = @{
        banner     = "================ Magisk Install / Fix Checklist ================"
        pre1       = "1. Target MuMu instance is Android 12 or Android 15."
        pre2       = "2. Temporarily enable built-in Root in MuMu Device Settings."
        pre3       = "3. Enable Writable System Disk in MuMu Disk Sharing settings."
        pre4       = "4. Temporarily enable Network Bridge Mode (switch back to NAT after install)."
        pre5       = "5. Enable ADB debugging, restart MuMu after changing settings, and take a snapshot."
        adb_ok     = "[CZN-Speed] Located ADB: {0}"
        adb_err    = "[CZN-Speed] adb.exe not found. Use 'MuMu Dir' in the console or pass -AdbPath."
        script_ok  = "[CZN-Speed] Located bundled installer: {0}"
        script_err = "[CZN-Speed] Bundled Install-Mumu-Magisk-Vector.ps1 is missing under tools\mumu_magisk_lsposed_oneclick."
        bridge_ok  = "[CZN-Speed] Auto-detected MuMu bridge address and pre-filled default: {0}"
        bridge_tip = "            (Simply press Enter when the installer asks for the device address!)"
        bridge_no  = "[CZN-Speed] No bridged LAN IP detected yet. Ensure Bridge Mode is enabled and enter <MuMu IP>:5555 when prompted."
        after_tip  = "[Note] After Magisk is installed and verified, disable MuMu built-in Root and switch Network back to NAT."
    }
    "ja" = @{
        banner     = "================ Magisk 導入 / 修復 事前チェック ================"
        pre1       = "1. 対象の MuMu インスタンスが Android 12 または Android 15 であること。"
        pre2       = "2. MuMu のデバイス設定で一時的に内蔵 Root 権限を有効化していること。"
        pre3       = "3. ディスク共有設定で「システムディスク書き込み可能」を有効化していること。"
        pre4       = "4. ネットワーク設定を一時的にブリッジモードに変更していること（導入後 NAT に戻します）。"
        pre5       = "5. ADB デバッグを有効にし、設定変更後に MuMu を再起動してスナップショットを作成しておくこと。"
        adb_ok     = "[CZN-Speed] ADB を検出しました: {0}"
        adb_err    = "[CZN-Speed] adb.exe が見つかりません。コンソールの「MuMu 場所」から指定するか -AdbPath を渡してください。"
        script_ok  = "[CZN-Speed] 同梱インストーラを検出しました: {0}"
        script_err = "[CZN-Speed] tools\mumu_magisk_lsposed_oneclick\Install-Mumu-Magisk-Vector.ps1 が見つかりません。"
        bridge_ok  = "[CZN-Speed] MuMu ブリッジ IP を自動検出しデフォルトに設定しました: {0}"
        bridge_tip = "            （デバイスアドレス入力画面ではそのまま Enter を押してください）"
        bridge_no  = "[CZN-Speed] ブリッジ LAN IP が検出できませんでした。ブリッジモード有効化後、<IP>:5555 を入力してください。"
        after_tip  = "[ヒント] 導入・再起動後に Magisk を確認したら、MuMu 内蔵 Root をオフにし NAT モードへ戻してください。"
    }
    "ko" = @{
        banner     = "================ Magisk 설치 / 복구 사전 확인 ================"
        pre1       = "1. 대상 MuMu 인스턴스가 Android 12 또는 Android 15인지 확인하세요."
        pre2       = "2. MuMu 장치 설정에서 내장 Root 권한을 임시로 활성화하세요."
        pre3       = "3. 디스크 공유 설정에서 쓰기 가능한 시스템 디스크를 활성화하세요."
        pre4       = "4. 네트워크 설정을 임시로 브리지 모드로 전환하세요 (설치 후 NAT로 복원)."
        pre5       = "5. ADB 디버깅을 켜고 설정 변경 후 MuMu를 재시작하며 스냅샷을 미리 생성하세요."
        adb_ok     = "[CZN-Speed] ADB 경로 확인: {0}"
        adb_err    = "[CZN-Speed] adb.exe를 찾을 수 없습니다. 콘솔의 'MuMu 경로'에서 지정하거나 -AdbPath를 전달하세요."
        script_ok  = "[CZN-Speed] 내장 설치 스크립트 확인: {0}"
        script_err = "[CZN-Speed] tools\mumu_magisk_lsposed_oneclick\Install-Mumu-Magisk-Vector.ps1 파일이 없습니다."
        bridge_ok  = "[CZN-Speed] MuMu 브리지 주소를 자동 감지하여 기본값으로 설정했습니다: {0}"
        bridge_tip = "            (잠시 후 장치 주소 입력 시 Enter만 누르시면 됩니다!)"
        bridge_no  = "[CZN-Speed] 브리지 LAN IP를 감지하지 못했습니다. 브리지 모드를 켠 뒤 <MuMu IP>:5555를 입력하세요."
        after_tip  = "[안내] 설치 및 재시작 후 Magisk 적용을 확인하면 MuMu 내장 Root를 끄고 NAT 모드로 되돌리세요."
    }
}
$T = $Messages[$L]

function Show-Prerequisites {
    Write-Host ""
    Write-Host $T.banner -ForegroundColor Cyan
    Write-Host $T.pre1
    Write-Host $T.pre2
    Write-Host $T.pre3
    Write-Host $T.pre4
    Write-Host $T.pre5
    Write-Host $T.after_tip -ForegroundColor Yellow
    Write-Host ""
}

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
    return $null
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

    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        foreach ($p in $ports) {
            $serial = "127.0.0.1:$p"
            & $AdbExe connect $serial 2>&1 | Out-Null
            # Prefer eth0 / wlan0 real LAN IP and ignore loopback / NAT / tun virtual subnets
            $out = & $AdbExe -s $serial shell "ip -4 -o addr show eth0 2>/dev/null; ip -4 -o addr show wlan0 2>/dev/null" 2>$null
            if ($LASTEXITCODE -eq 0 -and $out) {
                foreach ($line in ($out -split "`n")) {
                    if ($line -match 'inet\s+(\d+\.\d+\.\d+\.\d+)/') {
                        $ip = $Matches[1]
                        if ($ip -notlike '127.*' -and $ip -notlike '10.0.2.*' -and $ip -notlike '169.254.*' -and $ip -notlike '172.19.*' -and $ip -notlike '198.18.*') {
                            return "$ip`:5555"
                        }
                    }
                }
            }
        }
    } finally {
        $ErrorActionPreference = $prevEap
    }
    return $null
}

$adbExe = Resolve-AdbExe -Explicit $AdbPath
if (-not $adbExe) {
    Show-Prerequisites
    Write-Host $T.adb_err -ForegroundColor Red
    exit 1
}
Write-Host ($T.adb_ok -f $adbExe) -ForegroundColor Cyan

$installerScript = Resolve-InstallerScript -ExplicitDir $InstallerDir
if (-not $installerScript) {
    Show-Prerequisites
    Write-Host $T.script_err -ForegroundColor Red
    exit 1
}
$installerRoot = Split-Path -Parent $installerScript
Write-Host ($T.script_ok -f $installerScript) -ForegroundColor Cyan

$bridge = Detect-MuMuBridgeEndpoint -AdbExe $adbExe
if ($bridge) {
    $cfgDir = Join-Path $installerRoot "config"
    New-Item -ItemType Directory -Force -Path $cfgDir | Out-Null
    $lastDev = Join-Path $cfgDir "last-device.txt"
    [System.IO.File]::WriteAllText($lastDev, "$bridge`n", [System.Text.Encoding]::ASCII)
    Write-Host ($T.bridge_ok -f $bridge) -ForegroundColor Green
    Write-Host $T.bridge_tip -ForegroundColor Green
} else {
    Write-Host $T.bridge_no -ForegroundColor Yellow
}

Write-Host ""
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File $installerScript -AdbPath $adbExe -Lang $L
