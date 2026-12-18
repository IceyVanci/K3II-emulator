# -*- coding: utf-8 -*-
"""v25.0 宿主键盘快捷键（纯逻辑，无 Tk；GFX Controls 的键盘绑定简化）。

范围：只绑定**宿主窗口功能**（抓一帧/开合面板/转宿主虚拟拨轮/恢复手册示例）；不向固件发键，
不是相机按钮/固件键位。默认键位固定（可在纯 API 层 bind 覆盖；控制窗列出说明）。

事件→和弦：ctrl_mask=0x4、shift_mask=0x1（Tk Windows 的 state；仅用于把 KeyPress 归一）。
F5 抓一帧 / F6 浮动屏幕窗 / F7 机身窗 / F8 控制窗 / [ ] 前拨轮 / , . 后拨轮 / Ctrl+R 恢复手册示例 / F9 界面配色 / F10 整理窗口 / F11 机身面。
"""

# 顺序 = 控制窗显示顺序；action/label/keysym+ctrl/shift 默认/显示串/说明
DEFAULT_ROWS = (
    ("capture", "抓一帧", "F5", False, False, "F5", "抓一帧（宿主 capture）"),
    ("toggle_float", "浮动屏幕窗", "F6", False, False, "F6", "开/关独立浮动屏幕镜像窗"),
    ("toggle_body", "机身窗", "F7", False, False, "F7", "开/关独立机身窗"),
    ("toggle_controls", "控制窗", "F8", False, False, "F8", "开/关独立控制窗"),
    ("front_ccw", "前拨轮逆一格", "bracketleft", False, False, "[", "前拨轮 -1 格（宿主拨轮）"),
    ("front_cw", "前拨轮顺一格", "bracketright", False, False, "]", "前拨轮 +1 格"),
    ("rear_ccw", "后拨轮逆一格", "comma", False, False, ",", "后拨轮 -1 格"),
    ("rear_cw", "后拨轮顺一格", "period", False, False, ".", "后拨轮 +1 格"),
    ("reset_params", "恢复手册示例", "r", True, False, "Ctrl+R", "恢复 16 项手册示例 + 拨轮目标"),
    ("cycle_ui_theme", "界面配色", "F9", False, False, "F9", "切换宿主界面配色主题（origin→daylight→nordic→midnight→forest）"),
    ("arrange_windows", "整理窗口", "F10", False, False, "F10", "重排已开独立面板（宿主窗口）"),
    ("cycle_body_face", "机身面", "F11", False, False, "F11", "循环机身窗显示面（全部/正/背/顶）"),
)
CTRL_MASK = 0x4
SHIFT_MASK = 0x1


def normalize_keysym(keysym):
    s = str(keysym or "")
    if len(s) == 1:
        return s.lower()
    return s


def make_chord(keysym, ctrl=False, shift=False):
    base = normalize_keysym(keysym)
    parts = []
    if ctrl:
        parts.append("Control")
    if shift:
        parts.append("Shift")
    parts.append(base)
    return "-".join(parts)


def chord_from_event(keysym, state=0, ctrl_mask=CTRL_MASK, shift_mask=SHIFT_MASK):
    """Tk KeyPress keysym+state → 和弦串；Ctrl+字母忽略 Shift（大小写/键盘状态），单字符小写归一。"""
    base = normalize_keysym(keysym)
    ctrl = bool(int(state or 0) & int(ctrl_mask))
    shift = bool(int(state or 0) & int(shift_mask))
    if ctrl and len(base) == 1 and base.isalpha():
        shift = False
    return make_chord(base, ctrl=ctrl, shift=shift)


class KeyBindings:
    """宿主快捷键表：chord→action；rows 供控制窗/文档显示；可 bind/reset。"""
    def __init__(self):
        self._rows = []
        for a, lab, ks, ctrl, shift, disp, desc in DEFAULT_ROWS:
            self._rows.append({"action": a, "label": lab, "keysym": ks,
                               "ctrl": ctrl, "shift": shift,
                               "chord": make_chord(ks, ctrl, shift),
                               "display": disp, "desc": desc})
        self._rebuild()

    def _rebuild(self):
        self._by_action = {r["action"]: r for r in self._rows}
        self._by_chord = {r["chord"]: r["action"] for r in self._rows}

    def rows(self):
        return tuple(dict(r) for r in self._rows)

    def actions(self):
        return tuple(r["action"] for r in self._rows)

    def binding(self, action):
        if action not in self._by_action:
            raise KeyError(action)
        return self._by_action[action]["display"]

    def chord_for_action(self, action):
        if action not in self._by_action:
            raise KeyError(action)
        return self._by_action[action]["chord"]

    def action_for_chord(self, chord):
        return self._by_chord.get(str(chord))

    def action_for(self, keysym, state=0):
        return self._by_chord.get(chord_from_event(keysym, state))

    def bind(self, action, keysym, ctrl=False, shift=False):
        """把 action 重绑到 keysym(+ctrl/shift)。chord 被其它 action 占用抛 ValueError；未知 action KeyError。"""
        if action not in self._by_action:
            raise KeyError(action)
        new_chord = make_chord(keysym, ctrl, shift)
        owner = self._by_chord.get(new_chord)
        if owner is not None and owner != action:
            raise ValueError("chord %r 已绑定到 %s" % (new_chord, owner))
        row = self._by_action[action]
        k = normalize_keysym(keysym)
        row["keysym"] = k
        row["ctrl"] = bool(ctrl)
        row["shift"] = bool(shift)
        row["chord"] = new_chord
        parts = []
        if ctrl:
            parts.append("Ctrl")
        if shift:
            parts.append("Shift")
        if len(k) > 1:
            parts.append(k)
        elif k.isalpha() and (ctrl or shift):
            parts.append(k.upper())
        else:
            parts.append(k)
        row["display"] = "+".join(parts)
        self._rebuild()
        return True

    def reset(self):
        self._rows = []
        for a, lab, ks, ctrl, shift, disp, desc in DEFAULT_ROWS:
            self._rows.append({"action": a, "label": lab, "keysym": ks,
                               "ctrl": ctrl, "shift": shift,
                               "chord": make_chord(ks, ctrl, shift),
                               "display": disp, "desc": desc})
        self._rebuild()
        return True

    def shortcut_hint(self):
        return "快捷键（宿主）：" + " · ".join("%s %s" % (r["display"], r["label"]) for r in self._rows)

    def compact_hint(self):
        """控制窗用的紧凑快捷键行（避免 11 项全称折成多行把窗口撑高；完整表见 shortcut_hint）。"""
        return ("快捷键（宿主）：F5 抓帧 · F6 浮屏 · F7 机身 · F8 控制 · F9 配色 · F10 整理 · F11 机身面 · "
                "[ ] 前拨轮 · , . 后拨轮 · Ctrl+R 恢复")
