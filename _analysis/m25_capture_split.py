# -*- coding: utf-8 -*-
"""capture() 里那 ~35 ms 花在哪：describe() 还是 PNG 落盘？"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from k3ii.ui.session import EmulatorSession
from k3ii.ui.screen import FirmwareMenuSource, describe
from k3ii.ui.fwmenu import default_stack

png = os.path.join(HERE, "_ui_split.png")
ses = EmulatorSession().start()
try:
    ses.boot("checkpoint")
    src = FirmwareMenuSource(ses, png, model=default_stack())
    src.capture()   # 预热（字形填充 + 缓存）
    def t(fn, n=5):
        ts = []
        for _ in range(n):
            t0 = time.perf_counter(); fn(); ts.append((time.perf_counter()-t0)*1000)
        ts.sort(); return ts[len(ts)//2]
    machine = ses.machine()
    print("describe()        %6.1f ms" % t(lambda: describe(machine), 5))
    buf = src._frame.buf
    print("save_png()        %6.1f ms" % t(lambda: src._drawer.save_png(png, buf, lines=len(src._frame.keys)), 5))
    print("capture() 全流程  %6.1f ms" % t(lambda: src.capture(), 5))
    print("字形统计：%r" % (src._glyphs.stats(),))
finally:
    ses.close()
    try: os.remove(png)
    except OSError: pass
