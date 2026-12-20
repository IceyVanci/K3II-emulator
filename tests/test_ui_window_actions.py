# -*- coding: utf-8 -*-
"""v30.0：自动整理开关 + 全部开/关窗口动作（不建 Tk；fake root/panel）。"""

import pathlib
from types import SimpleNamespace

from k3ii.ui.app import TkApp
from k3ii.ui.ui_prefs import load_prefs
from k3ii.ui.window_layout import WindowLayout


class _Root:
    def __init__(self):
        self.afters = []; self.canceled = []; self.n = 1
    def after(self, ms, cb):
        i = self.n; self.n += 1; self.afters.append((i, ms, cb)); return i
    def after_cancel(self, i):
        self.canceled.append(i)


class _Panel:
    def __init__(self):
        self.shown = 0; self.hidden = 0; self.refreshed = 0; self.pos = None
    def show(self): self.shown += 1
    def hide(self): self.hidden += 1
    def update_frame(self, *a): pass
    def update_state(self, *a, **k): pass
    def size_hint(self): return (480, 300)
    def move(self, x, y): self.pos = (x, y)
    def refresh(self): self.refreshed += 1


def _app():
    app = TkApp.__new__(TkApp)
    app.root = _Root()
    app.window_layout = WindowLayout()
    app._panels = {}
    app._statuses = []
    app._closed = False
    app._arrange_job = None
    app._arrange_calls = []
    app.auto_arrange = True
    app._window_positions = {}
    app.ui_prefs_path = None
    app._restoring_prefs = False
    app.ui_prefs_warnings = []
    app.ui_theme = "origin"; app.body_theme = "dark"; app.body_face = "all"
    app._last_capture = None; app._last_state = {}; app._shot_count = 0; app._shot_until = 0.0
    app._set_status = lambda text, sticky=0.0: app._statuses.append(text)
    app._refresh_controls_panel = lambda: setattr(app, "_ctl_refreshes", getattr(app, "_ctl_refreshes", 0) + 1)
    app.arrange_panels = lambda: (app._arrange_calls.append(1) or {})
    return app


def test_auto_arrange_gates_root_configure_and_toggle_saves(tmp_path):
    app = _app()
    app.window_layout.open("float")
    app._on_root_configure(None)
    assert len(app.root.afters) == 1 and app.root.afters[-1][1] == 160
    first = app.root.afters[-1][0]
    assert app._arrange_job == first
    app._on_root_configure(None)
    assert app.root.canceled == [first] and len(app.root.afters) == 2
    # 自动整理关：Configure 不再调度（也不取消现有 job）
    app.auto_arrange = False
    n_after = len(app.root.afters); n_cancel = len(app.root.canceled)
    app._on_root_configure(None)
    assert len(app.root.afters) == n_after and len(app.root.canceled) == n_cancel
    # 切换：True→False 落盘 + 状态栏 + 刷新控制窗；再切回 True。
    app.auto_arrange = True      # 从上面 auto 关的起点恢复，验证 True→False
    app.ui_prefs_path = str(tmp_path / "prefs.json")
    assert app.toggle_auto_arrange() is False and app.auto_arrange is False
    assert "自动整理：关" in app._statuses[-1] and "不重排" in app._statuses[-1]
    assert app._ctl_refreshes >= 1
    prefs, warns, loaded = load_prefs(tmp_path / "prefs.json")
    assert loaded is True and warns == [] and prefs["auto_arrange"] is False
    assert app.toggle_auto_arrange() is True and app.auto_arrange is True
    prefs2, _, _ = load_prefs(tmp_path / "prefs.json")
    assert prefs2["auto_arrange"] is True and "自动整理：开" in app._statuses[-1]


def test_open_close_all_panels_fake_panels_and_auto_arrange():
    app = _app()
    def ensure(key):
        return app._panels.setdefault(key, _Panel())
    app._ensure_panel = ensure
    app.auto_arrange = False
    assert app.open_all_panels() == 3
    assert app.window_layout.open_ids() == ("float", "body", "controls")
    assert all(p.shown == 1 for p in app._panels.values())
    assert app._arrange_calls == []        # 自动整理关：不自动排（留给手动整理）
    assert "已打开全部宿主窗口" in app._statuses[-1] and "自动整理关" in app._statuses[-1]
    assert app.open_all_panels() == 0 and app.window_layout.open_ids() == ("float", "body", "controls")
    assert app.close_all_panels() == 3 and app.window_layout.open_ids() == ()
    assert all(p.hidden == 1 for p in app._panels.values())
    assert "已收起全部宿主面板（3 个" in app._statuses[-1]
    assert app.close_all_panels() == 0 and "当前没有已开面板" in app._statuses[-1]
    # 自动整理开：全开后自动排一次；之后整理窗口仍可手动调用
    app.auto_arrange = True
    assert app.open_all_panels() == 3 and len(app._arrange_calls) == 1
    assert "自动整理" in app._statuses[-1]
    # 全部已开再 open_all：n=0，但自动整理仍会排一次（幂等重排）
    assert app.open_all_panels() == 0 and len(app._arrange_calls) == 2


def test_run_ui_no_auto_arrange_flag_static():
    root = pathlib.Path(__file__).resolve().parents[1]
    text = (root / "run_ui.py").read_text(encoding="utf-8")
    assert "--no-auto-arrange" in text
    assert "auto_arrange=(False if getattr(args, \"no_auto_arrange\", False) else None)" in text
    assert "自动整理" in text and "prefs" in text

