
# -*- coding: utf-8 -*-
"""m15_r06c_shoulder —— 肩屏接进窗口的冒烟（假会话，不需要模拟器）+ PIL 预览。"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
from k3ii.ui.app import TkApp
from k3ii.ui.screen import ScreenSource, KIND_IMAGE
from k3ii.ui.panel import LABEL, shoulder_lines
from k3ii.ui.body import compose_parts, theme_tokens

PNG=os.path.join(HERE,"frame_fwmenu_1.png")

class FakeMachine:
    def __init__(self): self.ins=111; self.timer_ticks=7; self._stop_reason="idle-wfi"; self.router=type("R",(),{"devices":[]})()
class FakeSession:
    boot_kind="checkpoint"
    def machine(self): return FakeMachine()
    def state(self): return {"ins":111,"ticks":11410,"stop":"idle-wfi","devices":37,"frames":1,"console":""}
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
pump(app,0.2)
ok=app._draw_shoulder({"ticks":11410,"frames":1,"keys":"clean"})
items=app.body_canvas.find_withtag("k3ii-shoulder")
print("肩屏绘制=%s，文本 item 数=%d" % (ok, len(items)))
for it in items:
    print("   %r" % (app.body_canvas.itemcget(it,"text"),))
print("标签：", LABEL)
app.capture(); pump(app,0.4)
print("屏幕图 item=%d，肩屏 item=%d（两者共存）"
      % (len(app.body_canvas.find_withtag("k3ii-screen")), len(app.body_canvas.find_withtag("k3ii-shoulder"))))
app.close()

# PIL 预览：机身 + LCD 屏图 + 肩屏文本
from PIL import Image, ImageDraw
W,H=640,210
parts=compose_parts((0,0,W,H), theme="dark"); tok=theme_tokens("dark")
img=Image.new("RGB",(W,H), tok.get("canvas","#111111")); d=ImageDraw.Draw(img)
for p in parts:
    fill=p.get("fill"); stroke=p.get("stroke"); k=p["kind"]
    if k=="rect": x,y,w,h=p["rect"]; d.rectangle((x,y,x+w,y+h), fill=fill, outline=stroke)
    elif k=="roundrect": x,y,w,h=p["rect"]; d.rounded_rectangle((x,y,x+w,y+h), radius=max(1,int(p.get("radius") or 0)), fill=fill, outline=stroke)
    elif k=="ellipse": x,y,w,h=p["rect"]; d.ellipse((x,y,x+w,y+h), fill=fill, outline=stroke)
    elif k=="polygon" and p.get("points"): d.polygon(p["points"], fill=fill)
    elif k=="line" and p.get("points"): d.line(p["points"], fill=stroke or fill or "#888888")
    elif k=="text" and p.get("text"): x,y=p["points"][0]; d.text((x,y), p["text"], fill=fill or "#cccccc", anchor="mm")
lcd=[p for p in parts if p["id"]=="back.lcd"][0]; rx,ry,rw,rh=[int(v) for v in lcd["rect"]]
img.paste(Image.open(PNG).convert("RGB").resize((rw,rh), Image.NEAREST),(rx,ry))
top=[p for p in parts if p["id"]=="top.lcd"][0]
from k3ii.ui.panel import shoulder_layout
for text,x,y in shoulder_layout(top["rect"], shoulder_lines({"ticks":11410,"frames":1,"keys":"clean"})):
    d.text((x,y), text, fill="#d8e8d8", anchor="mm")
out=os.path.join(HERE,"body_full_preview.png"); img.save(out)
print("已写 %s（机身 + 背面 LCD=固件字库菜单 + 顶面肩屏=宿主绘制状态）" % out)
