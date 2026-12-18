# -*- coding: utf-8 -*-
"""v24.0：独立窗口面板纯文案 + TkApp 面板管理接线（无需真实 Tk；隐藏 Tk smoke 见 _analysis/refs/v24_float_smoke.py）。"""

from types import SimpleNamespace

import pathlib
import pytest

from k3ii.ui.panels import body_window_caption, float_caption
from k3ii.ui.window_layout import WindowLayout


class _FakePanel:
    def __init__(self):
        self.shown = 0; self.hidden = 0; self.destroyed = 0
        self.frames = []; self.states = []; self.pos = None; self.size = (480, 400)
        self.visible = False
    def show(self):
        self.shown += 1; self.visible = True
    def hide(self):
        self.hidden += 1; self.visible = False
    def destroy(self):
        self.destroyed += 1; self.visible = False
    def move(self, x, y):
        self.pos = (int(x), int(y))
    def size_hint(self):
        return self.size
    def update_frame(self, path, caption, size):
        self.frames.append((path, caption, tuple(size)))
    def update_state(self, state, shot=None):
        self.states.append((dict(state or {}), shot))


class _FakeRoot:
    def __init__(self, x=293, y=234, w=800, h=1199, sw=2560, sh=1440):
        self.rect = (x, y, w, h); self.screen = (sw, sh)
    def update_idletasks(self): pass
    def winfo_rootx(self): return self.rect[0]
    def winfo_rooty(self): return self.rect[1]
    def winfo_width(self): return self.rect[2]
    def winfo_height(self): return self.rect[3]
    def winfo_screenwidth(self): return self.screen[0]
    def winfo_screenheight(self): return self.screen[1]


def _fake_app():
    from k3ii.ui.app import TkApp
    app = TkApp.__new__(TkApp)
    app.root = _FakeRoot()
    app.window_layout = WindowLayout()
    app._panels = {"float": _FakePanel()}
    app._panel_buttons = {}
    app._last_capture = {"path": "x.png", "caption": "Status Screen", "size": (480, 320)}
    app.statuses = []
    app._set_status = lambda text, sticky=0.0: app.statuses.append(text)
    return app


def test_float_caption_pure():
    assert float_caption(None, 1) == "（当前源无 caption） · 浮动镜像 1×（宿主绘制近似放大，非固件像素/非真取景）"
    assert float_caption("背屏：状态屏", 2) == "背屏：状态屏 · 浮动镜像 2×（宿主绘制近似放大，非固件像素/非真取景）"
    c = float_caption("x", 1)
    assert "非固件" in c and "非真取景" in c and "宿主" in c


def test_app_panel_open_close_toggle_and_status():
    app = _fake_app()
    fake = app._panels["float"]
    assert app.open_panel("float") is True
    assert app.window_layout.is_open("float") is True
    assert fake.shown == 1 and fake.visible is True
    assert fake.frames == [("x.png", "Status Screen", (480, 320))]   # 重开时立即有最近帧
    assert fake.pos == (1101, 234)          # 主窗 293+800+8（arrange gap=8）；总高 400 匹配 y=234
    assert "已打开「浮动屏幕」" in app.statuses[-1] and "独立宿主窗口" in app.statuses[-1]
    # 已开再 open：不重复算 changed、状态栏不重写；仍 show/latest。
    n_status = len(app.statuses)
    assert app.open_panel("float") is False
    assert fake.shown == 2 and len(app.statuses) == n_status
    # toggle：开→关（hide 不 destroy）；状态栏写明隐藏可重开。
    assert app.toggle_panel("float") is False
    assert app.window_layout.is_open("float") is False
    assert fake.hidden == 1 and fake.destroyed == 0 and fake.visible is False
    assert "已隐藏「浮动屏幕」" in app.statuses[-1]
    # toggle：关→开。
    assert app.toggle_panel("float") is True and fake.shown == 3 and fake.visible is True
    # 再次关闭，再 close_panel（已关 → False，不重复提示）。
    assert app.close_panel("float") is True and fake.hidden == 2
    assert app.close_panel("float") is False and app.window_layout.is_open("float") is False


def test_app_panel_unknown_or_unimplemented():
    app = _fake_app()
    for bad in ("nope", "top", ""):
        assert app.open_panel(bad) is False
        assert app.close_panel(bad) is False
        assert app.toggle_panel(bad) is False
    assert app.window_layout.open_ids() == ()
    # v25.0：controls 已实现（此无 Tk 测试注入 fake，避免真建 ControlsPanel）；third panel 正常 open。
    fc = _FakePanel(); fc.size = (420, 520)
    app._panels["controls"] = fc
    assert app.open_panel("controls") is True
    assert app.window_layout.is_open("controls") is True and fc.shown == 1
    assert "已打开「控制窗」" in app.statuses[-1]
    assert app.close_panel("controls") is True and fc.hidden == 1
    # 不再有预留未实现窗口；未知 key 不会加进 layout/panels。
    assert set(app.window_layout.open_ids()) == set()


