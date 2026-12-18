# -*- coding: utf-8 -*-
"""v24.0：独立窗口状态 WindowLayout + 排布几何（纯逻辑，无 Tk）。"""

import pytest

from k3ii.ui.window_layout import (SCALES, WINDOW_BASE_SIZES, WINDOW_DEFAULT_OPEN,
                                   WINDOW_DEFAULT_PINNED, WINDOW_DEFAULT_SCALE,
                                   WINDOW_LABELS, WINDOW_ORDER, WindowLayout,
                                   arrange_positions, overlapping_pairs, panel_base_size)


def test_window_layout_defaults_rows_and_snapshot():
    assert WINDOW_ORDER == ("float", "body", "controls")
    assert WINDOW_LABELS == {"float": "浮动屏幕", "body": "机身窗", "controls": "控制窗"}
    assert WINDOW_DEFAULT_OPEN == {"float": False, "body": False, "controls": False}
    assert WINDOW_DEFAULT_PINNED == {"float": False, "body": False, "controls": False}
    assert WINDOW_DEFAULT_SCALE == {"float": 1, "body": 1, "controls": 1}
    assert SCALES == (1, 2)
    wl = WindowLayout()
    assert wl.open_ids() == () and all(not wl.is_open(k) for k in WINDOW_ORDER)
    rows = wl.rows()
    assert tuple(r["id"] for r in rows) == WINDOW_ORDER
    assert all(r["open"] is False and r["pinned"] is False and r["scale"] == 1 for r in rows)
    assert rows[0]["label"] == "浮动屏幕" and rows[0]["base_size"] == (480, 320)
    assert rows[1]["base_size"] == (640, 210) and rows[2]["base_size"] == (520, 600)
    assert wl.snapshot() == {"open": [], "pinned": {"float": False, "body": False, "controls": False},
                             "scale": {"float": 1, "body": 1, "controls": 1}}


def test_window_layout_open_close_toggle_and_ids():
    wl = WindowLayout()
    assert wl.open("float") is True and wl.is_open("float") is True
    assert wl.open("float") is False
    assert wl.open_ids() == ("float",)
    assert wl.open("controls") is True and wl.open_ids() == ("float", "controls")
    assert wl.close("float") is True and wl.is_open("float") is False
    assert wl.close("float") is False and wl.open_ids() == ("controls",)
    assert wl.toggle("body") is True and wl.is_open("body") is True
    assert wl.open_ids() == ("body", "controls")
    assert wl.toggle("body") is False and wl.is_open("body") is False
    for bad in ("nope", "top", "", None):
        with pytest.raises(KeyError):
            wl.is_open(bad)
        with pytest.raises(KeyError):
            wl.toggle(bad)


def test_window_layout_pin_and_scale_rules():
    wl = WindowLayout()
    assert wl.is_pinned("float") is False
    assert wl.toggle_pin("float") is True and wl.is_pinned("float") is True
    assert wl.toggle_pin("float") is False
    assert wl.set_pinned("body", True) is True and wl.is_pinned("body") is True
    assert wl.set_pinned("body", True) is False
    assert wl.scale("float") == 1
    assert wl.set_scale("float", 2) is True and wl.scale("float") == 2
    assert wl.set_scale("float", 2) is False
    assert wl.cycle_scale("float") == 1 and wl.cycle_scale("float") == 2
    assert wl.set_scale("float", 1) is True
    # 状态独立：f/body/controls 互不影响
    assert wl.is_pinned("controls") is False and wl.scale("body") == 1
    with pytest.raises(ValueError):
        wl.set_scale("float", 3)
    with pytest.raises(ValueError):
        wl.set_scale("float", 0)
    with pytest.raises(KeyError):
        wl.toggle_pin("nope")
    with pytest.raises(KeyError):
        wl.scale("nope")


def test_window_layout_constructor_overrides_and_snapshot():
    wl = WindowLayout(opened={"float": True, "controls": True}, pinned={"float": True},
                      scales={"float": 2})
    assert wl.open_ids() == ("float", "controls")
    assert wl.is_pinned("float") is True and wl.scale("float") == 2
    assert wl.snapshot() == {"open": ["float", "controls"],
                             "pinned": {"float": True, "body": False, "controls": False},
                             "scale": {"float": 2, "body": 1, "controls": 1}}
    with pytest.raises(KeyError):
        WindowLayout(opened={"nope": True})
    with pytest.raises(ValueError):
        WindowLayout(scales={"float": 4})


def test_panel_base_size_scale_rules():
    assert panel_base_size("float") == (480, 320)
    assert panel_base_size("float", 2) == (960, 640)
    assert panel_base_size("body") == (640, 210)
    assert panel_base_size("controls", 1) == (520, 600)
    assert WINDOW_BASE_SIZES["float"] == (480, 320)
    with pytest.raises(ValueError):
        panel_base_size("float", 3)
    with pytest.raises(KeyError):
        panel_base_size("nope")


