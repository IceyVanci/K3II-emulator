# -*- coding: utf-8 -*-
"""预览图三种贴图方式的对比（只做对比，不改产品）。"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
import profiles
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, HERE)
from k3ii.host.fwtext import FirmwareText
from k3ii.ui.fwmenu import default_stack, render_page
from k3ii.ui.body import compose_parts, theme_tokens
from k3ii.ui.session import describe

cpu, _ = profiles.build("P-resume")
ft = FirmwareText(cpu, stride=384, size=0x80000)
st = describe(cpu)
buf, rows = render_page(ft, default_stack(), hint="TICK %s" % st.get("ticks"))
ft.save_png(os.path.join(HERE, "_pv_page.png"), buf, lines=len(rows))
page = Image.open(os.path.join(HERE, "_pv_page.png")).convert("RGB")
W, H = 640, 250
parts = compose_parts((0, 0, W, 220), theme="dark")
tok = theme_tokens("dark")
base = Image.new("RGB", (W, H), tok.get("canvas", "#111111"))
d = ImageDraw.Draw(base)
for p in parts:
    fill, stroke, k = p.get("fill"), p.get("stroke"), p["kind"]
    if k == "rect": x,y,w,h = p["rect"]; d.rectangle((x,y,x+w,y+h), fill=fill, outline=stroke)
    elif k == "roundrect": x,y,w,h = p["rect"]; d.rounded_rectangle((x,y,x+w,y+h), radius=max(1,int(p.get("radius") or 0)), fill=fill, outline=stroke)
    elif k == "ellipse": x,y,w,h = p["rect"]; d.ellipse((x,y,x+w,y+h), fill=fill, outline=stroke)
    elif k == "polygon" and p.get("points"): d.polygon(p["points"], fill=fill)
    elif k == "line" and p.get("points"): d.line(p["points"], fill=stroke or fill or "#888888")
    elif k == "text" and p.get("text"): x,y = p["points"][0]; d.text((x,y), p["text"], fill=fill or "#cccccc", anchor="mm")
lcd = [p for p in parts if p["id"] == "back.lcd"][0]
rx, ry, rw, rh = [int(v) for v in lcd["rect"]]
print("LCD 矩形", rx, ry, rw, rh, "；页面", page.size)

def variant(name, img):
    out = base.copy(); out.paste(img, (rx, ry)); out.save(os.path.join(HERE, "_pv_%s.png" % name))
    print("  -> _analysis/_pv_%s.png" % name, img.size)

variant("nearest", page.resize((rw, rh), Image.NEAREST))
variant("lanczos", page.resize((rw, rh), Image.LANCZOS))
crop = page.crop((0, 0, page.width, 48 * 4)).resize((rw, rh), Image.LANCZOS)
variant("crop4_lanczos", crop)
