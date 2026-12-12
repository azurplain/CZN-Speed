$ErrorActionPreference = 'Stop'
$ProjectDir = $PSScriptRoot
$TargetBat = Join-Path $ProjectDir '启动倍速控制台.bat'
$DesktopDir = [Environment]::GetFolderPath('Desktop')

$WshShell = New-Object -ComObject WScript.Shell
$LnkPath = Join-Path $DesktopDir '卡厄思倍速控制台.lnk'
$Shortcut = $WshShell.CreateShortcut($LnkPath)
$Shortcut.TargetPath = $TargetBat
$Shortcut.WorkingDirectory = $ProjectDir
$Shortcut.WindowStyle = 7
$Shortcut.Description = 'CZN-Speed 卡厄思梦境外部倍速控制台'
$Shortcut.IconLocation = 'shell32.dll,249'
$Shortcut.Save()
Write-Host "已生成桌面快捷方式: $LnkPath"
