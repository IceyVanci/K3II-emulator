
# -*- coding: utf-8 -*-
"""m16_auto —— 自动刷新冒烟：菜单源 + 1.2 s 节拍，TICK 应逐步增长（需要检查点）。"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
from k3ii.ui.session import EmulatorSession
from k3ii.ui.input import InputBridge
from k3ii.ui.screen import FirmwareMenuSource
from k3ii.ui.fwmenu import default_stack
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
    png=os.path.join(HERE,"frame_ui_auto.png")
    screen=FirmwareMenuSource(s, png, model=default_stack())
    app=TkApp(s, bridge, screen, body_box=(640,210), auto_capture=False, auto_refresh_ms=1200)
    print("cheap 源？%s；自动节拍已排程" % getattr(screen,"cheap",None))
    seen=[]
    for i in range(4):
        pump(app, 1.6)
        info=screen.last_info or {}
        seen.append(info.get("ticks"))
        print("第 %d 次刷新：captures=%d ticks=%s 背屏图=%d" %
              (i+1, screen.captures, info.get("ticks"),
               len(app.body_canvas.find_withtag("k3ii-screen")) if app.body_canvas else -1))
    print("TICK 序列：", seen, " 单调不减：", all(b is None or a is None or b>=a for a,b in zip(seen, seen[1:])))
    app.close()
finally:
    s.close()
print("总用时 %.1f s" % (time.time()-t0))
