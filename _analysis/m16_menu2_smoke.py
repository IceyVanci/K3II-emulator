
# -*- coding: utf-8 -*-
"""m16_menu2 —— 二级菜单接进窗口（真机）：S1 进入子页、S2 返回、面包屑变化。"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
from k3ii.ui.session import EmulatorSession
from k3ii.ui.input import InputBridge
from k3ii.ui.screen import FirmwareMenuSource
from k3ii.ui.fwmenu import default_stack
from k3ii.ui.app import TkApp, KEY_ORDER

def pump(app, sec):
    t0=time.time()
    while time.time()-t0 < sec:
        app.root.update(); time.sleep(0.02)

t0=time.time()
s=EmulatorSession().start()
try:
    s.boot("checkpoint")
    bridge=InputBridge(s)
    png=os.path.join(HERE,"frame_ui_menu2.png")
    model=default_stack()
    screen=FirmwareMenuSource(s, png, model=model)
    app=TkApp(s, bridge, screen, body_box=(640,210), auto_capture=True)
    pump(app, 6)
    print("首屏：depth=%d path=%s 选中=%s" % (model.depth, model.path_text(), model.choose()))
    def click(key):
        idx=KEY_ORDER.index(key); x,y,w,h=app._key_rects[idx]
        app._on_key_click(type("E",(),{"x":x+w//2,"y":y+h//2})()); pump(app, 4)
        return "depth=%d path=%s 选中=%s 背屏图=%d" % (
            model.depth, model.path_text(), model.choose(),
            len(app.body_canvas.find_withtag("k3ii-screen")))
    print("按 S1    →", click("S1"))     # 当前选中的 SHARPNESS 有子页 -> 应进入
    print("按 KEY91 →", click("KEY91"))  # 子页内移动
    print("按 S2    →", click("S2"))     # 返回上级
    print("按 KEY91 →", click("KEY91"))  # 上级页移动
    print("状态栏:", repr(app.status.cget("text")))
    app.close()
finally:
    s.close()
print("总用时 %.1f s" % (time.time()-t0))
