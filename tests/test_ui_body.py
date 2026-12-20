# -*- coding: utf-8 -*-
"""机身外壳几何层的单测：纯函数，不需要 Tk、不需要显示器、不碰固件镜像。

断言原则和 tests/conftest.py 一致：每个数字都要能指回 body.py 里的常量，
或者一条可手算的换算（比如归一化 0.06 在 100 像素方格里就是 6），
不能只是「今天的输出」。
"""

import ast
import copy
import math
import pathlib

import pytest

from k3ii.ui import body
from k3ii.ui.body_canvas import BODY_TAG, draw_body

ROOT = pathlib.Path(__file__).resolve().parents[1]


# ---- 小工具 --------------------------------------------------------

def _parts(face=None, theme="dark"):
    return body.body_parts(face, theme)


def _part(parts, pid):
    for p in parts:
        if p["id"] == pid:
            return p
    raise AssertionError("找不到图元: %s" % pid)


def _points(part):
    pts = part.get("points")
    return tuple(pts) if pts else ()


def _rect(part):
    return part.get("rect")


def _bounds(part):
    """图元的包围盒 (x0, y0, x1, y1)；多边形逐点取极值。"""
    r = _rect(part)
    if r is not None:
        x, y, w, h = r
        return (x, y, x + w, y + h)
    pts = _points(part)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


class _FakeCanvas:
    """只记录调用的假画布。

    body_canvas 刻意不 import tkinter，所以这层能在 headless 环境里用假 canvas
    验证「画了什么」，这也是拆出适配层换来的好处之一。
    """

    def __init__(self):
        self.calls = []
        self._next = 0

    def _record(self, kind):
        def method(*args, **kwargs):
            self._next += 1
            self.calls.append((kind, args, kwargs, self._next))
            return self._next
        return method

    def __getattr__(self, name):
        if name.startswith("create_"):
            return self._record(name)
        raise AttributeError(name)

    def delete(self, *args):
        self.calls.append(("delete", args, {}, None))

    def creates(self):
        return [c for c in self.calls if c[0] != "delete"]


# ---- 几何表 --------------------------------------------------------

def test_three_faces_all_present():
    assert body.FACE_ORDER == ("front", "back", "top")
    total = 0
    for face in body.FACE_ORDER:
        parts = _parts(face)
        assert len(parts) >= 10, face          # 每一面都有足够的结构，不是占位
        assert all(p["face"] == face for p in parts)
        assert all(p["id"].startswith(face + ".") for p in parts)
        total += len(parts)
    assert len(_parts()) == total
    assert body.face_of(_parts()) == body.FACE_ORDER


def test_part_schema_is_complete():
    for face in body.FACE_ORDER:
        for p in _parts(face):
            assert isinstance(p["id"], str) and p["id"]
            assert p["kind"] in body.VALID_KINDS
            assert p["role"] in body.ROLE_STYLE
            assert isinstance(p["hittable"], bool)
            assert isinstance(p["fill"], str) and p["fill"].startswith("#")
            assert p["stroke"] is None or p["stroke"].startswith("#")
            if p["kind"] == "text":
                assert p["text"]
                assert len(_points(p)) == 1
                assert p["stroke"] is None     # 文字不描边，只有文字色
            elif p["kind"] in ("rect", "roundrect", "ellipse"):
                x, y, w, h = _rect(p)
                assert w > 0 and h > 0
            elif p["kind"] == "polygon":
                assert len(_points(p)) >= 3
            elif p["kind"] == "line":
                assert len(_points(p)) >= 2


def test_normalized_coordinates_within_unit_square():
    for face in body.FACE_ORDER:
        for p in _parts(face):
            for (x, y) in _points(p):
                assert 0.0 <= x <= 1.0, (face, p["id"], x)
                assert 0.0 <= y <= 1.0, (face, p["id"], y)
            r = _rect(p)
            if r is not None:
                x, y, w, h = r
                assert x >= 0.0 and y >= 0.0, (face, p["id"], r)
                assert x + w <= 1.0 + 1e-9, (face, p["id"], r)
                assert y + h <= 1.0 + 1e-9, (face, p["id"], r)


