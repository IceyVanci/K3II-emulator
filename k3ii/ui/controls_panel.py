# -*- coding: utf-8 -*-
"""v25.0 控制窗（ControlsPanel）：GFX 对标的宿主控制中心面板。

内容：当前状态摘要（曝光模式 · 对焦方式 · 前/后拨轮目标）；模式拨盘（8 模式环形，点击/滚轮/◀▶，
改 exposure_mode 并触发 E-Dial 默认表）；对焦方式 3 按钮（AF.S/AF.C/MF）；快捷操作（抓一帧/恢复/开襟浮动/机身）；
快捷键提示；边界说明。

诚实边界：全部是宿主演示值/宿主 Tk 窗口；不是固件 Controls、不做真实对焦/AE，不写检查点/镜像/引擎。
"""

from .controls_widgets import (DIAL_CENTER, DIAL_SIZE, EXPOSURE_MODES, FOCUS_MODES,
                               mode_dial_hit, mode_dial_positions, mode_index)


def controls_summary(mode, focus, front_target, rear_target):
    """控制窗顶部摘要（纯函数；供无 Tk 测试）。"""
    return "当前：%s · %s · 前→%s / 后→%s（宿主演示）" % (mode, focus, front_target, rear_target)


class ControlsPanel:
    """独立控制窗（Tk Toplevel）：模式拨盘 + 对焦方式 + 快捷操作 + 快捷键提示。"""
    WINDOW_ID = "controls"
    TITLE = "PENTAX K-3 II · 控制窗（宿主 Controls）"

    def __init__(self, app):
        self.app = app
        self.top = None
        self.canvas = None
        self.summary = None
        self.hint_label = None
        self.bound_label = None
        self.ui_theme_btn = None
        self.auto_btn = None
        self.all_btn = None
        self.pos_btn = None
        self.focus_btns = {}
        self.visible = False
        self._pos = None
        self._last = None

    def _c(self, origin_hex):
        """v26.0：当前宿主 UI 配色下 origin 色对应的颜色（无 app._c 时原样；纯测试 fake 安全）。"""
        fn = getattr(self.app, "_c", None)
        if callable(fn):
            try:
                return fn(origin_hex)
            except Exception:
                pass
        return origin_hex

    def _status(self, text, sticky=2.0):
        fn = getattr(self.app, "_set_status", None)
        if callable(fn):
            try:
                fn(text, sticky=sticky)
            except Exception:
                pass

    def _host(self):
        return getattr(getattr(self.app, "screen", None), "host_params", None)

    def _targets(self):
        out = {"front": "?", "rear": "?"}
        fn = getattr(getattr(self.app, "screen", None), "host_dial_rows", None)
        if callable(fn):
            try:
                for row in fn():
                    out[row.get("dial")] = row.get("target_label", "?")
            except Exception:
                pass
        return out.get("front", "?"), out.get("rear", "?")

    # ---- 建窗 ----------------------------------------------------
    def _build(self):
        import tkinter as tk
        bg = getattr(self.app, "_bg", self._c("#141414"))
        top = tk.Toplevel(self.app.root)
        top.title(self.TITLE)
        top.configure(bg=bg)
        top.protocol("WM_DELETE_WINDOW", self._on_wm_close)
        _kp = getattr(self.app, "_on_keypress", None)      # v25：控制窗焦点时也响应宿主快捷键
        if callable(_kp):
            top.bind("<KeyPress>", _kp, add="+")
        self.summary = tk.Label(top, text="", anchor="w", justify="left", fg=self._c("#ffd27f"), bg=bg,
                                font=("Microsoft YaHei UI", 9, "bold"))
        self.summary.pack(fill="x", padx=10, pady=(8, 2))
        # 模式拨盘
        df = tk.LabelFrame(top, text="曝光模式拨盘（点击/滚轮/◀▶；改 exposure_mode 宿主示意）",
                           fg=self._c("#ffd27f"), bg=bg, font=("Microsoft YaHei UI", 9, "bold"), padx=4, pady=4)
        df.pack(fill="x", padx=8, pady=(4, 2))
        self.canvas = tk.Canvas(df, width=DIAL_SIZE[0], height=DIAL_SIZE[1], bg=self._c("#101010"),
                                highlightthickness=0, cursor="hand2")
        self.canvas.pack(pady=(2, 2))
        self.canvas.bind("<Button-1>", self._on_mode_click)
        self.canvas.bind("<MouseWheel>", self._on_mode_wheel)
        brow = tk.Frame(df, bg=bg)
        brow.pack(fill="x", pady=(0, 2))
        tk.Button(brow, text="◀ 上一模式", command=lambda: self._cycle_mode(-1)).pack(side="left")
        tk.Button(brow, text="下一模式 ▶", command=lambda: self._cycle_mode(1)).pack(side="right")
        # 对焦方式
        ff = tk.LabelFrame(top, text="对焦方式（AF.S / AF.C / MF；宿主示意，不做真实对焦）",
                           fg=self._c("#ffd27f"), bg=bg, font=("Microsoft YaHei UI", 9, "bold"), padx=4, pady=4)
        ff.pack(fill="x", padx=8, pady=(4, 2))
        frow = tk.Frame(ff, bg=bg)
        frow.pack(fill="x")
        self.focus_btns = {}
        for v in FOCUS_MODES:
            b = tk.Button(frow, text=v, width=9, command=lambda val=v: self._set_focus(val))
            b.pack(side="left", padx=4, pady=3)
            self.focus_btns[v] = b
        # 快捷操作
        qf = tk.LabelFrame(top, text="快捷操作（宿主）", fg=self._c("#ffd27f"), bg=bg,
                           font=("Microsoft YaHei UI", 9, "bold"), padx=4, pady=4)
        qf.pack(fill="x", padx=8, pady=(4, 2))
        qrow1 = tk.Frame(qf, bg=bg); qrow1.pack(fill="x")
        qrow2 = tk.Frame(qf, bg=bg); qrow2.pack(fill="x")
        tk.Button(qrow1, text="抓一帧", command=self._act_capture).pack(side="left", padx=3, pady=2)
        tk.Button(qrow1, text="恢复手册示例（全部 16 项）", command=self._act_reset).pack(side="left", padx=3, pady=2)
        tk.Button(qrow1, text="整理窗口", command=self._act_arrange).pack(side="left", padx=3, pady=2)
        self.auto_btn = tk.Button(qrow1, text="", command=self._on_auto_arrange)
        self.auto_btn.pack(side="left", padx=3, pady=2)
        tk.Button(qrow2, text="浮动屏幕窗 开/关", command=lambda: self._act_toggle("float")).pack(side="left", padx=3, pady=2)
        tk.Button(qrow2, text="机身窗 开/关", command=lambda: self._act_toggle("body")).pack(side="left", padx=3, pady=2)
        self.ui_theme_btn = tk.Button(qrow2, text="", command=self._on_ui_theme)
        self.ui_theme_btn.pack(side="left", padx=3, pady=2)
        self.all_btn = tk.Button(qrow2, text="", command=self._act_toggle_all)
        self.all_btn.pack(side="left", padx=3, pady=2)
        self.pos_btn = tk.Button(qrow2, text="记住窗口位置", command=self._act_remember_positions)
        self.pos_btn.pack(side="left", padx=3, pady=2)
        # 快捷键提示 + 边界
        self.hint_label = tk.Label(top, text="", anchor="w", justify="left", fg=self._c("#bbbbbb"), bg=bg,
                                   font=("Microsoft YaHei UI", 8), wraplength=430)
        self.hint_label.pack(fill="x", padx=10, pady=(6, 0))
        self.bound_label = tk.Label(top, text="边界：控制窗只改宿主示意值（非固件/机内状态、不写检查点/镜像）；模式/对焦只重画 Status/Live View 示意，不做真实 AE/AF。",
                                    anchor="w", justify="left", fg=self._c("#888888"), bg=bg,
                                    font=("Microsoft YaHei UI", 8), wraplength=430)
        self.bound_label.pack(fill="x", padx=10, pady=(2, 8))
        self.top = top
        self.refresh()

    # ---- 刷新 ----------------------------------------------------
    def refresh(self):
        hp = self._host()
        mode = focus = None
        if hp is not None:
            try:
                mode = hp.value("exposure_mode"); focus = hp.value("focus")
            except Exception:
                mode = focus = None
        if self.top is None:
            return
        if self.summary is not None:
            if mode is None:
                self.summary.config(text="当前：非 realscreen 源（无宿主参数台；控制窗仅显示）")
            else:
                fl, rl = self._targets()
                self.summary.config(text=controls_summary(mode, focus, fl, rl))
        self._draw_dial(mode)
        for v, b in self.focus_btns.items():
            active = (v == focus)
            try:
                b.config(bg=self._c("#ffd27f") if active else self._c("#262626"), fg=self._c("#111111") if active else self._c("#dddddd"),
                         relief="sunken" if active else "raised",
                         activebackground=self._c("#ffd27f") if active else self._c("#333333"),
                         activeforeground=self._c("#111111") if active else self._c("#dddddd"))
            except Exception:
                pass
        if self.hint_label is not None:
            kb = getattr(self.app, "keybindings", None)
            hint = "快捷键：—"
            if kb is not None:
                try:
                    hint = kb.compact_hint() if callable(getattr(kb, "compact_hint", None)) else kb.shortcut_hint()
                except Exception:
                    try:
                        hint = kb.shortcut_hint()
                    except Exception:
                        hint = "快捷键：—"
            self.hint_label.config(text=hint + "\n（主窗/面板有焦点时；只驱动宿主功能）")
        if self.ui_theme_btn is not None:
            try:
                theme = getattr(self.app, "ui_theme", "origin")
                self.ui_theme_btn.config(text="界面配色：%s（点此切换）" % theme)
            except Exception:
                pass
        if self.auto_btn is not None:
            try:
                self.auto_btn.config(text="自动整理：%s（点此切换）"
                                     % ("开" if getattr(self.app, "auto_arrange", True) else "关"))
            except Exception:
                pass
        if self.all_btn is not None:
            try:
                wl = getattr(self.app, "window_layout", None)
                any_open = bool(wl.open_ids()) if wl is not None else False
                self.all_btn.config(text="收起全部面板" if any_open else "打开全部面板")
            except Exception:
                pass

    def _draw_dial(self, mode):
        c = self.canvas
        if c is None:
            return
        try:
            c.delete("all")
            cx, cy = DIAL_CENTER
            c.create_oval(cx - 98, cy - 98, cx + 98, cy + 98, outline=self._c("#333333"), width=1)
            c.create_oval(cx - 34, cy - 34, cx + 34, cy + 34, fill=self._c("#181818"), outline=self._c("#777777"), width=2)
            idx = mode_index(mode) if mode is not None else None
            for i, (label, x, y, _ang) in enumerate(mode_dial_positions()):
                active = (i == idx)
                r = 21
                c.create_oval(x - r, y - r, x + r, y + r,
                              fill=self._c("#ffd27f") if active else self._c("#262626"),
                              outline=self._c("#ffd27f") if active else self._c("#555555"), width=2 if active else 1)
                c.create_text(x, y, text=label, fill=self._c("#111111") if active else self._c("#dddddd"),
                              font=("Consolas", 10, "bold"))
            c.create_text(cx, cy - 10, text="曝光模式", fill=self._c("#888888"), font=("Microsoft YaHei UI", 7))
            c.create_text(cx, cy + 9, text=str(mode) if mode is not None else "—", fill=self._c("#ffffff"),
                          font=("Consolas", 16, "bold"))
        except Exception:
            pass

    # ---- 动作 ----------------------------------------------------
    def _choose_mode_index(self, idx):
        if idx is None:
            return False
        fn = getattr(self.app, "_set_param_value", None)
        if not callable(fn):
            self._status("控制窗：当前源没有宿主参数台（不能改曝光模式）", sticky=1.5)
            return False
        changed = fn("exposure_mode", EXPOSURE_MODES[int(idx)])
        self.refresh()
        return bool(changed)

    def _cycle_mode(self, step):
        hp = self._host()
        if hp is None:
            self._status("控制窗：当前源没有宿主参数台（不能改曝光模式）", sticky=1.5)
            return False
        try:
            cur = hp.value("exposure_mode")
        except Exception:
            cur = None
        i = mode_index(cur) if cur is not None else 0
        n = len(EXPOSURE_MODES)
        return self._choose_mode_index(((i or 0) + int(step)) % n)

    def _on_mode_click(self, event):
        idx = mode_dial_hit(int(getattr(event, "x", -1)), int(getattr(event, "y", -1)))
        if idx is None:
            self._status("控制窗：点在模式拨盘环带外（请点某个模式圆点）", sticky=1.5)
            return False
        return self._choose_mode_index(idx)

    def _on_mode_wheel(self, event):
        return self._cycle_mode(1 if getattr(event, "delta", 0) > 0 else -1)

    def _set_focus(self, value):
        fn = getattr(self.app, "_set_param_value", None)
        if not callable(fn):
            self._status("控制窗：当前源没有宿主参数台（不能改对焦方式）", sticky=1.5)
            return False
        changed = fn("focus", str(value))
        self.refresh()
        return bool(changed)

    def _on_auto_arrange(self):
        """v30.0：切换自动整理开关（app.toggle_auto_arrange）。"""
        fn = getattr(self.app, "toggle_auto_arrange", None)
        if not callable(fn):
            self._status("控制窗：当前 app 不支持自动整理开关", sticky=1.5)
            return False
        fn()
        self.refresh()
        return True

    def _act_remember_positions(self):
        """v32.0：记住当前可见面板的屏幕位置（app.remember_window_positions）；自动整理关时重启/重开恢复。"""
        fn = getattr(self.app, "remember_window_positions", None)
        if not callable(fn):
            self._status("控制窗：当前 app 不支持记住窗口位置", sticky=1.5)
            return False
        res = fn()
        self.refresh()
        return bool(res)

    def _act_toggle_all(self):
        """v30.0：有面板全收起；无面板全打开（app.close_all_panels/open_all_panels）。"""
        wl = getattr(self.app, "window_layout", None)
        any_open = bool(wl.open_ids()) if wl is not None else False
        fn = getattr(self.app, "close_all_panels" if any_open else "open_all_panels", None)
        if not callable(fn):
            self._status("控制窗：当前 app 不支持全部开/关", sticky=1.5)
            return False
        fn()
        self.refresh()
        return True

    def _on_ui_theme(self):
        """v26.0：切换宿主界面配色（app.cycle_ui_theme(1)）；只换宿主窗口配色，不改示意屏像素。"""
        fn = getattr(self.app, "cycle_ui_theme", None)
        if not callable(fn):
            self._status("控制窗：当前 app 不支持 UI 配色切换", sticky=1.5)
            return False
        fn(1)
        self.refresh()
        return True

    def _act_arrange(self):
        """v26.0：按主窗/屏幕整理已开窗口（宿主窗口）。"""
        fn = getattr(self.app, "arrange_windows", None)
        if not callable(fn):
            self._status("控制窗：当前 app 不支持整理窗口", sticky=1.5)
            return False
        fn()
        return True

    def _act_capture(self):
        fn = getattr(self.app, "capture", None)
        if callable(fn):
            fn(clean=False)
            return True
        return False

    def _act_reset(self):
        fn = getattr(self.app, "_reset_host_params", None)
        if not callable(fn):
            return False
        changed = fn()
        self.refresh()
        return bool(changed)

    def _act_toggle(self, key):
        fn = getattr(self.app, "toggle_panel", None)
        if not callable(fn):
            return False
        fn(key)
        self.refresh()
        return True

    # ---- 显示/隐藏/移动/销毁 -------------------------------------
    def show(self):
        if self.top is None:
            self._build()
        try:
            self.top.deiconify()
        except Exception:
            pass
        self.visible = True
        self.refresh()
        try:
            self.top.update_idletasks()
        except Exception:
            pass

    def hide(self):
        if self.top is not None:
            try:
                self.top.withdraw()
            except Exception:
                pass
        self.visible = False

    def destroy(self):
        if self.top is not None:
            try:
                self.top.destroy()
            except Exception:
                pass
        self.top = None; self.canvas = None; self.summary = None; self.focus_btns = {}
        self.hint_label = None; self.bound_label = None; self.ui_theme_btn = None
        self.auto_btn = None; self.all_btn = None; self.pos_btn = None
        self.visible = False

    def move(self, x, y):
        self._pos = (int(x), int(y))
        if self.top is not None:
            try:
                self.top.geometry("+%d+%d" % (int(x), int(y)))
            except Exception:
                pass

    def size_hint(self):
        """排布用占位尺寸：Tk req + 外框/标题栏余量（实测 CUA 外框 = req + 2 宽 / 32 高）。"""
        if self.top is not None:
            try:
                self.top.update_idletasks()
                w, h = int(self.top.winfo_reqwidth()), int(self.top.winfo_reqheight())
                if w > 1 and h > 1:
                    return (w + 2, h + 32)
            except Exception:
                pass
        return (442, 652)

    def _on_wm_close(self):
        fn = getattr(self.app, "close_panel", None)
        if callable(fn):
            fn(self.WINDOW_ID)
        else:
            self.hide()
