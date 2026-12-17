# -*- coding: utf-8 -*-
"""真机显示（路线 A）：按 K-3 II 官方手册的字段表/版式做 Status Screen / Control Panel 的宿主复刻（宿主绘制）。

来源（本机 `_analysis/refs/k-3-2.pdf`，不入 git；**页码双标：印刷页（PDF 页 = 印刷 + 2）**）：
  * 印刷 p.10（PDF p.12）「Monitor Display / Status Screen」：26 个字段 + 示意画面；
  * 印刷 p.12（PDF p.14）「Control Panel」：28 个字段 + 示意画面（3 套模式画面；这里画 28 项字段表索引格）；
  * 印刷 p.11（PDF p.13）「Live View（Standard Information Display）」：26 个字段 + 示意画面（m50）；
  * 印刷 p.9（PDF p.11）「Names and Functions of Working Parts」：按键正式名称。
  * 逐项对照见 `_analysis/m47_routea_manual_next.md` §3；m48（2026-12-17）据此把 28 项/26 项改成手册原文，
    并把 Control Panel 的「版式复刻」措辞改正为「字段索引格（非手册版面）」。

诚实边界（读前必看）：
  * 这是**宿主绘制**的近似示意：字段/版式/示例值来自手册示意图与手册文字，
    **不是固件像素**，也不是可达的固件 UI（v17.1 §2.2：稳态 60M 条 14 个界面站点 0 命中）。
  * Status Screen 是手册 印刷 p.10（PDF p.12）画面的**近似版式**（26 个字段名取手册原文；**m59 起 26 项全部**
    有近似图形/文字：补上 #3 Digital Filter/HDR/Pixel Shift 的顶栏画板+斜笔、#21 Drive Mode 的右簇顶部取景框、
    #24 Custom Image 的右簇右侧照片+六边徽记；`STATUS_LIST_ONLY = ()`）。不是像素级，也不是真机截图。
    按手册 p.12 编号图：#2 AE Lock = 顶栏星标、#26 Operation guide… = 右下卡图标+2000、#11 EV 补偿 = EV 框左上方框 ±（m59 加框/斜分）；
    #14/#23 不换位：页图编号引线称 #14 在左框、#23 在中央，但图内中央写着 SPOT（AE Metering 示例值）——
    编号与可见文字互相矛盾；本实现按可见内容归属（SPOT=AE Metering 放在右簇、AF 靶框在左框）。
    （m55 独立审查更正 #2/#26；m59 补 #3/#21/#24 后无只列名项。）
    Control Panel 画面是**按 28 项字段表排的宿主索引格**（全名折行显示；m52），不是手册的面板版式。
  * 数值（P / 1/4000 / F5.6 / ISO 12800 / +1.0 / 12345 / 2000 …）是**手册示例**（印刷 p.10/PDF p.12 画面），
    不是从机器状态读出的拍摄参数（模拟器的拍摄链路不可达）。
  * Live View（m50）**没有真实取景画面**：模拟器没有相机输入/成像链路；画面是带 "LIVE VIEW placeholder"
    字样的渐变占位，外面只叠了按手册 印刷 p.11（PDF p.13）的 26 字段/示例值做的近似 HUD，不是取景、不是固件像素。
  * 按 DISP（内部键名 KEY8F，固件开关名 DISP）三态循环：Status Screen → Control Panel →
    Shooting Info Display selection（m49）。选择屏取自手册 印刷 p.13（PDF p.15）的取景器 4 选项版
    （缩略图在印刷 p.10/PDF p.12），**只显示**：C/D 选择、E 确认未实现，不绑其它键假选择。
    这是按「DISP = 显示切换」做的**界面行为演示**，不是固件行为；手册里选择屏是 G(INFO) 进入，
    DISP 是否等同手册 INFO 键尚未实机证实。
  * m50：--realscreen 键条另加 **LIVE** 宿主演示键（不是手册的 K 键；来自固件矩阵 group0 位7 / 开关 0x06
    的 CSwitchTestMode 名 LIVE）→ 进入/退出 Live View 页。仍然只是界面演示。
  * 全部像素由 PIL 画（不调用固件、不碰 Cpu）→ 不改变零补丁/固件零改动基线。
"""

import os

from PIL import Image, ImageDraw, ImageFont

W, H = 480, 320
BG = (15, 15, 15)
PANEL = (26, 26, 26)
EDGE = (92, 92, 92)
TEXT = (240, 240, 240)
DIM = (170, 170, 170)
ORANGE = (255, 190, 80)

CAPTION = (
    "背屏：K-3 II 状态屏 · 按官方手册 印刷 p.10（PDF p.12）版式近似复刻"
    "（宿主绘制 · 数值为手册示例，非固件像素）"
)
CAPTION_PANEL = (
    "背屏：K-3 II 控制面板 · 按官方手册 印刷 p.12（PDF p.14）的 28 项字段表绘制（宿主字段索引格 · 非手册版面）"
    "（宿主绘制 · 数值为手册示例，非固件像素）"
)

