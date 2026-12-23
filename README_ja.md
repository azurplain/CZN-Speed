# CZN-Speed

<p align="center">
  <a href="README.md">简体中文</a> · <a href="README_zh-TW.md">繁體中文</a> · <a href="README_en.md">English</a> · <b>日本語</b> · <a href="README_ko.md">한국어</a>
</p>

**MuMu Player 12 / 15（Android 12 & 15、グローバル版・中国版 MuMu 両対応）** 向けの『カオスゼロナイトメア』（*Chaos Zero Nightmare* **グローバル版 & 中国版**）外部倍速コンソールです。

プロセス間仮想メモリ読み書き（`process_vm_readv` / `process_vm_writev`）と動的オフセット解析により、Cocos エンジンの `Scheduler::timeScale` を外部から制御します。**Frida や `.so` のプロセス内注入・`ptrace` アタッチ（`TracerPid=0`）は一切行わず**、終了時には自動で通常速度へ復帰し一時ファイルを削除します。

---

## 主な機能

- **非注入・外部制御**：プロセス内モジュール注入なし・`ptrace` なし。`adb shell su -c` 経由で `0700` 一時ディレクトリから静的バイナリを実行します。
- **最大 `10.0×` の追加倍率**：戦闘・会話・イベント・UI 演出に対応（ゲーム内 `2.0×` に乗算）。5 段階のグローバルホットキー（`Alt+1`〜`Alt+5`）と `0.5×` 刻みのスライダー（`1.0×〜10.0×`）を搭載。
- **バージョン非依存の動的オフセット解析**：ゲーム更新で `libssr.so` が変化しても `engine_layout.py` が `.dynsym` と ARM64 命令から最新オフセットを自動解析・キャッシュ。構造が大きく変わり安全に特定できない場合のみ警告して停止します。
- **MuMu 12/15・両リージョン自動検出**：グローバル版（`com.smilegate.chaoszero.stove.google`）と中国版（`com.tencent.czn`）、および複数 MuMu インストール先を自動認識。カスタムパスの手動指定（**「MuMu 場所」** / `--adb` / `MUMU_ADB`）にも対応。
- **安定性＆ポップアップ自動保護（Auto-Guard）**：
  - `dumpsys activity activities` を使わずカーネル `procfs`（`/proc/<pid>/oom_score_adj` + `/proc/<pid>/stat`）のみで前面判定を行い、Android 15 `system_server` クラッシュを回避。
  - バックグラウンド遷移時・**協力マルチプレイ（`multiplay`）**・**閃き / カード選択 / 選択肢 / ミニゲーム** 画面では自動で `1.0×` に復帰し、終了後に設定倍率へ戻します。
- **4 言語 UI＆Magisk 修復ツール内蔵**：**简体中文 / 繁體中文 / English / 日本語** をリアルタイム切替可能。MuMu 更新で Magisk が無効になった際も **「Magisk 修復」**（`tools/Run-MagiskSetup.ps1`）で ADB とブリッジ IP を自動設定して修復できます。

---

## クイックスタート

### 方法 A：ポータブル EXE 版を使う（推奨・Python 不要）
1. [Releases](https://github.com/azurplain/CZN-Speed/releases/latest) から `CZN-Speed-v4.1.6-win64.zip` をダウンロードして任意のフォルダに展開します。
2. ゲーム起動前でも **`CZN-Speed.exe`** を起動でき、MuMu 12 / 15 のゲームプロセスを自動検出します。
3. **Magisk 導入・修復ツール同梱**：コンソールの **「Magisk 導入/修復」**（または `.\tools\Run-MagiskSetup.ps1`）から実行できます。
4. **Magisk 導入後の必須設定**：
   - MuMu 設定で **ネットワークブリッジモードをオフ（NAT に戻す）** ＆ **内蔵 Root をオフ** にして再起動。
   - Magisk の **スーパーユーザー** で **`com.android.shell`** に管理者権限を許可。
   - Magisk 設定で **DenyList を適用** を有効化（内蔵 Zygisk はオフ）し、`com.tencent.czn` / `com.smilegate.chaoszero.stove.google` / `com.stove.mstove.google` をチェック。

### 方法 B：ソースから実行・ビルド
1. 動作環境：Windows 10/11、Python 3.12+。`启动倍速控制台.bat` または `Start-Speed.ps1` で起動できます。
2. ポータブル EXE をローカルでビルド：`.\build_release.ps1` を実行します。
3. ホットキー：`Alt+1`（`1.0×`） / `Alt+2`（`1.5×`） / `Alt+3`（`2.0×`） / `Alt+4`（`5.0×`） / `Alt+5`（`10.0×`）。

---

## ソースから `native-clock` をビルド

```powershell
.\native\build.ps1
# Zig 0.15.2 のパスを明示指定する場合：
.\native\build.ps1 -ZigPath "C:\path\to\zig.exe"
```

---

## 支援する

<p align="center">
  <img src="assets/donate_qr.png" alt="WeChat Support QR" width="220" />
</p>

---

## ライセンス

本プロジェクトは **[GNU General Public License v3.0 (GPL-3.0)](LICENSE)** の下で公開されています。
