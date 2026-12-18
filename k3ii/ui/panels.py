# -*- coding: utf-8 -*-
"""v24.0 GFX 对标窗口显示：独立面板（宿主 Tk，不碰模拟器/固件）。

本模块只做两件事：
  * `float_caption()`：浮动镜像窗的 caption 纯函数（便于无 Tk 单测）；
  * `FloatMonitorPanel`：浮动屏幕/EVF 镜像窗（Tk Toplevel）：镜像主窗当前屏，1×/2× 整数最近邻放大，
    Pin 置顶（-topmost），抓一帧（调 app.capture）、关闭（隐藏，可由主窗按钮重开）；跟随主窗 capture 刷新。

诚实边界：镜像内容是主窗的**宿主 PIL 示意屏**（手册近似/占位），不是固件像素、不是额外取景画面；
2× 只是整数像素放大（无插值、不生成新细节）；窗口本身是宿主功能，不是相机界面。
"""

from .body_view import (BODY_FACE_CANVAS, BODY_FACE_LABELS, body_window_title, face_button_text, face_caption,
                        next_body_face, normalize_body_face)
from .window_layout import panel_base_size


def float_caption(caption, scale):
    """浮动镜像窗底部 caption：原屏 caption + 镜像/放大/非固件说明。"""
    base = str(caption or "（当前源无 caption）")
    s = int(scale)
    return "%s · 浮动镜像 %d×（宿主绘制近似放大，非固件像素/非真取景）" % (base, s)