# ---- m49：Shooting Info Display selection（手册 印刷 p.13 / PDF p.15）----------------
# 手册原文（txt 1002–1045）：
#   When shooting with the viewfinder（4 项；本实现画的版本 —— 缩略图在 印刷 p.10/PDF p.12）
#   When shooting with Live View（2 项；手册只有文字表、没有画面；仅存常量，不画、不做假选择）
INFO_SELECT_VIEWFINDER = ("Status Screen", "Electronic Level", "Display Off", "Electronic Compass")
INFO_SELECT_LIVEVIEW = ("Standard Information Display", "No Information Display")
CAPTION_SELECT = (
    "背屏：Shooting Info Display selection · 按官方手册 印刷 p.13（PDF p.15）取景器 4 选项示意"
    "（宿主绘制 · 仅显示、未实现 C/D/E 选择 · 非固件像素）"
)

# ---- m50：Live View（Standard Information Display；手册 印刷 p.11 / PDF p.13）----------
# 26 个字段原文（m47 §2.2；txt 688–750）
LIVEVIEW_ITEMS = (
    "Exposure Mode", "Flash Mode", "Drive Mode", "White Balance", "Custom Image",
    "Digital Filter/HDR Capture/Pixel Shift Resolution", "Wireless LAN status",
    "GPS positioning status", "AE Metering", "Shake Reduction/Horizon Correction/Movie SR",
    "Battery level", "Temperature warning", "Electronic Level (horizontal tilt)",
    "Electronic Level (vertical tilt)", "Histogram", "EV Compensation", "EV bar scale",
    "Operation guide", "AE Lock", "Shutter speed", "Aperture value", "Sensitivity",
    "File Format", "Card slot number in use", "Image storage capacity",
    "Face detection frame (when [Contrast AF] is set to [Face Detection])",
)
# 手册 p.13 画面的示例值（只用于版式示意，不是机内状态）
LIVEVIEW_EXAMPLE = {
    "exposure_mode": "P", "wb": "AWB", "filter": "HDR AUTO", "shutter": "1/2000",
    "aperture": "F2.8", "iso": "1600", "iso_auto": "ISO AUTO", "capacity": "99999",
    "ev": "+1.7EV", "ev_bar": "±0EV", "format": "RAW",
}
CAPTION_LIVEVIEW = (
    "背屏：Live View（Standard Information Display）· 按官方手册 印刷 p.11（PDF p.13）近似复刻"
    "（宿主绘制 · Live 画面为占位示意、非真实取景 · 数值为手册示例 · 非固件像素）"
)

STATUS_ITEMS = (
    "Exposure Mode", "AE Lock", "Digital Filter/HDR Capture/Pixel Shift Resolution",
    "Wireless LAN status", "GPS positioning status", "Shake Reduction/Horizon Correction",
    "Battery level", "E-dial guide", "Shutter speed", "Aperture value",
    "EV Compensation/Exposure Bracketing", "EV bar scale", "Sensitivity", "AE Metering",
    "Focus Method", "Card slot number", "File Format", "Image storage capacity",
    "Flash Exposure Compensation", "White Balance fine-tuning", "Drive Mode", "White Balance",
    "Focusing area (AF point)", "Custom Image", "Flash Mode",
    "Operation guide, and number of shots during Multi-exposure, Interval Shooting or Interval Composite",
)

# 手册 印刷 p.12（PDF p.14）Control Panel 的 28 项字段表原文（去页码；m47 §3.3 / txt 805–992）。
# m48（2026-12-17）按 m47 审计逐项换回原文：旧表的「漏 6 / 混 5 项非面板项 / #9#10 对调 / #20 拆两槽 /
# 多处截短」全部改正。注意：这只是字段名单；画面仍只是宿主 4×7 索引格（不是手册 3 套面板版式）。
PANEL_ITEMS = (
    "Function name", "Setting", "Card slot number",
    "Number of recordable still pictures/Movie recordable time",
    "ISO AUTO Setting", "Highlight Correction", "Shadow Correction", "Digital Filter",
    "HDR Capture", "Pixel Shift Resolution", "High-ISO NR", "Slow Shutter Speed NR",
    "Distortion Correction", "Peripheral Illumination Correction", "AF Assist Light",
    "AF Mode/Contrast AF", "Focusing area (AF point)/Focus Peaking", "Memory Card Options",
    "File Format", "JPEG Recorded Pixels and Quality Level/Movie Recorded Pixels",
    "Shake Reduction/Movie SR", "AA Filter Simulator", "Exposure Setting",
    "Recording Sound Level", "Playback Sound Volume", "Framerate",
    "Current date and time", "Destination",
)

# 手册 印刷 p.10（PDF p.12）状态屏画面上的示例值（只用于版式示意，不是机内状态）
STANDBY_EXAMPLE = {
    "exposure_mode": "P", "user": "USER1", "hyper": "HYPER",
    "shutter": "1/4000", "aperture": "F 5.6", "iso": "12800", "iso_auto": "AUTO",
    "ev": "+1.0", "metering": "SPOT", "focus": "AF.S", "wb": "AWB",
    "wb_fine": "WB G1 A1", "raw": "12345", "jpeg": "12345", "capacity": "2000",
}

