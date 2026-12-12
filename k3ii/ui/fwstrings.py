# -*- coding: utf-8 -*-
"""固件文本库（英文块）：**地址 → 原文**，附解码规则与回读校验。

【为什么有这个模块（R01「文案交回固件」）】
  v13.0 之前的菜单文案是**宿主手抄**的 10 条大写字符串（"SHARPNESS" 这种）。
  2026-12-13 实测把两件事定死了：
    1) 编码规则只有一条：**存 = c - 0x1E（所有位置）**，解码 c = 存 + 0x1E，0x00 结尾；
       旧文档里的「首字符 -0x1E、其余 +2」是错的（它会把大写字母解成数字：S→'3'、O→'/'）。
    2) 固件字库**有独立的小写字形**：`_analysis/m22_case_compare.png` 里
       "Sharpness" 与 "SHARPNESS" 逐像素比较差 2,138 px（_analysis/m22_strings_case2.py）。
  ⇒ 固件原文是**混合大小写**（"Sharpness"、"Save Settings"、"Memory card full"），
    之前的界面显示的是宿主强行转成的大写近似。本模块改为按镜像原文提供文案。

【怎么保证不是"又抄了一遍"】
  `verify()` 会把 `CATALOG` 里每个地址的**镜像字节**读出来、解码、与键名逐字节比对；
  `tests/test_ui_fwstrings.py` 每次跑测试都会调用它 ⇒ 抄错/地址漂移会立刻红。
  地址是镜像坐标（基址 0x02000000），不是运行时指针。

【边界】
  * 只覆盖英文块 0x02E38F53–0x02E50217（860 条可读串里的 58 条常用项）；
  * 其它 12 个语言段同样规则可解（_analysis/decode_ui.py），本模块不展开；
  * **分组与层级是演示**（真机菜单树未解），每条文案本身是真的。
"""

BASE = 0x02000000
SHIFT = 0x1E
ENGLISH_BLOCK = (0x02E38F53, 0x02E50217)

ENCODING_NOTE = "存 = c - 0x1E（所有位置）；解码 c = 存 + 0x1E；0x00 结尾"


def decode_text(raw):
    """把固件文本库的原始字节解成字符串（遇 0x00 停）。"""
    out = []
    for b in bytes(raw):
        if b == 0:
            break
        c = (b + SHIFT) & 0xFF
        out.append(chr(c) if 0x20 <= c < 0x7F else "?")
    return "".join(out)


def encode_text(text):
    """decode_text 的逆（只给测试做往返校验用）。"""
    return bytes(((ord(ch) - SHIFT) & 0xFF) for ch in text) + b"\x00"


def decode_at(image, addr, limit=64):
    """从镜像字节里读一条串（image 是 p0_image.bin 的内容，addr 是镜像坐标）。"""
    off = int(addr) - BASE
    if off < 0 or off >= len(image):
        raise ValueError("地址 0x%08X 不在镜像里" % addr)
    return decode_text(image[off:off + limit])


