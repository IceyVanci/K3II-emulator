
# -*- coding: utf-8 -*-
"""m15_r06b_body_mirror —— 屏幕图镜像进机身背面 LCD 的冒烟（不需要模拟器）+ PIL 合成预览。"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)

from k3ii.ui.app import TkApp
from k3ii.ui.screen import ScreenSource, KIND_IMAGE
from k3ii.ui.body import compose_parts, theme_tokens

PNG=os.path.join(HERE,"frame_fwmenu_1.png")
print("屏幕图：", PNG, os.path.getsize(PNG), "字节")

class FakeMachine:
    def __init__(self): self.ins=111; self.timer_ticks=7; self._stop_reason="idle-wfi"; self.router=type("R",(),{"devices":[]})()
class FakeSession:
    boot_kind="checkpoint"
    def machine(self): return FakeMachine()
    def state(self): return {"ins":111,"ticks":7,"stop":"idle-wfi","devices":0,"frames":1,"console":""}
    def call(self, fn, *a, **k): return fn(*a, **k)
class FakeBridge:
    dirty=False
    def ensure_clean(self): return {"recovered":False}
    def tap(self, n, m=2): return {"name":n,"down_bit":0,"up_bit":1}
class ImgScreen(ScreenSource):
    kind=KIND_IMAGE
    def capture(self): return {"kind":KIND_IMAGE,"path":PNG,"size":(384,288),"note":"demo"}

def pump(app, sec):
    t0=time.time()
    while time.time()-t0 < sec:
        app.root.update(); time.sleep(0.01)

app=TkApp(FakeSession(), FakeBridge(), ImgScreen(), body_box=(640,210), auto_capture=False)
pump(app, 0.3)
app.capture(); pump(app, 0.5)
scr=app.body_canvas.find_withtag("k3ii-screen")
lcd=[p for p in app._body_parts if p["id"]=="back.lcd"][0]
print("机身画布里的屏幕图条数：%d（LCD 矩形 %r）" % (len(scr), lcd["rect"]))
if scr:
    bb=app.body_canvas.bbox(scr[0])
    print("屏幕图在画布里的外框：%r  在 LCD 内=%s" %
          (bb, bb[0]>=lcd["rect"][0]-2 and bb[1]>=lcd["rect"][1]-2
           and bb[2]<=lcd["rect"][0]+lcd["rect"][2]+2 and bb[3]<=lcd["rect"][1]+lcd["rect"][3]+2))
app.close()

# ---- PIL 合成预览（只为人看）----
from PIL import Image
W,H=640,210
parts=compose_parts((0,0,W,H), theme="dark")
tok=theme_tokens("dark")
img=Image.new("RGB",(W,H), tok.get("canvas","#111111"))
from PIL import ImageDraw
d=ImageDraw.Draw(img)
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
screen=Image.open(PNG).convert("RGB").resize((rw,rh), Image.NEAREST)
img.paste(screen,(rx,ry))
out=os.path.join(HERE,"body_with_menu.png")
img.save(out)
print("已写 %s（机身 + 背面 LCD 里的固件字库菜单，最近邻缩放，无插值）" % out)