# m53/m56/m59（诚实清单）：状态屏 26 项里，本近似画面**只列名、没有对应图形/文字**的字段。
# m53 初版 5 项（错）→ m55 审查后 m56 更正为 3 项 → m59 补上 #3/#21/#24 的近似图形后为 **0 项**（26/26 均有呈现）。
# 各项对应（按手册 印刷 p.10（PDF p.12）编号图）：
#   #2 AE Lock = 顶栏星标；#3 = 星标后的画板+斜笔（m59 `_filter_pad`）；
#   #21 Drive Mode = 右簇顶部取景框图元（m59 `_drive_icon`）；#24 Custom Image = 右簇右侧照片+六边徽记（m59 `_custom_image_icon`）；
#   #26 Operation guide… = 右下卡图标 + 2000；#11 EV 补偿 = EV 框左上小方框 ±（m59 加框/斜分）+ EV 条（无数值；+1.0 属 #19）；
#   #14 AE Metering(SPOT) = 右簇顶部文本；#23 Focusing area = 右簇中央框（左框对焦图标保留；位置关系近似）。
STATUS_LIST_ONLY = ()


def _font(size):
    """Windows 自带 Arial Bold；缺字时退回 PIL 默认 bitmap 字体（不引入第三方字体依赖）。"""
    windir = os.environ.get("WINDIR", r"C:\Windows")
    for name in ("arialbd.ttf", "segoeuib.ttf", "arial.ttf"):
        fp = os.path.join(windir, "Fonts", name)
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _text(d, xy, s, size=14, fill=TEXT, anchor="la"):
    d.text(xy, str(s), font=_font(size), fill=fill, anchor=anchor)


def _box(d, box, radius=6, fill=PANEL, outline=EDGE, width=1):
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def _sparkle(d, cx, cy, r=7, fill=TEXT):
    d.polygon([(cx, cy - r), (cx + 2, cy - 2), (cx + r, cy), (cx + 2, cy + 2),
               (cx, cy + r), (cx - 2, cy + 2), (cx - r, cy), (cx - 2, cy - 2)], fill=fill)


def _dial(d, cx, cy, r=11, fill=DIM):
    """e-dial 示意：半圆弧 + 刻度。"""
    d.arc((cx - r, cy - r, cx + r, cy + r), 200, 340, fill=fill, width=2)
    for ang in (215, 240, 270, 300, 325):
        import math
        a = math.radians(ang)
        d.line((cx + (r - 3) * math.cos(a), cy + (r - 3) * math.sin(a),
                cx + (r + 1) * math.cos(a), cy + (r + 1) * math.sin(a)), fill=fill, width=1)


def _battery(d, x, y, pct=80):
    d.rectangle((x, y, x + 18, y + 12), outline=TEXT, width=1)
    d.rectangle((x + 18, y + 3, x + 21, y + 9), fill=TEXT)
    w = max(1, int(16 * pct / 100.0))
    d.rectangle((x + 1, y + 1, x + 1 + w, y + 11), fill=TEXT)


def _wifi(d, cx, cy, fill=TEXT):
    for r in (4, 8, 12):
        d.arc((cx - r, cy - r, cx + r, cy + r), 225, 315, fill=fill, width=2)
    d.ellipse((cx - 2, cy + 2, cx + 2, cy + 6), fill=fill)


def _filter_pad(d, x=104, y=7, fill=TEXT, dim=DIM):
    """#3 Digital Filter/HDR Capture/Pixel Shift Resolution：星标后的圆角竖片+方框+斜笔（m59；手册顶栏图元剪影近似）。

    只能确认剪影（约 26×18）；确切语义（画板/叠帧/滤镜笔）无法从 30–40px 扫描确认，按可见形状近似、不宣称语义。
    """
    d.rounded_rectangle((x, y, x + 10, y + 18), radius=3, outline=dim, width=1)  # 左圆角竖片
    d.rectangle((x + 9, y + 1, x + 26, y + 16), outline=fill, width=1)           # 方框
    d.line((x + 12, y + 14, x + 23, y + 4), fill=fill, width=2)                  # 斜笔
    d.polygon([(x + 10, y + 15), (x + 17, y + 13), (x + 14, y + 8)], fill=fill)  # 笔尖


def _drive_badge(d, fill=DIM, ink=TEXT):
    """#21 Drive Mode：右簇顶部横卧盾形徽章 + 内框（m59；手册 印刷 p.10 图近似，x341..379 / y163..184）。"""
    d.line([(360, 163), (379, 168), (375, 181), (360, 184), (345, 181), (341, 168), (360, 163)],
           fill=fill, width=1, joint="curve")
    d.rectangle((351, 168, 369, 178), outline=ink, width=1)


