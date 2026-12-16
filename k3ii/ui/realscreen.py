# -*- coding: utf-8 -*-
"""真机显示（路线 A）：按 K-3 II 官方手册的字段表/版式做 Status Screen / Control Panel 的宿主复刻（宿主绘制）。

来源（本机 `_analysis/refs/k-3-2.pdf`，不入 git；**页码双标：印刷页（PDF 页 = 印刷 + 2）**）：
  * 印刷 p.10（PDF p.12）「Monitor Display / Status Screen」：26 个字段 + 示意画面；
  * 印刷 p.12（PDF p.14）「Control Panel」：28 个字段 + 示意画面（3 套模式画面；这里画 28 项字段表索引格）；
  * 印刷 p.9（PDF p.11）「Names and Functions of Working Parts」：按键正式名称。
  * 逐项对照见 `_analysis/m47_routea_manual_next.md` §3；m48（2026-12-17）据此把 28 项/26 项改成手册原文，
    并把 Control Panel 的「版式复刻」措辞改正为「字段索引格（非手册版面）」。

诚实边界（读前必看）：
  * 这是**宿主绘制**的近似示意：字段/版式/示例值来自手册示意图与手册文字，
    **不是固件像素**，也不是可达的固件 UI（v17.1 §2.2：稳态 60M 条 14 个界面站点 0 命中）。
  * Status Screen 是手册 印刷 p.10（PDF p.12）画面的**近似版式**（26 个字段名取手册原文；图形只画了其中一部分，
    不是像素级，也不是真机截图）。Control Panel 画面是**按 28 项字段表排的宿主索引格**，不是手册的面板版式。
  * 数值（P / 1/4000 / F5.6 / ISO 12800 / +1.0 / 12345 / 2000 …）是**手册示例**（印刷 p.10/PDF p.12 画面），
    不是从机器状态读出的拍摄参数（模拟器的拍摄链路不可达）。
  * 按 DISP（内部键名 KEY8F，固件开关名 DISP）在 Status Screen ↔ Control Panel 间切换：
    这是按「DISP = 显示切换」做的**界面行为演示**，不是固件行为；DISP 是否等同手册 INFO 键尚未实机证实。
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


def render_status(width=W, height=H):
    """画 K-3 II Status Screen 的宿主复刻示意（版式按手册 p.12 画面）。返回 PIL.Image。"""
    im = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(im)
    # --- 顶栏：曝光模式 / USER 模式 / 星标 / 无线 LAN / GPS / Wi-Fi / 电池
    _text(d, (8, 0), "P", 30)
    _text(d, (40, 5), "USER1", 9, DIM)
    _text(d, (40, 17), "HYPER", 9, DIM)
    _sparkle(d, 86, 18, 7)
    _dial(d, 106, 18, 12)
    _text(d, (358, 6), "LOG", 10, DIM)
    _text(d, (386, 6), "GPS", 10, DIM)
    _wifi(d, 429, 15)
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
    _text(d, (252, 40), "±", 12, DIM)
    for i in range(11):
        x = 274 + i * 17
        h = 12 if i == 5 else (9 if i % 5 == 0 else (7 if i % 2 == 0 else 4))
        d.line((x, 62 - h, x, 62), fill=TEXT, width=1)
    # 0 位的三角指示（手册画面上指针在中央）
    d.polygon([(274 + 5 * 17, 64), (274 + 5 * 17 - 5, 54), (274 + 5 * 17 + 5, 54)], fill=TEXT)
    _text(d, (268, 66), "-5", 9, DIM)
    _text(d, (352, 66), "0", 9, DIM, anchor="ma")
    _text(d, (438, 66), "+5", 9, DIM)
    _box(d, (246, 102, 470, 162))
    _text(d, (252, 108), "ISO", 13)
    _text(d, (252, 128), STANDBY_EXAMPLE["iso_auto"], 9, DIM)
    _text(d, (468, 108), STANDBY_EXAMPLE["iso"], 36, TEXT, anchor="ra")
    # --- 中左：AF 点框 + 对焦方式（AF.S）
    _box(d, (30, 172, 108, 232), fill=(20, 20, 20))
    d.rectangle((54, 188, 84, 214), outline=TEXT, width=1)
    d.rectangle((66, 198, 72, 204), fill=TEXT)
    _box(d, (114, 172, 202, 232), fill=(20, 20, 20))
    _text(d, (158, 199), STANDBY_EXAMPLE["focus"], 17, TEXT, anchor="mm")
    # --- 中右：测光（SPOT）簇 + AWB + 闪光
    _text(d, (360, 186), STANDBY_EXAMPLE["metering"], 16, TEXT, anchor="mm")
    _text(d, (300, 216), STANDBY_EXAMPLE["wb"], 14, DIM, anchor="mm")
    d.polygon([(360, 224), (372, 240), (364, 240), (369, 256), (350, 236), (359, 236)], fill=TEXT)
    d.rectangle((344, 168, 376, 178), outline=EDGE)
    # --- 底部：文件格式 / 张数 / 存储容量
    d.polygon([(14, 250), (14, 262), (24, 256)], fill=TEXT)
    _text(d, (28, 246), "1", 10, DIM)
    _text(d, (40, 244), "RAW", 15)
    _text(d, (86, 244), STANDBY_EXAMPLE["raw"], 16)
    _text(d, (214, 246), STANDBY_EXAMPLE["ev"], 15)
    d.polygon([(14, 278), (14, 290), (24, 284)], fill=TEXT)
    _text(d, (28, 274), "2", 10, DIM)
    _text(d, (40, 272), "JPEG", 15)
    _text(d, (88, 272), STANDBY_EXAMPLE["jpeg"], 16)
    _text(d, (214, 274), STANDBY_EXAMPLE["wb_fine"], 12, DIM)
    _text(d, (470, 300), STANDBY_EXAMPLE["capacity"], 22, TEXT, anchor="ra")
    # m48：删掉右下角第二只电池（m47 §3.4：手册画面电池只在右上；底部右是卡/存储容量）
    return im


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
        _text(d, (x + 3, y + 2), str(i + 1), 8, DIM)
        label = name if len(name) <= 20 else name[:19] + "."
        # 字段名过长的换两行（8px 字体）
        if len(label) > 17 and " " in label:
            k = label.rfind(" ", 0, 17)
            _text(d, (x + 14, y + 2), label[:k], 8, TEXT)
            _text(d, (x + 4, y + 13), label[k + 1:], 8, TEXT)
        else:
            _text(d, (x + 14, y + 2), label, 8, TEXT)
        _text(d, (x + 4, y + 24), "--", 8, DIM)
    return im


class RealStatusSource:
    """屏幕源：手册复刻的 K-3 II Status Screen（DISP 切换 Control Panel）。

    `cheap=True`：只靠 PIL 画图，不碰机器 → 可自动刷新；但也**不读任何机内状态**（数值是手册示例）。
    """

    kind = "image"
    cheap = True
    caption = CAPTION

    def __init__(self, png_path):
        self.png_path = png_path
        self.page = "status"

    def _render(self, page):
        im = render_status() if page == "status" else render_panel()
        im.save(self.png_path)
        return {"kind": "image", "path": str(self.png_path), "size": im.size,
                "info": {"page": page, "example_values": True,
                         "source": "manual 印刷 p.10/p.12 (PDF p.12/p.14)"}}

    def capture(self):
        return self._render(self.page)

    def handle_key(self, name):
        """DISP（内部键名 KEY8F）在 Status Screen ↔ Control Panel 间切换（界面行为演示）。"""
        if name == "KEY8F":
            self.page = "panel" if self.page == "status" else "status"
            self.caption = CAPTION_PANEL if self.page == "panel" else CAPTION
            return True
        return False


def _demo(outdir):
    """自检/文档用：把两页 PNG 存出来。"""
    import pathlib
    out = pathlib.Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    render_status().save(out / "k3ii_realscreen_status.png")
    render_panel().save(out / "k3ii_realscreen_panel.png")
    return out


if __name__ == "__main__":
    import sys
    where = sys.argv[1] if len(sys.argv) > 1 else "."
    print(_demo(where))
