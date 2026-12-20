# -*- coding: utf-8 -*-
"""屏幕源（A4）：优先显示**固件自己上传的一帧**；拿不到就降级成「真实状态面板」。

三种结果的统一形状：
    {"kind": "image", "path": <png>, "size": (w, h), "info": {...}}
    {"kind": "text",  "lines": [str, ...],        "info": {...}}

设计原则（重要）：
  * **绝不伪造画面**。拿不到固件帧时给文字面板，并写明「固件尚未绘制」；
  * 抓帧动作发生在**会话线程**里（`session.call`），因为要碰 Cpu；
  * 探针对象要缓存：`DisplayBringup.__init__` 会装一个常驻的返回桩钩子，反复新建会累积钩子。
"""

import pathlib

from ..host.display_bringup import DisplayBringup
from .session import describe

KIND_IMAGE = "image"
KIND_TEXT = "text"

NOT_DRAWN = "固件尚未绘制（本窗口显示的是状态面板，不是固件画面）"


class ScreenSource:
    """屏幕源基类：`capture()` 返回统一形状的字典。

    `cheap` 告诉界面「重复抓这一源代价小不小」：
      * True  → 可以自动刷新（固件字库渲染只需在机器上下文里画几行，实测 0.2 s 量级）；
      * False → 只在用户显式点「抓一帧」时抓（固件 bring-up 一帧要几秒，不能自动重复）。
    """

    kind = "base"
    cheap = False
    # 界面上要**常驻显示**的一行标注（诚实边界：谁画的、谁触发的）。
    # 子类覆盖；空串表示不显示。
    caption = ""

    def capture(self):
        raise NotImplementedError


def state_lines(state, note=NOT_DRAWN):
    """把状态字典排成若干行文字（纯函数，便于单测）。"""
    st = state or {}
    lines = [note, ""]
    for key, label in (("boot", "启动方式"), ("ins", "指令数"), ("ticks", "定时器 tick"),
                       ("fw_tick", "固件 tick"), ("key_byte5", "按键状态"),
                       ("stop", "停机原因"), ("devices", "设备数"), ("frames", "DPU 帧")):
        if key in st:
            value = st.get(key)
            if key == "key_byte5" and isinstance(value, int):
                value = "0x%02X（全松 0xFF）" % value     # 固件折叠写出的按键位图
            lines.append("%-10s %s" % (label, value))
    console = st.get("console") or ""
    if console:
        lines.append("%-10s %r" % ("控制台", console[:40]))
    return lines


class StatePanelSource(ScreenSource):
    """无检查点时的降级：显示真实状态，不显示假画面。"""

    kind = KIND_TEXT
    cheap = True
    caption = "面板：状态文本（不是固件画面）"

    def __init__(self, session, note=NOT_DRAWN):
        self.session = session
        self.note = note

    def _worker(self):
        machine = self.session.machine()
        if machine is None:
            return {"kind": KIND_TEXT, "lines": [self.note, "", "会话尚未启动"], "info": {}}
        st = describe(machine)
        st["boot"] = self.session.boot_kind
        return {"kind": KIND_TEXT, "lines": state_lines(st, self.note), "info": st}

    def capture(self):
        return self.session.call(self._worker)