def _custom_image_icon(d, ink=TEXT, bg=None):
    """#24 Custom Image：右簇右侧小照片（白框+镜头+山形）+ 8 辐色轮（m59；近似，x402..446×y188..223）。"""
    import math
    bg = BG if bg is None else bg
    d.rounded_rectangle((402, 188, 436, 214), radius=2, fill=ink)
    d.ellipse((407, 193, 420, 206), fill=bg)
    d.ellipse((411, 197, 416, 202), fill=ink)
    d.polygon([(402, 212), (412, 203), (422, 212)], fill=bg)
    cx, cy, r = 437, 214, 9
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=bg, outline=ink, width=1)
    for ang in (0, 45, 90, 135):
        a = math.radians(ang)
        dx, dy = r * math.cos(a), r * math.sin(a)
        d.line((cx - dx, cy - dy, cx + dx, cy + dy), fill=ink, width=1)
    d.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=bg)


def _evcomp_icon(d, ink=TEXT, dim=DIM):
    """#11 EV Compensation/Exposure Bracketing：EV 框左上 (250,39)-(266,55) 对角分割方框：上左 +、下右 −；无数值。"""
    d.rectangle((250, 39, 266, 55), outline=ink, width=1)
    d.line((250, 55, 266, 39), fill=dim, width=1)                    # 对角分半
    d.line((253, 44, 259, 44), fill=ink, width=1)                    # 上左 +
    d.line((256, 41, 256, 47), fill=ink, width=1)
    d.line((259, 51, 265, 51), fill=ink, width=1)                    # 下右 −


