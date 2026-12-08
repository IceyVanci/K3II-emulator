# -*- coding: utf-8 -*-
"""机身外壳的矢量几何层（正 / 背 / 顶三面）：纯数据 + 纯函数，不 import tkinter。

为什么单独成层：机壳（轮廓、把手、取景器、卡口、肩屏、拨盘、快门）是纯装饰，
它的价值在于「能单测、能在无显示器环境里算命中、能换主题」，而不在像素级还原。
和 layout.py 一样，把最容易写错的坐标 / 缩放 / 命中运算放在不依赖 GUI 的模块里，
渲染留给 app 侧（见 body_canvas.py），这样这层可以脱离 Tk 直接跑测试。

**重要：这里所有几何都是界面示意，不是 K-3 II 的真实尺寸、拆解图或硬件资料。**
机身长宽比例、卡口直径、肩屏位置、按键排布一律没有和真机核对过；本项目的机壳层
只承诺「好看、可缩放、可命中、可换主题」，不构成任何硬件事实的举证。

坐标约定：
  * 每一面（front / back / top）各自使用一个**归一化单位方格** (0,0)-(1,1)，
    y 轴向下（与 Tk 画布一致，画的时候不用再翻）；
  * 三个面彼此独立，横向拼接由 layout_faces / compose_parts 负责；
  * 原始表里的坐标只允许落在 0..1，tests/test_ui_body.py 会逐点检查。

图元（part）是普通 dict，字段固定：
  id          稳定字符串标识，全局唯一（如 "front.mount_ring"），命中测试返回它；
  face        "front" / "back" / "top"；
  kind        "polygon" / "rect" / "roundrect" / "ellipse" / "line" / "text"；
  role        取色角色："body" / "panel" / "metal" / "glass" / "accent" / "text" / "muted"；
  points      归一化 [(x, y), ...]，polygon / line 用；
  rect        (x, y, w, h)，rect / roundrect / ellipse 用；
  radius      roundrect 的圆角半径（归一化；渲染层按方框近似，命中测试忽略圆角）；
  text        文字内容（只对 kind == "text" 有意义）；
  anchor      文字锚点，沿用 Tk 的取值（"center" / "nw" / "e" ...）；
  hittable    是否参与 hit_parts（小装饰、玻璃、文字都不参与，点击会「穿透」到下层）；
  fill/stroke 由 role + 主题解析出来的颜色，渲染层直接拿去用（text 用 fill 当文字色）；
  pressed     可选，只在「按下」态出现（见 pressed_parts）；缺省视为没按下。
              它是个纯状态标记：几何下沉是 pressed_parts 做的，描边高亮是渲染层做的。

为什么用 dict 而不是类：图元要能直接 dump 成 JSON 调试、能同时被 Tk 适配层和测试消费，
普通 dict 最省事；包一层类只会多出样板代码，而这里没有任何行为需要封装。
"""

import math

FACE_ORDER = ("front", "back", "top")

# 三面横向拼接时的宽度权重：顶视是窄长条，给少一点宽度看起来更协调。
# 注意这是排版审美，不是机身真实俯视比例。
FACE_WEIGHTS = {"front": 1.0, "back": 1.0, "top": 0.92}

THEME_ORDER = ("dark", "studio")

# 主题 token 全集：测试会逐项检查两套主题都不缺键，渲染层按名字取色。
# 之所以拆成 flat 的 *_fill / *_stroke 而不是嵌套 dict：取色点只有一两处，
# 扁平表更好查、也更好在测试里断言「键齐全」。

# 按压高亮用的描边 token 名。几何层只负责说明「这个图元被按下了」，
# 具体亮成什么颜色是主题的事，所以把 token 名放在这里：渲染层不用硬编码
# 字符串，主题表也不用多开一个只被一处消费的私有键。
PRESSED_STROKE_KEY = "pressed_stroke"

THEME_KEYS = ("canvas", "shadow", "body_fill", "body_stroke",
              "panel_fill", "panel_stroke", "metal_fill", "metal_stroke",
              "glass_fill", "glass_stroke", "accent_fill", "accent_stroke",
              "text", "muted", PRESSED_STROKE_KEY)

