# -*- coding: utf-8 -*-
"""固件字库菜单页（B2 档的"排版宿主 / 像素固件"混合层）。

分工（必须写清楚，界面与文档都要照这个说法）：
  * **像素**：固件自己的 draw_string 0x0282AC54 + 字库 0x029E1170/0x029E1314 画出；
  * **排版与内容**：宿主决定（标题、条目、选中项、坐标）；
  * **触发**：宿主（本项目的稳态运行里没有界面任务被调度，见 v12.0 §1.2 F1）。

为什么这样做而不是等调度器：60,000,000 条稳态窗口里 14 个界面站点全部 0 命中
（_analysis/m14_b0_watch.py）。等不到调用者时，唯一既零补丁又能得到"固件画的像素"的路
就是宿主触发固件绘图核心 —— 本模块把这条路做成一个可用页面，并如实标注为「固件字库渲染 · 宿主触发（非自然调度）」。

页面模型是纯数据 + 纯函数，因此可以脱离模拟器单测（见 tests/test_ui_fwmenu.py）。
"""

MENU_STRIDE = 384          # 16 字符格 × 24 px
MENU_LINES = 6             # 标题 + 4 个条目 + 底部提示行

COLOR_WHITE = "white"
COLOR_BLACK = "black"
COLOR_GREEN = "green"
COLOR_ORANGE = "orange"
COLOR_GREY = "grey"
COLOR_CYAN = "cyan"

DEFAULT_TITLE = "DISPLAY"

# 条目**取自固件自己的界面文本库**（_analysis/ui_strings_all.txt，6,361 行、12 个语言段），
# 不是我们自己编的英文；地址是解码时所处的镜像位置，便于复核。
FIRMWARE_STRING_SOURCES = {
    "SHARPNESS": "0x02E4C369",
    "SATURATION": "0x02E4C340",
    "CONTRAST": "0x02E008F4",
    "Brightness": "0x02E4C66E",
    "CANCEL": "0x02E4BAFD",
    "ENTER": "0x02E0226E",
    "FORMAT": "0x02E17FAE",
    "RESET": "0x02E02607",
    "Date": "0x02DFB6D1",
    "Time": "0x02E4BE10",
}
DEFAULT_ITEMS = ("SHARPNESS", "SATURATION", "CONTRAST", "Brightness")

LABEL_MENU = "固件字库渲染 · 排版与触发由宿主（非自然调度）"


class MenuModel:
    """一页菜单的状态：标题、条目、选中项。纯数据，不碰模拟器。"""

    def __init__(self, title=DEFAULT_TITLE, items=None, selected=0):
        self.title = str(title)
        self.items = list(DEFAULT_ITEMS if items is None else items)
        if not self.items:
            raise ValueError("菜单至少要有一个条目")
        self.selected = int(selected) % len(self.items)

    # ---- 操作 ----------------------------------------------------
    def move(self, delta):
        "移动选中项（循环）。返回新的选中下标。"
        self.selected = (self.selected + int(delta)) % len(self.items)
        return self.selected

    def choose(self):
        "当前选中的条目文本。"
        return self.items[self.selected]

    # ---- 视图 ----------------------------------------------------
    def page(self, hint=None):
        """排成 [(文本, 前景色, 背景色, 是否选中)]，供渲染器逐行画。

        选中项用"反显"（白底黑字）—— 就是固件自己画出来的高亮，不是宿主另画的矩形。
        """
        rows = [(self.title, COLOR_CYAN, COLOR_BLACK, False)]
        for i, item in enumerate(self.items):
            sel = (i == self.selected)
            rows.append((item, COLOR_BLACK if sel else COLOR_GREY,
                         COLOR_WHITE if sel else COLOR_BLACK, sel))
        if hint:
            rows.append((hint, COLOR_ORANGE, COLOR_BLACK, False))
        return rows


def page_height(lines=MENU_LINES):
    "渲染出的像素高度（每行 48 px）。"
    return 48 * int(lines)


def render_page(drawer, model, hint=None, lines=None):
    """把一个菜单页画成像素缓冲（调用方给的 drawer 必须是固件的 draw_string 包装）。

    返回 (buf, rows)；buf 是 stride*48*lines*4 字节的 32bpp 缓冲。
    """
    from ..host import fwtext as FT

    rows = model.page(hint=hint)
    total = len(rows)
    if lines is not None and total > int(lines):
        raise ValueError("条目太多：%d 行装不下 %d 行" % (total, int(lines)))
    palette = {COLOR_WHITE: FT.WHITE, COLOR_BLACK: FT.BLACK, COLOR_GREEN: FT.GREEN,
               COLOR_ORANGE: FT.ORANGE, COLOR_GREY: FT.LIGHT_GREY, COLOR_CYAN: FT.CYAN}
    buf = None
    for i, (text, fg, bg, _sel) in enumerate(rows):
        buf = drawer.draw(text, 0, i, lines=total,
                          color=palette.get(fg, FT.WHITE),
                          bg=palette.get(bg, FT.BLACK),
                          clear=(i == 0))
    return buf, rows


def truncate_to_width(text, stride=MENU_STRIDE):
    "按固件字库的字宽（24 px/字）截断，避免画到缓冲外（实测会折到下一行）。"
    limit = int(stride) // 24
    return text[:limit]
