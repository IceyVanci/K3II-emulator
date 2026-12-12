# -*- coding: utf-8 -*-
"""R06 收尾：按 app._auto_step 的真实顺序量一遍「推进 100k 条 + 抓一帧」的耗时。"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)

from k3ii.ui.session import EmulatorSession
from k3ii.ui.screen import FirmwareMenuSource
from k3ii.ui.fwmenu import default_stack

ses = EmulatorSession().start()
try:
    ses.boot("checkpoint")
    src = FirmwareMenuSource(ses, os.path.join(HERE, "_auto_bench.png"), model=default_stack())
    print("帧  推进100k+抓帧   画了几行  命中  内容")
    for i in range(4):
        t0 = time.perf_counter()
        ses.run(100_000)
        r = src.capture()
        dt = (time.perf_counter() - t0) * 1000
        info = r.get("info") or {}
        print("%d   %8.1f ms     %-3s      %-3s   %r"
              % (i, dt, info.get("drawn_rows"), info.get("cached_rows"), info.get("choice")))
        if i == 1:
            src.handle_key("KEY91")
finally:
    ses.close()
    try:
        os.remove(os.path.join(HERE, "_auto_bench.png"))
    except OSError:
        pass
