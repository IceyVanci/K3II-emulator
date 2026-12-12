# -*- coding: utf-8 -*-
"""R06：一帧的真实成本（逐页多次采样，报 min/median/max）。"""
import os, statistics, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)

from k3ii.engine import snapshot as S
IMG = open(os.path.join(HERE, "p0_image.bin"), "rb").read()
cpu, _ = S.restore(IMG, S.read(os.path.join(ROOT, "_checkpoints", "boot.k3s")),
                   mode="strict", with_devices=True)
from k3ii.host.fwtext import FirmwareText
from k3ii.ui import fwmenu as M

ft = FirmwareText(cpu, stride=M.MENU_STRIDE, size=0x80000)

def bench(name, make_model, n=3):
    ts = []
    for _ in range(n):
        model = make_model()
        t0 = time.perf_counter()
        M.render_page(ft, model, hint="TICK 0")
        ts.append((time.perf_counter() - t0) * 1000.0)
    print("  %-22s 行数 %d   min %6.1f ms  中位 %6.1f ms   max %6.1f ms" %
          (name, len(model.page(hint="TICK 0")), min(ts), statistics.median(ts), max(ts)))

print("== 每帧耗时（后台线程里同一条路径：逐行 draw_string）==")
bench("根页 Parameter Adj.", lambda: M.default_stack())
for i, title in enumerate(M.DEFAULT_ITEMS):
    def mk(i=i):
        s = M.default_stack()
        for _ in range(i):
            s.move(1)
        s.enter()
        return s
    bench("子页 %s" % title, mk)

t0 = time.perf_counter()
b = ft.draw("Sharpness", 0, 0, lines=1, color=7, bg=0, clear=True)
print("  单行文本（1 次 draw_string）  %.1f ms  非零像素 %d" %
      ((time.perf_counter() - t0) * 1000.0, ft.stats(b)["nonzero"]))