def test_app_arrange_panels_and_capture_updates():
    app = _fake_app()
    fake = app._panels["float"]
    app._panels["ghost"] = _FakePanel()            # 未在 layout open → 不参与排布
    assert app.window_layout.open("float") is True
    pos = app.arrange_panels()
    assert pos == {"float": (1101, 234)} and fake.pos == (1101, 234)
    assert app._panels["ghost"].pos is None
    # 主窗靠屏幕右下：右列放不下→左列/下方/兜底由 arrange_positions 已测；这里测锚点传参实时读取 root。
    app.root.rect = (1800, 300, 700, 1100)
    fake.size = (480, 400)
    pos = app.arrange_panels()
    assert pos == {"float": (1312, 300)} and fake.pos == (1312, 300)   # 右边放不下 → 左侧一列（1800-8-480）
    # 抓帧更新：_update_panels_capture 只给已有面板推最近帧。
    app._last_capture = {"path": "y.png", "caption": "Live View", "size": (480, 320)}
    app._update_panels_capture()
    assert fake.frames[-1] == ("y.png", "Live View", (480, 320))
    app._last_capture = None
    n = len(fake.frames)
    app._update_panels_capture()
    assert len(fake.frames) == n
    # 主窗关闭清理：所有面板 destroy，清表；再次调用安全。
    app._destroy_panels()
    assert fake.destroyed == 1 and app._panels == {}
    app._destroy_panels()


def test_run_ui_has_float_monitor_flag_and_text():
    root = pathlib.Path(__file__).resolve().parents[1]
    text = (root / "run_ui.py").read_text(encoding="utf-8")
    assert "--float-monitor" in text
    assert 'app.open_panel("float")' in text
    assert "浮动屏幕" in text and "宿主镜像" in text
    # v25.0：--controls-window + 控制窗（模式拨盘/对焦/快捷键）。
    assert "--controls-window" in text and 'app.open_panel("controls")' in text
    assert "控制窗" in text and "对焦方式" in text and "快捷键" in text
    # v26.0：--ui-theme 候选 + TkApp(ui_theme=...) 透传。
    assert "--ui-theme" in text and "daylight" in text and "nordic" in text and "midnight" in text and "forest" in text
    assert 'ui_theme=getattr(args, "ui_theme", "origin")' in text
    # realscreen 仍保留要求，且 v23 文案未被覆盖。
    assert "--realscreen" in text and "RealStatusSource" in text


def test_window_layout_can_encode_float_and_body_buttons():
    # v24.0 前半：float 按钮已有；body/controls 状态键预留给 M86/v25（不要求面板已实现）。
    wl = WindowLayout()
    assert wl.open("float") is True and wl.open("body") is True
    assert wl.open_ids() == ("float", "body")
    assert [r["id"] for r in wl.rows() if r["open"]] == ["float", "body"]

class _FakeRootAfter(_FakeRoot):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.afters = []; self.canceled = []; self.next_id = 1
    def after(self, ms, cb):
        i = self.next_id; self.next_id += 1
        self.afters.append((i, int(ms), cb))
        return i
    def after_cancel(self, ident):
        self.canceled.append(ident)


def test_body_window_caption_and_body_panel_routing_with_fake():
    c = body_window_caption("dark")
    assert "三面机身（正/背/顶）" in c and "主题 dark" in c
    assert "宿主矢量" in c and "非贴图/非固件" in c and "非固件像素" in c and "镜像" in c
    assert "studio" in body_window_caption("studio")
    app = _fake_app()
    fb = _FakePanel(); fb.size = (660, 320)
    app._panels["body"] = fb
    app._last_state = {"fw_tick": 42, "frames": 7, "keys": "clean"}
    assert app.open_panel("body") is True
    assert app.window_layout.is_open("body") is True and fb.shown == 1 and fb.visible is True
    assert fb.frames[-1] == ("x.png", "Status Screen", (480, 320))
    assert fb.states[-1] == ({"fw_tick": 42, "frames": 7, "keys": "clean"}, None)
    assert fb.pos is not None and "已打开「机身窗」" in app.statuses[-1]
    # 状态推给面板（shot 传给肩屏）：只推给有 update_state 的面板。
    app._update_panels_state({"fw_tick": 43}, shot=3)
    assert fb.states[-1] == ({"fw_tick": 43}, 3)
    assert len(app._panels["float"].states) == 1        # float 也在 _panels：update_state 同样收到（无副作用面板）