# role -> (填充色 token, 描边色 token)。描边为 None 表示该图元不画边（文字）。
ROLE_STYLE = {
    "body": ("body_fill", "body_stroke"),
    "panel": ("panel_fill", "panel_stroke"),
    "metal": ("metal_fill", "metal_stroke"),
    "glass": ("glass_fill", "glass_stroke"),
    "accent": ("accent_fill", "accent_stroke"),
    "text": ("text", None),
    "muted": ("muted", None),
}

# 两套主题。accent 是界面示意用的强调色，不代表真机配色。
THEMES = {
    "dark": {
        "canvas": "#141414",
        "shadow": "#0a0a0b",
        "body_fill": "#2b2c30",
        "body_stroke": "#5c6167",
        "panel_fill": "#202125",
        "panel_stroke": "#4b5056",
        "metal_fill": "#3b3d42",
        "metal_stroke": "#767b82",
        "glass_fill": "#0b0c0e",
        "glass_stroke": "#343941",
        "accent_fill": "#b5152b",
        "accent_stroke": "#e3e6ea",
        "text": "#d9dce1",
        "muted": "#8b9096",
        # 暗色主题下「按下」= 把描边提亮到接近纯白，和松开的 #e3e6ea 拉开档次。
        "pressed_stroke": "#f7fafc",
    },
    "studio": {
        "canvas": "#f1efe9",
        "shadow": "#cfcbc0",
        "body_fill": "#dedbd2",
        "body_stroke": "#8d887c",
        "panel_fill": "#cbc7bc",
        "panel_stroke": "#9c9689",
        "metal_fill": "#b8b3a6",
        "metal_stroke": "#7d776b",
        "glass_fill": "#eef3f6",
        "glass_stroke": "#a9a397",
        "accent_fill": "#b5152b",
        "accent_stroke": "#f6f4ef",
        "text": "#2b2b2b",
        "muted": "#6b675d",
        # 亮色主题下再提亮就看不出差别了，所以改用深红：明度对比才是「亮」，
        # 在浅色机身上一眼能认出「这个键正被按着」。
        "pressed_stroke": "#7a1020",
    },
}


# ---- 图元构造小工具 ------------------------------------------------
# 只是为了让下面的几何表读起来像「一台相机」而不是一堆 dict 字面量；
# 它们不做校验（校验交给测试和 body_parts 的入参检查），保持构造廉价。

def _poly(pid, points, role="body", hittable=True):
    return {"id": pid, "kind": "polygon", "role": role,
            "hittable": hittable, "points": tuple(points)}


def _rect(pid, rect, role="panel", hittable=False, radius=0.0):
    kind = "roundrect" if radius > 0 else "rect"
    return {"id": pid, "kind": kind, "role": role, "hittable": hittable,
            "rect": tuple(rect), "radius": float(radius)}


def _oval(pid, rect, role="metal", hittable=False):
    return {"id": pid, "kind": "ellipse", "role": role, "hittable": hittable,
            "rect": tuple(rect)}


def _line(pid, points, role="accent", hittable=False):
    return {"id": pid, "kind": "line", "role": role,
            "hittable": hittable, "points": tuple(points)}


def _label(pid, x, y, text, role="text", anchor="center"):
    return {"id": pid, "kind": "text", "role": role, "hittable": False,
            "points": ((x, y),), "text": text, "anchor": anchor}


# ---- 几何表 --------------------------------------------------------
# 正视图：机身 + 五棱镜隆起 + 左侧把手（从正面看，把手在画面左侧，因为那是
# 摄影师的右手侧）。所有数值都是相对单位方格的示意比例。

# 正/背两面共用同一轮廓示意：真机前后轮廓确实略有差异，但这里刻意简化成
# 一条共享数据，避免「改了一边忘了另一边」；将来要分化再拆开即可。
_BODY_SILHOUETTE = (
    (0.060, 0.880), (0.060, 0.420), (0.340, 0.420),
    (0.385, 0.160), (0.615, 0.160), (0.660, 0.420),
    (0.940, 0.420), (0.940, 0.880),
)

