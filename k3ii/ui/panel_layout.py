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


def _intersect_rect(a, b):
    """两个 (x,y,w,h) 的交集矩形；无面积交集（只碰边/角不算）返回 None。"""
    ax, ay, aw, ah = (int(v) for v in a)
    bx, by, bw, bh = (int(v) for v in b)
    x0, y0 = max(ax, bx), max(ay, by)
    x1, y1 = min(ax + aw, bx + bw), min(ay + ah, by + bh)
    if x1 <= x0 or y1 <= y0:
        return None
    return (x0, y0, x1 - x0, y1 - y0)


def legacy_positions_valid(positions, items, anchor, work_area):
    """旧 arrange_positions 的返回是否已安全：位置为整数、尺寸正、面板在工作区内/互不重叠/不压主窗 anchor，
    且主窗 anchor 自身完全在工作区内（anchor 应已由调用方扩成含标题栏的外框）。"""
    work = normalize_work_area(work_area)
    size_map = {}
    for wid, w, h in items:
        if isinstance(w, bool) or isinstance(h, bool) or not isinstance(w, int) or not isinstance(h, int) or w <= 0 or h <= 0:
            return False
        wid = str(wid)
        if wid in size_map:
            return False
        size_map[wid] = (w, h)
    if set(positions) != set(size_map):
        return False
    ax, ay, aw, ah = (int(v) for v in anchor)
    if aw <= 0 or ah <= 0 or not _inside((ax, ay), (aw, ah), work):
        return False
    for wid, (x, y) in positions.items():
        if isinstance(x, bool) or isinstance(y, bool) or not isinstance(x, int) or not isinstance(y, int):
            return False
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
    if len({wid for wid, _w, _h in items}) != len(items):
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
    * tile_right/tile_left：仅使用**anchor 与 work 的交集**计算侧边可用区，返回前逐窗验证在工作区内且不压
      主窗可见部分；anchor 完全在 work 外（多显示器/拖出屏）时不选侧边，直接退 tile_work/cascade。
    * tile_work：整工作区 2D 打包，所有面板在工作区内且互不重叠（允许覆盖主窗）。
    * cascade_work：极小屏逐点 clamp；左上角在工作区内，超出工作区的超大面板贴左/上缘并允许溢出。
    gap<0/margin<0/重复 id 抛 ValueError（不静默产出坏几何）。
    """
    work = normalize_work_area(work_area)
    l, t, ww, hh = work
    gap, margin = int(gap), int(margin)
    if gap < 0 or margin < 0:
        raise ValueError("gap/margin 不能为负: gap=%r margin=%r" % (gap, margin))
    items = [(str(wid), int(w), int(h)) for wid, w, h in items]
    if not items:
        return {}, 'empty'
    if len({wid for wid, _w, _h in items}) != len(items):
        raise ValueError("面板 id 重复: %r" % ([wid for wid, _w, _h in items],))
    ax, ay, aw, ah = (int(v) for v in anchor)
    region_h = hh - 2 * margin
    if region_h <= 0 or ww - 2 * margin <= 0:
        # 工作区比留白还小：直接逐点 clamp（不可再谈留白）
        pos = {wid: clamp_point(l, t, w, h, work, margin=0) for wid, w, h in items}
        return pos, 'cascade_work'
    # 主窗在 work 内的可见矩形（交集）；anchor 全在 work 外则没有侧边可依附 → 直接 tile_work/cascade。
    anchor_eff = _intersect_rect((ax, ay, aw, ah), work)
    base_y = anchor_eff[1] if anchor_eff is not None else t + margin

    def _side_ok(pos):
        if anchor_eff is None:
            return False
        for wid, (x, y) in pos.items():
            w, h = next((w, h) for iw, w, h in items if iw == wid)
            if not _inside((x, y), (w, h), work):
                return False
            if rect_overlap((x, y, w, h), anchor_eff):
                return False
        return True

    # 1) 主窗可见部分右侧（从交集右缘起；anchor 超过 work 右缘则 r_avail<=0）
    if anchor_eff is not None:
        rx0 = anchor_eff[0] + anchor_eff[2] + gap
        r_avail = (l + ww - margin) - rx0
        if r_avail > 0:
            packed = pack_region(items, r_avail, region_h, gap)
            if packed:
                rel, (uw, uh) = packed
                y0 = max(t + margin, min(base_y, t + hh - margin - uh))
                pos = {wid: (rx0 + rx, y0 + ry) for wid, (rx, ry) in rel.items()}
                if _side_ok(pos):
                    return pos, 'tile_right'
    # 2) 主窗可见部分左侧（块右缘贴交集左缘-gap；anchor 在 work 左缘外则 l_avail<=0）
    if anchor_eff is not None:
        left_bound = anchor_eff[0] - gap
        l_avail = left_bound - (l + margin)
        if l_avail > 0:
            packed = pack_region(items, l_avail, region_h, gap)
            if packed:
                rel, (uw, uh) = packed
                x0 = left_bound - uw
                y0 = max(t + margin, min(base_y, t + hh - margin - uh))
                pos = {wid: (x0 + rx, y0 + ry) for wid, (rx, ry) in rel.items()}
                if _side_ok(pos):
                    return pos, 'tile_left'
    # 3) 整屏工作区（可能与主窗重叠，但全在工作区内且面板互不重叠）
    packed = pack_region(items, ww - 2 * margin, region_h, gap)
    if packed:
        rel, (uw, uh) = packed
        x0 = l + margin + max(0, (ww - 2 * margin - uw) // 2)
        y0 = t + margin + max(0, (region_h - uh) // 2)
        pos = {wid: (x0 + rx, y0 + ry) for wid, (rx, ry) in rel.items()}
        if all(_inside((x, y), next((w, h) for iw, w, h in items if iw == wid), work) for wid, (x, y) in pos.items()):
            return pos, 'tile_work'
    # 4) 极小屏级联：全部 clamp 进工作区（可能彼此/主窗重叠；由调用方在状态栏提示）
    pos = {}
    for idx, (wid, w, h) in enumerate(items):
        x = l + margin + idx * 24
        y = t + margin + idx * 24
        pos[wid] = clamp_point(x, y, w, h, work, margin=margin)
    return pos, 'cascade_work'
