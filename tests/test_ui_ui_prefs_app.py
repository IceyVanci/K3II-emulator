# -*- coding: utf-8 -*-
"""v28.0：TkApp 窗口偏好接线（不建 Tk：snapshot/_save_ui_prefs/run_ui 静态）。"""

import pathlib

from k3ii.ui.app import TkApp
from k3ii.ui.ui_prefs import default_prefs, load_prefs
from k3ii.ui.window_layout import WindowLayout


def _fresh_app(path=None):
    app = TkApp.__new__(TkApp)
    app.window_layout = WindowLayout()
    app.ui_theme = "origin"
    app.body_theme = "dark"
    app.body_face = "all"
    app.auto_arrange = True
    app._window_positions = {}
    app.ui_prefs_path = path
    app._restoring_prefs = False
    app.ui_prefs_warnings = []
    return app


def test_snapshot_default_and_mutations():
    app = _fresh_app()
    snap = app.ui_prefs_snapshot()
    assert snap == default_prefs()
    app.window_layout = WindowLayout(opened={"float": True, "body": True}, pinned={"float": True},
                                     scales={"float": 2})
    app.window_layout.open("controls")
    app.ui_theme = "nordic"
    app.body_theme = "studio"
    app.body_face = "back"
    app.auto_arrange = False
    app._window_positions = {"float": [120, 240]}
    snap = app.ui_prefs_snapshot()
    assert snap == {
        "version": 1, "ui_theme": "nordic", "body_theme": "studio", "body_face": "back", "auto_arrange": False,
        "positions": {"float": [120, 240]},
        "panels": {"float": {"open": True, "pinned": True, "scale": 2},
                   "body": {"open": True}, "controls": {"open": True}},
    }
    # 关闭/缩放变化后快照随之变化（不缓存在别处）
    app.window_layout.close("body"); app.window_layout.set_scale("float", 1); app.window_layout.toggle_pin("float")
    snap2 = app.ui_prefs_snapshot()
    assert snap2["panels"]["float"] == {"open": True, "pinned": False, "scale": 1}
    assert snap2["panels"]["body"]["open"] is False and snap2["panels"]["controls"]["open"] is True


def test_save_ui_prefs_only_with_path_and_writes_roundtrip(tmp_path):
    # 无路径：不写任何文件，返回 False
    app = _fresh_app(None)
    assert app._save_ui_prefs() is False
    app.ui_prefs_path = ""
    assert app._save_ui_prefs() is False
    assert list(tmp_path.iterdir()) == []
    # 有路径：写规范 JSON，可 roundtrip；不生成 .tmp
    target = tmp_path / "sub" / "ui_prefs.json"
    app.ui_prefs_path = str(target)
    app.window_layout.open("float"); app.window_layout.open("controls")
    app.window_layout.set_scale("float", 2); app.window_layout.toggle_pin("float")
    app.ui_theme = "daylight"; app.body_theme = "studio"; app.body_face = "top"; app.auto_arrange = False
    app._window_positions = {"body": [600, 300]}
    assert app._save_ui_prefs() is True
    assert target.exists() and not target.with_name(target.name + ".tmp").exists()
    prefs, warns, loaded = load_prefs(target)
    assert loaded is True and warns == []
    assert prefs == app.ui_prefs_snapshot()
    assert prefs["ui_theme"] == "daylight" and prefs["body_theme"] == "studio" and prefs["body_face"] == "top"
    assert prefs["auto_arrange"] is False and prefs["positions"] == {"body": [600, 300]}
    assert prefs["panels"]["float"] == {"open": True, "pinned": True, "scale": 2}
    assert prefs["panels"]["body"]["open"] is False and prefs["panels"]["controls"]["open"] is True
    # 恢复启动中（_restoring_prefs=True）不重复写文件；之后变化再写时恢复
    target2 = tmp_path / "restore.json"
    app.ui_prefs_path = str(target2); app._restoring_prefs = True
    assert app._save_ui_prefs() is False and not target2.exists()
    app._restoring_prefs = False
    assert app._save_ui_prefs() is True and target2.exists()
    # 写失败（父路径是文件）不抛异常、返回 False
    blocker = tmp_path / "blocker"; blocker.write_text("x", encoding="utf-8")
    app.ui_prefs_path = str(blocker / "prefs.json")
    assert app._save_ui_prefs() is False
    # 非法 snapshot 值由 save_prefs 清洗并记录 warnings；不抛
    app.ui_prefs_path = str(tmp_path / "sanitized.json")
    app.ui_theme = "not-a-theme"
    assert app._save_ui_prefs() is True
    assert app.ui_prefs_warnings, "应记录 sanitize 警告"
    clean, w, loaded = load_prefs(tmp_path / "sanitized.json")
    assert loaded is True and clean["ui_theme"] == "origin" and w == []
    assert clean["body_theme"] == "studio" and clean["panels"]["float"]["scale"] == 2