_RAW_FRONT = (
    _poly("front.outline", _BODY_SILHOUETTE, role="body", hittable=True),
    _poly("front.hump_face", ((0.415, 0.420), (0.445, 0.200),
                              (0.555, 0.200), (0.585, 0.420)),
          role="panel", hittable=False),
    _label("front.brand", 0.500, 0.292, "PENTAX"),
    _rect("front.grip", (0.075, 0.455, 0.175, 0.400), role="panel",
          hittable=True, radius=0.045),
    _rect("front.e_dial", (0.095, 0.400, 0.115, 0.075), role="metal",
          hittable=True, radius=0.020),
    _oval("front.mount_ring", (0.355, 0.475, 0.290, 0.290), role="metal",
          hittable=True),
    _oval("front.mount_glass", (0.395, 0.515, 0.210, 0.210), role="glass"),
    _oval("front.mount_dot", (0.4905, 0.4795, 0.019, 0.019), role="accent"),
    _rect("front.release", (0.715, 0.545, 0.045, 0.095), role="metal",
          hittable=True, radius=0.020),
    _oval("front.lamp", (0.715, 0.665, 0.050, 0.050), role="glass"),
    _oval("front.mic", (0.300, 0.470, 0.042, 0.042), role="glass"),
    _label("front.model", 0.790, 0.800, "K-3 II", role="muted"),
    _rect("front.lug_l", (0.042, 0.500, 0.018, 0.120), role="metal"),
    _rect("front.lug_r", (0.940, 0.500, 0.018, 0.120), role="metal"),
)

# 背视图：眼罩、后屏、右侧按键簇（后视时摄影师的右手侧在画面右侧）、卡仓门。
_RAW_BACK = (
    _poly("back.outline", _BODY_SILHOUETTE, role="body", hittable=True),
    _rect("back.eyecup", (0.435, 0.185, 0.130, 0.100), role="panel",
          hittable=True, radius=0.020),
    _rect("back.eyecup_glass", (0.455, 0.207, 0.090, 0.058), role="glass"),
    _rect("back.lcd", (0.085, 0.470, 0.440, 0.350), role="glass",
          hittable=True, radius=0.020),
    _label("back.lcd_text", 0.305, 0.645, "[ 后屏 ]", role="muted"),
    _rect("back.card_door", (0.575, 0.440, 0.110, 0.190), role="panel",
          hittable=True, radius=0.015),
    _rect("back.menu", (0.720, 0.460, 0.075, 0.045), role="metal",
          hittable=True, radius=0.012),
    _rect("back.info", (0.810, 0.460, 0.075, 0.045), role="metal",
          hittable=True, radius=0.012),
    _rect("back.play", (0.720, 0.525, 0.075, 0.045), role="metal",
          hittable=True, radius=0.012),
    _rect("back.delete", (0.810, 0.525, 0.075, 0.045), role="metal",
          hittable=True, radius=0.012),
    _oval("back.dpad", (0.735, 0.590, 0.130, 0.130), role="metal",
          hittable=True),
    _rect("back.ok", (0.775, 0.630, 0.050, 0.050), role="accent",
          hittable=True, radius=0.012),
    _rect("back.green", (0.720, 0.745, 0.075, 0.045), role="metal",
          hittable=True, radius=0.012),
    _rect("back.af", (0.810, 0.745, 0.075, 0.045), role="metal",
          hittable=True, radius=0.012),
    _label("back.brand", 0.300, 0.445, "PENTAX", role="muted"),
    _rect("back.lug_l", (0.045, 0.500, 0.018, 0.120), role="metal"),
    _rect("back.lug_r", (0.937, 0.500, 0.018, 0.120), role="metal"),
)

# 顶视图：左侧把手鼓包、五棱镜顶、热靴、肩屏、快门 / 后拨盘 / 模式拨盘。
# 三个圆形控件刻意互不重叠，这样「拨盘/快门各有独立命中区」是可测的事实。
_TOP_OUTLINE = (
    (0.040, 0.200), (0.960, 0.200), (0.960, 0.800), (0.040, 0.800),
)

