
# -*- coding: utf-8 -*-
"""m14_r06_ui_smoke —— R06：真实窗口 + 固件字库菜单源（不进入 mainloop，手动泵事件）。"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
from k3ii.ui.session import EmulatorSession
from k3ii.ui.input import InputBridge
from k3ii.ui.screen import FirmwareMenuSource
from k3ii.ui.app import TkApp, KEY_ORDER

def pump(app, sec):
    t0=time.time()
    while time.time()-t0 < sec:
        app.root.update()
        time.sleep(0.02)

t0=time.time()
s=EmulatorSession().start()
try:
    st=s.boot("checkpoint")
    print("boot: ins=%s ticks=%s (%.1f s)" % (st["ins"], st["ticks"], time.time()-t0))
    bridge=InputBridge(s)
    png=os.path.join(HERE,"frame_ui_menu.png")
    screen=FirmwareMenuSource(s, png)
    app=TkApp(s, bridge, screen, auto_capture=True)
    pump(app, 6)
    print("首屏 status=%r" % app.status.cget("text"))
    print("     图片已加载=%s  选中=%d (%s)" % (app._photo is not None,
          screen.model.selected, screen.model.choose()))
    print("     产物存在=%s" % os.path.exists(png))
    idx=KEY_ORDER.index("KEY91")
    x,y,w,h=app._key_rects[idx]
    ev=type("E",(),{"x":x+w//2,"y":y+h//2})()
    app._on_key_click(ev)
    pump(app, 6)
    print("点击 KEY91 后：选中=%d (%s)" % (screen.model.selected, screen.model.choose()))
    print("     status=%r" % app.status.cget("text"))
    app._on_key_click(ev)
    pump(app, 6)
    print("再点一次：     选中=%d (%s)" % (screen.model.selected, screen.model.choose()))
    app.close()
finally:
    s.close()
print("总用时 %.1f s" % (time.time()-t0))
