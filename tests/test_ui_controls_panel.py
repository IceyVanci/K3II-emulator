# -*- coding: utf-8 -*-
"""v25.0：ControlsPanel 宿主逻辑（不建 Tk；注入 fake app/hostParams + stub refresh）。"""

from types import SimpleNamespace

from k3ii.ui.controls_panel import ControlsPanel
from k3ii.ui.controls_widgets import EXPOSURE_MODES, mode_dial_positions
from k3ii.ui.hostparams import HostParams
from k3ii.ui.window_layout import WindowLayout


class _FakeApp:
    def __init__(self):
        self.hp = HostParams()
        self.screen = SimpleNamespace(host_params=self.hp, host_dial_rows=lambda: [
            {"dial": "front", "target_label": "快门速度"}, {"dial": "rear", "target_label": "光圈"}])
        self.calls = []
        self.statuses = []
        self.window_layout = WindowLayout()
        self._dial_targets = {"front": "快门速度", "rear": "光圈"}
    def _set_status(self, text, sticky=0.0):
        self.statuses.append(text)
    def _set_param_value(self, key, value):
        self.calls.append(("set", key, value))
        changed = self.hp.set_value(key, value)
        return changed
    def capture(self, clean=True):
        self.calls.append(("capture", clean))
    def _reset_host_params(self):
        self.calls.append(("reset",))
        if self.hp.changed_keys():
            self.hp.reset(); return True
        return False
    def toggle_panel(self, key):
        self.calls.append(("toggle", key))
        return True
    def cycle_ui_theme(self, step=1):
        self.calls.append(("ui_theme", step))
        return "daylight"
    def arrange_windows(self):
        self.calls.append(("arrange",))
        return {}
    def toggle_auto_arrange(self):
        self.calls.append(("auto_arrange",))
        return False
    def open_all_panels(self):
        self.calls.append(("open_all",))
        return 2
    def close_all_panels(self):
        self.calls.append(("close_all",))
        return 2
    def remember_window_positions(self):
        self.calls.append(("remember_positions",))
        return {"float": [10, 20]}


def _panel(app):
    p = ControlsPanel.__new__(ControlsPanel)
    p.app = app
    p.top = None; p.canvas = None; p.summary = None; p.hint_label = None; p.bound_label = None
    p.ui_theme_btn = None; p.auto_btn = None; p.all_btn = None; p.pos_btn = None
    p.focus_btns = {}; p.visible = False; p._pos = None; p._last = None
    return p


