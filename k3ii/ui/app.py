# -*- coding: utf-8 -*-
"""TkApp：一个窗口 = 机身外壳（可选）+ 屏幕画布 + 按键画布 + 状态栏（A5 / C1-2）。

线程约定（和 session.py 一致）：
  * Tk 主循环只在主线程；
  * 任何要碰模拟器的动作（按键、抓帧、读状态）都走 `_submit` → 后台线程 → `root.after(0, ...)` 回主线程；
  * 同一时刻只允许一个后台任务，避免命令在队列里堆积。

按键画布用 layout.grid_rects 排布、hit_test 命中测试；屏幕画布用 layout.subsample_factor 做整数抽样。
"""

import math
import queue
import threading
import time
import tkinter as tk

from .input import DIRECT_KEY_MODES
from .body_view import BODY_FACE_LABELS, next_body_face, normalize_body_face
from .keybindings import KeyBindings
from .keylabels import KEY_LABELS, KEY_ORDER, MATRIX_LABELS
from .layout import fit_inside, format_status, grid_rects, hit_test, subsample_factor
from .screen import KIND_IMAGE
from .ui_prefs import load_prefs, prefs_to_layout_kwargs, save_prefs
from .ui_theme import (DEFAULT_UI_THEME, UI_THEMES, apply_ui_theme_tree, next_ui_theme,
                       normalize_ui_theme, palette_for, theme_color_map, ui_theme_label)
from .window_layout import WindowLayout, WINDOW_LABELS, WINDOW_ORDER, arrange_positions
from .viewport import (VIEW_COMPACT, VIEW_FULL, UI_SCALE_DEFAULT, MAIN_CHROME, VIEW_MARGIN,
                       clamp_point, fit_main_size, get_dpi_ratio, normalize_work_area,
                       plan_responsive, resolve_ui_scale, work_area_for_root, expand_client_anchor)
from .panel_layout import legacy_positions_valid, plan_panel_positions

# 机壳层（C1-2）：纯几何在 body.py，Tk 适配在 body_canvas.py。
# 这两层都不认识模拟器，窗口只是把它们的图元画出来、把点击翻译成 part id。
BODY_THEMES = ("dark", "studio")

# KEY_ORDER（6 个直读键）现在定义在 keylabels.py；此处 import 进来保持 `app.KEY_ORDER` 可用（旧脚本用）。
# --fwmenu/--camera 模式由 run_ui 传 key_order=FWMENU_KEY_ORDER（6 直读 + 5 矩阵导航键）。
DEFAULT_TITLE = "PENTAX K-3 II 固件模拟器 · 虚拟界面"


