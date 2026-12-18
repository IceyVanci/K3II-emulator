# -*- coding: utf-8 -*-
"""v26.0：UI 主题在 TkApp 的接线（不建真 Tk；fake root/panels + monkeypatch apply）。"""

from types import SimpleNamespace

import k3ii.ui.app as app_mod
from k3ii.ui.ui_theme import UI_THEMES, palette_for, theme_color_map


def _fresh_app():
    A = app_mod.TkApp
    app = A.__new__(A)
    app.ui_theme = "origin"
    app.ui_palette = palette_for("origin")
    app._ui_theme_map = theme_color_map("origin", "origin")
    app._bg = "#141414"
    app._panels = {}
    app._statuses = []
    app._refreshed = 0
    app.root = SimpleNamespace(name="root")
    app._set_status = lambda text, sticky=0.0: app._statuses.append((text, sticky))
    app._refresh_controls_panel = lambda: setattr(app, "_refreshed", app._refreshed + 1)
    return app


def test_c_lookup_and_normalize_initial(monkeypatch):
    app = _fresh_app()
    assert app._c("#141414") == "#141414" and app._c("#FFD27F") == "#ffd27f"
    assert app._c("#123456") == "#123456" and app._c("SystemButtonFace") == "SystemButtonFace"
    app.ui_theme = "daylight"
    app._ui_theme_map = theme_color_map("origin", "daylight")
    assert app._c("#141414") == "#f2ede2" and app._c("#ffd27f") == "#bf4e12"
    assert app._c("#000000") == "#e7dfcf" and app._c("#262626") == "#e9e1d2"
    assert app._c("#123456") == "#123456"


def test_cycle_ui_theme_remaps_tree_panels_and_refreshes(monkeypatch):
    app = _fresh_app()
    calls = []
    def fake_apply(top, old, new, ttk_style=True):
        calls.append((top, old, new, ttk_style)); return 5
    monkeypatch.setattr(app_mod, "apply_ui_theme_tree", fake_apply)
    top_float = SimpleNamespace(name="float-top")
    top_controls = SimpleNamespace(name="controls-top")
    app._panels = {"float": SimpleNamespace(top=top_float), "body": SimpleNamespace(top=None),
                   "controls": SimpleNamespace(top=top_controls)}
    # origin → daylight：root + 有 top 的面板都重着色；None top 跳过；refresh 一次；状态栏说明。
    assert app.cycle_ui_theme(1) == "daylight"
    assert app.ui_theme == "daylight" and app.ui_palette == palette_for("daylight")
    assert app._bg == "#f2ede2" and app._c("#141414") == "#f2ede2" and app._c("#ffd27f") == "#bf4e12"
    assert calls == [(app.root, "origin", "daylight", True), (top_float, "origin", "daylight", True),
                     (top_controls, "origin", "daylight", True)]
    assert app._refreshed == 1
    msg, sticky = app._statuses[-1]
    assert "daylight" in msg and "不改示意屏像素" in msg and "固件" in msg and sticky == 2.5
    # daylight → nordic → midnight → forest → origin 环绕，旧→新参数正确。
    calls.clear()
    assert app.cycle_ui_theme(1) == "nordic" and calls[0][1:3] == ("daylight", "nordic")
    assert app._c("#141414") == "#e8eef4"
    calls.clear()
    assert app.cycle_ui_theme(-1) == "daylight" and calls[0][1:3] == ("nordic", "daylight")
    calls.clear()
    assert app.cycle_ui_theme(2) == "midnight" and calls[0][1:3] == ("daylight", "midnight")
    assert app._c("#141414") == "#0b1220" and app._bg == "#0b1220"
    calls.clear()
    assert app.cycle_ui_theme(1) == "forest" and calls[0][1:3] == ("midnight", "forest")
    assert app._c("#141414") == "#0e1712" and app._bg == "#0e1712"
    calls.clear()
    assert app.cycle_ui_theme(1) == "origin" and calls[0][1:3] == ("forest", "origin")
    assert app._c("#141414") == "#141414" and app._bg == "#141414"
    # 步进为 0 或 5 的倍数：主题不变，不重着色、不刷状态栏。
    n_calls = len(calls); n_ref = app._refreshed; n_stat = len(app._statuses)
    assert app.cycle_ui_theme(0) == "origin"
    assert len(calls) == n_calls and app._refreshed == n_ref and len(app._statuses) == n_stat
    assert app.cycle_ui_theme(5) == "origin" and len(calls) == n_calls
    # 步进 4 等价 -1：origin→forest；再用 +1 环绕回 origin。
    assert app.cycle_ui_theme(4) == "forest" and calls[-3][1:3] == ("origin", "forest")
    assert app.cycle_ui_theme(1) == "origin" and calls[-3][1:3] == ("forest", "origin")


def test_ui_theme_catalog_names_consistent_with_ui_theme_module():
    assert UI_THEMES == ("origin", "daylight", "nordic", "midnight", "forest")
    for name in UI_THEMES:
        p = palette_for(name)
        assert p["bg"] and p["accent"] and p["fg"]