_RAW_TOP = (
    _poly("top.outline", _TOP_OUTLINE, role="body", hittable=True),
    _rect("top.grip", (0.050, 0.440, 0.170, 0.320), role="panel",
          hittable=True, radius=0.050),
    _poly("top.prism", ((0.365, 0.300), (0.635, 0.300), (0.655, 0.320),
                        (0.655, 0.640), (0.635, 0.660), (0.365, 0.660),
                        (0.345, 0.640), (0.345, 0.320)),
          role="panel", hittable=False),
    _rect("top.hotshoe", (0.445, 0.405, 0.110, 0.150), role="metal",
          hittable=True, radius=0.008),
    _rect("top.hotshoe_inner", (0.465, 0.425, 0.070, 0.110), role="glass"),
    _rect("top.lcd", (0.695, 0.320, 0.150, 0.100), role="glass",
          hittable=True, radius=0.020),
    _label("top.lcd_text", 0.770, 0.370, "ISO 800", role="muted"),
    _rect("top.shutter", (0.115, 0.355, 0.100, 0.075), role="accent",
          hittable=True, radius=0.030),
    _rect("top.rear_dial", (0.245, 0.345, 0.050, 0.100), role="metal",
          hittable=True, radius=0.020),
    _oval("top.mode_dial", (0.795, 0.575, 0.100, 0.135), role="metal",
          hittable=True),
    _line("top.mode_mark", ((0.845, 0.548), (0.845, 0.572)), role="muted"),
    _rect("top.power", (0.245, 0.520, 0.060, 0.090), role="metal",
          hittable=True, radius=0.020),
    _rect("top.af_switch", (0.700, 0.470, 0.100, 0.035), role="metal",
          hittable=True, radius=0.012),
    _oval("top.mic_l", (0.330, 0.700, 0.028, 0.022), role="glass"),
    _oval("top.mic_r", (0.368, 0.700, 0.028, 0.022), role="glass"),
    _label("top.brand", 0.500, 0.735, "PENTAX", role="muted"),
    _rect("top.lug_l", (0.028, 0.440, 0.018, 0.120), role="metal"),
    _rect("top.lug_r", (0.954, 0.440, 0.018, 0.120), role="metal"),
)

_RAW_PARTS = {"front": _RAW_FRONT, "back": _RAW_BACK, "top": _RAW_TOP}

VALID_KINDS = ("polygon", "rect", "roundrect", "ellipse", "line", "text")


# ---- 主题 ----------------------------------------------------------

def theme_names():
    """返回可用主题名（顺序稳定，UI 下拉框可以直接拿来用）。"""
    return THEME_ORDER


def theme_tokens(theme="dark"):
    """取一套主题 token 的副本。

    返回副本而不是原对象：调用方（比如将来做实时调色）改坏了局部变量，
    不应该污染全局主题表。
    """
    try:
        return dict(THEMES[theme])
    except KeyError:
        raise ValueError("未知主题: %r（可用: %s）" % (theme, ", ".join(THEME_ORDER)))


# ---- 图元生成 ------------------------------------------------------

def _resolve(raw, tokens):
    """把原始表里的一条记录补全成可直接渲染的图元。"""
    part = {"id": raw["id"], "kind": raw["kind"], "role": raw["role"],
            "hittable": bool(raw.get("hittable"))}
    if raw.get("points") is not None:
        part["points"] = tuple(raw["points"])
    if raw.get("rect") is not None:
        part["rect"] = tuple(raw["rect"])
    if raw.get("radius"):
        part["radius"] = float(raw["radius"])
    if raw.get("text") is not None:
        part["text"] = raw["text"]
        part["anchor"] = raw.get("anchor", "center")
    fill_key, stroke_key = ROLE_STYLE[raw["role"]]
    part["fill"] = tokens[fill_key]
    part["stroke"] = None if stroke_key is None else tokens[stroke_key]
    return part


def body_parts(face=None, theme="dark"):
    """返回某一面（或全部三面）的可渲染图元列表。

    face=None 时返回三面全部图元，但每面仍留在自己的单位方格里；要画到同一块
    canvas 请用 compose_parts（它会按 layout_faces 把三面各自缩放到面板里）。
    这样拆开的好处是「单面缩放」永远明确，不会出现三面共用一个方格的歧义。
    """
    tokens = theme_tokens(theme)
    if face is None:
        faces = FACE_ORDER
    elif face in _RAW_PARTS:
        faces = (face,)
    else:
        raise ValueError("未知面: %r（可用: %s）" % (face, ", ".join(FACE_ORDER)))
    out = []
    for name in faces:
        for raw in _RAW_PARTS[name]:
            part = _resolve(raw, tokens)
            part["face"] = name
            out.append(part)
    return out


# ---- 缩放 ----------------------------------------------------------

