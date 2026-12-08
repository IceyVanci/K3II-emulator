
# -*- coding: utf-8 -*-
"""m17_evf —— C2-2 EVF：屏幕图同时进背屏与取景器窗口（假会话，不需要模拟器）。"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
from k3ii.ui.app import TkApp
from k3ii.ui.screen import ScreenSource, KIND_IMAGE, StatePanelSource

PNG=os.path.join(HERE,"frame_fwmenu_1.png")
class FakeMachine:
    def __init__(self): self.ins=1; self.timer_ticks=2; self._stop_reason="idle-wfi"; self.router=type("R",(),{"devices":[]})()
class FakeSession:
    boot_kind="checkpoint"
    def machine(self): return FakeMachine()
    def state(self): return {"ins":1,"ticks":2,"stop":"idle-wfi","devices":0,"frames":0,"console":""}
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
app.capture(); pump(app,0.6)
lcd=[p for p in app._body_parts if p["id"]=="back.lcd"][0]["rect"]
eye=[p for p in app._body_parts if p["id"]=="back.eyecup"][0]["rect"]
for tag,name,rect in (("k3ii-screen","背屏 LCD",lcd),("k3ii-evf","取景器",eye)):
    items=app.body_canvas.find_withtag(tag)
    bb=app.body_canvas.bbox(items[0]) if items else None
    inside = bb and bb[0]>=rect[0]-2 and bb[1]>=rect[1]-2 and bb[2]<=rect[0]+rect[2]+2 and bb[3]<=rect[1]+rect[3]+2
    print("%-8s items=%d rect=%s bbox=%s 在框内=%s" % (name, len(items), rect, bb, inside))
print("机身 item 总数=%d（49 图元 + 肩屏 + 2 张屏幕图）" % len(app.body_canvas.find_all()))
app.close()
