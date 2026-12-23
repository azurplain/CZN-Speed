# CZN-Speed

<p align="center">
  <a href="README.md">简体中文</a> · <a href="README_zh-TW.md">繁體中文</a> · <b>English</b> · <a href="README_ja.md">日本語</a> · <a href="README_ko.md">한국어</a>
</p>

An external timeline speed console for *Chaos Zero Nightmare* (**Global & CN servers**) running on **MuMu Player 12 / 15 (Android 12 & 15, Global & CN editions)**.

It adjusts the underlying Cocos engine `Scheduler::timeScale` via cross-process virtual memory (`process_vm_readv` / `process_vm_writev`) with **zero in-process `.so`/Frida injection** and **zero `ptrace` attachment (`TracerPid=0`)**, automatically restoring vanilla speed and cleaning up temporary session files on exit.

---

## Key Features

- **Zero-Injection External Control**: No Frida, no injected shared libraries, no `ptrace` attach; runs a static `x86_64-linux-musl` helper in a `0700` temporary directory via `adb shell su -c`.
- **Up to `10.0×` Extra Multiplier**: Applies across battles, dialogues, events, and UI transitions (stacks with in-game `2.0×` speed). Supports 5 global hotkeys (`Alt+1`–`Alt+5`) and a fine `0.5×` slider (`1.0×`–`10.0×`).
- **Version-Agnostic Dynamic Offset Resolver**: Automatically parses `.dynsym` symbols and ARM64 instructions from `libssr.so` (`engine_layout.py`) when the game updates, caching verified layouts locally and aborting safely if structural offsets break.
- **Multi-MuMu & Dual-Server Auto-Discovery**: Automatically detects MuMu 12 / 15 (Global `MuMuPlayer` & CN `MuMu`) and both `com.smilegate.chaoszero.stove.google` (Global) and `com.tencent.czn` (CN), with manual directory picker (`MuMu Dir` / `--adb` / `MUMU_ADB`).
- **Stability & Auto-Guard Protection**:
  - Uses pure kernel `procfs` (`/proc/<pid>/oom_score_adj` + `/proc/<pid>/stat`) instead of `dumpsys activity activities`, avoiding MuMu Android 15 `system_server` crashes.
  - Automatically drops back to `1.0×` when the game goes to background, enters **Co-Op Multiplay**, or opens **Spark / Card Select / Story Select / Minigame** popups, then restores your target speed afterward.
- **4-Language Dark UI & Magisk Fix Helper**: Live language switching (**简体中文 / 繁體中文 / English / 日本語**) plus one-click `tools/Run-MagiskSetup.ps1` that auto-locates `adb.exe` and detects the MuMu bridge IP.

---

## Quick Start

### Option A: Portable EXE Package (Recommended, No Python Required)
1. Download `CZN-Speed-v4.1.6-win64.zip` from [Releases](https://github.com/azurplain/CZN-Speed/releases/latest) and extract it anywhere.
2. Double-click **`CZN-Speed.exe`** anytime (even before starting the game); it auto-detects MuMu 12 / 15 and *Chaos Zero Nightmare* (Global or CN).
3. **Bundled Magisk Installer / Fixer**: Click **Install/Fix Magisk** in the console (or run `.\tools\Run-MagiskSetup.ps1`).
4. **Post-Magisk Setup Checklist (Required)**:
   - Disable **Network Bridge Mode** (switch back to **NAT**) and **built-in Root** in MuMu, then restart.
   - In Magisk **Superuser**, grant root access to **`com.android.shell`**.
   - In Magisk Settings, enable **Enforce DenyList** (keep built-in Zygisk OFF) and check: `com.tencent.czn`, `com.smilegate.chaoszero.stove.google`, `com.stove.mstove.google`.

### Option B: Run from Source / Build Portable EXE
1. Requirements: Windows 10/11, Python 3.12+; launch via `启动倍速控制台.bat` or `Start-Speed.ps1`.
2. Build your own portable ZIP: run `.\build_release.ps1`.

### Global Hotkeys

| Hotkey | Multiplier | Notes |
| :--- | :--- | :--- |
| **`Alt + 1`** | `1.0×` (Base) | Restore vanilla game speed |
| **`Alt + 2`** | `1.5×` Extra | `3.0×` combined with in-game `2×` (recommended for daily farming) |
| **`Alt + 3`** | `2.0×` Extra | `4.0×` combined with in-game `2×` |
| **`Alt + 4`** | `5.0×` Extra | `10.0×` combined with in-game `2×` |
| **`Alt + 5`** | `10.0×` Max | Maximum extra multiplier (or use the `1.0×–10.0×` slider) |

---

## Building `native-clock` from Source

`tools/native-clock` is compiled from [native/native_clock.c](native/native_clock.c) using **Zig 0.15.2** (no Android NDK required):

```powershell
.\native\build.ps1
# Or specify Zig path explicitly:
.\native\build.ps1 -ZigPath "C:\path\to\zig.exe"
```

---

## Support

<p align="center">
  <img src="assets/donate_qr.png" alt="WeChat Support QR" width="220" />
</p>

---

## License

This project is licensed under the **[GNU General Public License v3.0 (GPL-3.0)](LICENSE)**.
