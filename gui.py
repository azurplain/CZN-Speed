import ctypes
import json
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from ctypes import wintypes
from pathlib import Path

from i18n import CODE_TO_LABEL, LABEL_TO_CODE, LANG_CHOICES, load_language, save_language, tr

try:
    import customtkinter as ctk
except ImportError as exc:
    raise RuntimeError(
        '缺少界面依赖库 customtkinter。\n'
        '请在项目目录运行以下命令安装后重试：\n'
        '.\\.venv\\Scripts\\python.exe -m pip install customtkinter'
    ) from exc

ROOT = Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parent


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

    lang = load_language()
    t = lambda key, **kw: tr(lang, key, **kw)

    window = ctk.CTk()
    window.title(t('window_title'))
    window.geometry('700x670')
    window.resizable(False, False)
    window.configure(fg_color=BG_ROOT)

    window.update_idletasks()
    x = (window.winfo_screenwidth() - 700) // 2
    y = (window.winfo_screenheight() - 670) // 2
    window.geometry(f'700x670+{max(0, x)}+{max(0, y)}')

    current_factor = 1.0
    mode = 'connected' if getattr(c, 'connected', True) else 'searching'
    disconnect_err = ''
    connect_err = ''
    connect_busy = False
    next_search_at = 0.0
    connect_results = queue.Queue()
    POLL_INTERVAL_MS = 1000
    SEARCH_INTERVAL_SEC = 2.5
    last_snapshot = None

    def current_region_key():
        return 'region_cn' if getattr(c, 'profile', {}).get('name') == 'cn' else 'region_global'

    def current_badge_text():
        if mode != 'connected':
            return f" {t('badge_standby')} "
        return f" {t(current_region_key())} {getattr(c, 'game_version', 'unknown')} · A{getattr(c, 'android_version', '?')} #{getattr(c, 'instance_index', '?')} "

    def current_subtitle_text():
        if mode != 'connected' or not getattr(c, 'serial', None):
            return t('subtitle_waiting')
        return t('subtitle', serial=c.serial)

    # --- Header Section ---
    header = ctk.CTkFrame(window, fg_color='transparent')
    header.pack(fill='x', padx=24, pady=(18, 12))

    title_row = ctk.CTkFrame(header, fg_color='transparent')
    title_row.pack(fill='x')

    header_title_label = ctk.CTkLabel(
        title_row,
        text=t('header_title'),
        font=('Microsoft YaHei UI', 19, 'bold'),
        text_color=TEXT_PRIMARY,
    )
    header_title_label.pack(side='left')

    lang_menu = ctk.CTkOptionMenu(
        title_row,
        values=[label for _, label in LANG_CHOICES],
        width=92,
        height=26,
        corner_radius=6,
        font=('Microsoft YaHei UI', 11),
        fg_color=BG_CARD_ALT,
        button_color='#243047',
        button_hover_color='#334155',
        text_color=TEXT_PRIMARY,
    )
    lang_menu.set(CODE_TO_LABEL.get(lang, '简体中文'))
    lang_menu.pack(side='right', padx=(8, 0))

    badge_instance = ctk.CTkLabel(
        title_row,
        text=current_badge_text(),
        font=('Microsoft YaHei UI', 11, 'bold'),
        text_color='#38BDF8',
        fg_color='#0C2D48',
        corner_radius=6,
        height=26,
    )
    badge_instance.pack(side='right')

    sub_row = ctk.CTkFrame(header, fg_color='transparent')
    sub_row.pack(fill='x', pady=(6, 0))

    subtitle_label = ctk.CTkLabel(
        sub_row,
        text=current_subtitle_text(),
        font=('Microsoft YaHei UI', 11),
        text_color=TEXT_SECONDARY,
    )
    subtitle_label.pack(side='left')

    def pick_mumu_dir():
        from tkinter import filedialog, messagebox
        import runtime_session as transport
        picked = filedialog.askdirectory(title=t('pick_mumu_title'))
        if not picked:
            return
        try:
            saved = transport.save_custom_adb(picked)
            messagebox.showinfo(t('pick_mumu_ok_title'), t('pick_mumu_ok_msg', path=saved))
        except Exception as err:
            messagebox.showerror(t('pick_mumu_err_title'), str(err))

    def open_magisk_helper():
        script = ROOT / 'tools' / 'Run-MagiskSetup.ps1'
        if script.exists():
            subprocess.Popen(
                ['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-NoExit', '-File', str(script), '-Lang', lang],
                creationflags=subprocess.CREATE_NEW_CONSOLE,
            )

    donate_win = {'ref': None, 'img': None}

    def open_donate_popup():
        existing = donate_win['ref']
        if existing is not None and existing.winfo_exists():
            existing.lift()
            existing.focus_force()
            return
        top = ctk.CTkToplevel(window)
        top.title(t('donate_title'))
        top.geometry('340x380')
        top.resizable(False, False)
        top.configure(fg_color=BG_ROOT)
        top.transient(window)
        donate_win['ref'] = top

        ctk.CTkLabel(
            top,
            text=t('donate_desc'),
            font=('Microsoft YaHei UI', 12),
            text_color=TEXT_PRIMARY,
            wraplength=296,
            justify='center',
        ).pack(padx=20, pady=(18, 12))

        qr_path = ROOT / 'assets' / 'donate_qr.png'
        if qr_path.exists():
            photo = tk.PhotoImage(file=str(qr_path))
            donate_win['img'] = photo
            qr_frame = ctk.CTkFrame(top, fg_color='#FFFFFF', corner_radius=14)
            qr_frame.pack(pady=(0, 14))
            tk.Label(qr_frame, image=photo, bg='#FFFFFF', bd=0).pack(padx=10, pady=10)
        else:
            ctk.CTkLabel(top, text=t('donate_missing'), text_color=ERR_COLOR).pack(pady=40)

        ctk.CTkButton(
            top,
            text=t('donate_close'),
            width=110,
            height=30,
            corner_radius=8,
            fg_color=BG_CARD_ALT,
            hover_color='#243047',
            command=top.destroy,
        ).pack(pady=(0, 14))

    btn_donate = ctk.CTkButton(
        sub_row,
        text=t('btn_donate'),
        font=('Microsoft YaHei UI', 11, 'bold'),
        width=74,
        height=24,
        corner_radius=6,
        fg_color='#3B2F13',
        hover_color='#57431A',
        border_width=1,
        border_color='#B45309',
        text_color='#FCD34D',
        command=open_donate_popup,
    )
    btn_donate.pack(side='right', padx=(6, 0))

    btn_magisk = ctk.CTkButton(
        sub_row,
        text=t('btn_magisk'),
        font=('Microsoft YaHei UI', 11),
        width=112,
        height=24,
        corner_radius=6,
        fg_color=BG_CARD_ALT,
        hover_color='#243047',
        border_width=1,
        border_color=BORDER_SUBTLE,
        text_color=TEXT_SECONDARY,
        command=open_magisk_helper,
    )
    btn_magisk.pack(side='right', padx=(6, 0))

    btn_mumu_dir = ctk.CTkButton(
        sub_row,
        text=t('btn_mumu_dir'),
        font=('Microsoft YaHei UI', 11),
        width=98,
        height=24,
        corner_radius=6,
        fg_color=BG_CARD_ALT,
        hover_color='#243047',
        border_width=1,
        border_color=BORDER_SUBTLE,
        text_color=TEXT_SECONDARY,
        command=pick_mumu_dir,
    )
    btn_mumu_dir.pack(side='right')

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
        text=t('scene_waiting'),
        font=('Microsoft YaHei UI', 13, 'bold'),
        text_color=WARN_COLOR,
    )
    scene_badge.pack(side='left')

    scheduler_label = ctk.CTkLabel(
        telemetry_top,
        text=t('sched_count', n=0),
        font=('Microsoft YaHei UI', 12),
        text_color=TEXT_SECONDARY,
    )
    scheduler_label.pack(side='right')

    btn_retry = ctk.CTkButton(
        telemetry_top,
        text=t('btn_retry'),
        font=('Microsoft YaHei UI', 11, 'bold'),
        width=76,
        height=24,
        corner_radius=6,
        fg_color=ACCENT_PRIMARY,
        hover_color=ACCENT_HOVER,
        text_color='#FFFFFF',
    )

    multiplier_display = ctk.CTkLabel(
        status_card,
        text=t('mult_1x'),
        font=('Microsoft YaHei UI', 15, 'bold'),
        text_color=TEXT_PRIMARY,
    )
    multiplier_display.pack(anchor='w', padx=18, pady=(2, 4))

    error_label = ctk.CTkLabel(
        status_card,
        text=t('tip_default'),
        font=('Microsoft YaHei UI', 12),
        text_color=TEXT_MUTED,
        wraplength=610,
        justify='left',
    )
    error_label.pack(anchor='w', padx=18, pady=(0, 14))

    # --- Multiplier Control Card ---
    ctrl_card = ctk.CTkFrame(
        window,
        fg_color=BG_CARD,
        corner_radius=12,
        border_width=1,
        border_color=BORDER_SUBTLE,
    )
    ctrl_card.pack(fill='x', padx=24, pady=(0, 14))

    ctrl_title_label = ctk.CTkLabel(
        ctrl_card,
        text=t('ctrl_title'),
        font=('Microsoft YaHei UI', 12, 'bold'),
        text_color=TEXT_SECONDARY,
    )
    ctrl_title_label.pack(anchor='w', padx=18, pady=(12, 10))

    btn_row = ctk.CTkFrame(ctrl_card, fg_color='transparent')
    btn_row.pack(fill='x', padx=18, pady=(0, 12))
    btn_row.grid_columnconfigure((0, 1, 2, 3, 4), weight=1, uniform='col')

    buttons = {}
    slider_row = ctk.CTkFrame(ctrl_card, fg_color='transparent')
    slider_row.pack(fill='x', padx=18, pady=(0, 14))

    slider_val_label = ctk.CTkLabel(
        slider_row,
        text=t('slider_label', val=1.0),
        font=('Microsoft YaHei UI', 12, 'bold'),
        text_color=TEXT_SECONDARY,
        width=116,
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
        slider_val_label.configure(text=t('slider_label', val=active_val))
        slider_syncing = True
        try:
            factor_slider.set(max(1.0, min(10.0, float(active_val))))
        finally:
            slider_syncing = False

    def set_controls_enabled(enabled):
        st = 'normal' if enabled else 'disabled'
        for btn in buttons.values():
            btn.configure(state=st)
        factor_slider.configure(state=st)
        guard_switch.configure(state=st)

    def mark_disconnected(reason, exc):
        nonlocal mode, disconnect_err
        if mode == 'disconnected':
            return
        mode = 'disconnected'
        disconnect_err = str(exc)
        if hasattr(c, 'record_fault'):
            c.record_fault(reason, disconnect_err)
        if hasattr(c, 'detach'):
            c.detach()
        set_controls_enabled(False)
        badge_instance.configure(text=current_badge_text())
        subtitle_label.configure(text=current_subtitle_text())
        scene_badge.configure(text=t('scene_disconnected'), text_color=ERR_COLOR)
        error_label.configure(text=t('tip_disconnected', err=disconnect_err), text_color=ERR_COLOR)
        btn_retry.pack(side='right', padx=(0, 8))

    def start_searching():
        nonlocal mode, disconnect_err, connect_err, last_snapshot, next_search_at
        btn_retry.pack_forget()
        mode = 'searching'
        disconnect_err = ''
        connect_err = ''
        last_snapshot = None
        next_search_at = 0.0
        set_controls_enabled(False)
        badge_instance.configure(text=current_badge_text())
        subtitle_label.configure(text=current_subtitle_text())
        scene_badge.configure(text=t('scene_searching'), text_color=WARN_COLOR)
        scheduler_label.configure(text=t('sched_count', n=0))
        multiplier_display.configure(text=t('mult_1x'), text_color=TEXT_PRIMARY)
        error_label.configure(text=t('subtitle_waiting'), text_color=TEXT_MUTED)
        trigger_connect_attempt()

    btn_retry.configure(command=start_searching)

    def setfactor(v):
        nonlocal current_factor
        if mode != 'connected':
            return
        v = round(float(v) * 2) / 2
        try:
            c.factor(v)
            current_factor = float(v)
            refresh_button_styles(current_factor)
        except Exception as e:
            mark_disconnected('factor_error', e)

    def on_slider_change(val):
        if slider_syncing or mode != 'connected':
            return
        snapped = round(float(val) * 2) / 2
        slider_val_label.configure(text=t('slider_label', val=snapped))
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
        if mode != 'connected':
            return
        try:
            if hasattr(c, 'set_guard'):
                c.set_guard(guard_var.get())
        except Exception as e:
            mark_disconnected('guard_error', e)

    guard_switch = ctk.CTkSwitch(
        guard_row,
        text=t('guard_switch'),
        variable=guard_var,
        command=on_guard_toggle,
        font=('Microsoft YaHei UI', 12),
        text_color=TEXT_SECONDARY,
        progress_color=ACCENT_ACTIVE,
    )
    guard_switch.pack(anchor='w')

    presets = [
        (1, 'preset_1', 'Alt+1'),
        (1.5, 'preset_1_5', 'Alt+2'),
        (2, 'preset_2', 'Alt+3'),
        (5, 'preset_5', 'Alt+4'),
        (10, 'preset_10', 'Alt+5'),
    ]

    for idx, (val, key_name, key_hint) in enumerate(presets):
        btn = ctk.CTkButton(
            btn_row,
            text=f'{t(key_name)}\n[{key_hint}]',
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
    hotkey_label = ctk.CTkLabel(
        footer,
        text=t('hotkey_err', errs=', '.join(hotkeys.errors)) if hotkeys.errors else t('hotkey_ok'),
        font=('Microsoft YaHei UI', 12),
        text_color=ERR_COLOR if hotkeys.errors else '#34D399',
    )
    hotkey_label.pack(anchor='w')

    footer_note_label = ctk.CTkLabel(
        footer,
        text=t('footer_note'),
        font=('Microsoft YaHei UI', 11),
        text_color=TEXT_MUTED,
    )
    footer_note_label.pack(anchor='w', pady=(3, 0))

    # --- Post-Magisk Setup Guide Card ---
    guide_card = ctk.CTkFrame(
        window,
        fg_color=BG_CARD,
        corner_radius=10,
        border_width=1,
        border_color=BORDER_SUBTLE,
    )
    guide_card.pack(fill='x', padx=24, pady=(0, 14))

    guide_title_label = ctk.CTkLabel(
        guide_card,
        text=t('guide_title'),
        font=('Microsoft YaHei UI', 11, 'bold'),
        text_color='#38BDF8',
    )
    guide_title_label.pack(anchor='w', padx=14, pady=(8, 2))

    guide_body_label = ctk.CTkLabel(
        guide_card,
        text=t('guide_body'),
        font=('Microsoft YaHei UI', 11),
        text_color=TEXT_SECONDARY,
        wraplength=624,
        justify='left',
    )
    guide_body_label.pack(anchor='w', padx=14, pady=(0, 8))

    def render_snapshot(s):
        if not s['foreground']:
            scene_text, scene_col = t('scene_bg'), TEXT_SECONDARY
        elif s.get('coop'):
            scene_text, scene_col = t('scene_coop'), WARN_COLOR
        elif s.get('guard') and s.get('guardEnabled', True):
            scene_text, scene_col = t('scene_guard'), WARN_COLOR
        elif s['contentReady']:
            scene_text = t('scene_battle') if s['battle'] else t('scene_event')
            scene_col = '#34D399'
        else:
            scene_text, scene_col = t('scene_waiting'), WARN_COLOR

        scene_badge.configure(text=scene_text, text_color=scene_col)
        scheduler_label.configure(text=t('sched_count', n=s['modified']))

        fac = float(s['factor'])
        if fac <= 1.0:
            multiplier_display.configure(text=t('mult_1x'), text_color=TEXT_PRIMARY)
        else:
            multiplier_display.configure(
                text=t('mult_nx', fac=fac, total=fac * 2),
                text_color='#38BDF8',
            )

        if s['error']:
            error_label.configure(text=t('tip_error', err=s['error']), text_color=ERR_COLOR)
        else:
            error_label.configure(text=t('tip_default'), text_color=TEXT_MUTED)

    def on_language_change(selected_label):
        nonlocal lang
        new_lang = LABEL_TO_CODE.get(selected_label, 'zh_CN')
        if new_lang == lang:
            return
        lang = new_lang
        save_language(lang)
        window.title(t('window_title'))
        header_title_label.configure(text=t('header_title'))
        badge_instance.configure(text=current_badge_text())
        subtitle_label.configure(text=current_subtitle_text())
        btn_mumu_dir.configure(text=t('btn_mumu_dir'))
        btn_magisk.configure(text=t('btn_magisk'))
        btn_donate.configure(text=t('btn_donate'))
        btn_retry.configure(text=t('btn_retry'))
        ctrl_title_label.configure(text=t('ctrl_title'))
        guard_switch.configure(text=t('guard_switch'))
        for val, key_name, key_hint in presets:
            buttons[val].configure(text=f'{t(key_name)}\n[{key_hint}]')
        slider_val_label.configure(text=t('slider_label', val=current_factor))
        hotkey_label.configure(text=t('hotkey_err', errs=', '.join(hotkeys.errors)) if hotkeys.errors else t('hotkey_ok'))
        footer_note_label.configure(text=t('footer_note'))
        guide_title_label.configure(text=t('guide_title'))
        guide_body_label.configure(text=t('guide_body'))
        if mode == 'disconnected':
            scene_badge.configure(text=t('scene_disconnected'), text_color=ERR_COLOR)
            error_label.configure(text=t('tip_disconnected', err=disconnect_err), text_color=ERR_COLOR)
        elif mode == 'searching':
            scene_badge.configure(text=t('scene_searching'), text_color=WARN_COLOR)
            scheduler_label.configure(text=t('sched_count', n=0))
            multiplier_display.configure(text=t('mult_1x'))
            error_label.configure(text=connect_err or t('subtitle_waiting'), text_color=WARN_COLOR if connect_err else TEXT_MUTED)
        elif last_snapshot is not None:
            render_snapshot(last_snapshot)
        else:
            scene_badge.configure(text=t('scene_waiting'))
            scheduler_label.configure(text=t('sched_count', n=0))
            multiplier_display.configure(text=t('mult_1x'))
            error_label.configure(text=t('tip_default'))

    lang_menu.configure(command=on_language_change)

    def hotkey_poll():
        if mode == 'connected':
            for value in hotkeys.poll():
                setfactor(value)
                if mode != 'connected':
                    break
        else:
            hotkeys.poll()
        window.after(50, hotkey_poll)

    window.after(50, hotkey_poll)

    last_state = None

    def trigger_connect_attempt():
        nonlocal connect_busy
        if mode != 'searching' or connect_busy:
            return
        connect_busy = True

        def worker():
            try:
                c.connect()
                connect_results.put((True, ''))
            except Exception as exc:
                connect_results.put((False, str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def search_loop():
        nonlocal connect_busy, connect_err, mode, current_factor, last_state, next_search_at
        if mode == 'searching':
            while True:
                try:
                    ok, msg = connect_results.get_nowait()
                except queue.Empty:
                    break
                connect_busy = False
                if ok:
                    mode = 'connected'
                    connect_err = ''
                    current_factor = 1.0
                    last_state = None
                    set_controls_enabled(True)
                    refresh_button_styles(1.0)
                    badge_instance.configure(text=current_badge_text())
                    subtitle_label.configure(text=current_subtitle_text())
                    if hasattr(c, 'set_guard'):
                        try:
                            c.set_guard(guard_var.get())
                        except Exception:
                            pass
                    window.after(100, poll)
                    break
                else:
                    connect_err = msg
                    next_search_at = time.monotonic() + SEARCH_INTERVAL_SEC
                    scene_badge.configure(text=t('scene_searching'), text_color=WARN_COLOR)
                    error_label.configure(text=msg, text_color=WARN_COLOR)
            if mode == 'searching' and not connect_busy and time.monotonic() >= next_search_at:
                trigger_connect_attempt()
        window.after(250, search_loop)

    def poll():
        nonlocal last_state, current_factor, last_snapshot
        if mode != 'connected':
            return
        try:
            s = c.heartbeat()
            last_snapshot = s
            fac = float(s['factor'])
            if abs(fac - current_factor) > 1e-4:
                current_factor = fac
                refresh_button_styles(current_factor)
            render_snapshot(s)

            key = (s['factor'], s['contentReady'], s['battle'], s['foreground'], s.get('coop', False), s.get('guard', False), s['modified'], s['error'])
            if key != last_state:
                c.record('state', s)
                last_state = key
        except Exception as e:
            mark_disconnected('poll_error', e)
            return
        window.after(POLL_INTERVAL_MS, poll)

    if mode == 'connected':
        set_controls_enabled(True)
        window.after(100, poll)
    else:
        set_controls_enabled(False)
        scene_badge.configure(text=t('scene_searching'), text_color=WARN_COLOR)
        error_label.configure(text=t('subtitle_waiting'), text_color=TEXT_MUTED)
        trigger_connect_attempt()
    window.after(250, search_loop)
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