def test_arrange_right_column_no_overlap_and_bottom_clamp():
    screen = (2560, 1440)
    items = [("float", 480, 370), ("body", 640, 250), ("controls", 520, 640)]
    pos = arrange_positions((293, 234, 800, 1199), items, screen=screen)
    assert set(pos) == {"float", "body", "controls"}
    assert pos["float"][0] == pos["body"][0] == pos["controls"][0] == 293 + 800 + 12
    # 总高 370+12+250+12+640=1284 <= 1424，但主窗 y=234 起会超 1440 → 整列上移到 y=148（1440-8-1284）。
    assert pos["float"] == (1105, 148)
    assert pos["body"][1] == 148 + 370 + 12
    assert pos["controls"][1] == 148 + 370 + 12 + 250 + 12
    assert overlapping_pairs(pos, items) == []
    for wid, w, h in items:
        x, y = pos[wid]
        assert 8 <= x and x + w <= 2560 - 8 and 8 <= y and y + h <= 1440 - 8
    # 主窗靠下：整列上移到仍能放下的 y（max(8, sh-margin-total_h)）。
    items2 = [("float", 480, 370), ("body", 640, 250)]
    pos2 = arrange_positions((100, 1200, 800, 200), items2, screen=screen)
    total = 370 + 12 + 250
    assert pos2["float"][1] == max(8, 1440 - 8 - total) == 800
    assert pos2["body"][1] == 800 + 382 and overlapping_pairs(pos2, items2) == []


def test_arrange_left_column_when_right_does_not_fit():
    screen = (2560, 1440)
    items = [("float", 480, 370)]
    pos = arrange_positions((2000, 100, 400, 800), items, screen=screen)
    assert pos == {"float": (2000 - 12 - 480, 100)} == {"float": (1508, 100)}
    assert overlapping_pairs(pos, items) == []
    # 右侧一列总高放不下、下方一排上移又会压主窗 → 走小屏兜底（从左上角排），仍不重叠、非负。
    tall = [("float", 480, 800), ("body", 640, 700)]
    pos2 = arrange_positions((2000, 100, 400, 800), tall, screen=screen)
    assert pos2["float"] == (8, 8) and pos2["body"] == (500, 8)
    assert overlapping_pairs(pos2, tall) == []
    assert all(x >= 0 and y >= 0 for x, y in pos2.values())


def test_arrange_below_row_and_small_screen_fallback():
    items = [("float", 480, 370), ("body", 640, 250)]
    # 较高屏：右列/左列都放不下 → 下方一排 y=662 正好放得下且不压主窗。
    pos = arrange_positions((50, 50, 700, 600), items, screen=(1200, 1400))
    assert pos["float"] == (50, 662)
    assert pos["body"] == (50 + 480 + 12, 662)
    assert overlapping_pairs(pos, items) == []
    # 矮屏：下方一排若上移到 422 会压住主窗 → 放弃，走兜底从左上角排（8,8）/（500,8）。
    low = arrange_positions((50, 50, 700, 600), items, screen=(1200, 800))
    assert low["float"] == (8, 8) and low["body"] == (8 + 480 + 12, 8)
    assert overlapping_pairs(low, items) == []
    # 极小屏：所有策略放不下 → 兜底逐行排，仍确定、不重叠、非负。
    tiny_screen = (400, 300)
    tiny_items = [("float", 480, 370), ("body", 100, 80)]
    p1 = arrange_positions((0, 0, 320, 200), tiny_items, screen=tiny_screen)
    p2 = arrange_positions((0, 0, 320, 200), tiny_items, screen=tiny_screen)
    assert p1 == p2 and set(p1) == {"float", "body"}
    assert all(x >= 0 and y >= 0 for x, y in p1.values())
    assert overlapping_pairs(p1, tiny_items) == []
    assert arrange_positions((0, 0, 100, 100), [], screen=(800, 600)) == {}


def test_arrange_stable_and_order_independent_sets():
    items_a = [("float", 480, 370), ("body", 640, 250), ("controls", 520, 640)]
    p1 = arrange_positions((100, 100, 800, 900), items_a, screen=(2560, 1440))
    p2 = arrange_positions((100, 100, 800, 900), items_a, screen=(2560, 1440))
    assert p1 == p2
    # 只开 float/body：位置与全开时前两项一致（右列）且无重叠
    p3 = arrange_positions((100, 100, 800, 900), items_a[:2], screen=(2560, 1440))
    assert p3["float"] == p1["float"] and p3["body"] == p1["body"]
    # overlapping_pairs 诊断本身：手工叠两个框能报出来。
    fake_sizes = [("a", 100, 100), ("b", 100, 100), ("c", 50, 50)]
    assert overlapping_pairs({"a": (0, 0), "b": (50, 50), "c": (200, 0)}, fake_sizes) == [("a", "b")]
    assert overlapping_pairs({"a": (0, 0), "b": (100, 0)}, fake_sizes) == []   # 边缘相接不算重叠
