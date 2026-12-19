# -*- coding: utf-8 -*-
"""v35.0 Phase C2：宿主独立面板在工作区内的安全排布（纯几何，无 Tk）。

背景（m109）：`arrange_positions` 的单列/左列/下方策略在 2560×1440 全屏可用，但真实工作区
是 2560×1392（任务栏 48px）；默认三面板(外框约 515×440 / 790×312 / 587×658)一列总高
1426（或收紧 gap 后 1416）> 1384 可用高度，且主窗实际位于 x≈293 时右侧仅约 1215px 宽，
两列也放不下。旧 fallback 会把面板压到主窗/任务栏之外。

本模块只在旧方案（调用方已按 gap/margin 收紧后的 arrange_positions）结果不合法时启用：
  * 优先在**主窗右侧**可用矩形内做 3 面板 2D 打包（例如 float+controls 并排一行、body 在其下：1114×982 可放下）；
  * 其次主窗左侧；再次整屏工作区（面板多时可能覆盖主窗，但全部在工作区内；这是小屏面积不足时的诚实降级）；
  * 仍放不下（极小屏）→ 工作区内级联（cascade，可能互相/主窗重叠，但每个点都被 clamp 在工作区内）。
不创建/移动窗口；调用方按返回坐标 move。所有坐标不含额外窗框估计，直接把面板外框尺寸当作矩形。
"""

from itertools import permutations

from .viewport import clamp_point, normalize_work_area

PANEL_GAP_DEFAULT = 8
PANEL_MARGIN_DEFAULT = 4


def rect_overlap(a, b):
    """两个 (x,y,w,h) 矩形是否有面积重叠（边/角相接不算）。"""
    ax, ay, aw, ah = int(a[0]), int(a[1]), int(a[2]), int(a[3])
    bx, by, bw, bh = int(b[0]), int(b[1]), int(b[2]), int(b[3])
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


def _inside(pos, size, work):
    l, t, ww, hh = work
    x, y = int(pos[0]), int(pos[1])
    w, h = int(size[0]), int(size[1])
    return x >= l and y >= t and x + w <= l + ww and y + h <= t + hh


def legacy_positions_valid(positions, items, anchor, work_area):
    """旧 arrange_positions 的返回是否已安全：每个面板在工作区内、互不重叠、不压主窗 anchor。"""
    work = normalize_work_area(work_area)
    size_map = {str(wid): (int(w), int(h)) for wid, w, h in items}
    if set(positions) != set(size_map):
        return False
    ax, ay, aw, ah = (int(v) for v in anchor)
    for wid, (x, y) in positions.items():
        w, h = size_map[wid]
        if not _inside((x, y), (w, h), work):
            return False
        if rect_overlap((x, y, w, h), (ax, ay, aw, ah)):
            return False
    keys = list(size_map)
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, b = keys[i], keys[j]
            if rect_overlap((positions[a][0], positions[a][1]) + size_map[a],
                            (positions[b][0], positions[b][1]) + size_map[b]):
                return False
    return True


def _rows_layout(rows, gap):
    """按给定行分组从 (0,0) 左上开始摆放，返回 (rel_positions, (used_w, used_h)) 或 None（不检查可用区）。"""
    pos = {}
    y = 0
    used_w = 0
    for row in rows:
        x = 0
        row_h = 0
        for wid, w, h in row:
            pos[wid] = (x, y)
            x += w + gap
            row_h = max(row_h, h)
        used_w = max(used_w, x - gap if row else 0)
        y += row_h + gap
    used_h = y - gap if rows else 0
    return pos, (used_w, used_h)