def scale_parts(parts, box, keep_aspect=True):
    """把归一化图元等比缩放到目标矩形 box=(x, y, w, h)。

    等比（keep_aspect=True，默认）时按 min(w, h) 取倍率并居中，宁可在宽面板里
    留白，也不把机身横向拉胖——机壳是装饰，但「看起来像被压扁过」会立刻出戏。
    需要铺满（比如做贴图预览）可以显式传 keep_aspect=False。
    坐标系仍是 y 向下，和 Tk 画布一致。
    """
    bx, by, bw, bh = box
    if bw <= 0 or bh <= 0:
        raise ValueError("目标矩形必须为正: %r" % (box,))
    if keep_aspect:
        k = min(bw, bh)
        ox = bx + (bw - k) / 2.0
        oy = by + (bh - k) / 2.0
        kx = ky = k
    else:
        ox, oy, kx, ky = bx, by, bw, bh

    def px(x):
        return int(round(ox + x * kx))

    def py(y):
        return int(round(oy + y * ky))

    out = []
    for part in parts:
        scaled = dict(part)
        pts = part.get("points")
        if pts is not None:
            scaled["points"] = tuple((px(x), py(y)) for x, y in pts)
        rect = part.get("rect")
        if rect is not None:
            x, y, w, h = rect
            # 用「两端点相减」而不是「宽乘倍率」，避免两次取整把宽度算大 1 像素。
            x0, y0 = px(x), py(y)
            x1, y1 = px(x + w), py(y + h)
            scaled["rect"] = (x0, y0, x1 - x0, y1 - y0)
        if part.get("radius"):
            scaled["radius"] = max(0.0, float(part["radius"]) * min(kx, ky))
        out.append(scaled)
    return out


