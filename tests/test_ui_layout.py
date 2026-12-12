# -*- coding: utf-8 -*-
"""UI 布局纯函数的单测（不依赖 Tk、不依赖镜像）。"""

import pytest

from k3ii.ui.layout import (clamp, fit_inside, format_status, grid_rects,
                            integer_scale)


def test_fit_inside_keeps_aspect_when_oversized():
    w, h = fit_inside(8192, 256, 640, 480)
    assert w <= 640 and h <= 480
    assert abs((w / float(h)) - (8192 / 256.0)) < 0.5      # 比例误差 < 1 像素


def test_fit_inside_does_not_upscale():
    assert fit_inside(64, 32, 640, 480) == (64, 32)


def test_fit_inside_rejects_bad_source():
    for bad in ((0, 10), (10, 0), (-1, 10)):
        with pytest.raises(ValueError):
            fit_inside(bad[0], bad[1], 100, 100)


def test_fit_inside_tiny_box_returns_at_least_one_pixel():
    assert fit_inside(1000, 1000, 0, 0) == (1, 1)
    w, h = fit_inside(1000, 1000, 1, 1)
    assert w >= 1 and h >= 1


def test_integer_scale():
    assert integer_scale(8192, 256, 640, 480) == 1
    assert integer_scale(64, 32, 640, 480) == 10
    assert integer_scale(7, 7, 6, 6) == 1
    with pytest.raises(ValueError):
        integer_scale(0, 10, 100, 100)


def test_grid_rects_counts_and_bounds():
    area = (10, 20, 300, 200)
    rects = grid_rects(6, area, columns=2, gap=4, pad=6)
    assert len(rects) == 6
    ax, ay, aw, ah = area
    for (x, y, w, h) in rects:
        assert w > 0 and h > 0
        assert ax <= x and x + w <= ax + aw
        assert ay <= y and y + h <= ay + ah


def test_grid_rects_no_overlap():
    rects = grid_rects(4, (0, 0, 200, 100), columns=2, gap=5)
    def overlap(a, b):
        ax, ay, aw, ah = a
        bx, by, bw, bh = b
        return not (ax + aw <= bx or bx + bw <= ax or ay + ah <= by or by + bh <= ay)
    for i in range(len(rects)):
        for j in range(i + 1, len(rects)):
            assert not overlap(rects[i], rects[j]), (i, j)


def test_grid_rects_edge_cases():
    assert grid_rects(0, (0, 0, 100, 100), 2) == []
    with pytest.raises(ValueError):
        grid_rects(4, (0, 0, 100, 100), 0)
    with pytest.raises(ValueError):
        grid_rects(-1, (0, 0, 100, 100), 2)


def test_format_status_and_clamp():
    s = format_status({"ins": 123, "ticks": 7, "stop": "idle-wfi"})
    assert "ins=123" in s and "ticks=7" in s and "idle-wfi" in s
    assert "frames=-" in s          # 缺键显示占位
    assert format_status(None) == ""
    assert clamp(5, 0, 3) == 3 and clamp(-1, 0, 3) == 0
    with pytest.raises(ValueError):
        clamp(1, 5, 0)


def test_subsample_factor():
    from k3ii.ui.layout import subsample_factor
    assert subsample_factor(100, 50, 640, 200) == 1        # 已经放得下
    assert subsample_factor(8192, 256, 640, 200) == 13     # 8192/13 = 630 <= 640
    k = subsample_factor(8192, 256, 640, 200)
    assert 8192 // k <= 640 and 256 // k <= 200
    assert subsample_factor(10, 10, 0, 0) == 1
    with pytest.raises(ValueError):
        subsample_factor(0, 10, 100, 100)


def test_hit_test():
    from k3ii.ui.layout import hit_test
    rects = [(0, 0, 10, 10), (20, 0, 10, 10)]
    assert hit_test(rects, 5, 5) == 0
    assert hit_test(rects, 25, 5) == 1
    assert hit_test(rects, 15, 5) is None      # 间隙
    assert hit_test(rects, 10, 5) is None      # 右边界是开区间
    assert hit_test([], 1, 1) is None

def test_format_status_shows_firmware_tick_field():
    "R03：状态栏并列显示固件自己的 tick 字段（fw_tick），与宿主 ticks 不混淆。"
    s = format_status({"ticks": 11401, "fw_tick": 5740})
    assert "ticks=11401" in s and "fw_tick=5740" in s
    assert s.index("ticks=") < s.index("fw_tick="), "宿主在前、固件字段紧跟其后"
    assert "fw_tick=-" in format_status({}), "读不到就显示占位，不许填假值"
