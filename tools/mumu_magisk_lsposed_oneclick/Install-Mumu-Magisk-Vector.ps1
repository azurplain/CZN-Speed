[CmdletBinding()]
param(
    [string]$AdbPath = "adb",
    [string]$MagiskApk = "",
    [string]$NeoZygiskZip = "",
    [string]$VectorZip = "",
    [switch]$NoReboot,
    [switch]$AutoReboot,
    [int]$BootTimeoutSeconds = 480,
    [switch]$ReplaceManager,
    [switch]$Force,
    [string]$Lang = "zh_CN"
)

Set-StrictMode -Version 2.0
$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$ScriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$WorkRoot = Join-Path $ScriptRoot "work"
$DownloadRoot = Join-Path $WorkRoot "downloads"
$ExtractRoot = Join-Path $WorkRoot "magisk_apk"
$StageRoot = Join-Path $WorkRoot "stage"
$LogRoot = Join-Path $ScriptRoot "logs"
$BackupRoot = Join-Path $ScriptRoot "backups"
$ConfigRoot = Join-Path $ScriptRoot "config"
$DeviceConfigPath = Join-Path $ConfigRoot "last-device.txt"
$ToolVersion = "1.0.2"
$Device = ""
$Stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$HostLog = Join-Path $LogRoot "install-$Stamp.log"

$UiTable = @{
    "zh_CN" = @{
        tool_banner="Mumu Android 12 / 15 Magisk + LSPosed 一键安装工具"
        sel_title="================ 选择 Mumu 设备 ================"
        sel_list="adb devices 当前记录的局域网设备："
        sel_none1="adb devices 当前没有列出局域网设备。"
        sel_none2="请在 Mumu 中查看桥接网络 IP，然后在下方直接输入。"
        sel_hint="可输入列表编号、IP 或 IP:端口；只输入 IP 时默认使用 5555。"
        sel_prompt="Mumu 设备地址"
        sel_bad_idx="编号无效，请重新输入。"
        sel_bad_addr="地址格式无效。示例：192.168.1.42 或 192.168.1.42:5555"
        sel_done="已选择 Mumu 设备："
        rb1_title="================ 需要手动重启 Mumu ================"
        rb1_desc="ADB root 当前没有生效。请确认 Root 权限已开启。"
        rb_switch="请现在切换到当前设备窗口并执行："
        rb_step1="  1. 点击重启设备。"
        rb_step2="  2. 点击重启后回到此窗口输入 RESTART；脚本会继续等待设备完成启动。"
        rb_prompt="已重启设备？输入 RESTART"
        rb1_abort="未确认手动重启，安装已停止。"
        rb2_title="================ 请手动重启 Mumu 设备 ================"
        rb2_abort="未确认手动重启。NeoZygisk 与 Vector 已安装但尚未加载；请稍后手动重启设备。"
        pre_title="================ 安装前必须确认 ================"
        pre1="1. 当前 Mumu 实例的 Android 版本是 Android 12 或 Android 15。"
        pre2="2. 已开启 Root 权限：设备设置 -> 开发者选项 -> Root 权限。"
        pre3="3. 已开启系统读写：设备设置 -> 开发者选项 -> 磁盘共享 -> 可写系统盘。"
        pre4="4. 已开启网络桥接模式：设备设置 -> 网络 -> 网络桥接模式。"
        pre5="5. 已开启 ADB；电脑和 Mumu 位于同一局域网。"
        pre6="6. 已为当前实例创建快照。"
        pre_warn1="如果上述任意设置刚修改过，请先在 Mumu 重启当前设备。"
        pre_warn2="安装过程中还会要求手动重启一次。"
        pre_prompt="确认以上 6 项均已完成？输入 YES"
        pre_abort="用户取消。请完成安装前设置后再运行。"
        res_title="================ 安装结果 ================"
        neo_ok="NeoZygisk 注入检查通过。"
        neo_wait="请完成下方的 MuMu Root 切换和第二次重启。"
        neo_none="尚未生成 NeoZygisk 运行时状态；完成第二次重启后再检查。"
        log_host="主机日志："
        log_dev="设备日志：/data/local/tmp/mumu-magisk-oneclick.log 和 /data/local/tmp/magisk_init.log"
        no_mgr="没有检测到 Magisk App，请从下载目录手动安装 Magisk APK。"
        mag_title="================ 请在 Magisk 中完成 ================"
        mag1="1. 打开 模块页面，开启 NeoZygisk（Zygisk）。"
        mag2="2. 开启 Vector（LSPosed）。"
        mag3="3. 本方案使用 NeoZygisk，请不要同时开启 Magisk 设置页里的内置 Zygisk。"
        mag4="4. 在「超级用户」中授予 com.android.shell Root 权限；在设置中开启「强制黑名单」并勾选 com.tencent.czn、com.smilegate.chaoszero.stove.google、com.stove.mstove.google。"
        mm_title="================ 请在 Mumu 中完成 ================"
        mm1="1. 返回当前设备窗口。"
        mm2="2. 确认模块与黑名单已配置后，在 Mumu 中关闭 Root 权限并关闭「网络桥接模式」（切回 NAT）。"
        mm3="3. 点击重启设备，不要在 Magisk 中重启。"
        mm4="4. 重启完成后打开 NeoZygisk 检查状态；正常应为 zygote64: injected。"
    }
    "zh_TW" = @{
        tool_banner="Mumu Android 12 / 15 Magisk + LSPosed 一鍵安裝工具"
        sel_title="================ 選擇 Mumu 裝置 ================"
        sel_list="adb devices 目前記錄的區網裝置："
        sel_none1="adb devices 目前沒有列出區網裝置。"
        sel_none2="請在 Mumu 中查看橋接網路 IP，然後在下方直接輸入。"
        sel_hint="可輸入列表編號、IP 或 IP:連接埠；只輸入 IP 時預設使用 5555。"
        sel_prompt="Mumu 裝置位址"
        sel_bad_idx="編號無效，請重新輸入。"
        sel_bad_addr="位址格式無效。範例：192.168.1.42 或 192.168.1.42:5555"
        sel_done="已選擇 Mumu 裝置："
        rb1_title="================ 需要手動重啟 Mumu ================"
        rb1_desc="ADB root 目前未生效。請確認 Root 權限已開啟。"
        rb_switch="請現在切換到目前裝置視窗並執行："
        rb_step1="  1. 點擊重啟裝置。"
        rb_step2="  2. 點擊重啟後回到此視窗輸入 RESTART；腳本會繼續等待啟動完成。"
        rb_prompt="已重啟裝置？輸入 RESTART"
        rb1_abort="未確認手動重啟，安裝已停止。"
        rb2_title="================ 請手動重啟 Mumu 裝置 ================"
        rb2_abort="未確認手動重啟。NeoZygisk 與 Vector 已安裝但尚未載入；請稍後手動重啟裝置。"
        pre_title="================ 安裝前必須確認 ================"
        pre1="1. 目前 Mumu 實例的 Android 版本是 Android 12 或 Android 15。"
        pre2="2. 已開啟 Root 權限：裝置設定 -> 開發者選項 -> Root 權限。"
        pre3="3. 已開啟系統讀寫：裝置設定 -> 開發者選項 -> 磁碟共享 -> 可寫系統碟。"
        pre4="4. 已開啟網路橋接模式：裝置設定 -> 網路 -> 網路橋接模式。"
        pre5="5. 已開啟 ADB；電腦和 Mumu 位於同一區網。"
        pre6="6. 已為目前實例建立快照。"
        pre_warn1="如果上述任意設定剛修改過，請先在 Mumu 重啟目前裝置。"
        pre_warn2="安裝過程中還會要求手動重啟一次。"
        pre_prompt="確認以上 6 項均已完成？輸入 YES"
        pre_abort="使用者取消。請完成安裝前設定後再執行。"
        res_title="================ 安裝結果 ================"
        neo_ok="NeoZygisk 注入檢查通過。"
        neo_wait="請完成下方的 MuMu Root 切換和第二次重啟。"
        neo_none="尚未產生 NeoZygisk 執行狀態；完成第二次重啟後再檢查。"
        log_host="主機日誌："
        log_dev="裝置日誌：/data/local/tmp/mumu-magisk-oneclick.log 與 /data/local/tmp/magisk_init.log"
        no_mgr="未偵測到 Magisk App，請從下載目錄手動安裝 Magisk APK。"
        mag_title="================ 請在 Magisk 中完成 ================"
        mag1="1. 開啟 模組頁面，啟用 NeoZygisk（Zygisk）。"
        mag2="2. 啟用 Vector（LSPosed）。"
        mag3="3. 本方案使用 NeoZygisk，請勿同時開啟 Magisk 設定頁中的內建 Zygisk。"
        mag4="4. 在「超級使用者」中授予 com.android.shell Root 權限；在設定中啟用「強制黑名單」並勾選 com.tencent.czn、com.smilegate.chaoszero.stove.google、com.stove.mstove.google。"
        mm_title="================ 請在 Mumu 中完成 ================"
        mm1="1. 返回目前裝置視窗。"
        mm2="2. 確認模組與黑名單設定完成後，在 Mumu 中關閉 Root 權限並關閉「網路橋接模式」（切回 NAT）。"
        mm3="3. 點擊重啟裝置，請勿在 Magisk 中重啟。"
        mm4="4. 重啟完成後開啟 NeoZygisk 檢查狀態；正常應為 zygote64: injected。"
    }
    "en" = @{
        tool_banner="MuMu Android 12 / 15 Magisk + LSPosed One-Click Installer"
        sel_title="================ Select MuMu Device ================"
        sel_list="LAN devices currently listed by adb devices:"
        sel_none1="No LAN devices are currently listed by adb devices."
        sel_none2="Check the bridged IP in MuMu settings and enter it below."
        sel_hint="Enter list index, IP, or IP:Port (default port is 5555)."
        sel_prompt="MuMu device address"
        sel_bad_idx="Invalid index, please try again."
        sel_bad_addr="Invalid address format. Example: 192.168.1.42 or 192.168.1.42:5555"
        sel_done="Selected MuMu device: "
        rb1_title="================ Manual MuMu Restart Required ================"
        rb1_desc="ADB root is not active yet. Please verify built-in Root is enabled."
        rb_switch="Switch to the MuMu window now and:"
        rb_step1="  1. Click Restart Device."
        rb_step2="  2. Return here and type RESTART; the script will wait for boot completion."
        rb_prompt="Device restarted? Type RESTART"
        rb1_abort="Manual restart not confirmed. Installation aborted."
        rb2_title="================ Please Restart MuMu Manually ================"
        rb2_abort="Manual restart not confirmed. Modules are installed; please restart MuMu later."
        pre_title="================ Pre-Install Checklist ================"
        pre1="1. Target MuMu instance runs Android 12 or Android 15."
        pre2="2. Built-in Root is enabled: Device Settings -> Root."
        pre3="3. Writable System Disk is enabled: Device Settings -> Disk Sharing -> Writable System Disk."
        pre4="4. Network Bridge Mode is enabled: Device Settings -> Network -> Bridge Mode."
        pre5="5. ADB debugging is enabled and PC/MuMu are on the same LAN."
        pre6="6. A snapshot has been created for this instance."
        pre_warn1="If you just changed any setting above, restart MuMu first."
        pre_warn2="One manual restart will also be required during installation."
        pre_prompt="Confirm all 6 items are ready? Type YES"
        pre_abort="Cancelled by user. Complete the checklist and retry."
        res_title="================ Installation Result ================"
        neo_ok="NeoZygisk injection check passed."
        neo_wait="Complete the MuMu Root toggle and second restart below."
        neo_none="NeoZygisk runtime status not generated yet; check after the second restart."
        log_host="Host log: "
        log_dev="Device logs: /data/local/tmp/mumu-magisk-oneclick.log & /data/local/tmp/magisk_init.log"
        no_mgr="Magisk App not detected; install Magisk APK manually from work/downloads."
        mag_title="================ Complete in Magisk ================"
        mag1="1. Open Modules and enable NeoZygisk (Zygisk)."
        mag2="2. Enable Vector (LSPosed)."
        mag3="3. Keep Magisk built-in Zygisk OFF (NeoZygisk is used instead)."
        mag4="4. In Superuser, grant root to com.android.shell; in Settings, enable Enforce DenyList and check: com.tencent.czn, com.smilegate.chaoszero.stove.google, com.stove.mstove.google."
        mm_title="================ Complete in MuMu ================"
        mm1="1. Return to the MuMu window."
        mm2="2. Turn OFF MuMu built-in Root AND disable Network Bridge Mode (switch back to NAT)."
        mm3="3. Restart MuMu from MuMu menu (do NOT reboot inside Magisk)."
        mm4="4. After reboot, check NeoZygisk status (expected: zygote64: injected)."
    }
    "ja" = @{
        tool_banner="MuMu Android 12 / 15 Magisk + LSPosed ワンクリック導入ツール"
        sel_title="================ MuMu デバイス選択 ================"
        sel_list="adb devices で検出された LAN デバイス："
        sel_none1="adb devices に LAN デバイスが表示されていません。"
        sel_none2="MuMu のネットワーク設定でブリッジ IP を確認し、下に入力してください。"
        sel_hint="番号、IP、または IP:ポート を入力（IP のみの場合は 5555 を使用）。"
        sel_prompt="MuMu デバイスアドレス"
        sel_bad_idx="番号が無効です。再入力してください。"
        sel_bad_addr="形式が無効です。例：192.168.1.42 または 192.168.1.42:5555"
        sel_done="選択された MuMu デバイス："
        rb1_title="================ MuMu の手動再起動が必要です ================"
        rb1_desc="ADB root が有効ではありません。内蔵 Root 権限がオンか確認してください。"
        rb_switch="MuMu ウィンドウに切り替えて以下を実行してください："
        rb_step1="  1. 「デバイスを再起動」をクリック。"
        rb_step2="  2. この画面に戻り RESTART と入力してください。起動完了まで待機します。"
        rb_prompt="再起動しましたか？ RESTART と入力"
        rb1_abort="手動再起動が確認されなかったため中止しました。"
        rb2_title="================ MuMu を手動で再起動してください ================"
        rb2_abort="手動再起動が未確認です。モジュール導入済みのため後ほど再起動してください。"
        pre_title="================ インストール前の必須確認 ================"
        pre1="1. 対象の MuMu インスタンスが Android 12 または Android 15 である。"
        pre2="2. 内蔵 Root 権限が有効：デバイス設定 -> Root 権限。"
        pre3="3. システムディスク書き込み可能が有効：デバイス設定 -> ディスク共有。"
        pre4="4. ネットワークブリッジモードが有効：デバイス設定 -> ネットワーク。"
        pre5="5. ADB デバッグが有効で、PC と MuMu が同一 LAN にある。"
        pre6="6. スナップショットを作成済み。"
        pre_warn1="上記設定を変更した直後の場合は、先に MuMu を再起動してください。"
        pre_warn2="導入の途中で 1 回手動再起動が必要です。"
        pre_prompt="上記 6 項目を確認しましたか？ YES と入力"
        pre_abort="キャンセルされました。事前設定を完了してから再実行してください。"
        res_title="================ インストール結果 ================"
        neo_ok="NeoZygisk インジェクション確認に合格しました。"
        neo_wait="以下の MuMu Root オフ切替と 2 回目の再起動を完了してください。"
        neo_none="NeoZygisk 状態が未生成です。2 回目の再起動後に再確認してください。"
        log_host="ホストログ："
        log_dev="デバイスログ：/data/local/tmp/mumu-magisk-oneclick.log / /data/local/tmp/magisk_init.log"
        no_mgr="Magisk App が未検出です。downloads から手動インストールしてください。"
        mag_title="================ Magisk での手順 ================"
        mag1="1. モジュール画面で NeoZygisk（Zygisk）を有効化。"
        mag2="2. Vector（LSPosed）を有効化。"
        mag3="3. Magisk 内蔵の Zygisk はオフのままにしてください。"
        mag4="4. スーパーユーザーで com.android.shell を許可し、設定で「DenyList を適用」を有効化して com.tencent.czn / com.smilegate.chaoszero.stove.google / com.stove.mstove.google を追加してください。"
        mm_title="================ MuMu での手順 ================"
        mm1="1. MuMu ウィンドウに戻る。"
        mm2="2. 設定確認後、MuMu の内蔵 Root とネットワークブリッジモードをオフ（NAT に戻す）にする。"
        mm3="3. Magisk 内ではなく MuMu メニューからデバイスを再起動する。"
        mm4="4. 再起動後、NeoZygisk が zygote64: injected になっているか確認。"
    }
    "ko" = @{
        tool_banner="MuMu Android 12 / 15 Magisk + LSPosed 원클릭 설치 도구"
        sel_title="================ MuMu 장치 선택 ================"
        sel_list="adb devices에 표시된 LAN 장치:"
        sel_none1="adb devices에 LAN 장치가 표시되지 않았습니다."
        sel_none2="MuMu 설정에서 브리지 IP를 확인한 뒤 아래에 입력하세요."
        sel_hint="목록 번호, IP 또는 IP:포트를 입력 (IP만 입력 시 5555 기본 사용)."
        sel_prompt="MuMu 장치 주소"
        sel_bad_idx="잘못된 번호입니다. 다시 입력하세요."
        sel_bad_addr="주소 형식이 잘못되었습니다. 예: 192.168.1.42 또는 192.168.1.42:5555"
        sel_done="선택된 MuMu 장치: "
        rb1_title="================ MuMu 수동 재시작 필요 ================"
        rb1_desc="ADB root가 활성화되지 않았습니다. 내장 Root 권한이 켜져 있는지 확인하세요."
        rb_switch="MuMu 창으로 전환하여 아래 작업을 진행하세요:"
        rb_step1="  1. 장치 재시작을 클릭하세요."
        rb_step2="  2. 이 창으로 돌아와 RESTART를 입력하면 부팅 완료까지 대기합니다."
        rb_prompt="재시작했나요? RESTART 입력"
        rb1_abort="수동 재시작이 확인되지 않아 설치를 중지했습니다."
        rb2_title="================ MuMu 장치를 수동으로 재시작하세요 ================"
        rb2_abort="수동 재시작 미확인. 모듈은 설치되었으니 나중에 MuMu를 재시작하세요."
        pre_title="================ 설치 전 필수 확인 ================"
        pre1="1. 현재 MuMu 인스턴스가 Android 12 또는 Android 15입니다."
        pre2="2. 내장 Root 권한이 켜져 있습니다: 장치 설정 -> Root 권한."
        pre3="3. 쓰기 가능한 시스템 디스크가 켜져 있습니다: 장치 설정 -> 디스크 공유."
        pre4="4. 네트워크 브리지 모드가 켜져 있습니다: 장치 설정 -> 네트워크."
        pre5="5. ADB 디버깅이 켜져 있고 PC와 MuMu가 동일 LAN에 있습니다."
        pre6="6. 현재 인스턴스의 스냅샷을 생성했습니다."
        pre_warn1="위 설정을 방금 변경했다면 먼저 MuMu를 재시작하세요."
        pre_warn2="설치 도중 수동 재시작이 한 번 더 필요합니다."
        pre_prompt="위 6개 항목을 모두 완료했나요? YES 입력"
        pre_abort="사용자가 취소했습니다. 설정 완료 후 다시 실행하세요."
        res_title="================ 설치 결과 ================"
        neo_ok="NeoZygisk 인젝션 검사를 통과했습니다."
        neo_wait="아래 MuMu Root 해제 및 두 번째 재시작을 완료하세요."
        neo_none="NeoZygisk 런타임 상태가 아직 생성되지 않았습니다. 재시작 후 확인하세요."
        log_host="호스트 로그: "
        log_dev="장치 로그: /data/local/tmp/mumu-magisk-oneclick.log / /data/local/tmp/magisk_init.log"
        no_mgr="Magisk 앱이 감지되지 않았습니다. downloads에서 수동 설치하세요."
        mag_title="================ Magisk에서 완료할 작업 ================"
        mag1="1. 모듈 탭에서 NeoZygisk(Zygisk)를 활성화하세요."
        mag2="2. Vector(LSPosed)를 활성화하세요."
        mag3="3. Magisk 설정의 내장 Zygisk는 꺼두세요."
        mag4="4. 슈퍼유저에서 com.android.shell 권한을 허용하고, 설정에서 DenyList 강제 적용을 켠 뒤 com.tencent.czn / com.smilegate.chaoszero.stove.google / com.stove.mstove.google을 체크하세요."
        mm_title="================ MuMu에서 완료할 작업 ================"
        mm1="1. MuMu 창으로 돌아가세요."
        mm2="2. 설정 확인 후 MuMu 내장 Root와 네트워크 브리지 모드를 끄고 NAT 모드로 되돌리세요."
        mm3="3. Magisk 내부가 아닌 MuMu 메뉴에서 장치를 재시작하세요."
        mm4="4. 재시작 후 NeoZygisk 상태가 zygote64: injected인지 확인하세요."
    }
}
$UiLang = if ($UiTable.ContainsKey($Lang)) { $Lang } else { "zh_CN" }
$Ui = $UiTable[$UiLang]
function Msg([string]$Key) { return $Ui[$Key] }

