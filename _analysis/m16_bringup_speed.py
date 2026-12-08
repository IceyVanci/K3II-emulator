
# -*- coding: utf-8 -*-
"""m16_bringup_speed —— 加了 TB 刷新后 bring-up 的耗时与结果。"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
import profiles
from k3ii.host.display_bringup import DisplayBringup
for i in range(2):
    cpu,_=profiles.build("P-resume")
    br=DisplayBringup(cpu)
    t=time.time(); res=br.bring_up()
    print("第 %d 次 bring_up：%.2fs ok=%s frames=%s steps=%s" %
          (i+1, time.time()-t, res.get("ok"), res.get("frames"), res.get("steps")))
