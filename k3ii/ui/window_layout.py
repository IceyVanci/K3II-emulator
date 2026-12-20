# -*- coding: utf-8 -*-
"""v24.0 窗口显示功能：独立窗口的 open / pinned / scale 状态与排布几何（纯逻辑，无 Tk）。

对标 GFX 的「Control Center + 可独立开合的面板窗口」：本模块只描述宿主 Tk 面板的状态与位置，
不创建任何窗口、不碰模拟器/固件。诚实边界：这些是**宿主窗口显示功能**（浮动镜像/机身窗/控制窗），
不是固件绘制的界面；所有镜像画面仍是宿主 PIL 示意/占位。

窗口（WINDOW_ORDER）：
  * float    = 浮动屏幕 / EVF 镜像窗（1×/2× 整数最近邻放大；可 Pin 置顶）
  * body     = 机身窗（三面矢量机体 + 屏幕/肩屏镜像；主题切换）
  * controls = 控制窗（模式拨盘/对焦拨杆/快捷键/参数概览；v25.0）
"""

WINDOW_ORDER = ("float", "body", "controls")
WINDOW_LABELS = {"float": "浮动屏幕", "body": "机身窗", "controls": "控制窗"}
WINDOW_DEFAULT_OPEN = {"float": False, "body": False, "controls": False}
WINDOW_DEFAULT_PINNED = {"float": False, "body": False, "controls": False}
WINDOW_DEFAULT_SCALE = {"float": 1, "body": 1, "controls": 1}
# 面板内容的名义尺寸（不含 Tk 标题栏/按钮条；仅用于排布估算与测试）
WINDOW_BASE_SIZES = {"float": (480, 320), "body": (640, 210), "controls": (520, 600)}
SCALES = (1, 2)


def _check_window(key):
    if key not in WINDOW_ORDER:
        raise KeyError(key)


def panel_base_size(key, scale=None):
    """返回 (w,h)；float 可按 scale 放大（整数最近邻 2× → 960×640）。"""
    _check_window(key)
    w, h = WINDOW_BASE_SIZES[key]
    s = 1 if scale is None else int(scale)
    if s not in SCALES:
        raise ValueError("scale 必须是 %r 之一" % (SCALES,))
    return (w * s, h * s)


class WindowLayout:
    """三只独立窗口的纯状态：open/pinned/scale；不含任何 Tk 句柄。"""
    def __init__(self, opened=None, pinned=None, scales=None):
        self._open = dict(WINDOW_DEFAULT_OPEN)
        self._pinned = dict(WINDOW_DEFAULT_PINNED)
        self._scale = dict(WINDOW_DEFAULT_SCALE)
        for d, src in ((self._open, opened), (self._pinned, pinned), (self._scale, scales)):
            for k, v in dict(src or {}).items():
                _check_window(k)
                if d is self._scale:
                    if int(v) not in SCALES:
                        raise ValueError("scale 必须是 %r 之一" % (SCALES,))
                    d[k] = int(v)
                else:
                    d[k] = bool(v)

    def is_open(self, key):
        _check_window(key)
        return self._open[key]

    def open(self, key):
        """打开；返回是否由关→开（已开再 open 返回 False）。"""
        _check_window(key)
        if self._open[key]:
            return False
        self._open[key] = True
        return True

    def close(self, key):
        _check_window(key)
        if not self._open[key]:
            return False
        self._open[key] = False
        return True

    def toggle(self, key):
        """切换；返回切换后的 open 状态。"""
        _check_window(key)
        if self._open[key]:
            self.close(key)
            return False
        self.open(key)
        return True

    def open_ids(self):
        return tuple(k for k in WINDOW_ORDER if self._open[k])

    def is_pinned(self, key):
        _check_window(key)
        return self._pinned[key]

    def set_pinned(self, key, value):
        _check_window(key)
        v = bool(value)
        if self._pinned[key] == v:
            return False
        self._pinned[key] = v
        return True

    def toggle_pin(self, key):
        _check_window(key)
        self._pinned[key] = not self._pinned[key]
        return self._pinned[key]

    def scale(self, key):
        _check_window(key)
        return self._scale[key]

    def set_scale(self, key, value):
        _check_window(key)
        v = int(value)
        if v not in SCALES:
            raise ValueError("scale 必须是 %r 之一" % (SCALES,))
        if self._scale[key] == v:
            return False
        self._scale[key] = v
        return True

    def cycle_scale(self, key):
        _check_window(key)
        cur = self._scale[key]
        nxt = 2 if cur == 1 else 1
        self._scale[key] = nxt
        return nxt

    def rows(self):
        """给窗口/按钮层的只读行：id/label/open/pinned/scale/base_size。"""
        out = []
        for k in WINDOW_ORDER:
            out.append({"id": k, "label": WINDOW_LABELS[k], "open": self._open[k],
                        "pinned": self._pinned[k], "scale": self._scale[k],
                        "base_size": WINDOW_BASE_SIZES[k]})
        return tuple(out)

    def snapshot(self):
        return {"open": list(self.open_ids()),
                "pinned": {k: self._pinned[k] for k in WINDOW_ORDER},
                "scale": {k: self._scale[k] for k in WINDOW_ORDER}}


