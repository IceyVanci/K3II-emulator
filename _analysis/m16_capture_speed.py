
# -*- coding: utf-8 -*-
"""m16_capture_speed —— 「抓一帧」端到端耗时（含检查点恢复 + bring-up + 出图）。"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
from k3ii.ui.session import EmulatorSession
from k3ii.ui.screen import FirmwareFrameSource, FirmwareMenuSource
from k3ii.ui.fwmenu import default_stack
from k3ii.ui.input import InputBridge

s=EmulatorSession().start()
try:
    t=time.time(); s.boot("checkpoint"); print("boot checkpoint: %.2fs" % (time.time()-t))
    fr=FirmwareFrameSource(s, os.path.join(HERE,"frame_speed.png"), scale=2)
    t=time.time(); cap=fr.capture(); print("固件帧 capture（首次）: %.2fs kind=%s size=%s" % (time.time()-t, cap["kind"], cap.get("size")))
    t=time.time(); cap=fr.capture(); print("固件帧 capture（第二次）: %.2fs" % (time.time()-t))
    mn=FirmwareMenuSource(s, os.path.join(HERE,"frame_speed_menu.png"), model=default_stack())
    for i in range(3):
        t=time.time(); mn.capture(); print("菜单 capture #%d: %.3fs" % (i+1, time.time()-t))
    br=InputBridge(s)
    t=time.time(); br.ensure_clean(); print("ensure_clean（恢复检查点）: %.2fs" % (time.time()-t))
finally:
    s.close()