class FloatMonitorPanel:
    """浮动屏幕 / EVF 镜像窗（Tk Toplevel）。延迟建窗；关闭=隐藏可重开；主窗 close 时 destroy。"""
    WINDOW_ID = "float"
    TITLE = "PENTAX K-3 II · 浮动屏幕（宿主镜像）"

    def __init__(self, app):
        self.app = app
        self.top = None
        self.canvas = None
        self.caption_label = None
        self.pin_btn = None
        self.scale_btn = None
        self.visible = False
        self._src_photo = None
        self._photo = None
        self._item = None
        self._last = None          # (path, caption, (w,h)) 最近一次成功抓帧
        self._last_error = None
        self._pos = None

    # ---- 小工具 --------------------------------------------------
    def _c(self, origin_hex):
        fn = getattr(self.app, "_c", None)
        return fn(origin_hex) if callable(fn) else origin_hex

    def _layout(self):
        return getattr(self.app, "window_layout", None)

    def _status(self, text, sticky=2.0):
        fn = getattr(self.app, "_set_status", None)
        if callable(fn):
            try:
                fn(text, sticky=sticky)
            except Exception:
                pass

    def _read_state(self):
        wl = self._layout()
        if wl is None:
            return (False, 1)
        return (wl.is_pinned(self.WINDOW_ID), wl.scale(self.WINDOW_ID))

    # ---- 建窗 ----------------------------------------------------
    def _build(self):
        import tkinter as tk
        bg = getattr(self.app, "_bg", self._c("#141414"))
        top = tk.Toplevel(self.app.root)
        top.title(self.TITLE)
        top.configure(bg=bg)
        top.protocol("WM_DELETE_WINDOW", self._on_wm_close)
        _kp = getattr(self.app, "_on_keypress", None)      # v25：面板焦点时也响应宿主快捷键
        if callable(_kp):
            top.bind("<KeyPress>", _kp, add="+")
        bar = tk.Frame(top, bg=bg)
        bar.pack(fill="x", padx=8, pady=(6, 2))
        self.pin_btn = tk.Button(bar, text="", command=self._on_pin)
        self.pin_btn.pack(side="left")
        self.scale_btn = tk.Button(bar, text="", command=self._on_scale)
        self.scale_btn.pack(side="left", padx=(6, 0))
        tk.Button(bar, text="抓一帧", command=self._on_capture_click).pack(side="left", padx=(6, 0))
        tk.Label(bar, text="独立窗 · 宿主镜像（非固件）", fg=self._c("#888888"), bg=bg,
                 font=("Microsoft YaHei UI", 8)).pack(side="left", padx=(8, 0))
        self.canvas = tk.Canvas(top, width=480, height=320, bg=self._c("#000000"), highlightthickness=0)
        self.canvas.pack(padx=8, pady=(2, 4))
        self.caption_label = tk.Label(top, text="（尚未抓帧）", anchor="w", justify="left",
                                      fg=self._c("#cfcfcf"), bg=bg, font=("Microsoft YaHei UI", 8),
                                      wraplength=460)
        self.caption_label.pack(fill="x", padx=8, pady=(0, 6))
        self.top = top
        self._sync_controls()

    def _sync_controls(self):
        if self.top is None:
            return
        pinned, scale = self._read_state()
        try:
            self.top.attributes("-topmost", bool(pinned))
        except Exception:
            pass
        try:
            self.pin_btn.config(text=("置顶 Pin：开（点此关）" if pinned else "置顶 Pin：关（点此开）"))
            self.scale_btn.config(text="缩放：%d×（点此切 %d×）" % (scale, 2 if scale == 1 else 1))
        except Exception:
            pass

    # ---- 显示/隐藏/移动/销毁 -------------------------------------
    def show(self):
        if self.top is None:
            self._build()
        try:
            self.top.deiconify()
        except Exception:
            pass
        self.visible = True
        self._sync_controls()
        if self._last is not None:
            self._render(self._last)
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
        self.top = None
        self.canvas = None
        self.caption_label = None
        self.pin_btn = None
        self.scale_btn = None
        self._src_photo = self._photo = self._item = None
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
        scale = self._read_state()[1]
        w, h = panel_base_size(self.WINDOW_ID, scale)
        return (w + 2, h + 32)

    # ---- 画面 ----------------------------------------------------
    def update_frame(self, path, caption, size):
        """主窗抓帧后调；即使窗未建/隐藏也缓存最近帧，重开立即显示。"""
        try:
            wh = (int(size[0]), int(size[1]))
        except Exception:
            wh = (480, 320)
        self._last = (str(path), str(caption or ""), wh)
        if self.top is not None:
            self._render(self._last)

    def _render(self, last):
        import tkinter as tk
        if self.top is None or self.canvas is None:
            return
        path, caption, (w, h) = last
        pinned, scale = self._read_state()
        try:
            src = tk.PhotoImage(file=path)
            img = src.zoom(scale, scale) if scale > 1 else src
        except Exception as exc:
            self._last_error = str(exc)
            try:
                self.canvas.delete("all")
                self.canvas.create_text(8, 8, anchor="nw", fill=self._c("#ff8080"),
                                        text="浮动镜像加载失败：%s" % exc)
            except Exception:
                pass
            return
        self._last_error = None
        self._src_photo = src
        self._photo = img
        try:
            self.canvas.config(width=max(1, w) * scale, height=max(1, h) * scale)
            self.canvas.delete("all")
            self._item = self.canvas.create_image(0, 0, anchor="nw", image=img)
            self.caption_label.config(text=float_caption(caption, scale),
                                      wraplength=max(300, 480 * scale - 16))
            self.top.update_idletasks()
        except Exception:
            pass

    # ---- 按钮/关闭回调 -------------------------------------------
    def _on_wm_close(self):
        fn = getattr(self.app, "close_panel", None)
        if callable(fn):
            fn(self.WINDOW_ID)
        else:
            self.hide()

    def _on_pin(self):
        wl = self._layout()
        if wl is None:
            return False
        new = wl.toggle_pin(self.WINDOW_ID)
        self._sync_controls()
        self._status("浮动屏幕：置顶 Pin %s（宿主窗口属性 -topmost；非固件）"
                     % ("开" if new else "关"), sticky=2.5)
        _notify = getattr(self.app, "_save_ui_prefs", None)
        if callable(_notify):
            try:
                _notify()
            except Exception:
                pass
        return new

    def _on_scale(self):
        wl = self._layout()
        if wl is None:
            return 1
        new = wl.cycle_scale(self.WINDOW_ID)
        self._sync_controls()
        if self._last is not None:
            self._render(self._last)
        arr = getattr(self.app, "arrange_panels", None)
        if callable(arr) and getattr(self.app, "auto_arrange", True):
            try:
                arr()
            except Exception:
                pass
        self._status("浮动屏幕：缩放 %d×（整数最近邻放大，非固件像素；仍为宿主镜像）" % new, sticky=2.5)
        _notify = getattr(self.app, "_save_ui_prefs", None)
        if callable(_notify):
            try:
                _notify()
            except Exception:
                pass
        return new

    def _on_capture_click(self):
        fn = getattr(self.app, "capture", None)
        if callable(fn):
            fn(clean=False)
        return True