def layout_faces(box, gap=8):
    """把目标矩形横向切成前 / 背 / 顶三块面板，返回 {face: (x, y, w, h)}。

    三面并排是为了在一屏里看清机壳结构；gap 是面板间距（像素）。
    box 太窄时会自动压 gap（而不是画到框外），保证返回值永远在 box 内；
    窄到连「每面 1 像素」都放不下时直接报错，而不是返回 0/负宽度让下游炸。
    """
    bx, by, bw, bh = box
    if bw <= 0 or bh <= 0:
        raise ValueError("目标矩形必须为正: %r" % (box,))
    names = FACE_ORDER
    n = len(names)
    if bw < n:
        raise ValueError("目标矩形太窄，放不下 %d 块面板: %r" % (n, box))
    gap = max(0, int(gap))
    if n > 1:
        # 每块面板至少留 1 像素，gap 不能超过剩余空间。
        gap = min(gap, max(0, (bw - n) // (n - 1)))
    usable = bw - gap * (n - 1)
    total = float(sum(FACE_WEIGHTS[name] for name in names))

    out = {}
    x = bx
    remaining = usable
    for i, name in enumerate(names):
        if i == n - 1:
            w = remaining
        else:
            w = int(round(usable * FACE_WEIGHTS[name] / total))
            # 给后面的面板留够最小宽度，避免四舍五入吃掉整块。
            w = max(1, min(w, remaining - (n - 1 - i)))
        out[name] = (x, by, w, bh)
        x += w + gap
        remaining -= w
    return out


def compose_parts(box, theme="dark", gap=8):
    """把三面分别缩放到 layout_faces 的面板里并拼成一个图元列表。

    这是「一块画布画完整机壳」的唯一入口；返回的图元坐标已经是像素，
    可以直接交给 body_canvas.draw_body。
    """
    panels = layout_faces(box, gap)
    out = []
    for name in FACE_ORDER:
        for part in scale_parts(body_parts(name, theme), panels[name]):
            out.append(part)
    return out


# ---- 命中测试 ------------------------------------------------------

def _in_rect(rect, x, y):
    rx, ry, rw, rh = rect
    return rx <= x <= rx + rw and ry <= y <= ry + rh


def _in_ellipse(rect, x, y):
    rx, ry, rw, rh = rect
    if rw <= 0 or rh <= 0:
        return False
    cx = rx + rw / 2.0
    cy = ry + rh / 2.0
    dx = (x - cx) / (rw / 2.0)
    dy = (y - cy) / (rh / 2.0)
    return dx * dx + dy * dy <= 1.0


def _in_polygon(points, x, y):
    """射线法（偶奇规则）判断点是否在多边形内。

    顶点落在边上的情况没有特殊处理——机壳是示意装饰，差 1 像素不影响使用，
    为此引入容差反而会让「边界算不算命中」变得难以解释。
    """
    inside = False
    n = len(points)
    if n < 3:
        return False
    j = n - 1
    for i in range(n):
        xi, yi = points[i]
        xj, yj = points[j]
        if (yi > y) != (yj > y):
            cross = (xj - xi) * (y - yi) / (yj - yi) + xi
            if x < cross:
                inside = not inside
        j = i
    return inside


def part_contains(part, x, y):
    """单个图元是否包含点 (x, y)；圆角按矩形近似（见 body_canvas 的说明）。"""
    kind = part.get("kind")
    rect = part.get("rect")
    if kind in ("rect", "roundrect"):
        return _in_rect(rect, x, y)
    if kind == "ellipse":
        return _in_ellipse(rect, x, y)
    if kind == "polygon":
        return _in_polygon(part["points"], x, y)
    return False


def hit_parts(parts, x, y):
    """返回 (x, y) 命中的图元 id，没命中返回 None。

    倒序遍历 = 后画的在上面，符合「小按钮盖在大面板上」的直觉；
    不可命中的图元（玻璃、文字、装饰刻度）直接跳过，所以点镜头中心会穿透
    玻璃落到卡口环上，点后拨盘中心会落到确认键上。
    命中边界用闭区间：描边有像素宽度，点在描边上算命中更稳。
    """
    for part in reversed(parts):
        if not part.get("hittable"):
            continue
        if part_contains(part, x, y):
            return part["id"]
    return None


def face_of(parts):
    """返回图元列表涉及的面（保持出现顺序），方便调用方断言/分组。"""
    seen = []
    for part in parts:
        name = part.get("face")
        if name is not None and name not in seen:
            seen.append(name)
    return tuple(seen)


# ---- 包围盒 / 中心 --------------------------------------------------
# 旋转刻度要绕「拨盘中心」转，按压位移也要能说清「往哪边沉」，
# 所以先把「一个图元的包围盒」抽出来：矩形图元直接用 rect，多边形逐点取极值。
# 注意这里仍沿用 body.py 的统一约定——**几何是界面示意，不是真机尺寸**。

def part_bounds(part):
    """图元的包围盒 (x0, y0, x1, y1)，与图元自身坐标系一致。

    矩形图元用 rect 反算；多边形 / 线 / 文字按顶点取极值。
    没有几何的图元直接报错，而不是返回一堆 0 让下游悄悄算错。
    """
    rect = part.get("rect")
    if rect is not None:
        x, y, w, h = rect
        return (x, y, x + w, y + h)
    pts = part.get("points") or ()
    if not pts:
        raise ValueError("图元没有几何，算不出包围盒: %r" % (part.get("id"),))
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def part_center(part):
    """图元包围盒中心 (cx, cy)，拨盘刻度就是绕这个点转。"""
    x0, y0, x1, y1 = part_bounds(part)
    return ((x0 + x1) / 2.0, (y0 + y1) / 2.0)


# ---- 按压状态 ------------------------------------------------------
# 为什么按压只改几何、不改颜色：按下去是「这个键陷进去了」的空间事实，
# 换主题不该改变位移量；而「描边加粗加亮」属于配色，交给渲染层按主题 token 取色
# （见 body_canvas._pressed_style）。两边分工清楚，才不会有「按下的样子」散落在两处。
#
# 单位约定：depth 与 parts 用同一套坐标。图元已经 scale_parts 成像素时 depth 就是
# 像素；还停在归一化方格时 depth 就得是归一化小数（比如 0.01）。这一点必须写清，
# 否则「下移 1.5」在归一化图元上会把整块机身推出画面。

PRESSED_DEPTH = 1.5          # 默认下沉量，和 parts 同单位


def _shifted(part, dy):
    """把一个图元整体竖直移动 dy，返回新 dict（不动入参）。

    只改 y：按压是竖直下沉，改宽高会变成「被压扁」，那是另一种错误的视觉语言。
    """
    out = dict(part)
    pts = part.get("points")
    if pts is not None:
        out["points"] = tuple((x, y + dy) for x, y in pts)
    rect = part.get("rect")
    if rect is not None:
        x, y, w, h = rect
        out["rect"] = (x, y + dy, w, h)
    return out


def pressed_parts(parts, part_id, depth=PRESSED_DEPTH):
    """返回「part_id 被按下」后的新图元列表：该图元整体下移 depth，并标 pressed=True。

    纯函数，三条硬约束：
      1. 不改入参——返回的是新列表 + 新 dict（连未命中的图元也给副本），
         调用方可以放心把手里的旧列表留着做对比 / 撤销；
      2. 只动目标图元——其余图元除了被复制一份，字段值一个都不变；
      3. 找不到 part_id 就原样返回（不抛异常）——命中测试的结果可能来自上一次
         布局，多一次「按不到就什么都不发生」比让 UI 崩掉划算。
    重复调用会继续叠加位移（每次都是一次真实的「又按了一下」），不做幂等去重。
    """
    dy = float(depth)
    out = []
    for part in parts:
        if part.get("id") == part_id:
            pressed = _shifted(part, dy)
            pressed["pressed"] = True
            out.append(pressed)
        else:
            out.append(dict(part))
    return out


# ---- 拨盘刻度 ------------------------------------------------------
# 拨盘上那圈刻度点也是纯几何：给一个拨盘、给若干个归一化点，算转了几格之后
# 它们在哪。真机拨盘一格的刻度角度各家不同，这里取 15°纯属示意。

DIAL_TICK_DEG = 15.0            # 一格 = 15°（示意值，未与真机核对）
DIAL_MARK_RADIUS_RATIO = 0.62   # 刻度圈半径 / 拨盘短半径：贴盘沿内侧
DIAL_MARK_COUNT = 8             # 默认刻度个数（示意排布）


def _clamp01(value):
    """把归一化坐标夹进 0..1：旋转可能把点甩出单位方格，出界就贴边。"""
    if value < 0.0:
        return 0.0
    if value > 1.0:
        return 1.0
    return value


def rotate_marks(part, marks, ticks):
    """把归一化刻度点绕 part 中心旋转 ticks 格（一格 DIAL_TICK_DEG = 15°）。

    返回值是新列表，元素是 (x, y) 浮点元组，每个坐标都夹在 0..1 内；
    入参 marks 不被修改。坐标系 y 轴向下（与 Tk 一致），所以**正的 ticks 在屏幕上
    是顺时针**——这正好符合「往右拨拨盘，盘面刻度顺时针走」的直觉。
    空列表返回空列表；单点也照常转（退化情形不该是特例分支）。
    """
    cx, cy = part_center(part)
    rad = math.radians(float(ticks) * DIAL_TICK_DEG)
    cos_a = math.cos(rad)
    sin_a = math.sin(rad)
    out = []
    for (x, y) in marks:
        dx = x - cx
        dy = y - cy
        out.append((_clamp01(cx + dx * cos_a - dy * sin_a),
                    _clamp01(cy + dx * sin_a + dy * cos_a)))
    return out


def _raw_part(part_id):
    """在原始几何表里按 id 找一条图元（找不到返回 None）。"""
    for face in FACE_ORDER:
        for raw in _RAW_PARTS[face]:
            if raw["id"] == part_id:
                return raw
    return None


def dial_marks(part_id, count=DIAL_MARK_COUNT):
    """生成某个拨盘的 count 个均匀刻度点（归一化坐标，从正上方 12 点开始排）。

    纯几何、无随机：同样的入参永远得到同样的点列，测试才能逐位断言。
    刻度圈半径取短边的 DIAL_MARK_RADIUS_RATIO（贴着盘沿内侧），
    这样矩形拨盘（比如后拨盘）和椭圆拨盘都能用同一套规则。

    只接受 part_id 而不是 part：这里生成的是**归一化**刻度，必须配合作归一化的
    拨盘图元（body_parts 的原样输出）使用；已经 scale_parts 成像素的拨盘请把
    刻度一起按同样倍率缩放，否则中心和刻度圈会分属两套坐标系。
    """
    raw = _raw_part(part_id)
    if raw is None:
        raise ValueError("未知拨盘图元: %r" % (part_id,))
    n = int(count)
    if n < 1:
        raise ValueError("刻度数量必须 >= 1: %r" % (count,))
    cx, cy = part_center(raw)
    x0, y0, x1, y1 = part_bounds(raw)
    radius = DIAL_MARK_RADIUS_RATIO * min(x1 - x0, y1 - y0) / 2.0
    out = []
    for i in range(n):
        # 从 -90°（正上方）起算，等价于把第一个刻度画在 12 点位置。
        ang = -math.pi / 2.0 + 2.0 * math.pi * i / n
        out.append((_clamp01(cx + radius * math.cos(ang)),
                    _clamp01(cy + radius * math.sin(ang))))
    return out
