# -*- coding: utf-8 -*-
"""v25.0：宿主键盘快捷键（纯逻辑 + TkApp 分发接线，无 Tk 根）。"""

from types import SimpleNamespace

import pytest

from k3ii.ui.keybindings import (CTRL_MASK, DEFAULT_ROWS, SHIFT_MASK, KeyBindings,
                                 chord_from_event, make_chord, normalize_keysym)


def test_default_rows_actions_chords_and_display():
    kb = KeyBindings()
    rows = kb.rows()
    assert [r["action"] for r in rows] == [r[0] for r in DEFAULT_ROWS]
    assert len(rows) == len(DEFAULT_ROWS) == 12
    assert kb.actions() == tuple(r[0] for r in DEFAULT_ROWS)
    assert len({r["chord"] for r in rows}) == 12
    by = {r["action"]: r for r in rows}
    assert by["capture"]["display"] == "F5" and by["capture"]["chord"] == "F5"
    assert by["toggle_float"]["display"] == "F6" and by["toggle_body"]["display"] == "F7"
    assert by["toggle_controls"]["display"] == "F8"
    assert by["front_ccw"]["display"] == "[" and by["front_ccw"]["chord"] == "bracketleft"
    assert by["front_cw"]["display"] == "]" and by["front_cw"]["chord"] == "bracketright"
    assert by["rear_ccw"]["display"] == "," and by["rear_ccw"]["chord"] == "comma"
    assert by["rear_cw"]["display"] == "." and by["rear_cw"]["chord"] == "period"
    assert by["reset_params"]["display"] == "Ctrl+R" and by["reset_params"]["chord"] == "Control-r"
    assert by["cycle_ui_theme"]["display"] == "F9" and by["cycle_ui_theme"]["chord"] == "F9"
    assert by["arrange_windows"]["display"] == "F10" and by["arrange_windows"]["chord"] == "F10"
    assert by["cycle_ui_theme"]["label"] == "界面配色" and by["arrange_windows"]["label"] == "整理窗口"
    assert "forest" in by["cycle_ui_theme"]["desc"] and "midnight" in by["cycle_ui_theme"]["desc"]
    assert by["cycle_body_face"]["display"] == "F11" and by["cycle_body_face"]["chord"] == "F11"
    assert by["cycle_body_face"]["label"] == "机身面"
    # rows 返回副本，改它不影响表
    rows[0]["display"] = "XXX"
    assert kb.rows()[0]["display"] == "F5"


def test_chord_from_event_and_normalize():
    assert normalize_keysym("F5") == "F5" and normalize_keysym("R") == "r" and normalize_keysym("bracketleft") == "bracketleft"
    assert chord_from_event("F5", 0) == "F5"
    assert chord_from_event("bracketleft", 0) == "bracketleft"
    assert chord_from_event("comma", 0) == "comma" and chord_from_event("period", 0) == "period"
    assert chord_from_event("r", CTRL_MASK) == "Control-r"
    assert chord_from_event("R", CTRL_MASK) == "Control-r"
    assert chord_from_event("r", CTRL_MASK | SHIFT_MASK) == "Control-r"   # Ctrl+字母忽略 Shift
    assert chord_from_event("F5", SHIFT_MASK) == "Shift-F5"
    assert chord_from_event("bracketleft", SHIFT_MASK) == "Shift-bracketleft"
    assert chord_from_event("r", 0) == "r"
    assert make_chord("R", ctrl=True) == "Control-r" and make_chord("F7") == "F7"


def test_action_for_matches_default_shortcuts():
    kb = KeyBindings()
    assert kb.action_for("F5", 0) == "capture"
    assert kb.action_for("F6", 0) == "toggle_float"
    assert kb.action_for("F7", 0) == "toggle_body"
    assert kb.action_for("F8", 0) == "toggle_controls"
    assert kb.action_for("bracketleft", 0) == "front_ccw"
    assert kb.action_for("bracketright", 0) == "front_cw"
    assert kb.action_for("comma", 0) == "rear_ccw"
    assert kb.action_for("period", 0) == "rear_cw"
    assert kb.action_for("r", CTRL_MASK) == "reset_params"
    assert kb.action_for("R", CTRL_MASK | SHIFT_MASK) == "reset_params"
    assert kb.action_for("F9", 0) == "cycle_ui_theme"
    assert kb.action_for("F10", 0) == "arrange_windows"
    assert kb.action_for("F11", 0) == "cycle_body_face"
    # 未绑定/修饰不符不触发。
    assert kb.action_for("r", 0) is None
    assert kb.action_for("F6", SHIFT_MASK) is None
    assert kb.action_for("F9", SHIFT_MASK) is None and kb.action_for("F10", CTRL_MASK) is None
    assert kb.action_for("F11", CTRL_MASK) is None and kb.action_for("F12", 0) is None
    assert kb.action_for("a", 0) is None and kb.action_for("", 0) is None
    assert kb.action_for_chord("F5") == "capture" and kb.action_for_chord("nope") is None
    assert kb.binding("capture") == "F5" and kb.chord_for_action("reset_params") == "Control-r"
    with pytest.raises(KeyError):
        kb.binding("nope")