New-Item -ItemType Directory -Force -Path $WorkRoot, $DownloadRoot, $LogRoot, $BackupRoot, $ConfigRoot | Out-Null

function Write-Step {
    param([string]$Message)
    $line = "[{0}] {1}" -f (Get-Date -Format "HH:mm:ss"), $Message
    Write-Host $line
    Add-Content -LiteralPath $HostLog -Value $line -Encoding UTF8
}

function Fail {
    param([string]$Message)
    throw $Message
}

function Resolve-Adb {
    if (Test-Path -LiteralPath $AdbPath) {
        return (Resolve-Path -LiteralPath $AdbPath).Path
    }
    $cmd = Get-Command $AdbPath -ErrorAction SilentlyContinue
    if ($null -eq $cmd) {
        Fail "找不到 adb。请把 platform-tools 加入 PATH，或通过 -AdbPath 指定 adb.exe。"
    }
    return $cmd.Source
}

$script:Adb = Resolve-Adb

# Windows PowerShell 5.1 会把原生程序写入 stderr 的普通信息转换成
# NativeCommandError；在 ErrorActionPreference=Stop 时，adb push 的传输进度
# 也会让脚本提前终止。这里直接使用 .NET Process 分别读取 stdout/stderr，
# 只按 adb 的真实退出码判断成败。
function ConvertTo-NativeArgument {
    param([AllowEmptyString()][string]$Value)

    if ($null -eq $Value) { $Value = "" }
    if ($Value.Length -gt 0 -and $Value -notmatch '[\s"]') {
        return $Value
    }

    $builder = New-Object System.Text.StringBuilder
    [void]$builder.Append('"')
    $slashes = 0

    foreach ($ch in $Value.ToCharArray()) {
        if ($ch -eq '\') {
            $slashes++
            continue
        }

        if ($ch -eq '"') {
            if ($slashes -gt 0) {
                [void]$builder.Append(('\' * ($slashes * 2)))
            }
            [void]$builder.Append('"')
            $slashes = 0
            continue
        }

        if ($slashes -gt 0) {
            [void]$builder.Append(('\' * $slashes))
            $slashes = 0
        }
        [void]$builder.Append($ch)
    }

    # 结尾反斜杠位于双引号前时需要翻倍。
    if ($slashes -gt 0) {
        [void]$builder.Append(('\' * ($slashes * 2)))
    }
    [void]$builder.Append('"')
    return $builder.ToString()
}

function Invoke-NativeProcess {
    param(
        [Parameter(Mandatory = $true)][string]$FilePath,
        [Parameter(Mandatory = $true)][string[]]$Arguments
    )

    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $FilePath
    $psi.Arguments = (($Arguments | ForEach-Object { ConvertTo-NativeArgument ([string]$_) }) -join ' ')
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true

    $process = New-Object System.Diagnostics.Process
    $process.StartInfo = $psi
    [void]$process.Start()

    # 异步读取两条流，避免任一缓冲区写满造成死锁。
    $stdoutTask = $process.StandardOutput.ReadToEndAsync()
    $stderrTask = $process.StandardError.ReadToEndAsync()
    $process.WaitForExit()
    $stdout = $stdoutTask.Result
    $stderr = $stderrTask.Result
    $code = $process.ExitCode
    $process.Dispose()

    $parts = @()
    if (-not [string]::IsNullOrWhiteSpace($stdout)) { $parts += $stdout.TrimEnd() }
    if (-not [string]::IsNullOrWhiteSpace($stderr)) { $parts += $stderr.TrimEnd() }
    $text = $parts -join "`n"

    return [PSCustomObject]@{
        Code = $code
        Stdout = $stdout
        Stderr = $stderr
        Output = $text
    }
}

function Invoke-AdbRaw {
    param(
        [Parameter(Mandatory = $true)][string[]]$Arguments,
        [switch]$AllowFail,
        [switch]$Quiet
    )

    if (-not $Quiet) {
        Write-Step ("adb " + ($Arguments -join " "))
    }

    $result = Invoke-NativeProcess -FilePath $script:Adb -Arguments $Arguments
    $text = $result.Output
    if (-not [string]::IsNullOrWhiteSpace($text)) {
        Add-Content -LiteralPath $HostLog -Value $text -Encoding UTF8
        if (-not $Quiet) { Write-Host $text }
    }

    if ($result.Code -ne 0 -and -not $AllowFail) {
        Fail "adb 命令失败，退出码 $($result.Code)。请查看 $HostLog"
    }

    return [PSCustomObject]@{
        Code = $result.Code
        Output = $text.Trim()
        Stdout = $result.Stdout
        Stderr = $result.Stderr
    }
}


function Normalize-DeviceAddress {
    param([string]$Value)

    $valueText = ([string]$Value).Trim()
    if ([string]::IsNullOrWhiteSpace($valueText)) { return "" }

    $hostText = $valueText
    $port = 5555
    if ($valueText -match '^(?<host>[0-9]{1,3}(?:\.[0-9]{1,3}){3}):(?<port>[0-9]{1,5})$') {
        $hostText = $Matches['host']
        $port = [int]$Matches['port']
    } elseif ($valueText -notmatch '^[0-9]{1,3}(?:\.[0-9]{1,3}){3}$') {
        return ""
    }

    $parsed = $null
    if (-not [System.Net.IPAddress]::TryParse($hostText, [ref]$parsed)) { return "" }
    if ($parsed.AddressFamily -ne [System.Net.Sockets.AddressFamily]::InterNetwork) { return "" }
    if ($port -lt 1 -or $port -gt 65535) { return "" }
    return ("{0}:{1}" -f $hostText, $port)
}

function Read-EditableDefault {
    param(
        [Parameter(Mandatory = $true)][string]$Prompt,
        [string]$DefaultValue = ""
    )

    # 在普通交互式 CMD/PowerShell 中把上次地址直接放进输入区，按回车即可确认。
    # 输入被重定向时退回 Read-Host，避免 Console.ReadKey 抛异常。
    if ([Console]::IsInputRedirected -or [Console]::IsOutputRedirected) {
        $suffix = if ([string]::IsNullOrWhiteSpace($DefaultValue)) { "" } else { " [$DefaultValue]" }
        $answer = Read-Host ($Prompt + $suffix)
        if ([string]::IsNullOrWhiteSpace($answer)) { return $DefaultValue }
        return $answer
    }

    [Console]::Write($Prompt + ": ")
    $buffer = New-Object System.Text.StringBuilder
    if (-not [string]::IsNullOrWhiteSpace($DefaultValue)) {
        [void]$buffer.Append($DefaultValue)
        [Console]::Write($DefaultValue)
    }

    while ($true) {
        $key = [Console]::ReadKey($true)
        if ($key.Key -eq [ConsoleKey]::Enter) {
            [Console]::WriteLine()
            return $buffer.ToString()
        }
        if ($key.Key -eq [ConsoleKey]::Backspace) {
            if ($buffer.Length -gt 0) {
                [void]$buffer.Remove($buffer.Length - 1, 1)
                [Console]::Write("`b `b")
            }
            continue
        }
        if ($key.Key -eq [ConsoleKey]::Escape) {
            while ($buffer.Length -gt 0) {
                [void]$buffer.Remove($buffer.Length - 1, 1)
                [Console]::Write("`b `b")
            }
            continue
        }
        if (-not [char]::IsControl($key.KeyChar)) {
            [void]$buffer.Append($key.KeyChar)
            [Console]::Write($key.KeyChar)
        }
    }
}

function Select-MumuDevice {
    Write-Step "运行 adb devices"
    $devicesResult = Invoke-AdbRaw -Arguments @("devices") -AllowFail -Quiet
    if ($devicesResult.Code -ne 0) {
        Fail "adb devices 执行失败。请确认 ADB 已开启，并检查 adb.exe 是否可用。"
    }

    $networkDevices = @()
    foreach ($line in ($devicesResult.Stdout -split "`r?`n")) {
        if ($line -match '^([0-9]{1,3}(?:\.[0-9]{1,3}){3})(?::([0-9]{1,5}))?\s+(device|offline|unauthorized)$') {
            $serial = $Matches[1]
            if (-not [string]::IsNullOrWhiteSpace($Matches[2])) {
                $serial += ":" + $Matches[2]
            } else {
                $serial += ":5555"
            }
            $networkDevices += [PSCustomObject]@{
                Serial = $serial
                State = $Matches[3]
            }
        }
    }

    Write-Host ""
    Write-Host (Msg "sel_title") -ForegroundColor Cyan
    if ($networkDevices.Count -gt 0) {
        Write-Host (Msg "sel_list")
        for ($i = 0; $i -lt $networkDevices.Count; $i++) {
            Write-Host ("  {0}. {1}  [{2}]" -f ($i + 1), $networkDevices[$i].Serial, $networkDevices[$i].State)
        }
    } else {
        Write-Host (Msg "sel_none1")
        Write-Host (Msg "sel_none2")
    }
    Write-Host (Msg "sel_hint")

    $saved = ""
    if (Test-Path -LiteralPath $DeviceConfigPath) {
        $saved = Normalize-DeviceAddress ((Get-Content -LiteralPath $DeviceConfigPath -Raw -ErrorAction SilentlyContinue).Trim())
    }
    if ([string]::IsNullOrWhiteSpace($saved) -and $networkDevices.Count -eq 1) {
        $saved = $networkDevices[0].Serial
    }

    while ($true) {
        $inputValue = Read-EditableDefault -Prompt (Msg "sel_prompt") -DefaultValue $saved
        $trimmed = ([string]$inputValue).Trim()

        if ($trimmed -match '^[0-9]+$') {
            $index = [int]$trimmed
            if ($index -ge 1 -and $index -le $networkDevices.Count) {
                $selected = $networkDevices[$index - 1].Serial
            } else {
                Write-Host (Msg "sel_bad_idx") -ForegroundColor Yellow
                continue
            }
        } else {
            $selected = Normalize-DeviceAddress $trimmed
            if ([string]::IsNullOrWhiteSpace($selected)) {
                Write-Host (Msg "sel_bad_addr") -ForegroundColor Yellow
                continue
            }
        }

        [System.IO.File]::WriteAllText($DeviceConfigPath, $selected, (New-Object System.Text.UTF8Encoding($false)))
        Write-Step ((Msg "sel_done") + $selected)
        return $selected
    }
}

function Invoke-Adb {
    param(
        [Parameter(Mandatory = $true)][string[]]$Arguments,
        [switch]$AllowFail,
        [switch]$Quiet
    )
    $allArgs = @("-s", $Device) + $Arguments
    return Invoke-AdbRaw -Arguments $allArgs -AllowFail:$AllowFail -Quiet:$Quiet
}

function Connect-Device {
    param([int]$TimeoutSeconds = 45)

    Write-Step "连接设备 $Device"
    $connectResult = Invoke-AdbRaw -Arguments @("connect", $Device) -AllowFail -Quiet
    if ($connectResult.Code -ne 0 -and $connectResult.Output -notmatch "already connected") {
        Write-Host $connectResult.Output
    }

    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        $state = Invoke-AdbRaw -Arguments @("-s", $Device, "get-state") -AllowFail -Quiet
        if ($state.Code -eq 0 -and $state.Output.Trim() -eq "device") { return }
        Start-Sleep -Seconds 2
        Invoke-AdbRaw -Arguments @("connect", $Device) -AllowFail -Quiet | Out-Null
    }

    Fail "无法连接 $Device。请确认 Mumu 已开启网络桥接模式和 ADB，IP 正确，并允许防火墙中的 ADB 通信。"
}

function Test-AdbdRoot {
    $id = Invoke-Adb -Arguments @("shell", "id") -AllowFail -Quiet
    return ($id.Code -eq 0 -and $id.Output -match "uid=0")
}

function Enable-AdbRoot {
    param([switch]$AllowManualRestart)

    for ($attempt = 1; $attempt -le 2; $attempt++) {
        Write-Step "请求 adbd root（第 $attempt 次）"
        Invoke-AdbRaw -Arguments @("-s", $Device, "root") -AllowFail -Quiet | Out-Null
        Start-Sleep -Seconds 3
        Connect-Device
        if (Test-AdbdRoot) {
            Write-Step "adbd root 已生效"
            return
        }
    }

    if (-not $AllowManualRestart) {
        Fail "adbd 没有获得 root。请确认：设备设置 -> 开发者选项 -> Root 权限 已开启，然后在 Mumu 中手动点击“重启设备”。"
    }

    Write-Host ""
    Write-Host (Msg "rb1_title") -ForegroundColor Yellow
    Write-Host (Msg "rb1_desc") -ForegroundColor Yellow
    Write-Host (Msg "rb_switch")
    Write-Host (Msg "rb_step1")
    Write-Host (Msg "rb_step2")
    $beforeBootId = Get-DeviceBootId
    $answer = Read-Host (Msg "rb_prompt")
    if ($answer -ne "RESTART") {
        Fail (Msg "rb1_abort")
    }
    Wait-ForRestartCompletion -PreviousBootId $beforeBootId -TimeoutSeconds $BootTimeoutSeconds

    for ($attempt = 1; $attempt -le 3; $attempt++) {
        Write-Step "重启后再次请求 adbd root（第 $attempt 次）"
        Invoke-AdbRaw -Arguments @("-s", $Device, "root") -AllowFail -Quiet | Out-Null
        Start-Sleep -Seconds 4
        Connect-Device
        if (Test-AdbdRoot) {
            Write-Step "重启后 adbd root 已生效"
            return
        }
    }

    Fail "重启后 adbd 仍未获得 root。请再次检查：设备设置 -> 开发者选项 -> Root 权限，并确认重启的是当前 Android 12 或 Android 15 实例。"
}

function Get-GitHubReleaseViaWeb {
    param([string]$Repository)
    $req = [System.Net.HttpWebRequest]::Create("https://github.com/$Repository/releases/latest")
    $req.UserAgent = "Mumu-Magisk-LSPosed-OneClick/1.0.2"
    $req.AllowAutoRedirect = $true
    $resp = $req.GetResponse()
    $finalUri = $resp.ResponseUri.AbsoluteUri
    $resp.Close()
    if ($finalUri -notmatch "/releases/tag/([^/?#]+)") {
        Fail "无法从 GitHub 网页解析 $Repository 最新版本标签：$finalUri"
    }
    $tag = $Matches[1]
    $html = (Invoke-WebRequest -UseBasicParsing -Headers @{ "User-Agent" = "Mumu-Magisk-LSPosed-OneClick/1.0.2" } -Uri "https://github.com/$Repository/releases/expanded_assets/$tag").Content
    $pattern = "/$([regex]::Escape($Repository))/releases/download/$([regex]::Escape($tag))/([^`"''<>?#]+)"
    $seen = @{}
    $list = @()
    foreach ($m in [regex]::Matches($html, $pattern)) {
        $name = [System.Uri]::UnescapeDataString($m.Groups[1].Value)
        if (-not $seen.ContainsKey($name)) {
            $seen[$name] = $true
            $list += [pscustomobject]@{
                name = $name
                browser_download_url = "https://github.com$($m.Value)"
            }
        }
    }
    return [pscustomobject]@{ tag_name = $tag; assets = $list }
}

function Get-GitHubReleaseAsset {
    param(
        [Parameter(Mandatory = $true)][string]$Repository,
        [Parameter(Mandatory = $true)][scriptblock]$Selector,
        [Parameter(Mandatory = $true)][string]$OutputName
    )
    $headers = @{
        "User-Agent" = "Mumu-Magisk-LSPosed-OneClick/1.0.2"
        "Accept" = "application/vnd.github+json"
        "X-GitHub-Api-Version" = "2022-11-28"
    }
    if (-not [string]::IsNullOrWhiteSpace($env:GITHUB_TOKEN)) {
        $headers["Authorization"] = "Bearer $($env:GITHUB_TOKEN)"
    }
    Write-Step "查询 $Repository 最新稳定版"
    $release = $null
    try {
        $release = Invoke-RestMethod -UseBasicParsing -Headers $headers -Uri "https://api.github.com/repos/$Repository/releases/latest"
    } catch {
        Write-Step "GitHub API 查询受限（可能因共享代理限流），自动切换为网页解析模式..."
        $release = Get-GitHubReleaseViaWeb -Repository $Repository
    }
    $assets = @($release.assets | Where-Object $Selector)
    if ($assets.Count -eq 0) {
        Fail "在 $Repository 的最新稳定版 $($release.tag_name) 中找不到匹配的安装包。"
    }
    $asset = $assets | Select-Object -First 1
    $target = Join-Path $DownloadRoot $OutputName
    $digestProp = $asset.PSObject.Properties["digest"]
    $expected = $null
    if ($null -ne $digestProp -and -not [string]::IsNullOrWhiteSpace([string]$digestProp.Value) -and [string]$digestProp.Value -match "^sha256:(.+)$") {
        $expected = $Matches[1].ToLowerInvariant()
    }

    # 失败后重跑时复用已经下载并通过校验的文件，避免重复下载数百 MB。
    if (Test-Path -LiteralPath $target) {
        $cachedOk = $false
        if ($null -ne $expected) {
            $cachedHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $target).Hash.ToLowerInvariant()
            $cachedOk = ($cachedHash -eq $expected)
        } elseif ($null -ne $asset.PSObject.Properties["size"]) {
            $cachedOk = ((Get-Item -LiteralPath $target).Length -eq [int64]$asset.size)
        } elseif ((Get-Item -LiteralPath $target).Length -gt 102400) {
            $cachedOk = $true
        }
        if ($cachedOk) {
            Write-Step "复用已校验下载：$($asset.name) ($($release.tag_name))"
            return $target
        }
        Remove-Item -Force -LiteralPath $target -ErrorAction SilentlyContinue
    }

    Write-Step "下载 $($asset.name) ($($release.tag_name))"
    $dlHeaders = @{ "User-Agent" = "Mumu-Magisk-LSPosed-OneClick/1.0.2" }
    Invoke-WebRequest -UseBasicParsing -Headers $dlHeaders -Uri $asset.browser_download_url -OutFile $target

    if ($null -ne $expected) {
        $actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $target).Hash.ToLowerInvariant()
        if ($actual -ne $expected) {
            Remove-Item -Force -LiteralPath $target
            Fail "SHA-256 校验失败：$($asset.name)"
        }
        Write-Step "SHA-256 校验通过"
    } elseif ($null -ne $asset.PSObject.Properties["size"]) {
        $actualSize = (Get-Item -LiteralPath $target).Length
        if ($actualSize -ne [int64]$asset.size) {
            Remove-Item -Force -LiteralPath $target
            Fail "资产大小校验失败：$($asset.name)"
        }
        Write-Step "GitHub 资产大小校验通过"
    }
    return $target
}

function Write-Utf8NoBom {
    param([string]$Path, [string]$Content)
    $encoding = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($Path, $Content.Replace("`r`n", "`n"), $encoding)
}

function Get-DeviceBootId {
    $result = Invoke-AdbRaw -Arguments @("-s", $Device, "shell", "cat", "/proc/sys/kernel/random/boot_id") -AllowFail -Quiet
    if ($result.Code -eq 0) { return $result.Output.Trim() }
    return ""
}

function Wait-ForRestartCompletion {
    param(
        [string]$PreviousBootId = "",
        [int]$TimeoutSeconds = 480
    )

    Write-Step "等待 Mumu 完成真正的设备重启（最长 $TimeoutSeconds 秒）"
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    $sawOffline = $false
    $lastNotice = Get-Date

    while ((Get-Date) -lt $deadline) {
        if ($Device -match ":") {
            Invoke-AdbRaw -Arguments @("connect", $Device) -AllowFail -Quiet | Out-Null
        }

        $state = Invoke-AdbRaw -Arguments @("-s", $Device, "get-state") -AllowFail -Quiet
        if ($state.Code -ne 0 -or $state.Output.Trim() -ne "device") {
            $sawOffline = $true
            Start-Sleep -Seconds 3
            continue
        }

        $bootId = Get-DeviceBootId
        $bootCompleted = Invoke-AdbRaw -Arguments @("-s", $Device, "shell", "getprop", "sys.boot_completed") -AllowFail -Quiet
        $bootChanged = $false
        if (-not [string]::IsNullOrWhiteSpace($PreviousBootId)) {
            $bootChanged = (-not [string]::IsNullOrWhiteSpace($bootId) -and $bootId -ne $PreviousBootId)
        } else {
            $bootChanged = $sawOffline
        }

        if ($bootChanged -and $bootCompleted.Output.Trim() -eq "1") {
            Write-Step "检测到新的 boot_id，Android 已完成重启"
            return
        }

        if (((Get-Date) - $lastNotice).TotalSeconds -ge 30) {
            Write-Step "仍在等待设备重启完成；请确认已在 Mumu 中点击“重启设备”"
            $lastNotice = Get-Date
        }
        Start-Sleep -Seconds 3
    }

    Fail "没有检测到完整的设备重启。请在 Mumu 中点击“重启设备”，等待 Android 桌面出现后重新运行脚本；若卡启动，请使用快照恢复。"
}

function Request-ManualMumuRestart {
    param(
        [string]$PreviousBootId,
        [string]$Reason = "安装后的模块需要重启才能加载"
    )

    Write-Host ""
    Write-Host (Msg "rb2_title") -ForegroundColor Yellow
    Write-Host $Reason -ForegroundColor Yellow
    Write-Host (Msg "rb_switch")
    Write-Host (Msg "rb_step1")
    Write-Host (Msg "rb_step2")
    $answer = Read-Host (Msg "rb_prompt")
    if ($answer -ne "RESTART") {
        Fail (Msg "rb2_abort")
    }
    Wait-ForRestartCompletion -PreviousBootId $PreviousBootId -TimeoutSeconds $BootTimeoutSeconds
}

Write-Step ("{0} {1}" -f (Msg "tool_banner"), $ToolVersion)
Write-Host ""
Write-Host (Msg "pre_title") -ForegroundColor Cyan
Write-Host (Msg "pre1")
Write-Host (Msg "pre2")
Write-Host (Msg "pre3")
Write-Host (Msg "pre4")
Write-Host (Msg "pre5")
Write-Host (Msg "pre6")
Write-Host ""
Write-Host (Msg "pre_warn1") -ForegroundColor Yellow
Write-Host (Msg "pre_warn2") -ForegroundColor Yellow
Write-Host ""
if (-not $Force) {
    $answer = Read-Host (Msg "pre_prompt")
    if ($answer -ne "YES") { Fail (Msg "pre_abort") }
}

$Device = Select-MumuDevice
Connect-Device
$android = Invoke-Adb -Arguments @("shell", "getprop", "ro.build.version.release") -Quiet
$androidRelease = $android.Output.Trim()
if ($androidRelease -notmatch '^(12|15)(?:\.|$)') {
    Fail "检测到 Android=$androidRelease，本脚本仅适用于 Mumu Android 12 / 15 实例。请切换到 Android 12 或 Android 15 实例后重新运行。"
}
Write-Step "Android $androidRelease 检查通过"

Enable-AdbRoot -AllowManualRestart
$abilist = Invoke-Adb -Arguments @("shell", "getprop", "ro.product.cpu.abilist") -Quiet
$selinux = Invoke-Adb -Arguments @("shell", "getenforce") -Quiet -AllowFail
Write-Step "Android=$($android.Output), ABI=$($abilist.Output), SELinux=$($selinux.Output)"

function Test-SystemWritable {
    Write-Step "检查 /system 是否可写（使用远端探测脚本，避免 Windows/adb/sh 多层引号误判）"

    $probePath = Join-Path $WorkRoot "mumu-system-rw-probe.sh"
    $probeText = @'
#!/system/bin/sh
PROBE=/system/etc/init/.mumu_magisk_rw_test
ERR=/data/local/tmp/mumu-system-rw-probe.err
rm -f "$PROBE" "$ERR"

if touch "$PROBE" 2>"$ERR"; then
    chmod 0644 "$PROBE" 2>/dev/null || true
    echo MUMU_SYSTEM_RW
    ls -lZ "$PROBE" 2>/dev/null || ls -l "$PROBE" 2>/dev/null || true
    rm -f "$PROBE" "$ERR"
    exit 0
fi

echo MUMU_SYSTEM_RW_FAILED
cat "$ERR" 2>/dev/null || true
id 2>/dev/null || true
id -Z 2>/dev/null || true
grep ' /system ' /proc/mounts 2>/dev/null || true
mount 2>/dev/null | grep -E ' on /system | /system ' || true
exit 1
'@
    Write-Utf8NoBom -Path $probePath -Content $probeText
    Invoke-Adb -Arguments @("push", $probePath, "/data/local/tmp/mumu-system-rw-probe.sh") -Quiet | Out-Null
    Invoke-Adb -Arguments @("shell", "chmod", "0755", "/data/local/tmp/mumu-system-rw-probe.sh") -Quiet | Out-Null

    # 1) 优先使用 adb root 后的直接 shell。用户手工验证成功的就是这个通道。
    $direct = Invoke-Adb -Arguments @("shell", "/data/local/tmp/mumu-system-rw-probe.sh") -AllowFail -Quiet
    if ($direct.Code -eq 0 -and $direct.Output -match "MUMU_SYSTEM_RW") {
        Write-Step "/system 写入探测成功；执行通道：adbd root"
        return "adbd"
    }

    # 2) 某些 Mumu 构建的 adbd 虽然 uid=0，但只有内置 su 域能写 system。
    $suC = Invoke-Adb -Arguments @("shell", "su", "-c", "/data/local/tmp/mumu-system-rw-probe.sh") -AllowFail -Quiet
    if ($suC.Code -eq 0 -and $suC.Output -match "MUMU_SYSTEM_RW") {
        Write-Step "/system 写入探测成功；执行通道：su -c"
        return "su-c"
    }

    # 3) 兼容采用 su 0 COMMAND 语法的 Mumu Root 实现。
    $su0 = Invoke-Adb -Arguments @("shell", "su", "0", "/data/local/tmp/mumu-system-rw-probe.sh") -AllowFail -Quiet
    if ($su0.Code -eq 0 -and $su0.Output -match "MUMU_SYSTEM_RW") {
        Write-Step "/system 写入探测成功；执行通道：su 0"
        return "su0"
    }

    Write-Host ""
    Write-Host "直接通道诊断："
    Write-Host $direct.Output
    Write-Host "su -c 通道诊断："
    Write-Host $suC.Output
    Write-Host "su 0 通道诊断："
    Write-Host $su0.Output
    Fail "/system 写入探测在 adbd root、su -c、su 0 三种通道均失败。请查看 $HostLog。"
}

$script:SystemWriteChannel = Test-SystemWritable

if ([string]::IsNullOrWhiteSpace($MagiskApk)) {
    $MagiskApk = Get-GitHubReleaseAsset -Repository "topjohnwu/Magisk" -OutputName "Magisk-latest.apk" -Selector {
        $_.name -match "^Magisk-v.+\.apk$" -and $_.name -notmatch "debug"
    }
} elseif (-not (Test-Path -LiteralPath $MagiskApk)) {
    Fail "找不到 Magisk APK：$MagiskApk"
} else {
    $MagiskApk = (Resolve-Path -LiteralPath $MagiskApk).Path
}

if ([string]::IsNullOrWhiteSpace($NeoZygiskZip)) {
    # 不内置、也不重新打包 NeoZygisk。优先使用用户放入 packages 的官方 ZIP；
    # 未提供离线包时，直接从 JingMatrix/NeoZygisk 最新稳定版下载官方 release 资产。
    $offlineNeoZygisk = Join-Path $ScriptRoot "packages\NeoZygisk.zip"
    if (Test-Path -LiteralPath $offlineNeoZygisk) {
        $NeoZygiskZip = (Resolve-Path -LiteralPath $offlineNeoZygisk).Path
        Write-Step "使用 packages\NeoZygisk.zip 离线包（安装器不会修改该 ZIP）"
    } else {
        $NeoZygiskZip = Get-GitHubReleaseAsset -Repository "JingMatrix/NeoZygisk" -OutputName "NeoZygisk-latest.zip" -Selector {
            $_.name -match "^NeoZygisk-v.+-release\.zip$" -and $_.name -notmatch "(?i)debug|source|symbols"
        }
        Write-Step "使用 NeoZygisk 官方最新稳定版 release 资产（在线下载，不内置）"
    }
} elseif (-not (Test-Path -LiteralPath $NeoZygiskZip)) {
    Fail "找不到 NeoZygisk ZIP：$NeoZygiskZip"
} else {
    $NeoZygiskZip = (Resolve-Path -LiteralPath $NeoZygiskZip).Path
    Write-Step "使用用户指定的 NeoZygisk ZIP（安装器不会修改该 ZIP）"
}

if ([string]::IsNullOrWhiteSpace($VectorZip)) {
    $VectorZip = Get-GitHubReleaseAsset -Repository "JingMatrix/Vector" -OutputName "Vector-latest.zip" -Selector {
        $_.name -match "\.zip$" -and $_.name -match "(?i)release" -and $_.name -notmatch "(?i)debug|source"
    }
} elseif (-not (Test-Path -LiteralPath $VectorZip)) {
    Fail "找不到 Vector ZIP：$VectorZip"
} else {
    $VectorZip = (Resolve-Path -LiteralPath $VectorZip).Path
}

Write-Step "读取 Magisk APK 核心文件（跳过 res，避免 Windows 大小写文件名冲突）"
Add-Type -AssemblyName System.IO.Compression.FileSystem

function Test-ModuleArchive {
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)][string]$DisplayName
    )

    $archive = [System.IO.Compression.ZipFile]::OpenRead($Path)
    try {
        $propEntry = $archive.Entries | Where-Object { $_.FullName -ceq "module.prop" } | Select-Object -First 1
        $customEntry = $archive.Entries | Where-Object { $_.FullName -ceq "customize.sh" } | Select-Object -First 1
        if ($null -eq $propEntry -or $propEntry.Length -le 0) {
            Fail "$DisplayName 安装包缺少根目录 module.prop。"
        }
        if ($null -eq $customEntry -or $customEntry.Length -le 0) {
            Fail "$DisplayName 安装包缺少根目录 customize.sh。"
        }

        $reader = New-Object System.IO.StreamReader($propEntry.Open())
        try {
            $propText = $reader.ReadToEnd()
        } finally {
            $reader.Dispose()
        }
        $idMatch = [regex]::Match($propText, "(?m)^id=(.+)$")
        if (-not $idMatch.Success) {
            Fail "$DisplayName 的 module.prop 缺少 id。"
        }
        return $idMatch.Groups[1].Value.Trim()
    } finally {
        $archive.Dispose()
    }
}