def test_controls_panel_mode_dial_focus_and_actions_without_tk():
    app = _FakeApp()
    p = _panel(app)
    # 点击模式拨盘：Tv（索 2）→ exposure_mode=Tv，调用 app._set_param_value；因无真实 Tk，refresh 安全 no-op。
    tv = [x for x in mode_dial_positions() if x[0] == "Tv"][0]
    assert p._on_mode_click(SimpleNamespace(x=tv[1], y=tv[2])) is True
    assert app.hp.value("exposure_mode") == "Tv" and app.calls[-1] == ("set", "exposure_mode", "Tv")
    # 滚轮：Tv(2) → Av(3)；再 +1 → TAv(4)；-1 → Av
    assert p._on_mode_wheel(SimpleNamespace(delta=120)) is True and app.hp.value("exposure_mode") == "Av"
    assert p._on_mode_wheel(SimpleNamespace(delta=-120)) is True and app.hp.value("exposure_mode") == "Tv"
    # 上一/下一模式回绕：Tv(2) -3 → X(7)；+1 → P(0)
    assert p._cycle_mode(-3) is True and app.hp.value("exposure_mode") == "X"
    assert p._cycle_mode(1) is True and app.hp.value("exposure_mode") == "P"
    # 点在中心/环带外：不改模式，状态栏提示（_status 调 app._set_status）。
    n_calls = len(app.calls)
    assert p._on_mode_click(SimpleNamespace(x=120, y=120)) is False
    assert "环带外" in app.statuses[-1] and len(app.calls) == n_calls
    assert p._on_mode_click(SimpleNamespace(x=0, y=0)) is False and len(app.calls) == n_calls
    # _choose_mode_index(None) → False；非法索引? 不测越界（只从拨盘命中/内部取模传入 0..7）。
    assert p._choose_mode_index(None) is False
    # 对焦方式：set focus；相同值由 HostParams 返回 False
    assert p._set_focus("MF") is True and app.hp.value("focus") == "MF"
    assert app.calls[-1] == ("set", "focus", "MF")
    assert p._set_focus("MF") is False
    # 快捷操作：抓一帧 / 恢复 / 切换 float/body
    assert p._act_capture() is True and app.calls[-1] == ("capture", False)
    assert p._act_reset() is True and app.calls[-1] == ("reset",)
    assert app.hp.value("focus") == "AF.S" and app.hp.value("exposure_mode") == "P"
    assert p._act_toggle("float") is True and app.calls[-1] == ("toggle", "float")
    assert p._act_toggle("body") is True and app.calls[-1] == ("toggle", "body")
    # v26.0：整理窗口 / 切换界面配色（均走 app 方法）
    assert p._act_arrange() is True and app.calls[-1] == ("arrange",)
    assert p._on_ui_theme() is True and app.calls[-2:] == [("arrange",), ("ui_theme", 1)]
    # 没有 host_params 的源：不炸、不改、状态栏说明。
    class _NoHp:
        hp = None
        calls = []; statuses = []
        def _set_status(self, text, sticky=0.0): self.statuses.append(text)
        def _set_param_value(self, key, value): self.calls.append((key, value)); return True
        def capture(self, clean=True): self.calls.append(("capture", clean))
        def _reset_host_params(self): return False
        def toggle_panel(self, key): return False
    class _NoApp(_NoHp): pass
    no = _NoApp(); no.hp = None
    p2 = _panel(no)
    assert p2._cycle_mode(1) is False and "没有宿主参数台" in no.statuses[-1]
    assert p2._set_focus("AF.C") is True   # _set_focus 只检查 callable(_set_param_value)，fake 实现存在
    assert p2._choose_mode_index(2) is True and no.calls[-1] == ("exposure_mode", "Tv")
    assert p2._act_capture() is True
    # 无 cycle_ui_theme / arrange_windows 的 app：安全 False + 状态栏说明。
    assert p2._on_ui_theme() is False and "不支持 UI 配色" in no.statuses[-1]
    assert p2._act_arrange() is False and "不支持整理窗口" in no.statuses[-1]


def test_controls_panel_refresh_no_tk_is_safe():
    app = _FakeApp()
    p = _panel(app)
    # top=None：refresh 读 host 值后提前返回（不触 Tk）；不抛。
    assert p.refresh() is None
    # 无 host_params 时 refresh 也安全。
    app.screen.host_params = None
    assert p.refresh() is None
    # _on_wm_close 优先走 app.close_panel；无则 hide。
    closed = []
    app.close_panel = lambda key: closed.append(key) or True
    p._on_wm_close(); assert closed == ["controls"]

def test_controls_panel_auto_arrange_and_toggle_all_actions():
    app = _FakeApp()
    p = _panel(app)
    assert p._on_auto_arrange() is True and app.calls[-1] == ("auto_arrange",)
    # 无面板打开 → 打开全部；有面板 → 收起全部。
    assert app.window_layout.open_ids() == ()
    assert p._act_toggle_all() is True and app.calls[-1] == ("open_all",)
    app.window_layout.open("float")
    assert p._act_toggle_all() is True and app.calls[-1] == ("close_all",)
    # 无能力的 fake app（_NoHp 同款）：安全 False + 状态栏。
    class _No:
        statuses = []
        window_layout = None
        def _set_status(self, text, sticky=0.0): self.statuses.append(text)
    no = _No(); p2 = _panel(no)
    assert p2._on_auto_arrange() is False and "不支持自动整理" in no.statuses[-1]
    assert p2._act_toggle_all() is False and "不支持全部开/关" in no.statuses[-1]

def test_controls_panel_remember_window_positions_action():
    app = _FakeApp(); p = _panel(app)
    assert p._act_remember_positions() is True and app.calls[-1] == ("remember_positions",)
    class _No:
        statuses = []
        def _set_status(self, text, sticky=0.0): self.statuses.append(text)
    no = _No(); p2 = _panel(no)
    assert p2._act_remember_positions() is False and "不支持记住窗口位置" in no.statuses[-1]
