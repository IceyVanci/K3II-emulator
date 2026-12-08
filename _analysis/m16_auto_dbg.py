
# -*- coding: utf-8 -*-
"""m16_auto_dbg —— 自动刷新为什么只跑了一次：加日志排查。"""
import os, sys, time, traceback
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
from k3ii.ui.session import EmulatorSession
from k3ii.ui.input import InputBridge
from k3ii.ui.screen import FirmwareMenuSource
from k3ii.ui.fwmenu import default_stack
from k3ii.ui.app import TkApp

s=EmulatorSession().start()
try:
    s.boot("checkpoint")
    bridge=InputBridge(s)
    screen=FirmwareMenuSource(s, os.path.join(HERE,"frame_ui_auto.png"), model=default_stack())
    app=TkApp(s, bridge, screen, auto_capture=False, auto_refresh_ms=800)
    calls={"n":0}
    orig=app._auto_step
    def patched():
        calls["n"]+=1
        print("  auto_step #%d busy=%s captures=%d" % (calls["n"], app._auto_busy, screen.captures))
        try: orig()
        except Exception:
            print("  !! auto_step 抛异常："); traceback.print_exc()
    app._auto_step=patched
    t0=time.time()
    while time.time()-t0 < 5:
        app.root.update(); time.sleep(0.02)
    print("5 秒内 auto_step 次数=%d，captures=%d，busy=%s" % (calls["n"], screen.captures, app._auto_busy))
    app.close()
finally:
    s.close()
