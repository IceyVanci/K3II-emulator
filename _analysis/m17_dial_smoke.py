
# -*- coding: utf-8 -*-
"""m17_dial —— 顶部模式拨盘刻度：画出 8 个、转 tick 后位置变化（假会话）。"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
from k3ii.ui.app import TkApp
from k3ii.ui.screen import ScreenSource, KIND_IMAGE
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
items=app.body_canvas.find_withtag("k3ii-dial")
print("刻度条数=%d；缩放变换=%s" % (len(items), tuple(round(v,3) for v in app._face_transform("top") or ())))
before=[app.body_canvas.coords(i) for i in items[:2]]
app._dial_ticks=2; app._draw_dial(); pump(app,0.1)
after=[app.body_canvas.coords(i) for i in app.body_canvas.find_withtag("k3ii-dial")[:2]]
print("tick=2 后条数=%d" % len(app.body_canvas.find_withtag("k3ii-dial")))
print("前两条刻度坐标：转前 %s" % [tuple(round(v,1) for v in c) for c in before])
print("                转后 %s" % [tuple(round(v,1) for v in c) for c in after])
app.close()