$neoModuleId = Test-ModuleArchive -Path $NeoZygiskZip -DisplayName "NeoZygisk"
$vectorModuleId = Test-ModuleArchive -Path $VectorZip -DisplayName "Vector"
if ($neoModuleId -ne "zygisksu") {
    Fail "NeoZygisk 模块 ID 应为 zygisksu，实际为：$neoModuleId"
}
if ($vectorModuleId -ne "zygisk_vector") {
    Fail "Vector 模块 ID 应为 zygisk_vector，实际为：$vectorModuleId"
}
$neoArchiveHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $NeoZygiskZip).Hash.ToLowerInvariant()
$vectorArchiveHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $VectorZip).Hash.ToLowerInvariant()
Write-Step "模块 ZIP 预检通过：NeoZygisk=$neoModuleId SHA256=$neoArchiveHash；Vector=$vectorModuleId SHA256=$vectorArchiveHash"
Write-Step "NeoZygisk 原始 ZIP 将直接交给 Magisk 官方模块安装入口，不做重打包或脚本替换"

Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $StageRoot
New-Item -ItemType Directory -Force -Path $StageRoot | Out-Null
$ProbeRoot = Join-Path $WorkRoot "magisk_probe"
Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $ProbeRoot
New-Item -ItemType Directory -Force -Path $ProbeRoot | Out-Null