def test_part_ids_are_unique():
    ids = [p["id"] for p in _parts()]
    assert len(ids) == len(set(ids))


def test_body_parts_returns_fresh_dicts():
    first = _parts("front")
    first[0]["fill"] = "#000000"
    assert _parts("front")[0]["fill"] != "#000000"


# ---- 主题 ----------------------------------------------------------

def test_theme_tokens_complete_and_hex():
    assert body.theme_names() == ("dark", "studio")
    for name in body.theme_names():
        tokens = body.theme_tokens(name)
        assert set(body.THEME_KEYS) <= set(tokens), name
        for key in body.THEME_KEYS:
            value = tokens[key]
            assert isinstance(value, str) and len(value) == 7, (name, key)
            assert value.startswith("#")
            int(value[1:], 16)                 # 必须真的是 #rrggbb


def test_theme_tokens_returns_copy():
    tokens = body.theme_tokens("dark")
    tokens["body_fill"] = "#ffffff"
    assert body.theme_tokens("dark")["body_fill"] != "#ffffff"


def test_unknown_theme_or_face_raises():
    with pytest.raises(ValueError):
        body.theme_tokens("neon")
    with pytest.raises(ValueError):
        body.body_parts("side")
    with pytest.raises(ValueError):
        body.body_parts("front", theme="neon")


def test_theme_actually_changes_colors():
    dark = _part(_parts("front", "dark"), "front.outline")
    studio = _part(_parts("front", "studio"), "front.outline")
    assert dark["fill"] != studio["fill"]
    assert dark["stroke"] != studio["stroke"]
    assert dark["fill"] == body.theme_tokens("dark")["body_fill"]
    assert studio["fill"] == body.theme_tokens("studio")["body_fill"]
    # 文字色来自 text / muted token，两套主题都要有
    label = _part(_parts("front", "studio"), "front.brand")
    assert label["fill"] == body.theme_tokens("studio")["text"]


# ---- 缩放 ----------------------------------------------------------

def test_scale_parts_maps_unit_square_exactly():
    parts = body.scale_parts(_parts("front"), (0, 0, 100, 100))
    outline = _part(parts, "front.outline")
    assert outline["points"][0] == (6, 88)          # (0.06, 0.88) * 100
    assert _part(parts, "front.lug_l")["rect"] == (4, 50, 2, 12)
    assert _part(parts, "front.model")["points"] == ((79, 80),)


def test_scale_parts_keeps_aspect_and_centers():
    box = (0, 0, 400, 200)
    parts = body.scale_parts(_parts("front"), box)
    outline = _part(parts, "front.outline")
    xs = [p[0] for p in outline["points"]]
    ys = [p[1] for p in outline["points"]]
    # 等比倍率 k = min(400, 200) = 200，横向居中偏移 (400-200)/2 = 100
    assert (min(xs), max(xs)) == (112, 288)         # 0.06 / 0.94
    assert (min(ys), max(ys)) == (32, 176)          # 0.16 / 0.88
    ring = _part(parts, "front.mount_ring")["rect"]
    src = _part(_parts("front"), "front.mount_ring")["rect"]
    assert abs((ring[2] / ring[3]) - (src[2] / src[3])) < 0.05


def test_scaled_parts_stay_inside_box():
    boxes = ((0, 0, 640, 240), (12, 34, 301, 177), (5, 5, 40, 400))
    for box in boxes:
        for keep in (True, False):
            for face in body.FACE_ORDER:
                for p in body.scale_parts(_parts(face), box, keep_aspect=keep):
                    x0, y0, x1, y1 = _bounds(p)
                    assert box[0] <= x0 and x1 <= box[0] + box[2], (face, p["id"], box)
                    assert box[1] <= y0 and y1 <= box[1] + box[3], (face, p["id"], box)


