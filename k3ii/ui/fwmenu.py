# -*- coding: utf-8 -*-
"""固件字库菜单页（B2 档的"排版宿主 / 像素固件"混合层）。

分工（必须写清楚，界面与文档都要照这个说法；R01 之后细化为五级标注）：
  * **像素**：固件自己的 draw_string 0x0282AC54 + 字库 0x029E1170/0x029E1314 画出；
  * **文案**：固件文本库**原文**（k3ii/ui/fwstrings.py 给出镜像地址，测试逐条回读校验）；
  * **排版**（坐标/行号/高亮反显）：宿主决定；
  * **层级与选中项**：宿主决定（真机菜单树未解，见下）；
  * **触发**：宿主（本项目的稳态运行里没有界面任务被调度，见 v12.0 §1.2 F1）。

为什么这样做而不是等调度器：60,000,000 条稳态窗口里 14 个界面站点全部 0 命中
（_analysis/m14_b0_watch.py）。等不到调用者时，唯一既零补丁又能得到"固件画的像素"的路
就是宿主触发固件绘图核心 —— 本模块把这条路做成一个可用页面，并如实标注为「固件字库渲染 · 宿主触发（非自然调度）」。

页面模型是纯数据 + 纯函数，因此可以脱离模拟器单测（见 tests/test_ui_fwmenu.py）。

页面栈（二级菜单）与按键语义的诚实边界：
  * `MenuStack` 只描述**界面行为**（进入子页、返回上级、面包屑），不是模拟器的一部分；
  * 子页里的条目照样**只能来自固件文本库**（FIRMWARE_STRING_SOURCES），但**层级是演示**：
    真机菜单树未解，这里不冒充相机的菜单结构；
  * 按键（m46 起）：四向键 4WU/4WD（上/下移）、4WOK（确认进入）、MENU(KEY90)（菜单中返回上一级）。
    键名来自固件 CSwitchTestMode 的打印名（4WU/4WD/4WL/4WR/4WOK），MENU 来自固件开关 0x20 的名字；
    动作依据 K-3 II 官方手册 PDF p.11：「OK button (E) ... confirm the selected item」
    「Four-way controller ... move the cursor or change the item」「MENU button (F) ... Press this
    button while the menu is displayed to return to the previous screen」。
    **但**：把这套键接到这个宿主演示菜单上、以及「上/下」与列表行的对应，仍是界面演示/推断
    （真机菜单树未解，未验证——无实机；映射属推测）；S1/S2/AF/DISP/KEY91 在菜单页不动作。
"""

MENU_STRIDE = 384          # 16 字符格 × 24 px
MENU_LINES = 6             # 标题 + 4 个条目 + 底部提示行

COLOR_WHITE = "white"
COLOR_BLACK = "black"
COLOR_GREEN = "green"
COLOR_ORANGE = "orange"
COLOR_GREY = "grey"
COLOR_CYAN = "cyan"

# ---- 文案：全部来自固件文本库原文（R01，2026-12-13）----------------------
# 键 = 固件原文（**混合大小写，按镜像字节**），值 = 镜像地址。
# 出处与回读校验见 k3ii/ui/fwstrings.py：`verify()` 每次测试都会把地址里的镜像字节
# 解码出来与键名逐字节比对（tests/test_ui_fwstrings.py）。
# 旧版本这里是宿主手抄的 10 条**全大写**串（"SHARPNESS"），是宿主强行转大写的近似，
# 2026-12-13 已按镜像原文改正（字库有独立小写字形，实测差 2,138 像素）。
from .fwstrings import CATALOG as _FW_CATALOG, PAGES as _FW_PAGES

FIRMWARE_STRING_SOURCES = {name: "0x%08X" % addr for name, addr in _FW_CATALOG.items()}

DEFAULT_TITLE = "Parameter Adj."
DEFAULT_ITEMS = ("Date Format", "World Time", "Composite Mode", "Text Size")

LABEL_MENU = "固件字库渲染 · 文案固件原文/排版与触发宿主（非自然调度）"

