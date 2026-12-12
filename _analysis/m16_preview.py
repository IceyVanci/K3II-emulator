# -*- coding: utf-8 -*-
"""m16_preview —— 生成 docs 用的「虚拟相机」示意图（PIL 合成，**不是**窗口截图）。

诚实标注：机身是矢量示意、背屏是固件字库渲染的页面、肩屏是宿主文本。
2026-12-13 改进：机身那块的背屏只有 94x74 px，**放不下 384x288 的页面**（缩到 0.24x 必然糊）。
所以这张图改成两栏：
  左：机身三面示意（背屏位置贴一张缩略图，仅示意"这里有一块屏"）
  右：背屏像素**1:1** 原样（384x288，固件 draw_string 画的），便于核对真实字形。
"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
import profiles
from PIL import Image, ImageDraw, ImageFont
from k3ii.host.fwtext import FirmwareText
from k3ii.ui.fwmenu import default_stack, render_page
from k3ii.ui.body import compose_parts, theme_tokens, body_parts, dial_marks, part_center
from k3ii.ui.panel import shoulder_layout, shoulder_lines
from k3ii.ui.session import describe

OUT = os.path.join(ROOT, "docs", "images")
os.makedirs(OUT, exist_ok=True)

cpu, _ = profiles.build("P-resume")
ft = FirmwareText(cpu, stride=384, size=0x80000)
st = describe(cpu)
model = default_stack()
buf, rows = render_page(ft, model, hint="TICK %s" % st.get("ticks"))
page_png = os.path.join(HERE, "_preview_page.png")
ft.save_png(page_png, buf, lines=len(rows))
page = Image.open(page_png).convert("RGB")

# ---- 机身（左栏，640x230）----
BW, BH = 640, 230
parts = compose_parts((0, 0, BW, 210), theme="dark")
tok = theme_tokens("dark")
W, H = BW + 24 + 384 + 16, 366
img = Image.new("RGB", (W, H), tok.get("canvas", "#111111"))
d = ImageDraw.Draw(img)
for p in parts:
    fill, stroke, k = p.get("fill"), p.get("stroke"), p["kind"]
    if k == "rect": x, y, w, h = p["rect"]; d.rectangle((x, y, x + w, y + h), fill=fill, outline=stroke)
    elif k == "roundrect": x, y, w, h = p["rect"]; d.rounded_rectangle((x, y, x + w, y + h), radius=max(1, int(p.get("radius") or 0)), fill=fill, outline=stroke)
    elif k == "ellipse": x, y, w, h = p["rect"]; d.ellipse((x, y, x + w, y + h), fill=fill, outline=stroke)
    elif k == "polygon" and p.get("points"): d.polygon(p["points"], fill=fill)
    elif k == "line" and p.get("points"): d.line(p["points"], fill=stroke or fill or "#888888")
    elif k == "text" and p.get("text"): x, y = p["points"][0]; d.text((x, y), p["text"], fill=fill or "#cccccc", anchor="mm")

lcd = [p for p in parts if p["id"] == "back.lcd"][0]
rx, ry, rw, rh = [int(v) for v in lcd["rect"]]
img.paste(page.resize((rw, rh), Image.LANCZOS), (rx, ry))     # 机身上那块屏：只示意"有屏"

top = [p for p in parts if p["id"] == "top.lcd"][0]
font7 = ImageFont.load_default(size=7)
for text, x, y in shoulder_layout(top["rect"], shoulder_lines(
        {"ticks": st.get("ticks"), "fw_tick": st.get("fw_tick"), "frames": 1, "keys": "clean"}, max_lines=2)):
    d.text((x, y), text, fill="#d8e8d8", anchor="mm", font=font7)

# 顶部模式拨盘刻度（与 app._draw_dial 同一套几何）
raw = {p["id"]: p for p in body_parts("top", theme="dark")}
dial = raw["top.mode_dial"]
_s = _ox = _oy = None
for p in parts:
    if p.get("face") != "top" or "rect" not in p: continue
    src = raw.get(p["id"])
    if not src or "rect" not in src or src["rect"][2] <= 0: continue
    _s = p["rect"][2] / src["rect"][2]
    _ox = p["rect"][0] - src["rect"][0] * _s
    _oy = p["rect"][1] - src["rect"][1] * _s
    break
if _s:
    cx, cy = part_center(dial)
    cx, cy = _ox + cx * _s, _oy + cy * _s
    for mx, my in dial_marks("top.mode_dial", 8):
        px, py = _ox + mx * _s, _oy + my * _s
        d.line([(px, py), (cx + (px - cx) * 0.6, cy + (py - cy) * 0.6)], fill="#e6e6e6", width=1)

# ---- 右栏：背屏像素 1:1 ----
IX = BW + 20
IY = 24
d.rounded_rectangle((IX - 4, IY - 4, IX + 384 + 3, IY + page.height + 3), radius=4, outline="#666666")
img.paste(page, (IX, IY))
font = ImageFont.load_default(size=9)
d.text((IX + 384 // 2, IY + page.height + 16), "back LCD pixels 1:1 — firmware draw_string 0x0282AC54",
       fill="#9a9a9a", anchor="mm", font=font)
d.text((IX + 384 // 2, IY + page.height + 30),
       "text: firmware string table (63 entries, verified by re-reading the image)",
       fill="#6f6f6f", anchor="mm", font=font)
d.text((IX + 384 // 2, IY + page.height + 44),
       "layout: host   trigger: host (no natural scheduler, M13)",
       fill="#6f6f6f", anchor="mm", font=font)
d.text((BW // 2, H - 12), "composed preview, not a screenshot", fill="#8a8a8a", anchor="mm", font=font)
d.text((BW // 2, H - 24), "body: vector sketch   shoulder: host-drawn text", fill="#6f6f6f", anchor="mm", font=font)
path = os.path.join(OUT, "k3ii-virtual-camera-preview.png")
img.save(path)
print("已写 %s（%d 字节，%dx%d）" % (path, os.path.getsize(path), W, H))
os.remove(page_png)