def test_scale_parts_does_not_mutate_source():
    src = _parts("top")
    snapshot = [(p["id"], _points(p), _rect(p)) for p in src]
    body.scale_parts(src, (0, 0, 200, 200))
    assert [(p["id"], _points(p), _rect(p)) for p in src] == snapshot


def test_scale_parts_rejects_bad_box():
    for box in ((0, 0, 0, 10), (0, 0, 10, 0), (0, 0, -5, 10)):
        with pytest.raises(ValueError):
            body.scale_parts(_parts("front"), box)


def test_layout_faces_inside_and_disjoint():
    box = (20, 10, 600, 240)
    panels = body.layout_faces(box, gap=10)
    assert set(panels) == set(body.FACE_ORDER)
    for name, (x, y, w, h) in panels.items():
        assert w > 0 and h > 0, name
        assert x >= box[0] and y >= box[1], name
        assert x + w <= box[0] + box[2], name
        assert y + h <= box[1] + box[3], name
    ordered = [panels[n] for n in body.FACE_ORDER]
    for left, right in zip(ordered, ordered[1:]):
        assert left[0] + left[2] <= right[0]     # 三块面板不重叠，按前/背/顶排列


def test_layout_faces_rejects_too_narrow_box():
    with pytest.raises(ValueError):
        body.layout_faces((0, 0, 2, 100))      # 三块面板各 1 像素都放不下
    with pytest.raises(ValueError):
        body.layout_faces((0, 0, 100, 0))


def test_compose_parts_inside_each_panel():
    box = (20, 10, 600, 240)
    panels = body.layout_faces(box, gap=10)
    parts = body.compose_parts(box, gap=10)
    assert body.face_of(parts) == body.FACE_ORDER
    assert len(parts) == sum(len(_parts(f)) for f in body.FACE_ORDER)
    for p in parts:
        px, py, pw, ph = panels[p["face"]]
        x0, y0, x1, y1 = _bounds(p)
        assert px <= x0 and x1 <= px + pw, (p["face"], p["id"])
        assert py <= y0 and y1 <= py + ph, (p["face"], p["id"])


# ---- 命中测试 ------------------------------------------------------

def test_hit_parts_positive_and_negative():
    front = _parts("front")
    assert body.hit_parts(front, 0.16, 0.60) == "front.grip"
    assert body.hit_parts(front, 0.50, 0.62) == "front.mount_ring"
    assert body.hit_parts(front, 0.79, 0.80) == "front.outline"   # 文字不可命中
    assert body.hit_parts(front, 0.50, 0.05) is None              # 五棱镜上方是空的
    assert body.hit_parts(front, 0.02, 0.50) is None              # 机身左侧之外
    assert body.hit_parts([], 0.50, 0.50) is None


def test_hit_parts_skips_non_hittable_glass():
    front = _parts("front")
    glass = _part(front, "front.mount_glass")
    assert glass["hittable"] is False
    gx, gy, gw, gh = glass["rect"]
    # 点镜头中心穿透玻璃，落到下面的卡口环
    assert body.hit_parts(front, gx + gw / 2.0, gy + gh / 2.0) == "front.mount_ring"


def test_hit_parts_topmost_wins():
    back = _parts("back")
    dpad = _part(back, "back.dpad")["rect"]
    assert body.hit_parts(back, 0.80, 0.655) == "back.ok"         # 确认键盖在方向键上
    x, y, w, h = dpad
    assert body.hit_parts(back, x + 0.10 * w, y + 0.5 * h) == "back.dpad"