function Copy-ZipEntryToFile {
    param(
        [Parameter(Mandatory = $true)]$Entry,
        [Parameter(Mandatory = $true)][string]$Destination
    )
    $parent = Split-Path -Parent $Destination
    if (-not [string]::IsNullOrWhiteSpace($parent)) {
        New-Item -ItemType Directory -Force -Path $parent | Out-Null
    }
    $inputStream = $Entry.Open()
    $outputStream = [System.IO.File]::Open(
        $Destination,
        [System.IO.FileMode]::Create,
        [System.IO.FileAccess]::Write,
        [System.IO.FileShare]::None
    )
    try {
        $inputStream.CopyTo($outputStream)
    } finally {
        $outputStream.Dispose()
        $inputStream.Dispose()
    }
}

$propAbis = @()
if (-not [string]::IsNullOrWhiteSpace($abilist.Output)) {
    $propAbis = $abilist.Output.Split(",") | ForEach-Object { $_.Trim() } | Where-Object { $_ }
}
$candidates = @($propAbis + @("x86_64", "arm64-v8a", "x86", "armeabi-v7a") | Select-Object -Unique)
$selectedAbi = $null
$zip = [System.IO.Compression.ZipFile]::OpenRead($MagiskApk)
try {
    Invoke-Adb -Arguments @("shell", "rm", "-rf", "/data/local/tmp/mumu_magisk_probe") -Quiet | Out-Null
    Invoke-Adb -Arguments @("shell", "mkdir", "-p", "/data/local/tmp/mumu_magisk_probe") -Quiet | Out-Null

    foreach ($abi in $candidates) {
        $magiskPathInApk = "lib/$abi/libmagisk.so"
        $policyPathInApk = "lib/$abi/libmagiskpolicy.so"
        $busyboxPathInApk = "lib/$abi/libbusybox.so"

        # 使用 -ceq 做大小写敏感匹配。PowerShell 默认比较不区分大小写，
        # 而 APK/ZIP 条目名区分大小写。
        $magiskEntry = $zip.Entries | Where-Object { $_.FullName -ceq $magiskPathInApk } | Select-Object -First 1
        $policyEntry = $zip.Entries | Where-Object { $_.FullName -ceq $policyPathInApk } | Select-Object -First 1
        $busyboxEntry = $zip.Entries | Where-Object { $_.FullName -ceq $busyboxPathInApk } | Select-Object -First 1
        if ($null -eq $magiskEntry -or $null -eq $policyEntry -or $null -eq $busyboxEntry) { continue }

        Write-Step "探测 Magisk 二进制 ABI：$abi"
        $probeLocal = Join-Path $ProbeRoot ("magisk-" + $abi)
        Copy-ZipEntryToFile -Entry $magiskEntry -Destination $probeLocal
        Invoke-Adb -Arguments @("push", $probeLocal, "/data/local/tmp/mumu_magisk_probe/magisk") -Quiet | Out-Null
        Invoke-Adb -Arguments @("shell", "chmod", "0755", "/data/local/tmp/mumu_magisk_probe/magisk") -Quiet | Out-Null
        $probe = Invoke-Adb -Arguments @("shell", "/data/local/tmp/mumu_magisk_probe/magisk", "-c") -AllowFail -Quiet
        if ($probe.Code -eq 0 -and $probe.Output -match "MAGISK") {
            $selectedAbi = $abi
            Write-Step "已选择 ABI：$abi；版本：$($probe.Output)"
            break
        }
    }

    if ($null -eq $selectedAbi) {
        Fail "APK 内的 Magisk 二进制都无法在当前 Mumu 实例执行。可通过 -MagiskApk 指定与当前实例兼容的 Magisk APK。"
    }

    # 不只提取三个常驻二进制。Magisk 的模块安装入口会检查
    # /data/adb/magisk/util_functions.sh 和 busybox；官方 AVD live_setup 也会
    # 安装完整的 assets/*.sh、magiskboot 与 magiskinit。缺少这些文件会直接报
    # "Incomplete Magisk install"。
    $coreEntries = @{
        "magisk" = "lib/$selectedAbi/libmagisk.so"
        "magiskpolicy" = "lib/$selectedAbi/libmagiskpolicy.so"
        "busybox" = "lib/$selectedAbi/libbusybox.so"
        "magiskboot" = "lib/$selectedAbi/libmagiskboot.so"
        "magiskinit" = "lib/$selectedAbi/libmagiskinit.so"
    }
    foreach ($name in $coreEntries.Keys) {
        $entryPath = $coreEntries[$name]
        $entry = $zip.Entries | Where-Object { $_.FullName -ceq $entryPath } | Select-Object -First 1
        if ($null -eq $entry) { Fail "Magisk APK 缺少条目：$entryPath" }
        Copy-ZipEntryToFile -Entry $entry -Destination (Join-Path $StageRoot $name)
    }

    # 64 位系统同时准备 32 位 magisk applet，行为与 Magisk 官方 live_setup 一致。
    $abi32Map = @{
        "x86_64" = "x86"
        "arm64-v8a" = "armeabi-v7a"
    }
    if ($abi32Map.ContainsKey($selectedAbi)) {
        $abi32 = $abi32Map[$selectedAbi]
        $entryPath = "lib/$abi32/libmagisk.so"
        $entry = $zip.Entries | Where-Object { $_.FullName -ceq $entryPath } | Select-Object -First 1
        if ($null -ne $entry) {
            Copy-ZipEntryToFile -Entry $entry -Destination (Join-Path $StageRoot "magisk32")
        }
    }

    # 模块安装、管理器 Shell 初始化和卸载流程依赖这些官方运行时脚本。
    $runtimeAssets = @(
        "util_functions.sh",
        "boot_patch.sh",
        "addon.d.sh",
        "app_functions.sh",
        "uninstaller.sh",
        "module_installer.sh"
    )
    foreach ($asset in $runtimeAssets) {
        $entryPath = "assets/$asset"
        $entry = $zip.Entries | Where-Object { $_.FullName -ceq $entryPath } | Select-Object -First 1
        if ($null -eq $entry) { Fail "Magisk APK 缺少运行时脚本：$entryPath" }
        Copy-ZipEntryToFile -Entry $entry -Destination (Join-Path $StageRoot $asset)
    }

    # 正式版 Magisk 通常把 stub 放在 assets/stub.apk；同时保留按文件名查找的兼容逻辑。
    $stubEntry = $zip.Entries | Where-Object { $_.FullName -ceq "assets/stub.apk" } | Select-Object -First 1
    if ($null -eq $stubEntry) {
        $stubEntry = $zip.Entries | Where-Object { $_.Name -ceq "stub.apk" } | Select-Object -First 1
    }
    if ($null -ne $stubEntry) {
        Copy-ZipEntryToFile -Entry $stubEntry -Destination (Join-Path $StageRoot "stub.apk")
    } else {
        Write-Step "警告：APK 中未找到 stub.apk；核心 root 仍可安装，但管理器自动修复能力可能受限。"
    }
} finally {
    $zip.Dispose()
}