class FirmwareFrameSource(ScreenSource):
    """有检查点时：让固件自己上电并上传一帧，再把捕获结果画成 PNG。"""

    kind = KIND_IMAGE
    caption = "背屏：固件驱动链上传的一帧（宿主触发，非自然调度）"

    def __init__(self, session, png_path, probe_factory=None, scale=2):
        self.session = session
        self.png_path = pathlib.Path(png_path)
        self._probe_factory = probe_factory or (lambda machine: DisplayBringup(machine))
        self.scale = int(scale)
        self._probe = None
        self.captures = 0

    def _worker(self):
        machine = self.session.machine()
        if machine is None:
            return self._fallback(None, "会话尚未启动")
        if self._probe is None:
            self._probe = self._probe_factory(machine)
        res = self._probe.bring_up()
        if not res.get("ok") or not res.get("frames"):
            reason = res.get("reason") or "固件没有提交任何帧"
            return self._fallback(machine, reason, res)
        self.png_path.parent.mkdir(parents=True, exist_ok=True)
        w, h = self._probe.render_png(self.png_path, 0, scale=self.scale)
        self.captures += 1
        return {"kind": KIND_IMAGE, "path": str(self.png_path), "size": (w, h), "info": res}

    def _fallback(self, machine, reason, res=None):
        st = describe(machine) if machine is not None else {}
        st["boot"] = self.session.boot_kind
        note = "固件帧不可用：%s" % reason
        return {"kind": KIND_TEXT, "lines": state_lines(st, note),
                "info": res if res is not None else {}}

    def capture(self):
        return self.session.call(self._worker)


def make_default_source(session, png_path, have_checkpoint, probe_factory=None, scale=2):
    """有检查点走固件帧，没有就走状态面板（绝不伪造画面）。"""
    if have_checkpoint:
        return FirmwareFrameSource(session, png_path, probe_factory=probe_factory, scale=scale)
    return StatePanelSource(session)


# ---- B2：固件绘图核心直调（固件字库渲染，宿主触发）-------------------
# 这一档的像素**由固件代码画出**（draw_string 0x0282AC54 + 字库 0x029E1170/0x029E1314），
# 但触发者是宿主：本项目的稳态运行里没有任何界面任务被调度（见 v12.0 §1.2 F1）。
# 所以界面上必须写明「固件字库渲染 · 宿主触发（非自然调度）」，不能冒充「自然调度」。
LABEL_FW_TEXT = "固件字库渲染 · 宿主触发（非自然调度）"
FW_TEXT_STRIDE = 384          # 16 个字符格（每格 24 px）


def fw_text_page(state):
    """把真实状态排成固件字库能渲染的几行（纯函数：字符必须落在 0x20..0x86）。"""
    st = state or {}
    tick = st.get("ticks")
    ins = st.get("ins")

    def num(v):
        return "-" if v is None else str(v)

    return [
        ("PENTAX K-3 II", "white"),
        ("TICK " + num(tick), "green"),
        ("INS " + num(ins), "orange"),
    ]


class FirmwareTextSource(ScreenSource):
    """用固件自己的文本渲染器画一页状态，再走 PNG 上屏（B2 档）。"""

    kind = KIND_IMAGE
    cheap = True                 # 只画几行字，实测 0.2 s 量级，可以自动刷新
    caption = "背屏：固件字库渲染 · 宿主触发（非自然调度）"

    def __init__(self, session, png_path, stride=FW_TEXT_STRIDE, drawer_factory=None):
        self.session = session
        self.png_path = pathlib.Path(png_path)
        self.stride = int(stride)
        self._factory = drawer_factory or (lambda machine: _make_drawer(machine, self.stride))
        self._drawer = None
        self.captures = 0
        self.last_info = {}

    def _worker(self):
        machine = self.session.machine()
        if machine is None:
            return {"kind": KIND_TEXT, "lines": ["会话尚未启动", LABEL_FW_TEXT], "info": {}}
        if self._drawer is None:
            self._drawer = self._factory(machine)
        drawer = self._drawer
        st = describe(machine)
        st["boot"] = self.session.boot_kind
        page = fw_text_page(st)
        from ..host import fwtext as FT

        colours = {"white": FT.WHITE, "green": FT.GREEN, "orange": FT.ORANGE,
                   "black": FT.BLACK, "cyan": FT.CYAN, "yellow": FT.YELLOW,
                   "grey": FT.LIGHT_GREY}
        buf = None
        for i, (text, colour) in enumerate(page):
            buf = drawer.draw(text, 0, i, lines=len(page),
                              color=colours.get(colour, FT.WHITE), clear=(i == 0))
        if buf is None:
            return {"kind": KIND_TEXT, "lines": ["固件渲染没有产出", LABEL_FW_TEXT], "info": st}
        self.png_path.parent.mkdir(parents=True, exist_ok=True)
        drawer.save_png(self.png_path, buf, lines=len(page))
        self.captures += 1
        info = dict(st)
        info["renderer"] = "firmware/draw_string 0x0282AC54"
        info["note"] = LABEL_FW_TEXT
        self.last_info = info          # 供观察/测试：最近一次抓取时的真实状态
        return {"kind": KIND_IMAGE, "path": str(self.png_path),
                "size": (self.stride, FT.CELL_H * len(page)),
                "info": info, "note": LABEL_FW_TEXT}

    def capture(self):
        return self.session.call(self._worker)