# ===== v24.0 M86：机身窗（三面矢量机体 + 屏幕/肩屏宿主镜像）=====
def body_window_caption(theme):
    """机身窗底部 caption（纯函数）：明确三面/主题/宿主矢量/镜像边界。"""
    return ("三面机身（正/背/顶）· 主题 %s · 宿主矢量示意（非贴图/非固件）；"
            "屏与肩屏为主窗镜像（非固件像素）") % str(theme)


class BodyPanel:
    """独立机身窗（Tk Toplevel）：复用 body.py/body_canvas.py 三面矢量机体；
    背屏 LCD/EVF 与肩屏显示主窗当前抓帧/状态（宿主镜像）；主题 dark/studio；点击仅映射已证实的键。"""
    WINDOW_ID = "body"
    TITLE = "PENTAX K-3 II · 机身窗（宿主示意 · 三面）"
    MIRROR_TARGETS = (("back.lcd", "bodywin-lcd"), ("back.eyecup", "bodywin-evf"))
    CANVAS_SIZE = (640, 210)
    THEME_ORDER = ("dark", "studio")

    def __init__(self, app):
        self.app = app
        self.top = None
        self.canvas = None
        self.theme_btn = None
        self.caption_label = None
        self.visible = False
        self.theme = self._normalize_theme(getattr(app, "body_theme", "dark"))
        self._parts = []
        self._raw_photo = None
        self._mirror_photos = {}
        self._state = {}
        self._shot = None
        self._last_capture = None
        self._press_job = None
        self._pos = None
        self.face_btn = None
        self.hint_label = None
        try:
            self.face = normalize_body_face(getattr(app, "body_face", "all"))
        except Exception:
            self.face = "all"

    @classmethod
    def _normalize_theme(cls, theme):
        try:
            from .body import theme_names
            names = tuple(theme_names())
        except Exception:
            return theme if theme in cls.THEME_ORDER else "dark"
        order = [n for n in cls.THEME_ORDER if n in names] or list(names)
        return theme if theme in order else order[0]

    def _c(self, origin_hex):
        fn = getattr(self.app, "_c", None)
        return fn(origin_hex) if callable(fn) else origin_hex

    def _layout(self):
        return getattr(self.app, "window_layout", None)

    def _status(self, text, sticky=2.0):
        fn = getattr(self.app, "_set_status", None)
        if callable(fn):
            try:
                fn(text, sticky=sticky)
            except Exception:
                pass

    def _find(self, part_id):
        for part in self._parts:
            if part.get("id") == part_id:
                return part
        return None

    # ---- 建窗/主题 -----------------------------------------------
    def _build(self):
        import tkinter as tk
        from .body import theme_tokens
        bg = getattr(self.app, "_bg", self._c("#141414"))
        w, h = BODY_FACE_CANVAS[self.face]     # v29：全部=640×210；单面按 BODY_FACE_CANVAS
        top = tk.Toplevel(self.app.root)
        top.title(body_window_title(self.face))          # v33：标题随显示面（all 时 == self.TITLE）
        top.configure(bg=bg)
        top.protocol("WM_DELETE_WINDOW", self._on_wm_close)
        _kp = getattr(self.app, "_on_keypress", None)      # v25：面板焦点时也响应宿主快捷键
        if callable(_kp):
            top.bind("<KeyPress>", _kp, add="+")
        bar = tk.Frame(top, bg=bg)
        bar.pack(fill="x", padx=8, pady=(6, 2))
        self.theme_btn = tk.Button(bar, text="", command=self._on_theme)
        self.theme_btn.pack(side="left")
        self.face_btn = tk.Button(bar, text="", command=self._on_face)
        self.face_btn.pack(side="left", padx=(6, 0))
        tk.Button(bar, text="抓一帧", command=self._on_capture_click).pack(side="left", padx=(6, 0))
        self.hint_label = tk.Label(bar, text="点击映射仅 back.menu→MENU / back.af→AF / front.release→S1；其它部位不映射",
                                   fg=self._c("#888888"), bg=bg, font=("Microsoft YaHei UI", 8))
        self.hint_label.pack(side="left", padx=(8, 0))
        canvas_bg = theme_tokens(self.theme).get("canvas", "#111111")
        self.canvas = tk.Canvas(top, width=w, height=h, bg=canvas_bg, highlightthickness=0)
        self.canvas._ui_theme_skip = True     # body 主题画布（dark/studio）不随 UI 配色重着色
        self.canvas.pack(padx=8, pady=(2, 2))
        self.canvas.bind("<Button-1>", self._on_click)
        self.caption_label = tk.Label(top, text="", anchor="w", justify="left", fg=self._c("#cfcfcf"), bg=bg,
                                      font=("Microsoft YaHei UI", 8), wraplength=620)
        self.caption_label.pack(fill="x", padx=8, pady=(0, 6))
        self.top = top
        self._draw()

    def _draw(self):
        if self.top is None or self.canvas is None:
            return
        try:
            from .body import compose_parts, theme_tokens
            from .body_canvas import draw_body
            w, h = BODY_FACE_CANVAS[self.face]
            try:
                self.canvas.configure(width=w, height=h)   # 全部=640×210；单面用 BODY_FACE_CANVAS
            except Exception:
                pass
            if self.face == "all":
                self._parts = compose_parts((0, 0, w, h), theme=self.theme)
            else:
                from .body import body_parts, scale_parts
                pad = 6
                self._parts = scale_parts(body_parts(self.face, theme=self.theme),
                                          (pad, pad, w - 2 * pad, h - 2 * pad), keep_aspect=True)
            self.canvas.configure(bg=theme_tokens(self.theme).get("canvas", "#111111"))
            draw_body(self.canvas, self._parts, theme=self.theme)
        except Exception as exc:
            self._status("机身窗绘制失败：%s" % exc, sticky=2.0)
            return
        try:
            if self._last_capture is not None:
                self.update_frame(*self._last_capture)   # v29：单面/主题变更后用同一帧重建镜像
            else:
                self._draw_overlays()
            text = face_caption(self.theme, self.face)
            if self.caption_label is not None:
                self.caption_label.config(text=text)   # 单面 caption 保持 620 wrap → 自然 1 行，窗高不增长（三面板仍可排）
            if self.hint_label is not None:
                if self.face == "all":
                    self.hint_label.pack(side="left", padx=(8, 0))
                else:
                    self.hint_label.pack_forget()
            if self.theme_btn is not None:
                self.theme_btn.config(text="主题：%s（点此切换）" % self.theme)
            if self.face_btn is not None:
                self.face_btn.config(text=face_button_text(self.face))
        except Exception:
            pass

    def _draw_overlays(self):
        """镜像屏/EVF + 肩屏文本重画（位于 body 图元之上）。"""
        if self.canvas is None:
            return
        try:
            self.canvas.delete("bodywin-lcd"); self.canvas.delete("bodywin-evf")
        except Exception:
            pass
        for part_id, tag in self.MIRROR_TARGETS:
            part = self._find(part_id)
            img = self._mirror_photos.get(tag)
            if part is None or img is None:
                continue
            rx, ry, rw, rh = part["rect"]
            try:
                self.canvas.create_image(rx + rw / 2.0, ry + rh / 2.0, image=img, tags=(tag,))
                self.canvas.tag_raise(tag)
            except Exception:
                pass
        self._draw_shoulder()

    def _draw_shoulder(self):
        if self.canvas is None:
            return
        try:
            self.canvas.delete("bodywin-shoulder")
        except Exception:
            pass
        panel = self._find("top.lcd")
        if panel is None:
            return
        try:
            from .panel import shoulder_layout, shoulder_lines
            _rx, _ry, _rw, rh = panel["rect"]
            n = 3 if rh >= 42 else 2
            size = 8 if rh >= 42 else 6
            for text, x, y in shoulder_layout(panel["rect"],
                                              shoulder_lines(self._state, max_lines=n, shot=self._shot)):
                self.canvas.create_text(x, y, text=text, fill="#d8e8d8", font=("Consolas", size),
                                        anchor="center", tags=("bodywin-shoulder",))
            self.canvas.tag_raise("bodywin-shoulder")
        except Exception:
            pass

    # ---- 显示/隐藏/移动/销毁 -------------------------------------
    def show(self):
        if self.top is None:
            self._build()
        try:
            self.top.deiconify()
        except Exception:
            pass
        self.visible = True
        if self._last_capture is not None:
            self.update_frame(*self._last_capture)
        self._draw_overlays()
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
        if self._press_job is not None:
            try:
                self.top.after_cancel(self._press_job)
            except Exception:
                pass
            self._press_job = None
        if self.top is not None:
            try:
                self.top.destroy()
            except Exception:
                pass
        self.top = None; self.canvas = None; self.theme_btn = None; self.caption_label = None; self.face_btn = None
        self.hint_label = None
        self._parts = []; self._raw_photo = None; self._mirror_photos = {}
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
        return (642, 242)

    # ---- 数据更新 -------------------------------------------------
    def update_frame(self, path, caption, size):
        self._last_capture = (str(path), str(caption or ""), (int(size[0]), int(size[1])))
        if self.top is None or self.canvas is None:
            return
        try:
            import tkinter as tk
            from .layout import subsample_factor
            raw = tk.PhotoImage(file=path)
        except Exception as exc:
            self._status("机身窗镜像加载失败：%s" % exc, sticky=2.0)
            return
        self._raw_photo = raw
        mirrors = {}
        for part_id, tag in self.MIRROR_TARGETS:
            part = self._find(part_id)
            if part is None:
                continue
            _rx, _ry, rw, rh = part["rect"]
            k = subsample_factor(max(1, raw.width()), max(1, raw.height()), max(1, int(rw)), max(1, int(rh)))
            try:
                mirrors[tag] = raw.subsample(k) if k > 1 else raw
            except Exception:
                continue
        self._mirror_photos = mirrors
        self._draw_overlays()

    def update_state(self, state, shot=None):
        self._state = dict(state or {})
        self._shot = shot
        if self.top is not None and self.canvas is not None:
            self._draw_shoulder()

    # ---- 交互 ----------------------------------------------------
    def _on_wm_close(self):
        fn = getattr(self.app, "close_panel", None)
        if callable(fn):
            fn(self.WINDOW_ID)
        else:
            self.hide()

    def _on_theme(self):
        try:
            from .body import theme_names
            names = tuple(theme_names())
            order = [n for n in self.THEME_ORDER if n in names] or list(names)
        except Exception:
            return self.theme
        i = order.index(self.theme) if self.theme in order else -1
        self.theme = order[(i + 1) % len(order)]
        try:
            self.app.body_theme = self.theme       # v28：保持 app.body_theme 与机身窗主题一致（偏好快照用）
        except Exception:
            pass
        self._draw()
        self._status("机身窗：主题 → %s（三面矢量示意；非固件/非贴图）" % self.theme, sticky=2.5)
        _notify = getattr(self.app, "_save_ui_prefs", None)
        if callable(_notify):
            try:
                _notify()
            except Exception:
                pass
        return self.theme

    def set_face(self, face, announce=True, save=True):
        """v29：切换机身窗显示面（all/front/back/top），改画布尺寸/重画/重排/保存偏好。"""
        self.face = normalize_body_face(face)
        if self.top is not None:
            try:
                self.top.title(body_window_title(self.face))     # v33：窗口标题随面
            except Exception:
                pass
        try:
            self.app.body_face = self.face
        except Exception:
            pass
        if self.top is not None and self.canvas is not None:
            w, h = BODY_FACE_CANVAS[self.face]
            try:
                self.canvas.configure(width=w, height=h)
            except Exception:
                pass
            self._draw()
            try:
                self.top.update_idletasks()
            except Exception:
                pass
            arr = getattr(self.app, "arrange_panels", None)
            if callable(arr) and getattr(self.app, "auto_arrange", True) and getattr(self, "visible", False):
                try:
                    arr()
                except Exception:
                    pass
        if announce:
            self._status("机身窗：显示面 → %s（宿主三面矢量；非六面/非贴图）" % BODY_FACE_LABELS[self.face], sticky=2.0)
        if save:
            _notify = getattr(self.app, "_save_ui_prefs", None)
            if callable(_notify):
                try:
                    _notify()
                except Exception:
                    pass
        return self.face

    def cycle_face(self, step=1):
        return self.set_face(next_body_face(self.face, step))

    def _on_face(self):
        return self.cycle_face(1)

    def _on_capture_click(self):
        fn = getattr(self.app, "capture", None)
        if callable(fn):
            fn(clean=False)
        return True

    def _on_click(self, event):
        if not self._parts:
            return None
        try:
            from .body import hit_parts
            from .keymap import describe, key_for_body_part
        except Exception:
            return None
        part = hit_parts(self._parts, int(getattr(event, "x", -1)), int(getattr(event, "y", -1)))
        if not part:
            self._status("机身窗：空白处（三面矢量示意；不是固件 UI）", sticky=1.5)
            return None
        self._flash_pressed(part)
        key = key_for_body_part(part)
        if key is None:
            self._status("机身窗：%s（%s）" % (part, describe(part)), sticky=1.5)
            return None
        if part in ("front.release", "top.shutter"):
            try:
                self.app._pending_shutter = True
            except Exception:
                pass
        self._status("机身窗：%s → 固件按键 %s（界面示意）" % (part, key), sticky=1.5)
        press = getattr(self.app, "_press_key", None)
        if callable(press):
            press(key)
        return key

    def _flash_pressed(self, part_id):
        if self.top is None or self.canvas is None:
            return False
        try:
            from .body import pressed_parts
            from .body_canvas import draw_body
            draw_body(self.canvas, pressed_parts(self._parts, part_id), theme=self.theme)
            self._raise_overlays()
        except Exception:
            return False
        if self._press_job is not None:
            try:
                self.top.after_cancel(self._press_job)
            except Exception:
                pass
        try:
            self._press_job = self.top.after(130, self._restore_pressed)
        except Exception:
            self._press_job = None
        return True

    def _restore_pressed(self):
        self._press_job = None
        if self.top is None or self.canvas is None:
            return
        try:
            from .body_canvas import draw_body
            draw_body(self.canvas, self._parts, theme=self.theme)
            self._raise_overlays()
        except Exception:
            pass

    def _raise_overlays(self):
        if self.canvas is None:
            return
        for tag in ("bodywin-lcd", "bodywin-evf", "bodywin-shoulder"):
            try:
                self.canvas.tag_raise(tag)
            except Exception:
                pass
