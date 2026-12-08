
# -*- coding: utf-8 -*-
"""m15_r06f_bodykey —— 点机身按钮 -> 固件折叠按键（假会话，不需要模拟器）。"""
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
    def __init__(self): self.taps=[]
    def ensure_clean(self): return {"recovered":False}
    def tap(self, n, m=2):
        self.taps.append(n); return {"name":n,"down_bit":0,"up_bit":1}
class ImgScreen(ScreenSource):
    kind=KIND_IMAGE
    def capture(self): return {"kind":KIND_IMAGE,"path":PNG,"size":(384,288),"note":"demo"}

def pump(app, sec):
    t0=time.time()
    while time.time()-t0 < sec:
        app.root.update(); time.sleep(0.01)

br=FakeBridge()
app=TkApp(FakeSession(), br, ImgScreen(), body_box=(640,210), auto_capture=False)
pump(app,0.2)
def click(part_id):
    part=[p for p in app._body_parts if p["id"]==part_id][0]
    rx,ry,rw,rh=part["rect"]; x,y=rx+rw/2, ry+rh/2
    app._on_body_click(type("E",(),{"x":x,"y":y})()); pump(app,0.4)
    return app.status.cget("text")

for pid in ("back.ok","back.menu","back.dpad","back.lcd"):
    print("%-12s -> %r" % (pid, click(pid)))
print("后半段实际 tap 的键：", br.taps)
app.close()
