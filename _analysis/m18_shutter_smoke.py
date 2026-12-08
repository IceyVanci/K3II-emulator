
# -*- coding: utf-8 -*-
"""m18_shutter —— C2-3 快门三处联动（假会话）：点机身快门 -> 肩屏 S1 / 状态栏 / 屏幕区重画。"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
from k3ii.ui.app import TkApp
from k3ii.ui.screen import ScreenSource, KIND_IMAGE

PNG=os.path.join(HERE,"frame_fwmenu_1.png")
class FakeMachine:
    def __init__(self): self.ins=1; self.timer_ticks=42; self._stop_reason="idle-wfi"; self.router=type("R",(),{"devices":[]})()
class FakeSession:
    boot_kind="checkpoint"
    def machine(self): return FakeMachine()
    def state(self): return {"ins":1,"ticks":42,"stop":"idle-wfi","devices":0,"frames":0,"console":""}
    def call(self, fn, *a, **k): return fn(*a, **k)
class FakeBridge:
    dirty=False
    def ensure_clean(self): return {"recovered":False}
    def tap(self, n, m=2): return {"name":n,"down_bit":0,"up_bit":1}
class ImgScreen(ScreenSource):
    kind=KIND_IMAGE
    cheap=True
    def __init__(self): self.captures=0
    def capture(self):
        self.captures+=1
        return {"kind":KIND_IMAGE,"path":PNG,"size":(384,288),"note":"demo"}

def pump(app, sec):
    t0=time.time()
    while time.time()-t0 < sec:
        app.root.update(); time.sleep(0.01)

screen=ImgScreen()
app=TkApp(FakeSession(), FakeBridge(), screen, body_box=(640,210), auto_capture=False)
pump(app,0.3)
print("按前：肩屏 item=%d captures=%d" % (len(app.body_canvas.find_withtag("k3ii-shoulder")), screen.captures))
part=[p for p in app._body_parts if p["id"]=="front.release"][0]
rx,ry,rw,rh=part["rect"]
app._on_body_click(type("E",(),{"x":rx+rw/2,"y":ry+rh/2})())
pump(app,1.0)
texts=[app.body_canvas.itemcget(i,"text") for i in app.body_canvas.find_withtag("k3ii-shoulder")]
print("按后：肩屏文本=%r" % (texts,))
print("      状态栏=%r" % app.status.cget("text"))
print("      屏幕区 captures=%d 生效=%s" % (screen.captures, screen.captures>=1))
app._on_body_click(type("E",(),{"x":rx+rw/2,"y":ry+rh/2})())
pump(app,1.0)
texts=[app.body_canvas.itemcget(i,"text") for i in app.body_canvas.find_withtag("k3ii-shoulder")]
print("再按一次：肩屏文本=%r captures=%d" % (texts, screen.captures))
app.close()
