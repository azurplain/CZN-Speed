# CZN-Speed

面向 **MuMu 模拟器 15（Android 15 / API 35）** 的《卡厄思梦境》（*Chaos Zero Nightmare* 国际服）外部时间轴流速控制台。

基于跨进程虚拟内存读写与动态引擎特征定位，直接调整底层 Cocos 引擎 `Scheduler` 时间缩放系数，**不向目标游戏进程注入 Frida 或任何第三方 `.so` 动态库**，并通过 `adb shell su -c` 调用 Magisk Root 权限执行、退出自动恢复原速并清理临时会话文件。

---

## 核心特性

- **无侵入外部控制**：零进程内模块注入、零 `ptrace` 调试附加（`TracerPid=0`），避免传统 Hook 方案带来的内存模块痕迹。
- **全场景流速叠加**：支持战斗、剧情对话、随机事件演出及 UI 过渡动画加速；倍率直接叠加在游戏当前流速之上（例如游戏内置 `2.0×` 叠加额外 `1.5×` = 实际 `3.0×`）。
- **现代暗色控制台（CustomTkinter）**：实时显示当前实例编号、ADB 端口、场景激活状态与已调整的调度器数量，并提供当前档位高亮反馈。
- **系统级全局热键**：支持 `Alt + 1`（`1.0×`）、`Alt + 2`（`1.5×`）、`Alt + 3`（`2.0×`），无需切出模拟器窗口即可随时升降速。
- **自动状态卫生保护**：
  - 切出游戏窗口（进入后台）自动暂停叠加并恢复游戏原始速度。
  - 关闭控制台窗口自动恢复所有调度器基线倍率，并彻底删除 `/data/local/tmp/czn-session-*` 临时目录。
  - 每次启动前校验 `libssr.so` SHA-256 哈希与进程启动时间（`/proc/{pid}/stat`），防止游戏版本更新后误写内存。

---

## 前置环境与模块栈

### 1. PC 端环境
- **操作系统**：Windows 10 / 11
- **Python 环境**：Python 3.12+（推荐在项目根目录 `.venv` 中安装 `customtkinter`）
- **模拟器**：MuMu 模拟器 15（默认安装路径 `C:\Program Files\Netease\MuMuPlayer\nx_main\adb.exe`）

### 2. 模拟器端底层模块栈（Android 15）
推荐使用 [Bascter-Main/mumu_magisk_lsposed_oneclick](https://github.com/Bascter-Main/mumu_magisk_lsposed_oneclick) 一键部署以下适配 Android 15 的底层框架组合：

| 组件 / 模块 | 版本 / 标识 | 配置要点与作用 |
| :--- | :--- | :--- |
| **Magisk** | 官方正式版 | 接管系统 Root 权限；开启 **「強制黑名單（Enforce DenyList）」** 并勾选《卡厄思梦境》（`com.smilegate.chaoszero.stove.google`）与 STOVE（`com.stove.mstove.google`）；**保持 Magisk 内置 Zygisk 关闭**。 |
| **NeoZygisk** | `v2.4+` (`id=zygisksu`) | 替代内置 Zygisk，提供 `kernel_umount` 独立挂载命名空间隔离。 |
| **Vector** | `zygisk_vector` | 适配 Android 15 的 LSPosed 框架模块（供按需加载通用功能模块）。 |

> **模拟器设置要求**：底层框架部署完成后，请在 MuMu 15「裝置設定」中**关闭模拟器自带的 Root 权限**，将网络恢复为默认 **NAT 模式**，仅保留 **ADB 調試** 开启。

---

## 安装与使用方法

### 1. 安装界面依赖
在项目根目录打开 PowerShell，安装 `customtkinter`（若未安装，程序会自动回退到标准 `ttk` 界面）：

```powershell
.\.venv\Scripts\python.exe -m pip install customtkinter
```

### 2. 启动控制台
1. 启动 MuMu 模拟器 15 实例，打开《卡厄思梦境》并进入游戏主界面。
2. 右键点击 **`Start-Speed.ps1`**，选择 **「使用 PowerShell 运行」**（或直接运行 `.\Start-Speed.ps1`）。
3. **首次连接授权**：模拟器屏幕会弹出 Magisk 超级用户请求弹窗（请求给 `Shell` 授予 Root 权限），点击 **「允许（永久记住选择）」** 即可。

### 3. 快捷键说明

| 快捷键 | 功能 | 说明 |
| :--- | :--- | :--- |
| **`Alt + 1`** | 恢复原速（`1.0×`） | 取消所有额外叠加倍率，恢复游戏自身速度 |
| **`Alt + 2`** | 额外 `1.5×` | 叠加游戏内置 `2.0×` 时实际为 `3.0×`（推荐日常推图） |
| **`Alt + 3`** | 额外 `2.0×` | 叠加游戏内置 `2.0×` 时实际为 `4.0×` |

---

## 目录结构

```text
CZN-Speed/
├── Start-Speed.ps1          # Windows 一键启动入口（调用 .venv/Scripts/pythonw.exe）
├── controller_native.py     # 核心控制器：实例发现、哈希校验、su -c 会话管理与异常恢复
├── runtime_session.py       # ADB 多开端口自动识别、Magisk su 命令封装与临时目录清理
├── gui.py                   # CustomTkinter 暗色控制台界面与 Win32 全局热键监听
├── test_refactor.py         # 模拟器端口发现与会话清理单元测试
├── requirements.txt         # Python 依赖声明（customtkinter）
└── tools/
    ├── native-clock         # Android 端外部时钟读写辅助程序
    └── native-clock.sha256  # 辅助程序完整性校验摘要
```

---

## 安全与使用建议

- **服务端时间校验边界**：底层黑名单隔离仅作用于客户端本地环境，无法改变服务器时钟。为降低单局最短耗时与发包频率异常风险，建议日常刷本优先使用 `1.5×` 档位，在高难榜单、抽卡或战斗结算前按 `Alt + 1` 切回原速。
- **游戏版本更新适配**：当游戏大版本更新导致核心引擎 `libssr.so` 发生变动时，程序会主动拒绝启动并提示新的 SHA-256 摘要，需重新验证偏移后再更新 `LIB_HASH`。