def test_top_dials_and_shutter_have_separate_regions():
    top = _parts("top")
    ids = ("top.shutter", "top.rear_dial", "top.mode_dial")
    rects = {}
    for pid in ids:
        part = _part(top, pid)
        assert part["hittable"] is True
        rects[pid] = part["rect"]
        x, y, w, h = rects[pid]
        assert body.hit_parts(top, x + w / 2.0, y + h / 2.0) == pid
    for a in ids:
        for b in ids:
            if a == b:
                continue
            ax, ay, aw, ah = rects[a]
            bx, by, bw, bh = rects[b]
            overlapped = not (ax + aw <= bx or bx + bw <= ax
                              or ay + ah <= by or by + bh <= ay)
            assert not overlapped, (a, b)


def test_hit_parts_after_scaling():
    top = body.scale_parts(_parts("top"), (0, 0, 200, 200))
    for pid in ("top.shutter", "top.rear_dial", "top.mode_dial"):
        x, y, w, h = _part(top, pid)["rect"]
        assert body.hit_parts(top, x + w / 2.0, y + h / 2.0) == pid
    # 缩放后机身外仍是空的（像素坐标）
    assert body.hit_parts(top, 1, 1) is None


# ---- 渲染适配层 ----------------------------------------------------

def test_ui_modules_do_not_import_tkinter():
    for name in ("body.py", "body_canvas.py"):
        path = ROOT / "k3ii" / "ui" / name
        tree = ast.parse(path.read_text(encoding="utf-8"))
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(a.name.split(".")[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        assert "tkinter" not in imported, name


def test_draw_body_emits_one_item_per_part():
    parts = body.compose_parts((0, 0, 600, 240), "dark", gap=10)
    canvas = _FakeCanvas()
    items = draw_body(canvas, parts, "dark")
    assert len(items) == len(parts)
    creates = canvas.creates()
    assert len(creates) == len(parts)
    kinds = {}
    for kind, _args, kwargs, _iid in creates:
        kinds[kind] = kinds.get(kind, 0) + 1
        assert BODY_TAG in kwargs["tags"]
    assert kinds["create_polygon"] >= 3        # 轮廓 + 五棱镜 + 圆角控件
    assert kinds["create_rectangle"] >= 1
    assert kinds["create_oval"] >= 1
    assert kinds["create_text"] >= 1


def test_draw_body_clears_by_tag_and_takes_theme_dict():
    parts = body.scale_parts(_parts("front", "studio"), (0, 0, 200, 200))
    canvas = _FakeCanvas()
    draw_body(canvas, parts, body.theme_tokens("studio"))
    assert canvas.calls[0][0] == "delete"
    assert canvas.calls[0][1] == (BODY_TAG,)
    first_create = canvas.creates()[0]
    assert first_create[2]["fill"] == body.theme_tokens("studio")["body_fill"]

    canvas2 = _FakeCanvas()
    draw_body(canvas2, parts, "studio", clear=False)
    assert canvas2.calls[0][0] != "delete"
    assert len(canvas2.creates()) == len(parts)


def test_draw_body_theme_is_the_fallback_for_bare_parts():
    # 裸图元（调用方自己拼、没带颜色）按 role 回退到 theme 取色；
    # 这也是 draw_body 收 theme 参数的实际用途。
    bare = [{"id": "x.rect", "kind": "rect", "role": "accent", "hittable": False,
             "rect": (10, 10, 20, 20)}]
    canvas = _FakeCanvas()
    draw_body(canvas, bare, "studio", clear=False)
    fill, stroke = canvas.creates()[0][2]["fill"], canvas.creates()[0][2]["outline"]
    assert fill == body.theme_tokens("studio")["accent_fill"]
    assert stroke == body.theme_tokens("studio")["accent_stroke"]


def test_draw_body_rejects_unknown_kind():
    bad = [{"id": "x.y", "kind": "blob", "role": "body", "hittable": False,
            "fill": "#ffffff", "stroke": None}]
    with pytest.raises(ValueError):
        draw_body(_FakeCanvas(), bad, "dark", clear=False)

# ---- 按压状态 ------------------------------------------------------
# 按压是纯几何 + 一个状态标记：几何层只负责「沉下去多少」和「标记它被按下了」，
# 具体怎么变亮由 body_canvas 按主题 token 决定。下面的断言都针对这两件事本身。

def _scaled(face="back", size=200, theme="dark"):
    return body.scale_parts(_parts(face, theme), (0, 0, size, size))


def test_pressed_parts_does_not_mutate_input():
    src = _scaled("back")
    before = copy.deepcopy(src)                 # 深拷贝快照：逐字段比较才叫「没改」
    out = body.pressed_parts(src, "back.ok")
    assert src == before                        # 入参一个字段都不许变
    assert out is not src                       # 返回的是新列表
    assert [id(a) for a in out] != [id(b) for b in src]   # 连 dict 也不共享
    assert "pressed" not in _part(src, "back.ok")


def test_pressed_parts_only_moves_target_part():
    src = _scaled("back")
    out = body.pressed_parts(src, "back.ok", depth=3)
    assert [p["id"] for p in out] == [p["id"] for p in src]   # 顺序不变
    for a, b in zip(src, out):
        if a["id"] == "back.ok":
            assert a != b                       # 目标图元必须变了
        else:
            assert a == b                       # 其余图元逐字段完全一致


def test_pressed_parts_shifts_geometry_down_by_depth():
    src = _scaled("back")
    ox, oy, ow, oh = _part(src, "back.ok")["rect"]
    x, y, w, h = _part(body.pressed_parts(src, "back.ok", depth=4), "back.ok")["rect"]
    assert (x, y, w, h) == (ox, oy + 4, ow, oh)     # 只动 y，宽高不变（不是压扁）

    # points 类图元同样整体下移，x 坐标一点不动
    top = _scaled("top")
    src_pts = _part(top, "top.outline")["points"]
    new_pts = _part(body.pressed_parts(top, "top.outline", depth=2),
                    "top.outline")["points"]
    assert new_pts == tuple((px, py + 2) for px, py in src_pts)

    # 默认下沉量就是 body.PRESSED_DEPTH = 1.5
    assert body.PRESSED_DEPTH == 1.5
    default = _part(body.pressed_parts(src, "back.ok"), "back.ok")
    assert default["rect"][1] == oy + 1.5


def test_pressed_parts_marks_pressed_flag_on_target_only():
    out = body.pressed_parts(_parts("back"), "back.menu")
    assert [p["id"] for p in out if p.get("pressed")] == ["back.menu"]
    assert _part(out, "back.menu")["pressed"] is True
    # 未被按下的图元不应该凭空多出 pressed 键（否则「是否按下」就说不清了）
    assert all("pressed" not in p for p in out if p["id"] != "back.menu")


def test_pressed_parts_unknown_id_returns_unchanged():
    src = _parts("front")
    before = copy.deepcopy(src)
    out = body.pressed_parts(src, "front.no_such_part")
    assert out == before                        # 原样返回，不抛异常
    assert not any(p.get("pressed") for p in out)
    assert body.pressed_parts([], "whatever") == []


def test_pressed_parts_keeps_theme_colors_and_radius():
    src = _parts("back", "studio")
    out = body.pressed_parts(src, "back.card_door", depth=2)
    a, b = _part(src, "back.card_door"), _part(out, "back.card_door")
    for key in ("kind", "role", "face", "fill", "stroke", "radius", "hittable"):
        assert b[key] == a[key], key            # 按压不改配色，只改几何


# ---- 拨盘刻度旋转 --------------------------------------------------
# 用 0 / 90 / 180 度三档手算验证：y 轴向下，所以正 ticks 在屏幕上顺时针。

def _top_part(pid):
    return _part(_parts("top"), pid)


def test_rotate_marks_zero_ticks_is_identity():
    dial = _top_part("top.mode_dial")
    marks = body.dial_marks("top.mode_dial", 8)
    same = body.rotate_marks(dial, marks, 0)
    assert len(same) == len(marks)
    for got, want in zip(same, marks):
        assert got[0] == pytest.approx(want[0], abs=1e-12)
        assert got[1] == pytest.approx(want[1], abs=1e-12)


def test_rotate_marks_quarter_and_half_turn():
    # top.mode_dial rect = (0.795, 0.575, 0.100, 0.135)，中心可手算成 (0.845, 0.6425)
    dial = _top_part("top.mode_dial")
    assert body.part_center(dial) == pytest.approx((0.845, 0.6425))
    east = [(0.845 + 0.03, 0.6425)]             # 中心正右方 0.03 处的一个刻度
    quarter = body.rotate_marks(dial, east, 6)  # 6 格 * 15° = 90°
    half = body.rotate_marks(dial, east, 12)    # 12 格 * 15° = 180°
    assert quarter[0] == pytest.approx((0.845, 0.6425 + 0.03), abs=1e-9)
    assert half[0] == pytest.approx((0.845 - 0.03, 0.6425), abs=1e-9)
    # 45° 这一档顺带固定旋转公式的方向（顺时针 = x 增大 y 增大）
    diag = body.rotate_marks(dial, east, 3)[0]
    assert diag == pytest.approx((0.845 + 0.03 * math.cos(math.pi / 4),
                                  0.6425 + 0.03 * math.sin(math.pi / 4)), abs=1e-9)


def test_rotate_marks_negative_ticks_goes_counter_clockwise():
    dial = _top_part("top.mode_dial")
    out = body.rotate_marks(dial, [(0.845 + 0.03, 0.6425)], -6)
    assert out[0] == pytest.approx((0.845, 0.6425 - 0.03), abs=1e-9)


def test_rotate_marks_clamps_into_unit_square():
    dial = _top_part("top.mode_dial")
    marks = [(-0.5, -0.5), (1.8, 0.5), (0.5, 3.0)]
    out = body.rotate_marks(dial, marks, 3)
    assert len(out) == len(marks)
    for x, y in out:
        assert 0.0 <= x <= 1.0, (x, y)
        assert 0.0 <= y <= 1.0, (x, y)


def test_rotate_marks_empty_and_single_point():
    dial = _top_part("top.mode_dial")
    assert body.rotate_marks(dial, [], 3) == []          # 空刻度不是错误
    one = body.dial_marks("top.mode_dial", 1)
    out = body.rotate_marks(dial, one, 1)                # 单点退化也不许崩
    assert len(out) == 1
    assert out[0] != one[0]                             # 15° 确实转了点东西


def test_rotate_marks_does_not_mutate_input_marks():
    dial = _top_part("top.mode_dial")
    marks = body.dial_marks("top.mode_dial", 8)
    before = [tuple(m) for m in marks]
    body.rotate_marks(dial, marks, 5)
    assert [tuple(m) for m in marks] == before


# ---- 拨盘刻度生成 --------------------------------------------------

def test_dial_marks_count_and_uniform_spacing():
    marks = body.dial_marks("top.mode_dial", 8)
    assert len(marks) == 8
    cx, cy = body.part_center(_top_part("top.mode_dial"))
    radii = [math.hypot(x - cx, y - cy) for x, y in marks]
    assert max(radii) - min(radii) < 1e-12               # 全落在同一个刻度圈上
    chords = []
    for i in range(len(marks)):
        x0, y0 = marks[i]
        x1, y1 = marks[(i + 1) % len(marks)]
        chords.append(math.hypot(x1 - x0, y1 - y0))
    assert max(chords) - min(chords) < 1e-12             # 相邻弦长相等 = 均匀
    for x, y in marks:
        assert 0.0 <= x <= 1.0 and 0.0 <= y <= 1.0


def test_dial_marks_count_variants_and_errors():
    assert body.DIAL_MARK_COUNT == 8
    assert len(body.dial_marks("top.mode_dial")) == 8    # 默认个数
    assert len(body.dial_marks("top.mode_dial", 1)) == 1
    assert len(body.dial_marks("top.mode_dial", 12)) == 12
    first = body.dial_marks("top.mode_dial", 1)[0]
    cx, cy = body.part_center(_top_part("top.mode_dial"))
    assert first[0] == pytest.approx(cx, abs=1e-12)      # 第一个刻度在 12 点方向
    assert first[1] < cy
    with pytest.raises(ValueError):
        body.dial_marks("top.no_such_dial", 8)           # 未知拨盘
    with pytest.raises(ValueError):
        body.dial_marks("top.mode_dial", 0)              # 数量必须 >= 1


# ---- 渲染按压态 ----------------------------------------------------

def _by_id(canvas):
    """把假画布的调用按图元 id 索引（draw_body 会把 id 作为最后一个 tag）。"""
    out = {}
    for kind, args, kwargs, _iid in canvas.creates():
        out[kwargs["tags"][-1]] = (kind, args, kwargs)
    return out


def test_theme_defines_pressed_stroke_token():
    assert "pressed_stroke" in body.THEME_KEYS
    for name in body.theme_names():
        tokens = body.theme_tokens(name)
        assert tokens.get("pressed_stroke"), name
        # 按压色必须和普通描边不同，否则「加亮」等于没做
        assert tokens["pressed_stroke"] != tokens["body_stroke"], name
        assert tokens["pressed_stroke"] != tokens["panel_stroke"], name


def test_draw_body_pressed_part_uses_brighter_thicker_stroke():
    parts = _scaled("back", size=240)
    plain, hot = _FakeCanvas(), _FakeCanvas()
    draw_body(plain, parts, "dark", clear=False)
    draw_body(hot, body.pressed_parts(parts, "back.ok", depth=2), "dark", clear=False)

    kind0, _args0, kw0 = _by_id(plain)["back.ok"]
    kind1, _args1, kw1 = _by_id(hot)["back.ok"]
    pressed = body.theme_tokens("dark")["pressed_stroke"]
    # back.ok 是 roundrect（圆角用平滑多边形近似，见 body_canvas._rounded_polygon），
    # 按下只该改描边颜色和线宽，图元类型不能变。
    assert kind0 == kind1 == "create_polygon"
    assert kw1["outline"] == pressed                     # 取自主题 token，不是硬编码
    assert kw1["outline"] != kw0["outline"]
    assert kw1["width"] == kw0["width"] + 1              # 只加粗一档
    assert kw1["width"] == 2                             # 默认 width=1 -> 按下 2


def test_draw_body_pressed_leaves_other_items_alone():
    parts = _scaled("back", size=240)
    plain, hot = _FakeCanvas(), _FakeCanvas()
    draw_body(plain, parts, "dark", clear=False)
    draw_body(hot, body.pressed_parts(parts, "back.ok", depth=2), "dark", clear=False)
    a, b = _by_id(plain), _by_id(hot)
    assert set(a) == set(b)
    for pid in ("back.outline", "back.dpad", "back.lcd", "back.menu"):
        assert a[pid] == b[pid], pid                     # 没按下的图元画法完全不变


def test_draw_body_pressed_with_custom_theme_dict():
    bare = [{"id": "x.rect", "kind": "rect", "role": "accent", "hittable": True,
             "rect": (10, 10, 20, 20), "pressed": True}]
    canvas = _FakeCanvas()
    draw_body(canvas, bare, "studio", clear=False)
    kwargs = canvas.creates()[0][2]
    assert kwargs["outline"] == body.theme_tokens("studio")["pressed_stroke"]
    assert kwargs["width"] == 2


def test_draw_body_unpressed_part_keeps_plain_stroke():
    bare = [{"id": "x.rect", "kind": "rect", "role": "accent", "hittable": True,
             "rect": (10, 10, 20, 20)}]
    canvas = _FakeCanvas()
    draw_body(canvas, bare, "studio", clear=False)
    kwargs = canvas.creates()[0][2]
    assert kwargs["outline"] == body.theme_tokens("studio")["accent_stroke"]
    assert kwargs["width"] == 1

