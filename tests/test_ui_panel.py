# -*- coding: utf-8 -*-
"""肩屏内容层（k3ii/ui/panel.py）的单测：纯函数，不需要模拟器与 Tk。"""

from k3ii.ui.panel import LABEL, MAX_CHARS, shoulder_layout, shoulder_lines


def test_label_states_it_is_host_drawn():
    assert "宿主绘制" in LABEL
    assert "固件" in LABEL


def test_lines_use_real_state_only():
    lines = shoulder_lines({"ticks": 11410, "frames": 1, "keys": "clean"})
    assert lines[0].endswith("11410")
    assert lines[1] == "F 1"
    assert lines[2] == "K CLEAN"


def test_dirty_keys_visible():
    assert shoulder_lines({"ticks": 1, "frames": 0, "keys": "dirty"})[2] == "K DIRTY"


def test_firmware_tick_field_wins_over_host_counter():
    "R03：有固件 tick 字段（0x403081E0）时优先显示它；没有才退回宿主计数器。"
    assert shoulder_lines({"ticks": 99, "fw_tick": 42})[0] == "T 42"
    assert shoulder_lines({"ticks": 99})[0] == "T 99"


def test_missing_state_degrades_to_dash():
    lines = shoulder_lines({})
    assert all("-" in ln for ln in lines)
    assert len(lines) == 3


def test_long_numbers_keep_low_digits():
    lines = shoulder_lines({"ticks": 123456789012, "frames": 3, "keys": "clean"})
    value = lines[0].split(" ")[1]
    assert len(value) <= MAX_CHARS
    assert value == "456789012"[-MAX_CHARS:], "超长数字应保留低位，而不是截掉有效信息"


def test_no_fabricated_camera_values():
    "肩屏只许出现 T/F/K 前缀——不许编 ISO、快门、光圈这类模拟器没有来源的参数。"
    lines = shoulder_lines({"ticks": 1, "frames": 2, "keys": "clean"})
    prefixes = {ln.split(" ")[0] for ln in lines}
    assert prefixes == {"T", "F", "K"}
    joined = " ".join(lines).upper()
    for forbidden in ("ISO", "F/", "1/", "MM", "EV"):
        assert forbidden not in joined, forbidden


def test_layout_puts_every_line_inside_rect():
    rect = (242, 20, 92, 40)
    placed = shoulder_layout(rect, ("T 1", "F 2", "K CLEAN"))
    assert len(placed) == 3
    for text, x, y in placed:
        assert rect[0] <= x <= rect[0] + rect[2]
        assert rect[1] <= y <= rect[1] + rect[3]


def test_layout_survives_empty_lines():
    placed = shoulder_layout((0, 0, 10, 10), ())
    assert placed == []

# ---- 快门联动（C2-3）-------------------------------------------------
def test_shot_replaces_third_line():
    lines = shoulder_lines({"ticks": 7, "frames": 1, "keys": "clean"}, shot=3)
    assert lines[0].startswith("T ") and lines[1] == "F 1"
    assert lines[2] == "S 3"


def test_shot_line_respects_max_lines():
    two = shoulder_lines({"ticks": 1, "frames": 3}, max_lines=2, shot=12)
    assert len(two) == 2 and two[1] == "S 12", "两行时快门行必须可见（顶掉 F 行）"
    one = shoulder_lines({"ticks": 1}, max_lines=1, shot=12)
    assert one == ("S 12",)


def test_shot_value_truncated_like_other_numbers():
    line = shoulder_lines({"ticks": 1}, shot=123456789012)[2]
    assert len(line.split(" ")[1]) <= MAX_CHARS
