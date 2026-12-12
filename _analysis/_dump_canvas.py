# -*- coding: utf-8 -*-
"""查 UI 左侧那三个字符残留：把 TkApp 建起来但不跑 mainloop，直接 dump 画布上的 text item。"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from k3ii.ui.app import TkApp
from k3ii.ui.input import InputBridge
from k3ii.ui.screen import FirmwareMenuSource
from k3ii.ui.session import EmulatorSession
from k3ii.ui.fwmenu import default_stack

session = EmulatorSession().start()
session.boot("checkpoint")
bridge = InputBridge(session)
screen = FirmwareMenuSource(session, os.path.join(ROOT, "_analysis", "_dump.png"), model=default_stack())
app = TkApp(session, bridge, screen, auto_capture=False, body_box=(640, 210),
            body_theme="dark", auto_refresh_ms=0)
try:
    for _ in range(6):
        app.root.update()
    c = app.body_canvas
    print("画布 %dx%d，item 数 %d" % (c.winfo_width(), c.winfo_height(), len(c.find_all())))
    print("== text items（坐标, 文本）==")
    for i in c.find_all():
        if c.type(i) == "text":
            txt = c.itemcget(i, "text")
            print("   %-28r %s" % (txt, [round(v, 1) for v in c.coords(i)]))
finally:
    try:
        app.close()
    except Exception:
        pass
    session.close()