def render_status(width=W, height=H):
    """画 K-3 II Status Screen 的宿主近似复刻（手册 印刷 p.10 / PDF p.12 画面）。返回 PIL.Image。

    m53 打磨：顶栏右侧按手册顺序 Wi-Fi → GPS/LOG → SR ON → 电池；去掉顶部弧线、改在 ISO 行左侧画
    e-dial 弧线；EV 条刻度标签按手册 -5 4 3 2 1 ▲ 1 2 3 4 +5（无 0）；+1.0 前补闪光曝光补偿小图标；
    2000 前补卡/存储图标。
    m59（按 `m59_status_icons_design.md` 原型坐标）：补 #3（星标后圆角竖片+方框+斜笔 `_filter_pad`，x104..130/y7..25）、
    #21（右簇顶部盾形徽章+内框 `_drive_badge`，x341..379/y163..184）、#24（右簇右侧照片+8 辐色轮
    `_custom_image_icon`，x402..446/y188..223）；SPOT anchor 186→192 给徽章让位；#11 改对角分割方框 ± `_evcomp_icon`。
    `STATUS_LIST_ONLY = ()`（26/26 均有近似呈现）；#14/#23 不换位（页图编号引线与可见 SPOT 文字矛盾，按可见内容归属）。
    """
    im = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(im)
    # --- 顶栏：曝光模式 / USER 模式 / 星标 / [Wi-Fi → GPS/LOG → SR ON → 电池]（m53 按手册顺序）
    _text(d, (8, 0), "P", 30)
    _text(d, (40, 5), "USER1", 9, DIM)
    _text(d, (40, 17), "HYPER", 9, DIM)
    _sparkle(d, 86, 18, 7)
    _filter_pad(d, 104, 7)                      # m59 #3 Digital Filter/HDR/Pixel Shift 图元（剪影近似）
    _wifi(d, 360, 15)
    _text(d, (380, 2), "GPS", 8, DIM)
    _text(d, (380, 12), "LOG", 8, DIM)
    _text(d, (414, 2), "SR", 8, DIM)
    _text(d, (414, 12), "ON", 8, DIM)
    _battery(d, 452, 8)
    # --- 左列：快门 / 光圈
    _box(d, (10, 36, 234, 96))
    _dial(d, 32, 66, 12)
    _text(d, (228, 42), STANDBY_EXAMPLE["shutter"], 36, TEXT, anchor="ra")
    _box(d, (10, 102, 234, 162))
    _dial(d, 32, 132, 12)
    _text(d, (228, 108), STANDBY_EXAMPLE["aperture"], 36, TEXT, anchor="ra")
    # --- 右列：EV 条 / ISO
    _box(d, (246, 36, 470, 96))
    _evcomp_icon(d)                             # m59 #11 EV 补偿：框内 ± 斜分（原为裸 ± 文本）
    for i in range(11):
        x = 274 + i * 17
        h = 12 if i == 5 else (9 if i % 5 == 0 else (7 if i % 2 == 0 else 4))
        d.line((x, 62 - h, x, 62), fill=TEXT, width=1)
    # 0 位的三角指示（手册画面上指针在中央）
    d.polygon([(274 + 5 * 17, 64), (274 + 5 * 17 - 5, 54), (274 + 5 * 17 + 5, 54)], fill=TEXT)
    # m53：刻度标签按手册 -5 4 3 2 1 ▲ 1 2 3 4 +5（无 0 字样）
    _text(d, (274, 66), "-5", 7, DIM, anchor="ma")
    for i, lab in ((1, "4"), (2, "3"), (3, "2"), (4, "1"),
                   (6, "1"), (7, "2"), (8, "3"), (9, "4")):
        _text(d, (274 + i * 17, 66), lab, 7, DIM, anchor="ma")
    _text(d, (274 + 10 * 17, 66), "+5", 7, DIM, anchor="ma")
    _box(d, (246, 102, 470, 162))
    # m53：e-dial 弧线移到 ISO 行（m47 §3.4：手册在 ISO 行左侧也有弧线）
    _dial(d, 256, 136, 9)
    _text(d, (270, 108), "ISO", 13)
    _text(d, (270, 128), STANDBY_EXAMPLE["iso_auto"], 9, DIM)
    _text(d, (468, 108), STANDBY_EXAMPLE["iso"], 36, TEXT, anchor="ra")
    # --- 中左：AF 点框 + 对焦方式（AF.S）
    _box(d, (30, 172, 108, 232), fill=(20, 20, 20))
    d.rectangle((54, 188, 84, 214), outline=TEXT, width=1)
    d.rectangle((66, 198, 72, 204), fill=TEXT)
    _box(d, (114, 172, 202, 232), fill=(20, 20, 20))
    _text(d, (158, 199), STANDBY_EXAMPLE["focus"], 17, TEXT, anchor="mm")
    # --- 中右：右簇（#21 徽章在上 / #22 AWB 左 / #14 SPOT 文本 / #24 右 / #25 下）
    # 页图编号引线称 #14 在左框、#23 在中央，但图内中央明明写着 SPOT（AE Metering 示例值）——按可见内容
    # 不换位（SPOT 在右簇上、AF 靶框在左框）；这是读图归属近似，不是手册标注的严格复刻。
    _drive_badge(d)                                             # m59 #21 Drive Mode（盾形徽章+内框 y163..184）
    _text(d, (360, 192), STANDBY_EXAMPLE["metering"], 16, TEXT, anchor="mm")   # #14 AE Metering（SPOT）
    _text(d, (300, 216), STANDBY_EXAMPLE["wb"], 14, DIM, anchor="mm")          # #22 AWB
    _custom_image_icon(d)                                       # m59 #24 Custom Image（照片+8 辐色轮 x402..446）
    d.polygon([(360, 224), (372, 240), (364, 240), (369, 256), (350, 236), (359, 236)], fill=TEXT)  # #25 闪光
    # --- 底部：文件格式 / 张数 / 存储容量
    d.polygon([(14, 250), (14, 262), (24, 256)], fill=TEXT)
    _text(d, (28, 246), "1", 10, DIM)
    _text(d, (40, 244), "RAW", 15)
    _text(d, (86, 244), STANDBY_EXAMPLE["raw"], 16)
    # m53：#19 闪光曝光补偿（+1.0 前的小 ± 图标；手册画在 RAW 行右侧）
    d.rounded_rectangle((190, 246, 208, 258), radius=2, outline=DIM, width=1)
    _text(d, (199, 252), "±", 8, DIM, anchor="mm")
    _text(d, (214, 246), STANDBY_EXAMPLE["ev"], 15)
    d.polygon([(14, 278), (14, 290), (24, 284)], fill=TEXT)
    _text(d, (28, 274), "2", 10, DIM)
    _text(d, (40, 272), "JPEG", 15)
    _text(d, (88, 272), STANDBY_EXAMPLE["jpeg"], 16)
    _text(d, (214, 274), STANDBY_EXAMPLE["wb_fine"], 12, DIM)
    # m53：手册底部右侧是 卡/存储图标 + 2000（m48 已删掉多余的右下第二只电池）
    d.rounded_rectangle((394, 286, 414, 302), radius=2, outline=TEXT, width=1)
    d.line((398, 293, 410, 293), fill=TEXT, width=1)
    _text(d, (470, 300), STANDBY_EXAMPLE["capacity"], 22, TEXT, anchor="ra")
    return im


def wrap_label(name, width=23):
    """把字段名折成 <= width 个字符的多行（优先按空格折，超长词硬折）；不改字。

    m52：render_panel 用它在 114×37 的索引格内显示**完整**手册字段名
    （m48 数据已是原文，但旧画法把长名截短成 "…."；现不再截断）。
    """
    lines = []
    cur = ""
    for word in str(name).split(" "):
        cand = word if not cur else cur + " " + word
        if len(cand) <= width:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            while len(word) > width:
                lines.append(word[:width])
                word = word[width:]
            cur = word
    if cur:
        lines.append(cur)
    return lines


