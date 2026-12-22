"""4-language localization (zh_CN, zh_TW, en, ja) for CZN-Speed GUI."""
import json
import sys
from pathlib import Path

ROOT = Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parent
CONFIG_PATH = ROOT / 'mumu-config.json'

LANG_CHOICES = [
    ('zh_CN', '简体中文'),
    ('zh_TW', '繁體中文'),
    ('en', 'English'),
    ('ja', '日本語'),
    ('ko', '한국어'),
]
LABEL_TO_CODE = {label: code for code, label in LANG_CHOICES}
CODE_TO_LABEL = {code: label for code, label in LANG_CHOICES}

STRINGS = {
    'zh_CN': {
        'window_title': 'CZN-Speed · 卡厄思外部倍速控制台 v4.1.6',
        'header_title': '卡厄思梦境 · 外部倍速控制台',
        'region_global': '国际服',
        'region_cn': '国服',
        'badge_standby': '待机中',
        'subtitle': '端口 {serial}  |  su Root 授权  |  零注入 · 后台/联机自动恢复',
        'subtitle_waiting': '未连接游戏  |  请打开游戏，或先点击右侧安装/修复 Magisk',
        'btn_mumu_dir': '指定 MuMu 目录',
        'btn_magisk': '安装/修复 Magisk',
        'btn_donate': '赞赏支持',
        'btn_retry': '重新搜索',
        'scene_searching': '● 正在自动寻找游戏...',
        'scene_waiting': '● 等待进入游戏场景',
        'scene_bg': '● 游戏处于后台（已自动恢复原速）',
        'scene_coop': '● 联机模式（已自动恢复原速）',
        'scene_guard': '● 选卡 / 灵光一闪保护中（已自动降 1×）',
        'scene_battle': '● 战斗 / 演出场景运行中',
        'scene_event': '● 事件 / 界面场景运行中',
        'scene_disconnected': '● 连接异常，已停止控制',
        'sched_count': '已调整调度器：{n} 个',
        'mult_1x': '当前额外倍率：1.0×（原始流速）',
        'mult_nx': '当前额外倍率：{fac:g}×（叠加内置 2× 为 {total:g}×）',
        'tip_default': '日常推图建议优先使用 1.5×，结算或抽卡前可按 Alt+1 切回原速。',
        'tip_error': '状态提示：{err}',
        'tip_disconnected': '{err}（已停止自动查询并保留现场日志，请关闭控制台后重试）',
        'ctrl_title': '快捷倍率切换（支持局内全局热键，最高额外 10.0×）',
        'slider_label': '精细滑块：{val:g}×',
        'preset_1': '原速 1.0×',
        'preset_1_5': '额外 1.5×',
        'preset_2': '额外 2.0×',
        'preset_5': '额外 5.0×',
        'preset_10': '最高 10×',
        'guard_switch': '弹窗防卡死保护（灵光一闪 / 选卡 / 剧情选项 / 小游戏自动降 1×）',
        'hotkey_ok': '全局热键：Alt+1 原速 · Alt+2 1.5× · Alt+3 2× · Alt+4 5× · Alt+5 10×',
        'hotkey_err': '热键注册异常：{errs}',
        'footer_note': '安全保护：切出窗口/联机/选卡自动恢复原速，关闭控制台自动清理临时会话。',
        'guide_title': 'Magisk 安装后必做配置（缺一不可）',
        'guide_body': (
            '1. 在 MuMu 设置中关闭「网络桥接模式」（切回 NAT）并关闭「自带 Root」，重启模拟器。\n'
            '2. 在 Magisk「超级用户」中为 com.android.shell 开启超级管理员授权。\n'
            '3. 在 Magisk 设置中开启「强制黑名单」（保持内置 Zygisk 关闭），并在黑名单中勾选：\n'
            '   com.tencent.czn  ·  com.smilegate.chaoszero.stove.google  ·  com.stove.mstove.google'
        ),
        'pick_mumu_title': '选择自定义 MuMu 安装目录（如 MuMuPlayer / nx_main / shell）',
        'pick_mumu_ok_title': '已保存 MuMu 目录',
        'pick_mumu_ok_msg': '已保存自定义 ADB 路径：\n{path}\n\n下次启动控制台将优先使用该目录。',
        'pick_mumu_err_title': '路径无效',
        'donate_title': '赞赏支持 · CZN-Speed',
        'donate_desc': '如果本工具对你有帮助，欢迎微信扫码赞赏支持维护开发！',
        'donate_missing': '未找到赞赏码图片：assets/donate_qr.png',
        'donate_close': '关闭',
    },
    'zh_TW': {
        'window_title': 'CZN-Speed · 卡厄思外部倍速控制台 v4.1.6',
        'header_title': '卡厄思夢境 · 外部倍速控制台',
        'region_global': '國際服',
        'region_cn': '陸服',
        'badge_standby': '待機中',
        'subtitle': '連接埠 {serial}  |  su Root 授權  |  零注入 · 背景/連線自動恢復',
        'subtitle_waiting': '未連線遊戲  |  請開啟遊戲，或先點擊右側安裝/修復 Magisk',
        'btn_mumu_dir': '指定 MuMu 目錄',
        'btn_magisk': '安裝/修復 Magisk',
        'btn_donate': '贊賞支持',
        'btn_retry': '重新搜尋',
        'scene_searching': '● 正在自動尋找遊戲...',
        'scene_waiting': '● 等待進入遊戲場景',
        'scene_bg': '● 遊戲處於背景（已自動恢復原速）',
        'scene_coop': '● 連線模式（已自動恢復原速）',
        'scene_guard': '● 選卡 / 靈光一閃保護中（已自動降 1×）',
        'scene_battle': '● 戰鬥 / 演出場景執行中',
        'scene_event': '● 事件 / 介面場景執行中',
        'scene_disconnected': '● 連線異常，已停止控制',
        'sched_count': '已調整排程器：{n} 個',
        'mult_1x': '目前額外倍率：1.0×（原始流速）',
        'mult_nx': '目前額外倍率：{fac:g}×（疊加內建 2× 為 {total:g}×）',
        'tip_default': '日常推圖建議優先使用 1.5×，結算或抽卡前可按 Alt+1 切回原速。',
        'tip_error': '狀態提示：{err}',
        'tip_disconnected': '{err}（已停止自動查詢並保留現場日誌，請關閉控制台後重試）',
        'ctrl_title': '快捷倍率切換（支援局內全域熱鍵，最高額外 10.0×）',
        'slider_label': '精細滑桿：{val:g}×',
        'preset_1': '原速 1.0×',
        'preset_1_5': '額外 1.5×',
        'preset_2': '額外 2.0×',
        'preset_5': '額外 5.0×',
        'preset_10': '最高 10×',
        'guard_switch': '彈窗防卡死保護（靈光一閃 / 選卡 / 劇情選項 / 小遊戲自動降 1×）',
        'hotkey_ok': '全域熱鍵：Alt+1 原速 · Alt+2 1.5× · Alt+3 2× · Alt+4 5× · Alt+5 10×',
        'hotkey_err': '熱鍵註冊異常：{errs}',
        'footer_note': '安全保護：切出視窗/連線/選卡自動恢復原速，關閉控制台自動清理暫存工作階段。',
        'guide_title': 'Magisk 安裝後必做設定（缺一不可）',
        'guide_body': (
            '1. 在 MuMu 設定中關閉「網路橋接模式」（切回 NAT）並關閉「內建 Root」，重啟模擬器。\n'
            '2. 在 Magisk「超級使用者」中為 com.android.shell 開啟超級管理員授權。\n'
            '3. 在 Magisk 設定中啟用「強制黑名單」（保持內建 Zygisk 關閉），並在黑名單中勾選：\n'
            '   com.tencent.czn  ·  com.smilegate.chaoszero.stove.google  ·  com.stove.mstove.google'
        ),
        'pick_mumu_title': '選擇自訂 MuMu 安裝目錄（如 MuMuPlayer / nx_main / shell）',
        'pick_mumu_ok_title': '已儲存 MuMu 目錄',
        'pick_mumu_ok_msg': '已儲存自訂 ADB 路徑：\n{path}\n\n下次啟動控制台將優先使用該目錄。',
        'pick_mumu_err_title': '路徑無效',
        'donate_title': '贊賞支持 · CZN-Speed',
        'donate_desc': '如果本工具對你有幫助，歡迎使用微信掃碼贊賞支持持續維護！',
        'donate_missing': '找不到贊賞碼圖片：assets/donate_qr.png',
        'donate_close': '關閉',
    },
    'en': {
        'window_title': 'CZN-Speed · External Speed Console v4.1.6',
        'header_title': 'Chaos Zero Nightmare · Speed Console',
        'region_global': 'Global',
        'region_cn': 'CN',
        'badge_standby': 'Standby',
        'subtitle': 'Port {serial}  |  su Root  |  Zero-Injection · Auto-Restore',
        'subtitle_waiting': 'Not connected  |  Launch game or click Install/Fix Magisk',
        'btn_mumu_dir': 'MuMu Dir',
        'btn_magisk': 'Install/Fix Magisk',
        'btn_donate': 'Support',
        'btn_retry': 'Rescan',
        'scene_searching': '● Auto-searching for game...',
        'scene_waiting': '● Waiting for game content scene',
        'scene_bg': '● Game in background (restored to 1×)',
        'scene_coop': '● Co-Op mode detected (restored to 1×)',
        'scene_guard': '● Card Select / Spark guard active (1×)',
        'scene_battle': '● Battle / Cutscene active',
        'scene_event': '● Event / UI scene active',
        'scene_disconnected': '● Disconnected, control stopped',
        'sched_count': 'Scaled Schedulers: {n}',
        'mult_1x': 'Extra Multiplier: 1.0× (Vanilla)',
        'mult_nx': 'Extra Multiplier: {fac:g}× (with in-game 2× = {total:g}×)',
        'tip_default': 'Tip: 1.5× is recommended for daily farming. Press Alt+1 before gacha/settlement.',
        'tip_error': 'Status: {err}',
        'tip_disconnected': '{err} (Polling stopped & fault logged; close and restart console.)',
        'ctrl_title': 'Quick Multiplier Presets (Global Hotkeys, up to 10.0×)',
        'slider_label': 'Slider: {val:g}×',
        'preset_1': '1.0× Base',
        'preset_1_5': '1.5× Extra',
        'preset_2': '2.0× Extra',
        'preset_5': '5.0× Extra',
        'preset_10': '10× Max',
        'guard_switch': 'Popup Auto-Guard (drop to 1× during Spark / Card Select / Story / Minigame)',
        'hotkey_ok': 'Hotkeys: Alt+1 1× · Alt+2 1.5× · Alt+3 2× · Alt+4 5× · Alt+5 10×',
        'hotkey_err': 'Hotkey error: {errs}',
        'footer_note': 'Safety: Auto-restores 1× in background/Co-Op/popups; cleans temp session on exit.',
        'guide_title': 'Post-Magisk Setup Checklist (Required)',
        'guide_body': (
            '1. Disable Network Bridge Mode (switch back to NAT) & built-in Root in MuMu, then restart.\n'
            '2. In Magisk Superuser, grant root access to: com.android.shell\n'
            '3. In Magisk Settings, enable Enforce DenyList (keep built-in Zygisk OFF) and check:\n'
            '   com.tencent.czn  ·  com.smilegate.chaoszero.stove.google  ·  com.stove.mstove.google'
        ),
        'pick_mumu_title': 'Select MuMu Installation Folder (e.g. MuMuPlayer / nx_main / shell)',
        'pick_mumu_ok_title': 'MuMu Path Saved',
        'pick_mumu_ok_msg': 'Saved custom ADB path:\n{path}\n\nWill be preferred on next launch.',
        'pick_mumu_err_title': 'Invalid Path',
        'donate_title': 'Support CZN-Speed',
        'donate_desc': 'If you find this project helpful, feel free to support via WeChat QR!',
        'donate_missing': 'QR image not found: assets/donate_qr.png',
        'donate_close': 'Close',
    },
    'ja': {
        'window_title': 'CZN-Speed · 外部倍速コンソール v4.1.6',
        'header_title': 'カオスゼロナイトメア · 外部倍速制御',
        'region_global': 'グローバル版',
        'region_cn': '中国版',
        'badge_standby': '待機中',
        'subtitle': 'ポート {serial}  |  su Root  |  非注入・自動復帰対応',
        'subtitle_waiting': '未接続  |  ゲームを起動するか、右から Magisk を導入してください',
        'btn_mumu_dir': 'MuMu 場所',
        'btn_magisk': 'Magisk 導入/修復',
        'btn_donate': '支援する',
        'btn_retry': '再検索',
        'scene_searching': '● ゲームを自動検索中...',
        'scene_waiting': '● ゲームシーン待機中',
        'scene_bg': '● バックグラウンド中（自動で 1× に復帰）',
        'scene_coop': '● 協力マルチプレイ中（自動で 1× に復帰）',
        'scene_guard': '● カード選択 / 閃き保護中（自動で 1× に復帰）',
        'scene_battle': '● 戦闘 / 演出シーン実行中',
        'scene_event': '● イベント / UI シーン実行中',
        'scene_disconnected': '● 接続異常のため制御を停止しました',
        'sched_count': '適用スケジューラ：{n} 個',
        'mult_1x': '現在の追加倍率：1.0×（通常速度）',
        'mult_nx': '現在の追加倍率：{fac:g}×（ゲーム内 2× 併用時 {total:g}×）',
        'tip_default': '周回は 1.5× 推奨。ガチャやリザルト前は Alt+1 で通常速度に戻せます。',
        'tip_error': 'ステータス：{err}',
        'tip_disconnected': '{err}（自動ポーリング停止・ログ保存済。閉じて再起動してください）',
        'ctrl_title': 'クイック倍率切替（グローバルホットキー対応・最大 10.0×）',
        'slider_label': 'スライダー：{val:g}×',
        'preset_1': '通常 1.0×',
        'preset_1_5': '追加 1.5×',
        'preset_2': '追加 2.0×',
        'preset_5': '追加 5.0×',
        'preset_10': '最大 10×',
        'guard_switch': 'ポップアップ保護（閃き / カード選択 / 選択肢 / ミニゲーム時に自動で 1×）',
        'hotkey_ok': 'ホットキー：Alt+1 1× · Alt+2 1.5× · Alt+3 2× · Alt+4 5× · Alt+5 10×',
        'hotkey_err': 'ホットキー登録失敗：{errs}',
        'footer_note': '安全保護：非アクティブ/マルチ/選択画面で自動復帰し、終了時に一時ファイルを削除します。',
        'guide_title': 'Magisk 導入後の必須設定',
        'guide_body': (
            '1. MuMu 設定で「ブリッジモード」をオフ（NAT に戻す）＆内蔵 Root をオフにして再起動。\n'
            '2. Magisk の「スーパーユーザー」で com.android.shell に管理者権限を許可。\n'
            '3. Magisk 設定で「DenyList を適用」を有効化（内蔵 Zygisk はオフ）し、以下を追加：\n'
            '   com.tencent.czn  ·  com.smilegate.chaoszero.stove.google  ·  com.stove.mstove.google'
        ),
        'pick_mumu_title': 'MuMu インストール先フォルダを選択（MuMuPlayer / nx_main / shell）',
        'pick_mumu_ok_title': 'MuMu パスを保存しました',
        'pick_mumu_ok_msg': 'カスタム ADB パスを保存しました：\n{path}\n\n次回起動時から優先使用されます。',
        'pick_mumu_err_title': '無効なパス',
        'donate_title': 'CZN-Speed を支援',
        'donate_desc': 'お役に立ちましたら、WeChat の QR コードよりご支援いただけると嬉しいです！',
        'donate_missing': 'QR 画像が見つかりません：assets/donate_qr.png',
        'donate_close': '閉じる',
    },
    'ko': {
        'window_title': 'CZN-Speed · 외부 배속 콘솔 v4.1.6',
        'header_title': '카오스 제로 나이트메어 · 외부 배속 콘솔',
        'region_global': '글로벌',
        'region_cn': '중국 서버',
        'badge_standby': '대기 중',
        'subtitle': '포트 {serial}  |  su Root  |  비주입 · 자동 복구',
        'subtitle_waiting': '미연결  |  게임을 실행하거나 우측에서 Magisk를 설치하세요',
        'btn_mumu_dir': 'MuMu 경로',
        'btn_magisk': 'Magisk 설치/복구',
        'btn_donate': '후원하기',
        'btn_retry': '다시 검색',
        'scene_searching': '● 게임 자동 검색 중...',
        'scene_waiting': '● 게임 콘텐츠 화면 대기 중',
        'scene_bg': '● 백그라운드 전환 (자동 1× 복구)',
        'scene_coop': '● 협동 멀티플레이 감지 (자동 1× 복구)',
        'scene_guard': '● 카드 선택 / 번뜩임 보호 중 (자동 1×)',
        'scene_battle': '● 전투 / 연출 장면 실행 중',
        'scene_event': '● 이벤트 / UI 장면 실행 중',
        'scene_disconnected': '● 연결 오류로 제어가 중지되었습니다',
        'sched_count': '조정된 스케줄러: {n}개',
        'mult_1x': '현재 추가 배속: 1.0× (기본 속도)',
        'mult_nx': '현재 추가 배속: {fac:g}× (인게임 2× 적용 시 {total:g}×)',
        'tip_default': '일일 파밍은 1.5× 권장. 뽑기나 결산 전에는 Alt+1로 기본 속도로 복구하세요.',
        'tip_error': '상태 알림: {err}',
        'tip_disconnected': '{err} (자동 조회 중지 및 로그 저장 완료. 창을 닫고 다시 실행하세요.)',
        'ctrl_title': '빠른 배속 전환 (전역 단축키 지원, 최대 10.0×)',
        'slider_label': '슬라이더: {val:g}×',
        'preset_1': '기본 1.0×',
        'preset_1_5': '추가 1.5×',
        'preset_2': '추가 2.0×',
        'preset_5': '추가 5.0×',
        'preset_10': '최대 10×',
        'guard_switch': '팝업 프리징 방지 (번뜩임 / 카드 선택 / 선택지 / 미니게임 시 자동 1×)',
        'hotkey_ok': '전역 단축키: Alt+1 1× · Alt+2 1.5× · Alt+3 2× · Alt+4 5× · Alt+5 10×',
        'hotkey_err': '단축키 등록 실패: {errs}',
        'footer_note': '안전 보호: 백그라운드/협동/선택 팝업 시 자동 1× 복구, 종료 시 임시 세션 삭제.',
        'guide_title': 'Magisk 설치 후 필수 설정',
        'guide_body': (
            '1. MuMu 설정에서 「네트워크 브리지 모드」 해제(NAT 복원) 및 내장 Root 해제 후 재시작.\n'
            '2. Magisk 「슈퍼유저」에서 com.android.shell 권한을 허용.\n'
            '3. Magisk 설정에서 「DenyList 강제 적용」 활성화(내장 Zygisk는 끄기) 후 아래 항목 체크:\n'
            '   com.tencent.czn  ·  com.smilegate.chaoszero.stove.google  ·  com.stove.mstove.google'
        ),
        'pick_mumu_title': 'MuMu 설치 폴더 선택 (예: MuMuPlayer / nx_main / shell)',
        'pick_mumu_ok_title': 'MuMu 경로 저장 완료',
        'pick_mumu_ok_msg': '사용자 지정 ADB 경로가 저장되었습니다:\n{path}\n\n다음 실행부터 우선 사용됩니다.',
        'pick_mumu_err_title': '잘못된 경로',
        'donate_title': 'CZN-Speed 후원하기',
        'donate_desc': '이 프로젝트가 도움이 되셨다면 위챗 QR로 개발을 응원해 주세요!',
        'donate_missing': 'QR 이미지를 찾을 수 없습니다: assets/donate_qr.png',
        'donate_close': '닫기',
    },
}


def load_language() -> str:
    if CONFIG_PATH.exists():
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding='utf-8'))
            lang = data.get('lang', '') if isinstance(data, dict) else ''
            if lang in STRINGS:
                return lang
        except (OSError, ValueError):
            pass
    return 'zh_CN'


def save_language(lang: str) -> None:
    if lang not in STRINGS:
        return
    data = {}
    if CONFIG_PATH.exists():
        try:
            loaded = json.loads(CONFIG_PATH.read_text(encoding='utf-8'))
            if isinstance(loaded, dict):
                data = loaded
        except (OSError, ValueError):
            pass
    data['lang'] = lang
    CONFIG_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')


def tr(lang: str, key: str, **kwargs) -> str:
    table = STRINGS.get(lang, STRINGS['zh_CN'])
    template = table.get(key, STRINGS['zh_CN'].get(key, key))
    return template.format(**kwargs) if kwargs else template