def test_root_configure_debounces_rearrange():
    app = _fake_app()
    app.root = _FakeRootAfter()
    app._closed = False; app._arrange_job = None
    fake = app._panels["float"]
    # 无开面板：Configure 不排任何回调。
    app._on_root_configure(None)
    assert app.root.afters == []
    assert app.window_layout.open("float") is True
    app._on_root_configure(None)
    assert len(app.root.afters) == 1
    first_id, first_ms, first_cb = app.root.afters[-1]
    assert first_ms == 160 and app._arrange_job == first_id
    # 第二次 Configure：取消上一个防抖任务再调度新的。
    app._on_root_configure(None)
    assert app.root.canceled == [first_id]
    second_id, second_ms, second_cb = app.root.afters[-1]
    assert second_id != first_id and second_ms == 160
    assert second_cb() == {"float": (1101, 234)}
    assert app._arrange_job is None and fake.pos == (1101, 234)
    # 关闭后 Configure 不再调度。
    app._closed = True; n = len(app.root.afters)
    app._on_root_configure(None)
    assert len(app.root.afters) == n


def test_multiple_panels_arrange_and_update_state_only_matching():
    app = _fake_app()
    fb = _FakePanel(); fb.size = (640, 280); app._panels["body"] = fb
    # 隐藏的 float 也有 states 列表但没 update_state？ _FakePanel 有；test_update_state 会调用它。
    assert app.window_layout.open("float") is True
    assert app.window_layout.open("body") is True
    pos = app.arrange_panels()
    assert set(pos) == {"float", "body"}
    assert pos["float"][0] == pos["body"][0] == 1101
    # 400（float 高）与 280（body 高）都按给定；y 间距 >= 12 且不重叠。
    assert pos["body"][1] >= pos["float"][1] + 400 + 8
    assert app._panels["float"].pos == pos["float"] and fb.pos == pos["body"]
    app._panel_buttons = {}


def test_arrange_panels_tightens_column_gap_for_tall_three_panel_stack():
    # 三面板总高 1426：gap8 时 1442 > 1440-8=1432（曾落入兜底与主窗重叠）；自动收紧 gap→3 后 1432 恰好贴合。
    app = _fake_app()
    app._panels["float"].size = (480, 440)
    fb = _FakePanel(); fb.size = (640, 312); app._panels["body"] = fb
    fc = _FakePanel(); fc.size = (450, 674); app._panels["controls"] = fc
    for k in ("float", "body", "controls"):
        assert app.window_layout.open(k) is True
    pos = app.arrange_panels()
    assert set(pos) == {"float", "body", "controls"}
    assert pos["float"][0] == pos["body"][0] == pos["controls"][0] == 1096    # 293+800+gap(3)
    assert [pos[k][1] for k in ("float", "body", "controls")] == [4, 447, 762]
    assert pos["float"][1] + 440 + 3 == pos["body"][1]
    assert pos["body"][1] + 312 + 3 == pos["controls"][1]
    assert pos["controls"][1] + 674 == 1436 <= 1440
    assert app._panels["float"].pos == pos["float"] and fb.pos == pos["body"] and fc.pos == pos["controls"]
    # 面板矩形互不重叠（只差 3px 间隙也不叠）。
    from k3ii.ui.window_layout import overlapping_pairs
    sizes = [("float", 480, 440), ("body", 640, 312), ("controls", 450, 674)]
    assert overlapping_pairs(pos, sizes) == []


def test_arrange_panels_keeps_gap_when_stack_fits():
    app = _fake_app()
    app._panels["float"].size = (480, 400)
    fb = _FakePanel(); fb.size = (640, 280); app._panels["body"] = fb
    fc = _FakePanel(); fc.size = (450, 520); app._panels["controls"] = fc
    for k in ("float", "body", "controls"):
        assert app.window_layout.open(k) is True
    pos = app.arrange_panels()
    # 总高 1200+16=1216 ≤ 1432：保持 gap=8 margin=4，x=293+800+8=1101；
    # 列高 1216 从 anchor_y=234 起会到 1450 超屏底 → 整体上移 clamp 到 1440-4-1216=220。
    assert pos["float"] == (1101, 220)
    assert pos["body"] == (1101, 220 + 400 + 8)
    assert pos["controls"] == (1101, 220 + 400 + 8 + 280 + 8)
    assert pos["controls"][1] + 520 == 1436 <= 1440
