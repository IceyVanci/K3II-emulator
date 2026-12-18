# -*- coding: utf-8 -*-
"""v25.0 控制窗的纯几何/选项（无 Tk）：模式拨盘命中 + 曝光/对焦选项。"""

import math

from .hostparams import PARAM_SPECS

EXPOSURE_MODES = tuple(PARAM_SPECS["exposure_mode"]["values"])
FOCUS_MODES = tuple(PARAM_SPECS["focus"]["values"])

# 控制窗模式拨盘画布 240×240：中心/半径（与 ControlsPanel 绘图一致）
DIAL_SIZE = (240, 240)
DIAL_CENTER = (120, 120)
DIAL_LABEL_RADIUS = 80
DIAL_HIT_INNER = 42
DIAL_HIT_OUTER = 104


def mode_dial_positions(cx=None, cy=None, radius=None, count=None):
    """8（或 count）个模式标签位置：i=0 在正上方，顺时针等角。返回 [(label,x,y,angle_deg), ...]。"""
    cx = DIAL_CENTER[0] if cx is None else float(cx)
    cy = DIAL_CENTER[1] if cy is None else float(cy)
    radius = DIAL_LABEL_RADIUS if radius is None else float(radius)
    n = len(EXPOSURE_MODES) if count is None else int(count)
    out = []
    for i in range(n):
        ang = -90.0 + i * (360.0 / n)
        rad = math.radians(ang)
        label = EXPOSURE_MODES[i] if i < len(EXPOSURE_MODES) else str(i)
        out.append((label, cx + radius * math.cos(rad), cy + radius * math.sin(rad), ang))
    return tuple(out)


def mode_dial_hit(x, y, cx=None, cy=None, inner=None, outer=None, count=None):
    """(x,y) 落在模式拨盘环带内 → 最近的模式索引（角度按 12 点=0 顺时针）；否则 None。"""
    cx = DIAL_CENTER[0] if cx is None else float(cx)
    cy = DIAL_CENTER[1] if cy is None else float(cy)
    inner = DIAL_HIT_INNER if inner is None else float(inner)
    outer = DIAL_HIT_OUTER if outer is None else float(outer)
    n = len(EXPOSURE_MODES) if count is None else int(count)
    dx = float(x) - cx
    dy = float(y) - cy
    r = math.hypot(dx, dy)
    if r < inner or r > outer or n <= 0:
        return None
    ang = (math.degrees(math.atan2(dx, -dy)) + 360.0) % 360.0   # 12 点=0°，顺时针
    step = 360.0 / n
    return int(((ang + step / 2.0) // step)) % n


def mode_index(value):
    """曝光模式值→索引；未知返回 None（不猜）。"""
    try:
        return EXPOSURE_MODES.index(str(value))
    except ValueError:
        return None


def focus_index(value):
    try:
        return FOCUS_MODES.index(str(value))
    except ValueError:
        return None