def arrange_positions(anchor, sizes, screen=(2560, 1440), gap=12, margin=8):
    """给已打开窗口算不重叠的屏幕坐标（纯几何）。

    anchor: 主窗屏幕矩形 (x, y, w, h)；sizes: [(window_id, w, h), ...] 按 WINDOW_ORDER；
    screen: (sw, sh) 工作区；gap/margin 留白。策略：优先贴主窗右侧一列（垂直总高放不下时整体上移）、
    其次主窗左侧一列、再下方一排；都放不下时退回从左上角逐行排（小屏兜底）。返回 {id: (x, y)}。
    """
    ax, ay, aw, ah = [int(v) for v in anchor]
    sw, sh = int(screen[0]), int(screen[1])
    gap, margin = int(gap), int(margin)
    items = [(str(wid), int(w), int(h)) for wid, w, h in sizes]
    if not items:
        return {}
    n = len(items)
    maxw = max(w for _i, w, _h in items)
    maxh = max(h for _i, _w, h in items)
    total_h = sum(h for _i, _w, h in items) + gap * (n - 1)
    total_w = sum(w for _i, w, _h in items) + gap * (n - 1)

    # 1) 右侧一列：x 固定主窗右边，y 段尽量对齐主窗顶部；整列过高则上移到能放下。
    xr = ax + aw + gap
    if xr + maxw <= sw - margin and total_h <= sh - 2 * margin:
        y = max(margin, min(ay, sh - margin - total_h))
        out = {}
        for wid, _w, h in items:
            out[wid] = (xr, y)
            y += h + gap
        return out

    # 2) 左侧一列（主窗靠右时）：列右缘贴主窗左边。
    xl = ax - gap - maxw
    if xl >= margin and total_h <= sh - 2 * margin:
        y = max(margin, min(ay, sh - margin - total_h))
        out = {}
        for wid, _w, h in items:
            out[wid] = (xl, y)
            y += h + gap
        return out

    # 3) 主窗下方一排（主窗靠屏幕底部时整排上移；若上移后会压住主窗则放弃此策略）。
    if total_w <= sw - 2 * margin and maxh <= sh - 2 * margin:
        yb = ay + ah + gap
        y = yb if yb + maxh <= sh - margin else max(margin, sh - margin - maxh)
        x = max(margin, min(ax, sw - margin - total_w))
        hits_anchor = (x < ax + aw and ax < x + total_w and y < ay + ah and ay < y + maxh)
        if not hits_anchor:
            out = {}
            for wid, w, _h in items:
                out[wid] = (x, y)
                x += w + gap
            return out

    # 4) 小屏兜底：从左上角逐行排（允许不理想，但不叠在同一坐标）。
    x, y, row_h = margin, margin, 0
    out = {}
    for wid, w, h in items:
        if x + w > sw - margin and x > margin:
            x = margin
            y += row_h + gap
            row_h = 0
        out[wid] = (max(0, x), max(0, y))
        x += w + gap
        row_h = max(row_h, h)
    return out


def overlapping_pairs(positions, sizes):
    """测试辅助：返回坐标重叠（含边缘相接不算）的窗口 id 对列表。"""
    rects = {}
    for wid, w, h in sizes:
        if wid in positions:
            x, y = positions[wid]
            rects[wid] = (x, y, x + w, y + h)
    bad = []
    keys = list(rects)
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, b = rects[keys[i]], rects[keys[j]]
            if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                bad.append((keys[i], keys[j]))
    return bad