# ---- 页面栈（二级菜单）与面包屑 ---------------------------------------
# ⚠ 2026-12-13 实测（_analysis/m22_r02_place.py）：固件 draw_string 的列参数**不是 0 基**——
#   起点像素 = 24 * (col + 1)，也就是 col=0 时左边留**一格**（24 px）空白；
#   若 24*(col+1) + 24*len 会超出缓冲右边界，起点退回 0（实测 len=15/col=1 -> 从 0 起画）。
#   所以一行真正能放下的最多是 (MENU_STRIDE // 24 - 1) = 15 个字符格，**不是 16**。
#   这个规则是固件自己的排版行为（R02 的第一条），宿主只是照它算。
BREADCRUMB_CELLS = MENU_STRIDE // 24 - 1    # 15（首格是固件留的左边距）
BREADCRUMB_SEP = " > "
BREADCRUMB_FOLD = ".."                      # 上层被折叠时的标记（当前页永远保留）
BREADCRUMB_FOLD_PREFIX = BREADCRUMB_FOLD + BREADCRUMB_SEP   # ".. > "：折叠后仍保留分隔符样式
BREADCRUMB_FOLD_TIGHT = BREADCRUMB_FOLD + ">"               # "..>"：宽一格时退而求其次

# 子页条目同样**只用固件文本库里的原文**（见 fwstrings.CATALOG 与测试）；
# 但层级/顺序是演示用的，不代表真机菜单树 —— 真机菜单结构未解，这里不冒充。
SUBMENU_ITEMS = {page["title"]: tuple(page["items"]) for page in _FW_PAGES}

# 四向键/MENU 的动作有手册 p.11 依据、键名有固件开关名依据；但接在宿主演示菜单上仍是推断
# （真机菜单树未解，未实机验证）。写成一个常量是为了让测试能钉住这句话，避免被悄悄改成"已验证"。
KEY_SEMANTICS_NOTE = "四向键/MENU 接宿主演示菜单仍是推断（映射属推测）：手册 p.11 有动作描述；真机菜单树未解，未验证（无实机）"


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
    def page(self, hint=None, title=None):
        """排成 [(文本, 前景色, 背景色, 是否选中)]，供渲染器逐行画。

        选中项用"反显"（白底黑字）—— 就是固件自己画出来的高亮，不是宿主另画的矩形。
        title 用来覆盖标题行：二级页要显示面包屑（".. > SHARPNESS"），
        省略时仍显示本页自己的标题。
        """
        rows = [(self.title if title is None else str(title),
                 COLOR_CYAN, COLOR_BLACK, False)]
        for i, item in enumerate(self.items):
            sel = (i == self.selected)
            rows.append((item, COLOR_BLACK if sel else COLOR_GREY,
                         COLOR_WHITE if sel else COLOR_BLACK, sel))
        if hint:
            rows.append((hint, COLOR_ORANGE, COLOR_BLACK, False))
        return rows


class MenuPage(MenuModel):
    """带子页的一页菜单：children 是 {条目文本: 子页}。

    为什么用条目文本而不是下标做键：条目本身就是固件文本库里的字符串，
    用文本当键时"这一项有没有子页"在数据里一眼可见，也不会因为重排条目而错位。
    """

    def __init__(self, title=DEFAULT_TITLE, items=None, selected=0, children=None):
        super().__init__(title=title, items=items, selected=selected)
        self.children = {str(k): v for k, v in (children or {}).items()}
        for name in self.children:
            if name not in self.items:
                raise ValueError("子页 %r 不在本页条目里" % name)

    def child(self):
        "当前选中项的子页；没有就返回 None（不在别处猜子页）。"
        return self.children.get(self.choose())

    def has_child(self):
        return self.child() is not None