$requiredRuntimeFiles = @(
    "magisk", "magiskpolicy", "busybox", "magiskboot", "magiskinit",
    "util_functions.sh", "boot_patch.sh", "addon.d.sh", "app_functions.sh",
    "uninstaller.sh", "module_installer.sh"
)
foreach ($required in $requiredRuntimeFiles) {
    $candidate = Join-Path $StageRoot $required
    if (-not (Test-Path -LiteralPath $candidate) -or (Get-Item -LiteralPath $candidate).Length -le 0) {
        Fail "Magisk 运行时预检失败：缺少或为空 $required"
    }
}
$utilFunctionsText = Get-Content -Raw -LiteralPath (Join-Path $StageRoot "util_functions.sh")
if ($utilFunctionsText -notmatch '(?m)^MAGISK_VER_CODE=\d+') {
    Fail "Magisk APK 中的 util_functions.sh 没有版本元数据，拒绝继续。"
}
Write-Step "Magisk 完整运行时预检通过（核心二进制、安装脚本、版本元数据）"

$rcText = @'
on post-fs
    mkdir /debug_ramdisk 0755 root root
    mount tmpfs tmpfs /debug_ramdisk mode=0755

on post-fs-data
    exec u:r:su:s0 root root -- /system/bin/sh /data/adb/magisk_init.sh
    exec u:r:su:s0 root root -- /debug_ramdisk/magisk --daemon
    exec u:r:su:s0 root root -- /debug_ramdisk/magisk --post-fs-data

