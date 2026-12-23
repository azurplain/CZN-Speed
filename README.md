# CZN-Speed

<p align="center">
  <b>简体中文</b> · <a href="README_zh-TW.md">繁體中文</a> · <a href="README_en.md">English</a> · <a href="README_ja.md">日本語</a> · <a href="README_ko.md">한국어</a>
</p>

面向 **MuMu 模拟器 12 / 15（Android 12 & 15，兼容国际版与国服版 MuMu）** 的《卡厄思梦境》（*Chaos Zero Nightmare* **国际服 & 国服**）外部时间轴流速控制台。

基于跨进程虚拟内存读写与动态引擎特征定位，直接调整底层 Cocos 引擎 `Scheduler` 时间缩放系数，**不向目标游戏进程注入 Frida 或任何第三方 `.so` 动态库**，并通过 `adb shell su -c` 调用 Magisk Root 权限执行、退出自动恢复原速并清理临时会话文件。

---

## 核心特性

- **无侵入外部控制**：零进程内模块注入、零 `ptrace` 调试附加（`TracerPid=0`），避免传统 Hook 方案带来的内存模块痕迹。
- **全场景流速叠加**：支持战斗、剧情对话、随机事件演出及 UI 过渡动画加速；倍率直接叠加在游戏当前流速之上（例如游戏内置 `2.0×` 叠加额外 `1.5×` = 实际 `3.0×`）。
- **CustomTkinter 暗色控制台（五语支持）**：内置 **简体中文 / 繁體中文 / English / 日本語 / 한국어** 实时切换，动态展示区服、Android 版本、场景状态与已调整调度器数量；内置 **「指定 MuMu 目录」**、**「修复 Magisk」** 与 **「赞赏支持」** 快捷入口。
- **系统级全局热键与精细滑块**：支持 `Alt + 1`（`1.0×`）、`Alt + 2`（`1.5×`）、`Alt + 3`（`2.0×`）、`Alt + 4`（`5.0×`）、`Alt + 5`（`10.0×`），并内置 `1.0× ~ 10.0×`（步进 `0.5×`）滑块，无需切出模拟器窗口即可随时升降速。
- **自动状态卫生与稳定性保护**：
  - 采用纯内核 `procfs`（`/proc/<pid>/oom_score_adj` + `/proc/<pid>/stat`）以 `1000ms` 间隔检测前后台与进程存活状态，**不调用 `dumpsys activity activities`**，避免高频触发 MuMu Android 15 `system_server` 窗口可见性计算空指针崩溃，且不产生额外 `su` 调用痕迹。
  - 切出游戏窗口（进入后台）、进入双人联机模式（`multiplay` 页面/场景）、弹出 **灵光一闪 / 选卡 / 剧情选项 / 小游戏** 界面（Auto-Guard，可在控制台开关）或无法确认前台状态时，自动暂停叠加并恢复 `1.0×` 原速；离开上述场景后自动恢复设定倍率，避免高倍速下卡牌不显示或按钮卡死。
  - 断连或游戏进程退出/重启时立即停止自动轮询、注销热键响应并禁用按钮，同时将最近一次查询起止时间、状态与退出原因写入自动轮转的本地日志（`evidence/native-controller.jsonl`，单文件上限 `1 MiB`）。
  - 关闭控制台窗口自动恢复所有调度器基线倍率，并彻底删除 `/data/local/tmp/czn-session-*` 临时目录。
  - **不再锁死游戏小版本**：内置已知引擎配置表，遇到游戏更新导致 `libssr.so` 哈希变化时，自动通过 `engine_layout.py` 解析 `.dynsym` 动态符号与 ARM64 指令定位最新偏移并本地缓存；仅当底层引擎结构发生破坏性变化、无法安全定位时才弹窗提醒并中止启动，防止误写内存。

---

## 前置环境与模块栈

### 1. PC 端环境
- **操作系统**：Windows 10 / 11
- **Python 环境**：Python 3.12+（首次启动会自动检测并在 `.venv` 中安装 `customtkinter`）
- **模拟器**：MuMu 模拟器 12 / 15（自动探测国际版 `MuMuPlayer` 与国服版 `MuMu`；如安装在自定义目录，可在启动失败弹窗中一键手动选择、点击控制台右上角 **「指定 MuMu 目录」** 按钮，或通过 `--adb` / `MUMU_ADB` 指定并永久记住）

