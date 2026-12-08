# -*- coding: utf-8 -*-
"""把 body.py 的图元画到 Tk Canvas 上的最小适配层。

为什么这层不 import tkinter：它只调用 canvas 对象的公开方法
（create_rectangle / create_polygon / create_oval / create_line / create_text /
delete），不引用任何 tkinter 的类。好处有三条：
  1. 没有显示器也能 import 并单测——用一个「只记录调用的假 canvas」就能断言画了什么；
  2. 将来换画布后端（甚至导出 SVG）时，替换的是这一层，不是几何层；
  3. 它不依赖 TkApp（不认窗口、不认事件），挂到主窗口还是单独的预览窗口都行。

约定：传进来的 parts 必须是**已经缩放成像素坐标**的（body.scale_parts /
body.compose_parts 的输出），本层不做任何坐标换算，也不改图元。
"""

from .body import PRESSED_STROKE_KEY, ROLE_STYLE, theme_tokens

# 本层画出来的所有 item 都带这个 tag，重画时按 tag 清场，
# 不会误删同一块画布上的其它内容（比如屏幕预览、状态提示）。
BODY_TAG = "k3ii-body"

# 按压反馈：描边加粗 1 像素 + 换成主题的按压高亮色（见 body.THEMES[...][PRESSED_STROKE_KEY]）。
# 为什么固定只加 1：按压只有「按下 / 松开」两档状态，画法也就只该有两档；
# 按得越久越粗是没有意义的假反馈。颜色不硬编码，是为了让 studio 主题下
# （浅色机身）能用深红、dark 主题下用近白，各自保持可辨。
PRESSED_WIDTH_STEP = 1


def _tokens(theme):
    """主题参数既可以是名字，也可以直接是 token dict（便于将来做运行时调色）。"""
    if isinstance(theme, dict):
        return dict(theme)
    return theme_tokens(theme)


def _rounded_polygon(x0, y0, x1, y1, radius):
    """圆角矩形的近似点列。

    Tk 没有原生圆角图元；行业惯用做法是用 8 个「切角点」+ smooth=True 让 Tk 的
    样条把角磨圆。它画的不是真圆弧（真圆弧得用 arc 拼），但机壳是示意装饰，
    这点误差换来的是一行代码，划算。radius 会被夹到不超过半宽/半高。
    """
    r = max(0.0, float(radius))
    r = min(r, (x1 - x0) / 2.0, (y1 - y0) / 2.0)
    if r <= 0.5:                      # 半径太小，直接当直角画，省得样条抖动
        return (x0, y0, x1, y0, x1, y1, x0, y1)
    return (x0 + r, y0, x1 - r, y0, x1, y0 + r, x1, y1 - r,
            x1 - r, y1, x0 + r, y1, x0, y1 - r, x0, y0 + r)


def _flat(points):
    out = []
    for (x, y) in points:
        out.append(x)
        out.append(y)
    return out


def _colors(part, tokens):
    """取一个图元的 (填充色, 描边色)。

    正常路径是图元自带颜色（body_parts 已经按主题解好了），这时 theme 参数只是
    「兜底」；只有裸图元（调用方自己拼、没带 fill/stroke）才按 role 回退查 theme。
    这样 draw_body 的 theme 参数既不是摆设，也不会默默把别人调好的配色改掉。
    """
    role = part.get("role", "body")
    fill_key, stroke_key = ROLE_STYLE.get(role, ROLE_STYLE["body"])
    fill = part.get("fill") or tokens.get(fill_key, "")
    if "stroke" in part:
        stroke = part.get("stroke")
    else:
        stroke = tokens.get(stroke_key) if stroke_key is not None else None
    return fill, stroke


def _pressed_style(part, tokens, stroke, width):
    """已按下的图元换成高亮描边并加粗一档；没按下就原样返回 (stroke, width)。

    颜色只从主题 token 取：几何层给出「按下了」这个事实（part["pressed"]），
    具体亮成什么颜色是主题的事，这一层不硬编码任何色值。
    主题里缺这个 token（调用方自造了半套 token dict）时退回 accent 描边，
    总比画得和松开时一模一样强；连 accent 都没有就干脆不改，
    宁可没有反馈也不能抛异常把整块机身画崩。
    """
    if not part.get("pressed"):
        return stroke, width
    pressed = tokens.get(PRESSED_STROKE_KEY) or tokens.get("accent_stroke")
    if not pressed:
        return stroke, width
    return pressed, width + PRESSED_WIDTH_STEP


def _draw_part(canvas, part, tokens, font, width, tags):
    """画一个图元，返回 Tk 给的 item id。"""
    kind = part.get("kind")
    fill, stroke = _colors(part, tokens)
    fill = fill or ""
    stroke = stroke or ""
    stroke, width = _pressed_style(part, tokens, stroke, width)
    rect = part.get("rect")

    if kind == "rect":
        x, y, w, h = rect
        return canvas.create_rectangle(x, y, x + w, y + h, fill=fill,
                                       outline=stroke, width=width, tags=tags)
    if kind == "roundrect":
        x, y, w, h = rect
        coords = _rounded_polygon(x, y, x + w, y + h, part.get("radius", 0.0))
        return canvas.create_polygon(*coords, fill=fill, outline=stroke,
                                     width=width, smooth=True, splinesteps=12,
                                     tags=tags)
    if kind == "ellipse":
        x, y, w, h = rect
        return canvas.create_oval(x, y, x + w, y + h, fill=fill,
                                  outline=stroke, width=width, tags=tags)
    if kind == "polygon":
        return canvas.create_polygon(*_flat(part["points"]), fill=fill,
                                     outline=stroke, width=width, tags=tags)
    if kind == "line":
        return canvas.create_line(*_flat(part["points"]), fill=stroke or fill,
                                  width=width, tags=tags)
    if kind == "text":
        (x, y), = part["points"]
        return canvas.create_text(x, y, text=part.get("text", ""),
                                  fill=fill, anchor=part.get("anchor", "center"),
                                  font=font, tags=tags)
    raise ValueError("不认识的图元类型: %r（id=%r）" % (kind, part.get("id")))


def draw_body(canvas, parts, theme="dark", clear=True, font=None, width=1, tags=()):
    """把 body.py 的图元画到 canvas 上，返回新建 item 的 id 列表。

    clear=True（默认）会先按 BODY_TAG 清掉上一次的机身——窗口重排 / 换主题时
    直接重画即可，不用自己管理 item 生命周期。
    font 只影响文字图元，None 表示用 Tk 默认字体。

    带 pressed=True 的图元（body.pressed_parts 的产物）会用主题里的按压色描边、
    并比其它图元粗 PRESSED_WIDTH_STEP 像素；描边为 None 的文字图元没有边可加粗，
    所以只保留原样文字色（文字的「按下」由几何下沉本身表达）。
    """
    tokens = _tokens(theme)
    base_tags = tuple(tags) + (BODY_TAG,)
    if clear:
        canvas.delete(BODY_TAG)
    items = []
    for part in parts:
        item_tags = base_tags + (str(part["id"]),)
        items.append(_draw_part(canvas, part, tokens, font, width, item_tags))
    return items