def _make_drawer(machine, stride, size=0x40000):
    from ..host.fwtext import FirmwareText

    return FirmwareText(machine, stride=stride, size=size)


# ---- B2：固件字库菜单源（键可改变选中项 -> 重画）---------------------
class FirmwareMenuSource(FirmwareTextSource):
    """屏幕内容 = 一页菜单，像素由固件 draw_string 画，选中项用反显。

    键语义的诚实边界（不要读成"已验证的真机行为"；m46 起改写旧绑定）：
      * 4WU/4WD = 上/下移选中项；4WOK = 确认进入选中项子页；KEY90(MENU) = 菜单中返回上一级；
        4WL/4WR 及其他键不动作；旧绑定（KEY90/KEY91 上下、S1 进入、S2 返回）已删。
      * 键名有固件依据：矩阵 group0 位 0..4 = CSwitchTestMode 的 4WOK/4WL/4WR/4WU/4WD
        （d_keysemantics.md §2.1/§3）；KEY90 = 固件开关 0x20 MENU。
      * 动作依据官方手册 PDF p.11（OK 确认 / 四向移动光标 / MENU 返回上一屏）；但接到这个
        **宿主演示菜单**上、以及上/下与列表行的对应仍是界面演示/推断（真机菜单树未解，未验证——无实机）。
    """

    caption = "背屏：固件字库渲染 · 文案固件原文 / 排版与触发宿主（非自然调度）"

    def __init__(self, session, png_path, model=None, drawer_factory=None,
                 stride=None):
        from .fwmenu import MENU_STRIDE, MenuModel

        super().__init__(session, png_path,
                         stride=MENU_STRIDE if stride is None else stride,
                         drawer_factory=None)
        self.model = model if model is not None else MenuModel()
        self._factory = drawer_factory or (lambda machine: _make_drawer(
            machine, self.stride, size=0x80000))
        self.keys = 0
        # 界面上常驻显示的标注见类属性 caption（像素/文案是固件的，排版/层级/触发是宿主的）。
        # R06 帧缓存：只重画变了的行（固件画一行 ~210 ms，见 k3ii/ui/frame_cache.py）。
        from .fwmenu import palette as _fw_palette
        from .frame_cache import PageFrameCache
        self._frame = PageFrameCache(self.stride, palette=_fw_palette())
        self._glyphs = None      # 懒创建：等 drawer 存在后挂上（k3ii/ui/glyph_cache.py）
        # R5 跨会话字形图集：状态由 _prime_glyphs_from_atlas 在首次建缓存时填写，
        # 供 run_ui --selfcheck 复盘（{"ok","reason","entries","primed","path","load_ms"}）。
        # 默认就是"没用到"，所以任何取属性的地方都不会因为没跑过 capture 而炸。
        self.atlas_status = {"ok": False, "reason": "not-used", "entries": 0,
                             "primed": 0, "path": "", "load_ms": 0.0}
        self.total_ms = 0.0

    def _page_key(self):
        "页身份：换页时缓存必须整体失效（行数/语义都可能变）。"
        path_text = getattr(self.model, "path_text", None)
        if callable(path_text):
            try:
                return path_text()
            except Exception:
                pass
        return "%s|%d" % (getattr(self.model, "title", "?"),
                          len(getattr(self.model, "items", ()) or ()))

    def _prime_glyphs_from_atlas(self, machine):
        """R5 跨会话字形图集：把上次进程落盘的 24×48 字形位图灌进字形缓存。

        【像素来源不变】图集里每一格都是**固件** draw_string 0x0282AC54 + 字库
        0x029E1170/0x029E1314 画出来的；本方法只搬运。命中时贴的仍是固件画的像素，
        所以「固件字库渲染 · 宿主触发（非自然调度）」这个标注**不变**，不能改写。

        【失败必须静默回退】图集缺失 / 指纹不符 / 版本或载荷损坏 / 单元尺寸不符 /
        内存读不到 —— 一律只把原因记进 self.atlas_status，然后退回"现场让固件画"，
        不抛异常、不改像素、不改标注。status 形状：
            {"ok": bool, "reason": str, "entries": int, "primed": int,
             "path": str, "load_ms": float}
        reason 取值：ok / not-used（还没跑过 capture） / missing（文件不存在） /
          fingerprint（镜像或渲染器指纹不符） / truncated、magic、version、header、
          payload、payload-sha、entries、cell-size（文件坏了） / error: …（其它异常）。
        """
        status = {"ok": False, "reason": "error: unknown", "entries": 0, "primed": 0,
                  "path": "", "load_ms": 0.0}
        try:
            from .glyph_atlas import (GlyphAtlas, default_path, make_fingerprint,
                                      renderer_digest)

            status["path"] = str(default_path())
            # 指纹只读 1,088 字节（渲染器 + 字库 + 调色板），不需要整包镜像哈希。
            expect = make_fingerprint(renderer_digest=renderer_digest(machine))
            res = GlyphAtlas.load(status["path"], expect=expect)
            status["load_ms"] = round(float(res.load_ms), 2)
            status["reason"] = res.reason
            if res.ok:
                status["entries"] = len(res.atlas)
                status["primed"] = res.atlas.prime(self._glyphs)
                status["ok"] = True
        except Exception as exc:          # 图集坏了不该拖垮界面
            status["reason"] = "error: %s" % (exc,)
            status["ok"] = False
        self.atlas_status = status
        return status

    def _worker(self):
        from .fwmenu import LABEL_MENU, render_page

        machine = self.session.machine()
        if machine is None:
            return {"kind": KIND_TEXT, "lines": ["会话尚未启动", LABEL_MENU], "info": {}}
        if self._drawer is None:
            self._drawer = self._factory(machine)
        drawer = self._drawer
        if self._glyphs is None:
            # R4：字形级缓存（逐字 24x48，像素仍由固件画；命中只是拷贝）。
            from .glyph_cache import GlyphCache
            self._glyphs = GlyphCache.with_drawer(drawer, stride=self.stride)
            # R5：跨会话字形图集 —— 把上次进程里固件画好的 24×48 位图灌进来，
            # 冷启动首访就不必让固件逐字重画。失败只回退，不抛异常（见该方法）。
            self._prime_glyphs_from_atlas(machine)
            self._frame.glyph_cache = self._glyphs
        st = describe(machine)
        st["boot"] = self.session.boot_kind
        import time as _time
        _t0 = _time.perf_counter()
        # 提示行仍用**宿主** tick（单调递增，能反映推进量）。
        # 固件自己的 tick 字段（0x403081E0）基准不同（实测检查点态 5,740 vs 宿主 11,402），
        # 所以只在状态面板与肩屏里并列显示，不在这一行混用 —— 见 k3ii/host/fwstate.py。
        hint = "TICK %s" % st.get("ticks", "-")
        rows = self.model.page(hint=hint)
        buf, drawn, cached = self._frame.render(drawer, rows, page_key=self._page_key())
        self.png_path.parent.mkdir(parents=True, exist_ok=True)
        # 2026-12-13 20:4x 实测：save_png 占 capture 的 42 ms（describe 是 0 ms）。
        # 一帧里"一行都没重画"说明像素与上一帧完全相同 —— 那就别重编码 PNG，直接复用旧文件。
        reused = (drawn == 0 and self.png_path.exists())
        if not reused:
            drawer.save_png(self.png_path, buf, lines=len(rows))
        self.captures += 1
        info = dict(st)
        info["drawn_rows"] = drawn
        info["cached_rows"] = cached
        info["png_reused"] = bool(reused)   # True = 这一帧像素没变，PNG 没重编码
        if self._glyphs is not None:
            g = self._glyphs.stats()
            info["glyph_hits"] = g["hits"]
            info["glyph_misses"] = g["misses"]
            info["glyph_draws"] = g["draws"]
        # R06：把这一帧的真实渲染耗时记下来（不缓存、不美化，只记录）
        _ms = (_time.perf_counter() - _t0) * 1000.0
        self.total_ms = getattr(self, "total_ms", 0.0) + _ms
        info.update({"renderer": "firmware/draw_string 0x0282AC54",
                     "selected": self.model.selected,
                     "choice": self.model.choose(),
                     "render_ms": round(_ms, 1),
                     "avg_ms": round(self.total_ms / max(1, self.captures + 1), 1),
                     "note": LABEL_MENU})
        self.last_info = info
        # 只有页面栈才有路径/深度；普通 MenuModel 不硬编成一层，免得伪造层级。
        path_text = getattr(self.model, "path_text", None)
        if callable(path_text):
            info["path"] = path_text()
            info["depth"] = getattr(self.model, "depth", 1)
        return {"kind": KIND_IMAGE, "path": str(self.png_path),
                "size": (self.stride, 48 * len(rows)), "info": info,
                "note": LABEL_MENU}

    # ---- 交互 --------------------------------------------------------
    # m46：旧绑定 KEY90 上移 / KEY91 下移 / S1 进入 / S2 返回 已删（与 m44 正名矛盾，且无依据）。
    # 现在：四向键上/下 + 4WOK 确认 + MENU 返回。键名 = 固件开关名（CSwitchTestMode）；
    # 动作 = 官方手册 PDF p.11 的描述；接在宿主演示菜单上仍是界面演示/推断（见 fwmenu.KEY_SEMANTICS_NOTE）。
    MOVE_KEYS = {"4WU": -1, "4WD": +1}
    OK_KEY = "4WOK"         # 手册：OK button (E) ... confirm the selected item
    MENU_KEY = "KEY90"      # 手册：MENU button (F) ... return to the previous screen

    def handle_key(self, name):
        """返回 True 表示这次按键改动了页面（调用方应重画）。

        4WU/4WD 上/下移、4WOK 进入选中项子页（没有子页/栈时返回 False）、KEY90(MENU) 返回上一级
        （根页无上级返回 False）。键名/动作依据固件开关名与官方手册 PDF p.11；
        接到宿主演示菜单仍是界面演示/推断（未验证——无实机，映射仍属推测）。其它键（含旧绑定
        S1/S2/KEY91、4WL/4WR、AF/DISP）不驱动本页。
        """
        delta = self.MOVE_KEYS.get(name)
        if delta is not None:
            self.keys += 1
            self.model.move(delta)
            return True
        if name == self.OK_KEY:
            enter = getattr(self.model, "enter", None)
            if enter is None or not enter():
                return False
            self.keys += 1
            return True
        if name == self.MENU_KEY:
            back = getattr(self.model, "back", None)
            if back is None or not back():
                return False
            self.keys += 1
            return True
        return False