# ---- 目录：键 = 固件原文，值 = 镜像地址 ----------------------------------
# 全部由 _analysis/m22_strings_find.py（精确匹配）与 m22_strings_en.py（全块扫描）实测得到。
CATALOG = {
    # 显示 / 画质
    "Display Off": 0x02E4B964,
    "Status Screen": 0x02E4BE78,
    "Text Size": 0x02E4BE15,
    "Electronic Compass": 0x02E4BE65,
    "Parameter Adj.": 0x02E4B970,
    "Additional Settings": 0x02E4B97F,
    "Brightness": 0x02E4C66E,
    "Contrast": 0x02E4C360,
    "Sharpness": 0x02E4C369,
    "Saturation": 0x02E4C340,
    # 时间 / 日期
    "World Time": 0x02E4BB14,
    "Time Setting": 0x02E4BB2A,
    "Date Format": 0x02E4BDE4,
    "Date Adjustment": 0x02E4BDC4,
    "Date": 0x02E4BE0B,
    "Time": 0x02E4BE10,
    "DST": 0x02E4BB4C,
    "Destination": 0x02E4BB37,
    "Hometown": 0x02E4BB43,
    "yy/mm/dd": 0x02E4BDF0,
    "mm/dd/yy": 0x02E4BDF9,
    "dd/mm/yy": 0x02E4BE02,
    # 合成 / 拍摄
    "Composite Mode": 0x02E4C10C,
    "Additive": 0x02E4C11B,
    "Average": 0x02E4C124,
    "Bright": 0x02E4C12C,
    "Save Process": 0x02E4C133,
    "Number of Shots": 0x02E4C140,
    "Interval": 0x02E4C168,
    "Multi-exposure": 0x02E4C098,
    "Mirror Lock-up": 0x02E4C05D,
    # 闪光 / 驱动
    "Flash On": 0x02E4BE86,
    "Red-eye": 0x02E4BECA,
    "Slow-speed Sync": 0x02E4BEAA,
    "Red-eye Reduction": 0x02E4BEF2,
    "Remote Ctrl": 0x02E4C02A,
    "Self-timer": 0x02E4D75E,
    # 选项值
    "Standard": 0x02E4B99F,
    "Large": 0x02E4BE1F,
    "Medium": 0x02E4BA36,
    "Low": 0x02E4BA32,
    "High": 0x02E4BA3D,
    "Manual": 0x02E4BA19,
    "Auto": 0x02E4B99A,
    "Type1": 0x02E4BA20,
    "Type2": 0x02E4BA26,
    "Type3": 0x02E4BA2C,
    "On": 0x02E4B993,
    "Off": 0x02E4B996,
    # 动作 / 提示
    "OK": 0x02E4B935,
    "Cancel": 0x02E4BAFD,
    "Enter": 0x02E4DAE2,
    "Check": 0x02E4B92F,
    "Exit": 0x02E4B940,
    "Delete": 0x02E4B94C,
    "Start": 0x02E4B953,
    "Stop": 0x02E4B959,
    "Adjust": 0x02E4B945,
    "Details": 0x02E4B938,
    "Continue": 0x02E4BA62,
    "Save": 0x02E4BA6B,
    "Discard": 0x02E4BA88,
    "Save Settings": 0x02E4BA42,
}

# ---- 页面（R01）：标题与条目全部是 CATALOG 里的原文 ----------------------
# 层级是**演示**（真机菜单树未解）；但每个字符串都指得回镜像地址。
# 行数约束：标题 1 行 + 条目 ≤4 行 + 提示 1 行 = 6 行（MENU_LINES）。
ROOT_TITLE = "Parameter Adj."
ROOT_ITEMS = ("Date Format", "World Time", "Composite Mode", "Text Size")

PAGES = (
    {"title": "Date Format", "items": ("yy/mm/dd", "mm/dd/yy", "dd/mm/yy")},
    {"title": "World Time", "items": ("Destination", "Hometown", "DST")},
    {"title": "Composite Mode", "items": ("Additive", "Average", "Bright", "Save Process")},
    {"title": "Text Size", "items": ("Standard", "Large", "Medium", "Low")},
)


def address(name):
    "文案名 → 镜像地址（名字必须来自固件原文）。"
    try:
        return CATALOG[str(name)]
    except KeyError:
        raise KeyError("文案 %r 不在固件文本库目录里（不许自己编）" % (name,))


def has(name):
    return str(name) in CATALOG


def names():
    return tuple(sorted(CATALOG))


def check_fit(max_cells=16):
    """所有页面标题/条目必须能一行放下（固件字库 24 px/字）。返回超长的项。"""
    bad = []
    for name in [ROOT_TITLE] + list(ROOT_ITEMS):
        if len(name) > max_cells:
            bad.append(name)
    for page in PAGES:
        for name in (page["title"],) + tuple(page["items"]):
            if len(name) > max_cells:
                bad.append(name)
    return tuple(bad)


def verify(image):
    """回读校验：目录里每条地址 → 镜像字节 → 解码 → 必须与键名一致。

    返回 (checked, mismatches)；mismatches 是 [(名字, 地址, 实际解码)]。
    """
    bad = []
    for name, addr in CATALOG.items():
        try:
            got = decode_at(image, addr)
        except ValueError as exc:
            bad.append((name, addr, str(exc)))
            continue
        if got != name:
            bad.append((name, addr, got))
    return len(CATALOG), bad
