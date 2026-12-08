
# -*- coding: utf-8 -*-
"""m19_cold —— 冷启动路径（无检查点支持）下，机身/肩屏/降级屏幕源是否仍然工作。"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
from k3ii.ui.session import EmulatorSession
from k3ii.ui.screen import StatePanelSource
from k3ii.ui.app import TkApp
from k3ii.ui.input import InputBridge

def pump(app, sec):
    t0=time.time()
    while time.time()-t0 < sec:
        app.root.update(); time.sleep(0.02)

t0=time.time()
s=EmulatorSession().start()
try:
    st=s.boot("cold")
    print("冷启动：ins=%s stop=%r 用时 %.1fs" % (st["ins"], st.get("stop"), time.time()-t0))
    bridge=InputBridge(s)
    app=TkApp(s, bridge, StatePanelSource(s), body_box=(640,210), auto_capture=True)
    pump(app, 3)
    print("机身 item=%d 肩屏 item=%d 屏幕图 item=%d"
          % (len(app.body_canvas.find_all()),
             len(app.body_canvas.find_withtag("k3ii-shoulder")),
             len(app.body_canvas.find_withtag("k3ii-screen"))))
    print("屏幕区状态栏：%r" % app.status.cget("text"))
    print("降级提示首行：%r" % (app.screen_canvas.itemcget(app.screen_canvas.find_all()[0],"text") if app.screen_canvas.find_all() else None))
    app.close()
finally:
    s.close()
print("总用时 %.1f s" % (time.time()-t0))
