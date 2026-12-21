import ctypes
import json
import queue
import threading
import time
from ctypes import wintypes

try:
    import customtkinter as ctk
except ImportError as exc:
    raise RuntimeError(
        '缺少界面依赖库 customtkinter。\n'
        '请在项目目录运行以下命令安装后重试：\n'
        '.\\.venv\\Scripts\\python.exe -m pip install customtkinter'
    ) from exc


def exercise(c, multiplier, seconds):
    baseline = c.heartbeat()
    print(json.dumps({'baseline': baseline}), flush=True)
    if not baseline['contentReady']:
        raise RuntimeError('Game content scene not found; no speed applied')
    c.factor(multiplier)
    start = time.monotonic()
    while time.monotonic() - start < seconds:
        data = c.heartbeat()
        c.record('sample', data)
        print(json.dumps({'elapsed': round(time.monotonic() - start, 1), **data}), flush=True)
        time.sleep(0.5)
    print(json.dumps({'restored': c.factor(1)}), flush=True)


def gui(c):
    ctk.set_appearance_mode('dark')
    ctk.set_default_color_theme('blue')

    # Modern dark slate & cyber-teal palette
    BG_ROOT = '#0B0F17'
    BG_CARD = '#131A26'
    BG_CARD_ALT = '#192233'
    BORDER_SUBTLE = '#253147'
    TEXT_PRIMARY = '#F1F5F9'
    TEXT_SECONDARY = '#94A3B8'
    TEXT_MUTED = '#64748B'
    ACCENT_PRIMARY = '#0EA5E9'
    ACCENT_HOVER = '#0284C7'
    ACCENT_ACTIVE = '#10B981'
    ACCENT_ACTIVE_HOVER = '#059669'
    WARN_COLOR = '#F59E0B'
    ERR_COLOR = '#EF4444'

    window = ctk.CTk()
    window.title('CZN-Speed · 卡厄思外部倍速控制台 v3.8')
    window.geometry('680x580')
    window.resizable(False, False)
    window.configure(fg_color=BG_ROOT)

    # Center window on primary screen
    window.update_idletasks()
    x = (window.winfo_screenwidth() - 680) // 2
    y = (window.winfo_screenheight() - 580) // 2
    window.geometry(f'680x580+{max(0, x)}+{max(0, y)}')

    current_factor = 1.0
    disconnected = False
    POLL_INTERVAL_MS = 1000

    # --- Header Section ---
    header = ctk.CTkFrame(window, fg_color='transparent')
    header.pack(fill='x', padx=24, pady=(20, 12))

    title_row = ctk.CTkFrame(header, fg_color='transparent')
    title_row.pack(fill='x')

    ctk.CTkLabel(
        title_row,
        text='卡厄思梦境 · 外部倍速控制台',
        font=('Microsoft YaHei UI', 20, 'bold'),
        text_color=TEXT_PRIMARY,
    ).pack(side='left')

    region_label = getattr(c, 'region_label', '国际服')
    android_ver = getattr(c, 'android_version', '?')
    badge_instance = ctk.CTkLabel(
        title_row,
        text=f" {region_label} {getattr(c, 'game_version', 'unknown')} · A{android_ver} #{c.instance_index} ",
        font=('Microsoft YaHei UI', 12, 'bold'),
        text_color='#38BDF8',
        fg_color='#0C2D48',
        corner_radius=6,
        height=26,
    )
    badge_instance.pack(side='right')

    sub_row = ctk.CTkFrame(header, fg_color='transparent')
    sub_row.pack(fill='x', pady=(4, 0))

    ctk.CTkLabel(
        sub_row,
        text=f'目标端口 {c.serial}  |  su Root 授权  |  零进程内注入 · 后台/联机自动恢复',
        font=('Microsoft YaHei UI', 12),
        text_color=TEXT_SECONDARY,
    ).pack(side='left')

    def pick_mumu_dir():
        from tkinter import filedialog, messagebox
        import runtime_session as transport
        picked = filedialog.askdirectory(title='选择自定义 MuMu 安装目录（如 MuMuPlayer / nx_main / shell）')
        if not picked:
            return
        try:
            saved = transport.save_custom_adb(picked)
            messagebox.showinfo('已保存 MuMu 目录', f'已保存自定义 ADB 路径：\n{saved}\n\n下次启动控制台将优先使用该目录。')
        except Exception as err:
            messagebox.showerror('路径无效', str(err))

    ctk.CTkButton(
        sub_row,
        text='指定 MuMu 目录',
        font=('Microsoft YaHei UI', 11),
        width=102,
        height=24,
        corner_radius=6,
        fg_color=BG_CARD_ALT,
        hover_color='#243047',
        border_width=1,
        border_color=BORDER_SUBTLE,
        text_color=TEXT_SECONDARY,
        command=pick_mumu_dir,
    ).pack(side='right')

    # --- Live Telemetry Card ---
    status_card = ctk.CTkFrame(
        window,
        fg_color=BG_CARD,
        corner_radius=12,
        border_width=1,
        border_color=BORDER_SUBTLE,
    )
    status_card.pack(fill='x', padx=24, pady=(0, 14))

    telemetry_top = ctk.CTkFrame(status_card, fg_color='transparent')
    telemetry_top.pack(fill='x', padx=18, pady=(14, 6))

    scene_badge = ctk.CTkLabel(
        telemetry_top,
        text='● 等待进入游戏场景',
        font=('Microsoft YaHei UI', 13, 'bold'),
        text_color=WARN_COLOR,
    )
    scene_badge.pack(side='left')

    scheduler_label = ctk.CTkLabel(
        telemetry_top,
        text='已挂载调度器：0 个',
        font=('Microsoft YaHei UI', 12),
        text_color=TEXT_SECONDARY,
    )
    scheduler_label.pack(side='right')

    multiplier_display = ctk.CTkLabel(
        status_card,
        text='当前额外倍率：1.0×（原始流速）',
        font=('Microsoft YaHei UI', 15, 'bold'),
        text_color=TEXT_PRIMARY,
    )
    multiplier_display.pack(anchor='w', padx=18, pady=(2, 4))

    error_label = ctk.CTkLabel(
        status_card,
        text='倍率直接叠加在游戏当前速度上（内置 2× 叠加 1.5× = 实际 3.0×）',
        font=('Microsoft YaHei UI', 12),
        text_color=TEXT_MUTED,
        wraplength=556,
        justify='left',
    )
    error_label.pack(anchor='w', padx=18, pady=(0, 14))

    # --- Multiplier Control Buttons Card ---
    ctrl_card = ctk.CTkFrame(
        window,
        fg_color=BG_CARD,
        corner_radius=12,
        border_width=1,
        border_color=BORDER_SUBTLE,
    )
    ctrl_card.pack(fill='x', padx=24, pady=(0, 14))

    ctk.CTkLabel(
        ctrl_card,
        text='快捷倍率切换（支持局内全局热键，最高额外 10.0×）',
        font=('Microsoft YaHei UI', 12, 'bold'),
        text_color=TEXT_SECONDARY,
    ).pack(anchor='w', padx=18, pady=(12, 10))

    btn_row = ctk.CTkFrame(ctrl_card, fg_color='transparent')
    btn_row.pack(fill='x', padx=18, pady=(0, 12))
    btn_row.grid_columnconfigure((0, 1, 2, 3, 4), weight=1, uniform='col')

    buttons = {}
    slider_row = ctk.CTkFrame(ctrl_card, fg_color='transparent')
    slider_row.pack(fill='x', padx=18, pady=(0, 14))

    slider_val_label = ctk.CTkLabel(
        slider_row,
        text='精细滑块：1.0×',
        font=('Microsoft YaHei UI', 12, 'bold'),
        text_color=TEXT_SECONDARY,
        width=110,
        anchor='w',
    )
    slider_val_label.pack(side='left')

    slider_syncing = False

    def refresh_button_styles(active_val):
        nonlocal slider_syncing
        for val, btn in buttons.items():
            is_selected = abs(val - active_val) < 1e-4
            if is_selected:
                btn.configure(
                    fg_color=ACCENT_ACTIVE if val > 1 else ACCENT_PRIMARY,
                    hover_color=ACCENT_ACTIVE_HOVER if val > 1 else ACCENT_HOVER,
                    border_color='#6EE7B7' if val > 1 else '#7DD3FC',
                    border_width=2,
                    text_color='#FFFFFF',
                )
            else:
                btn.configure(
                    fg_color=BG_CARD_ALT,
                    hover_color='#243047',
                    border_color=BORDER_SUBTLE,
                    border_width=1,
                    text_color=TEXT_PRIMARY,
                )
        slider_val_label.configure(text=f'精细滑块：{active_val:g}×')
        slider_syncing = True
        try:
            factor_slider.set(max(1.0, min(10.0, float(active_val))))
        finally:
            slider_syncing = False

    def mark_disconnected(reason, exc):
        nonlocal disconnected
        if disconnected:
            return
        disconnected = True
        if hasattr(c, 'record_fault'):
            c.record_fault(reason, str(exc))
        for btn in buttons.values():
            btn.configure(state='disabled')
        factor_slider.configure(state='disabled')
        guard_switch.configure(state='disabled')
        scene_badge.configure(text='● 连接异常，已停止控制', text_color=ERR_COLOR)
        error_label.configure(
            text=f'{exc}（已停止自动查询并保留现场日志，请关闭控制台后重试）',
            text_color=ERR_COLOR,
        )

    def setfactor(v):
        nonlocal current_factor
        if disconnected:
            return
        v = round(float(v) * 2) / 2
        try:
            c.factor(v)
            current_factor = float(v)
            refresh_button_styles(current_factor)
        except Exception as e:
            mark_disconnected('factor_error', e)

    def on_slider_change(val):
        if slider_syncing or disconnected:
            return
        snapped = round(float(val) * 2) / 2
        slider_val_label.configure(text=f'精细滑块：{snapped:g}×')
        if abs(snapped - current_factor) >= 0.49:
            setfactor(snapped)

    factor_slider = ctk.CTkSlider(
        slider_row,
        from_=1.0,
        to=10.0,
        number_of_steps=18,
        command=on_slider_change,
        progress_color=ACCENT_ACTIVE,
        button_color=ACCENT_PRIMARY,
        button_hover_color=ACCENT_HOVER,
    )
    factor_slider.pack(side='left', fill='x', expand=True, padx=(8, 0))

    guard_row = ctk.CTkFrame(ctrl_card, fg_color='transparent')
    guard_row.pack(fill='x', padx=18, pady=(0, 14))
    guard_var = ctk.BooleanVar(value=True)

    def on_guard_toggle():
        if disconnected:
            return
        try:
            if hasattr(c, 'set_guard'):
                c.set_guard(guard_var.get())
        except Exception as e:
            mark_disconnected('guard_error', e)

    guard_switch = ctk.CTkSwitch(
        guard_row,
        text='弹窗防卡死保护（灵光一闪 / 选卡 / 剧情选项 / 小游戏自动降 1×）',
        variable=guard_var,
        command=on_guard_toggle,
        font=('Microsoft YaHei UI', 12),
        text_color=TEXT_SECONDARY,
        progress_color=ACCENT_ACTIVE,
    )
    guard_switch.pack(anchor='w')

    presets = [
        (1, '原速 1.0×', 'Alt+1'),
        (1.5, '额外 1.5×', 'Alt+2'),
        (2, '额外 2.0×', 'Alt+3'),
        (5, '额外 5.0×', 'Alt+4'),
        (10, '最高 10×', 'Alt+5'),
    ]

    for idx, (val, title_txt, key_hint) in enumerate(presets):
        btn = ctk.CTkButton(
            btn_row,
            text=f'{title_txt}\n[{key_hint}]',
            font=('Microsoft YaHei UI', 12, 'bold'),
            height=54,
            corner_radius=10,
            command=lambda v=val: setfactor(v),
        )
        btn.grid(row=0, column=idx, padx=(0 if idx == 0 else 4, 0 if idx == len(presets) - 1 else 4), sticky='ew')
        buttons[val] = btn

    refresh_button_styles(1.0)

    # --- Footer & Hotkey Status ---
    footer = ctk.CTkFrame(window, fg_color='transparent')
    footer.pack(fill='x', padx=24, pady=(0, 12))

    hotkeys = GlobalHotkeys()
    hotkey_msg = '全局热键：Alt+1 原速 · Alt+2 1.5× · Alt+3 2× · Alt+4 5× · Alt+5 10×'
    hotkey_color = '#34D399'
    if hotkeys.errors:
        hotkey_msg = '热键注册异常：' + ', '.join(hotkeys.errors)
        hotkey_color = ERR_COLOR

    ctk.CTkLabel(
        footer,
        text=hotkey_msg,
        font=('Microsoft YaHei UI', 12),
        text_color=hotkey_color,
    ).pack(anchor='w')

    ctk.CTkLabel(
        footer,
        text='安全保护：切出游戏窗口自动暂停加速，关闭本控制台自动恢复原始流速并清理临时会话。',
        font=('Microsoft YaHei UI', 11),
        text_color=TEXT_MUTED,
    ).pack(anchor='w', pady=(3, 0))

    def hotkey_poll():
        if disconnected:
            return
        for value in hotkeys.poll():
            setfactor(value)
            if disconnected:
                return
        window.after(50, hotkey_poll)

    window.after(50, hotkey_poll)

    last_state = None

    def poll():
        nonlocal last_state, current_factor
        try:
            s = c.heartbeat()
            if not s['foreground']:
                scene_text = '● 游戏处于后台（已自动恢复原速）'
                scene_col = TEXT_SECONDARY
            elif s.get('coop'):
                scene_text = '● 联机模式（已自动恢复原速）'
                scene_col = WARN_COLOR
            elif s.get('guard') and s.get('guardEnabled', True):
                scene_text = '● 选卡 / 灵光一闪保护中（已自动降 1×）'
                scene_col = WARN_COLOR
            elif s['contentReady']:
                scene_text = '● 战斗 / 演出场景运行中' if s['battle'] else '● 事件 / 界面场景运行中'
                scene_col = '#34D399'
            else:
                scene_text = '● 等待进入游戏内容场景'
                scene_col = WARN_COLOR

            scene_badge.configure(text=scene_text, text_color=scene_col)
            scheduler_label.configure(text=f"已调整调度器：{s['modified']} 个")

            fac = float(s['factor'])
            if abs(fac - current_factor) > 1e-4:
                current_factor = fac
                refresh_button_styles(current_factor)

            if fac <= 1.0:
                multiplier_display.configure(text='当前额外倍率：1.0×（原始流速）', text_color=TEXT_PRIMARY)
            else:
                multiplier_display.configure(
                    text=f'当前额外倍率：{fac:g}×（叠加内置 2× 为 {fac * 2:g}×）',
                    text_color='#38BDF8',
                )

            if s['error']:
                error_label.configure(text=f"状态提示：{s['error']}", text_color=ERR_COLOR)
            else:
                error_label.configure(
                    text='日常推图建议优先使用 1.5×，结算或抽卡前可按 Alt+1 切回原速。',
                    text_color=TEXT_MUTED,
                )

            key = (s['factor'], s['contentReady'], s['battle'], s['foreground'], s.get('coop', False), s.get('guard', False), s['modified'], s['error'])
            if key != last_state:
                c.record('state', s)
                last_state = key
        except Exception as e:
            mark_disconnected('poll_error', e)
            return
        window.after(POLL_INTERVAL_MS, poll)

    window.after(100, poll)
    try:
        window.mainloop()
    finally:
        hotkeys.close()


