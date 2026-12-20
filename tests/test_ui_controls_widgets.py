# -*- coding: utf-8 -*-
"""v25.0：控制窗纯几何/选项（模式拨盘命中；曝光/对焦值）。"""

import math

import pytest

from k3ii.ui.controls_widgets import (DIAL_CENTER, DIAL_HIT_INNER, DIAL_HIT_OUTER,
                                      DIAL_LABEL_RADIUS, DIAL_SIZE, EXPOSURE_MODES,
                                      FOCUS_MODES, focus_index, mode_dial_hit,
                                      mode_dial_positions, mode_index)
from k3ii.ui.hostparams import PARAM_SPECS


def test_modes_focus_and_indices_match_catalog():
    assert EXPOSURE_MODES == tuple(PARAM_SPECS["exposure_mode"]["values"])
    assert EXPOSURE_MODES == ("P", "Sv", "Tv", "Av", "TAv", "M", "B", "X")
    assert FOCUS_MODES == tuple(PARAM_SPECS["focus"]["values"]) == ("AF.S", "AF.C", "MF")
    for i, v in enumerate(EXPOSURE_MODES):
        assert mode_index(v) == i
    for i, v in enumerate(FOCUS_MODES):
        assert focus_index(v) == i
    assert mode_index("NOPE") is None and focus_index("nope") is None and mode_index(None) is None
    assert DIAL_SIZE == (240, 240) and DIAL_CENTER == (120, 120)
    assert DIAL_HIT_INNER == 42 and DIAL_HIT_OUTER == 104 and DIAL_LABEL_RADIUS == 80


def test_mode_dial_positions_angles():
    pos = mode_dial_positions()
    assert len(pos) == 8 and tuple(p[0] for p in pos) == EXPOSURE_MODES
    # i=0 正上；i=2 正右；i=4 正下；i=6 正左
    assert pos[0][1:] == pytest.approx((120, 40, -90.0))
    assert pos[2][1:] == pytest.approx((200, 120, 0.0))
    assert pos[4][1:] == pytest.approx((120, 200, 90.0))
    assert pos[6][1:] == pytest.approx((40, 120, 180.0))
    for i, label, x, y, ang in [(i, *p) for i, p in enumerate(pos)]:
        assert label == EXPOSURE_MODES[i]
        assert math.hypot(x - 120, y - 120) == pytest.approx(DIAL_LABEL_RADIUS)
    # 自定义中心/半径/count
    p2 = mode_dial_positions(cx=0, cy=0, radius=10, count=4)
    assert len(p2) == 4 and p2[0][:3] == ("P", pytest.approx(0), pytest.approx(-10))
    assert p2[1][0] == "Sv" and p2[1][1] == pytest.approx(10) and p2[1][2] == pytest.approx(0)


def test_mode_dial_hit_each_label_and_boundaries():
    pos = mode_dial_positions()
    for i, (label, x, y, ang) in enumerate(pos):
        assert mode_dial_hit(x, y) == i, (i, label)
        # 同一角度但不同半径（(inner+outer)/2）也应命中同一槽。
        rad = math.radians(ang)
        cx = 120 + 70 * math.cos(rad); cy = 120 + 70 * math.sin(rad)
        assert mode_dial_hit(cx, cy) == i
    # 中心/环带外/太远 → None；边界：内半径-1、外半径+1 不命中；内/外边界本身命中。
    assert mode_dial_hit(120, 120) is None
    assert mode_dial_hit(120, 120 + DIAL_HIT_OUTER + 1) is None
    assert mode_dial_hit(120, 120 - DIAL_HIT_INNER + 1) is None
    assert mode_dial_hit(120, 120 + DIAL_HIT_INNER) == 4      # 正下 = TAv
    assert mode_dial_hit(120, 120 - DIAL_HIT_OUTER) == 0      # 正上 = P
    assert mode_dial_hit(120, 120 - DIAL_HIT_OUTER - 1) is None
    # 角度边界：正右（0°）→ 索引 2（Tv）；正左（180°）→ 6（B）
    assert mode_dial_hit(220, 120) == 2 and mode_dial_hit(20, 120) == 6
    # 半径刚好在环内但方向在槽之间（22.5° 是第0/1槽边界；取 22° 应命中 0 槽，取 23° 命中 1 槽）。
    for ang, want in ((22.0, 0), (23.0, 1), (67.0, 1), (68.0, 2)):
        rad = math.radians(ang)
        x = 120 + 70 * math.sin(rad); y = 120 - 70 * math.cos(rad)
        assert mode_dial_hit(x, y) == want, (ang, want)
    assert mode_dial_hit(120, 40, count=0) is None

def test_controls_summary_pure():
    from k3ii.ui.controls_panel import controls_summary
    s = controls_summary("P", "AF.S", "快门速度", "光圈")
    assert s == "当前：P · AF.S · 前→快门速度 / 后→光圈（宿主演示）"
    assert "宿主演示" in s
    s2 = controls_summary("Tv", "MF", "快门速度", "（未指派）")
    assert "Tv" in s2 and "MF" in s2 and "（未指派）" in s2