def test_bind_reset_conflicts_and_hint():
    kb = KeyBindings()
    assert kb.bind("capture", "g") is True
    assert kb.action_for("g", 0) == "capture" and kb.action_for("F5", 0) is None
    assert kb.binding("capture") == "g" and kb.chord_for_action("capture") == "g"
    assert kb.bind("reset_params", "g", ctrl=True) is True
    assert kb.binding("reset_params") == "Ctrl+G" and kb.action_for("g", CTRL_MASK) == "reset_params"
    assert kb.action_for("g", 0) == "capture"
    # 与新 chord 冲突 → ValueError；与自身同 chord → 允许（幂等）。
    with pytest.raises(ValueError):
        kb.bind("toggle_body", "g")
    with pytest.raises(ValueError):
        kb.bind("front_cw", "F6")
    with pytest.raises(KeyError):
        kb.bind("nope", "z")
    assert kb.bind("capture", "g") is True
    hint = kb.shortcut_hint()
    assert hint.startswith("快捷键（宿主）：")
    assert "g 抓一帧" in hint and "Ctrl+G 恢复手册示例" in hint and "F6 浮动屏幕窗" in hint
    assert "F9 界面配色" in hint and "F10 整理窗口" in hint and "F11 机身面" in hint
    ch = kb.compact_hint()
    assert ch.startswith("快捷键（宿主）：")
    for tok in ("F5 抓帧", "F6 浮屏", "F7 机身", "F8 控制", "[ ] 前拨轮", ", . 后拨轮", "Ctrl+R 恢复", "F9 配色", "F10 整理", "F11 机身面"):
        assert tok in ch, tok
    assert "F9 界面配色" not in ch        # 紧凑版（控制窗单行/双行提示用）
    assert "F10 整理窗口" in hint           # 完整版
    assert kb.reset() is True
    assert kb.action_for("F5", 0) == "capture" and kb.action_for("g", 0) is None
    assert kb.binding("reset_params") == "Ctrl+R"
    assert kb.action_for("r", CTRL_MASK) == "reset_params"


def test_tkapp_keypress_dispatch_without_tk():
    from k3ii.ui.app import TkApp
    app = TkApp.__new__(TkApp)
    app.keybindings = KeyBindings()
    calls = []
    app.capture = lambda clean=True: calls.append(("capture", clean))
    app.toggle_panel = lambda key: calls.append(("toggle", key)) or True
    app._turn_dial = lambda dial, delta: calls.append(("turn", dial, delta)) or True
    app._reset_host_params = lambda: calls.append(("reset",)) or True
    app.cycle_ui_theme = lambda step=1: calls.append(("ui_theme", step)) or "daylight"
    app.arrange_windows = lambda: calls.append(("arrange",)) or {}
    app._cycle_body_face = lambda step=1: calls.append(("body_face", step)) or "front"

    def press(ksym, state=0):
        return app._on_keypress(SimpleNamespace(keysym=ksym, state=state))

    assert press("F5") is True and calls[-1] == ("capture", False)
    assert press("F6") is True and calls[-1] == ("toggle", "float")
    assert press("F7") is True and calls[-1] == ("toggle", "body")
    assert press("F8") is True and calls[-1] == ("toggle", "controls")
    assert press("bracketleft") is True and calls[-1] == ("turn", "front", -1)
    assert press("bracketright") is True and calls[-1] == ("turn", "front", 1)
    assert press("comma") is True and calls[-1] == ("turn", "rear", -1)
    assert press("period") is True and calls[-1] == ("turn", "rear", 1)
    assert press("r", CTRL_MASK) is True and calls[-1] == ("reset",)
    assert press("F9") is True and calls[-1] == ("ui_theme", 1)
    assert press("F10") is True and calls[-1] == ("arrange",)
    assert press("F11") is True and calls[-1] == ("body_face", 1)
    n = len(calls)
    assert press("x") is None and press("F5", SHIFT_MASK) is None and len(calls) == n
    assert press("r", 0) is None and len(calls) == n
    # 重绑后旧键失效、新键分发。
    assert app.keybindings.bind("capture", "g") is True
    assert press("g") is True and calls[-1] == ("capture", False)
    n = len(calls)
    assert press("F5") is None and len(calls) == n