class GlobalHotkeys:
    """Register and drain hotkeys in an owned thread; Tk consumes queued actions."""

    def __init__(self):
        self.events = queue.Queue()
        self.stop = threading.Event()
        self.ready = threading.Event()
        self.thread = threading.Thread(target=self.worker, daemon=True)
        self.thread.start()
        self.ready.wait(5)
        if not self.ready.is_set():
            raise RuntimeError('Hotkey initialization timed out')

    def worker(self):
        self.errors = []
        try:
            self.register()
        except Exception as e:
            self.errors.append(str(e))
            self.ready.set()
            return
        self.ready.set()
        try:
            while not self.stop.wait(0.02):
                for value in self.drain():
                    self.events.put(value)
        finally:
            self.unregister()

    def register(self):
        self.api = ctypes.WinDLL('user32', use_last_error=True)
        self.api.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
        self.api.RegisterHotKey.restype = wintypes.BOOL
        self.api.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
        self.api.UnregisterHotKey.restype = wintypes.BOOL
        self.api.PeekMessageW.argtypes = [
            ctypes.POINTER(wintypes.MSG),
            wintypes.HWND,
            wintypes.UINT,
            wintypes.UINT,
            wintypes.UINT,
        ]
        self.api.PeekMessageW.restype = wintypes.BOOL
        self.bindings = {}
        self.errors = []
        for ident, key, value in [
            (0x4351, 0x31, 1),
            (0x4352, 0x32, 1.5),
            (0x4353, 0x33, 2),
            (0x4354, 0x34, 5),
            (0x4355, 0x35, 10),
        ]:
            if self.api.RegisterHotKey(None, ident, 0x0001 | 0x4000, key):
                self.bindings[ident] = value
            else:
                self.errors.append(f'Alt+{chr(key)} (Win32 {ctypes.get_last_error()})')

    def drain(self):
        message = wintypes.MSG()
        values = []
        while self.api.PeekMessageW(ctypes.byref(message), wintypes.HWND(-1), 0x0312, 0x0312, 1):
            if message.wParam in self.bindings:
                values.append(self.bindings[message.wParam])
        return values

    def unregister(self):
        for ident in self.bindings:
            self.api.UnregisterHotKey(None, ident)
        self.bindings.clear()

    def poll(self):
        values = []
        while True:
            try:
                values.append(self.events.get_nowait())
            except queue.Empty:
                return values

    def close(self):
        self.stop.set()
        self.thread.join(timeout=2)
