
# -*- coding: utf-8 -*-
"""m17_press —— 机身按钮按下动画（假会话）：按下→下沉重画→130 ms 后恢复，屏幕图/肩屏不受影响。"""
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
pump(app,0.2); app.capture(); pump(app,0.5)
n0=len(app.body_canvas.find_all())
part=[p for p in app._body_parts if p["id"]=="back.ok"][0]
rx,ry,rw,rh=part["rect"]
ok=app._flash_pressed("back.ok"); pump(app,0.05)
n1=len(app.body_canvas.find_all())
scr1=len(app.body_canvas.find_withtag("k3ii-screen")); evf1=len(app.body_canvas.find_withtag("k3ii-evf"))
pump(app,0.4)
n2=len(app.body_canvas.find_all())
print("按下反馈=%s；点击前 item=%d，按下瞬间=%d，130 ms 后恢复=%d（屏幕图 %d，取景器 %d）"
      % (ok, n0, n1, n2, scr1, evf1))
print("按压后 _body_parts 未被修改：%s" % (all(not p.get("pressed") for p in app._body_parts),))
app.close()