on boot
    exec u:r:su:s0 root root -- /debug_ramdisk/magisk --service

on property:sys.boot_completed=1
    exec u:r:su:s0 root root -- /debug_ramdisk/magisk --boot-complete
'@

$magiskCompatText = @'
#!/system/bin/sh
# MUMU_MAGISK_COMPAT_LAUNCHER_v1.0.1
# Keep Magisk discoverable in Android's standard PATH so official NeoZygisk can use
# Magisk as its sole userspace root implementation. KernelSU userspace is separately
# quarantined by magisk_init.sh; this launcher also makes recent KernelSU skip modules.
if [ -x /debug_ramdisk/magisk ]; then
    exec /debug_ramdisk/magisk "$@"
fi
if [ -x /data/adb/magisk/magisk ]; then
    exec /data/adb/magisk/magisk "$@"
fi
echo "Mumu Magisk runtime is not ready" >&2
exit 127
'@

$a12SuCompatText = @'
#!/system/bin/sh
# MUMU_A12_SU_COMPAT_v1.0.2
# MuMu Android 12 rewrites uid 1000 Java Runtime.exec("su") to /system/xbin/mu_bak,
# while its kernel ext4_readdir hides mu_bak so Magisk's /system/xbin tmpfs omits it.
# Provide /system/xbin/mu_bak inside Magisk's tmpfs delegating to /debug_ramdisk/su.
stop su_daemon 2>/dev/null || true
if ! grep -q ' /system/xbin ' /proc/mounts 2>/dev/null; then
    exit 0
fi
[ -e /system/xbin/su ] || exit 0
if [ -e /system/xbin/mu_bak ] && grep -q 'MUMU_A12_MU_BAK_COMPAT_v1.0.2' /system/xbin/mu_bak 2>/dev/null; then
    exit 0
fi
mount -o rw,remount /system/xbin 2>/dev/null || /debug_ramdisk/busybox mount -o rw,remount /system/xbin 2>/dev/null || exit 0
cat << 'EOF' > /system/xbin/mu_bak
#!/system/bin/sh
# MUMU_A12_MU_BAK_COMPAT_v1.0.2
if [ "$1" = "--daemon" ]; then
    setprop ctl.stop su_daemon 2>/dev/null || true
    exit 0
fi
if [ -x /debug_ramdisk/su ]; then
    exec /debug_ramdisk/su "$@"
fi
if [ -x /system/xbin/su ]; then
    exec /system/xbin/su "$@"
fi
echo "Mumu Magisk su runtime is not ready" >&2
exit 127
EOF
chmod 0755 /system/xbin/mu_bak
chown root:root /system/xbin/mu_bak 2>/dev/null || true
mount -o ro,remount /system/xbin 2>/dev/null || /debug_ramdisk/busybox mount -o ro,remount /system/xbin 2>/dev/null || true
exit 0
'@

$initText = @'
#!/system/bin/sh
export MAGISKTMP=/debug_ramdisk
export PATH=$MAGISKTMP/.magisk/busybox:/sbin:/system/bin:/system_ext/bin:/system/xbin:/vendor/bin:/odm/bin
MAGISKBIN=/data/adb/magisk
LOG=/data/local/tmp/magisk_init.log

log() {
    echo "[$(date '+%F %T')] $*" >> "$LOG"
}

# MuMu keeps the KernelSU kernel interface available even after its Root toggle is off.
# Official NeoZygisk treats KernelSU + Magisk as conflicting root implementations when
# /data/adb/ksud is still present. Preserve the original ksud once, then keep that path
# absent before Magisk runs module post-fs-data scripts.
PERSIST_BACKUP=/data/adb/mumu-magisk-backup
quarantine_ksu_userspace() {
    mkdir -p "$PERSIST_BACKUP" || return 1
    if [ -e /data/adb/ksud ] || [ -L /data/adb/ksud ]; then
        if [ ! -e "$PERSIST_BACKUP/ksud" ] && [ ! -L "$PERSIST_BACKUP/ksud" ]; then
            if ! mv /data/adb/ksud "$PERSIST_BACKUP/ksud" 2>>"$LOG"; then
                cp -af /data/adb/ksud "$PERSIST_BACKUP/ksud" 2>>"$LOG" || return 1
                rm -rf /data/adb/ksud 2>>"$LOG" || return 1
            fi
            chmod 0700 "$PERSIST_BACKUP/ksud" 2>/dev/null || true
            log "Backed up and quarantined KernelSU userspace daemon"
        else
            rm -rf /data/adb/ksud 2>>"$LOG" || return 1
            log "Removed a restored KernelSU userspace daemon; original backup retained"
        fi
    fi
    if [ -e /data/adb/ksud ] || [ -L /data/adb/ksud ]; then
        return 1
    fi
    log "Root implementation boundary ready: Magisk only"
    return 0
}

log "Starting Magisk initialization"
quarantine_ksu_userspace || { log "ERROR: unable to quarantine /data/adb/ksud"; exit 1; }
[ -x "$MAGISKBIN/magisk" ] || { log "Missing $MAGISKBIN/magisk"; exit 1; }

mkdir -p "$MAGISKTMP/.magisk/device" "$MAGISKTMP/.magisk/worker"
mkdir -p /data/adb/modules /data/adb/post-fs-data.d /data/adb/service.d
chmod 0755 "$MAGISKTMP/.magisk"
chmod 0711 "$MAGISKTMP/.magisk/device"

for file in magisk magisk32 magiskpolicy busybox; do
    [ -f "$MAGISKBIN/$file" ] || continue
    cp -af "$MAGISKBIN/$file" "$MAGISKTMP/$file" || exit 1
    chmod 0755 "$MAGISKTMP/$file"
done
if [ -f "$MAGISKBIN/stub.apk" ]; then
    cp -af "$MAGISKBIN/stub.apk" "$MAGISKTMP/stub.apk"
    chmod 0644 "$MAGISKTMP/stub.apk"
fi

ln -sf ./magisk "$MAGISKTMP/su"
ln -sf ./magisk "$MAGISKTMP/resetprop"
ln -sf ./magiskpolicy "$MAGISKTMP/supolicy"

if ! grep -q " $MAGISKTMP/.magisk/worker " /proc/mounts; then
    chmod 0000 "$MAGISKTMP/.magisk/worker"
    "$MAGISKTMP/busybox" mount -t tmpfs -o mode=0755 magisk "$MAGISKTMP/.magisk/worker" || true
fi
"$MAGISKTMP/busybox" mount --make-private "$MAGISKTMP/.magisk/worker" 2>/dev/null || true
chmod 0755 "$MAGISKTMP/.magisk/worker" 2>/dev/null || true

mkdir -p "$MAGISKTMP/.magisk/busybox"
"$MAGISKTMP/busybox" --install -s "$MAGISKTMP/.magisk/busybox"
export PATH=$MAGISKTMP/.magisk/busybox:$PATH

# 与 Magisk 官方 AVD live_setup 保持一致：config 表示运行时配置目录已就绪，
# live 标记当前属于 live/manual setup，而不是 boot image patch 安装。
touch "$MAGISKTMP/.magisk/config" "$MAGISKTMP/.magisk/live"
chmod 0644 "$MAGISKTMP/.magisk/config" "$MAGISKTMP/.magisk/live" 2>/dev/null || true

# MuMu Android 12's kernel exposes /proc/sys/fs/hide_su_switch; when MuMu's built-in
# Root toggle is off, RootManager writes "1" to it, making the kernel return ENOENT for
# /system/bin/su and /system/xbin/su for all processes (breaking MagiskSU). Reset the
# kernel switch to 0 and shadow it with a writable dummy file so RootManager writes
# succeed harmlessly while MagiskSU remains usable.
if [ -e /proc/sys/fs/hide_su_switch ] && ! grep -q ' /proc/sys/fs/hide_su_switch ' /proc/mounts 2>/dev/null; then
    echo 0 > /proc/sys/fs/hide_su_switch 2>/dev/null || true
    printf '0\n' > "$MAGISKTMP/.magisk/hide_su_switch" 2>/dev/null || true
    chmod 0666 "$MAGISKTMP/.magisk/hide_su_switch" 2>/dev/null || true
    if "$MAGISKTMP/busybox" mount --bind "$MAGISKTMP/.magisk/hide_su_switch" /proc/sys/fs/hide_su_switch 2>>"$LOG"; then
        log "Neutralized /proc/sys/fs/hide_su_switch for MagiskSU"
    else
        log "WARNING: failed to bind-mount /proc/sys/fs/hide_su_switch"
    fi
fi

log "Preinit device: $(MAKEDEV=1 "$MAGISKTMP/magisk" --preinit-device 2>&1)"

RULESCMD=""
rule="$MAGISKTMP/.magisk/preinit/sepolicy.rule"
[ -f "$rule" ] && RULESCMD="--apply $rule"
if [ -d /sys/fs/selinux ]; then
    if [ -f /vendor/etc/selinux/precompiled_sepolicy ]; then
        "$MAGISKTMP/magiskpolicy" --load /vendor/etc/selinux/precompiled_sepolicy --live --magisk $RULESCMD >> "$LOG" 2>&1 || true
    elif [ -f /sepolicy ]; then
        "$MAGISKTMP/magiskpolicy" --load /sepolicy --live --magisk $RULESCMD >> "$LOG" 2>&1 || true
    else
        "$MAGISKTMP/magiskpolicy" --live --magisk $RULESCMD >> "$LOG" 2>&1 || true
    fi
fi

