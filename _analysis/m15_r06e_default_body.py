
# -*- coding: utf-8 -*-
"""m15_r06e_default_body —— 默认屏幕源（固件 bring-up 出帧）也进机身背屏的冒烟。"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
from k3ii.ui.session import EmulatorSession
from k3ii.ui.input import InputBridge
from k3ii.ui.screen import make_default_source
from k3ii.ui.app import TkApp

def pump(app, sec):
    t0=time.time()
    while time.time()-t0 < sec:
        app.root.update(); time.sleep(0.02)

t0=time.time()
s=EmulatorSession().start()
try:
    s.boot("checkpoint")
    bridge=InputBridge(s)
    png=os.path.join(HERE,"frame_ui_default.png")
    screen=make_default_source(s, png, have_checkpoint=True, scale=2)
    app=TkApp(s, bridge, screen, body_box=(640,210), auto_capture=True)
    pump(app, 9)
    print("默认源：kind=%s" % type(screen).__name__)
    print("机身 item=%d 背屏屏幕图=%d 肩屏 item=%d"
          % (len(app.body_canvas.find_all()),
             len(app.body_canvas.find_withtag("k3ii-screen")),
             len(app.body_canvas.find_withtag("k3ii-shoulder"))))
    print("状态栏: %r" % app.status.cget("text"))
    print("产物存在: %s (%d 字节)" % (os.path.exists(png), os.path.getsize(png) if os.path.exists(png) else 0))
    app.close()
finally:
    s.close()
print("总用时 %.1f s" % (time.time()-t0))
