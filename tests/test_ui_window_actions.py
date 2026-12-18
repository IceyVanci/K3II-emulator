# -*- coding: utf-8 -*-
"""v30.0：自动整理开关 + 全部开/关窗口动作（不建 Tk；fake root/panel）。"""

import pathlib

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
    assert "--no-auto-arrange" in text and "auto_arrange=not getattr(args, \"no_auto_arrange\", False)" in text
    assert "自动整理" in text and "prefs" in text