### 2. 模拟器端底层模块栈（Android 15）
推荐使用 [Bascter-Main/mumu_magisk_lsposed_oneclick](https://github.com/Bascter-Main/mumu_magisk_lsposed_oneclick) 一键部署以下适配 Android 15 的底层框架组合：

| 组件 / 模块 | 版本 / 标识 | 配置要点与作用 |
| :--- | :--- | :--- |
| **Magisk** | 官方正式版 | 接管系统 Root 权限；开启 **「強制黑名單（Enforce DenyList）」** 并勾选《卡厄思梦境》（`com.smilegate.chaoszero.stove.google`）与 STOVE（`com.stove.mstove.google`）；**保持 Magisk 内置 Zygisk 关闭**。 |
| **NeoZygisk** | `v2.4+` (`id=zygisksu`) | 替代内置 Zygisk，提供 `kernel_umount` 独立挂载命名空间隔离。 |
| **Vector** | `zygisk_vector` | 适配 Android 15 的 LSPosed 框架模块（供按需加载通用功能模块）。 |

> **Magisk 安装后必做配置（缺一不可）**：
> 1. 在 MuMu「设备设置」中**关闭模拟器自带 Root 权限**，并将网络**关闭桥接模式恢复为 NAT 模式**（仅保留 ADB 调试开启），重启模拟器。
> 2. 在 Magisk **「超级用户」** 中允许 **`com.android.shell`** 获取超级管理员权限。
> 3. 在 Magisk 设置中开启 **「强制黑名单（Enforce DenyList）」**（保持内置 Zygisk 关闭），并在黑名单中勾选：
>    - **`com.tencent.czn`**（国服）
>    - **`com.smilegate.chaoszero.stove.google`**（国际服）
>    - **`com.stove.mstove.google`**（STOVE 客户端）
>
> **一键安装/修复 Magisk（首次安装或更新 MuMu 后失效时）**：可直接点击控制台中的 **「安装/修复 Magisk」**（或运行 `.\tools\Run-MagiskSetup.ps1`），内置一键脚本自动定位 `adb.exe` 与桥接 IP。

---

## 安装与使用方法

### 方式 A：下载开箱即用 EXE 便携包（推荐，无需安装 Python）
1. 前往 [Releases](https://github.com/azurplain/CZN-Speed/releases/latest) 下载便携压缩包（`CZN-Speed-v4.1.7-win64.zip`）并解压到任意目录。
2. **随时双击 `CZN-Speed.exe` 即可打开控制台**（无需先启动游戏！）：新用户可直接点击 **「安装/修复 Magisk」** 或 **「指定 MuMu 目录」**；后台每 2.5 秒自动搜索 MuMu 12 / 15 中的《卡厄思梦境》进程，进入游戏后自动连接上线；断连后也可点击 **「重新搜索」** 一键重连，无需重启软件。

### 方式 B：从源码运行
1. 右键点击 **`创建桌面快捷方式.ps1`** → 选择 **「使用 PowerShell 运行」**，脚本会自动在**桌面**生成 **`卡厄思倍速控制台`** 快捷方式（或双击项目目录内的 **`启动倍速控制台.bat`**，首次启动会自动在 `.venv` 中安装 `customtkinter`）。
2. **首次连接授权**：模拟器屏幕会弹出 Magisk 超级用户请求弹窗（请求给 `Shell` 授予 Root 权限），点击 **「允许（永久记住选择）」** 即可。
3. **本地自行打包 EXE**：运行 `.\build_release.ps1` 即可生成 `dist\CZN-Speed\CZN-Speed.exe` 与 `release\CZN-Speed-v4.0-win64.zip`。

### 3. 快捷键说明

| 快捷键 | 功能 | 说明 |
| :--- | :--- | :--- |
| **`Alt + 1`** | 恢复原速（`1.0×`） | 取消所有额外叠加倍率，恢复游戏自身速度 |
| **`Alt + 2`** | 额外 `1.5×` | 叠加游戏内置 `2.0×` 时实际为 `3.0×`（推荐日常推图） |
| **`Alt + 3`** | 额外 `2.0×` | 叠加游戏内置 `2.0×` 时实际为 `4.0×` |
| **`Alt + 4`** | 额外 `5.0×` | 叠加游戏内置 `2.0×` 时实际为 `10.0×` |
| **`Alt + 5`** | 额外 `10.0×` | 最高档位（也可通过界面滑块在 `1.0× ~ 10.0×` 间按 `0.5×` 精细调节） |

---

## 目录结构

```text
CZN-Speed/
├── 启动倍速控制台.bat                  # 双击直接启动入口（无黑框，自带目录定位）
├── 创建桌面快捷方式.ps1              # 一键生成桌面快捷方式（不受运行位置限制）
├── Start-Speed.ps1                     # 自动检测/安装依赖并启动 Python GUI
├── controller_native.py                # 核心控制器：实例发现、动态引擎布局解析、procfs 探测、su 会话管理与故障记录
├── engine_layout.py                    # libssr.so ELF64 ARM64 动态符号与偏移自动解析器（不锁游戏版本）
├── runtime_session.py                  # 多 MuMu 路径/自定义目录识别、Magisk/内置 su 封装与临时目录清理
├── gui.py                              # CustomTkinter 暗色控制台界面（四语切换、断连保护、赞赏弹窗与热键）
├── i18n.py                             # 简体中文 / 繁體中文 / English / 日本語 本地化词典与配置读写
├── test_refactor.py                    # 端口发现、动态布局、procfs 探测、日志轮转与会话清理单元测试
├── requirements.txt                    # Python 依赖声明（customtkinter）
├── assets/
│   └── donate_qr.png                   # 微信赞赏码（控制面板内置）
├── native/
│   ├── native_clock.c                  # Android 端底层变速辅助程序完整 C11 源码
│   └── build.ps1                       # 使用 Zig 静态交叉编译并刷新 SHA-256 的构建脚本
└── tools/
    ├── Run-MagiskSetup.ps1             # 一键 Magisk 安装/修复引导（自动定位 ADB 与桥接 IP）
    ├── mumu_magisk_lsposed_oneclick/   # 内置第三方一键 Magisk/NeoZygisk/Vector 部署脚本（源自 Bascter-Main）
    ├── native-clock                    # 由 native/native_clock.c 编译生成的 x86_64 静态二进制
    └── native-clock.sha256             # 辅助程序完整性校验摘要
```

---

## 从源码构建 `native-clock`

底层辅助程序 `tools/native-clock` 由 [native/native_clock.c](native/native_clock.c) 使用 **Zig 0.15.2**（无需 Android NDK）静态交叉编译为 `x86_64-linux-musl` ELF64 二进制。

```powershell
# 自动使用 PATH / $env:ZIG_EXE 中的 Zig 编译并刷新 tools/native-clock.sha256
.\native\build.ps1

# 或显式指定 Zig 0.15.2 路径
.\native\build.ps1 -ZigPath "C:\path\to\zig.exe"
```

等效编译参数：
```powershell
zig build-exe -target x86_64-linux-musl -lc -O ReleaseFast -static -fstrip -j4 -femit-bin=tools/native-clock -cflags -std=c11 -Wall -Wextra -Werror -- native/native_clock.c
```

---

## 安全与使用建议

- **服务端时间校验边界**：底层黑名单隔离仅作用于客户端本地环境，无法改变服务器时钟。为降低单局最短耗时与发包频率异常风险，建议日常刷本优先使用 `1.5×` 档位，在高难榜单、抽卡或战斗结算前按 `Alt + 1` 切回原速。
- **游戏版本更新适配**：不再因 `libssr.so` 哈希变化就一刀切拒绝启动；遇到新版本会自动拉取 `libssr.so` 解析符号与 ARM64 指令定位偏移并缓存，只有当引擎底层结构发生变化导致无法安全定位时才会主动报警中止。

---

## 更新日志

### v4.1.7 (2026-12-23)
- **全面审计并修复 Auto-Guard / 联机识别与调度器恢复边界问题**：
  1. **修复卡牌/遗物确认弹窗（含灵光一闪完成界面）被误判为联机（`coop=true`）**：`wnd/overlay_popup_confirm_card_relic` 内含常驻占位节点 `n_multiplay_fate`，旧版 `strstr(name, "multiplay_")` 会将其误判为双人联机强制降 `1×`；现收紧为仅匹配 `wnd/` 联机窗口节点。
  2. **修复 `r_spark_root` 常驻空容器导致灵光一闪结束后 `guard` 卡死为 `true`**：实机节点树确认 `r_spark_root` 在灵光一闪结束后不会销毁（仅清空子节点），现改为与 `__123_HandCardSelectUI` 相同的活跃子节点判定，结束即恢复倍速。
  3. **剪枝 `_Preload` 预加载资源树并收紧小游戏匹配**：跳过 `_Preload`（避免扫描大量预加载 `.cfx`/`.sct` 资源路径引发误判并进一步降低开销），小游戏匹配收紧为精确名或 `wnd/` 前缀。
  4. **加固 `restore()` 瞬态消失调度器恢复 + 自适应扫描频率**：`restore()` 仅在调度器实际出现在活跃列表并完成恢复后才清除基线槽位；前台加速时保持 `25ms` 极速扫描，原速或后台时自动降频至 `250ms` 省电。

### v4.1.6 (2026-12-22)
- **修复「灵光一闪」界面开启防卡死保护仍出现卡牌空白/不显示的根本问题**：
  1. **修复调度器基线丢失导致永久卡死在高倍速**：此前某个游戏调度器在场景切换短暂从活跃列表消失时，`native_clock.c` 会立即清空其原始 `base` 记录；调度器重现时其已放大的 `timeScale`（如 `10×`）被误判为原始速度而无法回退，导致触发防卡死降速后该调度器仍停在 `10×` 把灵光一闪发牌动画瞬间跳过。现改为保留历史基线记录（仅在槽位满时淘汰非活跃项），确保触发保护或退出时 100% 恢复原始基线。
  2. **补全 `r_spark_root` 节点识别并将 UI 防卡死扫描提速 8 倍（200ms → 25ms）**：新增对灵光一闪起手特效节点 `r_spark_root` / `spark_root` 的识别，同时将扫描间隔从 `200ms`（在 `10×` 下等于 2 秒游戏时间）缩短至 `25ms`、`poll()` 超时缩短至 `20ms`，并保留 `__10_Contents` 剪枝保持 `<0.3ms` 低开销，在卡牌弹出动画开始前即可瞬时降回 `1×`。
- **本机 Zig 0.15.2 重建 `tools/native-clock`**：47,544 字节，SHA-256 `40f416a0a2ada6923cadf8827e1f8720685486b315f904dd2f384706915ad76c`。

### v4.1.5 (2026-12-22)
- **控制台底部新增「Magisk 安装后必做配置」五语指引卡片**：利用控制台下方空间清晰提醒用户安装完 Magisk 后关闭桥接模式（切回 NAT）与自带 Root、在超级用户中授权 `com.android.shell`、开启强制黑名单并勾选 `com.tencent.czn`、`com.smilegate.chaoszero.stove.google`、`com.stove.mstove.google`。
- **同步补全一键安装脚本收尾提示与五语 README**：`Install-Mumu-Magisk-Vector.ps1` 与全部五份 README 均已同步该后续配置清单。

### v4.1.4 (2026-12-22)
- **修复断连后点击「重新搜索」无法消费连接结果的 Bug**：修正 `gui.py` 中 `search_loop()` 首次连接成功后提前 `return` 导致后续点击「重新搜索」停在搜索中的问题，现在断连/切换网络模式后无需重启控制台，点击「重新搜索」即可直接重连。

### v4.1.3 (2026-12-22)
- **支持 MuMu 网络桥接模式（局域网 IP:5555）自动发现游戏**：`runtime_session.py` 同时合并 `MuMuManager` 与 `adb devices` 中的所有在线 `IP:PORT` 设备（不再仅限 `127.0.0.1`），自动读取 `ro.build.version.release` 补全安卓版本并通过 `/proc/sys/kernel/random/boot_id` 对同一实例去重，开启桥接模式时也能直接找到并加速游戏。

### v4.1.2 (2026-12-22)
- **修复共享代理下 GitHub API 限流（403 rate limit exceeded）导致一键安装 Magisk 失败**：`Install-Mumu-Magisk-Vector.ps1` 的 `Get-GitHubReleaseAsset` 支持自动读取 `GITHUB_TOKEN`，并在 `api.github.com` 受限时自动回退到 GitHub 网页 Release 解析（`releases/latest` + `expanded_assets`），彻底规避匿名 API 60 次/小时限流。

### v4.1.1 (2026-12-22)
- **修复 Windows PowerShell 5.1 下 ADB `device offline` 导致 `Run-MagiskSetup.ps1` 中断的 Bug**：在桥接 IP 自动检测块内临时切换 `$ErrorActionPreference = "Continue"`，避免 PowerShell 5.1 将 `adb.exe` 的 stderr（如离线实例）提升为终止性 `NativeCommandError`。

### v4.1 (2026-12-22)
- **免先开游戏随时秒开控制台 + 后台自动寻游戏**：`Controller(auto_connect=False)` 支持未开游戏/未装 Magisk 时直接打开控制面板，方便新用户第一时间点击 **「安装/修复 Magisk」**、**「指定 MuMu 目录」** 或切换五语。
- **自动连接与一键重新搜索**：待机状态下后台每 2.5 秒非阻塞自动探测并挂载已启动的国际服/国服游戏进程；游戏退出或断连后自动释放会话，点击 **「重新搜索」** 即可原地重连，无需关闭重启控制台。

### v4.0.2 (2026-12-22)
- **内置一键 Magisk 安装脚本全五语交互**：为 `tools/mumu_magisk_lsposed_oneclick/Install-Mumu-Magisk-Vector.ps1` 增加 `-Lang` 五语交互支持（安装前确认、选择设备地址、手动重启提示、安装结果与收尾指引全流程随控制台语言自动切换，不改动底层刷机逻辑），并去除重复清单刷屏。

### v4.0.1 (2026-12-22)
- **优化 Magisk 安装/修复引导体验**：`tools/Run-MagiskSetup.ps1` 将前置准备清单提前到环境检查之前输出，避免尚未配置 ADB/桥接时直接报错看不到说明；同时跟随控制台语言切换自动输出对应五语提示，并优化桥接 IP 检测（过滤 `172.19.*` / `198.18.*` 等虚拟网卡网段，优先匹配 `eth0`/`wlan0`）。
- **同步更新五语 README**：繁中、英文、日语、韩语 README 同步补充 EXE 便携包下载方式、内置 `mumu_magisk_lsposed_oneclick` 及本地打包说明。

### v4.0 (2026-12-22)
- **开箱即用 EXE 便携发行包**：新增 `build_release.ps1`（PyInstaller `--onedir`），随 Release 直接发行 `CZN-Speed-v4.0-win64.zip`，解压后双击 **`CZN-Speed.exe`** 即可运行，无需安装 Python 或配置环境。
- **完整内置 `mumu_magisk_lsposed_oneclick`**：将 [Bascter-Main/mumu_magisk_lsposed_oneclick](https://github.com/Bascter-Main/mumu_magisk_lsposed_oneclick) 集成至 `tools/mumu_magisk_lsposed_oneclick/`，控制台按钮升级为 **「安装/修复 Magisk」**，首次安装与更新后修复均无需额外下载，自动传参 `-AdbPath` 并自动检测桥接 IP。
- **冻结态路径统一适配**：`runtime_session.py`、`i18n.py`、`gui.py` 统一兼容源码运行与打包后 `CZN-Speed.exe` 运行目录。

### v3.9.1 (2026-12-22)
- **新增韩语（한국어）支持**：`i18n.py` 与控制台语言切换新增韩语，补充 [README_ko.md](README_ko.md)，现已完整支持 **简中 / 繁中 / 英文 / 日语 / 韩语** 五语界面与文档。

### v3.9 (2026-12-22)
- **四语界面与四语文档**：新增 `i18n.py`，控制台支持 **简体中文 / 繁體中文 / English / 日本語** 实时切换并持久化保存；新增繁中、英文、日语完整 README。
- **一键 Magisk 修复引导**：新增 `tools/Run-MagiskSetup.ps1` 与控制台 **「修复 Magisk」** 按钮，自动定位 `adb.exe` 并自动检测 MuMu 桥接 IP 预填到 `mumu_magisk_lsposed_oneclick` 配置中；启动检测到 Root/Magisk 失效时自动弹窗引导一键修复。
- **内置赞赏支持**：裁剪高清圆形微信赞赏码至 `assets/donate_qr.png`，控制台新增 **「赞赏支持」** 弹窗入口。

### v3.8 (2026-12-21)
- **Auto-Guard 弹窗防卡死保护（零注入）**：`native/native_clock.c` 外部只读节点扫描（复用 `v3.7` 动态偏移，兼容国际服/国服与 MuMu 12/15）新增选卡/灵光一闪/剧情选项容器活跃子节点检测（`__123_HandCardSelectUI`、`__167_CardSelectDetail`、`__166_StorySelect`）及灵光一闪/选卡弹窗、小游戏（`rhythm_game`、`tycoon_rooty`）节点识别，触发时瞬时降回 `1.0×` 原速防卡牌不显示和按钮卡死，关闭弹窗后自动恢复设定倍率。
- **控制台交互升级**：新增 `G <0|1>` 协议命令与界面 **「弹窗防卡死保护」** 开关（默认开启），状态栏实时显示「选卡 / 灵光一闪保护中（已自动降 1×）」。
- **本机 Zig 0.15.2 构建**：重新生成 `tools/native-clock`（47,592 字节，SHA-256 `32a710c335664096d155732ae4a6a8728d6a5b21fe7b68b07687bf8a5cafab3c`）。

### v3.7 (2026-12-21)
- **取消版本锁死，改为动态引擎偏移自动解析**：新增 `engine_layout.py`，遇到游戏更新后的新 `libssr.so` 时自动解析 `.dynsym` 与 ARM64 机器码提取全部 10 项引擎偏移（`Director`、签名、`schedulers`、`_runningScene`、`directorScale`、`Scheduler`/`Node` 字段偏移）并本地缓存；若因更新导致底层结构变化无法安全定位，则明确弹窗提醒并中止，防止误写内存。
- **`native_clock.c` 偏移全参数化**：新增 `auto:<package>:<offsets...>` 动态布局协议，同时保留 `global`/`cn` 内置配置与运行时 8 字节指令签名校验。
- **支持手动定位 MuMu 自定义目录**：新增 `mumu-config.json` 持久化记忆；启动未发现 MuMu 时自动弹窗引导选择自定义安装目录，控制台界面右上角新增 **「指定 MuMu 目录」** 按钮，并支持命令行 `--adb` 参数。
- **测试增强**：新增自定义目录解析与动态引擎布局解析/报错单元测试（共 25 项全部通过）。

### v3.6 (2026-12-21)
- **支持国服（`com.tencent.czn` `1.0.771`）与国际服双区服自动识别**：`native/native_clock.c` 与 `controller_native.py` 改为多区服引擎配置表（分别校验各自 `libssr.so` SHA-256、指令签名及 `Director` 偏移），无需手动切换。
- **支持 MuMu 12（Android 12）与国服版/国际版 MuMu 自动发现**：`runtime_session.py` 自动扫描 `MuMuPlayer`、`MuMu`、`MuMuPlayer-12.0` 等常见安装路径（支持 `MUMU_ADB` 覆盖），放开 Android 12 与 Android 15 实例过滤。
- **界面优化**：标题栏动态展示区服（国服/国际服）、游戏版本与 Android 系统版本（如 `国服 1.0.771 · A12 #1`）。

### v3.5 (2026-12-21)
- **联机模式自动恢复原速**：`native/native_clock.c` 外部只读节点扫描新增联机特征识别（`wnd/*multiplay*`、`*multiplay_*`），进入双人联机作战主页/场景时自动暂停加速并恢复 `1.0×` 原速，状态 JSON 新增 `coop` 字段，控制台同步显示「联机模式（已自动恢复原速）」，退出联机后自动恢复原设定倍率。
- **调度器上限扩展至 256**：将 `native/native_clock.c` 与 `controller_native.py` 应急恢复的调度器容量上限由 `64` 扩展至 `256`，避免高单位数或联机场景误触发 `memory access failed`。
- **本地 Zig 构建**：使用本机 **Zig 0.15.2** 重新编译生成 `tools/native-clock` 并刷新 `tools/native-clock.sha256`。

### v3.4.2 (2026-12-17)
- **修复启动 `WinError 32` 文件占用冲突**：`controller_native.py` 写状态文件与日志轮转改用 `replace_with_retry()`（短退避重试并清理残留 `.tmp`），避免被 Windows 实时扫描或编辑器瞬时持锁导致启动失败。
- **应对外部工具重启 ADB 服务**：心跳探测遇到 `daemon not running` / `device not found` 时自动执行一次 `adb connect <serial>` 并重测（同时记录 `adb_reconnected` 事件），减少与其他自带 ADB 工具并行使用时误触发断连，且不陷入无限重试。

### v3.4.1 (2026-12-16)
- **完整底层源码与可复现构建归档**：新增 [native/native_clock.c](native/native_clock.c) 完整 C11 源码与 [native/build.ps1](native/build.ps1) 一键构建脚本，使用 **Zig 0.15.2**（`x86_64-linux-musl` 静态链接、`-O ReleaseFast`）从源码重新编译生成 `tools/native-clock` 并刷新 `tools/native-clock.sha256`，取代此前的二进制修补方式。
- **心跳超时适配**：`native_clock.c` 内置心跳超时恢复阈值由 `1.8s` 调整为 `2.5s`，更好地匹配 GUI `1000ms` 轮询周期，减少偶发 ADB 抖动导致的误恢复。

### v3.4 (2026-12-15)
- **倍率上限提升至 10×**：修补 `tools/native-clock` 底层倍率校验（由 `{1.0, 1.5, 2.0}` 白名单改为 `1.0 ~ 10.0` 合法浮点区间校验，保留 NaN/越界防护并同步更新 `tools/native-clock.sha256`）。
- **控制台与热键扩展**：GUI 快捷档位与 Win32 全局热键扩展至 `Alt+1`（`1.0×`）、`Alt+2`（`1.5×`）、`Alt+3`（`2.0×`）、`Alt+4`（`5.0×`，叠加内置 `2×` = `10×`）、`Alt+5`（`10.0×`），并新增 `1.0× ~ 10.0×`（步进 `0.5×`）精细调节滑块。
- **测试增强**：新增倍率范围校验与 `native-clock` SHA-256 一致性单元测试（总计 20 项）。

### v3.3 (2026-12-14)
- **稳定性修复**：彻底移除 `connect()` 与 `heartbeat()` 中的 `dumpsys activity activities` 轮询，改用普通 `adb shell` 读取 `/proc/<pid>/oom_score_adj` 与 `/proc/<pid>/stat`，规避 MuMu 15（Android 15）`system_server` 在 `dumpActivitiesLocked -> TaskUtils.shouldIgnoreDesktopHomeOcclusion` 路径上的空指针崩溃风险。
- **进程定位优化**：通过 `pidof` 与 `/proc/<pid>/stat` 自动排除游戏 `fork` 出的同包名子进程，精准绑定加载 `libssr.so` 的主进程。
- **断连保护与故障留痕**：心跳间隔调整为 `1000ms`；断连或游戏进程退出/重启时立即停止轮询与热键操作、禁用控制按钮，并记录最近一次探测起止时间、状态与原因；新增 `evidence/native-controller.jsonl` 1 MiB 自动轮转（保留 1 份 `.prev.jsonl`）。
- **测试增强**：新增 6 项单元测试（总计 18 项），覆盖 `procfs` 解析、子进程过滤、异常保守降级、故障记录与日志轮转。

### v3.2
- 升级 CustomTkinter 暗色主题控制台界面，支持实时状态显示、档位高亮与 Win32 全局热键。
- 完善 Magisk `su` 授权文档与一键桌面快捷方式生成脚本。

---

## 赞赏支持

<p align="center">
  <img src="assets/donate_qr.png" alt="微信赞赏码" width="220" />
</p>

---

## 开源协议

本项目基于 **[GNU General Public License v3.0 (GPL-3.0)](LICENSE)** 协议开源。