def test_run_ui_prefs_flag_and_wiring_text():
    root = pathlib.Path(__file__).resolve().parents[1]
    text = (root / "run_ui.py").read_text(encoding="utf-8")
    assert "--prefs-file" in text and "ui_prefs_path=getattr(args, \"prefs_file\", None)" in text
    assert "宿主窗口偏好" in text and "只存宿主 UI 状态" in text and "默认不落盘" in text
    # 既有 --ui-theme / --controls-window 文案不得被覆盖
    assert "--ui-theme" in text and "daylight" in text and "--controls-window" in text
    assert "ui_theme=getattr(args, \"ui_theme\", \"origin\")" in text

def test_cycle_body_face_without_tk_and_panel():
    app = _fresh_app()
    app._panels = {}
    app._statuses = []
    app._set_status = lambda text, sticky=0.0: app._statuses.append(text)
    # 无机身窗：改 app.body_face（all→front→back→top→all 环绕）并提示 F7；保存调用安全 no-op。
    assert app._cycle_body_face(1) == "front" and app.body_face == "front"
    assert "机身窗未开" in app._statuses[-1] and "F7" in app._statuses[-1]
    assert app._cycle_body_face(1) == "back" and app.body_face == "back"
    assert app._cycle_body_face(-1) == "front" and app.body_face == "front"
    assert app._cycle_body_face(3) == "all" and app.body_face == "all"
    # 有机身窗：交给 panel.cycle_face（实际重画/重排/保存由 panel 负责）。
    class _P:
        def __init__(self): self.calls = []
        def cycle_face(self, step=1):
            self.calls.append(step); return "back"
    p = _P(); app._panels = {"body": p}
    app.window_layout.open("body")      # v32：必须 window_layout 真的开着才走 panel.cycle_face
    assert app._cycle_body_face(1) == "back" and p.calls == [1]
    # 面名异常时 fallback（不抛）——仅兜底（无面板存储路径）。
    app._panels = {}
    app.body_face = "garbage"
    assert app._cycle_body_face(1) == "front" and app.body_face == "front"

def test_remember_window_positions_reads_rootxy_and_saves(tmp_path):
    class _Top:
        def __init__(self, x, y): self.x = x; self.y = y
        def winfo_rootx(self): return self.x
        def winfo_rooty(self): return self.y
    class _P:
        def __init__(self, x, y, visible=True): self.top = _Top(x, y); self.visible = visible
    app = _fresh_app(str(tmp_path / "prefs.json"))
    app._panels = {"float": _P(120, 240), "body": _P(600, 300, False), "controls": _P(900, 500)}
    app._statuses = []
    app._set_status = lambda text, sticky=0.0: app._statuses.append(text)
    app._refresh_controls_panel = lambda: None
    app._window_positions = {"body": [600, 300]}      # 上次记住、当前不可见：合并保留（addendum Minor B）
    out = app.remember_window_positions()
    assert out == {"float": [120, 240], "controls": [900, 500]}
    assert app._window_positions == {"body": [600, 300], "float": [120, 240], "controls": [900, 500]}
    prefs, warns, loaded = load_prefs(tmp_path / "prefs.json")
    assert loaded is True and warns == [] and prefs["positions"] == app._window_positions
    assert "已记住窗口位置：2 个面板" in app._statuses[-1] and "写入偏好" in app._statuses[-1]
    # 全部隐藏 → 不改旧值、返回 {}、提示。
    for p in app._panels.values(): p.visible = False
    before = dict(app._window_positions)
    assert app.remember_window_positions() == {} and app._window_positions == before
    assert "没有可见的已开面板" in app._statuses[-1]
    # 无 --prefs-file（写不落盘）→ 准确文案『仅本次会话…未配置/写入失败，重启不恢复』（addendum Minor A）。
    app2 = _fresh_app(None)
    app2._panels = {"float": _P(250, 260)}
    app2._statuses = []
    app2._set_status = lambda text, sticky=0.0: app2._statuses.append(text)
    app2._refresh_controls_panel = lambda: None
    assert app2.remember_window_positions() == {"float": [250, 260]}
    assert app2._window_positions == {"float": [250, 260]}
    assert "仅本次会话" in app2._statuses[-1] and "未配置 --prefs-file" in app2._statuses[-1]
    assert "写入偏好" not in app2._statuses[-1] and "重启不恢复" in app2._statuses[-1]
