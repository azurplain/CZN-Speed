# CZN-Speed

<p align="center">
  <a href="README.md">简体中文</a> · <b>繁體中文</b> · <a href="README_en.md">English</a> · <a href="README_ja.md">日本語</a> · <a href="README_ko.md">한국어</a>
</p>

面向 **MuMu 模擬器 12 / 15（Android 12 & 15，相容國際版與陸服版 MuMu）** 的《卡厄思夢境》（*Chaos Zero Nightmare* **國際服 & 陸服**）外部時間軸流速控制台。

基於跨進程虛擬記憶體讀寫與動態引擎偏移解析，直接調整底層 Cocos 引擎 `Scheduler` 時間縮放係數，**不向目標遊戲進程注入 Frida 或任何第三方 `.so` 動態庫**，並透過 `adb shell su -c` 執行，退出時自動恢復原速並清理暫存工作階段。

---

## 核心特性

- **無侵入外部控制**：零進程內模組注入、零 `ptrace` 除錯附加（`TracerPid=0`），避免傳統 Hook 帶來的記憶體模組痕跡。
- **全場景最高 `10.0×` 流速疊加**：支援戰鬥、劇情對話、事件演出與 UI 動畫加速；倍率直接疊加在遊戲內建速度之上（如內建 `2.0×` 疊加額外 `1.5×` = 實際 `3.0×`）。
- **不鎖遊戲小版本**：內建國際服與陸服已驗證配置，遇到遊戲更新導致 `libssr.so` 變更時，自動透過 `engine_layout.py` 解析 `.dynsym` 與 ARM64 指令定位最新偏移並快取；僅當引擎結構大改無法安全定位時才主動報警中止。
- **智慧自動保護（Auto-Guard）**：
  - 採用純核心 `procfs`（`/proc/<pid>/oom_score_adj` + `/proc/<pid>/stat`）偵測前後台，**不呼叫 `dumpsys activity activities`**，規避 Android 15 `system_server` 崩潰風險。
  - 切至背景、進入雙人連線模式（`multiplay`）、彈出 **靈光一閃 / 選卡 / 劇情選項 / 小遊戲** 時自動降回 `1.0×` 原速防止卡牌不顯示或按鈕卡死，離開後自動恢復倍率。
- **四語控制台與快捷工具**：支援 **简体中文 / 繁體中文 / English / 日本語** 即時切換；內建 **「指定 MuMu 目錄」**、**「修復 Magisk」**（自動偵測 ADB 與橋接 IP）與全域熱鍵（`Alt+1`~`Alt+5`）。

---

## 快速開始

1. **PC 環境**：Windows 10/11、Python 3.12+、MuMu 模擬器 12 / 15（已開啟內建 Root 或安裝 [Magisk + NeoZygisk + 強制黑名單](https://github.com/Bascter-Main/mumu_magisk_lsposed_oneclick)）。
2. **啟動**：開啟模擬器並進入《卡厄思夢境》（國際服或陸服），雙擊 **`啟動倍速控制台.bat`**（或右鍵執行 **`創建桌面快捷方式.ps1`** 建立桌面圖示）。
3. **Magisk 修復**：若更新 MuMu 導致 Magisk 失效，可點擊控制台 **「修復 Magisk」** 或執行 `.\tools\Run-MagiskSetup.ps1`，腳本會自動帶入 `adb.exe` 並預填模擬器橋接 IP。

### 快捷鍵

| 快捷鍵 | 功能 | 說明 |
| :--- | :--- | :--- |
| **`Alt + 1`** | 恢復原速（`1.0×`） | 取消所有額外疊加倍率 |
| **`Alt + 2`** | 額外 `1.5×` | 疊加內建 `2.0×` = 實際 `3.0×`（推薦日常推圖） |
| **`Alt + 3`** | 額外 `2.0×` | 疊加內建 `2.0×` = 實際 `4.0×` |
| **`Alt + 4`** | 額外 `5.0×` | 疊加內建 `2.0×` = 實際 `10.0×` |
| **`Alt + 5`** | 額外 `10.0×` | 最高檔位（介面滑桿支援 `1.0× ~ 10.0×` 以 `0.5×` 微調） |

---

## 從原始碼建置 `native-clock`

```powershell
.\native\build.ps1
# 或指定 Zig 0.15.2 路徑
.\native\build.ps1 -ZigPath "C:\path\to\zig.exe"
```

---

## 贊賞支持

<p align="center">
  <img src="assets/donate_qr.png" alt="WeChat Support QR" width="220" />
</p>