class TkApp:
    """最小可用虚拟界面：屏幕区 + 按键区 + 状态栏。"""

    def __init__(self, session, bridge, screen, title=DEFAULT_TITLE,
                 screen_box=(640, 200), key_box=(640, 96), poll_ms=400,
                 background="#141414", auto_capture=True,
                 body_box=None, body_theme="dark", auto_refresh_ms=0,
                 key_order=None, ui_theme=DEFAULT_UI_THEME, ui_prefs_path=None, body_face="all",
                 auto_arrange=None, main_size=None, ui_scale=UI_SCALE_DEFAULT, sim_workarea=None):
        # v32：auto_arrange None=用 prefs/默认 True；显式 bool（CLI）优先。
        # v35 C2：responsive 仅在显式 main_size（realscreen）/sim_workarea/非auto ui_scale 时启用；
        # 其它旧模式保持原行为。ui_scale 是 C2 新增；sim_workarea=(l,t,w,h)/(w,h) 仅模拟，不改真实屏幕。
        # v34.1：主线窗口可选的固定初始尺寸。realscreen 的 status/caption/help 文案随页面变化会让 Tk
        # 顶层窗口按 reqwidth 反复缩放（宽度 792↔1001/1036 抖动，按键位置跟着移动）；显式 geometry
        # 锁住宽高后，文案变化只换文字，不再改变窗口尺寸/键位。/其它模式 main_size=None 行为不变。
        self._main_size = None
        if main_size is not None:
            try:
                self._main_size = (int(main_size[0]), int(main_size[1]))
            except Exception:
                self._main_size = None
        self._ui_scale_spec = UI_SCALE_DEFAULT if ui_scale is None else str(ui_scale)
        self._sim_workarea = None
        if sim_workarea is not None:
            try:
                self._sim_workarea = normalize_work_area(sim_workarea)
            except ValueError:
                raise
        self._responsive = bool(self._main_size or self._sim_workarea is not None or
                                self._ui_scale_spec.strip().lower() not in ("", "auto"))
        self._compact_mode = False
        self._parent = None
        self._scroll_canvas = None
        self._scroll_v = None
        self._scroll_h = None
        self._content = None
        self._content_window = None
        self._main_pos = None
        self._viewport_plan = None
        # v28.0：可选宿主窗口偏好 JSON（启动读、变化/关闭写；只存宿主 UI 状态，不碰固件/镜像/检查点）
        self.ui_prefs_path = str(ui_prefs_path) if ui_prefs_path not in (None, "") else None
        self.ui_prefs_warnings = []
        self._restoring_prefs = False
        _prefs_loaded = None
        self._window_positions = {}
        if self.ui_prefs_path:
            _pf, _pw, _ok = load_prefs(self.ui_prefs_path)
            self.ui_prefs_warnings = list(_pw)
            if _ok:
                _prefs_loaded = _pf
                ui_theme = _pf["ui_theme"]
                body_theme = _pf["body_theme"]
                body_face = _pf.get("body_face", "all")
                if auto_arrange is None:
                    auto_arrange = _pf.get("auto_arrange", True)
                self._window_positions = dict(_pf.get("positions", {}) or {})
        self.session = session
        self.bridge = bridge
        self.screen = screen
        self.key_order = tuple(KEY_ORDER if key_order is None else key_order)
        self.screen_box = (int(screen_box[0]), int(screen_box[1]))
        self.key_box = (int(key_box[0]), int(key_box[1]))
        self.poll_ms = int(poll_ms)
        self._closed = False
        self._photo = None
        self._jobs = queue.Queue()
        self._results = queue.Queue()
        self._want_state = True
        self._key_rects = []
        self._status_text = "启动中…"
        # 状态轮询每 poll_ms 覆盖一次状态栏；用户动作的反馈要能看见，所以在动作后
        # 短暂「粘住」这些文字（_sticky_until），过了期限再让状态轮询接管。
        self._sticky_until = 0.0
        # 自动刷新：只对「廉价源」可用（固件字库渲染 0.2 s 量级；bring-up 一帧要几秒，不能自动重复）
        self._auto_ms = int(auto_refresh_ms or 0)
        self._auto_busy = False
        self._press_job = None          # 机身按压动画的 after 句柄
        self._dial_ticks = 0            # 顶部模式拨盘的刻度偏移（纯装饰，见 _draw_dial）
        self._shot_count = 0            # 快门次数（界面计数，不是相机存储的张数）
        self._shot_until = 0.0          # 肩屏上「S n」显示的截止时间（过了就恢复 K 行）
        self._pending_shutter = False   # 这次按键是不是由机身快门按钮触发
        self._last_state = {}           # 最近一次状态轮询的快照（快门联动要用）
        self.body_box = None if body_box is None else (int(body_box[0]), int(body_box[1]))
        self.body_theme = body_theme
        try:
            self.body_face = normalize_body_face(body_face)     # v29：机身窗显示面 all/front/back/top
        except Exception:
            self.body_face = "all"
        self.auto_arrange = bool(True if auto_arrange is None else auto_arrange)  # v30/v32：None→True；显式 bool 优先 prefs
        self._body_parts = []
        self.body_canvas = None
        # v26.0/v33.0：宿主 UI 配色主题（origin/daylight/nordic/midnight/forest）；默认 origin 保持既有外观
        self.ui_theme = normalize_ui_theme(ui_theme)
        self.ui_palette = palette_for(self.ui_theme)
        self._ui_theme_map = theme_color_map(DEFAULT_UI_THEME, self.ui_theme)
        background = self._c(background)
        self._bg = background
        self.help_frame = None
        self.help_title = None
        self.help_label = None
        self.param_frame = None
        self._param_labels = {}
        self.dial_frame = None
        self._dial_canvases = {}
        self._dial_value_labels = {}
        self._dial_target_labels = {}
        self._dial_drag = {}
        self.param_notebook = None
        # v24.0：独立窗口面板（浮动屏幕/机身窗/控制窗）的纯状态 + Tk 面板实例 + 最近抓帧缓存
        # v28.0：有偏好文件时用其中 open/Pin/scale 构造；面板在初始主题应用后恢复显示。
        if _prefs_loaded is not None:
            self.window_layout = WindowLayout(**prefs_to_layout_kwargs(_prefs_loaded))
        else:
            self.window_layout = WindowLayout()
        self._panels = {}
        self._panel_buttons = {}
        self._last_capture = None
        self._arrange_job = None
        self.keybindings = KeyBindings()          # v25.0 宿主快捷键表（F5–F8 / [ ] , . / Ctrl+R）

        self.root = tk.Tk()
        self.root.title(title)
        self.root.configure(bg=background)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.bind("<Configure>", self._on_root_configure, add="+")   # v24：主窗移动/定型时跟随重排面板
        if callable(getattr(self.screen, "host_param_rows", None)):
            self.root.bind("<KeyPress>", self._on_keypress, add="+")       # v25：仅 realscreen 宿主快捷键
        self._init_responsive_layout(background)   # v35 C2：work-area fit / compact 滚动宿主 / ui-scale（仅响应式模式）
        self._build(background)
        apply_ui_theme_tree(self.root, DEFAULT_UI_THEME, self.ui_theme)   # v26：初始主题（origin=恒等色 + ttk 样式）
        if self._main_size:
            if self._main_pos is not None:
                self.root.geometry("%dx%d+%d+%d" % (self._main_size[0], self._main_size[1],
                                                   self._main_pos[0], self._main_pos[1]))
            else:
                self.root.geometry("%dx%d" % self._main_size)   # v34.1：锁住初始宽高，避免文案变更驱动窗口抖动
        if self._compact_mode:
            _vmsg = ["紧凑布局：窗口适应工作区，内容可滚动"]
            if self._sim_workarea is not None:
                _vmsg.append("模拟工作区 %d×%d" % (self._sim_workarea[2], self._sim_workarea[3]))
            if abs(float(getattr(self, "_ui_scale_effective", 1.0)) - 1.0) > 1e-6:
                _vmsg.append("UI 缩放 %.2fx" % float(self._ui_scale_effective))
            self._set_status("；".join(_vmsg), sticky=4.0)
        if _prefs_loaded is not None and self.window_layout.open_ids():
            self._restoring_prefs = True
            for _key in self.window_layout.open_ids():
                try:
                    self.open_panel(_key, arrange=False)
                except Exception:
                    pass
            self._restoring_prefs = False
            if getattr(self, "auto_arrange", True):
                try:
                    self.root.after(350, self._delayed_arrange)
                except Exception:
                    pass
        self._worker = threading.Thread(target=self._worker_loop, daemon=True,
                                        name="k3ii-ui-worker")
        self._worker.start()
        self.root.after(30, self._drain)
        self._tick()
        if auto_capture:
            self.capture()
        if self._auto_ms:
            self.root.after(self._auto_ms, self._auto_step)
        if self.ui_prefs_warnings:
            self._set_status("宿主窗口偏好有警告（已回退/忽略部分字段）：%s" % self.ui_prefs_warnings[0], sticky=3.0)

    # ---- v35 C2：响应式主窗（工作区 fit / compact 滚动宿主 / ui-scale） -------------
    def _init_responsive_layout(self, background):
        """仅响应式模式（realscreen main_size / sim_workarea / 非 auto ui_scale）启用；旧模式不建滚动宿主。
        full：按设计 1034×1293 且左上贴工作区留白；compact：fit 到工作区并把全部内容放进可滚动宿主。
        注意 fit_main 是客户区；主窗外框按 MAIN_CHROME 估算并定位到工作区留白内。
        """
        self._parent = self.root
        if not getattr(self, "_responsive", False):
            return
        if self._sim_workarea is not None:
            try:
                self.root.work_area_override = tuple(self._sim_workarea)
                self.root.title("%s · 模拟工作区 %d×%d" % (self.root.title(),
                                                           self._sim_workarea[2], self._sim_workarea[3]))
            except Exception:
                pass
        try:
            work = work_area_for_root(self.root)
        except Exception:
            work = tuple(self._sim_workarea) if self._sim_workarea is not None else None
        if work is None:
            return
        dpi = get_dpi_ratio(self.root)
        plan = plan_responsive(work, main_size=(self._main_size or (1034, 1293)),
                               ui_scale=self._ui_scale_spec, dpi_ratio=dpi)
        self._viewport_plan = plan
        self._viewport_class = plan["viewport_class"]
        self._ui_scale_effective = plan["effective_scale"]
        self._main_size = tuple(plan["fit_main"])
        self._main_pos = tuple(plan["position"])
        self._compact_mode = bool(plan["compact"])
        if plan["apply_tk_scaling"]:
            try:
                # Tk scaling 单位=像素/点（96 DPI 默认 96/72）；显式 --ui-scale 或 auto DPI>1 时按比例设字体。
                self._tk_scaling_before = float(self.root.tk.call("tk", "scaling"))
                self.root.tk.call("tk", "scaling", (96.0 / 72.0) * float(plan["effective_scale"]))
            except Exception:
                pass
        if not self._compact_mode:
            return
        bg = background
        self._scroll_canvas = tk.Canvas(self.root, bg=bg, highlightthickness=0, bd=0)
        self._scroll_v = tk.Scrollbar(self.root, orient="vertical", command=self._scroll_canvas.yview)
        self._scroll_h = tk.Scrollbar(self.root, orient="horizontal", command=self._scroll_canvas.xview)
        self._scroll_canvas.configure(yscrollcommand=self._scroll_v.set, xscrollcommand=self._scroll_h.set)
        self._scroll_v.pack(side="right", fill="y")
        self._scroll_h.pack(side="bottom", fill="x")
        self._scroll_canvas.pack(side="left", fill="both", expand=True)
        self._content = tk.Frame(self._scroll_canvas, bg=bg)
        self._content_window = self._scroll_canvas.create_window((0, 0), window=self._content, anchor="nw")
        self._parent = self._content
        self._content.bind("<Configure>", self._on_content_configure)
        self._scroll_canvas.bind("<Configure>", self._on_scroll_canvas_configure)
        self.root.bind("<MouseWheel>", self._on_scroll_mousewheel, add="+")

    def _on_content_configure(self, event=None):
        if self._scroll_canvas is None:
            return
        try:
            self._scroll_canvas.configure(scrollregion=self._scroll_canvas.bbox("all"))
        except Exception:
            pass

    def _on_scroll_canvas_configure(self, event):
        if self._content is None or self._scroll_canvas is None:
            return
        try:
            need_w = max(int(event.width), int(self._content.winfo_reqwidth()))
            self._scroll_canvas.itemconfigure(self._content_window, width=need_w)
            self._scroll_canvas.configure(scrollregion=self._scroll_canvas.bbox("all"))
        except Exception:
            pass

    def _on_scroll_mousewheel(self, event):
        if not self._compact_mode or self._scroll_canvas is None:
            return
        try:
            widget = getattr(event, "widget", None)
            if widget is not None:
                # 拨轮/参数值自带滚轮改值语义（控件绑定返回 "break" 已阻断 root；这里再防重复/非标准派发）。
                specials = tuple(self._dial_canvases.values()) + tuple(self._dial_value_labels.values()) + tuple(self._param_labels.values())
                if any(widget is w for w in specials):
                    return
            delta = int(getattr(event, "delta", 0) or 0)
            if delta:
                steps = int(-delta / 120.0)
                if steps == 0:
                    steps = -1 if delta > 0 else 1   # 高精度滚轮 |delta|<120 也滚 1 格
                self._scroll_canvas.yview_scroll(steps, "units")
        except Exception:
            pass

    def _c(self, origin_hex):
        """v26.0：按当前宿主 UI 主题，把 origin 色字面量换成对应主题色；未知色/非 hex 或未初始化（测试 fake）原样返回。"""
        mapping = getattr(self, "_ui_theme_map", None) or {}
        return mapping.get(str(origin_hex).lower(), origin_hex)

    # ---- 构建 ----------------------------------------------------
    def _build(self, bg):
        bar = tk.Frame(self._parent, bg=bg)
        bar.pack(fill="x", padx=8, pady=(8, 0))
        tk.Button(bar, text="抓一帧", command=self.capture).pack(side="left")
        tk.Button(bar, text="恢复", command=self.recover).pack(side="left", padx=(6, 0))
        tk.Button(bar, text="自动", command=self.toggle_auto).pack(side="left", padx=(6, 0))
        if self.body_box:
            tk.Button(bar, text="主题", command=self.cycle_theme).pack(side="left", padx=(6, 0))
        # v24.0：realscreen（有宿主参数台的源）→ 独立面板开关按钮；其它模式保持 v22 工具栏不变。
        self._panel_buttons = {}
        if callable(getattr(self.screen, "host_param_rows", None)):
            for key in ("float", "body", "controls"):
                btn = tk.Button(bar, text=WINDOW_LABELS[key],
                                command=lambda k=key: self.toggle_panel(k))
                btn.pack(side="left", padx=(6, 0))
                self._panel_buttons[key] = btn
            tk.Button(bar, text="整理窗口", command=self.arrange_windows).pack(side="left", padx=(6, 0))
        self.status = tk.Label(bar, text=self._status_text, anchor="w", fg="#cccccc", bg=bg)
        self.status.pack(side="left", fill="x", expand=True, padx=(8, 0))

        if self.body_box:
            self._build_body(bg)

        self.screen_canvas = tk.Canvas(self._parent, width=self.screen_box[0],
                                       height=self.screen_box[1], bg="#000000",
                                       highlightthickness=1, highlightbackground="#333333")
        self.screen_canvas.pack(padx=8, pady=(8, 0))
        self._draw_screen_hint("固件尚未抓帧：点「抓一帧」")
        # 常驻标注：这一屏是谁画的、谁触发的（诚实边界写在界面上，而不是只写在文档里）。
        caption = getattr(self.screen, "caption", "") or ""
        if caption:
            self.caption_label = tk.Label(self._parent, text=caption, anchor="w",
                                          fg="#8a8a8a", bg=bg,
                                          font=("Microsoft YaHei UI", 8))
            self.caption_label.pack(fill="x", padx=10, pady=(2, 0))

        self.key_canvas = tk.Canvas(self._parent, width=self.key_box[0],
                                    height=self.key_box[1], bg=bg,
                                    highlightthickness=0)
        self.key_canvas.pack(padx=8, pady=8)
        self.key_canvas.bind("<Button-1>", self._on_key_click)
        self._draw_keys()
        self._build_help(bg)
        self._build_dials(bg)
        self._build_params(bg)

    # ---- 机壳层（C1-2）--------------------------------------------
    def _build_body(self, bg):
        "机身画布：三面并排的纯矢量机壳，点击只报 part id，不驱动模拟器。"
        w, h = self.body_box
        self.body_canvas = tk.Canvas(self._parent, width=w, height=h, bg=bg,
                                     highlightthickness=0)
        self.body_canvas._ui_theme_skip = True      # 机身画布用 body 主题色，不随 UI 配色重着色
        self.body_canvas.pack(padx=8, pady=(8, 0))
        self.body_canvas.bind("<Button-1>", self._on_body_click)
        self.set_theme(self.body_theme)
        self._draw_dial()

    def set_theme(self, name, redraw=True):
        "换主题：重算图元再重画（机壳是装饰层，切换不碰模拟器）。返回生效的主题名。"
        from .body import compose_parts, theme_names, theme_tokens
        from .body_canvas import draw_body

        if name not in theme_names():
            raise ValueError("未知主题 %r，可选 %s" % (name, theme_names()))
        self.body_theme = name
        if self.body_canvas is None:
            return name
        box = (0, 0, self.body_box[0], self.body_box[1])
        self._body_parts = compose_parts(box, theme=name)
        if redraw:
            self.body_canvas.configure(bg=theme_tokens(name).get("canvas", "#111111"))
            draw_body(self.body_canvas, self._body_parts, theme=name)
            self._draw_dial()
        return name

    def _draw_shoulder(self, state, shot=None):
        """肩屏：顶面 LCD 里用**宿主绘制的文本**显示真实状态（不是固件像素，见 panel.LABEL）。"""
        if self.body_canvas is None or not self._body_parts:
            return False
        panel = None
        for part in self._body_parts:
            if part["id"] == "top.lcd":
                panel = part
                break
        if panel is None:
            return False
        from .panel import shoulder_layout, shoulder_lines

        _rx, _ry, _rw, rh = panel["rect"]
        n = 3 if rh >= 42 else 2           # 肩屏矮就少放一行，别把字挤成一团
        size = 8 if rh >= 42 else 6
        self.body_canvas.delete("k3ii-shoulder")
        for text, x, y in shoulder_layout(panel["rect"],
                                          shoulder_lines(state, max_lines=n, shot=shot)):
            self.body_canvas.create_text(x, y, text=text, fill="#d8e8d8",
                                         font=("Consolas", size), anchor="center",
                                         tags=("k3ii-shoulder",))
        return True

    # 机壳上「要显示屏幕图」的两个位置（C2-2：背屏 + 取景器窗口）
    MIRROR_TARGETS = (("back.lcd", "k3ii-screen"), ("back.eyecup", "k3ii-evf"))

    def _find_part(self, part_id):
        for part in self._body_parts:
            if part["id"] == part_id:
                return part
        return None

    def _mirror_into_body(self, photo):
        """把屏幕图摆到机壳上：背屏（`back.lcd`）+ 取景器窗口（`back.eyecup`）。

        缩放一律用 Tk 整数 `subsample`，绝不插值（插值会伪造不是固件画出来的像素）。
        机壳层是装饰层：这里只做「把已经画好的屏幕图摆上去」，不改图、不参与模拟。
        返回实际放上去的位置个数。
        """
        if self.body_canvas is None or not self._body_parts:
            return 0
        placed = 0
        self._body_photos = getattr(self, "_body_photos", {})
        for part_id, tag in self.MIRROR_TARGETS:
            part = self._find_part(part_id)
            if part is None:
                continue
            rx, ry, rw, rh = part["rect"]
            k = subsample_factor(int(photo.width()), int(photo.height()),
                                 int(rw), int(rh))
            img = photo.subsample(k) if k > 1 else photo
            self._body_photos[tag] = img      # 保持引用，否则 Tk 会回收
            self.body_canvas.delete(tag)
            self.body_canvas.create_image(rx + rw / 2.0, ry + rh / 2.0,
                                          image=img, tags=(tag,))
            placed += 1
        return placed

    # ---- 拨盘刻度（C2-2，纯装饰）----------------------------------
    def _face_transform(self, face="top"):
        """求出「面归一化坐标 -> 画布像素」的变换 (ox, oy, s)。

        机壳图元在 body.py 里是**面归一化**（0..1）坐标，画布上是 scale_parts 之后的像素。
        这里拿同一 id 的原始图元与缩放后图元反解出等比缩放 s 与原点，拨盘刻度就能摆正。
        找不到可用参照时返回 None（宁可不画，也不乱画）。
        """
        from .body import body_parts

        try:
            raw = {p["id"]: p for p in body_parts(face, theme=self.body_theme)}
        except Exception:
            return None
        for part in self._body_parts:
            if part.get("face") != face or "rect" not in part:
                continue
            src = raw.get(part["id"])
            if not src or "rect" not in src:
                continue
            rw = float(src["rect"][2])
            if rw <= 0:
                continue
            s = float(part["rect"][2]) / rw
            if s <= 0:
                continue
            return (part["rect"][0] - src["rect"][0] * s,
                    part["rect"][1] - src["rect"][1] * s, s)
        return None

    def _draw_dial(self):
        """在顶部模式拨盘上画刻度；`_dial_ticks` 变一次就转 15°。

        **纯装饰**：刻度位置与旋转都来自 `body.dial_marks/rotate_marks`（纯几何、已单测），
        不表示任何相机状态（真机拨盘位置本项目读不到）。
        """
        from .body import dial_marks, part_center, rotate_marks, theme_tokens

        if self.body_canvas is None or not self._body_parts:
            return 0
        tr = self._face_transform("top")
        if tr is None:
            return 0
        ox, oy, s = tr
        try:
            from .body import body_parts

            raw = {p["id"]: p for p in body_parts("top", theme=self.body_theme)}
            dial = raw["top.mode_dial"]
            marks = dial_marks("top.mode_dial", 8)
            if self._dial_ticks:
                marks = rotate_marks(dial, marks, self._dial_ticks)
        except Exception:
            return 0
        colour = theme_tokens(self.body_theme).get("accent_stroke", "#c8c8c8")
        cx, cy = part_center(dial)
        cx, cy = ox + cx * s, oy + cy * s
        self.body_canvas.delete("k3ii-dial")
        for mx, my in marks:
            px, py = ox + mx * s, oy + my * s
            ix, iy = cx + (px - cx) * 0.6, cy + (py - cy) * 0.6
            self.body_canvas.create_line(px, py, ix, iy, fill=colour, width=2,
                                        tags=("k3ii-dial",))
        return len(marks)

    def _flash_pressed(self, part_id):
        """机身按钮的按下反馈：几何下沉 1.5 px + 描边加粗，130 ms 后自动恢复。

        纯视觉、纯几何（`body.pressed_parts` 返回新列表，不改 self._body_parts）；
        屏幕图与肩屏用的是各自 tag，`draw_body` 只清自己的 tag，所以它们不会被抹掉。
        """
        from .body import pressed_parts
        from .body_canvas import draw_body

        if self.body_canvas is None or not self._body_parts:
            return False
        try:
            draw_body(self.body_canvas, pressed_parts(self._body_parts, part_id),
                      theme=self.body_theme)
        except Exception:
            return False
        if self._press_job is not None:
            try:
                self.root.after_cancel(self._press_job)
            except Exception:
                pass
        self._press_job = self.root.after(130, self._restore_pressed)
        return True

    def _restore_pressed(self):
        "按下反馈结束：把机身按原几何重画。"
        self._press_job = None
        if self._closed or self.body_canvas is None:
            return
        from .body_canvas import draw_body

        try:
            draw_body(self.body_canvas, self._body_parts, theme=self.body_theme)
        except Exception:
            pass
        self._draw_dial()

    def cycle_theme(self):
        "工具栏「主题」按钮：在 BODY_THEMES 里轮换。"
        from .body import theme_names

        order = [n for n in BODY_THEMES if n in theme_names()]
        if not order:
            return self.body_theme
        i = order.index(self.body_theme) if self.body_theme in order else -1
        name = order[(i + 1) % len(order)]
        self.set_theme(name)
        self._set_status("机身主题：%s" % name)
        return name

    def _on_body_click(self, event):
        """点机身：命中的按钮若已映射，就等价于点界面上的固件按键（见 keymap.py 的诚实边界）。"""
        from .body import hit_parts
        from .keymap import describe, key_for_body_part

        part = hit_parts(self._body_parts, event.x, event.y)
        if not part:
            self._set_status("机身点击：空白处（机壳层是界面示意，不是硬件事实）")
            return
        self._flash_pressed(part)          # 先给按下反馈，再说它映射到哪个键
        key = key_for_body_part(part)
        if key is None:
            self._set_status("机身点击：%s（%s）" % (part, describe(part)), sticky=1.5)
            return
        if part in ("front.release", "top.shutter"):
            # 这根键同时是「快门」：真正按下后要走三处联动（见 _fire_shutter）。
            # m46：只对已映射的快门键置位（旧代码 top.shutter 未映射也会留下 pending，连累下一次按键）。
            self._pending_shutter = True
        self._set_status("机身点击：%s → 固件按键 %s"
                         % (part, describe(part).split("-> ")[-1]), sticky=1.5)
        self._press_key(key)

    def _draw_screen_hint(self, text):
        c = self.screen_canvas
        c.delete("all")
        c.create_text(10, 10, anchor="nw", text=text, fill=self._c("#888888"))

    def _draw_keys(self):
        c = self.key_canvas
        c.delete("all")
        area = (0, 0, self.key_box[0], self.key_box[1])
        order = self.key_order
        # 列数 = 直读键个数（6）；--fwmenu 11 键排两行（6+5）；--realscreen v34 13 键排两行（7+6）。
        cols = 7 if len(order) > 12 else min(len(order), len(KEY_ORDER))
        self._key_rects = grid_rects(len(order), area, columns=cols or 1, gap=6, pad=6)
        for name, (x, y, w, h) in zip(order, self._key_rects):
            c.create_rectangle(x, y, x + w, y + h, fill=self._c("#262626"), outline=self._c("#555555"))
            # 2026-12-16：显示有证据的开关名（DISP/MENU/S1 半按/S2 全按…），内部键名不变；见 keylabels.py
            # m46：矩阵导航键（4WU/4WD/4WL/4WR/4WOK）显示在第二行，名字来自固件 CSwitchTestMode。
            text = KEY_LABELS.get(name, name) if name in KEY_LABELS else MATRIX_LABELS.get(name, name)
            c.create_text(x + w // 2, y + h // 2, text=text, fill=self._c("#dddddd"))

    # ---- v22：窗口内常驻按键说明 + 宿主参数台 -----------------------------
    def _build_help(self, bg):
        """窗口内常驻『按键说明』：当前页上下文 + 逐键图例（realscreen）；其它模式用通用短说明。"""
        self.help_frame = tk.Frame(self._parent, bg=bg, highlightthickness=1, highlightbackground="#333333")
        self.help_frame.pack(fill="x", padx=8, pady=(2, 0))
        self.help_title = tk.Label(self.help_frame, text="按键说明", anchor="w", fg="#ffd27f", bg=bg,
                                   font=("Microsoft YaHei UI", 9, "bold"))
        self.help_title.pack(fill="x", padx=6, pady=(3, 0))
        self.help_label = tk.Label(self.help_frame, text="", anchor="w", justify="left", fg="#cfcfcf", bg=bg,
                                   font=("Microsoft YaHei UI", 9), wraplength=760)
        self.help_label.pack(fill="x", padx=6, pady=(1, 4))
        self._refresh_help()

    def _refresh_help(self):
        """按 screen 当前页/变体刷新帮助文本；在首次建窗与每次抓帧（换页）后调用。"""
        if getattr(self, "help_label", None) is None:
            return
        fn = getattr(self.screen, "key_help_text", None)
        if callable(fn):
            try:
                title, body = fn()
            except Exception as exc:          # 帮助失败绝不能阻断界面
                title, body = "按键说明", "（生成失败：%s）" % exc
        else:
            from .keylabels import generic_key_help
            title, body = "按键说明（当前界面通用）", generic_key_help(self.key_order)
        try:
            self.help_title.config(text=title)
            self.help_label.config(text=body)
        except Exception:
            pass

    # ---- v23.0：独立虚拟前/后拨轮（宿主演示；纯逻辑在 hostdials.py，不碰固件）--------
    def _build_dials(self, bg):
        """仅当 screen 提供 host_dial_rows() 时建『虚拟前/后拨轮』区：两只各自独立的轮盘。"""
        rows_fn = getattr(self.screen, "host_dial_rows", None)
        if not callable(rows_fn):
            return
        try:
            rows = rows_fn()
        except Exception:
            return
        if not rows:
            return
        self._dial_canvases = {}
        self._dial_value_labels = {}
        self._dial_target_labels = {}
        self._dial_drag = {}
        self.dial_frame = tk.LabelFrame(
            self._parent,
            text="虚拟前/后拨轮（宿主演示 · 各自目标可循环 · 滚轮/横向拖动旋转 · 点轮心=重置所控参数；不写固件/机内状态）",
            fg="#ffd27f", bg=bg, font=("Microsoft YaHei UI", 9, "bold"), padx=6, pady=4)
        self.dial_frame.pack(fill="x", padx=8, pady=(4, 0))
        for idx, row in enumerate(rows):
            dial = row["dial"]
            cell = tk.Frame(self.dial_frame, bg=bg)
            cell.grid(row=0, column=idx, sticky="nsew", padx=4)
            self.dial_frame.grid_columnconfigure(idx, weight=1)
            cv = tk.Canvas(cell, width=112, height=112, bg=bg, highlightthickness=0, cursor="hand2")
            cv.pack(side="left")
            cv.bind("<MouseWheel>", lambda e, d=dial: (self._on_dial_wheel(d, e), "break")[1])
            cv.bind("<ButtonPress-1>", lambda e, d=dial: self._dial_drag_start(d, e))
            cv.bind("<B1-Motion>", lambda e, d=dial: self._dial_drag_move(d, e))
            cv.bind("<ButtonRelease-1>", lambda e, d=dial: self._dial_drag_end(d, e))
            self._dial_canvases[dial] = cv
            side = tk.Frame(cell, bg=bg)
            side.pack(side="left", fill="both", expand=True, padx=(4, 0))
            tk.Label(side, text=row["label"] + " " + dial.upper(), anchor="w", fg="#ffffff", bg=bg,
                     font=("Microsoft YaHei UI", 10, "bold")).pack(fill="x")
            trow = tk.Frame(side, bg=bg)
            trow.pack(fill="x", pady=(2, 0))
            tk.Label(trow, text="目标", fg="#aaaaaa", bg=bg,
                     font=("Microsoft YaHei UI", 8)).pack(side="left")
            tk.Button(trow, text="◀", width=2,
                      command=lambda d=dial: self._cycle_dial_target(d, -1)).pack(side="left")
            tl = tk.Label(trow, text=row["target_label"], anchor="center", fg="#ffd27f", bg="#262626",
                          font=("Microsoft YaHei UI", 9, "bold"), padx=3)
            tl.pack(side="left", padx=2)
            tk.Button(trow, text="▶", width=2,
                      command=lambda d=dial: self._cycle_dial_target(d, 1)).pack(side="left")
            self._dial_target_labels[dial] = tl
            vrow = tk.Frame(side, bg=bg)
            vrow.pack(fill="x", pady=(2, 0))
            tk.Button(vrow, text="−", width=2,
                      command=lambda d=dial: self._turn_dial(d, -1)).pack(side="left")
            vl = tk.Label(vrow, text=row["value"], anchor="center", fg="#ffffff", bg="#262626",
                          font=("Consolas", 12, "bold"), width=9, padx=4, pady=1)
            vl.pack(side="left", padx=3)
            tk.Button(vrow, text="+", width=2,
                      command=lambda d=dial: self._turn_dial(d, 1)).pack(side="left")
            vl.bind("<MouseWheel>", lambda e, d=dial: (self._on_dial_wheel(d, e), "break")[1])
            self._dial_value_labels[dial] = vl
            tk.Label(side, text="滚轮 / 横向拖动 旋转 · 点轮心 = 重置所控参数", anchor="w",
                     fg="#888888", bg=bg, font=("Microsoft YaHei UI", 7)).pack(fill="x", pady=(2, 0))
        brow = tk.Frame(self.dial_frame, bg=bg)
        brow.grid(row=1, column=0, columnspan=len(rows), sticky="e", padx=4, pady=(2, 0))
        tk.Button(brow, text="套用 E-Dial 模式默认（按当前曝光模式）",
                  command=self._apply_dial_mode_defaults).pack(side="left", padx=(0, 4))
        tk.Button(brow, text="拨轮目标复位（前→快门速度，后→光圈）",
                  command=self._reset_dial_targets).pack(side="left")
        self._refresh_dial_labels()

    def _refresh_dial_labels(self):
        """刷新两只拨轮的值/目标标签 + 重画表盘指针（值或目标改变时都调；无拨轮则 no-op）。"""
        rows_fn = getattr(self.screen, "host_dial_rows", None)
        if not callable(rows_fn):
            return
        try:
            rows = rows_fn()
        except Exception:
            return
        labels = getattr(self, "_dial_value_labels", {}) or {}
        targets = getattr(self, "_dial_target_labels", {}) or {}
        canvases = getattr(self, "_dial_canvases", {}) or {}
        for row in rows:
            lab = labels.get(row["dial"])
            if lab is not None:
                try:
                    lab.config(text=row["value"], fg=self._c("#ffd27f") if row.get("changed") else self._c("#ffffff"))
                except Exception:
                    pass
            tl = targets.get(row["dial"])
            if tl is not None:
                try:
                    tl.config(text=row["target_label"])
                except Exception:
                    pass
            cv = canvases.get(row["dial"])
            if cv is not None:
                self._draw_dial_knob(cv, row)
        self._refresh_controls_panel()

    def _draw_dial_knob(self, canvas, row):
        """在 Canvas 上画一只轮盘：外环 + 11 刻度 + 指针（由 row['angle'] 给）+ 中心 前/后 字。"""
        try:
            import math
            from .hostdials import dial_angle
            canvas.delete("all")
            cx = cy = 56
            ink = self._c("#ffd27f") if row.get("changed") else self._c("#e6e6e6")
            canvas.create_oval(8, 8, 104, 104, outline=self._c("#555555"), width=2)
            canvas.create_oval(23, 23, 89, 89, fill=self._c("#222222"), outline=self._c("#777777"), width=2)
            for i in range(11):
                a = math.radians(dial_angle(i, 10))
                canvas.create_line(cx + math.cos(a) * 38, cy + math.sin(a) * 38,
                                   cx + math.cos(a) * 45, cy + math.sin(a) * 45,
                                   fill=self._c("#777777"), width=1)
            ang = math.radians(float(row.get("angle", dial_angle(0, 1))))
            canvas.create_line(cx + math.cos(ang) * 18, cy + math.sin(ang) * 18,
                               cx + math.cos(ang) * 35, cy + math.sin(ang) * 35, fill=ink, width=3)
            canvas.create_oval(cx + math.cos(ang) * 35 - 3, cy + math.sin(ang) * 35 - 3,
                               cx + math.cos(ang) * 35 + 3, cy + math.sin(ang) * 35 + 3, fill=ink, outline=ink)
            canvas.create_text(cx, cy, text=row.get("short", "拨"), fill=self._c("#dddddd"),
                               font=("Microsoft YaHei UI", 16, "bold"))
        except Exception:
            pass

    def _on_dial_wheel(self, dial, event):
        return self._turn_dial(dial, 1 if getattr(event, "delta", 0) > 0 else -1)

    def _dial_drag_start(self, dial, event):
        self._dial_drag[dial] = {"x": int(getattr(event, "x", 0)), "y": int(getattr(event, "y", 0)),
                                 "steps": 0, "moved": False}
        return True

    def _dial_drag_move(self, dial, event):
        """横向拖动：每 16 px 一格（累计），调用 _turn_dial；纵向/小抖动只计 moved、不出格。"""
        st = (getattr(self, "_dial_drag", {}) or {}).get(dial)
        if st is None:
            return False
        dx = int(getattr(event, "x", st["x"])) - st["x"]
        dy = int(getattr(event, "y", st["y"])) - st["y"]
        if abs(dx) >= 4 or abs(dy) >= 4:
            st["moved"] = True
        want = int(dx / 16.0)
        delta = want - st["steps"]
        if delta:
            st["steps"] = want
            self._turn_dial(dial, delta)
        return True

    def _dial_drag_end(self, dial, event):
        """松手：无位移且落在轮心命中圆（56,56）r=20 内 → 重置该拨轮所控参数；外环/纵向拖动不算。"""
        from .hostdials import dial_center_hit
        st = (getattr(self, "_dial_drag", {}) or {}).pop(dial, None)
        if st is None:
            return False
        ex = int(getattr(event, "x", st["x"]))
        ey = int(getattr(event, "y", st["y"]))
        if not st["moved"] and st["steps"] == 0 and dial_center_hit(ex, ey):
            return self._reset_dial_value(dial)
        return False

    def _turn_dial(self, dial, delta):
        """拨轮旋转（滚轮 / 拖动 / −+ 按钮共用）：只 step 该拨轮自己的 target 参数；不碰固件。"""
        fn = getattr(self.screen, "turn_host_dial", None)
        if not callable(fn):
            return False
        try:
            changed = fn(dial, delta)
        except Exception as exc:
            self._set_status("拨轮调节失败：%s" % exc, sticky=2.0)
            return False
        if not changed:
            return False
        self._refresh_dial_labels()
        self._refresh_param_labels()
        try:
            row = next((r for r in self.screen.host_dial_rows() if r["dial"] == dial), None)
        except Exception:
            row = None
        if row is not None:
            self._set_status("宿主拨轮：%s → %s = %s（仅 Status/Live View 示意重绘，非固件参数）"
                             % (row["label"], row["target_label"], row["value"]), sticky=2.5)
        if getattr(self.screen, "cheap", False):
            self.capture(clean=False)
        return True

    def _cycle_dial_target(self, dial, step):
        """拨轮『目标』◀/▶：循环 16 个宿主参数 + 未指派（不改屏幕，转动后才生效）。"""
        fn = getattr(self.screen, "cycle_host_dial_target", None)
        if not callable(fn):
            return None
        try:
            new = fn(dial, step)
        except Exception as exc:
            self._set_status("拨轮目标失败：%s" % exc, sticky=2.0)
            return None
        self._refresh_dial_labels()
        try:
            row = next((r for r in self.screen.host_dial_rows() if r["dial"] == dial), None)
        except Exception:
            row = None
        if row is not None:
            self._set_status("宿主拨轮：%s 目标 → %s（仅改宿主指派；转动后生效）"
                             % (row["label"], row["target_label"]), sticky=2.5)
        return new

    def _reset_dial_value(self, dial):
        """轮心点击：把该拨轮所控参数重置为手册示例（只清这个参数；不碰其它参数）。"""
        fn = getattr(self.screen, "reset_host_dial_value", None)
        if not callable(fn):
            return False
        try:
            changed = fn(dial)
        except Exception as exc:
            self._set_status("拨轮重置失败：%s" % exc, sticky=2.0)
            return False
        if not changed:
            self._set_status("该拨轮所控参数已是手册示例值", sticky=1.5)
            return False
        self._refresh_dial_labels()
        self._refresh_param_labels()
        self._set_status("宿主拨轮：已把所控参数恢复手册示例（仅界面示意，非固件参数）", sticky=2.5)
        if getattr(self.screen, "cheap", False):
            self.capture(clean=False)
        return True

    def _reset_dial_targets(self):
        fn = getattr(self.screen, "reset_host_dial_targets", None)
        if not callable(fn):
            return False
        try:
            changed = fn()
        except Exception as exc:
            self._set_status("拨轮目标恢复失败：%s" % exc, sticky=2.0)
            return False
        self._refresh_dial_labels()
        self._set_status("拨轮目标已恢复默认：前→快门速度，后→光圈（宿主演示）", sticky=2.5)
        return changed

    def _apply_dial_mode_defaults(self):
        """按当前曝光模式套用 E-Dial 默认表（宿主简化；只改前/后目标，不改参数值，不 capture）。"""
        fn = getattr(self.screen, "apply_host_dial_mode_defaults", None)
        if not callable(fn):
            return False
        try:
            changed = fn()
        except Exception as exc:
            self._set_status("套用 E-Dial 模式默认失败：%s" % exc, sticky=2.0)
            return False
        self._refresh_dial_labels()
        try:
            mode = self.screen.host_params.value("exposure_mode")
            rows = self.screen.host_dial_rows()
            fl = next(r["target_label"] for r in rows if r["dial"] == "front")
            rl = next(r["target_label"] for r in rows if r["dial"] == "rear")
        except Exception:
            mode, fl, rl = "?", "?", "?"
        if changed:
            self._set_status("已按 E-Dial 默认表（宿主简化）套用 %s 模式：前→%s，后→%s"
                             % (mode, fl, rl), sticky=2.5)
        else:
            self._set_status("拨轮目标已是 %s 模式的 E-Dial 默认（前→%s，后→%s）" % (mode, fl, rl), sticky=1.5)
        return changed

    def _build_params(self, bg):
        """仅当 screen 提供 host_param_rows() 时显示『参数调节（宿主演示）』台（v23：5 组 Notebook tabs）。"""
        rows_fn = getattr(self.screen, "host_param_rows", None)
        if not callable(rows_fn):
            return
        try:
            rows = rows_fn()
        except Exception:
            return
        if not rows:
            return
        groups_fn = getattr(self.screen, "host_param_groups", None)
        groups = ()
        if callable(groups_fn):
            try:
                groups = groups_fn()
            except Exception:
                groups = ()
        if not groups:
            groups = ((None, "全部参数", tuple(rows)),)
        self._param_labels = {}
        self.param_frame = tk.LabelFrame(
            self._parent,
            text="参数调节（宿主演示 · 16 项 / 5 组；−/+ 或滚轮；只重画本窗口 Status/Live View 示意值，不写入固件/机内状态）",
            fg="#ffd27f", bg=bg, font=("Microsoft YaHei UI", 9, "bold"), padx=6, pady=4)
        self.param_frame.pack(fill="x", padx=8, pady=(6, 6))

        def _add_cell(parent, row, r, c):
            cell = tk.Frame(parent, bg=bg)
            cell.grid(row=r, column=c, sticky="w", padx=4, pady=2)
            tk.Label(cell, text=row["label"], width=8, anchor="w", fg="#dddddd", bg=bg,
                     font=("Microsoft YaHei UI", 9)).pack(side="left")
            tk.Button(cell, text="−", width=2,
                      command=lambda k=row["key"]: self._step_param(k, -1)).pack(side="left")
            val = tk.Label(cell, text=row["value"], width=8, anchor="center", fg="#ffffff", bg="#262626",
                           font=("Consolas", 11, "bold"), padx=4, pady=1)
            val.pack(side="left", padx=4)
            tk.Button(cell, text="+", width=2,
                      command=lambda k=row["key"]: self._step_param(k, 1)).pack(side="left")
            val.bind("<MouseWheel>", lambda e, k=row["key"]: (self._step_param(k, 1 if getattr(e, "delta", 0) > 0 else -1), "break")[1])
            self._param_labels[row["key"]] = val

        self.param_notebook = None
        nb = None
        try:
            from tkinter import ttk
            nb = ttk.Notebook(self.param_frame)
            nb.pack(fill="x", padx=2, pady=(0, 2))
            for _gid, glabel, grows in groups:
                tab = tk.Frame(nb, bg=bg)
                nb.add(tab, text="%s (%d)" % (glabel, len(grows)))
                for i, row in enumerate(grows):
                    _add_cell(tab, row, i // 2, i % 2)
            self.param_notebook = nb
        except Exception:
            self.param_notebook = None
            if nb is not None:                 # 建到一半失败：销毁半成品 Notebook 再平铺 fallback
                try:
                    nb.destroy()
                except Exception:
                    pass
            for i, row in enumerate(rows):
                _add_cell(self.param_frame, row, i // 2, i % 2)
        tk.Button(self.param_frame, text="恢复手册示例（全部 %d 项）" % len(rows),
                  command=self._reset_host_params).pack(anchor="e", padx=4, pady=(2, 0))


    def _refresh_param_labels(self):
        rows_fn = getattr(self.screen, "host_param_rows", None)
        if not callable(rows_fn):
            return
        try:
            rows = rows_fn()
        except Exception:
            return
        for row in rows:
            lab = self._param_labels.get(row["key"])
            if lab is not None:
                lab.config(text=row["value"], fg=self._c("#ffd27f") if row.get("changed") else self._c("#ffffff"))

    def _step_param(self, key, delta):
        """参数台 −/+ 或滚轮：只调宿主示意值并重画（screen.adjust_host_param）；不碰固件。"""
        fn = getattr(self.screen, "adjust_host_param", None)
        if not callable(fn):
            return False
        try:
            changed = fn(key, delta)
        except Exception as exc:
            self._set_status("参数调节失败：%s" % exc, sticky=2.0)
            return False
        if not changed:
            return False
        self._refresh_param_labels()
        self._refresh_dial_labels()
        row = next((r for r in self.screen.host_param_rows() if r["key"] == key), None)
        if row is not None:
            extra = "；拨轮目标已按本模式 E-Dial 默认表套用（宿主简化）" if key == "exposure_mode" else ""
            self._set_status("宿主参数：%s = %s（仅 Status/Live View 示意重绘，非固件参数）%s"
                             % (row["label"], row["value"], extra), sticky=2.5)
        if getattr(self.screen, "cheap", False):
            self.capture(clean=False)
        return True

    def _reset_host_params(self):
        fn = getattr(self.screen, "reset_host_params", None)
        if not callable(fn):
            return False
        try:
            changed = fn()
        except Exception as exc:
            self._set_status("恢复参数失败：%s" % exc, sticky=2.0)
            return False
        if not changed:
            self._set_status("参数与拨轮目标已是手册示例值", sticky=1.5)
            return False
        self._refresh_param_labels()
        self._refresh_dial_labels()
        self._set_status("已恢复手册示例值（16 项 + 拨轮目标；仅界面示意，非固件参数）", sticky=2.5)
        if getattr(self.screen, "cheap", False):
            self.capture(clean=False)
        return True

    # ---- v25.0：控制窗联动 + 宿主键盘快捷键 ----
    def _set_param_value(self, key, value):
        """参数台/控制窗：把宿主参数直接设为某值（模式拨盘/对焦按钮）；只重画示意值并刷新表/拨轮/控制窗。"""
        fn = getattr(self.screen, "set_host_param", None)
        if not callable(fn):
            return False
        try:
            changed = fn(key, value)
        except Exception as exc:
            self._set_status("参数设置失败：%s" % exc, sticky=2.0)
            return False
        if not changed:
            return False
        self._refresh_param_labels()
        self._refresh_dial_labels()
        self._refresh_controls_panel()
        row = next((r for r in self.screen.host_param_rows() if r["key"] == key), None)
        if row is not None:
            extra = "；拨轮目标已按本模式 E-Dial 默认表套用（宿主简化）" if key == "exposure_mode" else ""
            self._set_status("宿主参数：%s = %s（仅 Status/Live View 示意重绘，非固件参数）%s"
                             % (row["label"], row["value"], extra), sticky=2.5)
        if getattr(self.screen, "cheap", False):
            self.capture(clean=False)
        return True

    # ---- v26.0：宿主 UI 配色主题 + 整理窗口 ----
    def cycle_ui_theme(self, step=1):
        """按 UI_THEMES 顺序切换宿主界面配色（origin→daylight→nordic→midnight→forest）；重着色现有主窗/面板树，
        不改 PIL 示意屏/镜像像素、不写固件；刷新控制窗按钮/状态栏。返回新主题名。"""
        old = self.ui_theme
        new = next_ui_theme(old, step)
        if new == old:
            return old
        apply_ui_theme_tree(self.root, old, new)
        for panel in (getattr(self, "_panels", None) or {}).values():
            top = getattr(panel, "top", None)
            if top is not None:
                try:
                    apply_ui_theme_tree(top, old, new)
                except Exception:
                    pass
        self.ui_theme = new
        self.ui_palette = palette_for(new)
        self._ui_theme_map = theme_color_map(DEFAULT_UI_THEME, new)
        self._bg = self._c("#141414")
        self._refresh_controls_panel()
        self._save_ui_prefs()          # v28：主题变化即写偏好（若配置了 --prefs-file）
        self._set_status("宿主 UI 配色：%s（只换宿主窗口配色；不改示意屏像素/固件）" % ui_theme_label(new), sticky=2.5)
        return new

    def arrange_windows(self):
        """v26.0：按主窗/屏幕重排已开独立面板；无面板给状态提示（宿主窗口，不持久化/不写固件）。"""
        pos = self.arrange_panels()
        if pos:
            self._set_status("已整理窗口：%d 个宿主面板按主窗/屏幕重排（不写固件/不持久化）" % len(pos), sticky=2.0)
        else:
            self._set_status("整理窗口：当前没有已开面板（先开浮动屏幕/机身窗/控制窗）", sticky=2.0)
        return pos

    # ---- v30.0：自动整理开关 + 全部开/关 ----
    def toggle_auto_arrange(self):
        """切换自动整理（主窗移动/缩放/开面板时是否自动重排；手动「整理窗口」始终可用）；保存偏好/刷新控制窗。"""
        self.auto_arrange = not bool(getattr(self, "auto_arrange", True))
        self._save_ui_prefs()
        self._refresh_controls_panel()
        on = self.auto_arrange
        self._set_status("宿主窗口自动整理：%s（主窗移动/缩放/开面板时%s；手动「整理窗口」始终可用）"
                         % ("开" if on else "关", "自动重排" if on else "不重排"), sticky=2.2)
        return self.auto_arrange

    def open_all_panels(self):
        """打开全部三只宿主面板（三只都开着则 n=0）；自动整理开则随手排一次；返回新打开数。"""
        n = 0
        wl = getattr(self, "window_layout", None)
        if wl is not None:
            for key in WINDOW_ORDER:
                if not wl.is_open(key):
                    try:
                        if self.open_panel(key, arrange=False):
                            n += 1
                    except Exception:
                        pass
        if getattr(self, "auto_arrange", True):
            try:
                self.arrange_panels()
            except Exception:
                pass
        if n:
            self._set_status("已打开全部宿主窗口（+%d；%s）"
                             % (n, "自动整理" if getattr(self, "auto_arrange", True) else "自动整理关：可点整理窗口"), sticky=2.0)
        self._refresh_controls_panel()
        return n

    def close_all_panels(self):
        """收起全部已开宿主面板（只隐藏可重开）；返回收起数。"""
        n = 0
        wl = getattr(self, "window_layout", None)
        if wl is not None:
            for key in wl.open_ids():
                try:
                    if self.close_panel(key):
                        n += 1
                except Exception:
                    pass
        if n:
            self._set_status("已收起全部宿主面板（%d 个；可再开或 F6/F7/F8）" % n, sticky=2.0)
        else:
            self._set_status("收起全部面板：当前没有已开面板", sticky=1.5)
        self._refresh_controls_panel()
        return n

    def remember_window_positions(self):
        """v32：记住当前可见已开面板的屏幕坐标 → app._window_positions / prefs positions；返回 {key:[x,y]}。
        只在自动整理关时于重启/重开面板恢复（自动整理开则仍按屏幕自动排）。"""
        out = {}
        for key in WINDOW_ORDER:
            panel = (getattr(self, "_panels", None) or {}).get(key)
            top = getattr(panel, "top", None)
            if top is None or not getattr(panel, "visible", False):
                continue
            x = y = None
            try:
                if callable(getattr(top, "geometry", None)):
                    import re
                    mm = re.search(r"([+-]\d+)([+-]\d+)$", str(top.geometry()))
                    if mm:
                        x = int(mm.group(1)); y = int(mm.group(2))     # 与 geometry("+x+y") 同一坐标，避开窗口边框偏移
            except Exception:
                x = y = None
            if x is None:
                try:
                    x = int(top.winfo_rootx()); y = int(top.winfo_rooty())
                except Exception:
                    continue
            if -100000 <= x <= 100000 and -100000 <= y <= 100000:
                out[key] = [x, y]
        if not out:
            self._set_status("记住窗口位置：当前没有可见的已开面板", sticky=1.8)
            return {}
        cur = dict(getattr(self, "_window_positions", None) or {})
        cur.update(out)                    # v33：合并而非整表替换——保留当前不可见面板此前记住的位置
        self._window_positions = cur
        saved = bool(self._save_ui_prefs())
        if saved:
            self._set_status("已记住窗口位置：%d 个面板（写入偏好 positions；自动整理关时重启/重开恢复）" % len(out), sticky=2.2)
        else:
            self._set_status("已记住窗口位置：%d 个面板（仅本次会话；未配置 --prefs-file 或写入失败，重启不恢复）" % len(out), sticky=2.2)
        self._refresh_controls_panel()
        return out

    # ---- v28.0：宿主窗口偏好（可选 JSON；只存 UI 状态）----
    def ui_prefs_snapshot(self):
        """当前宿主窗口状态→规范 prefs dict（ui_theme/body_theme/三面板 open/float pinned+scale）。"""
        wl = self.window_layout
        return {
            "version": 1,
            "ui_theme": getattr(self, "ui_theme", DEFAULT_UI_THEME),
            "body_theme": getattr(self, "body_theme", "dark"),
            "body_face": getattr(self, "body_face", "all"),
            "auto_arrange": bool(getattr(self, "auto_arrange", True)),
            "positions": {k: [int(v[0]), int(v[1])] for k, v in (getattr(self, "_window_positions", None) or {}).items()
                          if k in ("float", "body", "controls")},
            "panels": {
                "float": {"open": bool(wl.is_open("float")), "pinned": bool(wl.is_pinned("float")),
                          "scale": int(wl.scale("float"))},
                "body": {"open": bool(wl.is_open("body"))},
                "controls": {"open": bool(wl.is_open("controls"))},
            },
        }

    def _save_ui_prefs(self):
        """若配置 ui_prefs_path（且非启动恢复中）→ 原子写偏好；返回是否写入；不抛异常。"""
        path = getattr(self, "ui_prefs_path", None)
        if not path or getattr(self, "_restoring_prefs", False):
            return False
        try:
            ok, warns = save_prefs(path, self.ui_prefs_snapshot())
        except Exception:
            return False
        if warns:
            self.ui_prefs_warnings = list(warns)
        return bool(ok)

    def _refresh_controls_panel(self):
        panel = (getattr(self, "_panels", None) or {}).get("controls")
        fn = getattr(panel, "refresh", None)
        if callable(fn):
            try:
                fn()
            except Exception:
                pass

    def _on_keypress(self, event):
        """主窗/面板 Toplevel 的 <KeyPress>：按 KeyBindings 归一 chord→action→_run_shortcut。"""
        kb = getattr(self, "keybindings", None)
        if kb is None:
            return None
        action = kb.action_for(getattr(event, "keysym", ""), getattr(event, "state", 0))
        if action is None:
            return None
        try:
            return self._run_shortcut(action)
        except Exception as exc:
            self._set_status("快捷键失败（%s）：%s" % (action, exc), sticky=2.0)
            return False

    def _run_shortcut(self, action):
        """执行宿主快捷键动作（只驱动宿主功能；不向固件发键）。"""
        if action == "capture":
            self.capture(clean=False)
            return True
        panel_by_action = {"toggle_float": "float", "toggle_body": "body", "toggle_controls": "controls"}
        if action in panel_by_action:
            self.toggle_panel(panel_by_action[action])
            return True
        if action == "reset_params":
            return bool(self._reset_host_params())
        if action in ("front_ccw", "front_cw", "rear_ccw", "rear_cw"):
            dial, direction = action.split("_", 1)
            return bool(self._turn_dial(dial, 1 if direction == "cw" else -1))
        if action == "cycle_ui_theme":
            return bool(self.cycle_ui_theme(1))
        if action == "arrange_windows":
            self.arrange_windows()
            return True
        if action == "cycle_body_face":
            return bool(self._cycle_body_face(1))
        return None

    def _cycle_body_face(self, step=1):
        """v29/v32：F11 循环机身窗显示面（全部→正→背→顶）。仅当机身窗真的开着（window_layout.is_open）才交给
        BodyPanel（重画/保存）；已关（panel 可能还隐藏存在）→ 存储 app.body_face、同步隐藏 panel.face、提示 F7。"""
        panel = (getattr(self, "_panels", None) or {}).get("body")
        wl = getattr(self, "window_layout", None)
        if wl is not None:
            is_open = bool(wl.is_open("body"))
        else:
            is_open = bool(panel is not None and getattr(panel, "visible", False))
        if is_open and panel is not None and callable(getattr(panel, "cycle_face", None)):
            try:
                return panel.cycle_face(step)
            except Exception:
                pass
        try:
            new = next_body_face(getattr(self, "body_face", "all"), step)
        except Exception:
            new = next_body_face("all", step)
        self.body_face = new
        if panel is not None and not is_open:
            try:
                panel.set_face(new, announce=False, save=False)     # 同步隐藏面板，F7 重开时直接是新面
            except Exception:
                pass
        self._save_ui_prefs()
        self._set_status("机身窗未开：显示面 → %s（F7 开机身窗后生效；宿主三面矢量）" % BODY_FACE_LABELS[new], sticky=2.0)
        return new

    # ---- v24.0：独立窗口面板（浮动屏幕/机身窗/控制窗；宿主 Tk；对标 GFX 的窗口显示）----
    def _on_root_configure(self, event=None):
        """主窗 Configure（首次定型/移动/缩放）→ 防抖后重排已开面板；没有开面板/自动整理关则啥也不做。"""
        if getattr(self, "_closed", False):
            return
        if not getattr(self, "auto_arrange", True):
            return
        wl = getattr(self, "window_layout", None)
        if wl is None or not wl.open_ids():
            return
        try:
            old = getattr(self, "_arrange_job", None)
            if old is not None:
                self.root.after_cancel(old)
            self._arrange_job = self.root.after(160, self._debounced_arrange)
        except Exception:
            pass

    def _debounced_arrange(self):
        self._arrange_job = None
        if getattr(self, "_closed", False):
            return {}
        if not getattr(self, "auto_arrange", True):
            return {}          # v32：关自动整理后，之前排队的防抖重排也不再执行
        wl = getattr(self, "window_layout", None)
        if wl is None or not wl.open_ids():
            return {}
        try:
            return self.arrange_panels()
        except Exception:
            return {}

    def _delayed_arrange(self):
        """v32：after(350) 初始重排入口——若期间关了自动整理/已关窗则不排。"""
        if getattr(self, "_closed", False):
            return {}
        if not getattr(self, "auto_arrange", True):
            return {}
        try:
            return self.arrange_panels()
        except Exception:
            return {}

    def _ensure_panel(self, key):
        """延迟创建独立面板对象；不支持的 key 返回 None（不抛）。"""
        if key not in WINDOW_ORDER:
            return None
        panels = getattr(self, "_panels", None)
        if panels is None:
            panels = {}
            self._panels = panels
        if key in panels:
            return panels[key]
        if key == "float":
            from .panels import FloatMonitorPanel
            panels[key] = FloatMonitorPanel(self)
            return panels[key]
        if key == "body":
            from .panels import BodyPanel
            panels[key] = BodyPanel(self)
            return panels[key]
        if key == "controls":
            from .controls_panel import ControlsPanel
            panels[key] = ControlsPanel(self)
            return panels[key]
        return None

    def open_panel(self, key, arrange=True):
        """打开（或已在则显示）一个独立窗口；返回是否由关→开。状态进 WindowLayout/窗口按钮。"""
        if key not in WINDOW_ORDER:
            return False
        wl = getattr(self, "window_layout", None)
        if wl is None:
            return False
        panel = self._ensure_panel(key)
        if panel is None:
            self._set_status("窗口：%s 尚未实现（宿主面板）" % WINDOW_LABELS.get(key, key), sticky=1.5)
            return False
        changed = wl.open(key)
        try:
            panel.show()
        except Exception as exc:
            # v32：show 失败→回滚本次 open 的原状态，别留『layout 已开但窗口不在』的脏状态。
            if changed:
                try:
                    wl.close(key)
                except Exception:
                    pass
            self._set_status("窗口打开失败：%s（%s）" % (WINDOW_LABELS.get(key, key), exc), sticky=2.0)
            return False
        info = getattr(self, "_last_capture", None)
        if info and hasattr(panel, "update_frame"):
            try:
                panel.update_frame(info["path"], info["caption"], info["size"])
            except Exception:
                pass
        state = getattr(self, "_last_state", None) or {}
        if hasattr(panel, "update_state"):
            try:
                shot = self._shot_count if time.time() < getattr(self, "_shot_until", 0.0) else None
                panel.update_state(state, shot=shot)
            except Exception:
                pass
        if not getattr(self, "auto_arrange", True):
            _pp = (getattr(self, "_window_positions", None) or {}).get(key)
            if _pp:
                try:
                    _px, _py = int(_pp[0]), int(_pp[1])
                    # v35 C2：恢复位置时夹回当前工作区（换分辨率/任务栏/DPI 后避免面板在屏外丢失）；
                    # 仅响应式模式（realscreen main_size/sim/scale）生效，旧模式零影响；fake root 无屏方法保持旧行为。
                    if getattr(self, "_responsive", False) and hasattr(self.root, "winfo_screenwidth"):
                        try:
                            _work = work_area_for_root(self.root)
                            _pw, _ph = panel.size_hint()
                            _px, _py = clamp_point(_px, _py, int(_pw), int(_ph), _work, margin=4)
                        except Exception:
                            pass
                    panel.move(_px, _py)
                except Exception:
                    pass
        if arrange and getattr(self, "auto_arrange", True):
            self.arrange_panels()
            # 首次 open 常发生在 mainloop 之前：等主窗真正映射/定型后再排一次（避免旧宽度导致贴太近）
            try:
                self.root.after(350, self._delayed_arrange)
            except Exception:
                pass
        if changed:
            self._set_status("窗口：已打开「%s」（独立宿主窗口；非固件界面）" % WINDOW_LABELS[key], sticky=2.0)
            self._save_ui_prefs()
            self._refresh_controls_panel()
        return changed

    def close_panel(self, key):
        """隐藏独立窗口（不销毁，可重开）；返回是否由开→关。"""
        if key not in WINDOW_ORDER:
            return False
        wl = getattr(self, "window_layout", None)
        changed = wl.close(key) if wl is not None else False
        panel = (getattr(self, "_panels", None) or {}).get(key)
        if panel is not None:
            try:
                panel.hide()
            except Exception:
                pass
        if changed:
            self._set_status("窗口：已隐藏「%s」（可再从工具栏重开）" % WINDOW_LABELS[key], sticky=2.0)
            self._save_ui_prefs()
            self._refresh_controls_panel()
        return changed

    def toggle_panel(self, key):
        """面板按钮/菜单入口：已开→关，否则开；返回操作后的 open 状态。"""
        wl = getattr(self, "window_layout", None)
        if wl is None or key not in WINDOW_ORDER:
            return False
        if wl.is_open(key):
            self.close_panel(key)
            return False
        return self.open_panel(key)

    def arrange_panels(self):
        """按主窗矩形排布已开面板；返回 {id:(x,y)}（v35 C2：仅响应式模式用 workarea + 安全打包）。
        * 非响应式（旧 --fwmenu/--body 等）完全走旧屏幕坐标/旧 anchor/旧 arrange，零行为变化；
        * 响应式：winfo 给的是**客户区** anchor，先 `expand_client_anchor` 保守扩成含标题栏/边框的外框，再读
          工作区；先尝试旧 right/left/below 单列（收紧 gap→3/margin→2）并用外框校验；不合法才用
          `plan_panel_positions`（tile_right/left/work、cascade）。
        """
        wl = getattr(self, "window_layout", None)
        panels = getattr(self, "_panels", None) or {}
        if wl is None:
            return {}
        try:
            self.root.update_idletasks()
            client_anchor = (int(self.root.winfo_rootx()), int(self.root.winfo_rooty()),
                             int(self.root.winfo_width()), int(self.root.winfo_height()))
            screen = (int(self.root.winfo_screenwidth()), int(self.root.winfo_screenheight()))
        except Exception:
            return {}
        if getattr(self, "_responsive", False):
            anchor = expand_client_anchor(client_anchor, MAIN_CHROME)
            try:
                work = work_area_for_root(self.root)
            except Exception:
                work = (0, 0, int(screen[0]), int(screen[1]))
        else:
            anchor = client_anchor
            work = (0, 0, int(screen[0]), int(screen[1]))   # 旧模式：整屏坐标/行为保持
        wl_x, wl_y, work_w, work_h = work
        items = []
        for key in WINDOW_ORDER:
            if not wl.is_open(key):
                continue
            panel = panels.get(key)
            if panel is None:
                continue
            try:
                w, h = panel.size_hint()
            except Exception:
                continue
            items.append((key, int(w), int(h)))
        # 三面板+留白按 1440 高屏紧排；若总高只超几像素，先逐步收紧列内 gap（下限 3）/margin（下限 2），
        # 仍放不下才交给 arrange_positions 的左侧/下方/兜底策略，避免无谓落到与主窗重叠的兜底网格。
        gap, margin = 8, 4
        n_panels = len(items)
        if n_panels >= 2:
            total_h = sum(h for _, _, h in items) + gap * (n_panels - 1)
            while gap > 3 and total_h > work_h - 2 * margin:
                gap -= 1
                total_h -= (n_panels - 1)
            while margin > 2 and total_h > work_h - 2 * margin:
                margin -= 1
        # 旧策略先在工作区局部坐标运行，再平移回屏幕坐标；合法性由 legacy_positions_valid 严格检查。
        legacy_local = arrange_positions((anchor[0] - wl_x, anchor[1] - wl_y, anchor[2], anchor[3]),
                                         items, screen=(work_w, work_h), gap=gap, margin=margin)
        legacy = {k: (x + wl_x, y + wl_y) for k, (x, y) in legacy_local.items()}
        if legacy_positions_valid(legacy, items, anchor, work):
            pos, mode = legacy, "legacy"
        else:
            pos, mode = plan_panel_positions(anchor, items, work, gap=gap, margin=margin)
        self._panel_layout_mode = mode
        for key, (x, y) in pos.items():
            try:
                panels[key].move(x, y)
            except Exception:
                pass
        if mode not in ("legacy", "empty") and callable(getattr(self, "_set_status", None)):
            try:
                if mode == "cascade_work":
                    self._set_status("面板排布：极小屏逐窗贴边（%s；面板左上角在工作区内，超出工作区的超大面板允许贴边溢出；可手动移动/关闭）" % mode, sticky=2.2)
                else:
                    self._set_status("面板排布：小屏安全降级（%s；面板全部限制在工作区内）" % mode, sticky=1.8)
            except Exception:
                pass
        return pos

    def _update_panels_capture(self):
        info = getattr(self, "_last_capture", None)
        for panel in (getattr(self, "_panels", None) or {}).values():
            fn = getattr(panel, "update_frame", None)
            if callable(fn) and info:
                try:
                    fn(info["path"], info["caption"], info["size"])
                except Exception:
                    pass

    def _update_panels_state(self, state, shot=None):
        """状态轮询/快门后把状态推给需要它的面板（机身窗肩屏）；无面板则 no-op。"""
        for panel in (getattr(self, "_panels", None) or {}).values():
            fn = getattr(panel, "update_state", None)
            if callable(fn):
                try:
                    fn(state, shot=shot)
                except Exception:
                    pass

    def _destroy_panels(self):
        for panel in list((getattr(self, "_panels", None) or {}).values()):
            try:
                panel.destroy()
            except Exception:
                pass
        if hasattr(self, "_panels"):
            self._panels = {}

    def _drain(self):
        """主线程：把 worker 的结果取出来执行（每 30 ms 一次）。"""
        while True:
            try:
                cb, res = self._results.get_nowait()
            except queue.Empty:
                break
            try:
                cb(res)
            except Exception as exc:
                self._set_status("界面回调出错：%s" % exc)
        if not self._closed:
            self.root.after(30, self._drain)

    # ---- 状态栏 --------------------------------------------------
    def _set_status(self, text, sticky=0.0):
        self._status_text = text
        if sticky:
            self._sticky_until = time.time() + float(sticky)
        if getattr(self, "status", None) is not None:
            self.status.configure(text=text)

    # ---- 异步：一个常驻 worker + 命令队列 ---------------------------
    # 早先的版本「忙就丢弃」会在状态轮询与用户点击撞车时把点击丢掉（实测：
    # 点「抓一帧」直接被状态轮询占住，界面永远显示『忙…』）。改成排队后，
    # 用户动作不会丢，只是按顺序执行。
    def _submit(self, fn, on_done):
        if self._closed:
            return
        self._jobs.put((fn, on_done))

    def _worker_loop(self):
        while not self._closed:
            try:
                fn, on_done = self._jobs.get(timeout=0.2)
            except queue.Empty:
                if self._want_state:
                    self._want_state = False
                    fn, on_done = self.session.state, self._on_state
                else:
                    continue
            if fn is None:
                break
            try:
                res = fn()
            except Exception as exc:          # 后台异常回主线程再显示
                res = exc
            # 绝不从工作线程碰 Tk：只把结果放进队列，由主线程的 _drain 取走执行。
            # （早期版本在 worker 里调 root.after，实测整个界面卡在「启动中…」。）
            self._results.put((on_done, res))

    # ---- 动作 ----------------------------------------------------
    def capture(self, clean=True):
        "clean=True 时先恢复干净现场（折叠会让调度器停摆，见 v11.0 §8.4）。"
        def work():
            if clean:
                self.bridge.ensure_clean()
            return self.screen.capture()
        self._submit(work, self._on_capture)

    def _on_capture(self, cap):
        if isinstance(cap, Exception):
            self._set_status("抓帧失败：%s" % cap)
            return
        c = self.screen_canvas
        c.delete("all")
        # 2026-12-16：真机状态屏 DISP 换页时，常驻 caption 也要跟着换（之前只在建窗时取一次）
        cap_text = getattr(self.screen, "caption", "") or ""
        if cap_text and getattr(self, "caption_label", None) is not None:
            if self.caption_label.cget("text") != cap_text:
                self.caption_label.config(text=cap_text)
        self._refresh_help()      # v22：换页/换变体后按键说明的上下文同步
        self._refresh_dial_labels()   # v23：抓帧/换页后拨轮盘面与指针同步（只读示意屏）
        self._last_capture = None
        if cap.get("kind") == KIND_IMAGE:
            path = cap.get("path")
            size = cap.get("size") or (0, 0)
            try:
                img = tk.PhotoImage(file=path)
                k = subsample_factor(max(1, int(size[0])), max(1, int(size[1])),
                                     self.screen_box[0], self.screen_box[1])
                if k > 1:
                    img = img.subsample(k)
                self._photo = img      # 保持引用，否则 Tk 会把图回收
                c.create_image(0, 0, anchor="nw", image=img)
                self._mirror_into_body(img)
                self._last_capture = {"path": path, "caption": cap_text,
                                      "size": (int(size[0]), int(size[1]))}
                note = cap.get("note") or ""
                if time.time() >= self._sticky_until:
                    self._set_status("固件帧 %dx%d，整数抽样 1/%d%s"
                                     % (size[0], size[1], k,
                                        ("　｜　" + note) if note else ""))
            except Exception as exc:
                self._set_status("显示图片失败：%s" % exc)
            self._update_panels_capture()
            return
        for i, line in enumerate(cap.get("lines") or []):
            c.create_text(10, 10 + i * 16, anchor="nw", text=line, fill=self._c("#e0e0e0"))
        first = (cap.get("lines") or [""])[0]
        if time.time() >= self._sticky_until:
            self._set_status("降级为状态面板：%s" % first[:60])

    def _fire_shutter(self):
        """快门联动：**肩屏 / 状态栏 / 屏幕区**三处同步更新（C2-3 的最后一块）。

        * 肩屏：立刻显示 `S <次数>`（不等状态轮询，否则要等最多 400 ms 才看见）；
        * 状态栏：立刻显示这次按快门的结果；
        * 屏幕区：廉价源立刻重画一次（昂贵源不重画，避免按一下快门就等 bring-up 数秒）。

        诚实边界：这里**没有**真的「拍一张」——成像链路（LV/取景）在本模拟器不可达（M13），
        所以 `_shot_count` 只是界面计数，不是相机存储的张数。
        """
        self._shot_count += 1
        st = dict(self._last_state or {})
        st["keys"] = "dirty" if getattr(self.bridge, "dirty", False) else "clean"
        # 肩屏上的 S 行保持 2 s：状态轮询每 400 ms 会重画肩屏，不记住截止时间就会被抹掉（踩过）
        self._shot_until = time.time() + 2.0
        self._draw_shoulder(st, shot=self._shot_count)
        self._update_panels_state(st, shot=self._shot_count)
        # 先投递重画，再写状态栏：否则抓取回来的 on_capture 会把这条消息覆盖掉（踩过）
        if getattr(self.screen, "cheap", False):
            self.capture(clean=False)
        self._set_status("快门：第 %d 次按下（肩屏 S%d / 状态栏 / 屏幕区 三处已同步；"
                         "成像链路未打通，不计张数）"
                         % (self._shot_count, self._shot_count), sticky=2.0)

    def toggle_auto(self):
        "工具栏「自动」：开启/关闭自动刷新；只有廉价源会真的自动抓。"
        if not getattr(self.screen, "cheap", False):
            self._auto_ms = 0
            self._set_status("这个屏幕源较贵（固件 bring-up 一帧要几秒），不自动刷新；请手动「抓一帧」",
                             sticky=2.0)
            return False
        # 一页 6 行的固件字库渲染实测 1.3 s（6 次 draw_string，每次 0.21 s），
        # 所以节拍定 1.5 s：再快只会被「上一拍还没回来」跳过。
        self._auto_ms = 0 if self._auto_ms else 1500
        self._set_status("自动刷新：%s（每拍推进 100k 条再重画）"
                         % ("开（1.5 s）" if self._auto_ms else "关"), sticky=2.0)
        return bool(self._auto_ms)

    def _auto_step(self):
        "自动刷新节拍：主线程只投递一次抓取，绝不等待；上一拍没回来就跳过这一拍。"
        if self._closed or not self._auto_ms:
            return
        if not self._auto_busy:
            self._auto_busy = True

            def done(cap):
                self._auto_busy = False
                err = getattr(self.session, "last_run_error", None)
                self._on_capture(cap)
                if err:
                    # v34.1：自动化跑出 uc-error 时，Session.run 现在只返回不空转；这里停掉自动刷新并
                    # 给明确提示（否则每次节拍都重复报错）。宿主菜单/按键仍可继续操作。
                    self._auto_ms = 0
                    self._set_status("自动刷新已停止：固件运行出错（%s）；宿主界面/菜单仍可操作" % err, sticky=4.0)

            def work():
                # 每次刷新推进一小段，让 tick 真的往前走（TICK 数字会变，界面才像在跑）。
                # 之所以敢在这里跑机器：固件渲染的直调路径已修好——它现在会在返桩处正常停住
                # （见 k3ii/host/fwtext.py 的 TB 刷新注释；实测每次渲染 0.21 s，不分先后）。
                try:
                    self.session.run(100_000)
                except Exception:
                    pass
                return self.screen.capture()

            self._submit(work, done)
        self.root.after(max(200, self._auto_ms), self._auto_step)

    def recover(self):
        self._submit(lambda: self.bridge.ensure_clean(),
                     lambda res: self._set_status(
                         "已恢复到干净状态" if isinstance(res, dict) and res.get("recovered")
                         else "无需恢复"))

    def _on_key_click(self, event):
        idx = hit_test(self._key_rects, event.x, event.y)
        if idx is None:
            return
        self._press_key(self.key_order[idx])

    # ---- 按键分发（m46）------------------------------------------------
    def _press_key(self, name):
        """按一次键：矩阵导航键走固件采样；直读键只走各自已接通的折叠快路径；没有快路径就不假折叠。

        旧实现（m45 及以前）所有键都 bridge.tap(name, 2)：mode 2 只读 0x91，因此除 KEY91 外的
        直读键点了也不会改变自己的状态位。现在 S1→mode 3（0x42→bit4）、KEY91→mode 2（0x91→bit7），
        其余直读键不改写固件状态，只报界面事件（并让屏幕源自身的 handle_key 决定是否换页）。
        """
        if name in MATRIX_LABELS:
            self._submit(lambda n=name: self.bridge.tap_matrix(n), self._on_matrix_tap)
            return
        mode = DIRECT_KEY_MODES.get(name)
        if mode is None:
            self._on_direct_without_fold(name)
            return
        self._submit(lambda n=name, m=mode: self.bridge.tap(n, m), self._on_tap)

    def _on_direct_without_fold(self, name):
        "没有已验证折叠快路径的直读键：不拿 mode 2 冒充折叠，只做界面动作。"
        handler = getattr(self.screen, "handle_key", None)
        handled = False
        handler_err = None
        if handler is not None:
            try:
                handled = bool(handler(name))
            except Exception as exc:
                handled = False
                handler_err = exc
        if handled:
            self._set_status("按键 %s：宿主界面动作（无已验证固件折叠快路径，不写固件状态）" % name, sticky=2.0)
            self.capture(clean=False)
        elif handler_err is not None:
            self._set_status("按键 %s：宿主界面动作异常（%s）" % (name, handler_err), sticky=2.5)
        else:
            self._set_status("按键 %s：无已验证的固件折叠快路径（只接 KEY91→mode2、S1→mode3）；本页无界面动作"
                             % name, sticky=2.0)

    def _on_matrix_tap(self, res):
        "矩阵导航键采样结果：显示固件报的 press/release 边沿；只有采样报出按下边沿才驱动宿主菜单演示。"
        if isinstance(res, Exception):
            self._set_status("矩阵键失败：%s" % res)
            return
        down = res.get("down") or {}
        up = res.get("up") or {}
        mask = res.get("mask") or 0
        press_ok = bool(down.get("press", 0) & mask)
        release_ok = bool(up.get("release", 0) & mask)
        self._set_status("矩阵键 %s：固件采样 group%d 位%d → 按下边沿=0x%02X 松开边沿=0x%02X（0x0209BFE8）"
                         % (res.get("name"), res.get("group", 0), res.get("bit", 0),
                            down.get("press", 0), up.get("release", 0)), sticky=2.5)
        handler = getattr(self.screen, "handle_key", None)
        if handler is not None and press_ok and release_ok and handler(res.get("name")):
            self.capture(clean=False)

    def _on_tap(self, res):
        if isinstance(res, Exception):
            self._set_status("按键失败：%s" % res)
            return
        # R05：把固件折叠写出的状态字节也显示出来（byte5 = 按键位图，全松 0xFF）。
        _up = res.get("up_status") or []
        _b5 = _up[5] if len(_up) > 5 else None
        if _b5 is None:
            self._set_status("按键 %s：按下位=%s 松开位=%s（已脏，抓帧前会自动恢复）"
                             % (res.get("name"), res.get("down_bit"), res.get("up_bit")))
        else:
            self._set_status("按键 %s：位 %s→%s；固件状态 byte5=0x%02X（全松 0xFF）"
                             % (res.get("name"), res.get("down_bit"),
                                res.get("up_bit"), _b5))
        if self._pending_shutter:
            self._pending_shutter = False
            self._fire_shutter()
        name = res.get("name")
        if name == "KEY91":
            # m46：KEY91（0x21 未定名）仍是唯一走 mode 2 的键；点击顺手带动顶部拨盘刻度（纯装饰）
            self._dial_ticks = (self._dial_ticks + 1) % 8
            self._draw_dial()
        # 固件字库菜单：按键直接改变页面（B2 档的交互回路），不需要重开检查点
        handler = getattr(self.screen, "handle_key", None)
        if handler is not None and handler(name):
            self.capture(clean=False)

    # ---- 状态轮询 ------------------------------------------------
    def _tick(self):
        if self._closed:
            return
        self._want_state = True
        self.root.after(self.poll_ms, self._tick)

    def _on_state(self, st):
        if isinstance(st, Exception):
            self._set_status("状态读取失败：%s" % st)
            return
        st = dict(st)
        st["boot"] = self.session.boot_kind or "-"
        st["keys"] = "dirty" if getattr(self.bridge, "dirty", False) else "clean"
        if time.time() >= self._sticky_until:
            self._last_state = st
        if time.time() >= self._sticky_until:
            self._set_status(format_status(st))
        shot = self._shot_count if time.time() < self._shot_until else None
        self._draw_shoulder(st, shot=shot)
        self._update_panels_state(st, shot=shot)

    # ---- 生命周期 ------------------------------------------------
    def run(self):
        self.root.mainloop()

    def close(self):
        if self._closed:
            return
        self._save_ui_prefs()           # v28.0：配置了偏好文件时，关闭前落盘（宿主 UI 状态）
        self._closed = True
        self._destroy_panels()          # v24.0：主窗关闭时销毁所有独立面板（不留守 Toplevel）
        try:
            self._jobs.put((None, None))
        except Exception:
            pass
        try:
            self.session.close()
        except Exception:
            pass
        if getattr(self, "_tk_scaling_before", None) is not None:
            try:
                self.root.tk.call("tk", "scaling", float(self._tk_scaling_before))
            except Exception:
                pass
        # 【E57 · 2026-12-16 可选加固】app.close() 也走 E49 的兜底（与 run_ui._close_session 同一个函数）：
        # 线程若仍卡在 emu_start 里（thread_alive_after_close）→ flush + os._exit(0)，跳过 finalize。
        from .session import hard_exit_if_thread_alive
        if hard_exit_if_thread_alive(self.session):
            return
        try:
            self.root.destroy()
        except Exception:
            pass
