
# -*- coding: utf-8 -*-
"""m16_auto_cost —— 量「推进 N 条 + 固件渲染一页」各自的耗时，定自动刷新的合理参数。"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
from k3ii.ui.session import EmulatorSession
from k3ii.ui.screen import FirmwareMenuSource
from k3ii.ui.fwmenu import default_stack

s=EmulatorSession().start()
try:
    print("boot:", s.boot("checkpoint")["ins"])
    src=FirmwareMenuSource(s, os.path.join(HERE,"frame_ui_auto.png"), model=default_stack())
    for i, step in enumerate((0, 25_000, 50_000, 100_000, 200_000)):
        t0=time.time()
        if step: s.run(step)
        t1=time.time()
        cap=src.capture()
        t2=time.time()
        print("第 %d 轮：推进 %6d 条 %.3fs + 渲染 %.3fs = %.3fs  ticks=%s"
              % (i+1, step, t1-t0, t2-t1, t2-t0, src.last_info.get("ticks")))
finally:
    s.close()
