# -*- coding: utf-8 -*-
"""UI 布局纯函数：不 import tkinter，可脱离 GUI 单测。

为什么单独一层：布局（缩放、栅格、状态行格式化）是最容易写错又最值得单测的部分；
如果它和 Tk 控件混在一起，就只能靠肉眼验收。
"""


def clamp(value, lo, hi):
    """把 value 夹到 [lo, hi]。"""
    if lo > hi:
        raise ValueError("lo > hi: %r > %r" % (lo, hi))
    return lo if value < lo else (hi if value > hi else value)


def integer_scale(src_w, src_h, box_w, box_h):
    """返回最大的整数倍率 k（>=1），使 (src_w*k, src_h*k) 仍能放进 box。"""
    if src_w <= 0 or src_h <= 0:
        raise ValueError("源尺寸必须为正: %r x %r" % (src_w, src_h))
    if box_w <= 0 or box_h <= 0:
        return 1
    k = min(box_w // src_w, box_h // src_h)
    return max(1, int(k))


def fit_inside(src_w, src_h, box_w, box_h):
    """等比缩放到 box 内（不放大），返回 (w, h)，最小 1x1。"""
    if src_w <= 0 or src_h <= 0:
        raise ValueError("源尺寸必须为正: %r x %r" % (src_w, src_h))
    if box_w <= 0 or box_h <= 0:
        return (1, 1)
    if src_w <= box_w and src_h <= box_h:
        return (int(src_w), int(src_h))
    k = min(box_w / float(src_w), box_h / float(src_h))
    w = max(1, int(src_w * k))
    h = max(1, int(src_h * k))
    while (w > box_w or h > box_h) and (w > 1 or h > 1):
        if w > box_w:
            w -= 1
        if h > box_h:
            h -= 1
    return (w, h)


def grid_rects(count, area, columns, gap=4, pad=0):
    """在 area=(x,y,w,h) 内排 count 个等宽格子，返回 [(x,y,w,h), ...]。

    columns 决定列数；行数由 count 推出（最后一列允许不整齐，仍占满格宽）。
    """
    if count < 0:
        raise ValueError("count 不能为负")
    if columns <= 0:
        raise ValueError("columns 必须为正")
    ax, ay, aw, ah = area
    inner_x = ax + pad
    inner_y = ay + pad
    inner_w = aw - 2 * pad
    inner_h = ah - 2 * pad
    if inner_w <= 0 or inner_h <= 0:
        return [(ax, ay, max(1, aw), max(1, ah)) for _ in range(count)]
    rows = (count + columns - 1) // columns if count else 0
    if rows <= 0:
        return []
    cell_w = (inner_w - gap * (columns - 1)) // columns
    cell_h = (inner_h - gap * (rows - 1)) // rows
    cell_w = max(1, int(cell_w))
    cell_h = max(1, int(cell_h))
    out = []
    for i in range(count):
        r, c = divmod(i, columns)
        x = inner_x + c * (cell_w + gap)
        y = inner_y + r * (cell_h + gap)
        out.append((x, y, cell_w, cell_h))
    return out


# 顺序即状态栏顺序。fw_tick = 固件自己数的 tick 字段（0x403081E0），
# 与宿主计数器 ticks 基准不同（检查点态实测 5,740 vs 11,402），所以两个都列出来、不互相替代。
DEFAULT_STATUS_KEYS = ("boot", "ins", "ticks", "fw_tick", "stop", "frames", "keys")


def format_status(state, keys=None):
    """把状态字典格式化成一行（缺键显示 "-"），便于状态栏直接显示。"""
    if state is None:
        return ""
    keys = tuple(DEFAULT_STATUS_KEYS if keys is None else keys)
    parts = []
    for k in keys:
        v = state.get(k) if hasattr(state, "get") else None
        parts.append("%s=%s" % (k, "-" if v is None else v))
    return "  ".join(parts)


def subsample_factor(src_w, src_h, box_w, box_h):
    """返回最小的整数抽样因子 k（>=1），使 (src_w/k, src_h/k) 能放进 box。

    用于 Tk 的 `PhotoImage.subsample(k)`：Tk 只能整数抽样，不能任意缩放。
    """
    if src_w <= 0 or src_h <= 0:
        raise ValueError("源尺寸必须为正: %r x %r" % (src_w, src_h))
    if box_w <= 0 or box_h <= 0:
        return 1
    k = 1
    while (src_w // k > box_w or src_h // k > box_h) and k < max(src_w, src_h):
        k += 1
    return k


def hit_test(rects, x, y):
    """返回包含 (x, y) 的矩形下标；没有则 None（矩形为 (x, y, w, h)）。"""
    for i, (rx, ry, rw, rh) in enumerate(rects):
        if rx <= x < rx + rw and ry <= y < ry + rh:
            return i
    return None
