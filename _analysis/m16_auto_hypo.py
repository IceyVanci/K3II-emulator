
# -*- coding: utf-8 -*-
"""m16_auto_hypo —— 分清「重复渲染慢」还是「推进之后渲染慢」。"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
from k3ii.ui.session import EmulatorSession
from k3ii.ui.screen import FirmwareMenuSource
from k3ii.ui.fwmenu import default_stack

s=EmulatorSession().start()
try:
    s.boot("checkpoint")
    src=FirmwareMenuSource(s, os.path.join(HERE,"frame_ui_auto.png"), model=default_stack())
    def cap(tag):
        t=time.time(); src.capture(); print("  %-26s %.2fs  ticks=%s" % (tag, time.time()-t, src.last_info.get("ticks")))
    cap("首次渲染")
    cap("第二次渲染（不推进）")
    cap("第三次渲染（不推进）")
    s.run(25_000)
    cap("推进 25k 后渲染")
    cap("再渲染（不推进）")
finally:
    s.close()