# MUMU_MODULE_SEPOLICY_FIX_BEGIN
# MuMu live setup does not replace Android init with magiskinit. Load enabled
# module sepolicy.rule files before Magisk runs post-fs-data module scripts.
# NeoZygisk needs these rules for its ptrace-based Zygote injection.
for module_dir in /data/adb/modules/* /data/adb/modules_update/*; do
    [ -d "$module_dir" ] || continue
    [ -f "$module_dir/disable" ] && continue
    [ -f "$module_dir/remove" ] && continue
    [ -r "$module_dir/sepolicy.rule" ] || continue
    log "Applying module sepolicy: $module_dir/sepolicy.rule"
    if ! "$MAGISKTMP/magiskpolicy" --live --apply "$module_dir/sepolicy.rule" >> "$LOG" 2>&1; then
        log "WARNING: failed to apply $module_dir/sepolicy.rule"
    fi
done
# MUMU_MODULE_SEPOLICY_FIX_END

log "Magisk initialization complete"
exit 0
'@

$remoteInstallText = @'
#!/system/bin/sh
LOG=/data/local/tmp/mumu-magisk-oneclick.log
: > "$LOG"

log() {
    echo "[Mumu Installer] $*"
    echo "[$(date '+%F %T')] $*" >> "$LOG"
}

fail() {
    log "ERROR: $*"
    exit 1
}

log "Checking root"
id | grep -q 'uid=0' || fail "adbd is not root"

BACKUP=/data/local/tmp/mumu_magisk_backup
PERSIST_BACKUP=/data/adb/mumu-magisk-backup
rm -rf "$BACKUP"
mkdir -p "$BACKUP" "$PERSIST_BACKUP"
[ -f /system/etc/init/magisk.rc ] && cp -af /system/etc/init/magisk.rc "$BACKUP/magisk.rc.old"
[ -f /data/adb/magisk_init.sh ] && cp -af /data/adb/magisk_init.sh "$BACKUP/magisk_init.sh.old"
[ -f /data/adb/magisk.db ] && cp -af /data/adb/magisk.db "$BACKUP/magisk.db.old"
if [ -e /system/bin/magisk ] && ! grep -q 'MUMU_MAGISK_COMPAT_LAUNCHER_v1.0.1' /system/bin/magisk 2>/dev/null; then
    rm -rf "$PERSIST_BACKUP/system-bin-magisk"
    cp -af /system/bin/magisk "$PERSIST_BACKUP/system-bin-magisk" || fail "backup existing /system/bin/magisk"
    log "Backed up existing /system/bin/magisk"
fi

# Closing MuMu's Root switch does not remove the KernelSU kernel interface. NeoZygisk
# also requires /data/adb/ksud for KernelSU detection, so make that path absent while
# preserving the original executable for uninstall/rollback.
if [ -e /data/adb/ksud ] || [ -L /data/adb/ksud ]; then
    if [ ! -e "$PERSIST_BACKUP/ksud" ] && [ ! -L "$PERSIST_BACKUP/ksud" ]; then
        mv /data/adb/ksud "$PERSIST_BACKUP/ksud" || fail "backup and quarantine /data/adb/ksud"
        chmod 0700 "$PERSIST_BACKUP/ksud" 2>/dev/null || true
        log "Backed up and quarantined KernelSU userspace daemon"
    else
        rm -rf /data/adb/ksud || fail "remove restored /data/adb/ksud"
        log "Removed restored KernelSU userspace daemon; original backup retained"
    fi
fi
[ ! -e /data/adb/ksud ] && [ ! -L /data/adb/ksud ] || fail "KernelSU userspace path still exists"

# MuMu Android 12 ships Koush Superuser binaries at /system/bin/su and /system/xbin/su
# (and MuMu's /system/etc/init.sh deletes them without backup when magisk.rc exists).
# Back them up once and remove them before Magisk provides su so uninstall can restore
# them cleanly and no stale su binary conflicts with MagiskSU.
for su_bin in /system/bin/su /system/xbin/su; do
    [ -f "$su_bin" ] && [ ! -L "$su_bin" ] || continue
    if grep -aq '/dev/com.koushikdutta.superuser/.daemon' "$su_bin" 2>/dev/null; then
        bname=$(echo "$su_bin" | sed 's#^/##; s#/#-#g')
        if [ ! -e "$PERSIST_BACKUP/$bname" ]; then
            cp -af "$su_bin" "$PERSIST_BACKUP/$bname" || fail "backup $su_bin"
        fi
        rm -f "$su_bin" || fail "remove built-in $su_bin"
        log "Backed up and removed MuMu built-in Superuser binary: $su_bin"
    fi
done

mkdir -p /data/adb/magisk || fail "cannot create /data/adb/magisk"

# 安装完整 Magisk 运行时，而不是只放 magisk/magiskpolicy/busybox。
# magisk --install-module 会硬性检查 util_functions.sh；官方 live_setup 也会
# 把 assets/*.sh、magiskboot、magiskinit 一并放入 MAGISKBIN。
for file in magisk magisk32 magiskpolicy busybox magiskboot magiskinit util_functions.sh boot_patch.sh addon.d.sh app_functions.sh uninstaller.sh module_installer.sh stub.apk; do
    [ -f "/data/local/tmp/mumu_magisk_stage/$file" ] || continue
    cp -af "/data/local/tmp/mumu_magisk_stage/$file" "/data/adb/magisk/$file" || fail "copy $file"
done

for file in magisk magiskpolicy busybox magiskboot magiskinit util_functions.sh; do
    [ -s "/data/adb/magisk/$file" ] || fail "incomplete Magisk runtime: missing $file"
done
chmod 0755 /data/adb/magisk/magisk /data/adb/magisk/magiskpolicy /data/adb/magisk/busybox /data/adb/magisk/magiskboot /data/adb/magisk/magiskinit /data/adb/magisk/*.sh
[ -f /data/adb/magisk/magisk32 ] && chmod 0755 /data/adb/magisk/magisk32
[ -f /data/adb/magisk/stub.apk ] && chmod 0644 /data/adb/magisk/stub.apk

# 在产生持久化改动之前检查脚本与版本占位符，避免把半成品写入模块目录。
/data/adb/magisk/busybox sh -n /data/adb/magisk/util_functions.sh || fail "util_functions.sh syntax"
grep -q '^MAGISK_VER_CODE=' /data/adb/magisk/util_functions.sh || fail "util_functions.sh has no version metadata"

cp -af /data/local/tmp/magisk.rc /system/etc/init/magisk.rc || fail "install magisk.rc"
cp -af /data/local/tmp/magisk_init.sh /data/adb/magisk_init.sh || fail "install magisk_init.sh"
cp -af /data/local/tmp/magisk-compat /system/bin/magisk || fail "install /system/bin/magisk compatibility launcher"
chmod 0644 /system/etc/init/magisk.rc
chmod 0755 /data/adb/magisk_init.sh /system/bin/magisk
chown root:root /system/etc/init/magisk.rc /data/adb/magisk_init.sh /system/bin/magisk /data/adb/magisk/* 2>/dev/null || true
restorecon /system/etc/init/magisk.rc /data/adb/magisk_init.sh /system/bin/magisk /data/adb/magisk/* 2>/dev/null || true
grep -q 'MUMU_MAGISK_COMPAT_LAUNCHER_v1.0.1' /system/bin/magisk || fail "compatibility launcher marker missing"
log "Installed Magisk compatibility launcher; KernelSU userspace is quarantined so NeoZygisk detects Magisk only"

[ -x /debug_ramdisk/magisk ] && /debug_ramdisk/magisk --stop 2>/dev/null || true
mkdir -p /debug_ramdisk
if ! grep -q ' /debug_ramdisk ' /proc/mounts; then
    mount -t tmpfs -o mode=0755 tmpfs /debug_ramdisk || fail "mount /debug_ramdisk"
fi

/system/bin/sh /data/adb/magisk_init.sh || fail "magisk_init.sh"
/debug_ramdisk/magisk --daemon || fail "start magisk daemon"
sleep 1
/debug_ramdisk/magisk --post-fs-data || fail "post-fs-data"
/debug_ramdisk/magisk --service || true
if grep -q '/system/xbin/mu_bak' /system/etc/init/hw/init.x86.rc 2>/dev/null || [ "$(getprop ro.build.version.release | cut -d. -f1)" = "12" ]; then
    mkdir -p /data/adb/service.d || fail "cannot create /data/adb/service.d"
    cp -af /data/local/tmp/mumu-a12-su-compat.sh /data/adb/service.d/mumu-a12-su-compat.sh || fail "install mumu-a12-su-compat.sh"
    chmod 0755 /data/adb/service.d/mumu-a12-su-compat.sh
    chown root:root /data/adb/service.d/mumu-a12-su-compat.sh 2>/dev/null || true
    restorecon /data/adb/service.d/mumu-a12-su-compat.sh 2>/dev/null || true
    /system/bin/sh /data/adb/service.d/mumu-a12-su-compat.sh || fail "run mumu-a12-su-compat.sh"
    log "Installed MuMu Android 12 /system/xbin/mu_bak MagiskSU compatibility bridge"
fi
[ "$(getprop sys.boot_completed)" = "1" ] && /debug_ramdisk/magisk --boot-complete || true
/debug_ramdisk/magisk --restorecon 2>/dev/null || true

log "Magisk version: $(/debug_ramdisk/magisk -v 2>&1)"
/debug_ramdisk/su -c id || fail "MagiskSU verification"

# NeoZygisk replaces built-in Zygisk in this unsupported emulator setup.
# This installer is already running as uid 0, so call magisk directly. Avoid nested
# su -c quoting: Android mksh would parse SQL parentheses as shell syntax.
/debug_ramdisk/magisk --sqlite "INSERT OR REPLACE INTO settings SELECT 'zygisk',0;" || true

# MuMu Android 15 (system_server / com.mumu.store, uid 1000) and Android 12
# (com.netease.nemu_vapi_android.nemu / com.mumu.store, uid 1000) execute `su` to run
# `new.mount.nemusf` for host/drag-and-drop APK installs and system vapi operations.
# Once Magisk replaces built-in Root and MuMu's built-in root framework is bypassed,
# MagiskSU rejects uid 1000 by default (especially Magisk v31+, where default SuPolicy is
# Deny), causing APK installs to fail ("apk文件解析失败" / errcode 7001 or 12035).
/debug_ramdisk/magisk --sqlite "INSERT OR REPLACE INTO policies (uid,policy,until,logging,notification) VALUES (1000,2,0,0,0);" || fail "grant MagiskSU policy for MuMu system uid 1000"
if ! /debug_ramdisk/magisk --sqlite "SELECT uid,policy FROM policies WHERE uid=1000;" 2>/dev/null | grep -q 'uid=1000|policy=2'; then
    fail "MagiskSU policy for MuMu system uid 1000 was not persisted"
fi
log "Granted MagiskSU policy for MuMu system uid 1000 (logging=0, notification=0)"

install_module_zip() {
    name="$1"
    zipfile="$2"
    [ -s "$zipfile" ] || fail "$name zip missing"

    modid=$(/data/adb/magisk/busybox unzip -p "$zipfile" module.prop 2>/dev/null | sed -n 's/^id=//p' | head -n 1 | tr -d '\015')
    [ -n "$modid" ] || fail "$name module.prop/id missing"
    log "Installing $name (id=$modid)"

    # 完整重装：清除上一次未完成的更新目录，避免旧文件与新模块混装。
    rm -rf "/data/adb/modules_update/$modid"
    rm -f "/data/adb/modules/$modid/disable" "/data/adb/modules/$modid/remove" 2>/dev/null || true

    # 首选 Magisk 官方入口。若某个版本的 CLI 环境检查仍不兼容手工 live setup，
    # 直接执行同一份官方 util_functions.sh 作为等价回退，并保留完整输出。
    if ! /debug_ramdisk/magisk --install-module "$zipfile"; then
        log "$name: Magisk CLI installer failed; trying official util_functions fallback"
        OUTFD=1 ZIPFILE="$zipfile" ASH_STANDALONE=1 MAGISKTMP=/debug_ramdisk PATH=/debug_ramdisk:/data/adb/magisk:$PATH /data/adb/magisk/busybox sh -c '. /data/adb/magisk/util_functions.sh; install_module' || fail "$name install"
    fi

    if [ ! -s "/data/adb/modules_update/$modid/module.prop" ] && [ ! -s "/data/adb/modules/$modid/module.prop" ]; then
        fail "$name installer returned success but module was not staged"
    fi
    log "$name staged successfully"
}

install_module_zip "NeoZygisk" /data/local/tmp/NeoZygisk.zip
install_module_zip "Vector" /data/local/tmp/Vector.zip

# NeoZygisk ZIP is installed as supplied. Duplicate execution is prevented at the
# root-framework boundary by /system/bin/magisk, not by changing third-party files.
NEODIR=""
[ -d /data/adb/modules_update/zygisksu ] && NEODIR=/data/adb/modules_update/zygisksu
[ -z "$NEODIR" ] && [ -d /data/adb/modules/zygisksu ] && NEODIR=/data/adb/modules/zygisksu
[ -n "$NEODIR" ] || fail "NeoZygisk module directory missing after install"
[ -s "$NEODIR/post-fs-data.sh" ] || fail "NeoZygisk post-fs-data.sh missing after install"
[ -s "$NEODIR/service.sh" ] || fail "NeoZygisk service.sh missing after install"
for d in /data/adb/modules/zygisksu /data/adb/modules_update/zygisksu /data/adb/modules/zygisk_vector /data/adb/modules_update/zygisk_vector; do
    [ -d "$d" ] || continue
    rm -f "$d/disable" "$d/remove"
done
rm -rf /data/adb/neozygisk-mumu-guard 2>/dev/null || true
log "Official NeoZygisk module staged without modifying its scripts"
log "Root conflict prevention: /data/adb/ksud quarantined; /system/bin/magisk remains the only detected userspace root"
log "Duplicate module execution prevention is provided by the system Magisk compatibility launcher"

log "Installation staged successfully. Reboot is required."
exit 0
'@

$rcPath = Join-Path $WorkRoot "magisk.rc"
$initPath = Join-Path $WorkRoot "magisk_init.sh"
$magiskCompatPath = Join-Path $WorkRoot "magisk-compat"
$a12SuCompatPath = Join-Path $WorkRoot "mumu-a12-su-compat.sh"
$remoteInstallerPath = Join-Path $WorkRoot "mumu-magisk-install.sh"
Write-Utf8NoBom -Path $rcPath -Content $rcText
Write-Utf8NoBom -Path $initPath -Content $initText
Write-Utf8NoBom -Path $magiskCompatPath -Content $magiskCompatText
Write-Utf8NoBom -Path $a12SuCompatPath -Content $a12SuCompatText
Write-Utf8NoBom -Path $remoteInstallerPath -Content $remoteInstallText

Write-Step "上传 Magisk 文件和模块"
Invoke-Adb -Arguments @("shell", "rm", "-rf", "/data/local/tmp/mumu_magisk_stage") -Quiet | Out-Null
Invoke-Adb -Arguments @("shell", "mkdir", "-p", "/data/local/tmp/mumu_magisk_stage") -Quiet | Out-Null
# 上传所有已从 APK 精确提取的运行时文件，避免后续新增资产时再次漏传。
Get-ChildItem -LiteralPath $StageRoot -File | ForEach-Object {
    Invoke-Adb -Arguments @("push", $_.FullName, "/data/local/tmp/mumu_magisk_stage/$($_.Name)") -Quiet | Out-Null
}
Invoke-Adb -Arguments @("push", $rcPath, "/data/local/tmp/magisk.rc") -Quiet | Out-Null
Invoke-Adb -Arguments @("push", $initPath, "/data/local/tmp/magisk_init.sh") -Quiet | Out-Null
Invoke-Adb -Arguments @("push", $magiskCompatPath, "/data/local/tmp/magisk-compat") -Quiet | Out-Null
Invoke-Adb -Arguments @("push", $a12SuCompatPath, "/data/local/tmp/mumu-a12-su-compat.sh") -Quiet | Out-Null
Invoke-Adb -Arguments @("push", $remoteInstallerPath, "/data/local/tmp/mumu-magisk-install.sh") -Quiet | Out-Null
Invoke-Adb -Arguments @("push", $NeoZygiskZip, "/data/local/tmp/NeoZygisk.zip") -Quiet | Out-Null
Invoke-Adb -Arguments @("push", $VectorZip, "/data/local/tmp/Vector.zip") -Quiet | Out-Null
Invoke-Adb -Arguments @("shell", "chmod", "0755", "/data/local/tmp/mumu-magisk-install.sh", "/data/local/tmp/magisk_init.sh", "/data/local/tmp/magisk-compat", "/data/local/tmp/mumu-a12-su-compat.sh", "/data/local/tmp/mumu_magisk_stage/busybox") -Quiet | Out-Null

# 先在临时目录验证官方 Magisk 模块安装运行时；此阶段尚未改写 /system 或 /data/adb。
Write-Step "在设备端预检 Magisk 完整运行时"
Invoke-Adb -Arguments @("shell", "/data/local/tmp/mumu_magisk_stage/busybox", "sh", "-n", "/data/local/tmp/mumu_magisk_stage/util_functions.sh") -Quiet | Out-Null
$runtimeVersionCheck = Invoke-Adb -Arguments @("shell", "grep", "-E", "^MAGISK_VER_CODE=[0-9]+", "/data/local/tmp/mumu_magisk_stage/util_functions.sh") -Quiet
if ($runtimeVersionCheck.Output -notmatch "MAGISK_VER_CODE=") {
    Fail "设备端运行时预检失败：util_functions.sh 缺少 MAGISK_VER_CODE。"
}

# Validate the generated Android shell scripts before making persistent changes.
# This catches quoting/syntax regressions while the operation is still reversible.
Write-Step "在设备端执行 shell 语法检查"
Invoke-Adb -Arguments @("shell", "sh", "-n", "/data/local/tmp/magisk_init.sh") -Quiet | Out-Null
Invoke-Adb -Arguments @("shell", "sh", "-n", "/data/local/tmp/magisk-compat") -Quiet | Out-Null
Invoke-Adb -Arguments @("shell", "sh", "-n", "/data/local/tmp/mumu-a12-su-compat.sh") -Quiet | Out-Null
Invoke-Adb -Arguments @("shell", "sh", "-n", "/data/local/tmp/mumu-magisk-install.sh") -Quiet | Out-Null

Write-Step "执行远端安装（沿用已验证的 /system 写入通道：$script:SystemWriteChannel）"
switch ($script:SystemWriteChannel) {
    "adbd" {
        $remoteRun = Invoke-Adb -Arguments @("shell", "/data/local/tmp/mumu-magisk-install.sh")
    }
    "su-c" {
        $remoteRun = Invoke-Adb -Arguments @("shell", "su", "-c", "/data/local/tmp/mumu-magisk-install.sh")
    }
    "su0" {
        $remoteRun = Invoke-Adb -Arguments @("shell", "su", "0", "/data/local/tmp/mumu-magisk-install.sh")
    }
    default {
        Fail "未知的 system 写入通道：$script:SystemWriteChannel"
    }
}

$localBackup = Join-Path $BackupRoot $Stamp
New-Item -ItemType Directory -Force -Path $localBackup | Out-Null
Invoke-Adb -Arguments @("pull", "/data/local/tmp/mumu_magisk_backup", $localBackup) -AllowFail -Quiet | Out-Null

Write-Step "安装/更新 Magisk 管理器 APK"
$apkInstall = Invoke-Adb -Arguments @("install", "-r", $MagiskApk) -AllowFail
if ($apkInstall.Code -ne 0 -and $apkInstall.Output -match "INSTALL_FAILED_UPDATE_INCOMPATIBLE") {
    if ($ReplaceManager) {
        Write-Step "管理器签名不兼容，按 -ReplaceManager 卸载旧管理器"
        Invoke-Adb -Arguments @("uninstall", "com.topjohnwu.magisk") -AllowFail | Out-Null
        Invoke-Adb -Arguments @("install", $MagiskApk) | Out-Null
    } else {
        Write-Host "管理器 APK 签名不兼容。核心已安装；可重新运行并加 -ReplaceManager，或手动卸载旧管理器后安装。"
    }
}

if ($NoReboot) {
    Write-Step "已按 -NoReboot 跳过重启。NeoZygisk 与 Vector 必须手动重启设备后才能加载。"
    Write-Host "请稍后在 Mumu 中点击“重启设备”，"
    Write-Host "日志：$HostLog"
    exit 0
}

$beforeRebootBootId = Get-DeviceBootId
if ($AutoReboot) {
    Write-Step "按 -AutoReboot 尝试通过 ADB 重启 Mumu 实例"
    Invoke-Adb -Arguments @("reboot") -AllowFail -Quiet | Out-Null
    try {
        Wait-ForRestartCompletion -PreviousBootId $beforeRebootBootId -TimeoutSeconds $BootTimeoutSeconds
    } catch {
        Write-Host "ADB 重启未能确认完成，将改为人工重启。" -ForegroundColor Yellow
        Request-ManualMumuRestart -PreviousBootId $beforeRebootBootId -Reason "ADB 重启未成功或响应过慢，请改为在 Mumu 中手动点击“重启设备”。"
    }
} else {
    Request-ManualMumuRestart -PreviousBootId $beforeRebootBootId -Reason "Magisk、NeoZygisk 和 Vector 已写入；必须进行一次完整设备重启才能加载。"
}
Enable-AdbRoot -AllowManualRestart

Write-Step "验证 Magisk"
$magiskVersion = Invoke-Adb -Arguments @("shell", "/debug_ramdisk/magisk", "-v") -AllowFail
$suCheck = Invoke-Adb -Arguments @("shell", "/debug_ramdisk/su", "-c", "id") -AllowFail

Write-Step "验证 NeoZygisk / Vector"
$verifyModulesPath = Join-Path $WorkRoot "mumu-verify-modules.sh"
$verifyModulesText = @'
#!/system/bin/sh

echo "===== module metadata ====="
for f in /data/adb/modules/*/module.prop; do
    [ -f "$f" ] || continue
    echo "====$f"
    cat "$f"
