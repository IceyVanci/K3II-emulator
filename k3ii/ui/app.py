# -*- coding: utf-8 -*-
"""TkApp：一个窗口 = 机身外壳（可选）+ 屏幕画布 + 按键画布 + 状态栏（A5 / C1-2）。

线程约定（和 session.py 一致）：
  * Tk 主循环只在主线程；
  * 任何要碰模拟器的动作（按键、抓帧、读状态）都走 `_submit` → 后台线程 → `root.after(0, ...)` 回主线程；
  * 同一时刻只允许一个后台任务，避免命令在队列里堆积。

按键画布用 layout.grid_rects 排布、hit_test 命中测试；屏幕画布用 layout.subsample_factor 做整数抽样。
"""

import queue
import threading
import time
import tkinter as tk

from .input import DIRECT_KEY_MODES
from .keylabels import KEY_LABELS, KEY_ORDER, MATRIX_LABELS
from .layout import fit_inside, format_status, grid_rects, hit_test, subsample_factor
from .screen import KIND_IMAGE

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
                 key_order=None):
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
        self._body_parts = []
        self.body_canvas = None
        self._bg = background
        self.help_frame = None
        self.help_title = None
        self.help_label = None
        self.param_frame = None
        self._param_labels = {}

        self.root = tk.Tk()
        self.root.title(title)
        self.root.configure(bg=background)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self._build(background)
        self._worker = threading.Thread(target=self._worker_loop, daemon=True,
                                        name="k3ii-ui-worker")
        self._worker.start()
        self.root.after(30, self._drain)
        self._tick()
        if auto_capture:
            self.capture()
        if self._auto_ms:
            self.root.after(self._auto_ms, self._auto_step)

    # ---- 构建 ----------------------------------------------------
    def _build(self, bg):
        bar = tk.Frame(self.root, bg=bg)
        bar.pack(fill="x", padx=8, pady=(8, 0))
        tk.Button(bar, text="抓一帧", command=self.capture).pack(side="left")
        tk.Button(bar, text="恢复", command=self.recover).pack(side="left", padx=(6, 0))
        tk.Button(bar, text="自动", command=self.toggle_auto).pack(side="left", padx=(6, 0))
        if self.body_box:
            tk.Button(bar, text="主题", command=self.cycle_theme).pack(side="left", padx=(6, 0))
        self.status = tk.Label(bar, text=self._status_text, anchor="w", fg="#cccccc", bg=bg)
        self.status.pack(side="left", fill="x", expand=True, padx=(8, 0))

        if self.body_box:
            self._build_body(bg)

        self.screen_canvas = tk.Canvas(self.root, width=self.screen_box[0],
                                       height=self.screen_box[1], bg="#000000",
                                       highlightthickness=1, highlightbackground="#333333")
        self.screen_canvas.pack(padx=8, pady=(8, 0))
        self._draw_screen_hint("固件尚未抓帧：点「抓一帧」")
        # 常驻标注：这一屏是谁画的、谁触发的（诚实边界写在界面上，而不是只写在文档里）。
        caption = getattr(self.screen, "caption", "") or ""
        if caption:
            self.caption_label = tk.Label(self.root, text=caption, anchor="w",
                                          fg="#8a8a8a", bg=bg,
                                          font=("Microsoft YaHei UI", 8))
            self.caption_label.pack(fill="x", padx=10, pady=(2, 0))

        self.key_canvas = tk.Canvas(self.root, width=self.key_box[0],
                                    height=self.key_box[1], bg=bg,
                                    highlightthickness=0)
        self.key_canvas.pack(padx=8, pady=8)
        self.key_canvas.bind("<Button-1>", self._on_key_click)
        self._draw_keys()
        self._build_help(bg)
        self._build_params(bg)

    # ---- 机壳层（C1-2）--------------------------------------------
    def _build_body(self, bg):
        "机身画布：三面并排的纯矢量机壳，点击只报 part id，不驱动模拟器。"
        w, h = self.body_box
        self.body_canvas = tk.Canvas(self.root, width=w, height=h, bg=bg,
                                     highlightthickness=0)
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
        c.create_text(10, 10, anchor="nw", text=text, fill="#888888")

    def _draw_keys(self):
        c = self.key_canvas
        c.delete("all")
        area = (0, 0, self.key_box[0], self.key_box[1])
        order = self.key_order
        # 列数 = 直读键个数（6）；--fwmenu 时 11 个键自动排成两行（6 + 5 矩阵导航键）。
        cols = min(len(order), len(KEY_ORDER))
        self._key_rects = grid_rects(len(order), area, columns=cols or 1, gap=6, pad=6)
        for name, (x, y, w, h) in zip(order, self._key_rects):
            c.create_rectangle(x, y, x + w, y + h, fill="#262626", outline="#555555")
            # 2026-12-16：显示有证据的开关名（DISP/MENU/S1 半按/S2 全按…），内部键名不变；见 keylabels.py
            # m46：矩阵导航键（4WU/4WD/4WL/4WR/4WOK）显示在第二行，名字来自固件 CSwitchTestMode。
            text = KEY_LABELS.get(name, name) if name in KEY_LABELS else MATRIX_LABELS.get(name, name)
            c.create_text(x + w // 2, y + h // 2, text=text, fill="#dddddd")

    # ---- v22：窗口内常驻按键说明 + 宿主参数台 -----------------------------
    def _build_help(self, bg):
        """窗口内常驻『按键说明』：当前页上下文 + 逐键图例（realscreen）；其它模式用通用短说明。"""
        self.help_frame = tk.Frame(self.root, bg=bg, highlightthickness=1, highlightbackground="#333333")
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

    def _build_params(self, bg):
        """仅当 screen 提供 host_param_rows() 时显示『参数调节（宿主演示）』台。"""
        rows_fn = getattr(self.screen, "host_param_rows", None)
        if not callable(rows_fn):
            return
        try:
            rows = rows_fn()
        except Exception:
            return
        if not rows:
            return
        self._param_labels = {}
        self.param_frame = tk.LabelFrame(
            self.root,
            text="参数调节（宿主演示；点 −/+ 或滚轮；只重画本窗口 Status/Live View 示意值，不写入固件/机内状态）",
            fg="#ffd27f", bg=bg, font=("Microsoft YaHei UI", 9, "bold"), padx=6, pady=4)
        self.param_frame.pack(fill="x", padx=8, pady=(6, 6))
        for idx, row in enumerate(rows):
            cell = tk.Frame(self.param_frame, bg=bg)
            cell.grid(row=idx // 2, column=idx % 2, sticky="w", padx=4, pady=2)
            tk.Label(cell, text=row["label"], width=8, anchor="w", fg="#dddddd", bg=bg,
                     font=("Microsoft YaHei UI", 9)).pack(side="left")
            tk.Button(cell, text="−", width=2,
                      command=lambda k=row["key"]: self._step_param(k, -1)).pack(side="left")
            val = tk.Label(cell, text=row["value"], width=8, anchor="center", fg="#ffffff", bg="#262626",
                           font=("Consolas", 11, "bold"), padx=4, pady=1)
            val.pack(side="left", padx=4)
            tk.Button(cell, text="+", width=2,
                      command=lambda k=row["key"]: self._step_param(k, 1)).pack(side="left")
            val.bind("<MouseWheel>", lambda e, k=row["key"]: self._step_param(k, 1 if getattr(e, "delta", 0) > 0 else -1))
            self._param_labels[row["key"]] = val
        tk.Button(self.param_frame, text="恢复手册示例", command=self._reset_host_params).grid(
            row=2, column=0, columnspan=2, sticky="e", padx=4, pady=(2, 0))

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
                lab.config(text=row["value"], fg="#ffd27f" if row.get("changed") else "#ffffff")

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
        row = next((r for r in self.screen.host_param_rows() if r["key"] == key), None)
        if row is not None:
            self._set_status("宿主参数：%s = %s（仅 Status/Live View 示意重绘，非固件参数）"
                             % (row["label"], row["value"]), sticky=2.5)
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
            self._set_status("参数已是手册示例值", sticky=1.5)
            return False
        self._refresh_param_labels()
        self._set_status("已恢复手册示例值：1/4000、F 5.6、ISO 12800、+1.0（仅界面示意，非固件参数）", sticky=2.5)
        if getattr(self.screen, "cheap", False):
            self.capture(clean=False)
        return True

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
                note = cap.get("note") or ""
                if time.time() >= self._sticky_until:
                    self._set_status("固件帧 %dx%d，整数抽样 1/%d%s"
                                     % (size[0], size[1], k,
                                        ("　｜　" + note) if note else ""))
            except Exception as exc:
                self._set_status("显示图片失败：%s" % exc)
            return
        for i, line in enumerate(cap.get("lines") or []):
            c.create_text(10, 10 + i * 16, anchor="nw", text=line, fill="#e0e0e0")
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
                self._on_capture(cap)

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
        self._set_status("按键 %s：无已验证的固件折叠快路径（只接 KEY91→mode2、S1→mode3）；只走界面动作"
                         % name, sticky=2.0)
        handler = getattr(self.screen, "handle_key", None)
        if handler is not None and handler(name):
            self.capture(clean=False)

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

    # ---- 生命周期 ------------------------------------------------
    def run(self):
        self.root.mainloop()

    def close(self):
        if self._closed:
            return
        self._closed = True
        try:
            self._jobs.put((None, None))
        except Exception:
            pass
        try:
            self.session.close()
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