def test_delayed_and_debounced_arrange_respect_auto_arrange():
    app = _app()
    app.window_layout.open("float")
    app.auto_arrange = False
    app._debounced_arrange()
    app._delayed_arrange()
    assert app._arrange_calls == []
    app.auto_arrange = True
    app._debounced_arrange()
    assert len(app._arrange_calls) == 1
    app._delayed_arrange()
    assert len(app._arrange_calls) == 2
    # closed：任何延迟入口都不排
    app._closed = True; app._delayed_arrange(); app._debounced_arrange()
    assert len(app._arrange_calls) == 2


def test_open_panel_show_failure_rolls_back_and_open_all_counts():
    app = _app()
    app.auto_arrange = False
    panels = {k: _Panel() for k in ("float", "body", "controls")}
    app._panels = panels
    app._ensure_panel = lambda key: panels[key]
    def boom(): raise RuntimeError("show boomed")
    panels["body"].show = boom
    assert app.open_panel("body") is False
    assert not app.window_layout.is_open("body") and "打开失败" in app._statuses[-1] and "show boomed" in app._statuses[-1]
    # 全部打开：body 失败→只开 float/controls；计数 2、状态 +2 不谎报 3；layout 不含 body。
    assert app.open_all_panels() == 2
    assert app.window_layout.open_ids() == ("float", "controls")
    assert "+2" in app._statuses[-1]
    assert panels["float"].shown == 1 and panels["controls"].shown == 1 and panels["body"].shown == 0
    # 修复后再次 all：只补开 body；+1。
    panels["body"].show = lambda: setattr(panels["body"], "shown", panels["body"].shown + 1)
    assert app.open_all_panels() == 1
    assert app.window_layout.open_ids() == ("float", "body", "controls") and "+1" in app._statuses[-1]


def test_restore_positions_applied_when_auto_off_only():
    app = _app(); app._window_positions = {"float": [111, 222]}; app.auto_arrange = False
    p = _Panel(); app._panels = {"float": p}; app._ensure_panel = lambda key: app._panels[key]
    assert app.open_panel("float") is True and p.pos == (111, 222)
    # auto on：不应用保存的位置（由自动排布决定；此处 arrange stub 不动，pos 仍 None）。
    app2 = _app(); app2._window_positions = {"float": [111, 222]}; app2.auto_arrange = True
    p2 = _Panel(); app2._panels = {"float": p2}; app2._ensure_panel = lambda key: app2._panels[key]
    assert app2.open_panel("float") is True and p2.pos is None and app2._arrange_calls


def test_cycle_body_face_closed_panel_uses_store_path():
    app = _app()
    class _B:
        def __init__(self): self.calls = []; self.visible = False; self.face = "all"
        def cycle_face(self, step=1): self.calls.append(("cycle", step)); return "back"
        def set_face(self, face, announce=True, save=True):
            self.calls.append(("set", face, announce, save)); self.face = face; return face
    b = _B(); app._panels = {"body": b}; app.body_face = "all"
    # panel 对象存在但 window_layout 未打开 → 走存储路径：同步隐藏 panel 的 face、提示 F7，不再调 cycle_face。
    assert app._cycle_body_face(1) == "front" and app.body_face == "front"
    assert b.calls[-1] == ("set", "front", False, False) and b.face == "front"
    assert "机身窗未开" in app._statuses[-1] and "F7" in app._statuses[-1]
    assert not any(c[0] == "cycle" for c in b.calls)
    # 真打开（layout is_open + visible）→ 走 panel.cycle_face（不追加 F7 状态）。
    n_status = len(app._statuses)
    app.window_layout.open("body"); b.visible = True
    assert app._cycle_body_face(1) == "back" and b.calls[-1] == ("cycle", 1)
    assert app.body_face == "front" and len(app._statuses) == n_status

def test_float_scale_and_body_set_face_arrange_are_gated_by_auto_arrange():
    from k3ii.ui.panels import BodyPanel, FloatMonitorPanel
    class _WL:
        def cycle_scale(self, key): return 2
    def _float(auto):
        app = SimpleNamespace(auto_arrange=auto, calls=[], _set_status=lambda *a, **k: None)
        app.arrange_panels = lambda: app.calls.append("arrange")
        p = FloatMonitorPanel.__new__(FloatMonitorPanel)
        p.app = app; p._layout = lambda: _WL(); p._sync_controls = lambda: None; p._last = None
        return p, app
    p, app = _float(False)
    assert p._on_scale() == 2 and app.calls == []
    p, app = _float(True)
    assert p._on_scale() == 2 and app.calls == ["arrange"]
    def _body(auto, visible):
        app = SimpleNamespace(auto_arrange=auto, calls=[], body_face="all", _set_status=lambda *a, **k: None)
        app.arrange_panels = lambda: app.calls.append("arrange")
        p = BodyPanel.__new__(BodyPanel)
        p.app = app; p.face = "all"; p.visible = visible
        p.top = SimpleNamespace(title=lambda s: None, update_idletasks=lambda: None)
        p.canvas = SimpleNamespace(configure=lambda **kw: None)
        p._draw = lambda: None
        p._status = lambda text, sticky=2.0: None
        return p, app
    p, app = _body(False, True)
    assert p.set_face("front", announce=False, save=False) == "front" and app.calls == []
    p, app = _body(True, True)
    assert p.set_face("front", announce=False, save=False) == "front" and app.calls == ["arrange"]
    p, app = _body(True, False)
    assert p.set_face("front", announce=False, save=False) == "front" and app.calls == []