done

echo "===== unloaded markers ====="
find /data/adb/modules -path '*/zygisk/unloaded' -print 2>/dev/null || true

echo "===== root implementation boundary ====="
if [ -e /data/adb/ksud ] || [ -L /data/adb/ksud ]; then
    echo "ERROR: /data/adb/ksud still exists"
    ls -lZ /data/adb/ksud 2>/dev/null || ls -l /data/adb/ksud 2>/dev/null || true
else
    echo "KernelSU userspace: quarantined"
fi
if [ -e /data/adb/mumu-magisk-backup/ksud ] || [ -L /data/adb/mumu-magisk-backup/ksud ]; then
    echo "KernelSU backup: present"
    ls -lZ /data/adb/mumu-magisk-backup/ksud 2>/dev/null || ls -l /data/adb/mumu-magisk-backup/ksud 2>/dev/null || true
fi

echo "===== Magisk compatibility launcher ====="
ls -lZ /system/bin/magisk 2>/dev/null || ls -l /system/bin/magisk 2>/dev/null || true
grep 'MUMU_MAGISK_COMPAT_LAUNCHER_v1.0.1' /system/bin/magisk 2>/dev/null || true
/system/bin/magisk -v 2>/dev/null || true
/system/bin/magisk -V 2>/dev/null || true

echo "===== MuMu system SU policy (uid 1000) ====="
/debug_ramdisk/magisk --sqlite "SELECT uid,policy,until,logging,notification FROM policies WHERE uid=1000;" 2>/dev/null || true

if [ -f /data/adb/service.d/mumu-a12-su-compat.sh ] || [ -e /proc/sys/fs/hide_su_switch ]; then
    echo "===== MuMu Android 12 SU compatibility ====="
    ls -lZ /system/xbin/mu_bak 2>/dev/null || ls -l /system/xbin/mu_bak 2>/dev/null || true
    grep 'MUMU_A12_MU_BAK_COMPAT_v1.0.2' /system/xbin/mu_bak 2>/dev/null || true
    grep ' /proc/sys/fs/hide_su_switch ' /proc/mounts 2>/dev/null || true
fi

echo "===== NeoZygisk runtime status ====="
cat /data/adb/neozygisk/module.prop 2>/dev/null || true

echo "===== init tracer and monitor count ====="
grep '^TracerPid:' /proc/1/status 2>/dev/null || true
ps -A -o NAME,ARGS 2>/dev/null | grep -c '[z]ygisk-ptrace.*monitor' 2>/dev/null || true

echo "===== process topology ====="
ps -A -o USER,PID,PPID,NAME,ARGS 2>/dev/null || ps -A -o USER,PID,PPID,NAME,CMD 2>/dev/null || ps -A

echo "===== Vector LSPosed data ====="
ls -la /data/adb/lspd 2>/dev/null || true
'@
Write-Utf8NoBom -Path $verifyModulesPath -Content $verifyModulesText
Invoke-Adb -Arguments @("push", $verifyModulesPath, "/data/local/tmp/mumu-verify-modules.sh") -Quiet | Out-Null
Invoke-Adb -Arguments @("shell", "chmod", "0755", "/data/local/tmp/mumu-verify-modules.sh") -Quiet | Out-Null
$frameworkCheck = Invoke-Adb -Arguments @("shell", "/debug_ramdisk/su", "-c", "/data/local/tmp/mumu-verify-modules.sh") -AllowFail

Write-Host ""
Write-Host (Msg "res_title")
Write-Host "Magisk: $($magiskVersion.Output)"
Write-Host "SU: $($suCheck.Output)"
Write-Host $frameworkCheck.Output
$neoStatusLine = ($frameworkCheck.Output -split "`r?`n" | Where-Object { $_ -match 'zygote64:' } | Select-Object -First 1)
if (-not [string]::IsNullOrWhiteSpace($neoStatusLine) -and $neoStatusLine -match 'injected' -and $neoStatusLine -notmatch 'not injected') {
    Write-Host (Msg "neo_ok") -ForegroundColor Green
} elseif (-not [string]::IsNullOrWhiteSpace($neoStatusLine)) {
    Write-Host "NeoZygisk: $neoStatusLine" -ForegroundColor Yellow
    Write-Host (Msg "neo_wait") -ForegroundColor Yellow
} else {
    Write-Host (Msg "neo_none") -ForegroundColor Yellow
}
Write-Host ((Msg "log_host") + $HostLog)
Write-Host (Msg "log_dev")

Write-Step "Open Magisk App"
$managerCheck = Invoke-Adb -Arguments @("shell", "pm", "path", "com.topjohnwu.magisk") -AllowFail -Quiet
if ($managerCheck.Code -eq 0 -and $managerCheck.Output -match "package:") {
    Invoke-Adb -Arguments @("shell", "monkey", "-p", "com.topjohnwu.magisk", "-c", "android.intent.category.LAUNCHER", "1") -AllowFail -Quiet | Out-Null
} else {
    Write-Host (Msg "no_mgr") -ForegroundColor Yellow
}

Write-Host ""
Write-Host (Msg "mag_title") -ForegroundColor Cyan
Write-Host (Msg "mag1")
Write-Host (Msg "mag2")
Write-Host (Msg "mag3")
Write-Host (Msg "mag4")
Write-Host ""
Write-Host (Msg "mm_title") -ForegroundColor Cyan
Write-Host (Msg "mm1")
Write-Host (Msg "mm2")
Write-Host (Msg "mm3")
Write-Host (Msg "mm4")