def render_panel(width=W, height=H):
    """画 K-3 II Control Panel 的宿主字段索引格（手册 印刷 p.12/PDF p.14 的 28 项排成 4×7；非手册版面）。"""
    im = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(im)
    # 标题与编号注是宿主加的（手册的 "Control Panel" 是页标题，不在屏内画面里）；1–28 是手册字段表编号。
    _text(d, (8, 4), "Control Panel (host)", 16)
    _text(d, (470, 9), "1-28 = manual print p.12 / PDF p.14", 8, DIM, anchor="ra")
    # 4 列 × 7 行 = 28 个字段（名字取手册 印刷 p.12/PDF p.14 的字段表原文）
    cell_w, cell_h = 114, 37
    x0, y0 = 7, 30
    for i, name in enumerate(PANEL_ITEMS):
        r, c = divmod(i, 4)
        x = x0 + c * (cell_w + 3)
        y = y0 + r * (cell_h + 3)
        _box(d, (x, y, x + cell_w, y + cell_h), radius=3, fill=PANEL, outline=EDGE)
        _text(d, (x + 3, y + 2), str(i + 1), 7, DIM)
        # m52：完整字段名折行（≤3 行 × ≤23 字符，7px 字体，垂直居中；不再截短）
        lines = wrap_label(name, 23)
        # m56（审查 S6）：像素宽度守护——正常字体（Arial/Segoe 7px）行宽 ≤81px < 可用 101px；若字体回退到
        # 默认位图（更宽，23 字符可达 112px>101px）则自动降字号，避免压到右格。
        size = 7
        while size > 4 and any(d.textlength(ln, font=_font(size)) > 100 for ln in lines):
            size -= 1
        lh = max(6, size + 1)
        y_start = y + max(2, (cell_h - lh * len(lines)) // 2)
        for li, ln in enumerate(lines):
            _text(d, (x + 13, y_start + li * lh), ln, size, TEXT)
    return im


def render_info_select(width=W, height=H):
    """画 Shooting Info Display selection screen（取景器 4 选项版）的宿主示意复刻。

    手册 印刷 p.13（PDF p.15）文字表 + 印刷 p.10（PDF p.12）缩略图：底层仍是状态屏画面，
    居中的深色圆角浮层里有标题（示例选中 "Status Screen"）与 4 个横排图标。
    仅做**显示**：C/D 选择、E 确认未实现；图标/位置是近似（缩略图很小，非像素级复刻）。
    """
    base = render_status(width, height).convert("RGBA")
    dim = Image.new("RGBA", base.size, (0, 0, 0, 150))
    im = Image.alpha_composite(base, dim).convert("RGB")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((56, 84, 424, 242), radius=12, fill=(18, 18, 18),
                        outline=(120, 120, 120), width=1)
    _text(d, (width // 2, 110), INFO_SELECT_VIEWFINDER[0], 18, TEXT, anchor="mm")
    xs = [125, 205, 285, 365]
    cy = 165
    # 选中项（第 1 项）底衬（近似高亮；手册缩略图第 1 个图标为高亮）
    d.rounded_rectangle((xs[0] - 22, cy - 22, xs[0] + 22, cy + 22), radius=5, fill=(52, 52, 52))
    # 1) Status Screen：列表/网格图标
    d.rounded_rectangle((xs[0] - 14, cy - 14, xs[0] + 14, cy + 14), radius=3, outline=TEXT, width=2)
    for dy in (-6, 0, 6):
        d.line((xs[0] - 8, cy + dy, xs[0] + 8, cy + dy), fill=TEXT, width=2)
    # 2) Electronic Level：圆 + 横线
    d.ellipse((xs[1] - 15, cy - 15, xs[1] + 15, cy + 15), outline=TEXT, width=2)
    d.line((xs[1] - 10, cy, xs[1] + 10, cy), fill=TEXT, width=2)
    # 3) Display Off：屏框 + 斜杠
    d.rectangle((xs[2] - 15, cy - 12, xs[2] + 15, cy + 12), outline=TEXT, width=2)
    d.line((xs[2] - 13, cy + 11, xs[2] + 13, cy - 11), fill=TEXT, width=2)
    # 4) Electronic Compass：圆 + 指针
    d.ellipse((xs[3] - 15, cy - 15, xs[3] + 15, cy + 15), outline=TEXT, width=2)
    d.polygon([(xs[3], cy - 10), (xs[3] + 4, cy), (xs[3], cy + 10), (xs[3] - 4, cy)], fill=TEXT)
    for x, label in zip(xs, INFO_SELECT_VIEWFINDER):
        _text(d, (x, 201), label, 7, DIM, anchor="mm")
    _text(d, (width // 2, 226),
          "host drawn · manual print p.13 (PDF p.15) · display only (C/D/E not implemented)",
          7, DIM, anchor="mm")
    return im


def render_liveview(width=W, height=H):
    """画 Live View（Standard Information Display）的宿主示意复刻（手册 印刷 p.11 / PDF p.13）。

    **背景是占位示意**：模拟器没有相机输入/成像链路，直接读取不到取景画面；这里只画带
    "LIVE VIEW placeholder" 字样的渐变占位，并叠 26 字段/手册示例值的近似 HUD（位置/图标近似）。
    """
    im = Image.new("RGB", (width, height), (18, 22, 26))
    d = ImageDraw.Draw(im)
    # 1) 取景画面占位：竖向渐变 + 斜向光带 + 居中字样
    for y in range(height):
        t = y / float(max(1, height - 1))
        d.line((0, y, width - 1, y),
               fill=(int(18 + 18 * t), int(24 + 14 * t), int(30 + 10 * t)))
    d.polygon([(0, 230), (width, 60), (width, 140), (0, 310)], fill=(30, 40, 46))
    _text(d, (width // 2, 150), "LIVE VIEW", 34, (70, 78, 86), anchor="mm")
    _text(d, (width // 2, 182), "placeholder (host drawn · no camera image)", 9, (96, 102, 108),
          anchor="mm")
    # 2) 顶部 HUD（1–11 的图形/值近似）
    d.rectangle((0, 0, width, 32), fill=(14, 16, 18))
    _text(d, (8, 3), LIVEVIEW_EXAMPLE["exposure_mode"], 24, TEXT)
    d.polygon([(44, 6), (36, 18), (42, 18), (38, 28), (50, 14), (44, 14)], fill=TEXT)   # Flash
    d.rectangle((58, 9, 74, 25), outline=TEXT, width=1)                                   # Drive
    d.rectangle((61, 6, 77, 22), outline=TEXT, width=1)
    _text(d, (86, 8), LIVEVIEW_EXAMPLE["wb"], 12)
    _sparkle(d, 122, 16, 7)                                                               # Custom Image
    _text(d, (136, 9), LIVEVIEW_EXAMPLE["filter"], 11, DIM)
    _wifi(d, 202, 16)
    _text(d, (218, 8), "GPS", 10)
    d.ellipse((250, 8, 270, 28), outline=TEXT, width=1)                                   # AE Metering
    d.ellipse((258, 16, 262, 20), fill=TEXT)
    _text(d, (280, 8), "SR", 10)
    _battery(d, 452, 6)
    # 3) 左侧温度警告（12）
    d.polygon([(8, 40), (14, 40), (11, 46)], fill=ORANGE)
    d.line((10, 48, 10, 64), fill=ORANGE, width=2)
    _text(d, (6, 68), "TEMP", 7, DIM)
    # 4) 右上水平电子水平仪（13）；右缘垂直（14）
    d.line((330, 44, 468, 44), fill=DIM, width=1)
    d.line((399, 40, 399, 48), fill=TEXT, width=2)
    d.line((474, 80, 474, 250), fill=DIM, width=1)   # m56：右移 6px，避免穿 +1.7EV 字形
    d.line((470, 165, 478, 165), fill=TEXT, width=2)
    # 5) 左下直方图（15）—— 放在底部状态行上方（避免被底部条盖住）
    d.rectangle((8, 214, 86, 268), outline=EDGE)
    hs = [6, 10, 14, 22, 28, 36, 30, 42, 34, 26, 20, 14, 9, 6]
    bw = 72 // len(hs)
    for i, hv in enumerate(hs):
        x = 12 + i * bw
        d.rectangle((x, 265 - hv, x + bw - 1, 265), fill=DIM)
    _text(d, (8, 202), "HISTOGRAM", 6, DIM)
    # 6) 右中 EV 补偿（16）+ EV 条（17）
    _text(d, (470, 84), LIVEVIEW_EXAMPLE["ev"], 15, TEXT, anchor="ra")
    for i in range(9):
        x = 398 + i * 8
        h = 8 if i == 4 else 5
        d.line((x, 112, x, 112 + h), fill=DIM, width=1)
    d.polygon([(430, 118), (426, 112), (434, 112)], fill=TEXT)
    # 7) 中央人脸检测框（26）
    for (x0, y0, dx, dy) in ((170, 108, 1, 1), (310, 108, -1, 1),
                              (170, 192, 1, -1), (310, 192, -1, -1)):
        d.line((x0, y0, x0 + 16 * dx, y0), fill=TEXT, width=2)
        d.line((x0, y0, x0, y0 + 16 * dy), fill=TEXT, width=2)
    _text(d, (240, 100), "Face Detection", 8, DIM, anchor="mm")
    # 8) 底部状态行 19–25（+18 操作引导 ±0EV）
    d.rectangle((0, 270, width, 310), fill=(12, 14, 16))
    _text(d, (96, 280), "AE-L", 10, DIM)
    _text(d, (128, 277), LIVEVIEW_EXAMPLE["shutter"], 16, TEXT)
    _text(d, (190, 277), LIVEVIEW_EXAMPLE["aperture"], 16, TEXT)
    _text(d, (238, 277), LIVEVIEW_EXAMPLE["iso"], 16, TEXT)
    _text(d, (280, 280), LIVEVIEW_EXAMPLE["iso_auto"], 7, DIM)
    _text(d, (320, 278), LIVEVIEW_EXAMPLE["format"], 13, TEXT)
    d.rounded_rectangle((350, 279, 364, 297), radius=2, outline=TEXT, width=1)
    _text(d, (357, 288), "1", 9, TEXT, anchor="mm")
    _text(d, (372, 279), LIVEVIEW_EXAMPLE["capacity"], 14, TEXT)
    _text(d, (470, 283), LIVEVIEW_EXAMPLE["ev_bar"], 10, DIM, anchor="ra")
    _text(d, (width // 2, 314),
          "host drawn · manual print p.11 (PDF p.13) · example values · live image is a placeholder",
          6, DIM, anchor="mm")
    return im


class RealStatusSource:
    """屏幕源：手册近似复刻的 K-3 II 四屏（DISP/KEY8F 三态循环 status/panel/select；LIVE 进出 liveview 回原页）。

    m49（2026-12-17）：第三态是手册 印刷 p.13（PDF p.15）的「Shooting Info Display selection」取景器
    4 选项版，**只显示**（不做 C/D 选择 / E 确认，不绑其它键假选择）。
    m50：Live View 页（占位画面 + 26 字段 HUD；LIVE 宿主演示键进出；不是真机 K 键）。
    `cheap=True`：只靠 PIL 画图，不碰机器 → 可自动刷新；但**不读任何机内状态**（数值是手册示例）。
    全部是宿主界面演示；DISP 是否等同手册 INFO 键未实机证实。
    """

    kind = "image"
    cheap = True
    caption = CAPTION
    CAPTIONS = {"status": CAPTION, "panel": CAPTION_PANEL, "select": CAPTION_SELECT,
                "liveview": CAPTION_LIVEVIEW}
    # PAGE_ORDER 只是 DISP(KEY8F) 三态循环的顺序（不含 liveview；liveview 由 LIVE 进出，liveview 页 KEY8F 不动作）
    PAGE_ORDER = ("status", "panel", "select")
    SOURCES = {"status": "manual 印刷 p.10 (PDF p.12)",
               "panel": "manual 印刷 p.12 (PDF p.14)",
               "select": "manual 印刷 p.13 (PDF p.15)",
               "liveview": "manual 印刷 p.11 (PDF p.13)"}

    def __init__(self, png_path):
        self.png_path = png_path
        self.page = "status"
        self.caption = CAPTION
        self._before_live = "status"

    def _render(self, page):
        if page == "status":
            im = render_status()
        elif page == "panel":
            im = render_panel()
        elif page == "select":
            im = render_info_select()
        elif page == "liveview":
            im = render_liveview()
        else:
            raise ValueError("未知页面 %r（可选 status/panel/select/liveview）" % (page,))
        im.save(self.png_path)
        info = {"page": page, "example_values": True, "source": self.SOURCES[page]}
        if page == "select":
            # 仅显示：取景器 4 选项（手册 印刷 p.13 表；Live View 的 2 项未画）
            info["options"] = list(INFO_SELECT_VIEWFINDER)
            info["select_implemented"] = False
        elif page == "liveview":
            # 手册 p.13 的 26 字段 + 示例值；背景是占位（非取景）
            info["fields"] = len(LIVEVIEW_ITEMS)
            info["live_view_placeholder"] = True
        return {"kind": "image", "path": str(self.png_path), "size": im.size, "info": info}

    def capture(self):
        return self._render(self.page)

    def handle_key(self, name):
        """DISP（内部键名 KEY8F）三态循环（界面行为演示）：status → panel → select → status。

        键名=固件名 DISP，「显示切换」按字面做的界面行为演示；手册的选择屏是 G(INFO) 进入，
        DISP 是否就是 INFO 键未实机证实。第三态只显示取景器 4 个选项；C/D 选择、E 确认未实现。
        其它键一律不动作（return False）。
        """
        if name == "LIVE":
            # m50：宿主演示入口（不是手册的 K 键；固件矩阵 group0 位7 / 开关 0x06 的固件名 LIVE）
            if self.page == "liveview":
                self.page = self._before_live
            else:
                self._before_live = self.page
                self.page = "liveview"
            self.caption = self.CAPTIONS[self.page]
            return True
        if name == "KEY8F" and self.page != "liveview":
            # DISP 三态循环只在 status/panel/select 间；Live View 页时 DISP 不动作（未定义真机行为）
            i = self.PAGE_ORDER.index(self.page)
            self.page = self.PAGE_ORDER[(i + 1) % len(self.PAGE_ORDER)]
            self.caption = self.CAPTIONS[self.page]
            return True
        return False


def _demo(outdir):
    """自检/文档用：把四页 PNG 存出来（status/panel/select/liveview）。"""
    import pathlib
    out = pathlib.Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    render_status().save(out / "k3ii_realscreen_status.png")
    render_panel().save(out / "k3ii_realscreen_panel.png")
    render_info_select().save(out / "k3ii_realscreen_select.png")
    render_liveview().save(out / "k3ii_realscreen_liveview.png")
    return out


if __name__ == "__main__":
    import sys
    where = sys.argv[1] if len(sys.argv) > 1 else "."
    print(_demo(where))
