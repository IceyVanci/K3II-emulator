
# -*- coding: utf-8 -*-
"""m16_preview —— 生成 docs 用的「虚拟相机」示意图（PIL 合成，**不是**窗口截图）。

诚实标注：机身是矢量示意、背屏是固件字库渲染的页面、肩屏是宿主文本；
这张图是宿主用 PIL 把三者拼在一起的示意图，不是模拟器窗口的截图。
"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
import profiles
from PIL import Image, ImageDraw
from k3ii.host.fwtext import FirmwareText
from k3ii.ui.fwmenu import default_stack, render_page
from k3ii.ui.body import compose_parts, theme_tokens
from k3ii.ui.panel import shoulder_layout, shoulder_lines
from k3ii.ui.body import body_parts, dial_marks, part_center
from PIL import ImageFont
from k3ii.ui.session import describe

OUT=os.path.join(ROOT,"docs","images")
os.makedirs(OUT, exist_ok=True)

cpu,_=profiles.build("P-resume")
ft=FirmwareText(cpu, stride=384, size=0x80000)
st=describe(cpu)
model=default_stack()
buf,rows=render_page(ft, model, hint="TICK %s" % st.get("ticks"))
page_png=os.path.join(HERE,"_preview_page.png")
ft.save_png(page_png, buf, lines=len(rows))

W,H=640,230
parts=compose_parts((0,0,W,210), theme="dark")
tok=theme_tokens("dark")
img=Image.new("RGB",(W,H), tok.get("canvas","#111111")); d=ImageDraw.Draw(img)
for p in parts:
    fill=p.get("fill"); stroke=p.get("stroke"); k=p["kind"]
    if k=="rect": x,y,w,h=p["rect"]; d.rectangle((x,y,x+w,y+h), fill=fill, outline=stroke)
    elif k=="roundrect": x,y,w,h=p["rect"]; d.rounded_rectangle((x,y,x+w,y+h), radius=max(1,int(p.get("radius") or 0)), fill=fill, outline=stroke)
    elif k=="ellipse": x,y,w,h=p["rect"]; d.ellipse((x,y,x+w,y+h), fill=fill, outline=stroke)
    elif k=="polygon" and p.get("points"): d.polygon(p["points"], fill=fill)
    elif k=="line" and p.get("points"): d.line(p["points"], fill=stroke or fill or "#888888")
    elif k=="text" and p.get("text"): x,y=p["points"][0]; d.text((x,y), p["text"], fill=fill or "#cccccc", anchor="mm")
lcd=[p for p in parts if p["id"]=="back.lcd"][0]
rx,ry,rw,rh=[int(v) for v in lcd["rect"]]
img.paste(Image.open(page_png).convert("RGB").resize((rw,rh), Image.NEAREST),(rx,ry))
top=[p for p in parts if p["id"]=="top.lcd"][0]
_font = ImageFont.load_default(size=7)
for text,x,y in shoulder_layout(top["rect"], shoulder_lines({"ticks":st.get("ticks"),"frames":1,"keys":"clean"}, max_lines=2)):
    d.text((x,y), text, fill="#d8e8d8", anchor="mm", font=_font)

# 顶部模式拨盘刻度（与 app._draw_dial 同一套几何与反解方式）
_raw = {p["id"]: p for p in body_parts("top", theme="dark")}
_dial = _raw["top.mode_dial"]
_s = _ox = _oy = None
for _p in parts:
    if _p.get("face") != "top" or "rect" not in _p: continue
    _src = _raw.get(_p["id"])
    if not _src or "rect" not in _src or _src["rect"][2] <= 0: continue
    _s = _p["rect"][2] / _src["rect"][2]
    _ox = _p["rect"][0] - _src["rect"][0] * _s
    _oy = _p["rect"][1] - _src["rect"][1] * _s
    break
if _s:
    _cx, _cy = part_center(_dial)
    _cx, _cy = _ox + _cx * _s, _oy + _cy * _s
    for _mx, _my in dial_marks("top.mode_dial", 8):
        _px, _py = _ox + _mx * _s, _oy + _my * _s
        d.line([(_px, _py), (_cx + (_px - _cx) * 0.6, _cy + (_py - _cy) * 0.6)],
               fill="#e6e6e6", width=1)
cap="PENTAX K-3 II firmware emulator - virtual camera (composed preview, not a screenshot)"
d.text((W//2, H-12), cap, fill="#8a8a8a", anchor="mm")
path=os.path.join(OUT,"k3ii-virtual-camera-preview.png")
img.save(path)
print("已写 %s（%d 字节）" % (path, os.path.getsize(path)))
os.remove(page_png)