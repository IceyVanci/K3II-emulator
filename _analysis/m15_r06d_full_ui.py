
# -*- coding: utf-8 -*-
"""m15_r06d_full_ui —— 真机（检查点）全窗口冒烟：机身 + 固件字库菜单(背屏) + 肩屏 + 按键交互。

等价于用户执行： python run_ui.py --body --fwmenu
（这里不进 mainloop，手动泵事件，便于自动核对）
"""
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
        app.root.update(); time.sleep(0.02)

t0=time.time()
s=EmulatorSession().start()
try:
    st=s.boot("checkpoint")
    print("boot: ins=%s ticks=%s (%.1f s)" % (st["ins"], st["ticks"], time.time()-t0))
    bridge=InputBridge(s)
    png=os.path.join(HERE,"frame_ui_full.png")
    screen=FirmwareMenuSource(s, png)
    app=TkApp(s, bridge, screen, body_box=(640,210), auto_capture=True)
    pump(app, 6)
    print("机身 item=%d 屏幕图=%d 肩屏 item=%d 菜单选中=%d(%s)"
          % (len(app.body_canvas.find_all()),
             len(app.body_canvas.find_withtag("k3ii-screen")),
             len(app.body_canvas.find_withtag("k3ii-shoulder")),
             screen.model.selected, screen.model.choose()))
    print("状态栏: %r" % app.status.cget("text"))
    idx=KEY_ORDER.index("KEY91"); x,y,w,h=app._key_rects[idx]
    ev=type("E",(),{"x":x+w//2,"y":y+h//2})()
    for k in range(2):
        app._on_key_click(ev); pump(app, 4)
        print("第 %d 次点 KEY91 -> 选中=%d(%s)  屏幕图 item=%d  肩屏 item=%d"
              % (k+1, screen.model.selected, screen.model.choose(),
                 len(app.body_canvas.find_withtag("k3ii-screen")),
                 len(app.body_canvas.find_withtag("k3ii-shoulder"))))
    print("最终状态栏: %r" % app.status.cget("text"))
    print("背屏产物存在: %s（%d 字节）" % (os.path.exists(png), os.path.getsize(png) if os.path.exists(png) else 0))
    app.close()
finally:
    s.close()
print("总用时 %.1f s" % (time.time()-t0))
