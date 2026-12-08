
# -*- coding: utf-8 -*-
"""m19_coldmenu —— 没有检查点也能出「固件字库菜单」吗？冷启动机器上直接渲染一页看看。"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
from k3ii.ui.session import EmulatorSession
from k3ii.ui.screen import FirmwareMenuSource, FirmwareTextSource
from k3ii.ui.fwmenu import default_stack

t0=time.time()
s=EmulatorSession().start()
try:
    st=s.boot("cold")
    print("冷启动：ins=%s ticks=%s 用时 %.1fs" % (st["ins"], st["ticks"], time.time()-t0))
    for name, src in (("字库状态页", FirmwareTextSource(s, os.path.join(HERE,"frame_cold_text.png"))),
                      ("字库菜单页", FirmwareMenuSource(s, os.path.join(HERE,"frame_cold_menu.png"),
                                                  model=default_stack()))):
        t=time.time(); cap=src.capture()
        print("  %-8s %.2fs kind=%s size=%s note=%r 产物=%s"
              % (name, time.time()-t, cap["kind"], cap.get("size"), cap.get("note"),
                 os.path.exists(cap.get("path") or "")))
finally:
    s.close()
print("总用时 %.1f s" % (time.time()-t0))