def pack_region(items, avail_w, avail_h, gap=PANEL_GAP_DEFAULT):
    """把 1–3 个面板矩形打包进 avail_w×avail_h 区域（不重叠、左对齐；gap 间距）。
    返回 `(rel_positions, (used_w, used_h))` 或 None。对 2/3 个面板枚举排列与行型，
    选面积最小、其次高度最小、再次排列稳定的方案；4+ 面板不支持（返回 None）。"""
    items = [(str(wid), int(w), int(h)) for wid, w, h in items]
    gap = int(gap)
    avail_w, avail_h = int(avail_w), int(avail_h)
    if not items or gap < 0 or avail_w <= 0 or avail_h <= 0:
        return None
    if any(w <= 0 or h <= 0 or w > avail_w or h > avail_h for _wid, w, h in items):
        return None
    n = len(items)
    if n == 1:
        rel, (uw, uh) = _rows_layout([items], gap)
        return (rel, (uw, uh)) if uw <= avail_w and uh <= avail_h else None
    if n > 3:
        return None
    base_order = {wid: i for i, (wid, _w, _h) in enumerate(items)}
    best = None
    for perm in permutations(items):
        if n == 2:
            row_sets = [[list(perm)], [[perm[0]], [perm[1]]]]
        else:
            a, b, c = perm
            row_sets = [
                [[a], [b], [c]],
                [[a, b, c]],
                [[a, b], [c]],
                [[a], [b, c]],
            ]
        for rows in row_sets:
            rel, (uw, uh) = _rows_layout(rows, gap)
            if uw > avail_w or uh > avail_h:
                continue
            # 稳定排序键：面积、高度、sizes(宽高和)、排列在原顺序中的字典序。
            order_key = tuple(base_order[wid] for wid in (x[0] for x in perm))
            score = (uw * uh, uh, uw, order_key)
            if best is None or score < best[0]:
                best = (score, rel, (uw, uh))
    if best is None:
        return None
    return (best[1], best[2])


def plan_panel_positions(anchor, items, work_area, gap=PANEL_GAP_DEFAULT, margin=PANEL_MARGIN_DEFAULT):
    """旧策略不合法时的安全排布。返回 `(positions, mode)`：
    mode ∈ `{'empty','tile_right','tile_left','tile_work','cascade_work'}`。
    所有位置均在 work_area 内；tile_right/tile_left 不压主窗 anchor；tile_work 允许覆盖主窗；cascade 允许重叠。
    """
    work = normalize_work_area(work_area)
    l, t, ww, hh = work
    gap, margin = int(gap), max(0, int(margin))
    items = [(str(wid), int(w), int(h)) for wid, w, h in items]
    if not items:
        return {}, 'empty'
    ax, ay, aw, ah = (int(v) for v in anchor)
    region_h = hh - 2 * margin
    if region_h <= 0 or ww - 2 * margin <= 0:
        # 工作区比留白还小：直接逐点 clamp（不可再谈留白）
        pos = {wid: clamp_point(l, t, w, h, work, margin=0) for wid, w, h in items}
        return pos, 'cascade_work'
    # 1) 主窗右侧
    rx0 = ax + aw + gap
    r_avail = (l + ww - margin) - rx0
    if r_avail > 0:
        packed = pack_region(items, r_avail, region_h, gap)
        if packed:
            rel, (uw, uh) = packed
            y0 = max(t + margin, min(ay, t + hh - margin - uh))
            pos = {wid: (rx0 + rx, y0 + ry) for wid, (rx, ry) in rel.items()}
            return pos, 'tile_right'
    # 2) 主窗左侧（块右缘贴主窗左缘-gap）
    l_avail = (ax - gap) - (l + margin)
    if l_avail > 0:
        packed = pack_region(items, l_avail, region_h, gap)
        if packed:
            rel, (uw, uh) = packed
            x0 = (ax - gap) - uw
            y0 = max(t + margin, min(ay, t + hh - margin - uh))
            pos = {wid: (x0 + rx, y0 + ry) for wid, (rx, ry) in rel.items()}
            return pos, 'tile_left'
    # 3) 整屏工作区（可能与主窗重叠，但全在工作区内且面板互不重叠）
    packed = pack_region(items, ww - 2 * margin, region_h, gap)
    if packed:
        rel, (uw, uh) = packed
        x0 = l + margin + max(0, (ww - 2 * margin - uw) // 2)
        y0 = t + margin + max(0, (region_h - uh) // 2)
        pos = {wid: (x0 + rx, y0 + ry) for wid, (rx, ry) in rel.items()}
        return pos, 'tile_work'
    # 4) 极小屏级联：全部 clamp 进工作区（可能彼此/主窗重叠；由调用方在状态栏提示）
    pos = {}
    for idx, (wid, w, h) in enumerate(items):
        x = l + margin + idx * 24
        y = t + margin + idx * 24
        pos[wid] = clamp_point(x, y, w, h, work, margin=margin)
    return pos, 'cascade_work'