class MenuStack:
    """页面栈：进入子页 / 返回上级 / 面包屑。纯数据，不碰模拟器。

    返回语义（这是**界面行为**，不等于真机按键功能）：
      * enter()：当前项有子页就进入并返回 True，没有就原地不动返回 False；
      * back()：在子页就回上级并返回 True，在根页原地不动返回 False（不抛异常）。
    每一页各自保存自己的选中项：返回上级时不会把上级的选中项冲掉。
    """

    def __init__(self, root=None):
        self.pages = [root if root is not None else MenuPage()]

    # ---- 栈本身 --------------------------------------------------
    @property
    def depth(self):
        return len(self.pages)

    def current(self):
        return self.pages[-1]

    def push(self, page):
        if page is None:
            raise ValueError("子页不能为空")
        self.pages.append(page)
        return True

    def pop(self):
        "返回上级（等价于 back，名字对齐栈的习惯叫法）。"
        return self.back()

    # ---- 代理到当前页：渲染器和屏幕源只认 MenuModel 的接口 --------
    @property
    def title(self):
        return self.current().title

    @property
    def items(self):
        return self.current().items

    @property
    def selected(self):
        return self.current().selected

    def move(self, delta):
        return self.current().move(delta)

    def choose(self):
        return self.current().choose()

    def page(self, hint=None):
        "当前页的行；标题行换成面包屑（限制在 16 个字符格内）。"
        return self.current().page(hint=hint, title=self.breadcrumb())

    # ---- 路径 ----------------------------------------------------
    def path(self):
        return tuple(p.title for p in self.pages)

    def path_text(self):
        "完整路径（可能超过 16 格，只用于日志 / 信息栏 / 测试）。"
        return BREADCRUMB_SEP.join(self.path())

    def breadcrumb(self, max_chars=BREADCRUMB_CELLS):
        """压进 max_chars 个字符格的路径。

        为什么优先保住当前页：用户最需要知道"我在哪一页"，上层可以用 ".." 一笔带过。
        例："DISPLAY > SHARPNESS"（19 格）→ ".. > SHARPNESS"（14 格）。
        当前页标题本身长到放不下时，只能再截尾巴（".." + 尾部），这里是最后才牺牲的路径。
        """
        limit = int(max_chars)
        if limit <= 0:
            return ""
        full = self.path_text()
        if len(full) <= limit:
            return full
        deepest = self.path()[-1]
        # 优先级：满路径 > ".. > 末页" > "..>末页" > 只写末页（15 格装得下时）> 截断末页尾部。
        # 「只写末页」排在折叠之后：能保留完整页名时，宁可少一个折叠标记（完整路径在信息栏里）。
        for prefix in (BREADCRUMB_FOLD_PREFIX, BREADCRUMB_FOLD_TIGHT):
            if len(prefix) + len(deepest) <= limit:
                return prefix + deepest
        if len(deepest) <= limit:
            return deepest
        keep = max(0, limit - len(BREADCRUMB_FOLD))
        tail = deepest[-keep:] if keep else ""
        return (BREADCRUMB_FOLD + tail)[:limit]

    # ---- 进入 / 返回 ---------------------------------------------
    def enter(self):
        "进入当前项的子页；没有子页就原地不动返回 False。"
        get_child = getattr(self.current(), "child", None)
        if get_child is None:
            return False
        child = get_child()
        if child is None:
            return False
        return self.push(child)

    def back(self):
        "返回上级；已在根页就原地不动返回 False（不抛异常）。"
        if len(self.pages) <= 1:
            return False
        self.pages.pop()
        return True


def default_stack():
    """演示用的两级菜单栈：根页 DISPLAY，SHARPNESS 下再挂一页。

    条目全部取自 FIRMWARE_STRING_SOURCES；但**层级是演示**，不是真机菜单树
    （真机菜单结构未解，这里不冒充）。
    """
    pages = {name: MenuPage(name, items) for name, items in SUBMENU_ITEMS.items()}
    return MenuStack(MenuPage(DEFAULT_TITLE, DEFAULT_ITEMS, children=pages))


def page_height(lines=MENU_LINES):
    "渲染出的像素高度（每行 48 px）。"
    return 48 * int(lines)


def palette():
    """颜色名 -> 固件调色板索引（draw_string 要的是索引，不是 RGB）。"""
    from ..host import fwtext as FT
    return {COLOR_WHITE: FT.WHITE, COLOR_BLACK: FT.BLACK, COLOR_GREEN: FT.GREEN,
            COLOR_ORANGE: FT.ORANGE, COLOR_GREY: FT.LIGHT_GREY, COLOR_CYAN: FT.CYAN}


def render_page(drawer, model, hint=None, lines=None):
    """把一个菜单页画成像素缓冲（调用方给的 drawer 必须是固件的 draw_string 包装）。

    返回 (buf, rows)；buf 是 stride*48*lines*4 字节的 32bpp 缓冲。
    """
    from ..host import fwtext as FT

    rows = model.page(hint=hint)
    total = len(rows)
    if lines is not None and total > int(lines):
        raise ValueError("条目太多：%d 行装不下 %d 行" % (total, int(lines)))
    names = palette()
    buf = None
    for i, (text, fg, bg, _sel) in enumerate(rows):
        buf = drawer.draw(text, 0, i, lines=total,
                          color=names.get(fg, FT.WHITE),
                          bg=names.get(bg, FT.BLACK),
                          clear=(i == 0))
    return buf, rows


def truncate_to_width(text, stride=MENU_STRIDE):
    "按固件字库的字宽（24 px/字）截断，避免画到缓冲外（实测会折到下一行）。"
    limit = int(stride) // 24
    return text[:limit]
